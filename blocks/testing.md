# Testing: what is worth writing

## An icon button is checked by its INK, not by its element

"The element exists" and "an `<svg>` is inside it" are both true of a button that paints nothing: a
glyph with its `width="18"` attribute intact can measure **0×18** because its container clamped the
content box to zero (`design/style.md`, "Your own stylesheet outranks itself"). A neighbouring
*text* glyph hides the same defect, because text overflows a zero content box and is still painted
while an SVG is not.

Assert a rectangle: **every icon control has a glyph measuring at least 8×8**. Sweep them all in one
pass rather than naming the one just changed.
For: the defect belongs to the stylesheet, so it arrives in a control nobody touched.

**A value is checked by its TEXT, not by its element.** A fold summary rendered from
`sub={pwAge()}`, where the helper returns `''` for a value the app has not got, emits a
`<span class="fold-sub">` that every markup check accepts and that shows nothing on screen. Assert on
the string, and assert it is not empty.

## A displayed barcode is checked by decoding its displayed pixels

Decoding the original PNG does not prove the symbol shown by a native client is readable. Capture the
complete on-screen symbol after layout, decode those pixels with an independent reader, and compare
the payload exactly. Include both themes, largest text and the declared symbologies. Check the
image's entire frame is inside the scroll viewport before capture: an existing image can be partly
off-screen.

Keep navigation assertions independent from scanner execution, but require both results before
qualifying the feature. If the simulator's Vision fails creating its inference context, host decoding
of the exported screenshots preserves the scan gate. A decoder correctly rejects a largest-text
capture with its lower rows below the viewport. A blank-symbol negative control must fail even when
paging and Back work.

## A theme fixture must declare the theme being tested

A native app may follow the app document's declared scheme instead of the simulator's appearance. Set
the synthetic document's scheme as well as the platform appearance, then inspect the rendered colors.
A fixture that inherits an explicit light scheme passes every functional check under a dark simulator
while its screenshots still show light sheets: retain that run as functional evidence only; it does
not qualify dark rendering. A command's requested appearance is not evidence of the pixels that
actually appeared.

## Permission prompts precede finite upload-pause fixtures

Resolve system notification permission with an empty queue before seeding files for a native pause
test. A system dialog can make the scene inactive and trigger a legitimate background handoff; by the
time the test taps Pause, more transfers may already be submitted and are allowed to finish. An
assertion that exactly the foreground slot limit remains in flight then fails without proving a pause
regression.

Separate permission setup from the measured launch, retain the durable queue, and independently count
actual requests before Pause, after completion while paused, across cold restart and after explicit
Resume. Do not alter valid app handoff behavior or relabel submitted work as pending to satisfy a
fixture. This preflight is synthetic setup, not physical OS permission acceptance.

## Every rejection becomes a regression test

When a bought-in tool is rejected for specific failures (lost extracted fields, an inverted
workflow), write each failure as an **acceptance test**, run against a synthetic corpus that mirrors
the documents which exposed it.
For: this is the highest-value test we write; it encodes *why we built this at all*, so a refactor
cannot quietly reintroduce the reason the previous tool was thrown away.

## Fixtures are synthetic, always

The corpus contains no real people and no real bookings (see `oss.md`). Model: a probe file
(`probe.ged`) of eleven invented individuals, hand-built to carry every structural hazard (one person
with three names in two scripts, two people with the same name born decades apart, a first-cousin
marriage that makes the graph a DAG, a father recorded with an unknown mother, approximate dates),
with each hazard also written into a `NOTE` on the record so the fixture explains itself inside
whatever tool imported it.

**A structural probe is not an acceptance test.** Eleven people answers "can the tool hold this shape
at all", not "does it work at 300 people across ten generations"; say so in the fixture's README.

**The fixture has to CONTAIN the condition, or the check is decoration.** A join dot 16px off, inside
a parent's card instead of in the gap between the pair, needs two cards of **different widths in one
marriage**; that happens in one of four card shapes unless a photograph sits on one partner and not
the other. A render harness over a fixture without that case passes every shape and proves nothing.

So a harness that depends on a property of its fixture **asserts that property first and exits
non-zero when it is missing**: `exit 2`, distinct from a failure, saying which condition is absent.
For: a green run on a fixture that cannot express the bug is worse than no run; it is a green light
somebody will quote.

**A paginated sync fixture preserves the walk in its opaque cursor.** A client may send only `after`
on continuation pages. The fixture must retain the initial `since`, scope and snapshot boundary in
that cursor or its server-side state; returning an offset over the full dataset mixes unrelated rows
into a delta. Exercise a changed set larger than a page, including a new related item on a later
page. Wait for publication of the reconciled revision before terminating for a cold-read assertion:
an empty outbox proves send completion, not that the following sync has published its related rows.

## What to cover

- The invariant that, if broken, makes data **silently invisible or silently wrong**: membership,
  provenance, tree/trip scoping. This is where the expensive bugs live.
- Every endpoint that creates the core entity, because that is where a rule gets forgotten.
- Authorisation: a signed-in user must not read another's records; unauthorised is 404.
- The importers, per format, with one file per real-world quirk.
- Round-trips: export → import → identical.
- **A reset test per declared `admin.reset` scope** (`contract/spec.md` §15): seed two scopes,
  reset one against a fresh snapshot, and assert the other's counts are unchanged, accounts and
  settings survive, and a missing or stale snapshot is 409 with nothing deleted. The reference
  is `tests/test_contract_tools.py::test_admin_reset`.
- **Do not pin a value that moves every release** (the supported contract minor, the contract
  string a demo declares). Assert the property (the string is `1.N`, the demo validates).
  For: the pin fails on each bump and says nothing the boundary assertions beside it do not
  (`newer_minor` at the supported minor and one above).
- **A suite that starts one server per case runs the cases in worker processes**, not in order:
  `tests/test_sdk_cases.py` spawns a mock per case (~0.35 s); six workers cut it to a third, same
  tool and same verdict.

## A time computed as `now ± a fixed UTC offset` fails twice a year

A recurring item keeps its **wall clock** in its zone, so across a DST switch next week's occurrence
is an hour away from `start + 7 days` in UTC. A test that builds a weekly event a week ago at
`now + 30m`, ticks at `now` and expects the `-1h` reminder fails on the day the zone leaves summer
time: the occurrence is an hour later, nothing is due, the app is right, and a failing tests job
stops the image publish.

Derive the expected instant with the app's own expansion (`occurrences(...)`) and assert against
that, or pin the test to a fixed date on both sides of a switch. A test that reads the real clock and
adds UTC offsets to a zoned rule is a calendar-dependent test.

## Test authenticated flows against a trustworthy origin

**A `Secure` session cookie is dropped over plain `http://` unless the origin is trustworthy**, and
`127.0.0.1` is trustworthy while `192.168.15.10` is not. Pointed at a LAN IP, the login *succeeds*, the
cookie is silently discarded, the next authenticated call 401s, and the error boundary says something
broke, which reads exactly like an application fault.

Unauthenticated checks (manifest, icons, the ping route) are fine against any host; **anything
signed-in goes through `localhost`/`127.0.0.1`, a port-forward, or the real HTTPS name.** The real
name has its own trap: from the LAN it may resolve to the reverse proxy rather than the tunnel
(`../guardrails.md` §5), so it tests a different path than a phone abroad does.

## Test-cost comparisons exclude host sleep and separate removed work from noise

Record the source revision, runtime, cache state and per-class or per-scenario time before and after
a test-suite review. Keep runs awake with a task-scoped sleep assertion on a laptop (`caffeinate -i`
on the Mac), release it when finished, and retain any suspended run as diagnostic evidence rather
than a performance baseline. Do not change the machine's permanent power settings for a benchmark.
For: Mac sleep inside an ordinary test makes the apparent suite cost minutes longer than an awake
rerun; a passing test and a wall-clock duration alone do not establish useful timing.

Report the measured cost of the executions actually removed separately from the whole-run delta.
Retained tests, compilation, startup, concurrent work and cache variation can account for part of
that delta. Disclose overlapping work; use otherwise matched, isolated runs before claiming a
throughput improvement. Keep unchanged end-to-end scenarios as qualification even when their observed
timings vary. Never drop a contract or security oracle to make a timing table look faster.

## Pin the runtime a check runs on

**A check whose result depends on which runtime you happen to have reports on your laptop, not on the
code.** State the runtime in the file and run it there: `node:22-slim`, the image the apps already
build with, invoked through podman rather than through whatever binary is on `PATH`.

The trap: a check that stubs `globalThis.navigator` by assignment works on Node 20, where that global
is **absent**, and throws on Node 22, where it is an accessor **with a getter and no setter**,
before a single assertion runs. The check reports a hard error rather than a pass or a fail, which is
easy to read as "broken tool" and skip. Stub globals with `Object.defineProperty`, and say in the
header which runtime the result was verified on.

**The browsers run in the Playwright image, never from the host's Python.** The host's `pip`
Playwright finds its WebKit build but not its system libraries, and `launch()` fails with "Host
system is missing dependencies". Run every render in
`mcr.microsoft.com/playwright/python:v1.63.0-noble` (or the 1.49 jammy image a harness pins) with
`--network=host`; both engines launch there and nothing is installed on the host. A report that says
WebKit "not run, missing packages" is a host-Python run: redo it in the image.

## A size refusal is probed with the headers alone

**A test that sends a whole oversized body to check its 413 races the server's close.** An app that
refuses on `Content-Length` answers before reading and closes; the client is still writing, and on
some runs and some platforms gets a broken pipe or a reset instead of the status. Send the request
line and headers declaring the oversized length, no body, and read the status: the refusal is still
proven, because a server that waits for the body times out the probe and one that answers anything
else returns that status. Never count a reset as the 413. `tests/test_classify_all.py` `oversized()`
is the probe.

## A mount adapter must preserve data that contains the app name

A transparent mounted-test adapter may normalize response URLs so unmounted assertions can run again
under an app prefix. Do not remove that prefix by an unbounded text replacement: `hm://hmbi/document/1`
is an identity, and `/data/hmbi/data` is a filesystem path. Neither is a mounted URL. An adapter that
strips the application segment from both fails mounted routing, backup and occurrence checks on
correct responses, and resolve then receives the already-corrupted URI.

Match URL boundaries, preserve embedded path segments, and exercise the adapter with a synthetic
response containing a mounted URL, a contract reference and a storage path together. Assert the
normalized URL and unchanged data. Keep a separate client that bypasses normalization to verify the
real mounted wire response; a transparent adapter cannot establish that invariant by itself.

## A GREEN SUITE IS NOT A WORKING APP — load the page once

A frontend file can fail to parse, in every browser, while every API test passes:

```js
mainContent.innerHTML = '<div class="error">${api.t('offline')}</div>';
//                       ^ single quotes            ^ this quote CLOSES the string
```

An interpolation inside a **single-quoted** string is not a template literal. The inner `'` ends the
string and the rest of the line is parsed as code, a `SyntaxError` for the **whole file**: no class
is defined, no event listener is attached, and **nobody can sign in from a browser**. Unit tests that
drive the HTTP API and never load the page stay green; the API is perfect and the app is inert.

So, whatever else the suite does: **load the page in a real browser once per change, and fail on a
`pageerror`.** It is three lines, it needs no fixtures, and it is the only check that can catch an
entire frontend being dead:

```python
page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
await page.goto(URL)
```

- **A `pageerror` gives you the message and no location.** To get a line number, re-inject the
  file as a `<script>` and listen for the `error` **event**, which carries `lineno`/`colno`:
  `window.addEventListener('error', e => ({msg: e.message, line: e.lineno}))`.
- **Beware the second run.** Re-injecting a file that defines a class reports *"Identifier X has
  already been declared"*, which means the file parsed. That is a pass, not a new failure.

**No linter catches this** in a repo with no JS toolchain, the normal shape for our server-rendered
and vanilla-ES6 frontends. The browser is the type checker we have.

## Every kind the document declares is resolved once in the app's own suite

`entities` (contract §1, §13) promises that `resolve` answers a uri of every kind listed. Nothing in
`contract-check` can see whether it does: it reads the document, not the routes. An app that lists
`collection` while its `resolve` still parses every uri as a photograph answers 400 for an album uri
until a consumer links its first album.

**The test:** for each kind in the app's own `entities`, make one item and assert `resolve` answers
200 with that `kind` and a `url` the web UI opens. Loop over the declared list, not a hand-written
one, so a kind added later is covered by the same test.

## The best oracle is SOMEBODY ELSE'S implementation of the same specification

A round trip against code you wrote proves that the two halves agree. It does not prove either is
right, and when both are wrong in the same way the run is green and a person the app will not let in
finds the failure. Three cheap shapes:

- **Published test vectors.** RFC 6238 prints seeds and the codes they produce.
  `verify_totp.py` checks those five first, and everything after them ("we mint a code, we accept
  it") is only worth reading because they passed.
  For: an implementation that truncated wrongly at both ends would look perfect locally and be
  rejected by every authenticator app.
- **Another program that implements the protocol.** Chromium's `WebAuthn.addVirtualAuthenticator`
  (over CDP) is an independent counterpart holding a real P-256 key. `verify_passkey.py` asserts
  that our verifier accepts what Chromium produces and refuses **one flipped byte in the
  signature**, a replayed assertion, and a signature made over another ceremony's challenge. That is
  evidence about a CBOR decoder, a COSE parser and an ECDSA verifier that self-round-tripping cannot give.
- **A grammar, written out from the specification rather than imported from the code under test.**
  The GEDCOM date check spells out 5.5.1's `DATE_VALUE` in the test file. Importing the writer's own
  regex proves only that the writer agrees with itself, the state in which a format's round trip is
  green while every date is unreadable to everybody else. Ten lines of regex is the whole cost, and
  pointing the finished check at the previous image names what it got wrong.

**Where a harness has both a UI path and a raw path, run both.** When the raw path passes and the
interface fails, that difference *is* the bug (the client posted the whole credential where the route
wanted its inner `response`): each half is individually correct and the defect exists only in the
join. A harness that reaches the server only through your own client cannot tell a strict server from
a careful client, and one that never uses the client cannot see the join at all.

## Three checks that CANNOT FAIL, and all three looked green

A harness's own bugs are the expensive kind, because they are indistinguishable from good news. Point
a new check at the old build to see it fail.

- **A default that is the right answer.** `getattr(auth, "MIN_PASSPHRASE", 12)` against a build with
  no floor constant at all returns 12 and passes "the floor is at least 12". Read it as `None` and
  check for the name: **a fallback in a check must be a value that fails.**
- **A green line for a step that never happened.** A passkey check that reports *"a real assertion is
  accepted: 200"* on a request where the server never asked for a passkey (the account had none) makes
  every negative case after it measure an ordinary passphrase sign-in and say so in green.
  **Assert that the precondition was reached, in the same check that depends on it**, not in a
  neighbouring one that can fail on its own while this one goes on smiling.
- **A proxy standing in for the thing.** A diagnostics export checked for family data by scanning for
  the words `given`, `surname`, `person` and `tree` passes while the file holds only geometry (the
  scan has never been asked the question), and `tree` is inside `hmtree`, so the first log line with
  the app's own name fails it. **Ask the instance for its real data and look for THAT** (actual names
  fetched from the running app), and refuse to run when there is too little to look for: a scan with
  nothing to scan for is worse than no scan.

## A SCAN OVER A TREE THAT IS NOT THERE walks nothing and reports a clean pass

A check that sweeps the source for a hard-coded hostname across several trees, each built as
`repo_root / "backend" / "app"` with `if not base.is_dir(): continue` in front, is right in a
checkout and wrong in the image: the backend is copied to `/app/app`, the plugins to `/app/plugins`
and the frontend to `/frontend/public`, so the `continue` skips the missing paths without a word and
`rglob` over the one that survives finds nothing. Identical code reports 37 offenders in a checkout
and 0 in the image.

The earlier rule says a scan with nothing to scan *for* is worse than no scan. This is the other
half: **a scan with nothing to scan *over*.** It is the more dangerous one, because the needle is
usually visible in the test and the haystack is a path computed three call frames away. It goes
blind in exactly the run chosen for being authoritative (the suite run in the image under test),
and the ad-hoc checkout run nobody trusts is the one that still works.

- **Name every layout the tree can live in, and take the first that exists**, not every one that
  exists. A checkout mounted over an image has both copies on disk, and scanning both reports every
  offender twice.
- **Then `assert` you found one.** `if not base.is_dir(): continue` converts a broken path into a
  silent skip. A missing tree is a failure of the check, not of the code, and it must say so by
  name: `f"no {name} tree at any of {candidates} - this check would walk nothing and pass"`.
- **This generalises past directories.** Any check whose subject is *located* rather than *passed
  in* (a glob, a config lookup, a selector, a route) can resolve to nothing and report success.
  If the subject is found rather than given, assert that it was found.

**When you fix a located-subject check, grep the suite for the same shape.** The fix belongs to
every check that locates its subject, not to the one that happened to be noticed; a second file with
the naive version keeps passing vacuously until somebody runs it outside a container.

**CI is what puts the second layout there.** The suite should run in the image under test, and the
Forgejo runner cannot: job containers reach podman only through the daemon's socket, which they are
not given, and `valid_volumes: []` stops a workflow mounting one. So the same files run against the
checkout on a push (the early warning) and against the image at deploy time (the gate), and
**every path a test resolves has two right answers and one wrong one**. Name both layouts in one
place (`tests/conftest.py`), take the first that exists, prefer the directory *adjacent to the
tests* (so a checkout run on the deployment host cannot silently measure `/app`), and raise by name
when neither is there. Do that once, at the top, rather than in each check that needs a path.

**Give the CI job the runtime the image ships** (`python:3.13-slim` if the image does), so a CI
result can never disagree with the image over a version; and **skip, by name, the checks that are
about the image**. "No real family travels in the image" and "the built bundle is served" are true of
an artefact a checkout does not have, and a skip that says so is honest where an assertion would be noise.

## A FIXTURE that configures nothing is invisible while the tests stay green

A fixture sets `AI_API_URL` to an unresolvable host so tests can prove that an unreachable model
answers honestly. When the routes move to reading the provider an administrator chose, that variable
stops meaning anything and **nothing fails**, because the active provider defaults to the local one,
which is configured by construction: the tests go on passing **while making real requests to a
service on the LAN**.

- **Configure through the path the code actually reads**, not the one it used to. When that path is a
  saved setting, write a saved setting.
- **Have the fixture ASK the app what it just configured, and assert the answer.** One line
  (`cfg["url"] == the unreachable host`) turns the next silent move into a named failure in the
  fixture. A fixture is a check too, and it is the one nobody re-reads.

## A LIFESPAN LOOP runs during every test that opens the client

An app's lifespan that starts a periodic loop whose first pass (a snapshot of the database) runs at
once, in a thread, races a test that removed the database to prove "a read creates nothing": the
snapshot's connect creates the file in between (`snapshot failed: no such table: users`). It passes
hundreds of times and fails once, and a re-run hides it.

- **Every background job the app starts at startup is stubbed by an autouse fixture**, the loop
  itself and not only the jobs riding on it; a test that needs the job calls it directly.
- **A single red run that the next run does not repeat is a race until shown otherwise.** Read its
  log for a line from a thread before re-running.

## A dependency override only reaches code that ASKS for a session

Overriding the request-scoped database dependency is enough for routes and nothing else. The
background worker, the warm pass and any route reading admin config open their **own** session from
the module-level factory, which no override touches.

Against a fresh checkout that fails loudly (`no such table`). **Against a machine where the real
database exists, the test reads and writes the LIVE archive and passes.**

- **Rebind the factory itself for the whole test session**, and rebind it on every module that has
  already taken its own reference: `from x import y` copies the object, so patching the defining
  module leaves every importer still pointed at production.
- **Assert the rebinding bound something.** A sweep that silently matches nothing is the same class
  of bug one level up.

## A harness that accepts an unknown check NAME runs nothing and reports success

A harness that lets any check be named on the command line and filters its list by that name runs
**zero** checks and prints `0 problems` when the name matches nothing (a check renamed, or a function
name typed where a label was wanted): a green run naming the very checks you believed you had just run.

**Refuse an unknown name and list the known ones.** Naming a check that does not exist is never
intended, and both real causes, a typo and a rename, mean the run proved nothing.

## A check that STOPS leaves its page behind for the next one

A browser harness runs its checks one after the other on one page per engine and viewport, and a
check that stops part-way leaves whatever it opened: a viewer left open swallows every click in later
checks, a modal menu left in the top layer reads as "something paints over the select bar". The
resulting problems come from the harness and read as app bugs.

**After a stopped check, start the next from a fresh, started app** (load it and wait for the
signed-in shell, not `domcontentloaded`: a bare reload races the app's script and the next check
meets its globals undefined). **A check that opens a dialog closes it** on every branch, including
the engine-specific one. **A stop names the locator it waited for**: Playwright puts it on a later
line of the error, and a report of only the first line makes every moved control the same timeout.

## A harness that matches on a SUMMARY matches the numbers in it

Asking "is there still a section titled Categories?" by searching each fold's summary text fails
against a correct page: a summary is the title **plus its counts**, and one count is `0 categories`.
**Match on the element that holds the name**, never on the line the name appears in; a count is data
and will eventually contain any word you are looking for.

## Geometry inside a closed disclosure: one engine says 44px, the other says 0

With a control inside a shut `<details>`, **Chromium reports its real height and WebKit reports 0**,
so a tap-target assertion passes in one engine on a control nobody can touch. It is the
`elementFromPoint` lesson in a new place: **establish that a thing is on screen before you measure
it**, and run both engines, because here the *stricter* answer is the correct one and only one engine
gives it.

## A STATE AND A SENTENCE THAT DISAGREE — and the check that could not fire

A panel that draws a light per integration and a line of text beside it can print **“Gemini —
answering” next to a red dot** (the selected provider never had a key) while every assertion in its
harness passes. **Of a light and a sentence, the sentence is the one believed**, so the screen lies
in the more expensive direction, and the harness cannot see it because each half is individually
correct.

**What finds it is looking at a screenshot.** A check measures what you thought to ask, and a
picture answers the question you did not.

**A comparison needs the thing being compared against to exist in the state under test**, or it is a
check that cannot fail. Comparing the row's line against the other rows' lines proves nothing when no
provider is both chosen and working: there is nothing for "answering" to be the same as.

**Assert the STRING KEY, not the words.** The app serves its own string table, so the check reads it
and asserts the row is printing `aiChosenUnset` rather than `aiAnswering`. The key is a contract a
check can name, it is the same assertion in every language, and a rewording cannot defeat it.

## `t('key')` for a string that does not exist renders as the key, and nothing asks

A translator function that returns the key when it does not know one is **right** (empty space is
invisible on a screen and `passwordRule` is not), but unless something sweeps the callers, a rename
to a naming convention leaves some behind and a string that never existed ships at several call sites.

**Sweep every `t(...)` call against the table, in the ordinary checks.** It is a text check, it runs
in milliseconds, and the failure it catches is silent.

- **Assert the sweep found something.** `if calls < 50: fail`: if the call shape ever changes, the
  check goes quietly green over an interface it is no longer reading.
- **Name the exceptions individually.** The product's own name is not translated; that is one key,
  listed by name. An exception list a regular expression can grow stops being a list of exceptions.

## A check asserts the INVARIANT, not the structure — or "red before, green after" proves nothing

Merging three admin sections into one with subfolds, a check asked the right question (*does asking
for a section by name still reach it?*) by looking for `details.folditem .fold-body`. Against the
build before the merge there **is** no subfold, so the selector found nothing and the check failed.
**That looks exactly like proof**: red against the old build, green against the new one, the pattern
used to show a check bites. It measured a **difference in structure** and called it a defect; the
older build was correct.

- **Write the assertion against what must be true in BOTH builds.** Here that is the section's own
  control, the create-user form, which exists either way, hit-tested after the request. Selectors
  that name the new arrangement can only ever say "this is the new arrangement".
- **Prove it on a build that has the bug, not on the build that predates the feature.** Build one
  throwaway image: the new nesting **with** the parent-opens rule removed. Red there, green on both
  correct builds is a bite; red against the old build alone is a structural diff.
- **The same trap in the unit suite.** Tests asserting `<details open>` followed immediately by
  `<summary>Title` fail when a state dot goes in front of the title, though the behaviour did not
  change: a test of which section opened written as a statement about markup adjacency. Read the
  sections and their names instead.
- **Prove the mutated build is the one answering.** A scratch server "restarted" after a mutation can
  leave the old process holding the port while the new one fails to bind into a log nobody read, and
  the unmutated server answers: the mutation run passes. Stop the old process by its pid and confirm
  it is gone, check the new log says it is listening, and make the mutated build observable (a
  served file or version) before trusting a red or a green. The native form of the same trap is the
  installed-hash rule under native gesture checks.

## Native gesture checks use the reported build and resolved screen

A pinch can pass at the range endpoints while failing from the operator's saved or default starting
state: endpoint-only probes miss presses on separate tile Buttons when the declared crop style and
default start are not recorded.

Start with the build that reproduces on the operator's device. Record the resolved declaration, crop
mode, allowed counts, configured default, saved preference and actual initial count. A range alone
does not identify the gallery style. Compare revisions under the same inputs; distinguish a changed
server declaration from a client resolution defect before naming a bad revision.

Verify the installed executable hash after an archived runner starts, especially for a negative
mutation. Changing only `UITargetAppPath` is insufficient: XCTest can reinstall the ordinary app from
`DependentProductPaths`. Rewrite the matching dependency too and reject a run whose installed
artifact differs from the one reported. A nominal negative run on the unmodified app passes, and
that is invalid mutation evidence, not proof the guard is unnecessary. Record the requested and
installed hashes beside the exact mutation.

Exercise every adjacent transition in both directions from the reported starting state, with fingers
on separate controls as well as one control. Prove touch delivery, viewport containment and movement.
Unsupported setup or input is an invalid probe. Assert both halves: the pinch changes the rendered
layout without activating a child; an intentional single-finger tap opens the actual viewer, and a
drag scrolls. Compare anchor geometry with an independent view frame and confirm both measurements
refer to the same held picture. Keep real screenshots local.

When configuring an archived UI runner through `.xctestrun`, put custom variables in
`TestingEnvironmentVariables` for the XCTest process. `EnvironmentVariables` alone does not reach the
UI test, which then selects its default live setup instead of the loopback fixture. Record the
effective source kind and decoded declaration in the result, and reject a fixture run whose setup
differs. Passing configuration to the build tool is not evidence that the test process consumed it.
An opt-in local fixture must also select its origin explicitly: shared App Group preferences can
survive a disposable app install, unlike ordinary defaults. Keep fixture credentials in memory so a
mock login cannot replace a retained live session. Xcode's test environment expansion can damage a
loopback URL passed as a variable: pass only the numeric port and construct the URL inside the test.
Prefer scalar fixture configuration and verify the decoded server answer; a variable present in the
generated plist still does not prove the app reached that server.

For a matrix longer than XCTest's default allowance, set both default and maximum execution
allowances explicitly. Raising only the maximum leaves the default ten minutes: Xcode stops the run
after completed rows, without its final metrics attachment. That is an invalid/incomplete run, never
a passing app verdict.

### A visible keyboard accessory can have no accessible children

A native runtime can render a floating keyboard Done button while exposing only its toolbar to
accessibility. Inspect the recorded screen and full hierarchy before diagnosing a missing control. A
system return key is not an interchangeable replacement: multiline input can keep focus or receive a
newline instead.

When the visible control requires coordinate input, resolve its bounded accessory container after the
keyboard has settled, capture its rectangle once, and send the touch through the root view. Compare
live frame properties with the recorded screen: a remote keyboard window can add another window
offset. A complete frozen hierarchy can retain the correct screen-space rectangle when a live getter
does not. Do not accept an early offscreen keyboard frame as evidence of dismissal. Do not retain a
generically identified Toolbar element for coordinate resolution: a later lookup can choose a
different same-identified bar. Require the intended postcondition, such as cleared input focus, the
keyboard leaving the viewport and input staying exactly unchanged. Existence alone is insufficient
when a dismissed keyboard remains in the hierarchy below the screen. Preserve the screen and geometry
evidence; this is a scoped fallback for an observed control, never a fixed blind screen tap.

A connected hardware keyboard can keep the software keyboard offscreen while leaving its Done
accessory visible at the screen bottom. Do not wait forever for a software keyboard to appear.
Require the observed accessory and keyboard rectangles to settle before resolving the touch, then
verify focus is cleared and text is unchanged. In the software-keyboard mode, an early bottom
accessory can move upward during presentation, so a single early snapshot is insufficient. Qualify
both modes.

Scroll the actual form viewport above the keyboard and predictions. Whole-app swipes can hit the
keyboard or an underlying page and leave the form still; those driver failures do not establish a
product failure or qualify acceptance.

### Existence queries do not handle system interruptions

Register an XCTest interruption monitor for expected system prompts, then drive an interaction before
the next business-control tap. Waiting for a Home tile to exist does not invoke the monitor: Save
Password can leave the tile in the app's hierarchy while consuming its first tap, which looks like a
failed app opening after successful sign-in.

Use a neutral, resolved header tap to trigger the monitor before opening an app, then assert the
actual destination. Decline saving synthetic credentials. Keep system-prompt setup failures separate
from application acceptance, and exclude interrupted runs rather than claiming a product failure or a
pass from them.

## A per-request binding reached from module scope is a NameError only when the page is drawn

A helper that calls the translator, which is bound per request because it carries the reader's
language, from module scope is a **500 on the page for every signed-in reader**. Nothing at import
time or test time catches it; a render harness does, immediately.

**Anything bound per request is an argument.** The language, the account, the connection, the request
id. It is the same failure as shadowing a builtin inside a page renderer, and in a server-rendered
app it is invisible until somebody loads the page: the argument for a render check even where there
is a large unit suite, not instead of one.

## A harness must not take its schedule from the thing it measures

A harness that sleeps for whatever `Retry-After` the server reports, to test that the next wait is
double the last, sits for fifteen minutes and prints nothing when pointed at a build that **locks the
account for fifteen minutes**. It reads as a hung harness and is in fact the finding.

**Cap any wait the measured system asks for, and treat exceeding the cap as the result.** A first
offence that costs a quarter of an hour is a lockout whatever it is called, so `0 < wait <= 60` is an
assertion in its own right and the doubling test is skipped above it.

The same discipline covers timeouts, retry budgets and page counts: anything a harness reads from the
subject and then obeys is a way for a broken subject to decide how long the check runs.

### And header names are lower-case on the wire

`dict(response.headers)` from `urllib` keeps the case the wire used, and Starlette encodes header
names in lower case, so `headers.get("Retry-After")` is `None` and the harness reports the app as not
sending a header it is sending. **The tell is that two checks of one fact disagree** (the
neighbouring assertion, which reads the number out of the response body, passes). Normalise the keys.

## What a harness NEEDS in its instance goes in its docstring

Two more shapes of the rule, both producing a failure that reads exactly like a regression:

- **A harness that consumes something needs more than one of it.** `verify_confirm.py` deletes a
  backup, so it needs two per engine.
- **A harness may be unable to run twice against the same instance.** `verify_passkey.py` enrols a
  passkey from Chromium's virtual authenticator, whose key dies with the browser, so a second run
  finds an account demanding a credential nothing can produce. It detects that and **exits 2 saying
  so**, because the alternative is a Playwright timeout waiting for the canvas, which looks like a
  broken app.

## Four ways a harness drifts from the app it checks

A harness can fail after sign-in, or read wrong numbers, with none of it the app.

- **The fixture is a script, not a paragraph.** Albums, labels, places, Live pairs and a chat export
  seeded by hand from prose recipes are not reseeded, and the harnesses stop running. Keep one
  `seed <recipe>` per harness beside them, invented data only, and have it refuse an instance that is
  not empty when the harness names ids.
- **Setting a file input from script fires nothing.** `input.files = dt.files` leaves an Upload
  button that is disabled until something is chosen disabled, and the click times out. Dispatch
  `change` after it, as a picker does (`set_input_files` already does).
- **Count what the app recorded, not the rows it drew.** A progress list that removes each finished
  row reads 0 after the run, and every batch "loses" its files. Read the app's own record of the run
  (hmedia's `app.lastUploadSummary`), and read limits from the page, never a literal: a hard-coded
  100 goes stale when the server's ceiling changes.
- **Bound every wait, and never share a writing instance between engines.** Playwright's 30s default
  on a moved control, per click, per engine and viewport, takes a full run past seven minutes. Give
  the context a short default timeout and each check a ceiling of its own, print each check's time,
  and split by engine across **two instances**: two engines on one instance read each other's edits.

A setting only HMC writes (a household `home`) never reaches a scratch instance from the vendored
mock-hmc, which states only its demo's keys; hmedia's `tools/seed.py state` stands in front of the
mock and adds it.

## A harness that RETURNS EARLY has unproven assertions

"Point a new check at the build before the fix" is only worth what the run actually reaches. A
harness that checks the top bar's zones, then the account menu, then the Settings sheet behind it,
and returns as soon as there is no account button, reports 12 problems against the old build where
there are 32: everything after that point (that Settings still had a tab strip, that administration
was still filed inside a personal page) never ran against the build that had those defects. Those
assertions read as proven and were not.

**When a precondition is missing, record it as a problem and keep going by whatever route the old
build offers.** Here that costs ten lines: no menu means click the button the old build had, and run
the sheet checks anyway. An assertion that has never seen the defect it names is a comment.

A green run on the current build does not distinguish the two cases, which is why the count matters.
**Write the measured problem counts into the docstring** (`N against :vOLD, 0 against :vNEW`).
For: a number that changes when somebody guts a check is the cheapest alarm available.

### The hook the check needs does not exist in the build it must measure

The sharper version of the same trap, and it looks like a passing conscience. To prove three controls
live in ONE settings section, the buttons get `data-act="password|export|erase"` in the same commit as
the fix. Pointed at the build before it, the harness reports *"no control for password, export,
erase"*: a true statement about an attribute that did not exist yet, and **no statement at all about
the three sections**; the assertions that were the point never ran.

**A check that needs a new hook needs a fallback made of what any build already has**: something
structural and language-independent. Here: the only `autocomplete="new-password"` field on the sheet
and the only `.danger` button drawn before anything is confirmed; those two sitting in different
sections *is* the defect, so the assertion is real on both builds.

The tell reads like success: **an old-build run whose failures are all "not found" has measured your
markup, not the defect.**

## Android WebView checks keep the automation connection alive

Repeated standalone `uiautomator dump` commands create short-lived automation connections. A launcher
check can lose the entire WebView subtree after an authenticated reload while the native chrome
remains in the dump and a screenshot shows the correct page. Extending the selector timeout does not
repair it. A missing subtree is not sufficient evidence of a blank page.

Use one persistent framework `UiAutomation` connection for the scenario, then read the actual native
and WebView hierarchy through it. A separate emulator-only instrumentation package can own that
connection without adding a test bridge or dependency to the distributed app. Keep its request
channel private to that package, bound its lifetime, record its artifact hash and remove it at
teardown. Preserve screenshots and hierarchy on failure so rendered content and automation exposure
can be distinguished. Add no browser workaround to the app.

Keep the automation connection, but clear its accessibility cache before each snapshot when using
`UiAutomation`. A keyed Compose row can repaint while its cached virtual node still exposes the old
title and bounds, and scrolling cannot repair stale node data. Use `UiAutomation.clearCache()` before
requesting the active root, preserve the mismatching screen and hierarchy, and rerun the unchanged
assertions. Reconnecting the whole driver would reintroduce the WebView exposure failure above.

## Android text entry waits for focus and checks the result

A stable field rectangle does not prove the editor or keyboard is ready for text. A check that enters
only the end of a synthetic username after a session reset produces a login refusal that looks like a
session regression. Preserve that screen and entered value as driver evidence instead of changing
authentication.

Expose focus and password state in a custom accessibility dump. Wait for the intended editor to own
focus before clearing and typing, then verify the complete nonsecret value. For a masked synthetic
passphrase, verify its masked length without revealing or logging it. Use bounded retries and fail
before submitting incomplete input; do not hide an app refusal by repeatedly signing in. Keep the
first failed run separately.

## Native scroll checks follow the actual viewport

Read the scroll container's visible bounds and supported forward/backward actions from the
hierarchy. Use bounded, controlled gestures inside that viewport and reverse at the reported
boundary. A gallery column change can move the target above the previous anchor; a forward-only
search never finds it. Large fling gestures can repeatedly skip a tile.

Require an actual forward or backward action when choosing that container. Android widgets such as a
Spinner can report `scrollable=true` while exposing neither action, and their small rectangle is not
the form's viewport. Ignore those inert nodes; when the form fits, use the screen bounds. A check
that selects the destination picker as its scroll container keeps swiping it and rejects an
already-visible Cancel button.

Virtualized lists and menus can omit an offscreen row from the accessibility hierarchy. Scroll to its
relevant region before requiring it to exist, and inspect that region before claiming absence. An
unrendered row is not a missing relationship. Qualify the last choice at maximum text as well: fewer
visible menu rows need a larger bounded scroll allowance. After selecting, assert the resulting
selected value, not just that Save became enabled.

Do not require every target to fit inside inset viewport margins. A tall one-column tile can exceed
the viewport and have its accessibility bounds clipped to the entire container. Treat that spanning
visible target as reachable; require ordinary smaller controls to be inside safe tap bounds. Keep
failure hierarchy and screenshots, and distinguish driver failures from product defects before
changing the app.

Scope a locator to the active modal or drawer container, not merely a matching label whose
accessibility node reports visible. Android DocumentsUI keeps its background provider tile visible in
the hierarchy while its roots drawer covers it, and the same provider name occurs in both places:
tapping the first match hits Downloads in the drawer at the background tile's coordinates. Select
the provider inside the drawer's root list, then assert the intended document appears before choosing it.

## Android sharing checks use a real sender and URI grant

Drive shared-file intake through a sender that owns an invented content provider. Put its URI in
ClipData and EXTRA_STREAM, grant temporary read access, and start the receiver normally. A
shell-created ACTION_SEND with only an EXTRA_STREAM value does not establish the provider
visibility/read grant of a real share, and the receiver refuses a file that exists in the fixture
provider. A test-only sender with the ordinary grant makes the same production receiver stage and
upload its exact bytes. Do not add broad package visibility or storage permissions to repair that test.

For outgoing files, accept both a visible chooser and Android directly opening its sole eligible
receiver. Prove the outcome in that receiver: clear the prior result before each handoff, then check
the new URI read grant, declared MIME, byte count and content hash. A chooser label is not the
completion condition: waiting for a chooser after Android already launched the fixture receiver
fails a correct file.

Keep sender, provider and fixture creation in the isolated emulator test package, without a
production dependency or network permission. Create and remove invented MediaStore entries through
their owning app's public API; a shell insert returning without an error is not evidence that a row
exists. Refuse an unrelated populated media library before granting access. Verify review/cancel
sends nothing, explicit send uses exact bytes, and teardown removes only fixture-owned records.
Android documents the grant's access and provider-visibility effects in its
[package visibility use cases](https://developer.android.com/training/package-visibility/use-cases).

## SwiftUI container identifiers can replace their children's identifiers

Attach an `accessibilityIdentifier` to the control being measured. An identifier on a plain container
can propagate into its descendants and replace identifiers explicitly set on the buttons inside it: a
disclosure can render its files correctly while XCTest finds every file button and its navigation
action under the same container identifier. Checking only that the disclosure opened misses that the
controls cannot be addressed independently.

When a visible control cannot be found, inspect the actual exposed hierarchy before changing timeouts
or adding identifiers to more ancestors. Give a container a separate accessibility element only when
that grouping is intended, and verify that its child controls still have distinct identifiers,
labels and tap targets. Exercise each action and its return path; a successful data fetch is not
proof that the file can be opened.

## A native dialog is INVISIBLE to a render check

`confirm()`, `prompt()` and `alert()` cannot be seen by anything that looks at the page: the dialog
is chrome, not DOM. Playwright **auto-dismisses** them, so a `confirm()`-gated delete quietly never
happens and the screenshot shows the row still sitting there, which looks like a broken delete and
nothing like a delete that was never confirmed.

The assertion that catches a native dialog is not "a box appeared", it is **"nothing native fired"**:

```python
native = []
page.on("dialog", lambda d: native.append(d.type) or asyncio.ensure_future(d.accept()))
```

**Assert both halves.** A box that appears *while* a native dialog also fires is a double ask; no
native dialog *and* no box is a destructive verb with no confirmation at all. Either half alone
passes against something wrong.

Drill the whole flow: **ask, cancel, the thing survives; ask, confirm, the thing is gone.** A
confirmation that cannot be cancelled and one that cannot be completed are the same screenshot.

## Driving a probe down: two ways the harness lies

Making a status light go red by aborting `/_hmc/healthz` with `page.route(...)` costs a false "the
light never changes" in two ways.

- **A sync-API route handler only runs while Playwright has the thread.** `time.sleep(1)` after
  triggering the probe blocks the Python side, so the intercepted request hangs and the page never
  sees the failure. Wait with `page.wait_for_timeout(ms)`, which keeps dispatching.
- **WebKit does not route requests from a page a service worker controls**, even when the worker
  does not handle that path (a worker that lets `healthz` fall through). Chromium does. Create the
  context with `service_workers="block"` for a probe test, and test the worker's own bypass separately.

## A pinch is driven differently in each engine

Stepping a grid's column count by pinch: iOS WebKit reports a pinch as
`gesturestart/gesturechange/gestureend` with `scale` and also sends two-touch `touchmove`; the page
claims both (`preventDefault`, a non-passive `touchmove`) or the page zooms.

- **Chromium**: a context with `has_touch=True` and two points through CDP
  (`Input.dispatchTouchEvent`, `touchStart` / several `touchMove` / `touchEnd`). Real touch
  events, so `touch-action` and `visualViewport.scale` are measured too.
- **Playwright's Linux WebKit has no `gesture*` events and `new Touch(...)` throws "Illegal
  constructor".** Dispatch plain `Event`s carrying what the handler reads
  (`Object.defineProperty(e, 'touches', {value: [{clientX, clientY}, ...]})`, or `scale` on a
  `gesture*` where `'ongesturestart' in window`). That proves the handler, not the gesture;
  the real one is checked on a phone and the report says so.
- **Keep one pinch to one step.** A handler that re-measures from its last step walks several
  steps in one long pinch, as designed; a test pinch of 40→160px is a ratio of 4 and lands two
  columns away. Size the test's ratio to one step.

## An offline check of a service worker STOPS THE ORIGIN; the browser's switch does not reach it

Traps in a carried-copy harness (`hmtrip/tools/verify_carry.sh`), each of which reports a pass or a
confusing failure about the wrong thing:

- **Chromium's offline emulation does not cover a service worker's fetches.** With
  `context.set_offline(True)` (or `offline=True` at launch) the page is offline but the worker
  still reaches the server, so the "offline" run is answered live. Cut the network below the
  browser: stop (or pause, for a hang, see `../design/webapp.md` §5) the scratch origin between
  phases, with one persistent profile on disk, relaunched per phase so each start is cold.
- **WebKit in the Playwright image keeps nothing in Cache Storage.** `cache.add()` resolves and
  `keys()` stays empty, from the page and from the worker, so a worker's shell fallback there
  answers with its last resort. That is the test browser, not Safari: prove the worker's fallback
  in Chromium, and in WebKit prove what does work (IndexedDB across a relaunch, the view drawn
  from it) by loading the offline page directly with the origin up.
- **`wait_for_function` with an async predicate passes at once.** It takes the returned Promise as
  truthy, so "wait until the store holds the new name" passes on a store that never changed. Poll
  `page.evaluate(...)` (which awaits) in a loop, as with view transitions above.

Outbox phases, both WebKit in that image:

- **A JS dialog kills it.** `confirm()` in a persistent context segfaults the WebKit process
  (exit 139) whether or not a `dialog` handler answers; a plain `launch()` page survives. A
  check that the app asks before something (sign-out with unsent changes) stubs `confirm` with
  `add_init_script` to record the question there, and drives the real dialog in Chromium.
- **A page its worker controls is not routed.** `route.abort()` on the API does not stop the
  page's own `fetch`es, so "offline" writes reach the server; `service_workers="block"` at
  launch does not release a page from the worker an earlier phase registered in the same
  profile. For an offline write in WebKit: block workers, load the page with the origin up,
  then `context.set_offline(True)`, which a page with no worker does honour. A step that needs
  routing (losing a write's answer with `route.fetch()` then `route.abort()`) runs in Chromium,
  whose non-GET requests bypass the worker and are routed.

Tree-app phases, all Chromium:

- **Routes can reach the worker, with a flag.** `PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1`
  in the driver's environment makes context routes see a worker's own fetches, so
  `context.route("**/*", lambda r: r.abort("internetdisconnected"))` cuts page and worker in
  one browser, with the origin up. It is the cheaper cut when the phase needs no relaunch.
- **The browser's HTTP cache answers too.** An API that sends no `Cache-Control` is stored by
  Chromium and served with the network gone, so the offline tree is drawn from the disk
  cache, not from the carried copy. Send `Cache-Control: no-store` on personal API answers
  (`../design/webapp.md` §4) and clear the cache before the cut
  (`Network.clearBrowserCache` over a CDP session), or the run proves the cache.
- **An unread body relayed by a worker keeps the request open.** Once the worker answered
  `api/me`, a page's 401 path that throws without reading the body never reaches `networkidle`.
  Cancel what is not read (`r.body?.cancel()`).

Write phase:

- **A canvas that draws only what is in view cannot be counted.** A tree that renders the cards on
  screen (`onlyRenderVisibleElements`) makes "offline drew as many cards as online" compare two
  viewport positions and fail on a correct copy. Count what the view reads (the graph's people, by
  `fetch` from the page) and find a card by searching for it.
- **Open a detail offline.** The list draws and the first detail can crash the app on a read
  nobody carried (`sync.md`, "What needs the network"); a run that only draws the list cannot see it.

A Chromium persistent profile in that image comes back from each relaunch with **no cookies** while
WebKit's keeps its session: a phase that needs a session checks for the sign-in form and signs in
again rather than reading a 401 as the app's bug.

## Two things a browser will not tell you from OUTSIDE the page

Both cost a false failure first.

**`cache: 'no-store'` is not observable in the request.** Chromium sends no distinguishing header
either way; WebKit sends `cache-control: no-cache` and `pragma: no-cache` on *every* request a
Playwright page makes. Nor does the request count discriminate: a Playwright context does not answer
from the HTTP cache, so a repeated default-cached request reaches the network too. What can be
measured is **the call the app makes**, by wrapping `fetch` before the app loads:

```python
await ctx.add_init_script("""
window.__fetches = [];
(() => { const real = window.fetch;
  window.fetch = function (i, init) {
    window.__fetches.push({ url: String(i.url || i), cache: String((init && init.cache) || '') });
    return real.apply(this, arguments); }; })();
""")
```

That is behaviour at runtime in a real engine, with the bundle minified and every placeholder
substituted, rather than a grep of the source. Use it for anything whose *manner* of calling matters
and whose effect is invisible: `no-store`, `credentials`, `keepalive`, an abort signal.

**In WebKit, `screenshot(full_page=True)` right after a `goto` can return the previous page.** The
capture shows the page the test just left, scrolled as it was, while `page.url` and `page.title()`
already name the new page; Chromium's capture of the same steps is right, and a viewport screenshot
of the same page in WebKit is right too. A screenshot that looks like "the link went nowhere" is not
evidence until the URL agrees. Take the viewport capture (scroll to what matters), or assert on the
DOM, and print `page.url` beside every capture a harness keeps.

**In WebKit, `elementFromPoint` answers `<html>` while a cross-document View Transition runs.**
`hm-bar.css` turns on `@view-transition { navigation: auto; }`, so every same-origin navigation in a
managed app animates. WebKit hit-tests `<html>` at the centre of a visible 44x44 link right after
`goto` + `wait_for_selector`; Chromium hits the link; 1.5 s later both hit it. A hit-test taken
during the transition reports a covered control that is not covered. Wait for the transition
(`document.getAnimations()` empty, or a fixed settle) before the hit-test, and suspect the same
cause behind the stale full-page capture above.

**In WebKit, `page.route` does not intercept a request that passes through a service worker.**
Routing `/api/version` to a higher number, to make a page look stale, is silently answered by the
real server: the app compares 1.9.0 against 1.9.0, draws no banner, and the harness reports *"no
banner in WebKit"*, a false failure indistinguishable from a real one, with the Chromium half green
throughout. Watch the route handler never fire while an in-page fetch returns the true version.

The fix is two contexts, and neither assertion needs the other's:

```python
ctx = await browser.new_context()                             # has the worker: check its caches
ctx = await browser.new_context(service_workers="block")      # no worker: route the API
```

**The general rule: when a check needs the worker and a check needs the network intercepted, those
are two contexts.** Doing both in one burns the time, because the failure arrives as an app bug in
one engine.

## A TAP-FLOOR CHECK THAT LOOKS AT BUTTONS MISSES THE SMALLEST CONTROLS

A harness written for the 44px floor that selects `button, a.btn, .viewicons button` covers **no
inputs at all**: two **20×20** checkboxes in a permission matrix, the control an administrator
presses dozens of times in a row on a phone, sit outside the harness named after the floor they break.

- **Include `input[type=checkbox]` and `input[type=radio]`**, and measure each one as **the label
  that wraps it**: that is what a thumb hits, and it is how the control should be built. If two
  harnesses measure the same control, they must measure it the same way or they will disagree about
  one number.
- **A glyph is not a label.** Fail any single-glyph button with neither `title` nor `aria-label`: a
  screen reader says "button, button" over a download and a delete sitting next to each other. That
  is not visible in any rendering and not measurable with a ruler, so nothing but a check will find it.
- **The controls under test are mostly not on the first screen.** A harness that never leaves the
  canvas leaves the whole administration sheet unmeasured. Open the panels and unfold the folds
  before measuring; a floor check of the screen you happened to land on is a floor check of nothing much.

## A write that BYPASSES the funnel is invisible to a check that reads the funnel

A check reads the ids passed to `setFoldCount(slot, …)` and `onFirstOpen(slot, …)` and requires each
to resolve against the live DOM: a good check, written after a merge broke ten hooks silently. It
finds nothing wrong with two summaries dead for months, because neither goes through a funnel: one
reaches for `getElementById('foldn-imports')` directly, naming a fold the merge deleted, the other
for `foldn-anon` when the element had become `foldn-access-anon`. Both get null, both are guarded,
both say nothing.

**Where you introduce a funnel, assert that it is the only writer.** Scan the served source for the
raw accessor and allow only the funnel's own use of it.
For: otherwise the funnel is a convention, and the check that polices the convention measures only
the code that already follows it.

## When a rule INVERTS, invert its assertion — deleting it and leaving it both fail quietly

When a state is told to stop propagating up a fold tree, reversing a rule from earlier, the old
assertion (*a parent is at least as bad as its worst child*) left in place goes on **passing**,
because with no parent carrying a state the condition is vacuously true, and it would keep passing if
propagation came back. Deleted, nothing measures the new rule at all.

**State the new invariant directly and check that it bites against the previous build.** Here:
*a fold with a dot has no descendant that also has one* (7 problems against the build before, 0 after).

## A PAGE-LEVEL overflow check is blind to a CONTROL-LEVEL overflow

A choose-file control can stick 77px out of the card it sits in, at rest, on every phone, while the
overflow harness is green: it asks `document.scrollWidth > clientWidth`, and **a control overflowing
its own card inside a fold inside the page does not move the document's scroll width at all.** The
two checks sound like the same check and measure different things.

**Measure a control against the PANEL it is in** (the nearest ancestor that draws a visible box) and
against that panel's *content* edge, since its padding and border are the border the reader sees.
Keep the page-level check too; neither subsumes the other.

- **Open every `<details>` by hand first.** A control inside a shut fold has no rectangle, so the
  sweep finds nothing and reports zero problems, the most convincing way a harness lies.
- **Measure at rest AND in the state that makes it worst.** A file input's width is written by the
  engine ("Choose file / no file selected") and then by the filename, so the check picks a long one.
  Neither engine widens for the name, but that is a *result*, and the run that produced it is the
  difference between knowing and assuming.

## A page-error probe is the only syntax check some projects have

A comment explaining a design decision written *inside* a template literal and containing backticks
ends the string. The file stops parsing, no listener attaches, and the only symptom is a sign-in
screen that never becomes an app: every fetch works, every asset returns 200, and the page does nothing.

Where there is no `node` on the build host and none in the browser image, nothing can lint it. A
ten-line probe finds it in seconds: open the page, collect `pageerror`, print. **Where a project
ships a script no tool parses, the cheapest oracle is loading it in the browser and listening.** Run
that before the assertions, not after: every check downstream of a parse error fails in a way that
describes the symptom rather than the cause.

## A rule enforced by a NAMING CONVENTION is escaped by renaming

A test that holds every field description to one sentence of at most fourteen words, selecting what
to measure with `key.endswith(('_note', '_hint'))`, never sees a key such as `admin.tg_privacy` (31
words in two sentences, under a control, rendered twice), invisible to the sweep written to find
exactly it.

**A convention is a fine way to name things and a bad way to decide what a rule applies to.** Widen
the pattern to every suffix the catalogue actually uses for a sentence under a control (`_body`,
`_warning`, `intro`, `explain`, `privacy`), and carve out what is genuinely not a field's
description, with the reason written beside each one. *A step in a procedure is not a field's
description*: "Export the channel from Telegram Desktop (⋯ → Export chat history)" cannot be said in
fourteen words and remain an instruction.

Do not decide "descriptive" by measuring the string.
For: it flags every label that happens to be long, and a check nobody can keep green is a check
nobody runs.

## A CARVE-OUT list must name things that still exist

An exemption list can hold a key whose string was just deleted, and a key the app never had (a
camelCase key is another app's convention, carried across when the rule was copied). Neither harms
the run: a skip-list that skips nothing still passes.

It harms the next reader. **A carve-out for a string that is gone reads as evidence that a long
string there is acceptable**, which is how an exemption becomes a precedent.
One assertion fixes it: every name in the list must resolve against the live catalogue.

## A cache test must start from the MISS

"Point a new check at the build before the fix" catches a check that proves nothing. This is the
shape it takes for anything with a cache: the harness can look thorough while proving nothing.

An offline fallback that answers a request for one trip with a different trip's cached page: a check
that caches **both** trips, then asks for each, **passes against the broken build**, because an exact
`caches.match(req)` is tried first and answers, so the fallback under test is never reached. **The
defect lives in the miss.** Warm exactly one, ask for the other, and assert both halves: that the
cached one still comes back, and that the uncached one is *not* answered by it.

The general form: a cache check has to arrange the state the fallback needs: one entry present, one
absent, or (`verify_i18n_fresh.py`) **a stale entry deliberately poisoned in**. A test that starts
with an empty cache, or a full one, is testing the happy path in both directions.

## An element can be present, populated and invisible

`inner_text` returns the text of an element painted **underneath** something else. So does
`textContent`. Neither `.hidden` being absent nor a non-empty string says anything about whether a
human can see it, and a check that reads either one calls a completely invisible message healthy.

Example: a password change returns 200, the confirmation element exists, is not hidden and holds the
right sentence, and is painted behind the header (a guessed `56px` offset against a header that
**wraps to 243px** on a phone, with a lower `z-index`). `elementFromPoint` at the element's centre
returns `BUTTON.nav-btn`.

**Assert the paint.** Take the rectangle, check it has area and is inside the viewport, then hit-test
its centre and require the answer to be the element (or a descendant). `elementFromPoint` is the one
visibility API both engines agree on; `getBoundingClientRect` and `checkVisibility` each lie, in
opposite directions.

**Exercise the path the user takes.** A settings check that drives only the *refusal*, never the
success, never presses the button that was reported. A failure path and a success path are two
features; covering one is not covering the other.

## Run the suite in the image UNDER TEST, not beside it

A suite run with a checkout mounted while the shipped code stays at `/app` tests neither one
reliably:

- A harness that prefers `/app/plugins` over the checkout, run inside a **stale** image, silently
  exercises the old plugin: failures that are nothing of the kind.
- A version test that reads `/app/VERSION` **first** measures a checkout at 3.8.0 against the image's
  3.7.0 and reports a mismatch that does not exist. Both are *reported as regressions* and neither is one.

The fix is not a longer mount list, because the next absolute path nobody remembered will do it
again. **Build the test image `FROM` the image under test** and run inside it, so there is only one
copy of the code on the filesystem. hmedia's `Dockerfile.tests` is two lines plus a `--build-arg
TAG`, the one place a tag is passed in rather than read from `VERSION`, because a `FROM` line cannot
read a file.

The tell: **a test fails against a number, a plugin or a file you did not change.** Check which copy
it read before believing it.

## A SERVED file is not the file on disk — even with the source bind-mounted

A render harness run against a scratch container with the frontend bind-mounted can report the
**identical failing numbers** across an opposite change (the tell that has its own rule: *a number
that does not move across two opposite changes means the shell, not the reasoning*). The cause: the
server fills deployment placeholders into `app.js` and caches the result with `lru_cache`, which is
right in production, where the profile is fixed at startup and the file is 200 KB fetched on every
cold load.

**Restart the instance after a frontend edit**, and confirm what the SERVER returns rather than what
the checkout holds: `curl … | grep` for the thing you just added. The same check catches the deploy
version of this, where an image was built before the last edit and shipped a stale shell.
For: it presents as a correct fix that appears not to work, which is the expensive direction because
the next move is to change the fix. The `curl | grep` costs a second and settles it before any
reasoning starts.

## A harness that waits for a RENAMED selector can only time out

A harness that opens the administration page and waits for `#fold-telegram` can do exactly one thing
after a refactor merges that section into another fold: time out. It is never seen to fail, because
**a harness that cannot pass is not a harness that fails loudly; it is one somebody quietly stops
running**, and the panel it existed to watch ships broken.

- **A rename sweeps the harnesses too.** They are the callers nobody greps for, because they are not
  in the application's own tree. This is the sibling of *run the harnesses you did not change*: that
  rule catches a harness that starts failing, and this one catches a harness that stops running.
- **Prefer a check that measures the WIRING over one that measures a symptom.** A placeholder sweep
  ("nothing may still say Loading") is behavioural, correct, and blind twice over: it only sees a
  section that renders at all, and it says nothing about a hook whose consequence is a number that
  never appears rather than a spinner that never stops. Read the identifiers out of the **served**
  source, and require each to resolve against the live DOM: `onFirstOpen('telegram') is in no fold`
  names the cause; `something is still loading` names the day's symptom. It costs one regex and one
  `page.evaluate`.
- **So does a new screen in front of the app, and a new fold around a control.** A harness that signs
  in and waits for the canvas can only time out once a first-run flow sits between sign-in and the
  canvas, or once the Add-a-passkey button moves into a subfold, which renders nothing until opened;
  nobody notices for releases because nothing runs it. The trigger is not a rename, so a rename sweep
  does not find it: **a change that adds a step between sign-in and the first screen (first-run flow,
  consent, a forced passphrase change) sweeps every harness that signs in**, and a fold that newly
  wraps a control sweeps every harness that clicks it. Open folds by walking the control's ancestors,
  not by naming the section, and the next fold costs nothing.

Related: *What a harness NEEDS in its instance goes in its docstring*: a harness that asserts a setup
wizard's token field, which is **correctly absent** on an already-configured deployment, produces
failures that are the app being right.

## Make every check runnable ALONE, or the cheap ones ride on the expensive ones

A harness whose full run needs a populated instance (several items, a video, three collections with
years) **hangs** on a scratch one on a fixture that is not there, and with no way to select one check
from the command line the check that needs no content at all (`check_no_section_is_stuck_loading`)
is reachable only by paying for the ones that do.

**Accept a check name as an argument** (three lines), and say in the README which checks need
nothing, because those are the ones that get run on a scratch instance during a fix.

## A harness must not create the collision it then diagnoses

Two shapes of the same mistake:

- **Shared state across engines.** A password change run in Chromium and again in WebKit against one
  account hits `/auth/password`, rate-limited **per IP, not per account** (correct for a brute-force
  defence), so the second engine gets a 429 and the harness reports the app for a limit it caused.
  Give each engine its own fixture, and clean it up. The same shape: re-using a trip name between
  runs where names are unique, so `rename()` refuses the clash and the harness diagnoses the redirect.
- **Giving up too early on a slow answer.** A scroll check that stops at the first wait showing no
  growth cannot tell a slow page from a feed that cannot grow, and fails on a healthy build about one
  run in three. Require two consecutive quiet waits, not one.

## Verify by rendering, not by reading back

For anything with a visual output, reading the config or the CSS back proves nothing: an e-ink card
that renders **nothing** still returns 200. Render it and look at the image. On iOS, the checklist in
`../design/webapp.md` §9 has to be walked on a real phone; desktop screenshots do not stand in for it.

**A canvas is not a picture, and a DOM node is not a pixel.** A map reported blank can pass a
"renders fine in Chromium" diagnosis because a `<canvas>` element exists and two marker `<button>`s
are in the DOM, while the container has collapsed to 0px and the library draws into nothing. For
anything that PAINTS rather than lays out (a map, a chart, a photograph, a generated image) assert on
the rendered pixels: screenshot the element and **count distinct colours**. A real basemap has
thousands; a flat fill has one or two, and so does a 0px box. It is a dozen lines with a minimal PNG
decoder and it is the only assertion that cannot be argued away.

For channel-based pixel checks, convert the image into an explicit RGB color space and allow for the
image profile's conversion. A valid rendered palette may fall just beyond a narrow raw-channel bound
even when it is visibly correct. Keep a known-valid screenshot and blank or single-region negative
controls; changing a threshold without both can hide a regression. An arbitrary red-channel cutoff
can reject a correctly converted land color; green land and blue water relationships, with the
negative controls, qualify the intended distinction.

Check the geometry too, and check it in the same run: **the container has non-zero height**, and its
*computed* `position`/`display` are what your stylesheet asked for. A library's own CSS can outrank
yours by arriving later (`design/style.md`).

**When you measure the DOM, `elementFromPoint` is the only oracle both engines agree on.**

| asking "is this visible?" | what it actually tells |
|---|---|
| `getBoundingClientRect().height` | **non-zero for content that is never painted** — a closed `<details>` in Chromium reports a 20px box |
| `checkVisibility()` | disagrees between engines — WebKit returns `true` for the same zero-height, unpainted content |
| `document.elementFromPoint(cx, cy)` | correct in both, at both widths |

The first two give a confidently wrong answer, in opposite directions, on the same page. Ask the
question the user asks (*would my finger land on it*) and hit-test. The same trap appears in a canvas
check where `onlyRenderVisibleElements` lets a DOM query see 5 bonds of 55: **the DOM is not the render.**

**`elementFromPoint` is VIEWPORT-relative, so scroll the element into view before asking.** It
answers about the visible window: anything below the fold hit-tests as invisible while being
painted, present and perfectly real. The same check on the same open card can report *folded* at
1280×800 and *open* at 1440×900, because a wide screen opens a map by default and 800px of window
puts the first record past the bottom edge. `e.scrollIntoView({block:'center'})`, re-read the rect,
then hit-test; the question is "is this painted and unobstructed", not "does it happen to be on
screen at this scroll position".

**Wait for view transitions to finish before hit-testing.** A page with
`@view-transition { navigation: auto }` is covered by the transition's pseudo-element overlay right
after load, so `elementFromPoint` returns the root for every point and every check reads *hidden*,
in both engines, until `document.getAnimations()` has finished. Poll
`Promise.all(document.getAnimations().map(a => a.finished))` through `page.evaluate`, not
`wait_for_function`: that one evaluates a string, which a CSP without `unsafe-eval` refuses. WebKit
refuses it even in a context opened with `bypass_csp=True` (Chromium honours the flag), so poll
through `evaluate` in a loop instead.

**`getScreenCTM()` is not the same function in the two engines.** Mapping an SVG path point to the
screen from inside a CSS-transformed HTML ancestor at zoom 1.1:

| engine | `path.getScreenCTM()` |
|---|---|
| Chromium | `[1.1, 212.925, 219.15]` — the ancestor's transform in full |
| WebKit | `[1.0, 212.925, 219.15]` — the translation only |

**WebKit drops the ancestor's CSS `scale()` and keeps its translation**, so points come out wrong by
an amount that *grows with distance from the origin* (12px on one element, 38px on another). That
does not look like a broken measurement, it looks like a real layout bug, which is the expensive
part: a harness built on it reports dozens of defects and every one is the harness. Build the
mapping from `getBoundingClientRect` plus the computed transform, which the engines do agree on, and
compare in the **container's own coordinate space** rather than in screen pixels; the tolerance then
means the same thing at every zoom.

**The oracle may not be the formula.** A layout checker asserting `(centre(a) + centre(b)) / 2`,
character for character the expression the code under test ran, checks that the code agrees with
itself, and passes while the dot is 16px wrong: the two expressions are equal only while both cards
are the same width. Assert what somebody could check **with a ruler on a screenshot**: *the dot is in
the gap between the two cards and inside neither of them.* If you can copy a line out of the
implementation into the test, you have written a change-detector, not a test.

**A duplicate method name is a SILENT OVERWRITE, and a rename is how you get one.** JavaScript keeps
the last definition of a class method and says nothing at all: no error, no warning, no console
line. A rename that puts two different methods (a view loader and a list loader) onto one name lets
the loader replace the view, the screen sits on *"Loading…"* for ever, **no request fails and
nothing in the browser can say why**; the two definitions, forty lines apart, go unnoticed through
several diagnostic passes.

A dozen lines of test catch the whole class: scan the source for class-method definitions and assert
no name appears twice. It costs nothing and it is impossible to spot by reading, which is the profile
of a check worth writing. The same applies to any blanket rename: **before running one, check that
the new names are not already taken**; `sed` will happily merge two concepts and leave the code
parsing perfectly.

**A parser is checked against an INDEPENDENT parse, never against itself.** It bites hardest where
the failure is silent. A browser-side reader of a Telegram export's HTML, recovering each meme's post
date, caption and reactions (none of which the files carry), can quietly return nothing and still
import every picture: they are all dated the day of the import, and nobody finds out until they open
the timeline months later. There is no output to eyeball and no error to catch. So the harness parses
the same file **again, in a different language and by a different method** (a regex sweep in Python
against a DOM walk in the browser) and compares the counts: media, captions, reactions, and how many
carried a date. Two implementations of one algorithm agree about their shared mistakes; two
genuinely different ones do not. Assert the **total** as well as the parts (`dated == media`), or a
parser that reads nine tenths of a file passes every proportional check it is given.

**Check every reachable configuration, not the default.** A defect can be invisible in three of four
card shapes with the default among the three. A harness that loops over the modes costs a few
lines; one that runs the mode you happen to be in tells you about that mode.
