# Logs, metrics, health, crashes

## Health endpoints: shallow and deep are different things

- **Liveness** for the container probe: cheap, no dependencies, answers while the app is starting
- **Deep health** for monitoring: touches the database, because that is the failure you care about

**Build the deep endpoint before you need it**, and note in the scrape config how deep it actually
goes.
For: serving the SPA shell `200` on any path proves only that a socket answered; a dead database
looks healthy.

**The failure goes in the status code, not the body.** Return `503` for a dead database.
For: a blackbox `http_2xx` probe reads the status and nothing else, so `200 {"status":
"degraded"}` is a probe that cannot fail.

Container probes are `exec`, never `httpGet`. Use what the image has.
For: podman rewrites `httpGet` into an in-container `curl`, so the probe tests whether the image
ships curl.

## Logs

One JSON object per line, in the OpenTelemetry log data model (Timestamp ns, SeverityText/Number,
Body, Attributes, Resource). A collector ingests them unchanged; `jq` reads them without one.
**Rotate by size and count**, or a long-running instance fills the disk.

**Redact credentials at the formatter, not at each call site.** The scrubber sits on the handler's
formatter and every line passes it, including exception text. The pattern is in
`blocks/telegram.md`.
For: HTTP client libraries log request URLs, and some APIs carry the key in the URL (the Telegram
Bot API in the path, Gemini as `?key=`); a call site cannot know what a library below it prints.

**Files are the primary sink and an exporter is additive.** Write files always and push OTLP only
when an endpoint variable is set (`<APP>_OTLP_ENDPOINT`).
For: an export path that can fail must never be the only copy.

## The client's own log, and a way to hand it over

**An installed PWA has no console**: no address bar, no dev tools, no way to copy a stack trace out.
A fault on a phone otherwise arrives as a sentence in a chat, and every round trip costs a day.
So the app keeps its own log and an administrator can download it:

- **A bounded ring, ~300 entries.**
  For: an unbounded log during a bulk import is a memory leak with a helpful name, and the last few
  hundred events are what a diagnosis needs.
- **Install it FIRST**, before anything else in `init()`. Assert the ordering in a test.
  For: a log that starts after the thing that broke is a log of the recovery.
- **Capture what the app cannot otherwise report**: `window.onerror`, `unhandledrejection`,
  `console.error`/`warn`, **wrapped, not replaced**, so everything still reaches the real console.
  Plus the app's own milestones.
- **Record an exception's NAME separately from its message.** See below.
- **Nothing the family would mind forwarding.** A diagnostics file holds events the app writes
  about itself and error names, never document text, a caption, or a search somebody typed. When in
  doubt log the shape and the count, not the content, and assert the package's top-level keys as an
  **allowlist**.
  For: a field added later then fails a test instead of quietly travelling.
- **Decide what is recordable by TYPE, never by a scrubber.** A string is kept, an `Error` is kept,
  **anything else is recorded as its type and not its value**: `console.error('bad', person)`
  writes `bad [object]`. A URL keeps its path and loses its query string.
  For: a scrubber has to be right about arguments nobody has written yet; a type rule is right by
  construction, and `?q=` on a failed search is where a relative's name reliably turns up.
  **Test it by logging something that must not come out**: log an object with a real surname in
  it, then assert the surname is nowhere in the downloaded file.
- **Put the download on the ADMIN page, not in settings, and move the listener with the button.**
  For: nobody looks in settings when the app is misbehaving; a control whose handler was bound in
  the view it used to live in draws perfectly and does nothing.
  **A reasoned deviation is allowed:** keep the download in the Help panel when the person who must
  hand a file over is the person the app is broken *for* and most accounts are not administrators;
  Help is also reachable from a half-broken app, where a sheet that has to load the user list is
  not. **What is NOT negotiable is where the capture lives**: the ring is installed in the app's
  entry point, so moving the button moves only the button. Write the deviation down next to the
  control.

### A job that records failures as counts cannot report them by failing

A background job that tallies errors into its own row instead of raising is right (one bad file
must not lose the other nineteen thousand), but **the failure is invisible to everything that
watches for exceptions**, tests included: a stale late import raises `ModuleNotFoundError` into the
tally, the job reports `done`, and the test sees an empty result.

**Assert the job's own verdict, not just its output**: `assert not job.errors` beside `assert rows
== [...]`. When a job's result is wrong, read its recorded errors before theorising.

### Never replace an exception with your own words

Wrap it; do not swallow it. Keep `name`, keep `message`, and add the numbers that discriminate
(*"42,257 bytes claimed"* beside a failed read separates a file whose data is not on the machine
from one that is genuinely empty).
For: `NotFoundError`, `NotReadableError` and `SecurityError` are three problems with three answers;
one friendly sentence ("the folder was lost") sends the reader to fix the wrong thing.

## Metrics

**No new dependencies for this.** Speak OTLP/HTTP with `json` and `urllib` from the standard
library.
For: a dozen packages to POST JSON at a collector is the wrong trade for a three-package app.

Naming: OTel wants dots (`hm.tree.login.failed.count`), Prometheus allows `[a-zA-Z0-9_:]` only. So
**declare each metric once and render it twice**: dotted for OTLP, underscored for `/metrics`.
Expose `/metrics` to private callers, plus a bearer token for anything outside the private ranges.

**"Private callers" is harder than it reads, and an app behind a tunnel gets it wrong by default**:
`X-Forwarded-For` is appended to, so its leftmost entry is attacker-controlled. Read `security.md`
→ *X-Forwarded-For is evidence, never authorisation* before writing the gate; a leftmost-entry
check serves the endpoint to the internet.

Start with: entity counts, active sessions, failed logins, job queue depth and age, backup age.

**Depth without age is half a metric.** Measure the age with a monotonic clock.
For: three jobs queued a second ago is health and one queued an hour ago is a wedged worker, the
same number; a wall clock that steps reports a queue stuck since before the machine booted.

**Leave out what you do not do.** An app that does not take backups (restic does) reports no backup
age.
For: a metric an app computes about somebody else's job is a second, weaker copy of a working thing.

## Crashes nobody can catch

iOS kills the web-content process under memory pressure and the page reloads with **nothing**
running: no `onerror`, no `unhandledrejection`, no error boundary, no chance to report. The report
comes from the *next* session: write a breadcrumb (view, query, how much was on screen) to
`localStorage` while running, clear it on clean unload, and if it is still there at startup, send
it. hmtree's `crashwatch.ts` is the reference.
For: it never reproduces on a desktop where memory is not scarce.
