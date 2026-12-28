# Secure development: dependencies, analysis, audit, safeguards

## Keep the supply chain short

Ship few runtime dependencies (hmtree has three) and treat that as a feature: a small image, a
short chain, and an upgrade you can actually read. Before adding one, ask what it does that fifty
lines of standard library cannot (the OTel SDK fails that test, see `observability.md`).

## The update cycle for off-the-shelf parts

- **Pin the minor line, never `:latest`**, for our own images *and* for base images.
  For: `:latest` moving under someone who pinned nothing breaks an install at 2am.
- **`hmrelwatch` reports new stable releases** to the dev feed and **skips prereleases**; it is the
  trigger for a review, never an automatic upgrade.
- A major upgrade gets: read the release notes for removed/renamed config, check the dependency the
  app actually relies on (a dropped extension may not be the one the box runs), take a dump first
  when there is no schedule covering it, then verify with real numbers afterwards (assets, albums,
  error count) rather than "it starts".
- **Client-before-server** where an app has phone clients: they support current and prior major, a
  server supports only its own.
- **A pinned slim base still lags its own distribution: upgrade in the image, and drop pip.** One
  `apt-get upgrade` layer takes a fresh `python:3.13-slim-trixie` from dozens of HIGH and CRITICAL OS
  findings (every one with a fix already published) to 0 CRITICAL. The Python HIGHs left live inside
  **pip itself** (its vendored `msgpack`, `setuptools`), which a runtime never uses: `pip uninstall
  -y pip` after the install removes them. Scan the built image, not the checkout: `podman save` it
  and run `aquasec/trivy image --input`. Every app on a slim base has the same lag.
- **Diff any file you shadow.** A bind-mounted password policy over the image's copy silently
  discards a breach-list check upstream adds there. Re-diff on every image update.

## Analysis and review before merge

CI is the floor, and it exists to catch what review does not:

- **Typecheck separately from build.** `vite build` does *not* typecheck: esbuild strips types
  without looking at them, so a type error ships a green build (`tsc --noEmit` catches a ref named
  `t` shadowing the imported translator, which makes every `t('…')` a call on a ref and throws the
  moment the dialog opens).
- Byte-compile the backend, run the tests, build the image.
- Validate data files that humans edit (translations must parse and must not invent keys).
- **CI is split from release**, so a fork's pull request never needs push credentials.
- Run `/security-review` on a branch that touches auth, uploads, or anything reachable from WAN.

## Safeguards in the product

- Sign-in throttle on the `(username, address)` pair, never a lock (below); trusted proxies listed
  (`accounts.md`)
- 404 not 403 for unauthorised reads
- Password policy: **a 12-character floor, no composition rules**, per NIST 800-63B. A
  27-character passphrase passes; `Xy7!aaaa` (upper+lower+digit+special over 8) is refused.
- Rate-limit the auth endpoints at the edge; **never** challenge `/api/*` or token endpoints, and
  never enable Bot Fight Mode: apps and PWAs are not browsers
- Uploads: content-hash for dedupe, size limits, and never trust the filename
- Escape everything interpolated into an outbound message; use HTML not Markdown for Telegram, and
  escape `< > &` (one unescaped `&` in a place name makes Telegram answer 400 and the message is
  **lost silently**)
- Decide what the app must **not** hold before line one (passport scans stay in Vaultwarden).
  For: it bounds the blast radius of an auth bug, and it is the cheapest control available.

## `X-Forwarded-For` is evidence, never authorisation

The header is **appended to**, not replaced. A client that sends `X-Forwarded-For: 127.0.0.1` and
reaches a Cloudflare tunnel arrives at the origin as `127.0.0.1, <their real address>`, so **the
leftmost entry is attacker-controlled**, and every "is this caller local?" check built on it is open
from the internet. That is fine for banning (the address the edge says the request came from; a
liar who bans a fictional address achieves nothing) and not fine as a gate: a `/metrics` with trip
and traveller counts, storage and failed sign-ins is one leftmost-entry check away from being
readable by anyone who can type a header.

**An address-based gate reads EVERY address the request carries** (`CF-Connecting-IP`, every entry in
the `X-Forwarded-For` chain, and the socket peer) **and admits only if none of them is globally
routable.** Entries can be added; the real one the edge appends cannot be removed, so adding private
entries buys nothing. Refuse outright on `CF-Connecting-IP` being present at all: the edge sets it
and a client cannot forge it past that, so its presence means the request came through the tunnel
whatever the addresses claim.

Know which of the two shapes your app has: a `client_ip()` that prefers `CF-Connecting-IP` over the
chain resolves tunnel traffic to the real client and refuses correctly; one that takes the chain does
not.

**`is_global`, not `is_private`.** `is_private` is false for the documentation ranges, so a gate
built on it admits anything from a reserved block, and a test written with `203.0.113.9` passes
against a broken gate. Test with a real routable address.

**Refuse with 404, not 401.** For: an authentication prompt confirms there is something here worth
coming back for. Where a genuinely remote scraper is needed, add a bearer token compared with
`hmac.compare_digest`, and make an unset token mean *nobody* rather than *anybody*; that default is
the one that gets written the wrong way round.

**Verify through the edge, not in tests.** `curl --resolve` against the public name: `/metrics` 404
while `/health` is 200.
For: split-brain DNS means a plain request from the LAN tests the reverse proxy and never the
tunnel, so it cannot see this bug at all.

**A gate that runs after authentication is not a gate: it answers 401.** Where a route exists only
for some deployments, the check must fire BEFORE the auth dependency, or an anonymous caller gets an
authentication-shaped refusal from a route that is supposed to be absent. In FastAPI that means a
router-level dependency, which is solved before the endpoint's own parameter dependencies; a check
written in the handler body runs too late.

**No test that sends a credential can see this.** With a token the auth dependency succeeds, the
handler runs, and the in-handler guard returns the 404 being asserted, so the suite is green while
every real unauthenticated request gets a 401. **Test the gate with no credential at all**; beware
`httpx.AsyncClient` keeping cookies from a fixture and turning a test for anonymous access into one
that was not anonymous. Measure the live deployments too (`/api/people/` answering 401 on a
deployment whose profile has no such module).

**Probe a gated route with a VALID body, or you are testing the request validator.** An empty
`POST /api/auth/register` through the edge returns **422**, which reads as *the route is open and
asking for fields*; framework validation runs before the route body, so the gate never executed.
The same request with a real username and passphrase answers **404**. A probe that stops at the
validator can report a closed door as open and, the direction that costs something, an open door as
closed. Send the request the attacker would send.

## Fetching a URL somebody else chose

**A link the app follows on someone's behalf is a request the app makes from inside the LAN.**
`httpx.get(url, follow_redirects=True)` on every link in a Telegram message puts the router, Home
Assistant and every service on the box one message away. Any feature that says "paste a link" or "we
fetch the page for you" has this shape, and so does a media tool handed a playlist.

Each line is a bypass if dropped:

- **http and https only, default ports only, no credentials in the URL.** A server address a
  person saves for their own account (CalDAV, a feed) may also use https on 8443, and the pinned
  request then carries the port in its URL and its `Host` header.
  For: Posteo's CalDAV listens on 8443, and a guard that refuses it makes the source impossible to connect.
- **Every address the name resolves to must be `is_global`**, all of them, not the first.
  `not is_private` is the wrong test, as in the gate above: the documentation and shared
  (`100.64/10`) ranges are neither private nor global. Unwrap `::ffff:10.0.0.1` before testing.
- **Connect to the address you checked.** Resolve, check, then request the IP with the original
  `Host` header (and `sni_hostname` for TLS, so the certificate is still verified against the name).
  For: checking one lookup and letting the client do a second is DNS rebinding's entire technique.
- **Follow redirects by hand**, re-running every check on each hop and capping the count.
  For: `follow_redirects=True` checks the first hop only, and a public page answering
  `302 → http://192.168.15.12/` is the cheapest bypass.
- **Cap the body**, streamed, before it is decoded.

Reference: `hmbi/netguard.py` (`fetch_public`), and its tests, which include a redirect to the LAN
and a check that the connection went to the vetted IP.

## Serving back a file somebody uploaded

**Inline only what a browser shows passively; everything else is a download in a sandbox.** An app
mounted on HMC's origin that answers an uploaded file inline lends that origin to the file. A PDF, a
JPEG or a PNG cannot run script there. XML, SVG and HTML can (an XHTML `<script>` inside a namespaced
XML document runs), and so can a text file a browser decides to sniff. A file route that serves
every document `inline` with the stored type runs a crafted "statement" (CAMT.053 XML) as HMC.

- PDF, JPEG, PNG: `Content-Disposition: inline`, the stored type, `X-Content-Type-Options: nosniff`.
- Any other type: `Content-Disposition: attachment` **and** `Content-Security-Policy: sandbox`, so
  a browser that opens it anyway runs it in an opaque origin with no script.
- **Not `sandbox` on the inline PDF**: Chromium's built-in PDF viewer does not load in a
  CSP-sandboxed response, so the PDF shows blank.
- Store the type the bytes are, not the one declared: browsers send a CSV as `text/plain` or
  `application/vnd.ms-excel`, and the declared type is the attacker's to choose.
- **A route that takes the type from the stored name's suffix stores accepted text as `.txt`.**
  For: a `text/plain` part named `x.html` is otherwise kept as `.html` and served back as HTML.

Reference: `hmfin/main.py` (`document_file`), `hmfin/reader.py` (`mime_of`).

## Drawing an image from someone else's text

**A server-side picture of user text is SVG plus `resvg`, never a headless browser.** Titles that
come from Telegram, uploads, a watched folder and LLM output are one message away from script
running with the run of the LAN when handed unescaped to Chromium launched with `--no-sandbox
--disable-web-security`. Escaping closes that, but a browser is still a script engine and a network
client kept around to lay out a few lines of text (374 MB of Chromium + 140 MB of Playwright in a
1.4 GB image). With `resvg` (Debian package, stdin to stdout) the image is 482 MB and the renderer
runs no script and fetches nothing, so escaping is the whole attack surface instead of one layer of
it.

- **Escape every string, and strip XML 1.0's forbidden control characters** (`\x00-\x08`, `\x0b`,
  `\x0c`, `\x0e-\x1f`) first.
  For: they are illegal even as character references, so one bell character in a title fails the
  parse and the export silently degrades to the fallback.
- **Point `--resources-dir` at an empty directory**, so a relative `href` cannot reach the
  filesystem even past the escaping.
- **SVG does not wrap text.** Truncate to a width budget yourself; ~0.6em per glyph is safe for
  DejaVu Sans. Install a font that covers the family's scripts (DejaVu covers Cyrillic); colour
  emoji will not render.
- **Verify by looking at the PNG**, not by reading the SVG back.
  For: a well-formed SVG with the wrong font draws boxes and still returns 200.

Reference: `hmbi/export.py` (`render_svg`, `rasterise`) and `tests/test_export.py`.

## Failed sign-ins: throttle the pair, never lock the account

**A hard account lockout is a denial of service that anyone who knows a username can trigger.** On a
household app published through a tunnel, five wrong guesses from a stranger shut the family out of
their own archive, and the attacker needs no password, no access and no luck. NIST 800-63B says the
same: limit consecutive failures with throttling and backoff, not with a lock.

**Throttle the `(username, address)` pair, with a wait that doubles and a cap.** An attacker from one
address is slowed to nothing; the family signing in from anywhere else is untouched, because their
pair has no failures against it. A success deletes the row, so the table holds only what is still
suspicious.

Three details that are each a bug if missed:

- **Count a username that does not exist, too.**
  For: if only real accounts slow down, the throttle is an oracle that answers "is this a real
  username?" one guess at a time, faster than the login itself.
- **Persist the window.** For: an in-memory throttle is cleared by waiting for a deploy.
- **Say how long.** `429` with `Retry-After`, and the number in the message.
  For: a refusal that does not say when to come back is retried immediately, useless to the person
  and more load than the attack.

**This deliberately does NOT stop a distributed attacker**, and saying so is part of the rule:
nothing keyed on an address can, and a design that claimed to would be the account lockout again.
That layer is the edge's rate limiting, a WAF rule on the login route, and it belongs in the
dashboard, not in the app.

**Check what your rate limiter is actually keyed on.** `get_remote_address` returns
`request.client.host`, and behind a tunnel that is whatever the ASGI server made of the proxy
headers. uvicorn takes the **rightmost** `X-Forwarded-For` entry (the one Cloudflare appends), so it
is the real client and a forged header does not move it. Verify it rather than assume it.
For: the other case gives every WAN caller one shared bucket, a rate limit that locks everyone out at
once or protects nobody.

## Before it goes on the internet: the pass, and who does it

Publishing an app is the moment every route stops being protected by being unreachable (attaching a
tunnel exposes **open registration** and an **unauthenticated `/api/metrics`** that were fine while
nobody outside could ask). **A sweep at publication time is not optional and it is not a code
review**: it is a distinct pass with its own checklist, run against a scratch instance rather than
production.

**A tunnel is opt-in, per app, after the pass, never as part of the release that adds the feature.**
For: it is opened once there is a reason to be confident rather than a wish to be.

**Enrolling in HMC is a publication, and a stricter one** (`governance.md`). A managed app is on the
internet through HMC's tunnel, so the pass applies; and it is mounted on HMC's origin, which makes it
one trust domain with every other mounted app. The **mount gate** (strict CSP, namespaced storage,
no whole-origin clears, service worker scoped to the base path) is on top of this pass, run by
tooling at enroll and at every update.

### What the pass covers

- **Route inventory.** Enumerate every route from the router, and assert what each requires, not a
  sample. A test that walks every decorator to prove no non-GET route accepts a guest is the only
  form of this that does not rot.
- **Authorisation, not just authentication.** Can account A fetch account B's item by guessing an
  id? Enumerate a few. This is the failure the "authorise by album membership, never by *the
  owner's key can fetch it*" rule was written for.
- **The LAN/WAN gates**, tested from *both* sides. A gate that has never been observed refusing is a
  gate nobody has tested; use `is_global`, not `is_private`.
- **Upload handling**: type sniffing, decompression ratios, and anything that shells out. A media
  tool given a crafted playlist is an SSRF primitive.
- **Sign-in throttling** on the real path, with the forwarded address, through the edge.
- **Secrets**: nothing in the image, nothing in the repo, nothing in a log. Grep the built image,
  not the checkout.
- **Dependencies**: a CVE scan of the actual image.
- **Headers and TLS** at the edge, not at the origin: the origin's answer is not what the internet
  sees. Include **plain HTTP**: `http://` through the edge must redirect to `https://`. The redirect
  is a Cloudflare zone setting (Always Use HTTPS), not the app's. Check it with
  `curl --resolve <name>:80:<edge address>`; the `:443` form alone never touches port 80.
  For: HSTS from the origin protects a browser only after its first https visit, so a first visit
  over http sends a passphrase in clear.

### Who does it, honestly

A real penetration test is a person, and we are not one. What is achievable and worth doing:

1. **The checklist above, written down per app**, with the command that demonstrates each line.
2. **Automated tooling against a scratch instance**: a baseline scanner and a template scanner are
   both free, both noisy, and both find the boring things reliably. Never against production: a
   scanner that fills the archive with junk items has cost more than it found.
3. **Re-run on every release that adds a route.** Not a one-off gate.
   For: the published surface only grows, and the release that adds a route is the one that will not
   think to check.
4. **Say plainly what has NOT been done.** "No third-party test has been performed" belongs in the
   security notes beside what has, so nobody reads the checklist as more than it is.

## Audit

- SBOM in the repo, regenerated on dependency change (`sbom.json` / `sbom.cdx.json`)
- `SECURITY.md` whose threat model names the real adversary (for these apps, "another signed-in
  user" as much as a stranger) plus a private reporting channel
- Sign released images (cosign, keyless) and publish the verification command
