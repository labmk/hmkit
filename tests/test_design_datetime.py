"""Datetime adoption must compare bytes, then reject a changed shared copy."""
import contextlib
import importlib.machinery
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class DatetimeAdoption(unittest.TestCase):
    def test_registered_shared_copies_match_and_drift_fails(self):
        # The formatter and the picker are registered the same way, so one fixture proves both.
        tool = Path(__file__).resolve().parents[1] / 'tools/design-check'
        loader = importlib.machinery.SourceFileLoader('design_datetime_check', str(tool))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(module)
        for name in ('datetime.js', 'date-picker.js'):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / 'design').mkdir()
                (root / 'ui').mkdir()
                canonical = root / 'ui' / name
                canonical.write_text('shared formatter\n')
                copy = root / name
                copy.write_bytes(canonical.read_bytes())
                (root / 'design/vendored.map').write_text(f'demo|{copy}\n')
                with patch.multiple(module, ROOT=root, DESIGN=root / 'design', FIX=False,
                                    dark_blocks_agree=lambda: True, icons_json_fresh=lambda: True), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(module.main(), 0)
                    copy.write_text('changed formatter\n')
                    self.assertEqual(module.main(), 1)


if __name__ == '__main__':
    unittest.main()
