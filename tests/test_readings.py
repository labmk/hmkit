"""spec.md §11 readings (2.32): the list an app answers."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import hmcontract as hc

ITEM = {"id": "7", "name": "a.pdf", "mime": "application/pdf", "state": "waiting"}


class Readings(unittest.TestCase):
    def test_the_list(self):
        body = {"hold": True, "waiting": 2, "items": [ITEM, dict(ITEM, id="8", state="failed", hint="invoice", taken=True)]}
        self.assertEqual(hc.readings_errors(body), [])
        self.assertEqual(hc.readings_errors({"hold": False, "waiting": 0, "items": []}), [])

    def test_out_of_shape_is_refused(self):
        for bad in (dict(ITEM, state="accepted"), dict(ITEM, id="a b"), dict(ITEM, name=""), dict(ITEM, taken=1),
                    dict(ITEM, text="x"), {"id": "7"}):
            self.assertTrue(hc.readings_errors({"hold": True, "waiting": 1, "items": [bad]}), bad)
        self.assertTrue(hc.readings_errors({"hold": True, "waiting": 2, "items": [ITEM, ITEM]}))
        self.assertTrue(hc.readings_errors({"hold": 1, "waiting": -1, "items": []}))

    def test_a_document_handed_in(self):
        ok = {"id": "7", "name": "a.pdf", "state": "waiting", "duplicate": False}
        self.assertEqual(hc.hand_errors(ok), [])
        self.assertEqual(hc.hand_errors(dict(ok, lease="L", until=1)), [])
        for bad in (dict(ok, lease="L"), dict(ok, duplicate=0), dict(ok, id="a b"), dict(ok, text="x"), {"id": "7"}):
            self.assertTrue(hc.hand_errors(bad), bad)


if __name__ == "__main__":
    unittest.main()
