import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import hmcontract as hc


class PreparedForms(unittest.TestCase):
    def setUp(self):
        self.action = {"id": "suggest", "label": {"en": "Suggest"}, "method": "PATCH",
                       "path": "api/items/{id}", "prepare": "api/items/{id}/proposal",
                       "form": [{"key": "description", "label": "Description", "type": "string"}]}
        self.doc = {"schema": "hm-views/1", "entities": [{"kind": "note", "title": {"en": "Notes"},
                    "list": {"path": "api/items"}, "detail": {"path": "api/items/{id}"},
                    "fields": [{"key": "description", "type": "text", "role": "title"}],
                    "layouts": ["list"], "actions": [self.action]}]}

    def test_only_item_forms_can_prepare(self):
        self.assertEqual(hc.views_errors(self.doc), [])
        for patch in ({"form": []}, {"many": True}, {"method": "DELETE"}, {"path": "api/items", "method": "POST"},
                      {"prepare": "api/items"}, {"prepare": "/api/items/{id}"},
                      {"prepare": "https://example.com/{id}"}, {"prepare": "api/{id}/{other}"}):
            with self.subTest(patch=patch):
                doc = copy.deepcopy(self.doc)
                doc["entities"][0]["actions"][0].update(patch)
                self.assertTrue(hc.views_errors(doc))

    def test_values_and_proposals_are_separate_and_typed(self):
        good = {"values": {"description": "Existing human text"},
                "proposals": {"description": "Model suggestion"}}
        self.assertEqual(hc.prepared_form_errors(good, self.action), [])
        self.assertEqual(hc.prepared_form_errors({"values": {}, "proposals": {}}, self.action), [])
        for body in ({"values": {}}, {"values": {}, "proposals": {}, "saved": True},
                     {"values": {"unknown": "x"}, "proposals": {}},
                     {"values": {"description": 2}, "proposals": {}},
                     {"values": {}, "proposals": {"description": 2}}):
            with self.subTest(body=body):
                self.assertTrue(hc.prepared_form_errors(body, self.action))

    def test_secret_and_nontext_proposals_are_rejected(self):
        for typ in ("secret", "int", "bool"):
            action = copy.deepcopy(self.action)
            action["form"][0]["type"] = typ
            self.assertTrue(hc.prepared_form_errors({"values": {}, "proposals": {"description": "x"}}, action))
        action["form"][0]["type"] = "secret"
        self.assertTrue(hc.prepared_form_errors({"values": {"description": "secret"}, "proposals": {}}, action))

    def test_typed_values(self):
        for typ, good, bad, extra in (
            ("int", 3, True, {}), ("bool", False, 0, {}),
            ("enum", "one", "two", {"choices": ["one"]}),
            ("date", "2028-02-29", "2026-02-29", {}),
            ("datetime", "2026-10-27T12:00:00+01:00", "2026-10-27T12:00:00", {})):
            action = copy.deepcopy(self.action)
            action["form"][0].update(type=typ, **extra)
            self.assertEqual(hc.prepared_form_errors({"values": {"description": good}, "proposals": {}}, action), [])
            self.assertTrue(hc.prepared_form_errors({"values": {"description": bad}, "proposals": {}}, action))
