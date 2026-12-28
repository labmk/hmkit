"""Run the shared date picker's typing: a phone's number pad has no dot."""
import os
from pathlib import Path
import subprocess
import unittest


class DateTyping(unittest.TestCase):
    def test_digits_get_their_separators_by_position(self):
        module = (Path(__file__).resolve().parents[1] / 'ui/date-picker.js').as_uri()
        script = """
import assert from 'node:assert/strict';
const {typeDate, typeTime, parseDate} = await import(MODULE);
for (const [text, deleting, want] of [
  ['1', false, '1'], ['15', false, '15.'], ['15.1', false, '15.1'], ['15.11', false, '15.11.'],
  ['15112026', false, '15.11.2026'], ['15.11.20261', false, '15.11.2026'],
  ['15,11,2026', false, '15.11.2026'], ['1,3,2027', false, '1.3.2027'], ['15..', false, '15.'],
  ['15.11', true, '15.11'], ['2026-11-15', false, '15.11.2026'], ['', false, ''],
]) assert.equal(typeDate(text, deleting), want, text);
assert.ok(parseDate(typeDate('1,3,2027')));
assert.equal(typeTime('0830'), '08:30');
assert.equal(typeTime('08'), '08:');
assert.equal(typeTime('08', true), '08');
assert.equal(typeTime('8,3'), '8:3');
""".replace('MODULE', repr(module))
        result = subprocess.run(['node', '--input-type=module', '-e', script],
                                capture_output=True, text=True,
                                env={**os.environ, 'TZ': 'UTC', 'LANG': 'en_US.UTF-8'})
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
