"""tools/docs-check (blocks/docs.md): the file set, the limits, dates in prose, dead links."""
import importlib.machinery, importlib.util, subprocess, tempfile, unittest
from pathlib import Path

_p = Path(__file__).resolve().parent.parent / "tools" / "docs-check"
_spec = importlib.util.spec_from_loader("docs_check", importlib.machinery.SourceFileLoader("docs_check", str(_p)))
dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dc)

GOOD = {
    "README.md": "# App\n\nWhat it is for. See [user](docs/user.md).\n",
    "CHANGELOG.md": "# Changelog\n\n## 1.00.1 - 2026-12-09\n\n- A fix.\n",
    "AGENTS.md": "# Agents\n",
    "docs/user.md": "# Use\n",
    "docs/architecture.md": "# Architecture\n\n```\nbuilt 2026-01-01\n```\n",
    "docs/development.md": "# Development\n",
}


def repo(files):
    d = Path(tempfile.mkdtemp())
    for p, t in files.items():
        (d / p).parent.mkdir(parents=True, exist_ok=True)
        (d / p).write_text(t)
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    subprocess.run(["git", "-C", str(d), "add", "-A"], check=True)
    return d


class DocsCheck(unittest.TestCase):
    def test_good_repo_passes(self):
        self.assertEqual(dc.check(repo(GOOD)), [])

    def test_findings(self):
        bad = dict(GOOD)
        del bad["docs/development.md"]
        bad["docs/decision-log.md"] = "x\n"
        bad["docs/plans/12-sync.md"] = "open plan\n"
        bad["docs/user.md"] = "Since 2026-11-02 it syncs.\nOperator, said so.\n[a](gone.md) `2026-01-01` ok\n"
        bad["README.md"] = "line\n" * 100
        got = dc.check(repo(bad))
        self.assertIn("docs/development.md: missing", got)
        self.assertTrue(any(g.startswith("docs/decision-log.md:") for g in got))
        self.assertFalse(any("plans/12-sync" in g for g in got))
        self.assertIn("docs/user.md:1: a date in prose", got)
        self.assertIn("docs/user.md:2: a dated operator quote", got)
        self.assertIn("docs/user.md:3: link to missing gone.md", got)
        self.assertFalse(any(g.startswith("docs/user.md:3: a date") for g in got))
        self.assertIn("README.md: 100 lines, limit 100", got)

    def test_neutral_voice(self):
        files = dict(GOOD)
        files["docs/user.md"] = ("# Use\n\nWhat we do not do.\nIt runs in the US, `our` and \"we\" are quoted.\n"
                                 "Tell us.\n")
        files["CHANGELOG.md"] = "# Changes\n\nWe moved it.\n"
        self.assertEqual(dc.check(repo(files)),
                         ['docs/user.md:3: "we" (neutral voice, blocks/docs.md)',
                          'docs/user.md:5: "us" (neutral voice, blocks/docs.md)'])

    def test_notices_name_every_package(self):
        files = dict(GOOD)
        files["requirements.txt"] = "# web\nfastapi==0.1\nuvicorn[standard]>=0.3\npillow-heif\nhttpx\n"
        files["THIRD-PARTY.md"] = "# Third-party notices\n\n| fastapi | uvicorn | pillow_heif | httpx2 |\n"
        self.assertEqual(dc.check(repo(files)), ["THIRD-PARTY.md: httpx of requirements.txt is not named"])

    def test_warnings_for_a_stranger(self):
        files = dict(GOOD)
        files["README.md"] = "# App\n\n```sh\npodman run <image>\n```\n"
        files["docs/user.md"] = "# Use\n\n- one\n  two\n  three\n  four\n- short\n\n## Long\n" + "x\n\n" * 41
        r = repo(files)
        self.assertEqual(dc.check(r), [])
        got = dc.warnings(r)
        self.assertIn("SECURITY.md: missing, a public repository needs it", got)
        self.assertIn("README.md:4: a command nobody can copy: <image>", got)
        self.assertIn("docs/user.md:3: a list item of 4 lines, limit 3", got)
        self.assertIn("docs/user.md:9: a section of 41 lines, limit 40", got)
        self.assertFalse(any("user.md:7" in g for g in got))

    def test_kit_mode_allows_topic_files(self):
        files = {k: v for k, v in GOOD.items() if not k.startswith("docs/")}
        files["README.md"] = "# Kit\n\nSee [ui](blocks/ui.md).\n"
        files["blocks/ui.md"] = "# UI\n"
        self.assertEqual(dc.check(repo(files), kit=True), [])

    def test_allow_glob(self):
        files = dict(GOOD, **{"tests/fixtures/sample.md": "dated 2026-01-01\n"})
        self.assertEqual(dc.check(repo(files), allow=["tests/fixtures/*"]), [])


if __name__ == "__main__":
    unittest.main()
