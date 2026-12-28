import importlib.machinery
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import hmcontract as hc
loader = importlib.machinery.SourceFileLoader('menu_mock', str(ROOT / 'tools/mock-hmc'))
mock = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(mock)


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get('children', []))


class Menu(unittest.TestCase):
    def call(self, method, route, body=None, user='alice'):
        return mock.hmc_person_api(method, '/_hmc/api/' + route, {'sub': user}, body or {})

    def test_admin_and_member_menus_validate(self):
        st, admin = self.call('GET', 'menu')
        self.assertEqual((st, hc.menu_errors(admin)), (200, []))
        st, member = self.call('GET', 'menu', user='bob')
        self.assertEqual((st, hc.menu_errors(member)), (200, []))
        self.assertEqual([s['id'] for s in member['sections']], ['account'])
        self.assertEqual(self.call('GET', 'menu/apps/demo', user='bob')[0], 404)

    def test_every_app_subtree_validates_and_its_reads_answer(self):
        _, admin = self.call('GET', 'menu')
        loads = [n for n in walk(admin['sections']) if 'load' in n and n['id'] != 'apps/store']
        self.assertEqual({n['id'] for n in loads}, {'apps/hm/demo', 'apps/catalogue/pad'})
        for g in loads:
            app = g['id'].rsplit('/', 1)[1]
            st, body = self.call('GET', g['load'])
            self.assertEqual((st, hc.menu_children_errors(body, g['id'])), (200, []))
            for n in walk(body['children']):
                if '/menu/' in n['id']: continue   # 1.71: the app's own, proxied over HTTP (test_menu_http)
                for k in ('read', 'schema', 'config', 'list'):
                    if k in n:
                        self.assertEqual(self.call('GET', n[k].replace('{app}', app))[0], 200, (n['id'], k))
                if n['kind'] == 'facts':
                    # a facts read answers {values} with every declared field (HMC#304 found the
                    # status node reading a bare OpsApp)
                    _, got = self.call('GET', n['read'].replace('{app}', app))
                    self.assertTrue({f['key'] for f in n['fields']} <= set(got.get('values', {})), n['id'])
                for k in ('read', 'schema', 'config', 'list'):
                    if k in n:
                        self.assertEqual(self.call('GET', n[k].replace('{app}', app), user='bob')[0], 404)
                if n['kind'] == 'form' and 'read' in n:
                    # 1.24: a form's read answers its own keys, so a client shows what is set
                    _, got = self.call('GET', n['read'].replace('{app}', app))
                    self.assertTrue(set(got['values']) <= {x['key'] for x in n['form']}, n['id'])
        _, pad = self.call('GET', 'menu/apps/pad')
        ids = {n['id'] for n in walk(pad['children'])}
        self.assertNotIn('apps/catalogue/pad/unenroll', ids)
        self.assertIn('apps/catalogue/pad/secrets', ids)
        self.assertTrue({'apps/catalogue/pad/backup', 'apps/catalogue/pad/keys/state'} <= ids)
        _, demo = self.call('GET', 'menu/apps/demo')
        reads = {n['id']: n.get('read') for n in walk(demo['children'])}
        for leaf in ('public-name', 'backup', 'backup-schedule', 'monitoring'):
            self.assertTrue(reads['apps/hm/demo/' + leaf], leaf)

    def test_catalogue_backup_and_keys(self):
        """1.24: a catalogue app HMC deployed has Backup with its schedule, and Keys."""
        self.assertEqual(self.call('PUT', 'registry/pad/backup/schedule', {'yaml': 'every: 1h'})[0], 400)
        self.assertEqual(self.call('PUT', 'registry/pad/backup', {'enrolled': True}),
                         (200, {'values': {'enrolled': True}}))
        st, body = self.call('PUT', 'registry/pad/backup/schedule', {'yaml': 'every: 6h\n'})
        self.assertEqual((st, body['values']['yaml']), (200, 'every: 6h\n'))
        self.assertEqual(self.call('POST', 'registry/pad/backup/run')[0], 200)
        self.assertEqual(self.call('GET', 'registry/pad/backup', user='bob')[0], 404)
        self.assertEqual(self.call('GET', 'ops/apps/pad/keys')[1]['values']['key'], 'none yet')
        self.assertEqual(self.call('POST', 'ops/apps/pad/key')[0], 202)
        self.assertTrue(self.call('GET', 'ops/apps/pad/keys')[1]['values']['key'].startswith('held'))
        self.call('PUT', 'registry/pad/backup', {'enrolled': False})

    def test_household_values_through_hmc(self):
        """1.24, 2.0: refs on HMC's stored values for an app; a ref entry puts the key on a household value."""
        st, cfg = self.call('GET', 'registry/demo/settings/config')
        self.assertEqual((st, cfg['refs']['llm'][0]['id'], 'held' in cfg), (200, 'llm/openai', False))
        self.assertNotIn('value', str(cfg['refs']))
        before = cfg['values']
        st, err = self.call('PUT', 'registry/demo/settings/config',
                            {'units': {'value': 'imperial'}, 'openai_key': {'ref': 'llm/other'}})
        self.assertEqual(st, 400)
        self.assertEqual(self.call('GET', 'registry/demo/settings/config')[1]['values'], before)
        st, cfg = self.call('PUT', 'registry/demo/settings/config', {'openai_key': {'ref': 'llm/openai'}})
        self.assertEqual((st, cfg['values']['openai_key']['ref'], cfg['values']['openai_key']['set']), (200, 'llm/openai', True))
        self.assertNotIn('sk-', str(cfg))

    def test_the_apps_catalogue_lists_products_and_installs_a_chosen_version(self):
        """1.23: a group per product, About facts and Install with a version per app."""
        _, admin = self.call('GET', 'menu')
        store = next(n for n in walk(admin['sections']) if n['id'] == 'apps/store')
        st, body = self.call('GET', store['load'])
        self.assertEqual((st, hc.menu_children_errors(body, 'apps/store')), (200, []))
        self.assertEqual(self.call('GET', store['load'], user='bob')[0], 404)
        wiki = body['children'][0]
        st, nodes = self.call('GET', wiki['load'])
        self.assertEqual((st, hc.menu_children_errors(nodes, wiki['id'])), (200, []))
        about, install = nodes['children']
        _, got = self.call('GET', about['read'])
        self.assertTrue({f['key'] for f in about['fields']} <= set(got['values']))
        self.assertEqual(self.call('GET', about['read'], user='bob')[0], 404)
        self.assertEqual((install['form'][0]['key'], install['form'][0]['default']), ('hmwiki', '1.3.0'))
        path = install['submit']['path']
        self.assertEqual(self.call('POST', path, {'hmwiki': '1.2.0'})[0], 202)
        self.assertEqual(self.call('POST', path, {'hmwiki': 'latest'})[0], 400)
        self.assertEqual(self.call('POST', path, {'other': '1.0'})[0], 400)
        mock.HMC_PRODUCTS[0]['installed'] = True
        try:
            _, nodes = self.call('GET', wiki['load'])
            self.assertEqual([n['id'] for n in nodes['children']], ['apps/store/wiki/about'])
            self.assertEqual(self.call('POST', path, {})[0], 409)
        finally:
            mock.HMC_PRODUCTS[0]['installed'] = False

    def test_settings_and_system_nodes_validate_and_their_reads_answer(self):
        _, admin = self.call('GET', 'menu')
        self.assertEqual([s['id'] for s in admin['sections']], ['account', 'apps', 'settings', 'system'])
        nodes = [n for n in walk(admin['sections']) if n['id'].split('/')[0] in ('settings', 'system')]
        ids = {n['id'] for n in nodes}
        for want in ('settings/models/purposes', 'system/policy', 'system/recovery', 'system/cloudflare',
                     'system/offsite/targets', 'system/monitoring', 'system/house'):
            self.assertIn(want, ids)
        for n in nodes:
            for k in ('read', 'schema', 'config', 'list'):
                if k in n:
                    self.assertEqual(self.call('GET', n[k])[0], 200, (n['id'], k))
                    self.assertEqual(self.call('GET', n[k], user='bob')[0], 404, (n['id'], k))
            if n['kind'] == 'facts':
                _, got = self.call('GET', n['read'])
                self.assertTrue({f['key'] for f in n['fields']} <= set(got.get('values', {})), n['id'])
        st, schema = self.call('GET', 'models/schema')
        self.assertEqual((st, hc.settings_errors(schema)), (200, []))

    def test_system_writes_need_their_word_and_passphrase(self):
        self.assertEqual(self.call('POST', 'system/recovery', {'passphrase': 'alice-pass'})[0], 400)
        self.assertEqual(self.call('POST', 'system/recovery', {'passphrase': 'no', 'confirm': 'new'})[0], 400)
        st, out = self.call('POST', 'system/recovery', {'passphrase': 'alice-pass', 'confirm': 'new'})
        self.assertEqual((st, sorted(out)), (200, ['code']))
        before = self.call('GET', 'system/policy')[1]
        self.assertEqual(self.call('PUT', 'system/policy', {**before['values'], 'rootful': '*', 'passphrase': 'x'})[0], 400)
        self.assertEqual(self.call('GET', 'system/policy')[1], before)
        self.assertEqual(self.call('POST', 'system/offsite/targets/sftp/disconnect', {})[0], 400)
        self.assertEqual(self.call('PUT', 'system/cloudflare', {'zone': 'example.org', 'token': 'bad'})[0], 400)
        self.assertEqual(self.call('GET', 'system/cloudflare')[1]['values']['checked'], '')

    def test_models_refused_writes_nothing(self):
        before = self.call('GET', 'models/config')[1]
        cloud = {'ocr': {'value': {'backend': 'openai', 'model': 'gpt-4.1-mini'}}}
        self.assertEqual(self.call('PUT', 'models/config', cloud)[0], 400)
        self.assertEqual(self.call('GET', 'models/config')[1], before)
        st, after = self.call('PUT', 'models/config', {**cloud, 'ocr-local': {'value': False}})
        self.assertEqual((st, after['values']['ocr']['value']['backend']), (200, 'openai'))
        self.assertEqual(self.call('PUT', 'models/tier', {'tier': 'huge'})[0], 400)

    def test_menu_never_carries_a_value(self):
        _, admin = self.call('GET', 'menu')
        text = repr(admin) + repr(self.call('GET', 'menu/apps/demo')[1])
        self.assertNotIn('mock-secret-value', text)
        _, listing = self.call('GET', 'ops/apps/demo/secrets')
        self.assertNotIn('mock-secret-value', repr(listing))

    def test_secret_create_set_delete_reveal(self):
        self.assertEqual(self.call('POST', 'ops/apps/demo/secrets', {'name': 'lower', 'value': 'x'})[0], 400)
        self.assertEqual(self.call('POST', 'ops/apps/demo/secrets', {'name': 'NEW_ONE', 'value': 'v1'})[0], 202)
        self.assertEqual(self.call('PUT', 'ops/apps/demo/secrets/NEW_ONE', {'value': ''})[0], 400)
        self.assertEqual(self.call('PUT', 'ops/apps/demo/secrets/NEW_ONE', {'value': 'v2'})[0], 202)
        bad = {'passphrase': 'wrong', 'reason': 'rotating it now'}
        self.assertEqual(self.call('POST', 'ops/apps/demo/secrets/NEW_ONE/reveal', bad)[0], 400)
        st, out = self.call('POST', 'ops/apps/demo/secrets/NEW_ONE/reveal', {**bad, 'passphrase': 'alice-pass'})
        self.assertEqual((st, out), (200, {'value': 'v2'}))
        self.assertEqual(self.call('POST', 'ops/apps/demo/secrets/NEW_ONE/delete', {})[0], 400)
        self.assertIn('NEW_ONE', [i['id'] for i in self.call('GET', 'ops/apps/demo/secrets')[1]['items']])
        self.assertEqual(self.call('POST', 'ops/apps/demo/secrets/NEW_ONE/delete', {'confirm': 'delete'})[0], 202)
        self.assertNotIn('NEW_ONE', [i['id'] for i in self.call('GET', 'ops/apps/demo/secrets')[1]['items']])

    def test_deployment_refused_writes_nothing(self):
        before = self.call('GET', 'ops/apps/pad/deployment/config')[1]
        st, _ = self.call('PUT', 'ops/apps/pad/deployment/config',
                          {'memory': {'value': '1Gi'}, 'deadline_s': {'value': 5}})
        self.assertEqual(st, 400)
        self.assertEqual(self.call('GET', 'ops/apps/pad/deployment/config')[1], before)
        st, out = self.call('PUT', 'ops/apps/pad/deployment/config', {'memory': {'value': '1Gi'}})
        self.assertEqual((st, out['values']['memory']['value']), (200, '1Gi'))

    def test_confirm_is_enforced_by_the_server(self):
        self.assertEqual(self.call('POST', 'registry/demo/unenroll', {'force': True})[0], 400)
        self.assertEqual(self.call('POST', 'registry/demo/unenroll', {'force': True, 'confirm': 'demo'})[0], 200)
        body = {'tag': 'v0003', 'keep_data': True}
        self.assertEqual(self.call('POST', 'ops/apps/pad/reinstall', body)[0], 400)
        self.assertEqual(self.call('POST', 'ops/apps/pad/reinstall', {**body, 'confirm': 'pad'})[0], 202)

    def finish_ops(self):
        for o in mock.HMC_OPERATIONS: o['finished'], o['state'] = o['finished'] or 1, 'ok'

    def test_apps_control_start_stop_restart_and_limits(self):
        """1.45 (HMC#391): Start while down, Stop while up, each refused in the other state with
        nothing done; a person's Stop and Restart repeat their word; Limits refuse a bad value."""
        # the fieldless ones are commands of the status facts (hmkit#640), each beside the nodes
        ids = lambda: {i for n in walk(self.call('GET', 'menu/apps/demo')[1]['children'])
                       for i in [n['id']] + ['apps/hm/demo/status/' + c['id'] for c in n.get('commands', [])]}
        base = 'apps/hm/demo/status/'
        self.finish_ops()
        self.assertTrue({base + x for x in ('stop', 'restart', 'metrics', 'limits')} <= ids())
        self.assertNotIn(base + 'start', ids())
        self.assertEqual(self.call('POST', 'ops/apps/demo/start', {})[0], 400)
        self.assertEqual(self.call('POST', 'ops/apps/demo/stop', {})[0], 400)
        self.assertEqual(self.call('POST', 'ops/apps/demo/restart', {})[0], 400)
        self.assertEqual(self.call('POST', 'ops/apps/demo/stop', {'confirm': 'stop'})[0], 202)
        self.finish_ops()
        try:
            self.assertIn(base + 'start', ids())
            self.assertNotIn(base + 'stop', ids())
            self.assertEqual(self.call('POST', 'ops/apps/demo/stop', {'confirm': 'stop'})[0], 400)
        finally:
            self.assertEqual(self.call('POST', 'ops/apps/demo/start', {})[0], 202)
            self.finish_ops()
        self.assertEqual(self.call('POST', 'ops/apps/demo/restart', {'confirm': 'restart'})[0], 202)
        self.finish_ops()
        for bad in ({'memory': '0Mi'}, {'memory': '1GB'}, {'cpu': '0.5'}, {'swap': '1Gi'}):
            self.assertEqual(self.call('PUT', 'ops/apps/demo/limits', bad)[0], 400, bad)
        self.assertEqual(self.call('GET', 'ops/apps/demo/limits')[1]['values'], {'memory': '', 'cpu': ''})
        self.assertEqual(self.call('PUT', 'ops/apps/demo/limits', {'memory': '1Gi', 'cpu': '500m'})[0], 202)
        self.finish_ops()
        try:
            self.assertEqual(self.call('GET', 'ops/apps/demo')[1]['values']['limits'], 'memory 1Gi, cpu 500m')
        finally:
            self.call('PUT', 'ops/apps/demo/limits', {'memory': '', 'cpu': ''})
            self.finish_ops()

    def test_series_reads_answer_the_kind(self):
        """1.45: a series read is {state, detail, start, end, step, series}; a gap is a missing
        point and no data has none, never a 0; off says why and carries nothing."""
        _, demo = self.call('GET', 'ops/apps/demo/metrics')
        self.assertEqual(hc.series_errors(demo), [])
        mem = next(x for x in demo['series'] if x['id'] == 'memory')
        self.assertTrue(any(b[0] - a[0] > demo['step'] for a, b in zip(mem['points'], mem['points'][1:])))
        self.assertEqual(next(x for x in demo['series'] if x['id'] == 'probe')['points'], [])
        _, pad = self.call('GET', 'ops/apps/pad/metrics')
        self.assertEqual((pad['state'], pad['series'], hc.series_errors(pad)), ('off', [], []))
        self.assertEqual(self.call('GET', 'ops/apps/demo/metrics', user='bob')[0], 404)
        one = lambda **k: {**demo, 'series': [{**demo['series'][0], **k}]}
        bad = [
            {**demo, 'state': 'fine'},
            {**pad, 'detail': ''},                                              # off says why
            {**pad, 'series': demo['series']},                                  # off carries nothing
            one(state='no data'),                                               # no data has no points
            one(points=[]),                                                     # empty is no data
            one(points=demo['series'][0]['points'][::-1]),                      # ascending
            one(points=[[demo['start'] - 60, 1]]),                              # inside the window
            one(points=[[demo['start'], None]]),                                # a missing value is no point
            one(points=[[demo['start'] + i, 1] for i in range(500)]),           # at most one per step
            {**demo, 'series': demo['series'][:1] * 2},                         # an id twice
            one(title='CPU'),                                                   # a text per language
        ]
        for i, b in enumerate(bad):
            self.assertTrue(hc.series_errors(b), i)

    def test_menu_errors_catches_the_rules(self):
        ok = {'id': 'a', 'title': {'en': 'A'}, 'kind': 'group', 'children': []}
        cases = [
            {**ok, 'load': 'x'},                                                       # children and load
            {**ok, 'children': [{'id': 'b/c', 'title': {'en': 'C'}, 'kind': 'log', 'read': 'x'}]},  # not under a
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'log'},                             # needs read
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'log', 'read': 'x', 'form': []},     # takes no form
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'log', 'read': 'x/{other}'},         # placeholder
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'form', 'submit': {'method': 'POST', 'path': 'x'},
             'form': [{'key': 'k', 'type': 'secret', 'label': 'K', 'ref': 'llm'}]},      # ref on an input (1.24)
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'form', 'submit': {'method': 'POST', 'path': 'x'},
             'form': [], 'once': 'value', 'poll': True},                               # once and poll
            {'id': 'a', 'title': {'en': 'A'}, 'kind': 'resource', 'list': 'x',
             'actions': [{'id': 'd', 'label': {'en': 'D'}, 'method': 'POST', 'path': 'x'}]},  # no {id}
        ]
        for c in cases:
            with self.subTest(c=c):
                self.assertTrue(hc.menu_errors({'schema': 'hm-menu/1', 'sections': [c]}))
        twice = {'schema': 'hm-menu/1', 'sections': [ok, ok]}
        self.assertTrue(hc.menu_errors(twice))
        self.assertEqual(hc.menu_errors({'schema': 'hm-menu/1', 'sections': [ok]}), [])

    def test_app_menu_errors_catches_the_1_71_rules(self):
        t = {'en': 'x'}
        form = lambda *inputs, **k: {'id': 'f', 'title': t, 'kind': 'form', 'submit': {'method': 'POST', 'path': 'm/f'},
                                     'form': list(inputs), **k}
        f = {'key': 'archive', 'type': 'file', 'label': 'A', 'accepts': ['application/zip'], 'max_bytes': 10}
        ok = lambda *n: hc.app_menu_errors({'children': list(n)})
        self.assertEqual(ok(form(f, {'key': 'note', 'type': 'string', 'label': 'N'})), [])
        bad = {'settings': ok({'id': 's', 'title': t, 'kind': 'settings', 'schema': 'a', 'config': 'b'}),
               'poll': ok(form(poll=True)),
               'app': ok({'id': 'r', 'title': t, 'kind': 'facts', 'read': 'x/{app}', 'fields': []}),
               'body key': ok(form(f, {'key': 'body', 'type': 'string', 'label': 'B'})),
               'default': ok(form({**f, 'default': 'x'})),
               'accepts off file': ok(form({'key': 'n', 'type': 'string', 'label': 'N', 'accepts': ['a/b']})),
               'parent': ok({'id': 'g', 'title': t, 'kind': 'group', 'children': [{'id': 'h/x', 'title': t, 'kind': 'log', 'read': 'l'}]}),
               'shape': hc.app_menu_errors({'sections': []})}
        for what, errs in bad.items():
            self.assertTrue(errs, what)

    def test_app_menu_place_top_level_only(self):
        """2.1: `place` puts a top-level node in plugins or App specifics; a child follows its parent."""
        t = {'en': 'x'}
        log = lambda **k: {'id': 'g/l', 'title': t, 'kind': 'log', 'read': 'l', **k}
        group = lambda child, **k: {'id': 'g', 'title': t, 'kind': 'group', 'children': [child], **k}
        self.assertEqual(hc.app_menu_errors({'children': [group(log(), place='plugins')]}), [])
        self.assertEqual(hc.app_menu_errors({'children': [{**log(), 'id': 'l', 'place': 'app'}]}), [])
        self.assertTrue(hc.app_menu_errors({'children': [group(log(place='plugins'))]}))
        self.assertTrue(hc.app_menu_errors({'children': [group(log(), place='elsewhere')]}))
        for p in ('status', 'observability'):   # 2.2
            self.assertEqual(hc.app_menu_errors({'children': [group(log(), place=p)]}), [])

    def test_commands_and_link_2_7(self):
        """2.7: `commands` on a facts and a resource act on the node (no {id}); `link` opens an
        HMC page, in HMC's menu only."""
        t = {'en': 'x'}
        cmd = lambda **k: {'id': 'go', 'label': t, 'method': 'POST', 'path': 'x/go', **k}
        facts = lambda *c: {'id': 'a', 'title': t, 'kind': 'facts', 'read': 'r', 'fields': [], 'commands': list(c)}
        res = lambda *c: {'id': 'a', 'title': t, 'kind': 'resource', 'list': 'l', 'commands': list(c)}
        link = lambda **k: {'id': 'a', 'title': t, 'kind': 'link', 'href': '/_hmc/audit', **k}
        errs = lambda n: hc.menu_errors({'schema': 'hm-menu/1', 'sections': [n]})
        self.assertEqual(errs(facts(cmd(), cmd(id='stop', confirm={'word': 'stop', 'label': t}, poll=True))), [])
        self.assertEqual(errs(res(cmd(form=[{'key': 'k', 'type': 'string', 'label': 'K'}]))), [])
        bad = {
            'command names {id}': facts(cmd(path='x/{id}/go')),
            'command id twice': res(cmd(), cmd()),
            'command once and poll': res(cmd(once='value', poll=True)),
            'commands on a form': {'id': 'a', 'title': t, 'kind': 'form', 'submit': {'method': 'POST', 'path': 'x'},
                                   'form': [], 'commands': [cmd()]},
            'commands on a log': {'id': 'a', 'title': t, 'kind': 'log', 'read': 'x', 'commands': [cmd()]},
            'link href with a scheme': link(href='https://x'),
            'link href outside _hmc': link(href='/other/page'),
            'link needs href': {'id': 'a', 'title': t, 'kind': 'link'},
            'link takes no read': link(read='x'),
            'link sub names {x}': link(sub='n/{x}'),
        }
        for what, n in bad.items():
            self.assertTrue(errs(n), what)
        self.assertEqual(errs(link()), [])
        self.assertEqual(errs(link(sub='audit/count')), [])
        self.assertTrue(hc.app_menu_errors({'children': [link()]}))                      # not in an app's menu
        self.assertTrue(hc.app_menu_errors({'children': [facts(cmd(poll=True))]}))        # no poll in an app's
        self.assertTrue(hc.app_menu_errors({'children': [facts(cmd(path='x/{app}/go'))]}))
        self.assertEqual(hc.app_menu_errors({'children': [facts(cmd()), {**res(cmd()), 'id': 'b'}]}), [])

    def test_open_command_2_13(self):
        """2.13: one form command of a facts node may be drawn open; never a confirm, a resource's or an item's."""
        t = {'en': 'x'}
        form = [{'key': 'k', 'type': 'string', 'label': 'K'}]
        cmd = lambda i='save', **k: {'id': i, 'label': t, 'method': 'POST', 'path': f'x/{i}', **k}
        facts = lambda *c: {'id': 'a', 'title': t, 'kind': 'facts', 'read': 'r', 'fields': [], 'commands': list(c)}
        errs = lambda n: hc.menu_errors({'schema': 'hm-menu/1', 'sections': [n]})
        self.assertEqual(errs(facts(cmd(form=form, open=True), cmd('show', once='password'))), [])
        bad = {
            'open without a form': facts(cmd(open=True)),
            'open with confirm': facts(cmd(form=form, open=True, confirm={'word': 'go', 'label': t})),
            'open twice': facts(cmd(form=form, open=True), cmd('two', form=form, open=True)),
            'open on a resource': {'id': 'a', 'title': t, 'kind': 'resource', 'list': 'l',
                                   'commands': [cmd(form=form, open=True)]},
            'open on an item action': {'id': 'a', 'title': t, 'kind': 'resource', 'list': 'l',
                                       'actions': [cmd(path='x/{id}/go', form=form, open=True)]},
        }
        for what, n in bad.items():
            self.assertTrue(errs(n), what)

    def test_section_2_9(self):
        """2.9: `section` captions a node of HMC's menu, a text per language; an app's menu takes none."""
        t = {'en': 'x'}
        grp = lambda **k: {'id': 'a', 'title': t, 'kind': 'group', 'children': [
            {'id': 'a/b', 'title': t, 'kind': 'log', 'read': 'r', 'section': {'en': 'Run by HMC'}},
            {'id': 'a/c', 'title': t, 'kind': 'log', 'read': 'r', **k}]}
        errs = lambda n: hc.menu_errors({'schema': 'hm-menu/1', 'sections': [n]})
        self.assertEqual(errs(grp(section={'en': 'HMArchive', 'de': 'HMArchive'})), [])
        self.assertTrue(errs(grp(section='HMArchive')))                # a text, not a string
        self.assertTrue(errs(grp(section={})))
        log = {'id': 'b', 'title': t, 'kind': 'log', 'read': 'r'}
        self.assertEqual(hc.app_menu_errors({'children': [log]}), [])
        self.assertTrue(hc.app_menu_errors({'children': [{**log, 'section': t}]}))

    def test_filters_and_app_link_2_10(self):
        """2.10: a resource's `filters` (two at least, ids once) and an app's own `link`, relative."""
        t = {'en': 'x'}
        res = lambda *f: {'id': 'a', 'title': t, 'kind': 'resource', 'list': 'l', 'filters': list(f)}
        f = lambda i: {'id': i, 'label': {'en': i}}
        errs = lambda n: hc.menu_errors({'schema': 'hm-menu/1', 'sections': [n]})
        self.assertEqual(errs(res(f('open'), f('all'))), [])
        self.assertTrue(errs(res(f('open'))))
        self.assertTrue(errs(res(f('open'), f('open'))))
        self.assertTrue(errs({**res(f('a'), f('b')), 'kind': 'log', 'read': 'r'}))
        link = lambda h: {'id': 'b', 'title': t, 'kind': 'link', 'href': h}
        self.assertEqual(hc.app_menu_errors({'children': [link('ops'), {**link('ops/x?y=1'), 'id': 'c'}]}), [])
        for h in ('/_hmc/audit', '/ops', 'https://x/ops', '//x/ops'):
            self.assertTrue(hc.app_menu_errors({'children': [link(h)]}), h)
        self.assertTrue(errs({**link('ops'), 'id': 'a'}))                 # HMC's own link stays /_hmc/
        facts = lambda *c: {'id': 'a', 'title': t, 'kind': 'facts', 'read': 'r', 'fields': [], 'children': list(c)}
        self.assertEqual(errs(facts({**res(f('o'), f('p')), 'id': 'a/p'}, {'id': 'a/l', 'title': t, 'kind': 'log', 'read': 'x'})), [])
        self.assertTrue(errs(facts({'id': 'a/g', 'title': t, 'kind': 'group', 'children': []})))
        self.assertTrue(errs(facts({**res(), 'id': 'b'})))                # a child's id under the node's

    def test_set_and_lines_inputs_validate(self):
        """1.36: set and lines are menu-form inputs; the declarations that break the text are refused."""
        def form(*inputs):
            n = {'id': 'a', 'title': {'en': 'A'}, 'kind': 'form', 'submit': {'method': 'PUT', 'path': 'x'},
                 'form': list(inputs)}
            return hc.menu_errors({'schema': 'hm-menu/1', 'sections': [n]})
        s = lambda **k: {'key': 'days', 'type': 'set', 'label': 'Days', 'choices': ['mon', 'tue', 'wed'], **k}
        l = lambda **k: {'key': 'sites', 'type': 'lines', 'label': 'Sites', **k}
        self.assertEqual(form(s(), l()), [])
        self.assertEqual(form(s(default=['mon', 'wed'], choices_labels={'mon': 'Monday'}),
                              l(max=3, default=['a.test', 'b.test'])), [])
        self.assertEqual(form(s(default=[]), l(default=[])), [])
        self.assertEqual(form(s(tree=True, choices=['a', 'a/b', 'a/b/c'])), [])   # 2.16
        bad = {
            'set without choices': s(choices=[]),
            'set choices once only': s(choices=['mon', 'mon']),
            'set default not a list': s(default='mon'),
            'set default not a choice': s(default=['fri']),
            'set default twice': s(default=['mon', 'mon']),
            'set default out of order': s(default=['wed', 'mon']),
            'set label for no choice': s(choices_labels={'fri': 'Friday'}),
            'set max': s(max=2),
            'tree on lines': l(tree=True),
            'tree not a bool': s(tree='yes'),
            'lines with choices': l(choices=['a']),
            'lines max zero': l(max=0),
            'lines max not an int': l(max='2'),
            'lines default not a list': l(default='a'),
            'lines default empty line': l(default=['a', ' ']),
            'lines default with a break': l(default=['a\nb']),
            'lines default over max': l(max=1, default=['a', 'b']),
            'string with a list default': {'key': 'k', 'type': 'string', 'label': 'K', 'default': ['a']},
            'int with max': {'key': 'k', 'type': 'int', 'label': 'K', 'max': 3},
            'unknown key': l(extra=1),
        }
        for name, x in bad.items():
            with self.subTest(name):
                self.assertTrue(form(x), name)
        # an action and a create take them too
        act = {'id': 'a', 'title': {'en': 'A'}, 'kind': 'resource', 'list': 'x', 'create':
               {'submit': {'method': 'POST', 'path': 'x'}, 'form': [s(), l()]}}
        self.assertEqual(hc.menu_errors({'schema': 'hm-menu/1', 'sections': [act]}), [])

    def test_blocklist_form_answers_the_set_and_lines_rules(self):
        """1.36: the mock's demo form is valid, and HMC's 400s write nothing."""
        _, demo = self.call('GET', 'menu/apps/demo')
        node = next(n for n in walk(demo['children']) if n['id'] == 'apps/hm/demo/blocklist')
        self.assertEqual({x['type'] for x in node['form']}, {'set', 'lines'})
        self.assertEqual(hc.menu_children_errors(demo, 'apps/hm/demo'), [])
        path = 'registry/demo/blocklist'
        st, before = self.call('GET', path)
        self.assertEqual(st, 200)
        self.assertEqual(self.call('GET', path, user='bob')[0], 404)
        for body in ({'days': 'mon', 'sites': []},                       # wrong shape
                     {'days': ['mon'], 'sites': 'a'},
                     {'days': ['mon'], 'sites': [1]},
                     {'days': ['mon', 'mon'], 'sites': []},              # not distinct
                     {'days': ['fri', 'xyz'], 'sites': []},              # not a choice
                     {'days': ['tue', 'mon'], 'sites': []},              # not in the order of choices
                     {'days': ['mon'], 'sites': ['']},                   # an empty line
                     {'days': ['mon'], 'sites': ['a\nb']},               # a line break
                     {'days': ['mon'], 'sites': list('abcdef')}):        # over max
            with self.subTest(body=body):
                self.assertEqual(self.call('PUT', path, body)[0], 400)
                self.assertEqual(self.call('GET', path), (200, before))
        st, got = self.call('PUT', path, {'days': ['mon', 'sun'], 'sites': list('abcde')})
        self.assertEqual((st, got['values']), (200, {'days': ['mon', 'sun'], 'sites': list('abcde')}))
        self.assertEqual(self.call('GET', path)[1], got)
        self.call('PUT', path, before['values'])


if __name__ == '__main__':
    unittest.main()
