# Changes

## The lens (7.64.0)

- Contract 2.38: an entity may declare `lens`. A phone sends single camera frames and labels what the app knows in them.

## Automatic as its own setting (7.63.1)

- `models/schema` says Automatic with a `bool` beside the purpose, which every client already draws, not with a backend word.

## What an app reads (7.63.0)

- Contract 2.37: an app declares `ai.reads`, `documents` or `finance`, and an automatic choice of model follows it.

## The alerts chat carries alerts only (7.62.5)

- The dev feed is gone from the notification and security rules; HMC reports new releases.

## Documentation (7.62.4)

- Review documentation wording separately from structural checks and track unfinished work in issues.

## HMTrip localized journey fixture (7.62.3)

- Check translated journey inputs, English fallback and the original travel codes against the mock.

## Reproducible README images (7.62.2)

- Capture real app pages in Chromium with local fixtures and a shared capture tool.

## Documentation examples in one language (7.62.1)

- Match the language of the interface and invented data to the documentation.

## Household-language action inputs (7.62.0)

- Views can localize form labels, help and enum names while retaining the original wire strings.

## What others can do (7.61.1)

- `CONTRIBUTING.md` says what anyone can do with the project and how a change gets in.

## Neutral documentation (7.61.0)

- The README says in three lines what this collection is, and what was decided against.
- All rules are written neutrally: no "we", fewer stories, plain headings.
- `docs-check` reports "we", "our" and "us", and runs in this repository's checks.

## The AI declaration (7.60.0)

- `AI-DECLARATION.md` says what a human does and what AI does: requirements, development, testing.
- `docs-check` warns when a repository has none; `blocks/oss.md` says what it holds.
- A service that is free for non-commercial use only stays off until an administrator accepts its terms.

## Third-party notices are checked (7.59.0)

- `docs-check` warns about a missing `THIRD-PARTY.md` and fails on a package of `requirements.txt` it does not name.
- `blocks/oss.md` says what the notices hold, that the image carries them, and where a credit is shown.

## Publishing, as decided (7.58.1) (7.58.1)

- `blocks/oss.md`: this kit is published like the apps, and what a public repository holds is what is really there.
- CC BY-SA data is allowed as its own file with attribution.
- The finished documentation plan is out.

## Licence check before integrating (7.58.0)

- `blocks/oss.md` says which licences may be integrated, which only as a separate program, and which not.

## Security and contributing pages (7.57.1)

- `SECURITY.md` and `CONTRIBUTING.md`, as every public repository needs.

## Docs a stranger can follow (7.57.0)

- `blocks/docs.md` is the one description of a README and the guides; `oss.md` points to it.
- One page per kind of question: start, tasks, administration, troubleshooting, reference.
- `docs-check` warns about long list items, long sections, placeholders in commands and missing public files.

## Shared bars: HMFin, HMArchive and HMTree registered (7.56.1)

- `design/vendored.map` watches their copies of the bars and icons.
- HMTree no longer vendors the old tab strip and the connection light.

## Contract 2.35: push (7.56.0)

- `GET push`, `PUT` and `DELETE push/<id>`: a phone registers its push token with HMC.
- HMC sends each new Attention item to administrators' phones within 30 seconds of deriving it.
- mock-hmc answers the routes and sends nothing; `push` in `--test-control` stores the credential.

## Shared bars: a line under the count (7.55.0)

- While selecting, `hmBars.count(text, line)` also says a second line, such as what the chosen cards are worth.
- HMNews and HMCards are registered for the bars, and no longer for the old tab strip.

## Shared bars: storage named after the install (7.54.1)

- `bars.js` keeps the scroll position under `<install>:place.<section>`, as `mount-check` asks.
- A subject can carry a number, as a section can.

## Shared bars for the web (7.54.0)

- `ui/bars.py`, `ui/bars.css`, `ui/bars.js`: the MAUI header and bottom bars for an app whose pages Python draws.
- They work without JavaScript as links and menus; the script adds search in place, Select and bars that step aside.

## One title size, names of nine characters (7.53.0)

- MAUI P2: the name is 20 px bold in every app and state; Select turns into its icon where the word takes the name's room.
- A product's `name` has at most nine characters; `contract-check` refuses a longer one.
- HMArchivist is called HMArchive. Its id stays `hmarchivist`.

## What HMTrip taught (7.52.0)

- Icon set: `back`, `fit` and `calendar` are new; an app drops its own drawing when it takes the set.
- MAUI P2: the name box has a fixed width on a wide window. P7: opening a result closes the keyboard first.
- MAUI P10: the subjects are part of the header and stay beside an open archived one.
- MAUI B2: a jump the app makes is not a scroll.

## A download inside an image build is retried (7.51.3)

- CI rule: a file the build fetches itself gets ten tries and a pinned SHA256.

## The contract says settings are web pages in phone apps (7.51.2)

- `contract/spec.md`, Menu: "On hold" is over; a phone app opens HMC's pages and draws none of them.
- `GET /_hmc/search/index` is described as HMC serves it. No contract version: nothing on the wire changes.

## Settings exist once, on the web (7.51.1)

- `blocks/settings.md`: a phone app opens HMC's settings pages and holds no native copy; search does the same.

## MAUI: one interface to learn (7.51.0)

- New framework, `design/maui.md`: ten fixed places, behaviour, look and menu rules, each with a number.
- Evaluation steps for one app at a time, with the kinds of apps and what each may keep of its own.
- `ui/maui.html`: mock-ups of eight apps drawn by one set of bars, wide window, states, settings before and after.
- `blocks/ui.md`: the mark leads Home in every app; the app's main act is a control of its own.
- On a phone the sections stand at the bottom, not in a second row at the top.
- New icon `options`: filters, order and headings behind one button.

## Contract 2.34: a person's icon style (7.50.0)

- Account gains `style`, `sketchy` or `brushy`, set with `PATCH account`; `GET apps` answers icons in it.
- Icon rule: every app icon is drawn in both styles, HMC holds and serves them.
- mock-hmc: `PATCH account` without `email` no longer clears the email.

## HMGames is registered (7.49.1)

- design/vendored.map lists the shared design files HMGames vendors.

## Charts tell their values (7.49.0)

- New block, chart crosshair: values on hover, tap, slide and arrow keys; links move into the box on touch.
- Time range picker: From and To for months are two short lists, never `type=month`.

## HMCards is registered (7.48.2)

- design/vendored.map lists the shared design files HMCards vendors.

## Libraries do not report home (7.48.1)

- `ORT_DISABLE_TELEMETRY=1` in every image that carries onnxruntime, and how to check a new library.

## Contract 2.33: an agent hands a document in (7.48.0)

- `readings` gains `hand`: an agent gives the app a new file and has it taken, in one write.
- The app's own models never read a document handed in, with the hold on or off.

## Contract 2.32: an outside agent reads documents (7.47.0)

- An app may declare `readings`: list, instructions, take, submit and release, governor's token only.
- A taken or held document is never sent to a model by the app; a submitted reading never climbs.
- HMC offers them as MCP tools under the token scope `readings`.

## Rules from the menu rework (7.46.2)

- design/style.md: 16 px between a button and what stands above it; a file input's button is centred.
- blocks/settings.md: one form for one question, no file count while a page opens, an empty list shows Add.
- blocks/sync.md: a walk draws again only what moved, counted by triggers.

## A worker with other work need not wait (7.46.1)

- tools/hmai.py: `patience = 0` answers `Busy` at once, so a worker does something else and comes back.

## Contract 2.31: a busy machine is waited for (7.46.0)

- The gateway answers 503 `busy` with `Retry-After` while another local model has the machine.
- tools/hmai.py repeats the same request after that time, up to an hour, 10 minutes for `text.ask`.
- Waiting never climbs to a stronger model and never hands an item to a person.

## Home and the bar are paper (7.45.0)

- design/style.md: one look for the bar, app tiles, counts and names on web, iPhone and Android.
- No client puts glass, blur or tint on an app tile or round a bar control.

## Contract 2.30: a choice tab's default name and unread counts (7.44.0)

- A choice filter may name its unfiltered choice: `default_label`, else All.
- Its choices, and the unfiltered one, may carry `unread`; absent is unknown, 0 draws no badge.
- `seen` is a route that marks a choice as looked at; reading a list never does.
- The mock's trips have a boards filter with all three; `sdk-cases` gains `choice_seen`.

## HMNews' tab strip is checked for drift (7.43.1)

- `design/vendored.map` lists HMNews' copy of `tabs.css`.

## Contract 2.29: a widget card says what it is for (7.43.0)

- A card may carry `role`: `agenda`, `trip`, `photo` or `news`.
- A `stat` may carry `starts`, and a trip card up to 30 `places`.
- HMC ships 2.29 before an app sends them; an older HMC refuses the whole read.

## A PDF's text layer can be a cipher (7.42.1)

- blocks/llm.md: drop a glyph-keyed ToUnicode map, compare two readers' digits before a model reads.

## Contract 2.28: plugins only in the app's menu, a region in the Location (7.42.0)

- A settings item with `place: plugins` is refused; no app declares one.
- A Location may carry `region`, an ISO 3166-2 code, sent to apps on 2.28.
- An upload HMC delivered meets the kind rules once the app's event names its kind.
- blocks/ui.md: write a control's label or icon only when it changes (WebKit drops the tap).
- HMRadio's shared design files are in `design/vendored.map`.

## Finished plans removed (7.41.1)

- `docs/plans/` keeps open issues only: the offline and kind-rules plans are gone, their rules are in
  contract §16, §13 and blocks/sync.md.

## A change is sent directly, and the latest wins (7.41.0)

- blocks/sync.md: with a connection a change goes straight to its app; the queue is for no connection.
- A change made over an older copy is sent again over the newer one, without asking.
- A refused change no longer holds back unrelated ones.
- Contract 2.27 unchanged on the wire; only the client's answer to a 412.

## Contract 2.27: an app accepts any provider (7.40.0)

- `choices` is optional on a text or picture purpose; without it every backend is valid.
- HMC ignores the list of an app that calls its gateway.
- An app's status facts are drawn inside HMC's Status and update; the app leaves out `version`.
- blocks/llm.md: no list of providers in an app.

## A bot without HMC settings (7.39.1)

- blocks/plugins.md: a bot whose values are the app's own declares an empty `bots[].settings`.

## Contract 2.26: a list by date range (7.39.0)

- §13 Range: `list.range` answers every item touching `from` to `to`, however long ago it began.
- contract-check reads one day of the longest item and the refusals; mock-hmc's trips declare it.
- §4 node tables name actions without inputs as `commands` (hmkit#640); mock-hmc follows.
- A per-app `backup-state` facts node carries Back up now.
- blocks/llm.md: the model quotes a weekday, code computes its date.

## Carried copy: restore, digests, background work (7.38.2)

- An app with no restore route keeps its handed-out cursors and lifts its counter at start.
- An item drawn from more than its row is logged by digest.
- An idempotency layer answers before the background work an action started.

## Second-install proof reads the views (7.38.1)

- §2 rule 8: the second-name proof runs contract-check with a person's token too.
- §13: a custom layout names the install; a client finds its module by `product`.

## Contract 2.25: offline by default (7.38.0)

- §16 Storage classes: `sync.offline`, an age and a size limit per class of file.
- A Resource carries `class` and `at`; a classed Resource is optional.
- §16 Windows: `sync.window` keeps a kind for its last days by its date role.
- §13 Window: `list.window`, the days a client reads before it draws More.
- contract-check checks classes, windows and every walked Resource's class.
- mock-hmc's photo original is class `originals`.

## Plan: offline by default (7.37.1)

- `docs/plans/645-offline-default.md`: the operator's decisions, contract 2.25 outline, per-app work.

## hmstate keeps siblings (7.37.0)

- `tools/hmstate.py` keeps App state `siblings` (2.24) as `AppState.siblings`.

## Contract 2.24: Send to (7.36.0)

- §4 Send to: `sends` routes, a person offers items to another instance.
- Items checked as the sender; accepted by the target's admins, copied as the recipient.
- App state `siblings`: the instances an app's items can go to.
- An app offers Send to only while `siblings` is not empty.

## Contract 2.23: instances (7.35.0)

- One image installed several times under several names; each install is its own app.
- §2 rule 8: instance-clean, every self-name comes from the base path.
- `GET apps` rows carry `product`; `name` is the install's display name.
- Fifth house variable `<PREFIX>_DISPLAY_NAME` for title and web manifest.
- `contract-check --base` requires the contract's `app` to be the base path's name.

## A saved source address may use https 8443 (7.34.1)

- `blocks/security.md`: outbound fetches keep default ports; a saved account server may use https 8443.

## Menu text at body size, no page of one button (7.34.0)

- `design/primitives.css`: `.field > label` is `--text-md` semibold, muted, not 12px faint.
- A fold's title and an `a.foldlink` row are both `--text-md`, weight 600.
- `design/style.md`: no menu text smaller than the page's body text.
- `blocks/settings.md`: an inputless action is a button on its page, never a page of its own.

## Accepted text is stored as .txt (7.33.3)

- `blocks/security.md`: a route that types a file by its suffix stores accepted text as `.txt`.

## SDK cases: a replay keeps its timestamp (7.33.2)

- `sdk-cases.json`: new substitute `$now:<name>`, one time per case, reused at every use.
- `photo.bin`'s first bin and its exact replay share `$now:deleted`, so straddling a second passes.
- `tools/sdk-cases` captures it; spec §14 names the rule for Swift and Kotlin runners.

## 8px between targets; unhashed assets revalidate (7.33.1)

- `design/style.md`: 8px between neighbouring tap targets, asserted by the render check.
- `design/webapp.md`: unhashed scripts and styles are served `no-cache`.

## Contract 2.22: widgets, wallpapers and devices (7.33.0)

- `contract/spec.md`: apps declare `widgets` and `wallpaper`; HMC answers widgets, wallpaper and devices.
- `tools/hmcontract.py`: card, feed and wallpaper validators; contract-check reads both routes.

## A fragment inside a fold opens it (7.32.1)

- `blocks/ui.md`: open the folds around a `#id` target in script; WebKit leaves them shut.

## The board has no sheet (7.32.0)

- ui/board.js: a row's name is a plain link to its page; the sheet from the right, its Close and the hash are removed.
- ui/board.css: the `.rb-sheet`, `.rb-panel` and `.rb-panels` rules go, and with them `--drill-top`.

## A menu node is a page (7.31.0)

- blocks/settings.md: every menu node is a server-rendered page at its own path; rows link to it.
- ui/drill.js, its browser tests and the drill CSS are removed; `a.foldlink` stays the row.
- A board's card opens its own page instead of a sheet.
- Plan for HMC#613 gains the HMC and app steps.

## Embeddings through the gateway, no keys in apps (7.30.0, contract 2.21)

- contract/spec.md §10: `POST /_hmc/ai/embed`, unit vectors on the purpose's model, metered.
- HMC hands no `llm` ref to any app; cloud models are reached through the gateway only.
- tools/hmai.py: `embed(purpose, texts, job)` and `TooLong`.

## The model ladder (7.29.0, contract 2.20)

- contract/spec.md §10: basic, advanced and best rungs per purpose.
- HMC climbs on unusable answers; `rung: next` climbs on the app's own check.
- 409 `ladder_end` past the top; monthly provider limits skip rungs.
- tools/hmai.py: `climb(purpose, input, job, check)` and `LadderEnd`.

## The AI gateway (7.28.0, contract 2.19)

- contract/spec.md §10: `POST /_hmc/ai/run`, HMC calls the model and meters it.
- hm-app.schema.json: `ai.gateway: true` declares an app's calls go through it.
- tools/hmai.py: the stdlib client an app vendors, one error per refusal.
- mock-hmc and sdk-cases speak 2.19.

## The board orders itself and filters (7.27.0)

- ui/board.js: rows reorder among siblings for the fewest crossing wires.
- ui/board.js + board.css: a filter field in the last column's heading.
- ui/board.css: `.rb-warn` frames a row that goes nowhere it should in red.
- blocks/ui.md: one wire per hop, never across a column.

## Receipts `q` is words (7.26.0, contract 2.18)

- contract/spec.md: `q` on `GET receipts` is words, every one matching, each anywhere.
- tools/mock-hmc and sdk-cases: `receipts.words` pins the new matching.

## Views are icons (7.25.0)

- ui/views.css: icon links switching one subject's views, beside the heading.
- blocks/ui.md: "Views are icons", one page per subject, no text tabs.
- Work bars feeding routing link to `/_hmc/routing/activity`.

## A work bar links; a time range picker (7.24.0)

- ui/hm-bar.js: a work item's optional `href` makes its bar a link.
- blocks/ui.md: reading that feeds routing links to `/_hmc/routing`.
- blocks/ui.md: the time range picker pattern, presets plus From/To.

## A bot wears its app's icon (7.23.1)

- blocks/telegram.md: setMyProfilePhoto with the icon, once per token and photo.

## Contract 2.17: a tick in a tree is its node alone (7.23.0)

- spec §0, §4 Menu: ticking a tree node means that node, not its subtree.
- A client may tick descendants with it; they stay editable and are sent.
- hmcontract `SUPPORTED` 2.17; mock-hmc and SDK cases speak 2.17.

## Contract 2.16: a tree of choices (7.22.0)

- spec §0, §4 Menu: a `set` input's `tree: true` draws path choices as a tree.
- Ticking a node covers everything under it; a flat client stays correct.
- hm-menu schema and hmcontract accept `tree` on a set only.
- hmcontract `SUPPORTED` 2.16; mock-hmc and SDK cases speak 2.16.

## Contract 2.15: a key per cloud provider (7.21.0)

- spec §0, §6, §10: settings `ref` takes `llm/openai`, `llm/anthropic`, `llm/gemini`.
- `llm` stays the OpenAI key; household values gain `anthropic_key`, `gemini_key`.
- hm-settings schema accepts the provider refs.
- hmcontract `SUPPORTED` 2.15; mock-hmc and SDK cases speak 2.15.

## Contract 2.14: an app's admin approvals in Attention (7.20.0)

- spec §0, §11 `attention`: items waiting on the admin, each naming its menu node.
- HMC shows each as a yellow Attention item linked to that node.
- hm-app schema: `attention` rel path.
- hmcontract `attention_errors`; `SUPPORTED` 2.14, mock-hmc and SDK cases speak 2.14.
- blocks/plugins.md: a waiting Telegram chat is listed in `attention`.

## A reload reopens the whole drill chain (7.19.1)

- ui/drill.js v4 keeps the open chain's keys in history state.
- A reload reopens folds with no id and folds filled after load.
- drill reload acceptance: a no-id, late-filled chain survives a reload, both engines.

## Contract 2.13: a facts command drawn open (7.19.0)

- spec §0, §4 Menu: a facts node's form command may say `open: true`.
- HMC draws its inputs under the values, its label on the button.
- hm-menu schema: `open` on an action.
- blocks/plugins.md: mail server and network folder are one facts page.
- hmcontract `SUPPORTED` 2.13, mock-hmc and SDK cases speak 2.13.

## Contract 2.12: a plugin is the app's (7.18.0)

- spec §0, §4 Menu *Plugins*, §6: plugin values are the app's, drawn in its own menu.
- `place: plugins` nodes go in the app's own card under Plugins.
- settings item `place: plugins` deprecated; 3.0 refuses it.
- blocks/plugins.md: Telegram, Mail, Mail server and plugin-key node shapes.
- blocks/telegram.md, blocks/accounts.md: no connector set up per person in Account.
- hmcontract `SUPPORTED` 2.12, mock-hmc and SDK cases speak 2.12.

## Plan: plugins are the app's (7.17.2)

- docs/plans/613-app-plugins.md: household plugins move into each app's own menu.

## Work strip URL names the base (7.17.1)

- blocks/ui.md: the `work` URL carries the app base; a bare relative one misses on nested pages.

## Work strip, and the open page survives a reload (7.17.0)

- hm-bar shows an app's background work as labelled bars under its toolbar while it runs.
- An app opts in with `<hm-bar work="api/hm/work">` and an endpoint listing its work.
- drill.js writes the open page's id into the URL; a reload reopens that page.
- A swipe that WebKit also took as Back goes back one level, not two.
- board.js keeps the open sheet in the URL, so a reload shows it again.

## Household birth dates, contract 2.11 (7.16.0)

- App state `household` entries carry `birth_date` for an app declaring it in `profile`.
- `null` while unset; HMC never sends a field the app did not declare.
- An admin sets any person's profile on HMC's People page, children included.
- mock-hmc speaks 2.11 and sends household `birth_date`.

## A facts node holds its lists, contract 2.10 (7.15.0)

- Contract 2.10 adds a facts node's `children`: resource or log nodes in its card.
- Each drawn under a rule and its title; a child's write answers the whole node.
- Still 2.10: no consumer shipped 2.10 before this.

## Decision rows and an app's own link, contract 2.10 (7.14.0)

- Contract 2.10: a resource item is one row, actions at its right end.
- A one-input action draws inline, prefilled from the item's same-named fact.
- Item `note` (second line) and `actions` (which node actions it offers).
- Resource `filters`: a choice above the list, read with `?filter=<id>`.
- An app's menu may carry a relative `link` to its own page.
- `blocks/ui.md`: decision lists are tables; one workflow is one page with deep links.
- `blocks/llm.md`: a model answers in the interface language, source names kept.
- `blocks/admin.md`: a model job's steps go to the app log, not a menu node.

## Captioned menu sections, contract 2.9 (7.13.0)

- Contract 2.9: optional `section` caption on a node of HMC's menu.
- Siblings with the same caption draw as one card; clients on 2.8 ignore it.
- An app's own menu takes no `section`; HMC captions the app's nodes.

## A model's answer row by row (7.12.3)

- `blocks/llm.md`: a bad row of a model's answer is dropped alone, with its reason.
- `blocks/admin.md`: a job waiting on a model says phase, call n of m, time.

## Slow is not offline (7.12.2)

- `design/webapp.md`: a navigation past the deadline asks the health route before showing offline.

## Drill-in page under a scrolled bar (7.12.1)

- `primitives.css`: `drill-deep` stops scrolling on `<html>` only, not `<body>`.
- WebKit kept the sticky bar's scroll offset, so a page opened with a gap above it.

## People an app proposes, contract 2.8 (7.12.0)

- Contract 2.8: an app that names people declares `people`; HMC reads the people it found, each proposed, bound or ignored.
- `PUT <people>/<id>` renames, binds to a household handle (merging into an existing binding) or ignores; HMC never drops a binding.
- `tools/hmcontract.py` `people_errors` and `person_errors` check it; `contract-check` probes it; mock-hmc's demo answers an empty list.
- mock-hmc and sdk-cases speak 2.8.

## Menu commands and the link node, contract 2.7 (7.11.0)

- Contract 2.7: a `facts` or `resource` node may carry `commands`, buttons that act on the node and name no `{id}`.
- Contract 2.7: the `link` node kind opens a page of HMC's own origin (`href` under `/_hmc/`), with an optional `sub` count; HMC's menu only.
- `tools/hmcontract.py` `menu_errors` and `app_menu_errors` check both; commands count as named paths.
- mock-hmc demo menu has an "Approve all" command; mock-hmc and sdk-cases speak 2.7.

## News carrier, contract 2.6 (7.10.0)

- Contract 2.6: `hm-news/1`, a routed news topic as `application/vnd.hm.news+json`.
- Headline, summary, facts and source links travel; article text never does.
- `tools/hmcontract.py` `news_errors` checks it; mock-hmc and sdk-cases speak 2.6.

## Kind rule state to the app, board on a phone (7.09.0)

- Contract 2.5: HMC sends `POST <kinds>` with each kind rule's state, Trying, Live or Stopped.
- `tools/hmcontract.py` `kind_states_errors` checks that body; mock-hmc and sdk-cases speak 2.5.
- `ui/board.js`: a long press on a wire opens its menu; iOS sends no contextmenu.
- `ui/board.js`: a row's panel inside a closed fold opens the fold, taken from HMC.
- `ui/board.css`: on a phone the columns stay side by side with their wires.
- Without the script, rows show their links as text on every width.

## Kind rules, contract 2.4 (7.08.0)

- `kinds` route and an `added` event's `kind` are in the contract; the schema declares `kinds`.
- `tools/hmcontract.py` validates a kinds answer, a kind items page and an event's kind.
- A document with `kinds` and no `classify` and `file` is refused.
- `tools/contract-check` reads `kinds` with the governor's token and expects 403 for a person's.
- `tools/mock-hmc` and `contract/sdk-cases.json` speak 2.4.

## Documentation plan step 3 on homesrv (7.07.3)

- The plan records every homesrv repo done; hmobile and hmdroid remain, on the Mac.
- `ui/hm-bar.js`, `blocks/accounts.md`, `blocks/federation.md` cite HMC's new architecture.md.
- guardrails: what holds is one line in `docs/architecture.md`, not a requirements page.

## Contributing files allowed, hmstate comment undated (7.07.2)

- `tools/docs-check` allows `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md`; `blocks/docs.md` says so.
- `tools/hmstate.py` explains pull and the non-waiting start without dates or plan citations.

## Documentation plan progress (7.07.1)

- `docs/docs-simplification-plan.md`: step 3 records the apps done and what is left.

## Documentation standard and one-line purposes (7.07.0)

- `blocks/docs.md`: one file set per repo, writing rules, plans transient.
- `tools/docs-check`: checks the file set, limits, dates, operator quotes, dead links.
- Guardrails, blocks, design and contract spec: stories cut, each rule keeps a `For:` line.
- Changelog before major 7, menu review and prepared-forms note moved to the archive.

## Finished plans retired (7.06.3)

- Finished plans moved to the `the archive` repo; routing lines no longer cite them.

## Documentation plan §7 carried out (7.06.2)

- docs/docs-simplification-plan.md: §7 outcome, what moved to `the archive`, what stayed.

## Documentation plan decisions recorded (7.06.1)

- docs/docs-simplification-plan.md: changelog current major, one `the archive`, purpose lines.
- README.md: a rule states its purpose in one line.

## Documentation simplification plan (7.06.0)

- docs/docs-simplification-plan.md: one doc structure, `the archive`, minimal rules.

## drill.js reads its word from the page (7.05.9)

- ui/drill.js v2: "Back from {title}" from `js.drill_back_from` in `data-say`.
- blocks/i18n.md: a vendoring app adds that key to its catalogue.

## Never key behaviour on rendered English; a script's words come from the page (7.05.8)

- blocks/i18n.md: decide by a key or a mark, never by a page's English text.
- blocks/i18n.md: a script reads its words from `data-say`, English as the fallback.

## A Python app tests that no scope shadows `t` (7.05.7)

- blocks/i18n.md: an AST check fails a scope binding `t` and calling `t()`.

## A stopped harness check resets the page (7.05.6)

- blocks/testing.md: reload after a stop, close dialogs, name the waited locator.

## A LAN consumer calls the app by its HMC name (7.05.5)

- blocks/integrations.md: homesrv opens no app port; consumers use the Traefik name.

## HMNews adopts the shared design files (7.05.4)

- design/vendored.map: HMNews' five vendored copies, checked by design-check.

## Change-detection hashes cover content only (7.05.3)

- guardrails §1: hash instants in UTC, leave the display zone out.
- hmbi#126: a zone change flagged 24 unchanged letters as edits.

## Native thread pools sized from cpu.max (7.05.2)

- guardrails §3: OpenBLAS, OpenMP, OpenCV read env vars at load, else host cores.
- Set them to quota minus one before numpy loads; hmfoto's timeline went 16 ms to 2.5 s.

## `profile` passes contract-check (7.05.1)

- `hm-app.schema.json`: `profile` drops `uniqueItems`, which hmcontract does not implement.
- 7.05.0 failed contract-check for every app declaring `profile`.
- New test: every schema keyword is one the validator knows.

## The person's profile, contract 2.3 (7.05.0)

- `contract/spec.md` §4 Profile: five optional facts HMC keeps per person.
- Fields: full_name, birth_date, retirement_age, pension_estimate (net, monthly), tax_class.
- `PATCH account` takes `profile`; `null` clears a field.
- Document key `profile`: the fields an app reads through its task tokens.
- `GET|PATCH task/profile` with a task token, the task's person only.
- `tools/mock-hmc` serves both; every `--task-app` may use every field.

## Full-screen pages, App settings, wrench holds operations (7.04.0)

- `design/primitives.css`: drill pages full screen at every width, body capped at 80rem.
- `blocks/settings.md`: no 36rem side sheet, no full-width mark.
- `blocks/ui.md`: account menu gains App settings (admins), links `/_hmc/registry/<app>`.
- `blocks/ui.md`: wrench holds operations only; filters back in the bar; wrench last.
- `design/webapp.md`: HMC draws an app's icon in one square before its name.

## Four ways a harness drifts (7.03.3)

- `blocks/testing.md`: seed scripts, `change` after script files, app records, bounded waits.

## Browsers run in the Playwright image (7.03.2)

- `blocks/testing.md`: renders run in the Playwright image, never host Python.

## Three ways a header menu renders broken (7.03.1)

- `blocks/ui.md`: bar stacks above floating buttons; dropdown anchors by side, clamps.
- Account button stays on a phone's first row; check item edges, not centres.

## The app's own menu, the wrench, contract 2.2 (7.03.0)

- `blocks/ui.md`: account menu is Account, About, Reload, Sign out, nothing else.
- `blocks/ui.md`: content tools behind one `tools` wrench right of the search.
- `ui/icons.js`: `tools` glyph, a wrench; icons.json regenerated.
- Contract 2.2: menu `place` gains `status` and `observability`.

## Re-tag a connection's rows, keep their change time (7.02.1)

- `blocks/accounts.md`: a changed `concerns` re-tags old rows; the tag leaves `updated_at` alone.

## Contract 2.1: place and household; Back after a page is replaced (7.02.0)

HMC app-menu-plan, step 1 of 5.

- `place: plugins | app` on an app's top-level menu node and on a settings item.
- `place` on a child node is refused by `app_menu_errors`.
- App state carries `household`: every person, `sign_in` false for a child.
- `hmstate.AppState.household` holds it; mock-hmc serves it.
- `blocks/accounts.md`: a person's connection names the people it concerns, rows tagged.
- `ui/drill.js` finds a replaced page by `data-node`, then by title.
- A page that is gone gives back its history entries, so one Back reaches the parent.
- `tests/browser/drill_back_acceptance.py`: 4 cases, Chromium and WebKit; old drill.js fails all 4.

## Guardrail: a probed free port is a race (7.01.2)

hmkit#562's cause generalises: any suite that probes a free port and hands it to a child server
races under parallel workers. `guardrails.md` CI section: the child binds port 0 and reports it.

## SDK cases: the mock picks its own port (7.01.1)

hmkit#562: `views.random` and `views.choice-filter` failed in CI now and then with
`RemoteDisconnected`. `sdk-cases` probed for a free port, closed it and passed it to `mock-hmc`;
with six parallel workers two runs could get the same port. The second mock died on bind
(`EADDRINUSE`, reproduced with two mocks on one port) while its healthz poll was answered by the
first, so the case ran against another case's mock, which was then torn down mid-step.

- `mock-hmc --port 0` binds a port the OS picks; the startup line names the real port.
- `sdk-cases` starts the mock on port 0 and reads its origin from that line (`start_mock`).
- The no-flag test uses the same helper; `free_port` is gone from `sdk-cases`.

## Light and dark only, labels in sentence case (7.01.0)

an audit against a UI-slop checklist found small-caps eyebrows on every
field label, table header and `.eg` caption, and the operator chose to drop the Tron palette and
concentrate on a proper light and dark.

- `design/tron.css` removed, with its `design-check` completeness test and `vendored.map` lines.
  An app that still gets `tron` writes no `data-theme`, so the system preference decides.
- `primitives.css`: `.field > label`, `th` and `.eg` lose `text-transform: uppercase` and
  letter-spacing; `ui/board.css` column headings likewise, at weight 600.
- `style.md`: the Tron section is replaced by "light and dark only"; new rule that labels and
  headings are sentence case.
- `mock-hmc`: the theme enum offers light and dark, no tron.

## Contract 2.0: the push and standalone paths go (7.00.0, contract 2.0)

Operator, 2026-12-06 (HMC `docs/managed-only-plan.md` phase 6, hmkit#533): standalone was dropped
at 1.65 and every app pulls its settings and people from HMC, so the push routes, the local
accounts and the first-admin window existed only for 1.x apps, and none remain. **Breaking, so x
moves: the contract every app speaks changed.** HMC speaks one major; a 1.x document is refused at
enrol and at recheck, and an app declares `contract: "2.0"`.

- `contract/spec.md`: `admin.schema`, `admin.config` and `admin.users` (with `governed`, `hmadmin`,
  the first-admin window, the username fallback), HMC's `govern` and `admin/schema|config` routes,
  the `pushed` map, `release` and `POST app/import` are gone. §6 is "Settings items", §7 "Access
  levels" (the token's `apps` claim). `settings` is required, `admin` keeps `backup`, `reset` and
  `benchmark`, `managed_by` is always `hmc`, and unset trust configuration is a refusal to start.
- `hm-app.schema.json`, `hm-settings.schema.json`: the same, in the schema.
- `contract-check` refuses a 1.x document and each removed key with the reason
  (`hmcontract.removed_errors`); `mount-check` drops `--local`; `hmstate` drops `import_settings`.
- `mock-hmc` speaks 2.0: the demo declares `settings`, keeps no accounts and serves no settings
  route; HMC's stored values for it are `registry/<app>/settings/schema|config`.
- `sdk-cases.json`: the cases for removed routes and for older HMC minors go; an HMC of another
  major is a contract error.
- Kit pages (governance, accounts, onboarding, settings, admin, oss, deployment, backup,
  guardrails, README): one mode, an app runs only under HMC.

Earlier majors: `labmk/the archive` `hmkit/CHANGELOG-6-and-earlier.md`.
