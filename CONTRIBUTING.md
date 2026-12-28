# Contributing

## Run the tests

```bash
python3 -m unittest discover -s tests
```

Python 3.13 or newer is enough for the suite; `git` and `node` are needed for some of it. The browser checks in `tools/`
need Playwright.

## Rules for a change

- Every change moves `VERSION` by one position (`x.yy.z`): technology, feature, fix.
- Add one plain line to `CHANGELOG.md`.
- A rule says what it is for, in one line, beside the rule it qualifies.
- A change to `contract/` keeps every older minor version working and comes with its vectors.
- Use invented data only: no real person, address, household or key.

## Security

Do not open a public issue for a vulnerability. See [SECURITY.md](SECURITY.md).
