"""tools/locale-check proven both ways: it bites on each US leak, and is quiet
on the European form and on the one formatter file."""
import os, subprocess, sys, tempfile, unittest

TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "locale-check")

BAD = {
    "a.vue": "{{ new Date(x).toLocaleString(getLocale()) }}",
    "b.ts": "new Intl.DateTimeFormat('en', {hour: 'numeric', hour12: true})",
    "c.swift": 'f.dateFormat = "h:mm a"',
    "d.kt": 'DateTimeFormatter.ofPattern("MM/dd/yyyy")',
    "e.js": "calendar({ firstDay: 0 })",
    "f.py": 'd.strftime("%I:%M %p")',
    "g.swift": "cal.firstWeekday = 1",
    "h.swift": "f.timeStyle = .short",
    "i.vue": '<input type="datetime-local" />',  # locale-check: ok, adversarial fixture
    "j.html": '<input type="date">',  # locale-check: ok, adversarial fixture
    "k.html": '<input type="time">',  # locale-check: ok, adversarial fixture
    "l.js": 'Intl.DateTimeFormat().resolvedOptions().timeZone; x.toLocaleString()',
}
GOOD = {
    "a.vue": "{{ formatDateTime(x, lang) }}",
    "b.kt": 'DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm")',
    "c.js": "calendar({ firstDay: 1 })",
    "d.py": 'd.strftime("%d.%m.%Y %H:%M")',
    "e.js": "// locale-check: formatter\nnew Intl.DateTimeFormat(loc, o)",
    "f.js": "x.toLocaleString() // locale-check: ok, a count, not a date",
    "g.js": "const zone = Intl.DateTimeFormat().resolvedOptions().timeZone",
    "h.js": "const zone = new Intl.DateTimeFormat().resolvedOptions().timeZone",
}


def run(files):
    with tempfile.TemporaryDirectory() as d:
        for n, body in files.items():
            open(os.path.join(d, n), "w").write(body + "\n")
        return subprocess.run([sys.executable, TOOL, d], capture_output=True, text=True)


class LocaleCheck(unittest.TestCase):
    def test_each_leak_is_caught(self):
        for name, body in BAD.items():
            with self.subTest(name):
                self.assertEqual(run({name: body}).returncode, 1, body)

    def test_european_forms_pass(self):
        r = run(GOOD)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_vendored_pieces_are_clean(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        r = subprocess.run([sys.executable, TOOL, os.path.join(root, "ui"), os.path.join(root, "design")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
