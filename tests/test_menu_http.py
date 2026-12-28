"""Exercise the published mock's HTTP dispatcher, not just its internal route functions."""
import http.server
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
loader = importlib.machinery.SourceFileLoader('menu_http_mock', str(ROOT / 'tools/mock-hmc'))
mock = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(mock)


class MenuHTTP(unittest.TestCase):
    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), mock.H)
        self.origin = 'http://127.0.0.1:' + str(self.server.server_port)
        self.server.aud = self.origin
        self.server.direct_host = '127.0.0.1:' + str(self.server.server_port)
        self.server.test_control = False
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, route, token=None, body=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        req = urllib.request.Request(self.origin + '/_hmc/api/' + route,
                                     data=None if body is None else json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def token(self, user):
        status, result = self.request('login', body={'user': user, 'passphrase': user + '-pass'})
        self.assertEqual(status, 200)
        return result['access_token']

    def test_menu_and_models_reach_handlers_over_http(self):
        admin = self.token('alice')
        member = self.token('bob')
        for route in ['menu', 'menu/apps/demo', 'models/tier', 'models/config']:
            with self.subTest(route=route):
                self.assertEqual(self.request(route)[0], 401)
                status, result = self.request(route, admin)
                self.assertEqual(status, 200)
                if route == 'menu':
                    self.assertEqual(result['schema'], 'hm-menu/1')
                    status, result = self.request(route, member)
                    self.assertEqual(status, 200)
                    self.assertEqual([n['id'] for n in result['sections']], ['account'])
                else:
                    self.assertEqual(self.request(route, member)[0], 404)


class AppMenuHTTP(MenuHTTP):
    """1.71 §4 Menu, an app's own nodes: HMC draws them and proxies each call as the governor."""

    def setUp(self):
        super().setUp()
        mock.DEMO_CHATS.update({'c1': {'title': 'Family', 'approved': False}, 'c2': {'title': 'Kitchen', 'approved': True}})
        mock.DEMO_MENU_LOG.clear()

    def raw(self, route, token, data, ctype):
        req = urllib.request.Request(self.origin + '/_hmc/api/' + route, data=data, method='POST',
                                     headers={'Authorization': 'Bearer ' + token, 'Content-Type': ctype})
        try:
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def upload(self, token, name, ftype, data, note='n'):
        b = 'hmkitboundary'
        parts = [f'--{b}\r\nContent-Disposition: form-data; name="archive"; filename="{name}"\r\n'
                 f'Content-Type: {ftype}\r\n\r\n'.encode() + data + b'\r\n',
                 f'--{b}\r\nContent-Disposition: form-data; name="body"\r\nContent-Type: application/json\r\n\r\n'
                 f'{json.dumps({"note": note})}\r\n--{b}--\r\n'.encode()]
        return self.raw('registry/demo/app/api/v1/menu/import', token, b''.join(parts),
                        'multipart/form-data; boundary=' + b)

    def nodes(self, token):
        status, body = self.request('menu/apps/demo', token)
        self.assertEqual(status, 200)
        return {n['id']: n for n in walk(body['children'])}

    def test_app_nodes_are_drawn_prefixed_and_rewritten(self):
        import hmcontract as hc
        admin = self.token('alice')
        status, body = self.request('menu/apps/demo', admin)
        self.assertEqual(hc.menu_children_errors(body, 'apps/hm/demo'), [])
        nodes = self.nodes(admin)
        self.assertEqual(nodes['apps/hm/demo/menu/status']['read'], 'registry/{app}/app/api/v1/menu/status')
        approve = nodes['apps/hm/demo/menu/telegram/chats']['actions'][0]
        self.assertEqual(approve['path'], 'registry/{app}/app/api/v1/menu/chats/{id}/approve')
        self.assertEqual(hc.app_menu_errors(mock.demo_menu()), [])

    def test_reads_and_writes_reach_the_app_as_the_governor(self):
        admin = self.token('alice')
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status', admin)[1]['values']['chats'], '1')
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/chats/c1/approve', admin, {})[0], 200)
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status', admin)[1]['values']['chats'], '0')
        # the app writes who acted, from X-HM-Actor
        self.assertIn('alice approved c1', self.request('registry/demo/app/api/v1/menu/jobs', admin)[1]['lines'])

    def test_a_command_is_drawn_rewritten_and_forwarded(self):
        """2.7: a node's `commands` are named paths: HMC forwards them like an action."""
        admin = self.token('alice')
        cmd = self.nodes(admin)['apps/hm/demo/menu/telegram/chats']['commands'][0]
        self.assertEqual(cmd['path'], 'registry/{app}/app/api/v1/menu/chats/approve')
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/chats/approve', admin, {})[0], 200)
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status', admin)[1]['values']['chats'], '0')
        self.assertIn('alice approved all', self.request('registry/demo/app/api/v1/menu/jobs', admin)[1]['lines'])

    def test_only_an_admin_and_only_named_routes(self):
        admin, member = self.token('alice'), self.token('bob')
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status')[0], 401)
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status', member)[0], 404)
        self.assertEqual(self.request('registry/demo/app/api/v1/search?q=x', admin)[0], 404)
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/status', admin, {})[0], 404)   # a read is GET
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/chats/c1/x/approve', admin, {})[0], 404)

    def test_the_app_refuses_a_person_token(self):
        req = urllib.request.Request(self.origin + '/demo/api/v1/menu',
                                     headers={'Authorization': 'Bearer ' + self.token('alice')})
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=3)
        self.assertEqual(e.exception.code, 403)

    def test_confirm_is_checked_before_forwarding(self):
        admin = self.token('alice')
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/reset', admin, {})[0], 400)
        self.assertNotIn('alice reset', self.request('registry/demo/app/api/v1/menu/jobs', admin)[1]['lines'])
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/reset', admin, {'confirm': 'reset'})[0], 200)

    def test_file_input_is_multipart_and_checked(self):
        admin = self.token('alice')
        status, body = self.upload(admin, 'a.zip', 'application/zip', b'PK\x03\x04data', note='first')
        self.assertEqual((status, body['bytes'], body['note']), (200, 8, 'first'))
        self.assertEqual(self.upload(admin, 'a.txt', 'text/plain', b'x')[0], 400)
        self.assertEqual(self.upload(admin, 'big.zip', 'application/zip', b'0' * 1048577)[0], 400)
        self.assertEqual(self.request('registry/demo/app/api/v1/menu/import', admin, {'note': 'x'})[0], 400)

    def test_an_app_that_does_not_answer_adds_nothing(self):
        admin = self.token('alice')
        mock.TEST['app_menu_down'] = True
        try:
            nodes = self.nodes(admin)
            self.assertFalse([i for i in nodes if '/menu/' in i])
            self.assertIn('apps/hm/demo/configuration', nodes)
        finally:
            mock.TEST.pop('app_menu_down')


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get('children', []))
