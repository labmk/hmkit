"""Portable classify basis and all pages, contract §11. Synthetic data only."""
import copy
import hashlib
import http.client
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

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / 'tools'))
import hmcontract
import hmtoken

RULES = [{'id': 'art', 'prompts': ['paintings'], 'examples': ['hm://demo/note/1']}]
ZS = {'art': {'model': 'test-model', 'method': 'zero-shot', 'scales': {}}}
FS = {'art': {'model': 'test-model', 'method': 'few-shot', 'scales': {},
              'example_centroid': [1.0, 0.0], 'other_centroid': [0.0, 1.0]}}


def load_mock():
    loader = importlib.machinery.SourceFileLoader('classify_mock', str(KIT / 'tools/mock-hmc'))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class BasisValidation(unittest.TestCase):
    def test_valid_methods_and_legacy_single(self):
        self.assertFalse(hmcontract.classify_request_errors({'uri': 'hm://demo/note/1', 'rulesets': RULES}))
        for basis in (ZS, FS, {'art': {**FS['art'], 'method': 'combined', 'scales': {'zero_shot': .2, 'few_shot': .3}}}):
            self.assertFalse(hmcontract.classify_request_errors({'all': True, 'rulesets': RULES, 'basis': basis}))

    def test_malformed_basis_is_rejected(self):
        cases = [None, {}, {'wrong': ZS['art']}, {'art': None}]
        for field, value in [('method', 'unknown'), ('model', ''), ('scales', []),
                             ('example_centroid', [float('nan'), 0]), ('example_centroid', [True, 0]),
                             ('example_centroid', [0, 0]), ('other_centroid', [0]),
                             ('example_centroid', [10 ** 1000, 0]),
                             ('other_centroid', [0] * 4097), ('scales', {'few_shot': 0})]:
            cases.append({'art': {**FS['art'], field: value}})
        cases += [{'art': {**ZS['art'], 'example_centroid': [1, 0]}},
                  {'art': {**FS['art'], 'method': 'combined', 'scales': {'zero_shot': 1, 'few_shot': float('inf')}}}]
        for basis in cases:
            with self.subTest(basis=basis):
                self.assertTrue(hmcontract.classify_request_errors({'all': True, 'rulesets': RULES, 'basis': basis}))
        self.assertTrue(hmcontract.classify_basis_errors(FS, ['art'], model='different'))

    def test_bounds_and_response_invariants(self):
        for patch in ({'limit': 0}, {'limit': 501}, {'limit': True}, {'all': False},
                      {'after': 'bad/id'}, {'uri': 'hm://demo/note/1'}, {'rulesets': RULES * 2},
                      {'rulesets': [{'id': 'x', 'prompts': ['x' * (2 * 1024 * 1024)]}]}):
            self.assertTrue(hmcontract.classify_request_errors({'all': True, 'rulesets': RULES, **patch}))
        item = {'from': {'app': 'demo', 'uri': 'hm://demo/note/2', 'label': 'two'},
                'sha256': 'a' * 64, 'scores': {'art': .5}}
        body = {'items': [item], 'basis': FS, 'model': 'test-model', 'next': None,
                'total': 3, 'scored': 2, 'missing': 1}
        self.assertFalse(hmcontract.classify_all_errors(body, ['art'], 'demo', 1))
        for patch in ({'missing': 0}, {'next': '3'}, {'items': [item, item]},
                      {'items': [{**item, 'sha256': 'A' * 64}]},
                      {'items': [{**item, 'scores': {'art': float('nan')}}]},
                      {'items': [{**item, 'scores': {'other': 0}}]}, {'scored': True},
                      {'items': [], 'total': 0, 'scored': 0, 'missing': 0}):
            self.assertTrue(hmcontract.classify_all_errors({**body, **patch}, ['art'], 'demo', 1))
        # 1.49: an item names the labels it carries, so a label rule's measurement has positives
        self.assertFalse(hmcontract.classify_all_errors({**body, 'items': [{**item, 'labels': ['food']}]}, ['art'], 'demo', 1))
        for bad in ('food', ['food', 'food'], ['Food'], [1]):
            self.assertTrue(hmcontract.classify_all_errors({**body, 'items': [{**item, 'labels': bad}]}, ['art'], 'demo', 1))
        later = {**item, 'from': {**item['from'], 'uri': 'hm://demo/note/10'}}
        self.assertFalse(hmcontract.classify_all_errors({**body, 'items': [item, later]}, ['art'], 'demo', 2))
        self.assertTrue(hmcontract.classify_all_errors({**body, 'items': [later, item]}, ['art'], 'demo', 2))
        self.assertTrue(hmcontract.classify_all_errors(body, ['art'], 'demo', 1, after='2'))

    def test_rule_limit_and_basis_score_ids(self):
        rules = [{'id': f'r{i}', 'prompts': ['paintings']} for i in range(16)]
        self.assertFalse(hmcontract.classify_request_errors({'all': True, 'rulesets': rules, 'limit': 500}))
        self.assertTrue(hmcontract.classify_request_errors({'all': True, 'rulesets': rules + [{'id': 'extra', 'prompts': ['x']}]}))
        self.assertTrue(hmcontract.classify_errors({'model': 'test-model', 'basis': FS, 'scores': {'wrong': .5}}))
        for method in ('zero-shot', 'combined'):
            basis = {'art': ZS['art'] if method == 'zero-shot' else {
                **FS['art'], 'method': method, 'scales': {'zero_shot': 1, 'few_shot': 1}}}
            self.assertTrue(hmcontract.classify_request_errors({
                'all': True, 'rulesets': [{'id': 'art', 'examples': ['hm://demo/note/1']}], 'basis': basis}))

    def test_no_vectors_coverage(self):
        body = {'error': 'no usable vectors', 'code': 'no_vectors', 'model': 'test-model',
                'total': 3, 'scored': 0, 'missing': 3}
        self.assertFalse(hmcontract.classify_no_vectors_errors(body))
        for patch in ({'scored': 1}, {'missing': 0}, {'total': True}, {'model': ''}, {'error': ''}):
            self.assertTrue(hmcontract.classify_no_vectors_errors({**body, **patch}))


class ClassifyAll(unittest.TestCase):
    def setUp(self):
        self.mock = load_mock()
        for iid, text in [('2', 'ordinary family document'), ('10', 'paintings in a gallery')]:
            self.mock.DEMO_ITEMS[iid] = {'label': text, 'text': text, 'sha256': hashlib.sha256(text.encode()).hexdigest(),
                                         'owner': 'alice', 'shared': True}
        self.mock.APP_VALUES['ai_embed'] = {'backend': 'onnx', 'model': 'test-model'}
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), self.mock.H)
        self.server.daemon_threads = True
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        self.server.aud = self.base
        self.server.direct_host = f'127.0.0.1:{self.server.server_port}'
        self.server.test_control = False
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
        self.gov = hmtoken.issue(self.mock.SEED, self.mock.KID, iss=self.mock.ISS,
                                aud=self.base, sub=self.mock.GOVERNOR_SUB)
        self.person = hmtoken.issue(self.mock.SEED, self.mock.KID, iss=self.mock.ISS,
                                   aud=self.base, sub='alice')

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def oversized(self):
        """The status for a body one byte over the limit, read without sending it (hmkit#383).
        The app refuses on Content-Length before reading, so sending the whole body raced its
        close: urllib got a broken pipe or a reset instead of the 413, on macOS and in CI. Only
        the headers go; a server that waits for the body instead of refusing times out here,
        and one that answers anything else returns that status, so both still fail."""
        conn = http.client.HTTPConnection(self.base.split('//')[1], timeout=5)
        try:
            conn.putrequest('POST', '/demo/api/v1/classify')
            conn.putheader('Authorization', 'Bearer ' + self.gov)
            conn.putheader('Content-Type', 'application/json')
            conn.putheader('Content-Length', str(hmcontract.CLASSIFY_MAX_BYTES + 1))
            conn.endheaders()
            return conn.getresponse().status
        finally:
            conn.close()

    def call(self, body, token='governor', ct='application/json'):
        tok = self.gov if token == 'governor' else token
        headers = {'Content-Type': ct}
        if tok: headers['Authorization'] = 'Bearer ' + tok
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        req = urllib.request.Request(self.base + '/demo/api/v1/classify', data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as r: return r.status, json.load(r)
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read())

    def test_auth_and_bounds(self):
        body = {'all': True, 'rulesets': RULES}
        self.assertEqual(self.call(body, token=None)[0], 401)
        # Prove this fixture authenticates as a person before checking authorization.
        request = urllib.request.Request(self.base + '/demo/api/v1/search?q=paintings',
                                         headers={'Authorization': 'Bearer ' + self.person})
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 200)
        self.assertEqual(self.call(body, token=self.person)[0], 403)
        wrong_issuer = hmtoken.issue(self.mock.SEED, self.mock.KID, iss='foreign-issuer',
                                    aud=self.base, sub='alice')
        self.assertEqual(self.call(body, token=wrong_issuer)[0], 401)
        self.assertEqual(self.call(body, ct='text/plain')[0], 415)
        self.assertEqual(self.oversized(), 413)
        for patch in ({'limit': 0}, {'after': 'bad/id'}, {'after': 'not-a-demo-id'}, {'uri': 'hm://demo/note/1'}):
            self.assertEqual(self.call({**body, **patch})[0], 400)
        self.mock.APP_VALUES['ai_embed'] = {**self.mock.APP_VALUES['ai_embed'], 'backend': 'none'}
        self.assertEqual(self.call(body)[0], 409)

    def test_numeric_pages_gaps_end_and_items_added_mid_run(self):
        req = {'all': True, 'rulesets': RULES, 'limit': 1}
        st, first = self.call(req)
        self.assertEqual(st, 200)
        self.assertEqual(first['next'], '1')
        self.assertFalse(hmcontract.classify_all_errors(first, ['art'], 'demo', 1))
        self.mock.DEMO_ITEMS['11'] = {**self.mock.DEMO_ITEMS['10'], 'label': 'added later'}
        ids = ['1']
        page = first
        while page['next'] is not None:
            st, page = self.call({**req, 'after': page['next'], 'basis': first['basis']})
            self.assertEqual(st, 200)
            self.assertEqual(page['basis'], first['basis'])
            ids.extend(i['from']['uri'].rsplit('/', 1)[1] for i in page['items'])
        self.assertEqual(ids, ['1', '2', '10', '11'])
        self.assertEqual(self.call({**req, 'after': '99', 'basis': first['basis']})[1]['items'], [])
        self.assertEqual(self.call({**req, 'after': '3', 'basis': first['basis']})[1]['items'][0]['from']['uri'], 'hm://demo/note/10')

    def test_portable_few_shot_basis_survives_missing_source_examples(self):
        rules = [{'id': 'art', 'examples': ['hm://demo/note/1']}]
        st, source = self.call({'all': True, 'rulesets': rules})
        self.assertEqual(st, 200)
        self.assertEqual(source['basis']['art']['method'], 'few-shot')
        wanted = next(i['scores'] for i in source['items'] if i['from']['uri'].endswith('/10'))
        # A target/stress deployment holds neither the source example nor its background.
        del self.mock.DEMO_ITEMS['1']
        del self.mock.DEMO_ITEMS['2']
        st, pool = self.call({'all': True, 'rulesets': rules, 'basis': source['basis']})
        self.assertEqual((st, pool['items'][0]['scores']), (200, wanted))
        st, live = self.call({'uri': 'hm://demo/note/10', 'rulesets': rules, 'basis': source['basis']})
        self.assertEqual((st, live['scores'], live['basis']), (200, wanted, source['basis']))
        self.assertEqual(self.call({'all': True, 'rulesets': rules})[1]['code'], 'no_examples')

    def test_zero_shot_and_combined_basis_are_used_verbatim(self):
        for basis in (ZS, {'art': {**FS['art'], 'method': 'combined', 'scales': {'zero_shot': 2, 'few_shot': .5}}}):
            st, pool = self.call({'all': True, 'rulesets': RULES, 'basis': basis})
            self.assertEqual(st, 200)
            self.assertEqual(pool['basis'], basis)
            for item in pool['items']:
                st, one = self.call({'uri': item['from']['uri'], 'rulesets': RULES, 'basis': basis})
                self.assertEqual((st, one['scores']), (200, item['scores']))
        # Foreign examples cannot silently change the source's zero-shot method.
        foreign = [{'id': 'art', 'prompts': ['paintings'], 'examples': ['hm://foreign/note/1']}]
        entry = self.call({'all': True, 'rulesets': foreign})[1]['basis']['art']
        self.assertEqual(entry, ZS['art'])
        # Independent arithmetic, not simply all/single implementations agreeing.
        st, one = self.call({'uri': 'hm://demo/note/1', 'rulesets': RULES, 'basis': FS})
        x = self.mock.demo_classify_vector(self.mock.DEMO_ITEMS['1']['text'])
        self.assertAlmostEqual(one['scores']['art'], x[0] - x[1], places=7)

    def test_partial_and_zero_vector_coverage(self):
        req = {'all': True, 'rulesets': RULES}
        self.mock.DEMO_CLASSIFY_MISSING.add('2')
        st, pool = self.call(req)
        self.assertEqual((st, pool['total'], pool['scored'], pool['missing']), (200, 3, 2, 1))
        self.assertNotIn('hm://demo/note/2', [i['from']['uri'] for i in pool['items']])
        st, single = self.call({'uri': 'hm://demo/note/2', 'rulesets': RULES})
        self.assertEqual((st, single['code']), (409, 'no_vectors'))
        self.mock.DEMO_CLASSIFY_MISSING.update(self.mock.DEMO_ITEMS)
        st, empty = self.call(req)
        self.assertEqual((st, empty['code'], empty['total'], empty['scored'], empty['missing']), (409, 'no_vectors', 3, 0, 3))
        self.mock.DEMO_ITEMS.clear()
        st, empty = self.call(req)
        self.assertEqual((st, empty['total'], empty['scored'], empty['missing']), (409, 0, 0, 0))

    def test_model_dimension_and_legacy_single(self):
        req = {'all': True, 'rulesets': RULES, 'basis': FS}
        wrong = copy.deepcopy(FS)
        wrong['art']['model'] = 'another-model'
        self.assertEqual(self.call({**req, 'basis': wrong})[1]['code'], 'basis_model_mismatch')
        wrong = copy.deepcopy(FS)
        wrong['art'].update(example_centroid=[1], other_centroid=[0])
        self.assertEqual(self.call({**req, 'basis': wrong})[0], 400)
        st, old = self.call({'uri': 'hm://demo/note/1', 'rulesets': RULES})
        self.assertEqual(st, 200)
        self.assertEqual(set(old), {'model', 'scores'})
        self.assertFalse(hmcontract.classify_errors(old, ['art']))

    def test_checker_rejects_divergent_single_score(self):
        report = hmcontract.Report('classify')
        doc = {'contract': '1.32', 'app': 'demo', 'entities': ['note'], 'classify': 'api/v1/classify'}
        hmcontract.routing(self.base + '/demo/', doc, report, token=self.person, gov=self.gov)
        check = 'classify all and single use the same source basis'
        row = next(r for r in report.rows if r[1] == check)
        self.assertEqual(row[0], 'PASS')
        original = self.mock.demo_classify_score
        def divergent(iid, rulesets, basis):
            result = original(iid, rulesets, basis)
            # Change only the live call by altering the scorer via a wrapper below.
            return {k: v + 1 for k, v in result.items()}
        classify = self.mock.demo_classify
        def broken(body):
            if 'uri' not in body: return classify(body)
            self.mock.demo_classify_score = divergent
            try: return classify(body)
            finally: self.mock.demo_classify_score = original
        self.mock.demo_classify = broken
        report = hmcontract.Report('broken')
        hmcontract.routing(self.base + '/demo/', doc, report, token=self.person, gov=self.gov)
        self.assertEqual(next(r for r in report.rows if r[1] == check)[0], 'FAIL')

    def test_checker_rejects_page_overlap_and_basis_drift(self):
        classify = self.mock.demo_classify
        doc = {'contract': '1.32', 'app': 'demo', 'entities': ['note'], 'classify': 'api/v1/classify'}
        for defect in ('overlap', 'basis'):
            def broken(body):
                if body.get('after') and defect == 'overlap':
                    return classify({k: v for k, v in body.items() if k != 'after'})
                st, result = classify(body)
                if body.get('after') and st == 200 and defect == 'basis':
                    result['basis'] = copy.deepcopy(result['basis'])
                    result['basis']['probe'] = {**FS['art'], 'method': 'few-shot'}
                return st, result
            self.mock.demo_classify = broken
            report = hmcontract.Report(defect)
            hmcontract.routing(self.base + '/demo/', doc, report, token=self.person, gov=self.gov)
            row = next(r for r in report.rows if r[1] == 'classify all resumes after the last item id')
            self.assertEqual(row[0], 'FAIL', defect)

    def test_checker_rejects_fabricated_no_vectors_coverage(self):
        classify = self.mock.demo_classify
        self.mock.DEMO_CLASSIFY_MISSING.update(self.mock.DEMO_ITEMS)
        def broken(body):
            st, result = classify(body)
            if result.get('code') == 'no_vectors': result['missing'] = 0
            return st, result
        self.mock.demo_classify = broken
        report = hmcontract.Report('coverage')
        doc = {'contract': '1.32', 'app': 'demo', 'entities': ['note'], 'classify': 'api/v1/classify'}
        hmcontract.routing(self.base + '/demo/', doc, report, token=self.person, gov=self.gov)
        row = next(r for r in report.rows if r[1] == 'classify no_vectors reports whole-app coverage')
        self.assertEqual(row[0], 'FAIL')


if __name__ == '__main__':
    unittest.main()
