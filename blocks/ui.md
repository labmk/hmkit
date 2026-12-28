# Reusable interface pieces

Colour, type and spacing are `../design/style.md`; PWA and navigation behaviour are
`../design/webapp.md`; the CSS itself is `../design/tokens.css` + `../design/primitives.css`,
vendored per app. This file is why each piece looks the way it does.

**The pieces themselves are real files, not descriptions**: open **`../ui/gallery.html`** in a
browser and every element below is rendered from the canonical CSS. The markup in it *is* the
contract: copy it, and the element looks the same emitted from a Python f-string as from JSX. Three
of them ship as more than markup:

| File | What it is |
|---|---|
| **`../ui/netdot.js`** | the connection light: behaviour **and its markup**, framework-free ES module, `mount()` returns `stop()`. It builds its own glyph — the app supplies one empty `<div class="netdot" hidden>` |
| **`../ui/netdot.css`** | …and its look: a wifi glyph coloured by state, crossed out when the link is gone. **Vendor both or neither** — see "A shared piece ships all three" below |
| **`../ui/tabs.css`** | the **project tab strip**: one tree, one trip, one tab. Look only — the app emits the links (or buttons) to the markup contract written at the top of the file |
| **`../ui/views.css`** | the **view switcher**: two or more icon links for one subject's views, beside the heading. Look only, markup contract at the top of the file |
| **`../ui/settings.html`** | the canonical **personal settings** page: section order, and which things may never be admin-only |
| **`../ui/admin.html`** | the canonical **admin** page: section order, worst-first |

Two apps that both vendor these have the same connection light and the same page furniture by
construction.

## Ship these in every app

| Piece | What it is | Reference |
|---|---|---|
| **Connection light** | a wifi glyph in a free corner, coloured by RTT threshold, struck through when there is no link. **No dot, no readout** — a colour and a familiar shape answer "is it me or the wifi"; "75 ms · 7.7 Mbit/s" is a number nobody acts on | `../ui/netdot.js` + `../ui/netdot.css`, both vendored |
| **Project tabs** | one tab per tree / per trip, above the content. Switching projects is the most frequent navigation, and it may not cost a trip through the menu | `../ui/tabs.css`, vendored |
| **Bars** | the MAUI header, sections, search, corner button, Select and subjects of an app whose pages Python draws; the page says what stands in each place (`Bars.header`) | `../ui/bars.py` with `bars.css` and `bars.js`, vendored |
| **Back link** | real `href` on every sub-page, never `history.back()` | hmtrip `ui.py: drawer(back=…)` |
| **Drawer / menu** | sideways navigation only; never the way back | hmtrip |
| **Confirm dialog** | one loop binds every `dialog.confirm` to its `<id>-open` / `<id>-close` buttons, so a new confirmation needs no new JavaScript — and without JS the dialog renders inline, still readable | hmtrip `JS` |
| **Field** | label above control, sentence-case caption, 16px input, 44px height | `primitives.css .field` |
| **Category chip / tagged row** | left border + tint from `--tone-*`/`--tint-*`, never a filled block | hmtrip items |
| **Per-file upload progress** | one line per file, like `podman pull` — a single percentage for a batch hides which file is stuck | hmtrip |
| **Work strip** | an app reading in the background shows labelled bars under the toolbar holding the HMC button, only while the work runs: `<hm-bar work="<base>/api/hm/work">` (with the base: a bare relative URL misses on a nested page) and an endpoint answering `{"work": [{label, done, total, href?}]}`, empty when idle; `href` makes the bar a link to where the work is followed (`/_hmc/routing/activity` for reading that feeds routing) | `../ui/hm-bar.js`, vendored |
| **Time range picker** | a screen filtered by time shows the range as one control, Grafana's shape: a `<details>` whose summary is the range's name, holding relative presets (a link each, so a bookmark moves with the calendar) and a From/To form that pins a range: `type=date` for days, two short `<select>`s (Jan, 2026) for months, never `type=month`; filters around it apply on change, no Show button. Works with JS off. **Why:** fixed day or month pages hide anything across their edge; iOS draws `type=month` as wide as "December 2026" whatever width it is given, so it leaves its menu, and Firefox has none | hmfin `web.range_picker`, HMC receipts |
| **Chart crosshair** | a chart carries its values in a `data-tip` attribute and a script draws a line and a value box at the pointer: mouse hover, a finger tapped or slid along it (`touch-action: pan-y`, so the page still scrolls), arrow keys on a focused chart. On touch a bar that is a link shows the box first and the box holds the links; a mouse click follows the bar. Over long ranges the axis names years, and bars become quarters, then years. Works without the script as a plain chart. **Why:** a finger cannot hover, and a tap that leaves the page hides the value it was after | hmfin `web.plot`, `app.js` |
| **Message after redirect** | `?msg=…` on a 303 rather than client-side toast state; survives a reload and works with JS off | hmtrip |
| **Empty state** | says what to do next, not "no data" | both |
| **Pressed and busy button** | a form submission that sends a request marks its submitter `aria-busy="true"` and disables it after the event, so the press shows and cannot repeat; `pageshow` clears it when the browser restores the page from its back cache. One `touchstart` listener on the document (passive, empty) makes `:active` apply on iOS Safari. Look is `primitives.css [aria-busy]`. **Skip local dialog submissions (`method="dialog"`):** they only close a dialog, so no navigation resets a disabled submitter and Close stays unusable after reopening. **Why:** a button that posts and waits with no pressed, busy or done state is read as broken | HMC `hmc.js` |
| **Save-for-offline button** | asks the worker to precache a named list, reports what landed | hmtrip |
| **Log / report box** | any log, check report or block meant to be pasted elsewhere gets a **Copy** button top right and, when its lines carry a level, a **level filter** with a count per level (PASS or DEBUG off by default). The toolbar ships `hidden` and the script reveals it, so with JS off every line shows and no dead button sits there. Copy takes the lines shown. **Why:** a report is read to find the one FAIL and then pasted into a chat | HMC `pages.log_box` + `hmc.js` |

## Phone-shaped layout rules

- **Stacked blocks, not tables, below ~600px.** For: a three-column admin row puts the name field,
  the count and the verb on top of each other with buttons wrapping mid-word.
- `min-width: 0` on grid and flex children. For: one long unbreakable string scrolls the page
  sideways.
- Tabular numerals in any column of figures.

## Progressive enhancement, concretely

- **A `<label for>` styled as a button** makes upload work with no JavaScript, and still gives iOS
  the Photos / Files / Scan sheet.
- **Disclosure by checkbox, not `<details>`.** For: Chromium hides a closed `<details>`'s content
  with `content-visibility`, which `display:block` cannot override, and the desktop panel renders
  empty.
- A hidden file input carries `pointer-events: none`. For: absolutely positioned, it otherwise sits
  on top of later content and steals the tap. Clip it too (`overflow: hidden; clip-path:
  inset(50%)`, inside a `position: relative` parent). For: WebKit draws its button at the engine's
  width whatever `width` says, and in a top bar it widens the page by 20 px.
- **A closed `<details>` needs `details:not([open]) > :not(summary) { display: none }`** where its
  content is absolutely positioned. For: WebKit lays a closed info paragraph out and the page
  scrolls sideways.
- **Write a control's label or icon only when it changes.** Re-setting `textContent`/`innerHTML` of
  a button on every state update, even to the same value, replaces its child nodes; WebKit then
  drops a tap that began on the old node, so the first press after typing does nothing. Compare
  before writing. For: a Save that needs two presses passes every Chromium check.
- **A link or a form `action` to `#id` inside a fold opens the folds around it in script**
  (walk `closest('details')` up, set `open`). For: Chromium opens a closed `<details>` holding the
  fragment, WebKit does not, so a filter's Show lands in Safari with its section shut.

## A named form control can hide the form's own properties

A hidden `name="action"` control makes `form.action` return that input instead of the destination
URL, so `.endsWith()` throws and the browser navigates away. The same collision applies to names
such as `method` and `submit`.

Read the destination with `form.getAttribute('action')`, resolving a relative URL against the
document when needed. Find a control with `form.elements.namedItem(...)` or a scoped selector, never
a named property.

Exercise enhanced submissions with their real hidden fields and submitter values in a browser.
Assert both the resulting write and the intended page location, and fail on page errors.
For: ordinary form POST tests pass because the server still receives the right fields; a successful
write alone hides a broken enhancement.

## Every element is a step in a journey

**Write the journeys first, then draw only what they touch.** The UI is minimal but clear: every
element serves an explicit purpose in a user journey, with less text, laconic menus and only
necessary elements; each element is a part of the flow even if the flow is one step (a setting
change). A journey is a person's goal and its steps: "file this kind into that folder", "stay signed
in on the laptop", "find why the upload failed". Every element on a screen is a step of one of
them: something to read before deciding, or something to press, type or drag.

**The test, per element: which journey, which step?** No answer, no element. That removes:

- **Mirrors of the data model.** A table per stored entity, a fold per backend module. File
  explorer, Rules and Routing were three views of one workflow; one board does the job.
- **Read-outs nobody acts on.** A count, an ID, a timestamp is shown only where it decides a step
  (a backlog count before Start, a size before Delete). Otherwise it goes to Details.
- **Explanations.** A sentence under a control is the description rule below (one, at most 14
  words); a paragraph above a form is a doc. Headings are nouns, buttons are verbs.
- **Two ways to the same step.** One place sets a value, one button starts a job (see "One element
  for one idea" and settings.md "One owner per setting").
- **Advanced folds as storage.** A control kept "in case" is not a step; delete it, or move it to
  the journey that needs it. A fold opens a journey's later steps, not a drawer of leftovers.

**A menu opens where it was asked for.** A context menu, a merge choice, a confirmation of a drop
appears at the pointer or beside the row it acts on, never in a bar at the bottom of the page or the
screen. Keep it inside the viewport, flipped above when there is no room below.
For: the eye is on the thing just touched, and a choice placed elsewhere is not seen.

**Laconic is not cryptic.** A label is the word the person uses for the thing, not ours: "Sign out
after unused, days", not "Refresh TTL". Keep what a step needs to be done right first time: the
consequence of a destructive verb, the unit of a number, the state a job is in.

**Check it by walking each journey with the screen**: every element touched or read, none left
over. An element left over is the finding.

## A field's description is ONE SHORT SENTENCE

**One sentence, at most 14 words. A placeholder, at most 6.**
For: the screens that read well already do this, with the readable half at 1-8 words; the long ones
grow by explaining the *reason* on screen.

**The reason belongs in the code, not under the control.** *"Leave the year empty and each file
keeps the date it carries. Fill it in for a batch whose folders say nothing"* is a comment that
escaped into the interface. The person needs to know what the box does; the next developer needs to
know why, and those are different audiences and different places. Put the argument next to the
code.

- **A description that has to be two sentences is usually two controls**, or one control doing two
  jobs.
- **Never restate the label.** "Description — what this thing is" is the label twice.
- **Never state a default the control already shows.** If the box is empty and empty means "leave it
  alone", say that in the placeholder rather than in a sentence underneath.

### It must say the DEPLOYMENT's noun, not a generic one

One image deployed several times means every string is read by different archives. A description
that says "picture" on a recipes deployment and "memes" on a paintings one tells somebody they are
in the wrong place. Use the vocabulary table (`{sg}`, `{pl}` and the Russian cases); a description
that hardcodes a noun bypasses it.

**Check it, don't intend it.** A test walks every string against every profile
(`test_no_deployment_speaks_another_deployments_vocabulary`).

### And the same control is described the same way everywhere

Two screens that do the same thing explain it the same way, in one sentence each.
For: the drift is invisible per screen, because each one reads fine alone.

**Enforce it with a measurement.** A rule about prose that is not counted drifts back to long
descriptions within a release. A test walks the whole string table, in every language, and names
every key that is over (`test_ui_descriptions_are_one_short_sentence`).

## An editable field is editable from the moment it is drawn

No Edit button in front of it. For: a tap that asks permission to type is a tap that is always
granted.

**Save and Cancel, in that order, and nothing else.** Cancel is a way back to the stored value.
Where the reader may not edit, render the value as text rather than a disabled field.
For: a greyed-out box invites a tap and then refuses it.

This applies to the fields a screen exists to show: the caption on a meme, the year on a canon
entry, the note on a record, not to every control. A destructive verb still confirms.

## A list of decisions is a table, and the proposed value is the field

Rows a person goes through one by one (a model's proposals, moves to confirm, people to bind) are
**one row each, at most two lines**: what it is, its count, the proposed value as an editable
field with its reason in small text under it, and the verbs as small buttons at the row's right
end. **Accept saves what the field says**: there is no Change action with its own form. Decided
rows say their state and offer Undo; a filter shows the open ones first. In HMC's menu this is a
`resource` drawn by contract 2.10 (an inline one-input action, item `note`, `actions`, `filters`).
For: a proposal drawn as a stack of facts, a full-width input and three stacked buttons took a
screen per folder, and Change asked again for a value the row already showed.

## One workflow is one page, and status links to where it is decided

Steps of one workflow (propose, decide, make, run) sit on one page, the decision list under the
state it feeds, separated by a rule, not as sibling menu rows. **A status block that says
something waits for a decision is a link to the page that decides it**, and that page links back
to the screen it serves (contract 2.10: an app's own `link`). A diagnostic log of a one-off job
is not a menu node: its progress is the job's phase and bar.
For: a proposal split over Migration, Proposed layout and Proposal log was three rows to find,
the board's "decide them in HMC" banner was text to retype as navigation, and the log was opened
once and never again.

## A screen that shows derived data and cannot correct it is a dead end

If a screen displays what OCR read, what a model guessed, or what an importer parsed, it has a way
to write over it; the rules for the field itself are in `blocks/data.md`.
For: the value is otherwise wrong permanently and the only remedy is deleting the record, which is
how an archive loses a picture because a machine misread the words on it. A read-only detail screen
looks finished, which makes this the cheapest thing in this file to get wrong.

## Every filter the API accepts needs a control, or it is dead code

**A parameter with no control is untested by use.** Either draw the control, or delete the
parameter. If it exists for scripts rather than for the app, write that next to it and keep it in
the read-only API (below) where something exercises it.
For: an API surface kept "for later" is one nobody checks, and it is wrong by the time later
arrives (a `tag` filter that nothing sends is unreachable from the product and silently ignored on
the FTS path).

## The doors into an upload: picker, drag, paste, share

A desktop has all of them and a phone has one, so the order matters:

- **The picker, as a `<label for>` over the input, is the primary control** and must work with no
  JavaScript. On iOS it is the *only* one of the four that works, so it is what gets drawn large.
- **Drag** onto the same zone: desktop.
- **Paste** anywhere on the screen: desktop, and the natural gesture for anything copied out of a
  chat. Bind the `paste` **event**, never `navigator.clipboard.read()`.
  For: it does not exist on an insecure origin and LAN apps answer over plain HTTP.
  Bind it to the *document*. For: nobody aims at a target before pressing ctrl-V, and a paste that
  works only while one box has focus is concluded not to work. Take the listener off when the screen
  goes, or every view visited stacks another.
- **Share target**: not available. iOS has no Web Share Target; ingestion goes through a Telegram
  bot.

**Drag and paste put their files into the same `<input type="file">`** the picker fills, via
`DataTransfer`, the only way to write a `FileList`. Setting `.files` from script fires no `change`,
so dispatch one.
For: a parallel list lets the count, the ceiling, the per-file rows and the submit handler disagree
about what is being sent.

**The `accept` list is a filter on the phone's gallery**: `image/*` greys out every video.
For: a format the server accepts can still be unreachable from the device most of it is shot on.

**A request helper that defaults `Content-Type: application/json` must leave a `FormData` body
alone.** The test is `body instanceof FormData`, and the helper then sets no type at all.
For: setting the header by hand replaces the `multipart/form-data; boundary=…` the browser would
write, so the server cannot find the file and answers 422, which looks from the client like every
other call.

## The mapping board: what goes where, drawn as wires

**`../ui/board.js` + `../ui/board.css`, vendored together.** For any page whose journey is "this
kind of thing goes there": columns of rows, source on the left, target on the right, a wire per
link (kind → folder → app; from → rule → to). A mapping uses this, not a table of selects.

- **Markup is the contract**: `[data-board][data-action][data-links]` holding `.rb-wires` (an
  SVG) and `.rb-col` columns of `.rb-node[data-node]`. A row that links out carries
  `data-accept` (the node prefixes it may link to) and a `.rb-knob`.
- **A link is the page's form post**, sent by fetch to `data-action` with `from`, `to`, `on`;
  the answer is the page, whose `<main>` replaces this one. No reload, no jump to the top.
- **A page that replaces the board itself** (its own forms, a reorder) dispatches `rb:setup` on
  `document` afterwards and the wires follow the new rows. For: without it the board keeps drawing
  the rows it found first, and the page reloads after every own change.
- **Drag the dot, or tap the dot then the target.** The second tap is taken on `pointerup`.
  For: WebKit sends no click after a prevented `pointerdown`, so a click-only target never links on
  a phone.
- **A click on a wire lights it**: the wire and the two rows it joins stay bright, every other
  wire dims, so a link in a crossing bundle can be followed from end to end. A click elsewhere
  or Escape clears it.
- **A right click on a wire is its menu, at the pointer**: Remove, and Confirm on a board that
  has suggested links (`data-confirm`), greyed out when the link is already a person's.
  For: a Remove button shown at the bottom of the screen goes unnoticed. The wire is drawn with a
  14px invisible hit stroke, so it can be clicked at all.
- **A long press on a wire is the same menu** (500 ms, the finger still), and the press's click
  is swallowed. For: iOS Safari sends no `contextmenu` for a touch, so a phone had no Remove.
- **A row's name opens its page**, a link to the row's own path, not a sheet over the board
  (`settings.md`, "A menu node is a page").
- **Phone**: the columns stay side by side with their wires, with narrower gaps, padding and type;
  the knob's touch target stays 44px. For: a stacked list of text links lost the picture the board
  is for. Without the script each row says its links as text (`.rb-to`).
- Tones: `person` green, `trying` dashed amber, `off` and `derived` grey; a derived wire is
  not removable.
- **The rows order themselves for the fewest crossings** on every setup: each row takes the mean
  position of what it links to, swept left to right and back, and the order with the fewest
  crossings wins. Only siblings move: a row with its sub-rows beside it moves as one, so a tree
  keeps its shape. Rows that link to nothing follow in their own order. For: a column in a fixed
  order (alphabetical, by creation) crossed its wires into a knot nobody could follow.
- **A filter field in the last column's heading**, inline, so the board does not grow. Every word
  must appear in a row's text, name, path or id; a match keeps what it links to upstream and
  downstream and the rows it sits in, every other row hides. `data-filter` on the board names the
  field in the page's language. A page whose last column is too narrow for it marks another heading line
  with `data-rb-filter` (the board's own title) and the field goes there.
- **`.rb-warn` frames a row in red** where it goes nowhere it should (a kind with no folder).
- **One wire per hop**: where a row reaches an app through the row beside it (a kind filed in a
  folder that goes to an app), the wire to the app starts at that row, not at the first one.
  For: wires that skipped a column crossed every row in it.

## A before/after comparison follows the pointer, not a range

A split view (a picture before and after, a line between them) is not a hidden `<input type=range>`
laid over the pictures.
For: the range value maps to the thumb's centre, not the pointer, so a click at 20 % sets 15 to 18 %
and the line lands beside the finger; shrinking the thumb narrows it without closing it. On iOS a
range moves only when its thumb is dragged, so a hidden one is a control nobody can find.

- Set the split from `pointerdown`/`pointermove` on the box (`setPointerCapture`), as the
  pointer's fraction of the box's width.
- Keep the range for the keyboard: `pointer-events: none`, focusable, its `input` sets the same
  split; show focus on the box with `:has(input:focus-visible)`.
- `touch-action: pan-y` on the box, so a vertical swipe still scrolls the list.
- `draggable="false"` on the pictures. For: Chromium starts a native image drag and cancels the
  pointer part way.
- Verify with a real click, a drag and ArrowRight in both engines, not by reading the CSS back.

## One element for one idea, in every view of the app

`vendored.map` and `design-check` police the pieces shared **between** apps; nothing polices the
pieces shared **inside** one, and that is where the drift happens, because an app is written a
screen at a time. A card in the timeline and a different card for the same idea in another screen
disagree about the size of Save, the order and labels of the actions and how much of the picture you
see; a fix lands on one and never reaches the other.

**The rule.** A screen that needs to show an idea the app already shows uses the element the app
already has. A second element for the same idea needs a reason written next to it; "this screen is
a bit different" is not one, that is what a parameter is for.

Three things get shared, and an app usually shares the first and forgets the other two:

- **The container** — the card, the row, the panel (`cardShell` + `cardMedia`); what a screen adds
  goes in the body.
- **The fields** — one `lineField`, one `textField`, one class on every input. For: the same
  textarea was 14px on one screen and 16px on another, and 14px is the size at which iOS Safari
  zooms on focus and does not zoom back.
- **The action bar** — one Save/Cancel, in one order, with the destructive verbs after a separator.
  Sharing is that one function draws it, not that two screens both "have a save button".

**Check it BETWEEN views, because no per-view test can see this.** Render two views, pull the
computed height, font size, radius and padding off the same-named element in each, and assert they
match (`tools/ui_check.py` → `check_views_share_their_parts` is the worked example, six lines of
measurement). For: each screen is internally consistent, so each passes alone.

**When a view stops using its bespoke element, delete that element's CSS.**
For: a superseded component's rules contradict what is drawn and get "cleaned up" back into use by
the next person who meets them.

## A shared piece ships all three of behaviour, markup and look

A shared piece that shares only its *behaviour* and leaves each app to supply the element and the
stylesheet diverges: the same "vendored" connection light came out as a wifi fan with a readout in
one app and a bare dot in another, and both matched the documented contract and passed
`design-check`. **Vendoring one dimension of a component guarantees divergence in the ones you left
out, and it is worse than not vendoring, because the check reports green.**

For anything in `ui/`:

- **The module builds its own markup.** The app supplies one empty element and nothing else.
  For: markup each app writes for itself drifts.
- **The stylesheet is vendored alongside**, listed in `design/vendored.map` on its own line. If a
  piece has a look, its look is part of it.
- **Placement stays with the app, and the shared file must not contain it**: no `position`, no
  `inset`, no `z-index`. For: which corner is free is a fact about the app's screen, not the
  component. A vendored copy that has grown a `position` has been edited.
- **What is genuinely per-app goes through options**, not through the app rewriting the piece:
  labels, endpoints, a variant class.

Check it by opening the same control in both apps, side by side, and looking. `design-check`
compares bytes, so it can only say the vendored file is intact, never that enough of the thing was
vendored.

## A component declared inside a render is a new component every render

The failure reads as a broken keyboard: you type one character into a field and the focus is gone.

A component defined during a render (a helper that returns JSX, declared inside the component that
draws it) is a **new component type** on each pass. React unmounts and remounts the whole subtree
instead of updating it, which takes the focus, the selection, the scroll position and any
uncontrolled input's value with it.

- **Declare it at module scope** and pass what varies as props. It costs a longer prop list.
- Or **call it as a function** — `renderPage({...})`, not `<Page {...} />` — so there is no
  component boundary to compare at all.
- The same applies to a component built by a factory, memoised or not, if the factory runs during
  the render.

A type checker, a default lint rule and any assertion about markup miss it: the DOM is correct in
every snapshot. **The check that sees it types two characters and asserts the second one arrived.**

## One project per tab

An app holding several of the same thing (trees, trips) gets a permanent strip directly above the
content, one tab per project, and switching costs **one tap**.
For: which one you are looking at is the single most frequent thing the app is asked to change.

- **Tabs are for the subject, never for views or sections.** A view switcher is icons on the heading's
  row ("Views are icons"), and sections are folds. For: tabs hide the existence of what is not on screen, which is
  why `blocks/settings.md` chose a stack of folds over tabs; a full-width band of text tabs costs
  43px of canvas.
- **A tab carries the name, and a count only where the count is news.** A count says how much is in
  the one you are *not* looking at, the way a closed fold's summary does. **Never print a number the
  page already prints beside it** ("9 items" under the title and the same 9 on the tab). For: it is
  not a second fact, and on a phone it costs width in the one strip that must not wrap. Keep counts
  where the projects genuinely differ in size and the page never says so.
- **Only what you would actually switch to.** Archived projects stay in the menu. For: the strip is
  the working set.
- **Below two, do not render it.** For: with one project the strip restates the page title in a
  control that cannot be used, on 44px of the scarcest space there is.
- **In a server-rendered app the tabs are `<a href>`, not buttons or JS.** For: switching works with
  JavaScript off, survives being opened from a shared URL, and can be middle-clicked into a real
  browser tab. An SPA that switches in place uses buttons with `role="tab"`; `ui/tabs.css` styles
  both.
- **Scroll the current tab into view.** Past three or four projects the strip overflows. For: a
  strip that never shows you where you are is worse than no strip. This is the one line of
  JavaScript, an enhancement: with JS off every tab is still a working link.
- **Keep the page's own `<h1>`.** For: the strip scrolls sideways and can show four names, so the
  heading is the only thing that states which one this page is; installed, there is no browser tab
  title either (`design/webapp.md` §7).

## Views are icons

One subject seen two ways (a rule board and the activity it causes) is one page with a view
switcher, not two menu entries and not a strip of text tabs.
For: two entries for one subject make the person learn which one holds what.

- **Icons on the heading's row, each a link with its own URL.** `ui/views.css`, `<nav class="views">`.
  For: a text band costs a row of canvas; a URL per view survives sharing and works without JS.
- **The name is in `aria-label` and `title`.** For: an icon names nothing to a screen reader.
- **A person who may see only one view gets no switcher.** For: one icon is a control that cannot be used.
- **The heading names the subject, not the view.** For: the current icon already says which view.

## The traffic light: three states, as WORDS, with fill as well as hue

A red/yellow/green dot per integration: not configured / configured but not in use / in use.

- **The state is a NAME first and a colour second.** The word is in the summary next to the dot, on
  `title` and on `aria-label`, and in `data-state` where a harness can read it without comparing
  pixels. For: red and green are the pair a colour-blind reader cannot separate, and the house
  accent already sits beside `--danger` on the wheel (`../design/style.md`).
- **The three dots differ in FILL, not only in hue** — ring, half, solid. For: they stay three
  things in greyscale, at 8px, and printed.
- **A bare dot is not a control and not a sentence.** The connection light gets away with a glyph
  alone because it answers one binary question people already know the shape of; a state meaning
  "this integration has a key but nothing is using it" has to say so.
- **Three states, not two, because "off" has two causes and they need different actions.** Nothing
  configured is *your turn*; configured but not activated is *pick it*; and where a deploy-time
  switch can override both, **say that separately**. For: four green dots over a feature switched
  off at the pod is a panel lying with every light it has. The same split applies outside
  integrations: two-factor reads *off* when nobody has enrolled and *off* when somebody started and
  never confirmed a code, and only the second is waiting on anyone.
- **A name is not a state, and of a name and a light the NAME is believed.** `openai · no key`, not
  `openai`. For: the bare name says what was chosen and nothing about whether it can answer.
- **Load the states with the page.** For: a light you must open something to see answers the
  question you opened it to ask.

## Icons, and the grid they sit on

### The cell

**A cell is one tap-target square — `--control-h`.** It is 44px because iOS says so, so a row of
buttons is already on a 44px module. Everything follows:

- **Every control is a whole number of cells wide.** One glyph is 1×1; a control carrying several is
  1×2 or 1×3. Nothing is 1.4 cells, and no width is a hand-picked pixel: it is `--u` cells plus the
  gaps between them, so a button is widened by changing one number.
- **Every row uses the same cell and the same gap**, so the columns line up between rows without
  either row knowing about the other.
- **A row's leading sign gets a cell of its own**, so the first button of every row starts on the
  same column.

**The cell is a TOUCH unit.** A desktop-only surface running `data-density="compact"` has a
`--control-h` of 28 and the floor does not apply: two icon buttons of 30px (a 22px gear does not fit
a 28px box) are mouse targets. That is a deviation with a reason; **do not "align" it later.** What
still applies there is everything in *Iconography* below: both icon-only controls carry `aria-label`
*and* `title`.

```css
.bar{--cell:var(--control-h);--cellgap:var(--space-2);gap:var(--cellgap)}
.bar>.btn,.bar>button{--u:1;flex:0 0 auto;padding:0;
 width:calc(var(--cell) * var(--u) + var(--cellgap) * (var(--u) - 1))}
.bar>.u2{--u:2}
.bar>.u3{--u:3}
```

**Specificity trap: the base rule must not outrank the modifier.** Written
`.bar>.btn, .bar>button, .bar>label.btn`, `.bar>label.btn` is **(0,2,1)** against `.bar>.u3` at
**(0,2,0)**, so a three-glyph button stays one cell wide, its emoji wrap onto three lines, and it
renders **83px tall in a row of 44px buttons**. A selector more specific than the modifier meant to
beat it is the whole bug; `.btn` already covers the label.

### One sign per row, not one per button

`↓ PDF · ↓ calendar · ↓ wallet · ↓ offline` says *this comes to you* four times. Say it **once, at
the head of the row**, and the glyphs stop competing with it for width. Same for `+`.

- The sign is **`aria-hidden`** and every button keeps its own accessible name. For: a screen reader
  does not read left to right along a row.
- **Two signs at the same font-size are not the same size.** `↓` is a lighter glyph than `+`; give
  both a cell and centre them in it.
- **What the sign does not cover stands past a divider.** Archiving and "show the map" are things
  you do to the page, not things you take away or add.

### What wraps must be the thing that is only sometimes there

A row wraps at whatever no longer fits, so **the order is a wrapping decision, not a ranking one**.
A button that appears only when something is wrong and is two cells wide goes last. For: sitting
first it pushes the buttons that are *always* there onto a line of their own.

**The permanent residents must fit one line at the narrowest width you support** (~340px of usable
width on an iPhone mini). Measure that, do not assume it. For: otherwise a three-glyph button
becomes 1×2.

### Iconography

- **Take the glyph from a set people have already learnt** — Material Symbols (Apache-2.0) in every
  app here. For: an icon nobody recognises is worse than the word it replaced.
- **Never imitate a company's mark.** Use Material's `picture_as_pdf`, not an Acrobat-style A.
  For: it is somebody's trademark, and at 18px beside an arrow it is a red squiggle; the icon is
  *the thing itself*, not the brand that reads it.
- **The word moves into `title=` and `aria-label=`; it does not disappear.** For: an icon-only
  control that says nothing to a screen reader is no label.
- **A count is not a word.** An attention button that loses its text keeps its number. For:
  *something needs you* without *how much* is the half that does not help.
- **Two controls that differ only in tint are one control.** Un-archive is a different box (the
  arrow pointing out), not the same box in green.
- **Say what the button promises, not how it is done.** "Offline copy" is `cloud_off`, not a
  download arrow: the row's `↓` already says a file comes to you, and the button promises that the
  trip opens when the cloud is gone.
- **A glyph fills its cell.** 22px in a 44px square. For: 18px reads as a small mark on a large
  button, the opposite of what a grid of icons is for.
- **Do not draw a control for something that is not there.** No map globe for a trip without a map.
  For: a button that toggles nothing looks like a broken one.
- **A toggle shows which way it is pointing**, or it is a button you press twice to find out.

### The same concept gets the same glyph, in every app

**This table is the vocabulary.** If an app needs a concept that is not here, add the row rather
than picking a glyph.
For: an audit of size, tap target and accessible name passes a review button drawn as a *shield* in
one app and a *warning triangle* in another; no geometric check sees the same idea drawn two ways.

**The set is `ui/icons.js`. Vendor it; do not redraw it.**
For: a name in a table is a promise, a path in a file is a guarantee; a list of names alone lets
each app draw its own.

| Concept | Key in `ui/icons.js` | Where it is used |
|---|---|---|
| a random one | `random` — a die, five pips | hmeme |
| the feed of everything | `feed` — a post: picture + two lines | hmeme |
| the time view | `timeline` — an axis with lifespans | hmtree |
| the map / where things are | `map` — a ring, equator, meridian | hmtrip, hmtree |
| put something in | `upload` — arrow out of a tray | hmeme |
| take something away | `download` — the same arrow, reversed | hmtrip |
| ask the model | `ai` — a robot head | hmeme, hmtrip |
| add | `add` | all |
| find | `search` | hmeme, hmtree |
| destroy it | `del` — a bin, never an ✕ | hmeme |
| dismiss this | `close` | all |
| out of the feed, still here | `hide` / `show` | hmeme |
| your account | `account` | hmeme, hmtree |
| everybody in the photographs | `people` — two heads; never `account`, which is one sign-in | hmfoto |
| a sale worth looking at | `deal` — a price tag with `%` cut out of it; never `favorite`, which is somebody's liking, not a price | hmtrip |
| sign out | `logout` | hmeme, hmtree |
| make a new thing | `create` | hmeme |
| correct what is already there | `edit` — a pencil over a line. **Not `create`**, which is also a pencil-ish mark and means *make a new one*: one glyph carrying both meanings is how a control gets pressed by accident, the same argument that keeps `del` a bin | hmeme |
| somebody thought this one was good | `favorite` — a heart. Not a star: in hmeme the hearts arrive from Telegram reactions, so a star would be a second vocabulary for the thing people just pressed in the chat. A toggle, so it must read differently in its two states | hmeme |
| lay the screen out under headings (by day, by month) | `headings` — two short bars, each over a row of tiles. A glyph rather than the word "day" once it sits in a row of icons: a word among glyphs reads as a different kind of control. The current choice stays in the accessible name | hmedia |
| this item is a work of art (a label) | `art` — hmart's tilted triangle, the label that replaced that app. Uneven on purpose, so it is never `play` or `warning` | hmedia |
| this item is a dish or a recipe (a label) | `food` — hmfood's steaming bowl without the chopsticks, which were hairlines at 20px | hmedia |
| this one is a video | `play` — a triangle in a **disc**. Bare, it is a shape in the picture it sits on; the disc makes it a control on top of one | hmeme |
| a reference to consult | `wiki` | hmeme |
| the instance's levers | `admin` — sliders, not a shield or a cog | hmeme |
| reset somebody's passphrase | `key` — a key, not a padlock: a padlock is a *state* | hmeme |
| this account may not sign in | `block` — the learnt circle-and-bar, not a crossed-out person, which reads as *delete this person* and is the button beside it | hmeme |
| preferences | `settings` — a cog | hmeme |
| how the content is shown: filters, order, headings | `options` — three bars that shorten; a dot on the button while a filter is on. **Not `settings`** and **not `tools`** | hmfoto, hmeme |
| the tools for what is on the screen | `tools` — a wrench. **Not `settings`**: an app's settings are HMC's; **not `more`**: three dots are actions on one item | the rule above |
| to where the person was | `back` — a chevron, in the place of the mark | hmtrip |
| the whole of it on the screen | `fit` — four corners of a frame. **Not `search`**: a magnifier is finding, not zoom | hmtrip |
| a calendar, or a file for one | `calendar` — a sheet with two rings. **Not `timeline`**, which is a view | hmtrip |
| the overflow | `more` — three dots, vertical | hmeme |
| the details of this one | `info` — an *i* in a ring. **Not `more`**: three dots are a menu of actions, this opens a page of facts | hmeme |
| hand this one to something else | `share` — three joined nodes. **Not a box with an arrow**: that is `upload` here, and the two sit on the same card bar. Opens the OS share sheet, or HMC's send table (`blocks/mobile.md`) | hmedia |
| something needs you, with a count | `warning` | hmtrip attention, hmtree review |
| put it away, reversibly | `archive` | hmtrip |
| bring it back | `unarchive` — the same box, arrow **out** | hmtrip |
| the connection | `ui/netdot.css` — vendored, not redrawn | all |

Still drawn per app, and correctly so: the **transport** glyphs (flight, train, bus, ferry, taxi,
tram, metro, walk, bike) are the app's subject matter, not shared vocabulary. Subject-matter icons
stay with the subject.

**Names are CONCEPTS, not pictures.** `random`, not `dice`; `account`, not `person-circle`; `admin`,
not `sliders`. For: the name says what the control does, so an app that later draws it differently
still calls it the same thing, and a grep for a behaviour finds it.

### Where they go

**The places are MAUI's** (`../design/maui.md`, P1 to P10): Home, name and context at the left; view
options, Select and account at the right; on a phone the sections and Search at the bottom with the
corner button above; on wide web the sections, the search field and Tools in the one top row. Mock-ups:
`../ui/maui.html`. What follows is how a header is built so that those places hold.

Behind the account button: **Account, Offline mode, About, App settings, Reload, Sign out, in that
order, and nothing else** (a client without offline mode leaves it out; `HMC/docs/app-menu-plan.md`).

- **App settings** links to HMC's page for this app, `/_hmc/registry/<app>` (Settings › Apps › the
  app), and is drawn only for a person whose level for the app is admin. For: HMC refuses that page
  to anyone else, and a link that leads to a refusal is a broken link. It is the only way from the
  app to its own household settings.
- **Account** is the app's own page for this person (their connections, language, own feeds and
  exports), and its first line links to HMC's account for name, passkeys and passphrase; an app with
  nothing per person points Account straight at HMC's. One entry named Account. For: two entries for
  one idea ("Account" and "Settings") read as one.
- **No Settings and no Administration:** a household setting of the app is HMC's, under Apps › the
  app › App specifics, and a person's own setting is Account. Nothing app-specific goes between
  Account and About.
- **These are not top-level navigation.** For: they crowd the one row a phone has, for things a
  person opens a handful of times a year, next to two they open every day. A count of top-level
  entries is a budget: spend it on what is used.

**Its items may be words, with no glyph at all.** For: a bar is one row and icons are what fit in
it, while **a menu is a column and has room for the name of the thing**; an app whose glyphs are its
own drawings (1.9px outline strokes) needs new pictures for no gain over the words. What is NOT
optional either way: the account button announcing the menu (`aria-haspopup="menu"`,
`aria-expanded`), the items being `role="menuitem"`, Escape and a press elsewhere closing it, and
each row clearing the 44px floor like any other control.

**Operations go behind the wrench, view options never do.** The wrench (`tools` glyph) holds what
*acts on* the collection: making or adding, the operations a person starts and leaves running
(Describe, Remove dust), Ask, Help. Favourites and every other filter, order, grouping and grid size
are view options (`options` glyph): one button with a dot while a filter is on, or loose icons where
a wide bar has the room.
For: a person looks for "show me less" and "do something" in two different places.

**Three ways a header menu renders broken, none visible in a test that only reads the DOM:**

- **The bar must stack above the floating buttons.** Give the bar a level above every floating
  control and below sheets and dialogs. For: a bar with `z-index` makes a stacking context, and a
  dropdown inside it can never rise above the bar's own level (a bar at 30 under round buttons at
  35-37 puts the review button on top of the open Tools menu).
- **Anchor a dropdown to its button's side of the screen, and clamp it.** The account button is at
  the far right, so its menu anchors `right:0`; a wrench at the left of a phone row anchors left.
  Pull the menu back inside the viewport after it opens. For: one rule for both runs a menu off the
  left edge.
- **On a phone the account button stays on the first row**, and the sections are the bar at the
  bottom, never a second row at the top. For: a bar that wraps sends its
  last item to the left of a second row, with its menu off-screen.

Check each by `document.elementFromPoint` at the centre **and 6px inside both edges** of every item.
For: an overlap can pass at the centre and fail only at the right edge.

**Build the items when the menu opens, not once at sign-in.**
For: `role` can change under a live session (an admin demoting themselves), and a menu rendered once
goes on offering Administration to somebody the server will refuse.

#### The mark leads Home, and the name stands beside it

The top left is HMC's mark, and pressing it opens HMC's home: `<hm-bar>` on the web, the native header
in the clients. Beside it stand the app's name and, under it, what is on screen (`../design/maui.md`,
P1 and P2).
For: the same corner does the same thing in every app, and the line under the name is the one thing
that changes.

- **The app's main act is a control of its own**, not hidden in the mark: HMeme's dice stands in the
  middle above the sections (P9). For: a mark that rolls the dice in one app and opens a tree in the
  next has to be learnt in each.
- **The name is the product's**, set in the monospace stack on the web and in the clients' paper bars;
  a floating bar over pictures uses the platform's title face.
- **The mark is part of the offline shell.** For: it is on screen at all times, so a service worker
  that does not precache it draws a broken image exactly when there is no signal.
- **Its accessible name is what it does**, "HMC home", not "logo".

### Adopting the set

`design/vendored.map` lists the apps that vendor it. Each app that does not adopt records the
reasons beside its glyphs.

- **An app drawing outline strokes** (1.9px, `currentColor`) where this set is filled decides
  between filling its custom glyphs and accepting a second idiom: which, not whether.
- **An app that cannot import a JS module vendors `ui/icons.json`**, generated from `icons.js` by
  `tools/icons-json` and **never edited**. **Generated, not parsed.** For: a parser per language is
  one more copy of the rules and has to understand the file's string concatenation; JSON is data
  every language already reads, and hand-copied `d` strings drift (a map still Material's solid
  `public`, the disc this set dropped because it renders as a bold O). `design-check` runs
  `tools/icons-json --check`, because a stale canonical JSON would let every vendored copy "match"
  over a glyph that changed. **Edit `icons.js`, then run `tools/icons-json`, in the same commit.**
- **App-only glyphs stay local, under names the set does not use** (transport modes, `pdf`,
  `wallet`). The app's test asserts no local name shadows a key in the set. For: a local `warning`
  beside the vendored one is the drift again, with a vendored file next to it looking adopted.

**Running it**, because the invocation is not guessable from the file: the path is an environment
variable and Pillow is needed as well as playwright.

```sh
podman run --rm -e ICONS=/w/ui/icons.js -v $PWD:/w -w /w \
  mcr.microsoft.com/playwright/python:v1.49.0-jammy \
  sh -c "pip install -q playwright==1.49.0 pillow && python tools/icon-check"
```

**Check it by rasterising, not by reading.** `tools/icon-check` renders every glyph, measures the
ink and the bounding box, and writes a contact sheet — **look at the sheet.**
For: a path is a string until something draws it; a typo yields an empty `<svg>`, a hole in a row of
buttons that errors nowhere. Two defects were invisible to the numbers: a globe that rendered as a
bold letter O because a filled disc merges at 24px, and a feed glyph of three bars, i.e. a
hamburger.

### Checking it

Geometry is not checkable by reading CSS. Drive both engines at your narrowest and widest width,
**in both colour schemes**, and assert:

1. every control in a row is a whole number of cells (±0.06);
2. the rows start on the same column;
3. every glyph button is ≥44px, hit-testable, and has an accessible name;
4. if a row wrapped, the thing that wrapped is the optional one;
5. a toggle looks different in its two states.

hmtrip's `tools/shot_trip.py` is the worked example.
