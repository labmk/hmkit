# Contributing

## What you can do

- **Use it**: run, change, share and sell it under the [MIT licence](LICENSE). Keep the licence text with it.
- **Report a problem or ask for a feature**: open an issue. Remove names, addresses and keys from logs first.
- **Send a change**: fork the repository and open a pull request. For a larger change open an issue first.
- **Report a security problem**: privately, as [SECURITY.md](SECURITY.md) describes, never in an issue.

Only the maintainers merge. The checks of a first pull request start after a maintainer allows them; a pull
request is merged when they are green and the change fits the project, or closed with the reason. What you
send is published under the same licence.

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
