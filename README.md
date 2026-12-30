# hmkit

**Shared tools, interface components and specifications for [HMC](https://github.com/labmk/HMC) applications.**

To build your first app, start with the [development requirements](guardrails.md) and
[application architecture](blocks/architecture.md). For an existing integration, use the
[contract](contract/spec.md) to check what the server and client exchange.

## Common tasks

- [Design an interface](design/style.md) and [browse component examples](ui/gallery.html).
- [Test an integration](blocks/testing.md) with the [mock server](tools/mock-hmc).
- [Write a README or user guide](blocks/docs.md) and run `tools/docs-check ../your-app` from this checkout.

## Find a reference by task

| Task | Read |
|---|---|
| **starting a new app** | `guardrails.md` §0–§3, then `blocks/architecture.md`, then this table again |
| **building a tool, not a service** | `blocks/single-binary.md` — one executable, loopback, possibly air-gapped |
| **putting icons in a row** | `blocks/ui.md` → "Icons, and the grid they sit on" — the cell, the signs, what wraps |
| **a before/after split view** | `blocks/ui.md` → "A before/after comparison follows the pointer, not a range" |
| **choosing a glyph, or laying out a top bar** | **`ui/icons.js`** (vendor it; **`ui/icons.json`** if the app cannot import JS) + `blocks/ui.md` → "The same concept gets the same glyph" and "Where they go" |
| **a page that maps things to where they go** | `blocks/ui.md` → "The mapping board"; vendor **`ui/board.js`** + **`ui/board.css`** |
| **deciding what goes on a screen or menu** | `blocks/ui.md` → "Every element is a step in a journey": write the journeys, draw only what they touch |
| **designing or evaluating an app's interface: where Home, search, tools, sections go** | **`design/maui.md`** (MAUI, the shared framework, with the evaluation steps), then **`ui/maui.html`** for the mock-ups |
| **building any screen** | `design/style.md` + `design/tokens.css` (vendor it), then **`ui/gallery.html`** for the actual markup |
| **making it work on a phone** | `blocks/mobile.md` — the ladder: view → PWA → offline → native upload client |
| **carrying the data offline, syncing it, writing offline** | `blocks/sync.md` — revision log, tombstones, complete-or-previous copy, idempotent outbox, conflicts |
| **reproducing a native gesture bug** | `blocks/testing.md` → "Native gesture checks use the reported build and resolved screen", then `blocks/mobile.md` → "SwiftUI: a pinch must not start on a tappable child" |
| **making it installable on a phone** | `design/webapp.md` — naming, offline tiers, connection light, Back |
| **standing up a fresh deployment, or an empty state** | `blocks/onboarding.md` — first project, first data (the first admin and a forgotten passphrase are HMC's) |
| **first-run onboarding, page by page** | `blocks/onboarding.md` §1c — eight pages in one order, each skippable, restore before anything writes |
| **somebody else deploying it** | `blocks/deployment.md` → "Deployment by an external person" — HMC as the route in, the five decisions, what degrades; `blocks/docs.md` for the README |
| **adding accounts, roles or sharing** | `blocks/accounts.md`, then `guardrails.md` §4 |
| **passkeys, or any WebAuthn** | `blocks/accounts.md` → "Passkeys" — the secure-context trap and the permanent RP-ID choice, who enrols, and the admin toggle |
| **publishing an app to the internet** | `blocks/security.md` → "Before it goes on the internet" — the pass, and a tunnel is opt-in after it |
| **linking to another app's entity** | **`blocks/federation.md`** — retired as a peer contract: apps never call each other; URI plus cached label, resolved through HMC (`contract/spec.md` §11, `resolve`) |
| **taking files from HMC, answering its search, reporting own uploads, scoring for auto-routing** | **`contract/spec.md` §11**: `ingest`, `resolve` (+ `DELETE` = undo), `search`, `events`, `classify`; `tools/mock-hmc`'s demo is the reference |
| **HMC, managed mode, or enrolling an app** | **`blocks/governance.md`** — two modes, no peer exchange, SSO token verified locally, base path + mount gate, central settings |
| **making the app deployable from HMC on a new host** | **`contract/spec.md` §9** — `hm-deploy.json`, the `hm.deploy` label, `tools/deploy-check` in CI; publish per `guardrails.md` §8c |
| **saying what an update brings** | **`contract/spec.md` §9b** — the `hm.changes` label from `CHANGELOG.md` by `tools/changes-label`, at the build; a `Breaking:` line per release that needs one |
| **an app setting, or who may use the app** | **`contract/spec.md` §4 App state** (1.65): declare `settings` in the document, read them with `tools/hmstate.py`, take the level from the token's `apps`; an app runs only under HMC and nothing is pushed into it (contract 2.0) |
| **using an AI model (OCR, extraction from text or a picture, search vectors, Q&A, descriptions)** | **`contract/spec.md` §10**: declare the purpose, take it as a `purpose` setting, keep working with backend `none`; never hardcode a model |
| **serving the contract, verifying an HMC token, passing the mount gate** | **`contract/spec.md`** (the record; schema + token vectors beside it), then `tools/contract-check` and `tools/mount-check` in the app's CI; `ui/hm-bar.js` for the switcher; `tools/mock-hmc` to develop without HMC |
| **deciding what one deployment IS** | `blocks/onboarding.md` §1b — profiles bring modules, fields, analysers and the look |
| **adding an admin page** (managed: an app's `menu`, contract 1.71, no page) | `blocks/admin.md`, `blocks/settings.md` |
| **merging or renaming folds** | `blocks/settings.md` → "Merging folds" — the loader and the summary are keyed by an id, and both fail SILENTLY |
| **nesting a fold inside a fold** | `blocks/settings.md` → "Subfolds" — a parent shows the WORST of its children, and depth stops at three |
| **a settings or admin menu (rows that open pages)** | `blocks/settings.md` → "A menu node is a page" — one node, one path, rendered by the server; nothing slides or covers |
| **a setting with known values (a mode, on/off, an app from a list)** | `blocks/settings.md` → "A value from a known set is a dropdown" — a text box only where typing protects something; draw an app setting by its `type` |
| **a field that loses focus after one character** | `blocks/ui.md` → "A component declared inside a render is a new component every render" — the DOM is correct in every snapshot |
| **showing whether an integration is set up** | `blocks/ui.md` → "The traffic light" — three states, as words, fill as well as hue |
| **adding an AI provider** | `blocks/llm.md` → "The providers are a registry" — two request shapes, and never a second AI config |
| **writing a check about words on a screen** | `blocks/testing.md` → "A state and a sentence that disagree" — assert the string KEY, never the words |
| **proving that a check works** | `blocks/testing.md` → "A check asserts the invariant, not the structure" — red against the build that predates the feature proves nothing |
| **deploying one image several times** | `guardrails.md` §2b → "the deploy script takes the app as an argument" |
| **removing an account, or a bulk-action list** | `blocks/accounts.md` → "Removing an account", `blocks/admin.md` → "Bulk operations" |
| **importing or exporting data** | `blocks/data.md` — and **"an exporter and an importer are two column lists, and they drift"**: only a round trip notices |
| **serving a file somebody downloads** | `blocks/data.md` → "A download filename goes out as latin-1" — `isalnum()` is a Unicode question, and it 500s on the first name that is not ASCII |
| **adding backups** | `blocks/backup.md` (in-app), `guardrails.md` §7 (server-side) |
| **letting an admin empty part of the data** | `contract/spec.md` §15 (`admin.reset`), `blocks/admin.md` → "Resetting data" |
| **showing a person how many things wait for them** (a tile or app-icon badge) | `contract/spec.md` §11 `badge` (the app's items) and §4 Badges (HMC adds Attention, counts each once); a client never adds two routes itself |
| **timing a model that runs inside the app** | `contract/spec.md` §10 (`admin.benchmark`, `ai.benchmark`) |
| **changing the database schema** | `blocks/architecture.md` → *`create_all` is not a migration* |
| **writing a file another program reads** (GEDCOM, iCalendar, a CSV for somebody else) | `blocks/portability.md` → "An interchange format's vocabulary is not the app's wording" — a round trip through your own importer proves nothing about it |
| **moving an app to another box, or leaving** | **`blocks/portability.md`** — export, redeploy, import; what refuses and what must not |
| **setting up a new deployment** | `guardrails.md` §2b — uid, port, data dir, backup, and the LAN name over HTTPS from day one |
| **deploying a third-party product** | `guardrails.md` §2c — pinned tags, own uid, its real health code, shadowed files |
| **building or changing a client SDK (Swift, Kotlin)** | **`contract/spec.md` §14** and §5's session rules: vendor `sdk-cases.json` with the schemas, pin it with the mock to one hmkit commit, run every case through the SDK's public API against `mock-hmc --test-control`; `tools/sdk-cases` is the reference runner |
| **letting a native client draw the app's content (lists, detail, edit form)** | **`contract/spec.md` §13**: `views` returns `hm-views/1`, entities with typed fields, roles, layouts, actions; `tools/mock-hmc`'s demo has one entity per layout |
| **adding logs, metrics or health** | `blocks/observability.md`, `guardrails.md` §6; declare them to HMC in **`contract/spec.md` §12** (`observability`: metrics path, series with meaning, optional dashboard) |
| **deploying it anywhere** | `blocks/deployment.md`, `guardrails.md` §2, §3, §5 |
| **publishing it to the internet** | `guardrails.md` §5 — the list of known problems first |
| **publishing it, or integrating someone else's work** | `blocks/oss.md` — which licences may come in; the blocking item is "no real people" |
| **cutting a release, or picking an image tag** | `guardrails.md` §8b — `VERSION` is x.yy.z and the tag is that number without the dots, always four digits |
| **updating a dependency or a base image** | `blocks/security.md` |
| **making a thumbnail or any resized copy of a photo** | `blocks/data.md` → "A picture derived from a photo applies its orientation": `exif_transpose` first, rebuild the old ones, version the URL |
| **serving back a file somebody uploaded** | `blocks/security.md` → "Serving back an uploaded file": inline only PDF and images, the rest an attachment with CSP `sandbox` |
| **rendering a PNG or image of user text on the server** | `blocks/security.md` → "Drawing an image from someone else's text": SVG + `resvg`, never a headless browser |
| **on call, something is broken** | `blocks/maintenance.md` |
| **writing tests** | `blocks/testing.md` |
| **putting checks in CI** | `guardrails.md` §8c — GitHub Actions; tests, tags and pins, and see a check fail once |
| **translating it** | `blocks/i18n.md` |
| **showing a date, a time or a calendar** | `blocks/i18n.md` → "Dates, times and weeks are European": Monday first, 24-hour, day-first; vendor **`ui/datetime.js`** and **`ui/date-picker.js`** for date entry, run `tools/locale-check` |
| **sending a message to a human** | `blocks/notifications.md` |
| **taking input from a chat** | `blocks/telegram.md` — minimal surface, and the photo constraints |
| **a mailbox, mail server, bot, source or feed** | `blocks/plugins.md` — household plugins in the app's own menu |
| **talking to another system** | `blocks/integrations.md` — hold references, hold keys per user, live-or-nothing |
| **reaching for a model** | `blocks/llm.md`; reading scans or documents → "A scan is text first" (OCR, then text, head only) |
| **writing docs** | `blocks/docs.md` |
| **starting a session, or wondering what to delegate** | `AGENTS.md` |

## How this repo is organised

```
guardrails.md      around the app: pod, uid, sizing, exposure, probes, restic, drift, promotion
design/            look and behaviour: maui.md (one interface for all apps), tokens.css, primitives.css, style.md, webapp.md
ui/                interface pieces: gallery.html and maui.html (open them), icons.js (+ generated icons.json) + datetime.js + netdot.js + netdot.css, hm-bar.js + hm-bar.css,
                   bars.py + bars.css + bars.js, tabs.css, views.css, settings.html, admin.html
blocks/            inside the app: every piece the table above names
contract/          the HMC contract: spec.md (text, the record), hm-app.schema.json (ingest.scan 1.64; file 1.63; embed.text 1.62; ingest.into 1.26; sync 1.29; ingest.into_only 1.31; classify all/basis 1.32; sync.stage 1.33), hm-settings.schema.json (the `settings` items, §6), hm-deploy.schema.json (the image label, 1.4), hm-views.schema.json (views, 1.13; random, histogram, video 1.14; file 1.25; gallery, filters 1.15; field filters, picture search, entity and many actions, help, theme, ask 1.16; action when 1.28; file input and choice-filter of 1.33), hm-menu.schema.json (the admin menu, 1.21; form reads, catalogue backup and keys, household refs 1.24), vectors.json (token and routing-body verdicts), sdk-cases.json + sdk-cases.schema.json (client SDK conformance cases, §14)
tools/hmai.py      vendored beside hmstate.py: an app's AI calls through HMC's gateway and its ladder, embeddings (spec.md §10, 2.21)
tools/hmstate.py   vendored beside hmtoken.py: an app pulls its settings and people from HMC (spec.md §4 App state); HMC is the one store
tools/contract-check <url> [--token T] [--gov-token G]  validates a running app's /.well-known/hm-app.json, probes its routes; with an admin token also admin.backup/reset/benchmark and routing (§11); a 1.x document and the removed admin keys are refused; the governor's token adds events/classify; a person's token walks sync (§16)
tools/deploy-check [hm-deploy.json]   validates the hm.deploy image label file (contract 1.4 §9) in the app's CI, before the build
tools/changes-label [CHANGELOG.md]    prints the hm.changes image label (contract 1.40 §9b): the newest changelog entries HMC shows as what an update brings
tools/mount-check <url> --base /<app>  the mount gate of governance.md, run against a live app
tools/mock-hmc     stand-in HMC (sign-in, refresh, app list, keys) + a demo app that passes the gate
tests/             the contract tools proven both ways: python3 -m unittest discover -s tests
tools/design-check drift check for the vendored design files
tools/icon-check   rasterises every glyph, measures the ink, writes a contact sheet
tools/netdot-check.mjs  drives the connection light in both engines and asserts what it renders
tools/locale-check [path ...]  Monday-first week, 24-hour clock, day-first dates; fails on in-place date formatting
tools/version-check [repo-path] [base] — a branch that changes anything must move VERSION (§8b);
                   the argument is a PATH and defaults to `.`, not a repository name
VERSION            this repo's own version — x.yy.z, and it moves on every change
AGENTS.md          working rules for a coding agent; CLAUDE.md imports it
```

A rule belongs to one of three groups: **around** the app, **inside** it, or how it **looks**. When
in doubt, it goes to "inside".

## Defaults

- Python 3.13 + FastAPI · SQLite (WAL) + originals on disk · asyncio worker + a `jobs` table
- The app serves its own frontend; Node lives only in stage 1 of the image
- Rootless podman pod (HMC under `hmapps`; rootful only on its allowlist), own uid in the 101xx band, pinned image tag, `exec` probes
- The **app** authenticates every route — never the reverse proxy
- Installable PWA named `HM<App>`, cached shell minimum, connection light, Back on every sub-page
- Light and dark are peers; one vermilion accent; system fonts; no webfonts
- Declared directories hold all durable state; the app snapshots SQLite on request, never on a timer
- Secrets SOPS-encrypted; no real person's data in a repo or an image

**Decided against:** Kubernetes, a service mesh, an identity provider, Postgres or Redis per app, `:latest`
on own images, secrets in ConfigMaps, authentication in the proxy.

## Examples

The rules are applied in these repositories:

- **hmtrip** (`github.com/labmk/hmtrip`) — document import with a web app: two extraction paths
  reconciled per field, server-rendered UI that works with JS off, offline package, Telegram
  ingest, TOTP, connection light
- **hmtree** (`github.com/labmk/hmtree`) — SPA over a shared record bank: one authorisation module,
  GDPR access/portability/erasure, internal WAL-safe backups, OTLP logs and metrics with no
  dependencies, crash reporting for process kills
- **kopusha** (`github.com/labmk/kopusha`, mirrored to the forge) — a tool instead of a service: a
  single Go binary with the UI and query engine embedded, loopback by default, no auth layer,
  nothing fetched at runtime. Origin of the token structure in `design/`, of
  `blocks/single-binary.md`, and of the update-check-that-only-reports pattern.

### Localized action forms

Run `tools/sdk-cases run --only views.hmtrip-journey` to check the HMTrip **Add a journey**
fixture. In a native client connected to `tools/mock-hmc`, open the demo app's **Trips**,
then **Spring trip** and **Add a journey**. Set the household language to German to see the
translated inputs. The fixture accepts the travel code `train` when the selected label is
**Zug** and returns that code on the trip. The case also checks English fallback.

Enable localized input maps in live app responses only after the native form renderers support
them and incompatible Android builds are excluded.

## Who does what

The working rules and the git flow are in `AGENTS.md`.

## Changing this repo

- A rule arrives by promotion: something a second app could hit, written with its one-line purpose
  in the file `guardrails.md` §11 names, in its own PR, in the same change as the fix that found it.
- `promote: <rule>` on `labmk/hmkit` only for a rule that cannot land now, with the finished
  text and a grep verify.
- Branch, PR, merge, delete the branch; move `VERSION` (`tools/version-check`).
- Docs follow `blocks/docs.md`; `tools/docs-check --kit .` checks this repo.

Made with AI, directed by a human: [AI declaration](AI-DECLARATION.md).
