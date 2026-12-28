"""Run the actual shared JS formatter; ICU region selection alone is insufficient."""
import os
from pathlib import Path
import subprocess
import unittest


class DateTimeFormats(unittest.TestCase):
    def test_all_registered_regions_are_day_first_and_24_hour(self):
        module = (Path(__file__).resolve().parents[1] / 'ui/datetime.js').as_uri()
        script = """
import assert from 'node:assert/strict';
const {formatDate,formatDateLong,formatDateTime,formatTime} = await import(MODULE);
for (const lang of ['en','en-US','de','ru','hy','hy-AM','fr','unknown']) {
  const date = new Date('2026-10-25T00:05:00Z');
  assert.equal(formatDate(date,lang), '25.10.2026', lang);
  assert.equal(formatTime(date,lang), '00:05', lang);
  assert.equal(formatDateTime(date,lang), '25.10.2026, 00:05', lang);
  assert.match(formatDateLong(date,lang), /^25 .+ 2026$/, lang);
}
""".replace('MODULE', repr(module))
        result = subprocess.run(['node', '--input-type=module', '-e', script],
                                capture_output=True, text=True,
                                env={**os.environ, 'TZ': 'UTC', 'LANG': 'en_US.UTF-8'})
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
