# The standalone tool: one binary, no server, possibly air-gapped

A single executable copied onto a machine that may have no network is a different shape from a pod
on a home server (kopusha is the example) and has its own rules.

## The shape

Frontend compiled into the binary (`go:embed static/*`), query engine statically linked, no
runtime dependencies and nothing fetched to run. The binary can be **copied alongside exported
data** so the recipient needs no setup.

- **Loopback by default.** Honour a non-loopback listen address only when a TLS certificate is
  supplied; otherwise warn and fall back to `127.0.0.1`. There is no authentication layer: the
  deployment is the boundary.
  For: that is only safe if the default cannot silently expose the machine.
- **A backend file browser**, because browsers cannot read the local filesystem. Scripted use gets
  `--dir` / `--files`.
- **Never fetch anything at runtime.** Link DuckDB extensions statically; never call
  `INSTALL json`, which tries `extensions.duckdb.org` and hangs for minutes on an air-gapped host.
  Same rule as the no-webfont rule in `../design/style.md`.

## The one outbound request, and how to make it harmless

An update check is allowed. It must be invisible when it cannot work:

- runs in the background; startup never waits for it
- short timeout, so an unreachable network costs nothing
- failure is silent at normal verbosity. For: an air-gapped host must not accumulate warnings for
  a feature it cannot use.
- reports only: nothing downloaded, nothing executed, the running binary never modified
  (replacing an executable in place needs signed releases)
- nothing about the host is transmitted: no telemetry, no identifier, no phone-home on any other
  event; switchable off in config and on the command line

## Extend without recompiling

- **Rule files.** New text formats are YAML dropped into `parsers.d/`. Hash the shipped rule set
  into `parsers.d.sha256` and embed it.
  For: the binary knows which rules it shipped with and reports when the ones on disk differ.
- **Modules.** An optional sub-feature contributes HTTP handlers under `/api/<name>/*`, assets under
  `/m/<name>/*`, a React tab, and config passed to the SPA at boot. The core knows nothing about
  them; a module is enabled iff its config section exists. None ship by default.
  For: enabling is one edit and there is no second registry to keep in step.

## Keeping the two halves honest

- **Generate the client from the server's OpenAPI spec on every build.**
  For: a hand-written client drifts silently from a changing server; codegen makes the drift a
  compile error.
- **Run e2e against the real binary** with pre-loaded fixtures, not a dev server.
  For: only that puts the embed, the static linking and the routes under test.
- **The build script probes the toolchain and reports what it chose**; the docs record the last
  verified combination.
  For: a C++ ABI mismatch against a prebuilt static library is otherwise a mystery failure on
  someone else's machine.

## Data handling worth stealing

- **Heterogeneous inputs union into one table**, columns named explicitly, `NULL` where a source
  lacks one. Same "never drop a field" rule as `data.md`.
- **Store UTC, present in the viewer's timezone.** Detect the timestamp column by name, in a
  documented priority order.
- **Fixed row height.** Row detail opens in a side panel rather than expanding the row.
  For: a fixed height makes windowing arithmetic.
