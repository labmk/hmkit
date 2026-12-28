# Governance: products, and the one app that governs them

The design, every tension and its mitigation: `HMC/docs/solution.md`. The checklist:
`HMC/REQUIREMENTS.md` (G1-G9).

**Why governance.** Uncoupled products each deploy, sign people in and expose themselves; for one
household that meant a tunnel, a sign-in, an admin page and an upload path per app, plus a peer
contract (`federation.md`) that invites N² relationships and an authorisation model across every
pair. Governance moves everything *between* products, and everything about who may use one, into
one place.

## One mode: an app runs only under HMC

The product is **enrolled** in HMC. HMC deploys and updates it, signs people in to it, administers
it (settings, access, backup, reset: HMC's menu, never a page of the app's own), routes uploads into
it, mounts its UI at `/<app>/` on its own origin and is its only door to the internet and to
`hmobile`.

**There is no standalone mode** (contract 2.0). An app started without HMC's key, audience and
`managed_by` refuses to start.
For: a second mode is code, tests and guidance kept alive for a path nobody runs, and each rule of
it (the first-admin window, the username fallback, the passphrase form) is a second way in that
HMC's throttling, revocation and audit never see.

**Products never talk to each other.** Not a GET, not a link lookup, not a shared user directory.
Every cross-app flow is HMC's: routing a photo to two archives, resolving a trip's pictures, one
search.
For: one contract per app, one authorisation model, and an app that can be tested alone because it
never has anyone else to call.

## The invariant, restated

**`unenroll` leaves the app's data untouched.** HMC never holds an app's data at rest and never
reaches into its database or volume, so removing an app from HMC deletes none of it and costs
convenience and nothing else; the app cannot serve without HMC (2.0), so enrolling it again is the
way back. HMC being *down* is a different case and is not free (WAN and SSO stop for every app);
that cost is accepted and mitigated in `HMC/docs/solution.md` T4/T14.

## What a product must do to be governable

Every app does these, because the day it is enrolled is too late to retrofit them:

- **Serve the contract** at `/.well-known/hm-app.json`, relative to its base path, and pass
  `tools/contract-check` in CI. Paths inside it are relative.
- **Serve under a configurable base path**, `HM<APP>_BASE_PATH`, default `/`. No root-relative
  `/api` or `/assets` anywhere: mounted, a root-relative link lands in another app. CI runs the
  suite at `/` and at a base path.
  **Setting it moves every path someone configured from outside, in the same change:** the
  in-container liveness probe, the Prometheus job and the blackbox target all name a path, and none
  of them fails loudly (a probe left on `/health` after `HM<APP>_BASE_PATH=/<app>` answers 404 and
  podman restarts a healthy app every ~90 s). `grep` the manifest for every path before flipping the
  variable.
- **Declare `settings` in the document** (required): every instance setting with type, default,
  help text, whether it is secret, whether it may be a reference to a central entry. HMC stores the
  values and the app pulls them (`settings.md`).
- **Accept an SSO token by configuration**: HMC's public key and the app's audience in config; unset
  means the app refuses to start, never "trust any token". The token is **identity and the app's
  level** (`apps` claim), nothing else.
- **Split authorisation at the app's door.** *Who may use the app, and as user or admin* is one
  level per person, `off` / `user` / `admin`, set on HMC People and carried by the token's `apps`
  claim; the app reads it from the token, keeps no copy and no account table, and refuses a token
  without an entry for itself with 403. *What is inside* (projects, trees, archives, sharing) stays
  the app's, because every app's model is domain-specific.
  For: with both halves in the app, People had to link an HMC name to a local account by hand and
  HMC had to borrow an admin identity just to know which tiles to show.
- **An app has no ACCOUNT management, and keeps its CONTENT administration.** Users, roles,
  pending accounts and credential resets are HMC's. What is inside (who sees which trip, bans,
  plugins, export) stays in the app for its admins, reached through the origin like any other page.
  For: HMC does not hold content permissions, so hiding them in the app deletes the feature (trips
  can no longer be assigned to anyone).
- **Authenticate everything but the allowlist** (health, version, contract, static shell). An
  anonymous or public mode must be off to enroll and **locked off while managed**.
  For: a runtime toggle outlives any check done at enrollment, and an app serving without
  authentication is too much risk on the shared origin and HMC's tunnel.
- **Namespace the browser origin**: `localStorage`, IndexedDB, Cache Storage keys prefixed
  `<app>:`; cookies `Path=<base>/` with a prefixed name; service worker at `<base>/sw.js`, scope
  `<base>/`. **Never clear the whole origin** (`localStorage.clear()`, deleting every cache).
  For: mounted, the origin is everybody's.
- **Strict CSP**: `script-src 'self'`, no `unsafe-inline`, no `unsafe-eval`, `object-src 'none'`,
  and no user-supplied HTML rendered unsanitised.
  **A CSP is verified by driving the app under it, not by `mount-check`.** The tool parses served
  HTML; it cannot see an `onclick="…"` built by JavaScript or an image fetched at runtime (95 inline
  handlers in `app.js` pass it, then the CSP silences them; third-party images and
  `fetch(data_url)` are refused). Before the first deploy under a new CSP, sign in, click through
  every view in Chromium **and** WebKit and fail on any "Content Security Policy" console line or
  page error. The host browsers lack their libraries; the `mcr.microsoft.com/playwright/python`
  image on homesrv has them (`hmedia tools/csp_crawl.py`).
  **Delegating the handlers renames an attribute other code may select on.** After `onclick`
  becomes `data-on-click`, a `querySelector('[onclick*="…"]')` matches nothing, with no console
  line and no error: a missed node is silent (a select bar showed two empty buttons on phones). In
  the same change, `grep` the code for the old attribute name in selectors and give every element
  that code looks up an id.
  **A delegated handler's first parameter receives the event when the element carries no
  arguments.** A dispatcher that calls `handler(...dataArgs, event, element)` hands a bare
  `data-on-click="f"` its event as argument one, so `f(on = null)` or `f(flag = false)` reads a
  truthy object where it expected "nothing passed" (a Done button sets select mode to the event and
  never leaves it). A handler whose first parameter is optional accepts only the type it means
  (`typeof on === 'boolean'`), or every element that calls it passes `data-args`. A browser check
  drives such a control **by clicking it**; calling the handler from the test passes no event and
  stays green.
- **Render `<hm-bar>` first in `<body>`, on every page, unconditionally** (`ui/hm-bar.js`). It
  hides itself when nothing answers at `/_hmc/`, so a local run and a test server cost nothing.
  Mounted it is **not decoration**: it is the only thing that renews the 15-minute `hm_access`
  cookie, because `hm_refresh` never reaches an app (`Path=/_hmc/`). Without it a person signed in
  through HMC is sent back to a login every quarter of an hour. `mount-check` fails an HTML page
  without the element.
  Signed in it draws **one control, the HMC button**, with the connection light on its corner.
  **Mark the element that holds your toolbar's first controls with
  `data-hm-bar-slot="<your button classes>"`**: the button is prepended there and takes those
  classes, so it sits first in the app's own row and looks like its neighbours. The element itself
  stays first in `<body>` (token renewal, mount-check). Several slots: the first displayed one wins
  (a phone top bar and a desktop side column). A page without a slot gets the button in a row of its
  own.
  **The button is a link to HMC's home page**, no side panel. Home already lists the apps, the one
  search (contract 1.8 §11), upload and, for an admin, Settings, which is HMC's one Settings menu,
  so an app never draws a settings link to HMC of its own.
  For: a drawer repeating those rows is a second copy of home, a panel to close first.
- **A client-rendered app must ask the server before showing its login.** The router, on no flag,
  calls the app's own "who am I" route once and lets the answer decide; `403` there means "signed in
  to HMC, no grant here" and gets its own message. The login page is **Sign in with HMC**
  (`/_hmc/login?next=<base>/<route>`) and nothing else: there is no passphrase form.
  For: an SPA that gates its routes on a flag it set itself at local login
  (`<app>:signed_in` in `localStorage`) never sees an HMC sign-in, which leaves only the `hm_access`
  cookie, and that is `HttpOnly`; tokens verify correctly on the server and nobody gets in. A
  server-rendered app reads the cookie on the request and has no gap.
- **A server-rendered page answers a missing or expired sign-in with a page, not JSON.** A GET whose
  `Accept` has `text/html` gets a 401 HTML page with one **Sign in with HMC** button to
  `/_hmc/login?next=<base>/<route>`; an API call and a form post keep their JSON.
  For: `{"detail":"sign in through HMC"}` after an idle phone outlived the refresh leaves opening
  HMC by hand as the only way back.
- **A page refused for a missing grant signs in once more before the 403.** The `apps` claim is
  read from `hm_access`, which lives 15 minutes, so a grant or a level changed in HMC is invisible
  to a session minted before it. On a GET page whose valid token lacks this app, the app sets a
  one-shot marker cookie `hm_regrant=1` (`Path=<base>/`, `Max-Age=60`, `HttpOnly`, `SameSite=Lax`),
  deletes `hm_access` (`Path=/`) and redirects 303 to `/_hmc/login?next=<base>/<route>`. With no
  access token HMC rotates the refresh cookie and mints a fresh token with the current `apps`, then
  returns to `next`; no HMC change is needed. Only a request still refused **with the marker
  present** shows the 403 page, which clears the marker, so a real refusal never loops. An API
  call, a form post and an HMC-signed bearer token keep the plain 403.
  **A page built in the browser** cannot drop an HttpOnly cookie, so its "who am I" route does the
  server half: the first refusal deletes `hm_access`, sets the marker and answers
  `403 {"detail": ..., "regrant": true}`; the router sends the browser to `/_hmc/login?next=<here>`.
  Refused with the marker present it answers without `regrant` and clears it.

The last four are the **mount gate**, and `tools/mount-check <url> --base /<app>` is it: run it in
the app's CI at a base path, and read `contract/spec.md` §2 for the exact rules. HMC runs it by
tooling at enrollment and on every update, and refuses to mount an app that fails.
For: **one origin is one trust domain**. Any script on it acts as the signed-in person in every
mounted app, so one app's XSS is every app's XSS, and a check done by reading is a check done once.

**CI's gate covers only what CI's configuration links.** A script linked only when a feature is
configured (a passkey script behind an RP ID) is never crawled in CI and fails at the first real
enrollment. So the gate at enrollment runs against the **deployed** configuration, and an app's CI
turns on every optional feature that adds a script or a page for its mounted run.

**A bundled frontend is gated only if CI builds it.** A page assembled by a bundler (Vite, esbuild)
exists in CI only in the job that runs node; a test job on a slim Python image serves no bundle, so
`mount-check` never reads its scripts (one unprefixed `sessionStorage` key leaves the app *pending*).
So the job that builds the bundle also runs `mount-check`'s script rules on the built files
(hmtree's `tools/bundle_check.py` loads `js_check` from `vendor/hmkit/tools/mount-check` over
`dist/assets`, the tree HMC crawls).

## What HMC may do

- **Deploy and update**, through `hmc-agent` (root, unix socket, closed verbs), with git as the
  desired state: HMC opens the PR, applies after merge, so `/diff` and the audit trail keep working.
- **Sign people in**: HMC holds the user list; a short-lived signed access token the app verifies
  locally, carrying the household user handle and the person's level in each app.
- **Hold each person's level per app** (off, user, admin) and put it in the token's `apps` claim,
  and in App state's `people`; show an app only to a person with a grant. The app still refuses a
  token without an entry for itself, so a hidden tile is not an open door. Content permissions are
  never HMC's.
- **Own settings**: HMC stores every value of the app's declared `settings`, secrets sealed, and the
  app pulls them (`settings.md`); it shows a value read-only. One store, so nothing to keep in
  agreement.
- **Write into an app, through its contract, as the person**: ingest, undo, resolve. Never the
  database, never the volume, never an admin backdoor.
- **Mount the UI and be the only public door**: the app's own tunnel stops at enrollment; its own
  hostname stays LAN-only as break-glass.

## What HMC must never do

- **Hold an app's data at rest.** Uploads pass through; the ledger keeps hashes and URIs.
- **Hold the age private key.**
- **Run as root itself.** Root lives in `hmc-agent`.
- **Sit on every request.** Tokens are verified by the app, so an HMC restart costs new sign-ins,
  not every page of every app. (`forwardAuth` is rejected for exactly this.)
- **Mount what it did not gate.** OSS products we did not build are linked, never mounted, and so
  is hmaut (Home Assistant).

## Rules

- **One mode: an app runs only under HMC.** Unset trust configuration is a refusal to start, not a
  quieter mode (contract 2.0).
- **No peer exchange.** Products talk to HMC or to nobody.
- **Build for the mount from the first version**: base path, relative contract paths, namespaced
  origin, strict CSP. Retrofitting any of them is a migration.
- **The mount gate is tooling, run at enroll and at every update.**
- **Authentication and the app-level are HMC's, authorisation inside the data is the app's.** No
  anonymous route.
- **Through the contract, as the person, or as an admin.** Never the database, never the volume.
- **Trust is configuration**: HMC's key and audience are set by whoever deploys the app; remove
  them and the app refuses to start.
- **Root in the agent, desired state in git.**
