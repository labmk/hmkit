# hmkit: for a coding agent

- Read `README.md`: it is the map from the task to the file that answers it. Read only that file.
- Test with `python3 -m unittest discover -s tests`. The apps pin the contract files by version and sha256.
- One task is one branch and one pull request. Never push to `main`. Merge on green checks only.
- Every change moves `VERSION` one position (x.yy.z: technology, feature, fix) and adds a line to `CHANGELOG.md`.
- Update the docs in the same change. They say what is true now.
- Invented data only: no real person, address, token or key in code, tests, pictures or docs.
- Plans, notes and local settings do not go into the repository. State lives in GitHub issues.
- Check the licence before adding third-party code, a font, a picture or a model, and name it in the pull request.
