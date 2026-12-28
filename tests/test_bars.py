from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ui'))
from bars import Bars


class Header(unittest.TestCase):
    def setUp(self):
        self.b = Bars(lambda n: f'<svg id="{n}"></svg>',
                      {'home': 'HMC', 'back': 'Back', 'sections': 'Sections', 'search': 'Search', 'close': 'Close', 'options': 'Options'})

    def test_what_a_page_leaves_out_is_not_there(self):
        h = self.b.header('HMX', sections=[('Only', '/', True, None)], subjects=[('One', '/1', True, None)])
        for part in ('class="pill"', 'class="subjects"', 'class="acts"', 'class="find"', 'id="select"', 'class="b back"'):
            self.assertNotIn(part, h)
        self.assertIn('data-hm-bar-slot', h)

    def test_sections_mark_the_current_one_and_count(self):
        h = self.b.header('HMX', sections=[('A', '/a', True, 3), ('B', '/b', False, 0)],
                          subjects=[('Now', '/', True, None), ('Sea', '/1', False, 4)])
        self.assertIn('<a href="/a" class="on" aria-current="page">A<span class="n">3</span></a><a href="/b">B</a>', h)
        self.assertIn('<a href="/1">Sea<span class="n">4</span></a>', h)

    def test_a_page_below_a_section_has_back_in_the_marks_place(self):
        h = self.b.header('Receipt', back='/papers')
        self.assertIn('<a class="b back" href="/papers"', h)
        self.assertNotIn('data-hm-bar-slot', h)

    def test_everything_a_person_wrote_is_escaped(self):
        bad = '<b>"&'
        b = self.b
        h = b.header(bad, bad, sections=[(bad, bad, True, None), (bad, bad, False, None)], subjects=[(bad, bad, True, None), (bad, bad, False, 2)],
                     subjects_label=bad, find=b.find('/s', bad, q=bad, close=bad, hidden=[('in', bad)]), select=b.select(bad, bad),
                     options=b.menu('filter', bad, b.link(bad, bad, on=True) + b.button(bad, move=bad)), corner=b.corner('add', bad, bad), offline=bad)
        self.assertNotIn('<b>', h)
        self.assertNotIn('"&"', h.replace('&quot;', ''))
        self.assertIn('?in=%3Cb%3E%22%26', h)


class Script(unittest.TestCase):
    def test_what_the_browser_keeps_is_named_after_the_install(self):
        js = (ROOT / 'ui/bars.js').read_text()
        self.assertIn("body.dataset.app+':place.'", js)
        self.assertNotRegex(js, r"(set|get)Item\(['\"]")


if __name__ == '__main__':
    unittest.main()
