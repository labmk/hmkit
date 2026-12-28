# Settings: three layers, and who owns each

**The page itself is `../ui/settings.html`** — canonical section order (profile → language →
security **and your data** → what is particular to this app), with the rules written into the markup
as comments. Vendor the structure, fill in your own fields.
For: a canonical page that breaks its own block is worse than none, because it is the half people copy.

**Every section is a fold, and so is every list row that needs more than a line.** See
"The fold" below; it applies identically to `/admin`. **A menu is rows that open pages at their
own paths** ("A menu node is a page" below); a fold expands a detail in place, it never leads to
another node.

| Layer | Owner | Where it lives | Changing it |
|---|---|---|---|
| **Deploy-time** | the operator | env vars in the ConfigMap / `.env` | redeploy |
| **Instance** | the admin, in HMC | HMC's store, declared in the document's `settings`, edited in HMC Settings › Apps | takes effect when the app next pulls it |
| **Personal** | each account | the account row, edited in `/settings` | takes effect immediately |

**HMC owns the Instance layer, and only that** (`governance.md`). An app publishes its instance
settings as `settings` in its document; HMC renders them in its admin UI, stores every value
(secrets sealed) and the app pulls them (`GET app/state`, `contract/spec.md` §4). The app has no
settings route and no write for them, and shows a value read-only with "managed by HMC" where it
shows one. A value may be a **reference** to a central entry (`{"ref": "llm/openai"}`), so the key
lives once and the model stays per app. One owner at a time, never two places that can both write.

**The schema names a ref kind, a write carries a ref id: compare the kind.** A setting declares
`"ref": "llm"`; HMC stores `{"value": ..., "ref": "llm/openai"}` (`contract/spec.md` §6). The kind
of an id is not "the part before the first `/`": `hm/theme` is a kind of its own. Accept
`ref == kind or ref.startswith(kind + "/")`, which also keeps `llmx/a` out of `llm`
(`hmcontract.of_kind`). The comparison lives in HMC and in `tools/mock-hmc`; test a write with a
real id of every kind wherever a store of your own checks one.
For: comparing the id to the kind with `!=` refuses every central key, and tests that send the bare
kind do not catch it.

**The default must be "works with none of it set".** Boot with no LLM key, no OTLP endpoint, no
translations installed, and say so in the UI where a feature is unavailable rather than failing.
For: a required setting is a support call.

## Deploy-time

- Prefix every variable `HM<APP>_` — `HMTREE_DB`, `HMTRIP_STORAGE`.
  For: grep-able, and it never collides with the base image's own environment.
- **Document each one where it is set**, not in a wiki: a comment per variable in
  `docker-compose.yml`, including *why* (`HMTREE_TRUSTED_PROXIES`: "behind a reverse proxy or
  tunnel, list it here or the lockout keys on the proxy's address and every visitor shares one
  bucket").
- Ship a `.env.example` with names and no values.
- **Secrets are never in a ConfigMap.** They come from the SOPS-encrypted Secret; a per-user
  credential (an Immich key) belongs on the account row, not in the deployment.

## Instance

Anything the household shares: retention, schedules, feature toggles, installed translations. It is
editable in the admin UI (not only by env), and it survives a redeploy: it is in the database, not
in the image.

## Personal

Language, password, two-factor, display name, per-account integrations, notification preferences.

- **Every account can reach its own security settings.**
- Changing the language needs no admin and restarts nothing.
- Deleting your own account is a personal setting too; see `data.md` for what erasure means when
  the data is partly about other people.

**The three self-service actions belong together in one section:** change the passphrase,
**download my data**, delete the account. They are one question asked three ways: what does this
instance hold about me, and can I take it or end it without asking anybody. Each asks for the
current secret; see `accounts.md`.
For: the export under "Troubleshooting" or the deletion in an admin screen answers it worse.

**It goes third, where security sits, not last.** Inside, the export and the deletion take a
labelled `.subsec` of their own, and the irreversible control never sits flush under the last
password field.
For: the passphrase is the one of the three done twice, and the rare irreversible action is what
gets filed, never the frequent one.

**The section answers when it is shut.** Two-factor's state is the value where there is two-factor;
where there is not, the passphrase's age is. Stamp `pw_changed_at` in the single `set_password()`
that both the account's form and an admin reset go through, and backfill it from the change log so
the number can read older than the truth and never newer.

**"Download my data" means the FILES, not an inventory.** Put the originals in the zip, name
anything a row claims but the disk does not have (a silent omission is worse than a stated one),
and store it uncompressed if the payload is already-compressed media.
For: a zip of metadata is a list of what you are losing; deflating JPEGs spends CPU to save nothing.

It cannot be a plain `<a href>` if the route needs a bearer token: a link sends only cookies. Fetch
it, hand the blob to a synthetic anchor, and revoke the object URL **late**.
For: Safari cancels an in-flight download if the URL is revoked immediately.

## Managed only: the app's own Settings is personal, everything else is HMC's

**An app's own Settings page holds only what a person sets for themselves** (language, their own
sources, their own links to a bot, their device's look). The rest has one place each in HMC
Settings › Apps › app:

| What | Where in HMC | How the app gets it |
|---|---|---|
| a household setting (toggles, schedules, owners, limits, AI keys and purposes) | Configuration | declared in the document's `settings`, read from `app/state` |
| a credential the app **accepts from a machine** (display key, feed key, webhook secret) | Secrets | a pod secret, read from the environment; named `<PREFIX>_<KIND>_<HANDLE>` when it acts as a person |
| backups, people, models | Backup, Users, AI | not in the app at all |

For: an in-app copy of any of these is a second owner, and the worse one; nobody administering the
house looks inside an app for it, and rotating a key means finding the person who made it.

A key is never typed by hand: an empty value in Secrets › Add makes HMC generate one, and Reveal
shows it once.

**Operations do not stay either.** Every household control, setting or operation, is a node in the
app's `menu` (`admin.md` → *Managed only*), drawn by HMC, never a link into the app. No "content
operations" exception (reset, imports, approving a bot's chats) in the app's Administration.

## A phone app opens these pages, it does not rebuild them

Settings and administration exist **once, on the web**. A phone app opens HMC's
page signed in: People, Apps, Settings, System, the App Store and every app's own settings.

- **Search included:** read HMC's index (`GET /_hmc/search/index`), match on the phone, open the web page
  at the field (`#hmc-find=`). No native result page.
- **Follow the phone's text size** on HMC's pages, 80 to 200 %.
- **Native stays** what is about the person or the content: account, Attention, uploads, an app's own
  add, edit and share forms.
- **Keep it so by a check in CI** that fails when a source calls the routes a copy needs: hmobile's
  `scripts/web-settings-check`.

For: hmobile's search opened a native Household page while its menu opened the web one. The two looked
nothing alike, and every change to a page had to be made twice. The copy was 9,000 lines.

How a settings page is cut and drawn: [`../design/maui.md`](../design/maui.md), L6, L7 and M1 to M14.

## An option is a state you have to render, and they multiply

**Before adding a display option, price it at the number of states it creates, not at the line of
code it takes.** Two card shapes, a hide-photographs switch and four text sizes is three controls
written down and sixteen layouts rendered. The question is whether every screen is still going to
be looked at in every combination it can now be in.
For: a defect that lives in one non-default combination ships, because no fixture produces it.
Keep the states few enough that the render harness walks every one each run.

**When you remove an option, remove the control rather than emptying it.**
For: a fold with nothing in it is a control that does nothing, the same variability in a different
hat.

**Switch everybody over by ignoring the stored value, not by migrating it.** The moment the code
stops reading `stacked_cards`, every account is on the new layout; drop the dead keys on the next
ordinary save. Where the stored value is a *range* that shrank (four text steps to two), change the
storage KEY, so a device holding an out-of-range value starts at the default and chooses again.
For: a migration that rewrites every profile can half-run and buys nothing.

## A value from a known set is a dropdown; a text box only protects

**A text box is acceptable only where typing is the point**: a deliberate speed bump in front of
something hard to undo (type the app's name to wipe it, the class name to clean it, the word to
reset the database). Everywhere else a setting whose values are known is a dropdown (native: a
picker), a bounded number is a number field with its limits, an on/off is a switch or a two-item
dropdown, and a text box is left for values nobody can list: an address, a host, a name, a pattern.
For: a text box taking `off, daily or weekly` makes the person read the hint and refuses a typo
only on Save; a `bool` drawn as text reads back `True`, Save coerces it to false, and saving any
field switches the bool settings off, with nothing failing loudly.

- **Draw an app's declared setting by its `type`** (contract §6): `enum` from `choices`, `bool`,
  `int`, `url`; only `string` is text.
- **Keep one table of which key is which** and have both the web form and the native schema read
  it. For: the phone must not stay a text box after the web is fixed.
- **A current value outside the list stays in the list**, selected. For: a value set by the
  environment or an older release must not read as a different one.
- **A list known only at request time is still a list** (the apps that take uploads, an image's
  tags); if the source does not answer, fall back to the text field so the form still works, never
  to an empty dropdown.


### Menu array inputs keep their type through navigation

Menu-only several-of choices and short line lists are JSON arrays, including an empty selection.
Keep that type in retained drafts and defaults. A generic summary such as an ellipsis is
presentation, never editable state: converting an array draft through it loses the selection when
the person goes Back and reopens. Keep choice wire ids separate from labels, preserve declared
order and distinctness, and normalize line lists only by the declared trim/drop-empty rules and
maximum. An invalid over-limit draft still survives Back; submission stays unavailable.

Qualify untouched defaults, edited and empty arrays, Back/reopen, Cancel with zero writes, refused
submission with the draft retained, and exact successful request bodies. An unknown input makes the
whole form unavailable.
For: silently dropping that field can replace saved app options.

## The fold

The rule is the same on `/settings` and `/admin`:

- **A section is a `.foldsec`; a row inside one that needs more than a line is a `.folditem`.**
  They nest. Markup and the traps: `../design/primitives.css`, "FOLDS".
- **A closed summary must ANSWER, not merely count**: a count (`.fold-n`) for a list, or the
  current value (`.fold-sub`) for a setting: *Language · English*, *Security · two-factor off*,
  *Operations · 2 users · 0 people · 1 backup*. **With units, in the reader's language**
  (`2 · 0 · 1 · 0 MB` is four numbers nobody can read).
  For: folded, the page is an index; without answers you open every fold to find the one that
  matters, which is worse than the flat list the folds replaced.
- **A section starts open only if it is waiting on you AND small enough that the folded page still
  fits one screen.** Where a section is large, **close it and put the answer in its summary**. On
  `/settings` nothing is ever waiting, so the first section is open because that is where reading
  starts.
  For: a folded page taller than the phone (1039px on 844px) has stopped being an index, the only
  reason to fold it.
- **A folded item's summary carries what you scan FOR and nothing else** (name, role, state) and
  it truncates rather than wraps. For: a folded item that takes two lines has saved nothing.
- **A POST must not lose your place.** A server-rendered app re-emits `open` on the section that was
  just acted on (`open` is an attribute, which is why `<details>` and not a checkbox). An SPA holds
  it in state and has nothing to do.

### A menu node is a page

A menu is a list of rows, and opening a row goes to a page of its own at a fixed path, as a
phone's own Settings does, without any of the motion. Nothing slides, nothing covers part of the
screen, and nothing about where you are lives only in a script.

- **One node, one path.** The path is built from the node's id, so a link, a bookmark, a reload
  and the browser's Back all land on the same page. For: a page that exists only while a script
  holds it open is lost on reload and cannot be linked to.
- **A page is a header, the node's content, and its children as rows.** The header is Back (a
  plain link to the parent's page) and the title. A child is an `a.foldlink` row
  (`../design/primitives.css`): its title, its answer in `.fold-sub` / `.fold-n`, an arrow.
  Inside a page, related controls sit in named groups (`.subsec` + `.eg`), never in folds that
  only group.
- **No page holds only a button.** An action with no inputs is a button on the page it acts on
  (a `facts` or `resource` node's `commands`, `contract/spec.md` §4), and a group of one list and
  its upload is that list's `resource` with `create`. A job that should run on its own carries
  its schedule on the same page. For: a row that opens a page with one button is two taps for one.
- **Two forms that start with the same question are one form**, the action a choice. `confirm` holds
  for a whole form, so a destructive choice's word is a field the app checks itself.
- **A page never counts files on disk while it opens.** It shows the last count with its time, and
  counts again behind the page. For: the wait grows with the archive.
- **An empty list shows its Add form open.** For: a page with nothing on it asks for a second tap to
  reach the only thing it can do.
- **The server renders the page.** No body is fetched after load to fill a row; a page that needs
  data reads it while rendering.
- **A POST answers on the node's page:** refused, the same page with the error and what was typed;
  saved, a redirect to that page with the flash. For: the person stays where they acted.
- **A toggle is a switch** (`role="switch"` on the checkbox), a range is a slider, and a
  structured text value is an editable YAML text area, monospace, never parsed into fields that
  cannot show it.
- **A board's card opens its own page**, not a sheet over the board.
- **A fold is still right for a detail that expands in place** (a long list row, a log); it is
  never the way to reach another menu node.

Verify in Chromium and WebKit at phone width: open a row, a row inside it, Back twice, the
browser's back button, a reload on a nested page, a refused save (the page with the error shows),
a link straight to a nested page. Native clients mirror it from `hm-menu/1`: a `group` is a list,
every other node a pushed page (`contract/spec.md` §4 Menu).

### Settings search includes the menu destination

When settings search is offered, index fold titles as explicit destinations as well as field names
and descriptions. A section name in a child field's breadcrumb is context, but it does not replace
a result named for the section itself. For: searching `tunnel` must identify the Web Tunnels menu
even when it appears only in Zone and Token paths.

Following a section result opens that fold and its ancestors, then focuses its summary. Preserve
the same behavior when the person selects the current destination again: an unchanged URL fragment
emits no hash-change event. Use semantic title paths or stable identities that survive embedded
panel id scoping. Keep configured values, status suffixes and secrets out of indexed metadata. Test
explicit section results, nested folds, duplicate titles in separate apps and repeat navigation in
real browsers, alongside the existing field-focus and authorization checks.

### A fold filled on open shows Loading, never its no-script link

A fold whose body is fetched when it opens ships a plain link for a browser without JavaScript. Swap
that link for a loading line when the script binds the fold, before it can open, not when the
response arrives. For: a link that stays for the length of the fetch vanishes under the thumb. On
failure show Retry and the page link together; the link is recovery, not a loading state. Fetch
once: a loaded body stays across collapse and reopen, so typed input survives. Test it with the
response held (the loading line visible and no anchor in the fold), with it failing (Retry loads
it), after a collapse with typed input (no second request), and with JavaScript off (the link).

### Merging folds: the hooks are keyed by an id, and the id is the thing that moves

**A fold's body-loader and its summary are looked up by the fold's id**, and both lookups start with
`getElementById`, which returns null, not an error. A hook naming a fold that a merge dissolved is
silence: the loader never runs and the panel sits on its placeholder, looking like a slow fetch; the
summary never fills, and a page with no counts reads as a page that never had any.

**Ask what a broken panel will be mistaken for.** Where it is the only window onto something (a bot
that is deliberately silent in the chat), a blank section reads as the feature behind it having
died: an outage of information.

- **Map slot → fold in ONE table, not an id repeated at every call site.** After a merge a
  section's id is no longer the id of the thing inside it. For: written out at many call sites, the
  next merge breaks the same way and just as quietly.
- **A slot that resolves to nothing must WARN.** Naming a fold that does not exist is never
  intended.
- **A merged fold answers for every section inside it.** The fold composes them, each slot keeping
  its own unit, in declaration order so the line is stable: `19289 memes · 12 categories · 2 reports
  open`. A slot with nothing to report contributes nothing. **A zero is a real answer and is
  shown** (`0 chats`).
- **A unit that was unambiguous alone may not be after the merge.** `2 open` under *Inbox* says
  nothing under *Data management*; write `2 reports open`. Re-read every merged summary as one
  line.
- **Give the merged fold's new neighbours a summary too, or drop the fold.** For: a fold with no
  count is a bare label, the flat list the folds replaced.
- **Nothing writes into `foldn-*` by hand.** Everything goes through the funnel; a state passes a
  string where a count passes a number. For: a hand-written state overwrites what the other slots
  in its fold put there.

**Assert it, because none of it is visible.** Read the hook ids and the mapping table out of the
**served** script and require every one to resolve against the rendered DOM. That check names the
cause (`onFirstOpen('telegram') is in no fold`) instead of the symptom (`something is still
loading`), and it also catches a hook whose panel has nothing to get stuck on, where the only
evidence is a number that quietly never appears (`hmedia tools/admin_folds_check.py`).

**A HARNESS must not name a fold id either.** Find the CONTROL, then walk up to whatever folds
happen to be above it; a build that has diagnostics has a diagnostics button, and the fold above it
is an implementation detail the next merge changes. Do not wait for `#fold-diag`, and do not search
a summary for a word that also matches the counts beside it.
For: such a check becomes unable to pass the day a section moves, and nothing fails loudly; it is
simply not run any more.

### One owner per setting, and "the environment is the default" is not a way round it

**One owner per setting.** The three layers (deploy-time, instance, personal) say *which layer a
setting belongs to*, not that two layers may stack on one setting. If an admin may change it from a
page, it is a row with a control beside it and nothing else writes it.
For: "the environment is the DEFAULT and the page overrides it" produces a page that owns a setting
it can be overruled on, by a value nobody reading the page can see. An admin chose a provider,
pasted a key, activated it, and the feature answered "switched off", with nothing saying why.

**A removed variable that is still set must be REFUSED, not ignored.** A settings library ignores an
environment variable it has no field for, so deleting the field turns "the environment silently
wins" into "the environment is silently discarded": the same fault facing the other way. Keep a
table of what moved and refuse to start, naming **where the setting went** ("`AI_ENABLED` →
Administration → Plugins → AI, the on/off control"), not merely that the variable is unknown. **Take
it out of `.env.example` in the same pass**: that file is the one people copy.

A blanket "forbid unknown variables" is the wrong tool: it judges every variable in a container's
environment, `PATH` included.

**Enrolled in HMC, a setting has one owner, and it is not the app** (contract 2.0). The app keeps no
column for who owns a setting and no write route for a declared one. For: with one store there is
no row, flag or push, and no page that lets the local admin edit a value HMC overwrites on the next
push. **A secret is never in a database, a log or a backup of the app**: HMC holds it sealed and
hands it only to the app that declared it, which keeps it in memory (`HMC/docs/s3-plan.md` §A,
`contract/spec.md` §6). Nothing in the app echoes one back.

**Removing the variable does not remove the VALUE it was carrying.** Removal has three steps: read
what each deployment actually sets, **write those values into the new owner** (the row, through the
control or a one-off insert), and only then delete the lines. Say in the release note which
deployment's effective value changed and to what.
For: a Secret holding `HMTREE_LLM_PROVIDER: gemini` moves the running deployment to the in-code
default without a word when the line is removed; a default that moves is a behaviour change even
when no code path knows it.

**Sweep for the OTHER writers while you are there**: a manifest, a registry field, a route
assigning onto the process-global settings object (process-local, lost on restart, invisible in the
database). A second writer is the same bug wherever it lives.

**The guard needs more than one assertion.** Matching the stored key `ai_claude_key` against an
environment field `AI_CLAUDE_KEY` is a naming convention, and the OpenAI twin was `AI_API_KEY`: the
name check found two of three. Read the provider registry, where the relationship is *declared*
(`key_env`) rather than implied in a string.
For: a rule enforced by a naming convention is escaped by renaming.

### A light belongs to the feature and does not climb

**A state light (dot) shows on the feature that has the state, never on its parents.** A parent
shows no dot composed from its children.
For: at three levels a state composed upward twice is a red that could mean any of nine things, and
the reader opens folds as if there were no dot; a signal that cannot say what is wrong is a prompt
to go looking, and the summary beside it already says more. (At two levels a parent's dot is a
shortcut to the one child needing attention; the depth removed that.)

**The composed COUNT still travels.** For: a number keeps its meaning when it is added up; a colour
does not.

**When you invert a rule, invert its assertion; do not delete it.** The assertion that bites is the
new invariant stated directly: a fold with a dot has no descendant that also has one.
For: left as "a parent is at least as bad as its worst child" the check passes vacuously, since no
parent carries a dot, and propagation could come back green.

### A second level is not free: every subfold answers while shut

Subfolds apply to every section with more than one job, not two of six.
For: sections left as plain headings hand the reader three screens behind one disclosure, the flat
list folding exists to replace, one level down.

- **The measurable invariant is "a section body must not use a heading as a DIVIDER"**, not a list
  of section names. A heading *inside* a subfold titles part of one thing and is fine; one that is a
  direct child of the section body is the flat list. That check needs no table to go stale.
- **Each subfold carries a count or a state in words**, or it has taken a level of depth and given
  nothing back. The best summaries are facts that were previously inside the fold (how many
  thumbnails are missing, how many entries the log holds).
- **Check the summary by its TEXT, not by its element.** For: an empty `<span class="fold-n">`
  satisfies every structural assertion and tells a reader nothing.
- **A section that genuinely has one job stays flat, and is asserted as the exception** rather than
  skipped. Backup takes a copy and puts one back: export can answer something while shut (its size),
  restore cannot. Name it in the check, so removing the exemption fails instead of passing.

**Two faults a CHECK can have here; both report green.**

- **An app usually has more than one heading idiom, and a check that knows one reports the other
  clean.** `label.f` straight into a body and `.eg` inside a `.subsec` wrapper are two. Enumerate the
  idioms off the stylesheet before writing the selector. For: a rule enforced against one spelling
  is escaped by the other.
- **`closest()` changes meaning the moment a section grows a subfold.** Anything asking **which
  section is this in** climbs to the OUTERMOST fold, and a check that counts sections stops counting
  subfolds as sections. For: `closest('details.foldsec')` answers the subfold, so a rule the page
  still keeps is reported broken ("security is #4 of 8"). Adding a level should not fail a check
  about levels.

### An annotation comes off, and the fact it carried has three places to go

Remove explanatory text under a control that already says what it does (*"A zip with your account
details and every meme you uploaded"* over a button reading **Download my data**). Menus cluttered
with text are cleaned up, not annotated.

**A hover is not available.** `title=` does nothing on a touch screen, and installable PWAs are read
on a phone more often than anything else. A note that survives the purge goes somewhere a finger
reaches:

- **Into the control.** *"Made on upload and topped up nightly; run it after an import"* over a
  button labelled **Make them now** becomes a button labelled **Create thumbnails**. **Most
  surviving notes are a label that gave up too early.**
- **Into the confirmation.** What deleting your account does NOT do (uploads stay, under the
  `deleted` account) is the consequence of an irreversible action. For: above the button it is read
  once and never again; in the confirmation it is the one text on that path nobody can skip.
- **Into a flash, at the moment it becomes true.** *"Unpacking in the background; you can close this
  page"* is true only of an import that has started.

**A warning is drawn only while it is true.** Compare against the actual number and draw it when it
bites (a "file above 100 MB is refused" line is not drawn for a 97 MB export).
For: a warning that is always lit is one nobody reads, and it costs the warnings that are real.

**One disclosure survives a purge on purpose: the one about somebody else's machine.** *Pictures
reach this archive through Telegram servers* stays, because sending a household's pictures through a
third party is not left to a reader's inference. Say it once, in a few words, **at the step where
the decision is made**, never rendered again under the configured panel.

### A note that stays goes behind one ℹ right of the name it explains

The notes that survive the purge fold behind an **ℹ placed right of the name they explain**: a
field's label, a heading, or, for a section's own notes, the open fold's title. A press opens them
under that name.

- **One name, one ℹ, one panel**: every note an item owns is merged into it. For: an (i) beside the
  control plus a "?" for long prose gives one item two buttons and leaves half the notes open.
- **State is not a note**: a version, a token's fingerprint, an error, an attribution, the word to
  type to confirm stay in view (mark them `data-status`).
- **Coverage is checked by rendering**: every menu, both engines, phone width, no note left open.
- **A button inside a `<label>` lends its own name to the control**: give the control an
  `aria-label` of the bare name, or a screen reader reads "City About City".
- Without script the notes stay where the server put them.

### A second way to set the same secret is the weaker way

**Where a setup flow validates a credential, no other control may set it.** A generic *Bot token*
field that writes straight to storage, three lines under an onboarding wizard that calls the
provider's `getMe` and registers the webhook, leaves the bot looking configured and receiving
nothing.
For: a second writer is a way past the validation, and the person who finds it is the one who did
not read the wizard.

### Subfolds: a third scale, and it has to earn the depth

A page has three scales: section, subsection, control. **A fold has to answer something while it is
shut.** A subfold whose summary says only its own name has taken a level of depth and given nothing
back, which is worse than not folding it.

- **A parent shows the WORST state of its children, never its own** — **superseded for the LIGHT by
  "A light belongs to the feature and does not climb" above; it survives for the COUNT, which still
  composes.** Rank a count by what needs doing: *not configured* beats *configured but idle* beats
  *working*.
- **A slot the parent already answers another way does NOT travel up.** Counts compose; a state the
  parent already summarises is not repeated per child (`OpenAI · not configured · not configured · in
  use · not configured`). The funnel takes `own: true` for this; every other **count** still climbs.
- **A dot that needs the fold opened answers nothing.** Whatever feeds a subfold's state loads with
  the page, not on first open. For: the point of the light is to be read while everything is shut.
- **Register a subfold created at RENDER time**, when the list of them comes from the server (one per
  AI provider): add it to the mapping as it is drawn. For: the "every slot resolves to a fold" check
  must be able to see it.
- **Depth stops at three.** Section, subsection, control. A fourth is a page.

### Save sits at the bottom of all the folds

**One action bar, stuck to the bottom of the panel, below every fold**, not a Save inside each
section.

- **It is where the eye ends up**, whichever fold was open. For: a button inside a fold is one you
  scroll back up to, or never see.
- **It matches what the code does.** If one call saves the panel (language, canvas orientation,
  hide-photos switch and the username), the button belongs to the panel, not to the Account fold.
- **`position: sticky; bottom: 0`, not fixed.** For: sticky keeps it inside the sheet, so it does not
  float over the page when the sheet is shut and needs no knowledge of the sheet's height. Give it
  the panel's own background (a transparent bar over scrolling text is unreadable when you reach for
  it) and `padding-bottom: env(safe-area-inset-bottom)`.
- **Actions that are not "save this panel" keep their own button, in their own fold**: changing a
  password, deleting an account, running a backup. The test is whether the panel's save call would do
  it; if not, it is not on the bar.
- **A server-rendered app with one form per fold is already compliant**: each `<form>` posts its own
  section and the button is the last thing in it. The rule bites when a panel has *one* save for
  *several* folds.

**Why this and not a tab strip.** Tabs hide the existence of what is not on screen; a stack of closed
folds shows everything the page can do and how much of each there is, in one screen, on a phone.
