import copy
import importlib.machinery
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
loader = importlib.machinery.SourceFileLoader('web_access_mock', str(ROOT / 'tools/mock-hmc'))
mock = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(mock)


class WebAccess(unittest.TestCase):
    def setUp(self):
        mock.WEB_ACCESS = {'demo': {'resource': 'demo', 'source_ranges': ['10.0.0.0/8'], 'revision': '0' * 64}}

    def call(self, method, route, body=None, user='alice'):
        return mock.hmc_person_api(method, '/_hmc/api/system/web-access' + route,
                                   {'sub': user}, body or {})

    def test_save_readback_stale_invalid_and_privileges(self):
        status, listing = self.call('GET', '')
        self.assertEqual(status, 200)
        row = copy.deepcopy(listing['resources'][0])
        values = ['100.64.0.0/10', 'fd7a:115c:a1e0::/48']
        body = {'source_ranges': values, 'revision': row['revision']}
        status, changed = self.call('PUT', '/demo', body)
        self.assertEqual((status, changed['source_ranges'], changed['state']), (200, values, 'written'))
        self.assertEqual(self.call('PUT', '/demo', body)[0], 409)
        for invalid in [[], ['bad'], ['10.0.0.1/8'], ['fd7a::/129'], [1]]:
            self.assertEqual(self.call('PUT', '/demo', {'source_ranges': invalid, 'revision': changed['revision']})[0], 400)
            self.assertEqual(self.call('GET', '')[1]['resources'][0]['source_ranges'], values)
        self.assertEqual(self.call('GET', '', user='bob')[0], 404)
        self.assertEqual(self.call('PUT', '/demo', body, user='bob')[0], 404)
        self.assertEqual(self.call('PUT', '/missing', body)[0], 400)
