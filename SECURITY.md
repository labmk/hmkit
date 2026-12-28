# Security policy

## Reporting

Use the **Report a vulnerability** form on the Security tab of this repository on GitHub. It is
private. Please do not open a public issue for a hole.

## Supported versions

Only the newest version gets fixes. The contract keeps its older minor versions working.

## What matters here

- The contract in `contract/` decides how HMC and an app trust each other: tokens, signatures,
  what a person may see. A hole in the text is a hole in every app, so report it.
- Files in `ui/` and `tools/` are copied into apps. A fix here reaches an app
  when it takes the new copy.
- `tools/mock-hmc` is a test double. Its keys and people are invented; never put it on a network you do
  not trust.
