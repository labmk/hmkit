import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import hmcontract as hc


class LocalizedInputs(unittest.TestCase):
    def errors(self, patch, *, localized=True):
        field = {"key": "entry", "type": "enum", "choices": ["ticket", "free"],
                 "label": "Entry", "help": "Choose one", **patch}
        return hc._form_errors([field], "$.action", localized=localized)

    def test_localized_inputs_and_plain_legacy_inputs(self):
        self.assertEqual(self.errors({}), [])
        self.assertEqual(self.errors({"labels": {"en": "Entry", "de": "Eintritt"},
                                      "helps": {"en": "Choose one"},
                                      "choices_texts": {"free": {"en": "Free"}}}), [])
        self.assertTrue(self.errors({"labels": {"en": "Entry"}}, localized=False))

    def test_rejects_mismatched_and_unknown_texts(self):
        for patch in ({"labels": {"en": "Another label"}}, {"helps": {"en": "Another help"}},
                      {"labels": {"de": "Eintritt"}}, {"helps": {"en": "Choose one", "de-DE": "Auswahl"}},
                      {"choices_texts": {"no": {"en": "Unknown choice"}}},
                      {"choices_texts": {"free": {"de": "Kostenlos"}}},
                      {"choices_texts": {"free": "Free"}},
                      {"type": "string", "choices_texts": {}}):
            with self.subTest(patch=patch):
                self.assertTrue(self.errors(patch))
