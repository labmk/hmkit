"""tools/changes-label (contract 1.40 §9b): headings with a version are entries, newest first."""
import importlib.machinery, importlib.util, json
from pathlib import Path

_p = Path(__file__).resolve().parent.parent / "tools" / "changes-label"
_spec = importlib.util.spec_from_loader("changes_label", importlib.machinery.SourceFileLoader("changes_label", str(_p)))
cl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cl)

TEXT = """# Changes

## Albums out to hmfoto (0.07.0)

The draft becomes an album.

Breaking: the draft table is renamed; a running task restarts.

## Unreleased notes

Breaking: not an entry's line

## A fix (0.06.1)

Body.
"""


def test_entries_newest_first_with_breaking():
    assert cl.entries(TEXT) == [
        {"version": "0.07.0", "title": "Albums out to hmfoto",
         "breaking": "the draft table is renamed; a running task restarts."},
        {"version": "0.06.1", "title": "A fix"}]


def test_capped_by_count_and_size(tmp_path, capsys):
    many = "".join(f"## Release {'x' * 300} {i} (1.{i:02d}.0)\n\n" for i in range(60, 0, -1))
    got = cl.entries(many)
    assert len(got) <= 20 and len(json.dumps(got, separators=(",", ":")).encode()) <= cl.LIMIT
    assert got[0]["version"] == "1.60.0"
    f = tmp_path / "CHANGELOG.md"
    f.write_text("# nothing versioned\n## Draft\n")
    assert cl.main([str(f)]) == 1
    f.write_text(TEXT)
    assert cl.main([str(f), "--max", "1"]) == 0
    assert json.loads(capsys.readouterr().out) == [cl.entries(TEXT)[0]]
