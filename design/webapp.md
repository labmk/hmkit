# The web shell — iOS PWA, offline, navigation

Companion to `style.md` (which owns colour, type and spacing). This file owns how our apps
**behave** in a browser and on a home screen. Where only one app has a rule's implementation, the
other one is behind, not exempt.

The target device is an iPhone added to the home screen: where this family uses these apps, and the
platform with all the sharp edges.

---

## 1. Name

**`HM<App>` — `HMTrip`, `HMTree`, `HMKopusha`.** One capitalised name, used in the manifest
`name` *and* `short_name`, the `<title>`, the wordmark and the home-screen label. A lowercase
package name (`hmtrip`) or a generic description (`Family tree`) is not it.
For: it is what the family calls the app out loud and what appears under the icon.

`short_name` matters more than it looks: iOS truncates the home-screen label at roughly 12
characters, so `HM<App>` must itself be short enough to survive.

**Check the name against the hostnames before it is chosen.** `hm<app>` is also a hostname
(`guardrails.md` §2b) and a key in HMC's links and search, so it must not already be one of the
server's `hm*` names, which are not all apps: `hmfi` is UniFi and `hmfw` is MikroTik
(`hm/docs/server-services-map.md`, the hostname table). Grep the services map and
`hm/traefik/dynamic/` for the name before the repo exists.
For: a repo, plan and issues opened under a clashing name have to be renamed.

**The product name is not translated.** The UI around it is.
For: a brand that changes per `Accept-Language` is not a brand, the household refers to the app by
one word out loud whatever language the interface is in, and a home-screen label that differs per
phone is a support question. Where the name lives in a translation catalogue (`appName`/`appShort`),
moving it out is a **deliberate removal of a feature**, so say so in the commit rather than editing
it silently.

## 2. The head block

```html
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="…">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="apple-touch-icon" href="/icon-180.<hash>.png">
```

- **`viewport-fit=cover` plus the safe-area tokens**, or the notch eats the top bar.
- **`theme-color` and `apple-touch-icon` are not redundant with the manifest.** iOS ignores the
  manifest's `theme_color` and ignores its `icons` array entirely. Ship both.
- **`color-scheme: light dark`** so form controls and scrollbars follow the theme.

## 3. Icons and the manifest

- **Every app icon is drawn twice, and each person picks the style** (Account `style`, contract
  2.34): **sketchy**, the default, and **brushy**. Both: one subject on a full-bleed white square, art
  inside the central 80 %, no coloured tile, the same subject in both. An icon's colours are the
  icon's, not tokens. A third-party product (Grafana, Vaultwarden) is drawn the same way from its own
  mark.
  - **Sketchy**: bold rough lines in ink `#0b0b0b`, and one part may carry one colour. A drawing that
    is a single shape may be that colour whole (hmtrip's plane, Vaultwarden's shield).
  - **Brushy**: tapered brushstrokes, navy `#26323D` in place of ink, several colours.
  For: HMC's Home is a grid of these, so tiles tell apart at a glance and still read as one family.
- **HMC holds both sets and serves them** (`app/static/icon-<style>-<app>.svg`); a new app adds its
  two drawings there in the PR that adds it to the App Store. The app's own `icon` stays what its tab,
  its installed icon and an HMC without a drawing show, and follows the sketchy rule.
  For: one style per person across every client, without each app learning who is asking.
- **Wherever HMC names an app, its icon sits in one square before the name**: the app settings and
  the App Store. The same size on every row and on the app's own page, the catalogue picture for a
  third-party product, the first letter in the same square when there is no picture.
  For: names line up whatever the app ships, and a list of apps that is a column of words is hard to
  scan.
- **A raster icon pipeline must keep the colour.** A "flatten to ink" step that derives alpha from
  greyscale turns a coloured part into a grey smudge; composite a coloured source as it is.
- **Hash the icon URL** (`/icon-192.<hash>.png`). Keep the unhashed path working for installs made
  before the hashes existed, served `no-cache`.
  For: iOS caches a home-screen icon *by URL* and never lets go, so a stable filename means the old
  artwork survives every re-install.
- **The manifest itself is `Cache-Control: no-cache`**, or a new icon URL inside it is never seen.
- **Every unhashed script and stylesheet is `no-cache` too** (revalidated by ETag), not only the
  shell and the service worker.
  For: with no header the browser guesses a freshness from `Last-Modified`, which a package or an
  image sets far in the past, so an update ships and the page keeps its old scripts; a network-first
  service worker does not help, its `fetch` goes through the same HTTP cache.
- Serve the icon bytes `immutable`; the hash is what moves.
- If the app is translated, pick the manifest language from `Accept-Language` and send
  `Vary: Accept-Language`.
- **"The app was opened" is a URL, never a guess from headers.** To do something only when the
  person opens the app itself (HMC opens their default app), give the manifest a `start_url` with a
  marker (`/_hmc/?start`), send the bare address there, and keep every route back (Home, a reload) on
  the plain URL. iOS keeps the `start_url` an icon was added with, so an icon added before the
  marker needs re-adding.
  For: `Sec-Fetch-Site: none` looks like the tell and is not: once a service worker controls the
  scope, its `fetch(e.request)` of a typed address arrives `same-origin` with no Referer in Chromium
  and with the worker's own URL as Referer in WebKit. A Referer rule fails the other way: an app that
  sends `no-referrer` makes its Home link look like a fresh open and bounces the person back into the
  app.

## 4. Offline — three tiers, and the floor is not optional

| Tier | What it means | Reference |
|---|---|---|
| **Cached shell** — *every app has this* | With no signal, the installed app opens and says so in its own words | hmtree |
| **Save for offline** — where the content is portable | The user explicitly asks; the worker precaches a named list and reports what landed | hmtrip |
| **A carried artifact** — where being offline is the actual use case | A self-contained file (hmtrip's PDF kit) that needs no app at all | hmtrip |
| **A carried copy** — the whole authorized dataset, synced automatically, writable offline | Revision log, tombstones, outbox; `../blocks/sync.md` | hmtrip, hmtree |

**The floor is the cached shell.** Without it, no signal means Safari's error page, the difference
between an app that is loading and an app that is broken.

**What must never enter the cache:**

- **Anybody's personal data.** The worker touches no `/api/*`: not the graph, not a person, not a
  photograph.
  For: cached responses sit in Cache Storage on every phone that ever opened the app, outliving the
  session and surviving sign-out, where the app cannot reach them.
- **Per-user responses**, by URL alone.
  For: two family members share a household iPad; caching by URL hands one of them the other's view.
- **Anything that would be quietly wrong when stale.**
  For: a cached family tree does not look stale; genealogy is edited rarely and read for years.

**The browser's HTTP cache is a cache too.** A worker that touches no `/api/*` does not keep the
answers out of it: with no `Cache-Control`, Chromium stores every read on disk and serves it with
the network gone, after sign-out too. Personal API answers carry `Cache-Control: no-store`, set once
in the app's header middleware as a default a route may override (a photograph's own lifetime, the
shared translations).

**No app caches personal pages by URL.** The carried copy of `../blocks/sync.md` answers the offline
use case without a URL cache. A worker that ever held personal pages must move its cache generation
when it stops, or the old pages stay on every phone that opened it.

Real offline *browsing* of personal data is a much larger feature: per-user storage, invalidation on
every write, a visible staleness marker, and a decision from the family about personal data at rest
on their phones. Do not let it arrive by accident through a cache rule. Where that decision is made
(hmtrip, hmtree) the app gets the carried copy of `../blocks/sync.md`, a structured per-account store
with its own invalidation, never a URL cache of personal responses. The rules above still bind every
other app, and the service worker's Cache Storage stays out of it.

## 5. The service worker

- **Never rethrow. Every path resolves to a `Response`**: cached page, then a sensible fallback,
  then the offline page. Ship a real `/offline` page with a retry link.
  For: a worker that rethrows puts *"FetchEvent.respondWith received an error: TypeError: Load
  failed"* on screen in aeroplane mode, a stack trace where a person needed a sentence.
- **The offline page polls the app's health route; it does not wait for the `online` event.** Probe
  the health route every few seconds and on `visibilitychange`, and reload when it answers; the
  address is still the page asked for, so the reload lands there.
  For: the worker shows it whenever the app is away, and usually the device never went offline (the
  app restarted for an update, or one page ran past the worker's deadline), so `online` never fires
  and a page that reloads only on it stays Offline after the app is back.
- **THE CACHE NAME IS THE APP VERSION — and better still, SUBSTITUTED ON THE WAY OUT.** Two
  forms work: `const VERSION = 'v5.1.0'` in `sw.js` with a test holding it to the VERSION file; or a
  `__VERSION__` placeholder in the file on disk that the route serving `/sw.js` replaces with the
  number in the image. Prefer the substitution: a constant plus a test is a number that *can* be wrong
  until somebody runs the test; a substitution is a number that cannot. If the placeholder ever
  reaches a browser unsubstituted the cache is named after it, so the check to write is on the
  **served** file, not the one in the repo. Never a counter somebody bumps. A release always moves
  `VERSION` (§8b), so deriving the cache name from it cannot be forgotten the way counting can.
  For: a release that changes `app.js` without bumping the counter goes out under the shell the
  previous one installed, so every browser that already opened the app keeps serving cached
  JavaScript. It fails in the cruellest way available: the app's **strings** come from the API and
  are fetched fresh, so the screen shows the new release's wording describing behaviour the running
  code does not have, and the fix is reported back as not working.
- **Every asset the page loads must be in the precache list, and a test asserts that too.**
  For: a `<script>` named by `index.html` and absent from the shell is a page that throws on open
  with no signal; check what the *edge served*.
- **Install one URL at a time, never `addAll`.**
  For: `addAll` is atomic, so a single 404 (an icon renamed between builds) throws away the whole
  install and leaves no offline mode at all, silently.
- **Navigation is network-first.** Hashed bundles (Vite `/assets`) are immutable and can be cached on
  sight, which also means there is no precache list to keep in step with the bundler.
  For: a worker that can pin the household to a stale build is worse than no offline mode.
- **NETWORK-FIRST MUST HAVE A DEADLINE, or it is network-only.** *A network that drops packets never
  rejects*: no RST, no ICMP, no DNS failure, `fetch()` simply never settles. So the `catch` that
  holds your entire offline story never runs, `respondWith()` never resolves, and the browser shows
  **a blank page for as long as the user is willing to look at it**. Every fallback you wrote is
  correct and none of it executes. It is not a rare condition: it is what an ISP-level null-route, a
  captive portal that swallows traffic, and a half-associated wifi look like from the client.

  Race every network-first fetch against a timer, with **`AbortController`, not `Promise.race`**:
  racing leaves the original request running with nobody listening, which on a hung link is the
  request you want cancelled, and aborting makes `fetch` *reject* so the existing `catch` is the only
  failure path to maintain:

  ```js
  function fetchWithin(req, ms) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), ms);
    return fetch(req, { signal: ctl.signal }).finally(() => clearTimeout(timer));
  }
  ```

  **Test it by hanging the request, not by going offline.** `navigator.onLine === false` and a
  dropped packet are different failures and only one of them is what bites: in Playwright,
  `page.route('**/*', () => {})` and never answer. Offline tests pass against a worker with this bug.
- **A navigation past the deadline is slow, not yet offline: ask the health route before saying so.**
  When the timer fires, fetch the app's health route under the same deadline; if it answers, keep
  waiting for the page, and show the offline page only when health does not answer either. Abort
  the page only then.
  For: a page that waits on another service (a menu read from an app) showed "cannot be reached"
  while the server was up and answering everything else.
- **Keep a never-store list** for anything that must not be served stale: downloads, one-shot
  answers, `login`/`logout`, and the connection-light probe.
- **Any cached UNHASHED resource that a hashed bundle depends on must be network-first.** Hashed
  bundles are immutable and safe to cache on sight; a companion file fetched from a *stable* URL (a
  translation catalogue, a config blob, a schema) is not. Testing this needs the cache **poisoned on
  purpose** before the assertion (`tools/verify_i18n_fresh.py` in hmtree is the model).
  For: caching strings stale-while-revalidate shows **raw key names on buttons** (`radAdd
  radParent`) after every deploy that adds a key (new bundle, old strings), and every test passes
  because a test starts with an empty cache, where stale-while-revalidate and network-first are
  indistinguishable.
- **`ignoreSearch` drops the WHOLE query string, and the identifier is usually in it.**
  `caches.match(req, {ignoreSearch: true})` makes a fallback tolerate `?msg=`, `?open=` or `?q=` and
  also makes `/?trip=1` match a cached `/?trip=2`: with no signal, a trip the reader had never opened
  is answered with one they had, **the right page, the wrong subject, and nothing on it saying so**.
  Ignore everything *except* the parameter that says what the page is about, by walking
  `cache.keys()` and comparing pathname plus that one parameter. A request naming no subject may
  still be answered by any cached page for that path (`/` means *my default*), but a request that
  names one must be answered about it or not at all. **The offline page is the honest answer**;
  serving a different subject is a worse failure than serving nothing.
- **Purge on sign-out.** The page posts `signout` to the controller; the worker drops its caches.
- **Register it on the login page too**, not after authentication.
  For: the login page is the first thing a fresh install loads, and a worker that registers only
  after sign-in is missing exactly when the app is being added to the home screen.

The deadline belongs on **every** probe the app makes without a person waiting on it, not only in
the worker (`ui/netdot.js` carries one for the same reason).
For: a status light with no deadline keeps showing the last good answer through an outage, the one
moment it exists for.

**And on every request a carried copy makes for itself.** A worker that leaves `api/` alone, as it
must for a sync walk (§4, `blocks/sync.md`), also leaves those requests without its deadline. Put
the deadline on the walk's reads, its file fetches, the outbox's sends and the staged uploads,
**body included** (abort after the body is read, not after the headers), and treat the abort as a
network error. Every such request is already safe to repeat (`Idempotency-Key`, the same stage
UUID), so an abort after the server acted costs nothing. Test it by routing the sync request and
never answering, then answering again: the status must say offline at the deadline and the next walk
must run.
For: a walk on a hung link never settles, keeps the account's walk lock, and no later walk runs until
the page is reloaded, with nothing on screen to say so.

## 5b. The page must know it is out of date, and say so

**An installed PWA has no address bar, so it has no reload button.** A person who added the app to
their home screen in July is running July's JavaScript against September's API, and nothing on
screen offers to fix that; the only remedies are force-quitting the app or deleting and re-adding
it. It is worse than a stale look: a frontend and a backend that disagree about a response shape
produce a blank list or a silent 400, which reads as *the app is broken*.

**The rule: publish the version, compare it, and offer a reload. Never reload by yourself.**

### Publishing it

The build number is already in the image (`guardrails.md` §8b) and served unauthenticated at
`/version`, the same route that exists so a version can be quoted when the thing that is broken is
signing in. That is the source of truth; do not invent a second one.

The page records the version it *loaded with*, once, at startup. Everything after that compares
against that value rather than against the last thing it saw.
For: a deploy that happens twice in a minute otherwise leaves the banner flickering.

### Noticing

Three triggers, and the middle one is the one that matters:

- **On `visibilitychange` to visible.** A phone app is not closed, it is put in a pocket; the next
  time somebody looks at it is the moment to check, and it costs one request per return rather than
  one every thirty seconds forever.
- **On a timer**, slowly (half an hour). It exists for the tab left open on a desktop that never
  loses visibility.
- **On `controllerchange`** from the service worker, which fires when a new worker takes over, i.e.
  exactly when the shell changed underneath.

`fetch` it with `cache: 'no-store'`.
For: a version endpoint answered from a cache can never report a change, and this is the one route
where that is fatal rather than merely stale.

### Offering, not taking

**A banner with a Reload button, never an automatic reload.** The banner is persistent, does not
block anything, and stays until it is used.
For: an app that reloads itself throws away whatever was being typed, at the least predictable
moment, while somebody is halfway through a form.

Reload with `location.reload()` and let the service worker's own navigation strategy fetch the new
document, which is why §5 says navigation is network-first. If yours is cache-first, the banner
offers a reload that changes nothing, which is worse than no banner at all.

**A page that answers a POST sits at the POST's URL, and `location.reload()` there is a GET the
route refuses** (`{"detail":"Method Not Allowed"}`). WebKit does exactly that; Chromium may re-post
instead, so a desktop check passes. Either redirect after the post (303 to a GET page), or mark the
page (`<meta name="…-posted">`) and have the script `history.replaceState()` the same-origin
`document.referrer` into the address bar on load, so the banner, a manual reload and a restored PWA
all land on a page that answers GET.

### The trap that makes this look like it works when it does not

**iOS keeps the `<head>` an installed app was installed with** (§8), so a version baked into a
`<meta>` tag is the version from the day it went on the home screen and will never change. Read the
running version from the API, not from the document: the point is to detect a mismatch between the
two.

### Reload is a CONTROL, never a gesture

No pull-to-refresh gesture.

**Two vertical drags are the same movement, and no threshold separates them.** A drag at the top of
the page and a drag down the right edge of it (a side timeline) are one gesture as far as the
platform is concerned, so the app has to guess which was meant and is wrong for somebody either way.

**And a gesture has no name.** You cannot label it, point at it in a message, read it out over the
phone, or switch it off on one screen without the reader wondering why it stopped working. A
control can be looked at and named. So an app owns **at most one** gesture, and only where it cannot
be a control (a scrubber *is* a drag). Refresh is not that.

**What replaces it: a Reload item in the account menu.** Installed there is no address bar, no
reload button and no gesture at all, and when the staleness is the service worker itself the app
cannot even tell you, because the code that would say so is the code that is stale. **Test that the
control exists**: taking the gesture away without adding the control puts the stale shell back.

Turn the browser's own vertical behaviours off alongside it where the app owns the viewport: the
rubber band reads as the list having ended, and double-tap zoom scales the *chrome*, sliding the top
bar off with no way back but a reload. **Not** text selection, and **not** the browser's Back: an app
that eats Back is one people cannot leave.

## 6. The connection light

**Required.** On hotel wifi and mobile data through a tunnel, *"nothing is happening"* and *"the
network is gone"* look identical, and the failure that bites (an upload cut at the edge's timeout)
is one a person could have predicted from a bad link.

- A small fixed dot in a corner, coloured `--success` / `--warning` / `--danger`.
- **Rendered hidden and only ever filled in by script.**
  For: with JavaScript off a permanently grey light claiming to know something is worse than no
  light.
- Probe `/ping` (or the app's health route) **every 30s while the tab is visible, paused when it is
  not**, plus on the `online`, `offline` and `visibilitychange` events. The route is unauthenticated
  and content-free, with any `bytes` parameter capped.
- **The service worker must bypass the probe route explicitly.**
  For: otherwise it answers from cache and reports a perfect link with the cable out.
- **Put it where it does not sit on the app's own content.** The corner is not the rule; being
  visible and not in the way is. Whatever the app chooses, the module must preserve it: placement is
  a class in the app's markup, and `ui/netdot.js` adds state classes with `classList` rather than
  assigning `className`, which would wipe it.
- **The readout is optional.** A ping figure is useful where there is room; where there is not, a
  bare traffic-light dot is the right answer and the measurement lives in `title`/`aria-label`. Omit
  the inner `<span class="net-label">` and the module writes no text, but the accessible name is
  then the only name it has, so it is not optional.
- **The house thresholds are <300 ms good, <1000 ms fair, worse is poor**, and they are shared on
  purpose. A second app adopts the number rather than re-deriving it. Deviate only where the app's
  slowest operation is *materially* different, and then write the measurement and the reason in the
  file. A threshold has a reason attached; the default is that the reason is this paragraph.
  For: they derive from the slowest operation (past a second the edge's ~100 s limit starts to
  matter for a photo upload), and two apps on the same phone reporting the same link differently
  makes both untrustworthy.
- **One light per bar.** Where the bar already carries a status light (an attention dot, an update
  dot), the connection state goes INTO it, not beside it: a lost link turns that light `--danger`
  whatever it said, and its label leads with "<App> unreachable". Whoever has no such light (a
  non-admin) still gets the bare connection light, hidden until the first probe. Reference: HMC
  `app/pages.py` `bar()`, `app/static/hmc.js` `health()`.
  For: an attention dot and a connection dot, both green, side by side read as one thing said
  twice, and green beside green does not say which of the two would change.
- Optional throughput sample (64 KB) only when latency suggests it is worth taking.
- `navigator.onLine === false` short-circuits to offline without a request.

## 7. Navigation

- **Every sub-page carries a Back control**, and it is a **real link with an `href`**, not
  `history.back()`. It works with JavaScript off, survives the page being opened from a shared URL
  where there is no history, and lands somewhere predictable. An app with no sub-pages (one route,
  every panel an overlay dismissed in place) passes this trivially, but **the rule bites the moment
  one shareable deep link exists**, which `blocks/mobile.md` rung 4 asks you to add for universal
  links. Note the dependency where the future URL scheme is described.
- **Never make the main menu the way back.** A drawer is for jumping sideways, not for retreating.
- **Switching between projects is not menu work either.** One tree, one trip, one tab: a strip above
  the content, one tap, the same strip in every app because it is one vendored stylesheet. The rule
  and what a tab may carry: `../blocks/ui.md`, "One project per tab".
- **Installed, there is no browser chrome at all**: no address bar, no back button, no tabs. So
  **anything that navigates is a one-way trip**: an `<a href="/export.ged">` points the only window
  at a download and `window.open()` opens a second chromeless view; in both cases the way back is
  force-quitting the app.
- **A PRODUCT WITHOUT `<hm-bar>` IS A ONE-WAY TRIP TOO.** HMC's tile or link to Grafana (or any
  third-party product mounted on the origin) navigates the only window to a page that has no way back
  to HMC. Our apps carry the bar; a product that does not needs a link back put into its own UI (HMC
  writes a "Back to HMC" dashboard link into every Grafana dashboard it makes). Before linking a new
  product from an installed app, name its way back.
- **A DOCUMENT OPENED FROM THE APP IS A ONE-WAY TRIP TOO**, and the link looks harmless.
  `<a href="/files/12">booking.pdf</a>` hands the file to the browser, whose own PDF viewer takes the
  entire screen with nothing on it to come back with. **No styling fixes it, because the screen is
  not yours any more.** Render the document into your own page instead: pages as `<img>` (`pdftoppm`,
  already in the image for OCR), the top bar and the Back link still on screen, and the original one
  tap further in for the cases the picture cannot serve (a barcode to be scanned, a file to be
  forwarded). Two details: **cache the rendered pages with a version in the filename** (the
  `thumbs.VERSION` rule: a cached copy is never regenerated), and **put them in the offline copy
  beside the original**, or the viewer is a blank screen in precisely the situation an offline copy
  exists for. Keep the formats the OS handles better than you do out of it: a `.pkpass` goes straight
  to iOS, which offers Apple Wallet.
- **Hand over files without navigating:** fetch the bytes, then try the **Web Share sheet with a
  `File` first** (the native iOS path: Save to Files, AirDrop, Mail, with the app still underneath)
  and fall back to a blob URL with a synthetic `<a download>`. Try share *first*, not as a fallback,
  because iOS honours `download` inconsistently and a blob that opens inline is the trap again.
  `AbortError` means the user dismissed the sheet, a decision and not a failure, so do not then
  deliver the file by the other route. Revoke the object URL on a delay; Safari cancels an in-flight
  download if it is revoked immediately.
- Detect installed mode with `matchMedia('(display-mode: standalone)').matches ||
  navigator.standalone === true`.
- **BACK MEANS THE PLACE YOU LEFT, and the anchor is an ID, not a pixel.** Back from an item opened in
  a long list must not lose a list somebody had scrolled through for two hundred items, and back from
  a random item must not give a *different* random item: "back" cannot mean *somewhere else*. Record
  what you are leaving when you leave it (the view, and **which item** you opened), and on the way
  back render that view and scroll **that item** into view. Keep a remembered `scrollY` only as the
  fallback for a card that has since been deleted or filtered out. Load pages until the anchor is
  there, bounded by the list's own "no more", and **flash it once** so it is visible that something
  was restored rather than kept by accident. Two details: the view-loader's "start at the top" stands
  down while a restore is pending, or it wins on a slow page; and a randomiser keeps a trail of what
  it has shown, in memory, so that going back re-opens *that* one.
  For: the list comes back with page one loaded, so a remembered 5000px clamps to the bottom of a
  short page and lands nowhere near.

## 7b. The shell settles LATE, and no headless browser will show you that

A band of dead space along the bottom of the canvas, in Safari **and** installed, that every render
check calls clean.

**The mechanism.** A library that measures its container once (React Flow, a chart, anything with a
`ResizeObserver` and a paint layer) takes that reading when the component mounts. On a phone the
shell is not finished at that moment: **the top bar wraps to a second row when the search field no
longer fits, and the browser's toolbar retracts a beat later.** The container it measured no longer
exists, so its pane is full height while the layer it *paints* is short, and the difference is a
strip of nothing at the bottom.

**Two lines fix it, and both are worth having:**

- **Nudge a re-measure once the shell has settled**: `window.dispatchEvent(new Event('resize'))` at
  ~60ms and ~600ms, and on `visualViewport`'s `resize`. Cheap, idempotent, and the documented way to
  ask.
- **The container paints its own background**, so anything the pattern layer fails to cover is the
  page colour rather than a hole. The worst case becomes a band without texture instead of a band
  that reads as broken.

**A headless browser has no dynamic toolbar and no wrapping status bar**, so the condition cannot be
produced there: every measurement says the shell fills its viewport. The diagnosis moves only with
numbers FROM THE DEVICE.

**So, for anything viewport-shaped on a phone:**

1. **Do not trust a headless pass.** It is evidence about your CSS, not about iOS. State that in the
   commit rather than calling something verified.
2. **Put the numbers in the app.** An installed PWA has no address bar to type a diagnostic URL into
   and no console to open, so a line in the help screen reading
   `inner · visual · screen · safe-b · installed` is the only oracle you have; keep one permanently.

   **Include `outerHeight`, and make it a FILE rather than a line.** `outer 932` against `inner 873`
   on a 932 screen says the **window is the whole screen while the layout viewport is 59px shorter**:
   those 59px are *outside the page*, unreachable by any element and unpaintable by any stylesheet.
   `inner`, `visual` and `screen` cannot distinguish "the app is short" from "the app was never given
   the pixels"; `outer` can, and it is free.

   Five numbers read off a phone and typed into a chat is one round a day and one place for a digit
   to go missing. Export the **whole state as JSON through the share sheet**: geometry and the
   browser's description of itself, never user data, because a diagnostics file is made to be
   forwarded. **Have it say what it was taken through**: the button lives in a panel, so the panel is
   over the screen every time, and boxes read "not present" and every hit test names the modal.
   Record the current view, any covering overlay, and whether the component under suspicion mounted
   at all; a reading that cannot say where it came from is not interpretable.

   **An elimination is worth more than a guess.** If a value is changed as a fix (the status-bar
   style from `black-translucent` to `default`) and the next reading is *the identical number*, the
   cause is eliminated with no rebuild and no round. If a permanent readout exists, old readings are
   evidence; date them.
3. **Compare two apps only when they are comparable.** An app with no canvas at all is "unaffected"
   by a canvas bug and is no evidence about shells.
4. **A wrong fix shipped twice is a process failure, not bad luck.** Hand an untestable change to
   whoever has the device *before* calling it a fix.

## 7c. An About screen, and the version is the point of it

**Every app has one, reachable without an account.** It answers the three questions a support message
cannot: *what is this*, *which version am I on*, and *how do I use it*.

- **The version comes from the unauthenticated version route** (§8b of `guardrails.md`). Fetch it
  `no-store`. **Installed, there is no address bar and no menu**, so this screen is the only place
  the number exists.
  For: a version you can only read while signed in is the one you cannot quote when the thing that is
  broken is signing in, and a cached version string is confidently wrong about the one fact every
  report opens with.
- **Say whether it is running installed or in a browser.**
  For: half the reports that begin "it does nothing" are about the installed copy behaving
  differently from the tab beside it, and nobody thinks to mention which they are looking at.
- **The instructions live here, not only in the repository.** The README says the same things
  (`blocks/docs.md`) and the two are written together.
  For: the person who needs them is holding a phone.
- **A guest gets it too.** "What is this and which version" does not need an account to be worth
  answering.

## 8. iOS limits to design around, not against

- **AN INSTALLED APP KEEPS THE `<head>` IT WAS INSTALLED WITH.** The meta tags iOS acts on
  (`viewport`, `viewport-fit`, `apple-mobile-web-app-status-bar-style`, `apple-mobile-web-app-capable`)
  are taken when the app is added to the home screen. **Redeploying does not update them.** Your
  service worker can be network-first, the document fresh, the CSS new, and iOS still lays the app
  out to the head it snapshotted. **A change to the head or the manifest is not deployed until the
  app is re-installed.** Say so when handing one over, make re-install step one of testing it, and if
  the numbers do not move at all across two opposite changes, suspect the shell before you suspect
  your reasoning. Removing the app from the home screen and re-adding it fixes a band along the
  bottom with no code change at all.
  For: every head change since the original install is invisible, so fixes are tested against a shell
  that cannot show their effect and the readings that "eliminate" them eliminate nothing. Same shape
  as the icon-by-URL trap above: iOS caches install-time artefacts far more aggressively than
  anything else you will develop against.
- **No Web Share Target.** Sharing a PDF from Mail *into* an installed web app is impossible on
  iPhone. If documents arrive by sharing, the ingest path must be something else (a Telegram bot),
  keeping the PWA for reading and editing.
- **No background sync.** An upload happens while the app is open or not at all. Queuing for later is
  a promise the platform cannot keep.
- **Safari evicts script-writable storage.** The cache is a courtesy for a flaky signal, never the
  offline plan.
- **iOS kills the web content process** under memory pressure and the page reloads with *nothing*
  running: no `onerror`, no `unhandledrejection`, no error boundary. The only way to see it is from
  the *next* session: write a breadcrumb (view, query, size of what was on screen) to `localStorage`
  while running, clear it on clean unload, and report it at startup if it is still there (hmtree's
  `crashwatch.ts` is the model).
- **Pinch on macOS Safari is not a `wheel`+`ctrlKey` event**: WebKit sends proprietary `gesture*`
  events, so a canvas that zooms must claim those too (hmtree's `useSafariPinch`).
- 16px minimum on fields and 44px targets — see `style.md`; on iOS these are behaviour, not taste.

## 9. Before calling it done — on a real iPhone

0. **If you changed anything in the `<head>` or the manifest: delete the app from the home screen
   and add it again first.** iOS acts on the head it installed with, so until you do, you are testing
   the previous build's shell with the current build's code.
1. Add to home screen. The label reads `HM<App>`, the icon is the current artwork.
2. Aeroplane mode, open it: the app's own offline page, not Safari's.
3. Sign out, then look in Cache Storage: nothing of the account survives.
4. Change the icon, redeploy, re-install: the new artwork appears.
5. Export/download something: the app is still there afterwards.
6. Open a sub-page from a shared link with no history: Back still goes somewhere sensible.
7. Watch the connection light on a deliberately bad link — it must move.
