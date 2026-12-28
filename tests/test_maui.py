"""The MAUI examples draw the shipped icons, name only rules that exist, and keep one drawing of the bars."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "ui/maui.html").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "tools"))
import hmcontract

RULES = (ROOT / "design/maui.md").read_text(encoding="utf-8")


class Maui(unittest.TestCase):
    def test_icons_are_the_shipped_ones(self):
        drawn = json.loads(re.search(r"/\* ICONS \*/\nconst I=(\{.*\});\n/\* /ICONS \*/", PAGE).group(1))
        shipped = json.loads((ROOT / "ui/icons.json").read_text(encoding="utf-8"))["icons"]
        self.assertTrue(drawn)
        self.assertEqual(drawn, {k: shipped.get(k) for k in drawn})

    def test_rules_named_in_the_examples_exist_once(self):
        declared = re.findall(r"^\| \*\*(P\d+)\*\* \||^- \*\*([BLM]\d+) ", RULES, re.M)
        ids = [a or b for a, b in declared]
        self.assertEqual(len(ids), len(set(ids)))
        shown = PAGE.split("/* /ICONS */")[1]
        shown = re.sub(r"<(path|svg)[^>]*>", "", shown.split("const ROLE=")[1])
        self.assertEqual(set(re.findall(r"\b[PBLM]\d{1,2}\b", shown)) - set(ids), set())

    def test_names_fit_the_one_title_size(self):
        names = re.findall(r"\{n:'([^']+)'", PAGE)
        self.assertTrue(names)
        self.assertEqual([n for n in names if len(n) > 9], [])
        self.assertEqual(re.findall(r"\.name[^{}]* b\{[^}]*font-size:(\d+)px", PAGE), ["20"])

    def test_contract_check_refuses_a_longer_name(self):
        for doc, ok in (({"app": "hmarchivist", "name": "HMArchive"}, True), ({"app": "x", "name": "HMArchivist"}, False),
                        ({"app": "hmarchivist"}, False)):
            rep = hmcontract.Report("t"); hmcontract.product_name(doc, rep)
            self.assertEqual(rep.emit(True) == 0, ok, doc)


if __name__ == "__main__":
    unittest.main()
