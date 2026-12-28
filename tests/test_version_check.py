"""tools/version-check: a bump passes, no bump fails, a missing base fails (it once passed)."""
import os
import subprocess
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "version-check")


def git(d, *a):
    subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


class VersionCheck(unittest.TestCase):
    def repo(self):
        d = tempfile.mkdtemp()
        git(d, "init", "-q", "-b", "main")
        open(os.path.join(d, "VERSION"), "w").write("1.00.0\n")
        git(d, "add", "-A"); git(d, "commit", "-qm", "base")
        git(d, "checkout", "-q", "-b", "work")
        open(os.path.join(d, "f"), "w").write("x\n")
        git(d, "add", "-A"); git(d, "commit", "-qm", "change")
        return d

    def run_tool(self, d, base="main"):
        return subprocess.run(["sh", TOOL, d, base], capture_output=True, text=True).returncode

    def test_no_bump_fails(self):
        self.assertEqual(self.run_tool(self.repo()), 1)

    def test_bump_passes(self):
        d = self.repo()
        open(os.path.join(d, "VERSION"), "w").write("1.00.1\n")
        self.assertEqual(self.run_tool(d), 0)

    def test_missing_base_fails(self):
        d = self.repo()
        open(os.path.join(d, "VERSION"), "w").write("1.00.1\n")
        self.assertEqual(self.run_tool(d, "nosuch"), 1)


if __name__ == "__main__":
    unittest.main()
