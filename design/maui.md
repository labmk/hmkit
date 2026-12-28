# MAUI: one interface to learn

The shared interface framework of the HM apps, on web, iPhone and Android. A person who knows one
app already knows where things are in the next one. The apps differ in what they show, never in where
the controls stand. (Not related to Microsoft's .NET MAUI.)

- **Examples:** open [`../ui/maui.html`](../ui/maui.html). It draws eight apps from one set of bars,
  with every rule number below marked on the screen.
- **Colour, type, spacing:** [`style.md`](style.md). **Single pieces and icons:**
  [`../blocks/ui.md`](../blocks/ui.md). **Settings content:** [`../blocks/settings.md`](../blocks/settings.md).
- Rules are numbered so that an evaluation can name them. A number is never reused.

## The five questions

Every screen answers these, each at its own fixed place. If an app has no answer to one, the place
stays empty and nothing else moves into it.
For: hands learn positions, not labels.

| Question | Answered by |
|---|---|
| Where am I? | the name and the line under it, top left |
| Where else can I go? | the HMC mark, the sections, Back |
| How do I find something? | Search |
| What can I do here? | the corner button, Select, the item's own actions |
| Whose is this? | the account button |

## Places

| | Role | Phone, native or web under 600 px | Wide web |
|---|---|---|---|
| **P1** | **Home**: the HMC mark | top left | top left |
| **P2** | **Name and context**: the app, and what is on screen | right of the mark, two lines | right of the mark |
| **P3** | **View options**: how it is shown | top right, first | top right, after Search |
| **P4** | **Select** | top right, after options | top right, after options |
| **P5** | **Account** | far right, always last | far right, always last |
| **P6** | **Sections** of the app | bottom left, one pill | after the name |
| **P7** | **Search** | bottom right, on the pill's line | a field, first at the right |
| **P8** | **Corner button**: Tools, or the section's one action | above Search | a button before the account |
| **P9** | **Main act**, if the app has one | centred above the sections | centred under the content |
| **P10** | **Subjects**: which tree, trip, child | a strip under the header, from two up | the same strip |

- **P1 Home leads to HMC, always.** On a page below a section, Back takes this place and returns to
  where the person was. For: a mark that means Random in one app and Timeline in the next has to be
  learnt per app. An app's main act is a control of its own (P9).
- **P2 The name is the product's**: HMFoto, never an instance's (HMFoto-Alex). The second line is the
  context: the date of the top row, the day, the folder, the section. Scrolled down, only the context
  stays. **The name has one size, 20 px bold, in every app, section and state**, the count while
  selecting and a page's own title included. It never shrinks to fit, never grows with the free room,
  and is never cut. For: a size that depends on the buttons beside it differs from screen to screen.
  Room is made in this order: a name of at most nine characters (below), then Select as its icon
  where the word leaves the name under 114 px (a screen under 380 px, or a longer language). A page's own title may take two lines.
  On a wide window the box has a fixed width: a longer date must not push the sections.
  For: the person knows the app, and wants to know how far they are.
- **P3 Options change how things look or which are shown, never the things.** Favorites and other
  filters first, then order, then headings or grid, then the app's shelves. A dot on the closed button
  says a filter is on. On wide web, filters may stand loose in the bar. For: a phone row has no room
  for five toggles, and a hidden filter reads as missing data.
- **P4 Select turns the bars over to the selection.** The count becomes the name, Select becomes
  Done, Select all stands beside it, and the actions replace the sections. Search, corner button and
  account leave until Done.
- **P5 The account menu is the same in every app**: Account, Offline mode, About, App settings,
  Reload, Sign out. An entry the app or the person has no use for is left out; nothing of the app's own is
  added.
- **P6 Two to four sections, each one or two words.** A section is a place with its own content. One
  section draws no pill. A fifth means two belong together. A way of drawing the same content (day or
  week, grid or list) is an option (P3), not a section.
- **P7 Search opens its field in place**, on the keyboard, with a clear and a close. It searches the
  section that is open and says so ("Search albums"). A section without a list opens the one that has
  it. No second search field in the content. Opening a result closes the keyboard first. For: a field
  that comes back with the page covers what was opened.
- **P8 One corner button.** With several tools it is the wrench, and its menu starts with making or
  adding something. A section with exactly one action shows that action instead: `+` in Albums, My
  location on a map. For: two floating buttons compete, and both cover content.
- **P9 At most one main act, and most apps have none.** HMeme has the dice. Its neighbours act on
  what it shows (Previous, Favorite, Share), and P8 joins their line.
- **P10 Subjects are switched in one tap**; rules in `../blocks/ui.md`, "One project per tab". The
  strip is part of the header and stays with it. An archived subject opened beside a single other one
  counts as the second, so the strip stands. For: without it there is no way back.

**Order in Tools:** make, upload or scan; the app's own operations; Ask AI; Open on the web; Help. A
line between the groups. An app's household settings are never here.

### A name has at most nine characters

`HM` included: HMCrunchy and HMArchive fit, HMArchivist does not. This is the contract's `name`
(`../contract/spec.md` §1), and `tools/contract-check` refuses a longer one in an app's CI.
For: a 390 px phone with view options, Select and account leaves the name 114 px, and nine characters
at 20 px bold need 105 to 113. A new app is named with this in mind. An app that is renamed keeps its
id: address, database and every `hm://` link hang on it, and nobody reads it.

## Behaviour

- **B1 Content is what the screen is for.** It runs the full width and under the bars. Spacers keep
  the first and last row clear at rest.
- **B2 Scrolling down tucks the sections and the corner button away; scrolling up or the top brings
  them back.** The header and Search stay. A jump the app makes, such as opening at today, is no
  scroll. For: the bars would start hidden.
- **B3 Nothing moves by itself.** Loading, counts, a progress bar or a filter never shift a control or
  the row under a finger.
- **B4 Changing section keeps each section's place**, filter and scroll.
- **B5 Back returns to the item that was opened**, by swipe from the left edge as well.
- **B6 The four states are designed**: loading (placeholders in the shape of the content), empty (what
  to do next, with the button for it), failed (what failed, and Retry), offline (what is carried, and
  since when).
- **B7 A tap does what the thing under the finger says.** A tap beside a control does nothing.
  For: a whole form in one row opened the time zones when its text was tapped.
- **B8 A menu, a confirmation or a choice opens where it was asked for**, never at the other end of
  the screen.
- **B9 One version of each screen.** A settings page is HMC's web page on every client. A native copy
  of a web page is not built. For: two copies drift, and a person finds one by search and the other
  by the menu.
- **B10 Works at the largest text size, in dark, and in every language of the app.** Bars grow or
  wrap; no label is cut without an ellipsis.

## Look

- **L1 One shape for the bars, two materials.** Over pictures, maps and canvases the bars float in the
  platform's glass. Over text they are paper: page colour, raised pill, one hairline. The places are
  the same in both. For: glass over text is hard to read, and paper over a photo covers it.
- **L2 Measures on a phone:** 44 px controls at the top, 50 px at the bottom, 14 px from the edge,
  8 px between two controls, 16 px side gutter for text.
- **L3 The bars follow the phone's light or dark setting**, pictures or not.
- **L4 Bar icons are neutral.** The accent marks the one primary action, danger and warning colours a
  state. One primary per screen.
- **L5 Icons come from `../ui/icons.js`**, and each has a name for a screen reader. Sections are words.
- **L6 One heading ladder:** one title per page, then sections, then groups; 28, 20 and 16 px. No level
  is skipped, a fold's name counts as a section, and bold text is not a heading. A phone's bar shows
  the name (P2) instead of a title in the page.
- **L7 Gaps:** 24 px above a heading, 8 to 12 px under it; 8 px between two cards or two buttons;
  16 px between a button and what stands above or under it.

## Menus and settings

The pages of an app's settings, HMC's Settings and System, and any other list of rows that open pages.
How each control is chosen and saved: `../blocks/settings.md`.

- **M1 At most three taps from the section to the setting.** No menu inside a menu that only groups.
- **M2 A page holds more than one thing.** One field, one button or one link belongs on the page above.
  Where there is only one choice, open it. An app's store page is exempt.
- **M3 A caption or a fold groups at least two items; more than eight rows in a run get captions.**
- **M4 A fold never holds a fold that holds a fold.** Another level is a page.
- **M5 A row says its answer while closed:** Language, English. Quiet hours, 22:00 to 07:00.
- **M6 The page's title is the name of the row that opened it**, and Back leads to the page with that
  row.
- **M7 One name, one place.** No two rows of a page share a name, and one name never leads to two
  places.
- **M8 A form is cards:** a small title, name at the left, value and unit at the right on one line.
  Long texts and addresses stand under their name.
- **M9 A field that only matters when another is on shows only then.** Quiet hours is a switch; From
  and To appear with it.
- **M10 Help sits behind one ⓘ beside the name.** More than 14 words never stand open;
  they go behind it or in a fold. State, errors
  and warnings that are true now are not help and stay visible.
- **M11 An empty list shows its Add form open.**
- **M12 One Save per form, at its end.** An action that is not saving has its own button beside what it
  acts on.
- **M13 Dangerous actions stand apart**, last on their page, with the verb written out.
- **M14 Search finds the setting itself**, opens its page at that line and marks it for a moment. It
  answers at once, from one index.

HMC's `tests/browser/look_acceptance.py` walks every menu page and enforces M1 to M4, M6, M7, M10,
M11, L6, L7 and the touch and text sizes. Run it after any menu change; do not check by eye what it
measures.

## Fixed and free

**Fixed:** everything numbered above, unless its rule names the exception.
**Free:** the content, and gestures on the content. That is where an app has its character.

Find the app's kind first. It says which specialties are expected, so that an evaluation does not
flatten them.

| Kind | Apps | Free, and expected | Usually left out |
|---|---|---|---|
| **Stream** | HMFoto, HMeme | tile grid, pinch to change columns, dice, viewer paging | P10 |
| **Canvas** | HMTree, every map | pan and zoom, cards on the canvas, fit to screen | P4, B2 |
| **Time** | HMBI, HMTrip | day grid, timeline, drag an event, today marker | P4 |
| **Figures** | HMFin | charts, ranges, tables, compact numbers | P4, P9 |
| **Library** | HMArchive, HMCards | folder tree, scan, drag to file, the original beside its facts | P9 |
| **Reader** | HMNews, HMCrunchy | long text, sources, progress of a report | P4, P9 |
| **Play** | HMGames | tiles; a running game takes the whole screen except a way out | P3, P4, P6, P7 |
| **Menus** | HMC Settings, System, app settings | captions, cards, boards | P3, P4, P8, P9 |

- An app of two kinds takes the kind of the section on screen: HMTrip's Map is a canvas, its Timeline
  is time. The bars do not change between them.
- **A deviation needs a reason that is about the content**, one sentence in the app's own
  `docs/architecture.md`. "It was already like that" is not one.

## Evaluating an app

One app at a time, one issue per app in its own repository, titled `MAUI: <app>`.

1. **Journeys.** Write the three to five things people open the app for.
2. **Inventory.** Open every screen on a phone and on a wide window and list every control. Give each
   one a role from P1 to P10 or "content". A control with no role and no journey is a finding: it goes.
3. **Kind.** Take the row from the table above. Note the specialties that must survive.
4. **Score.** One line per rule: `ok`, `change`, or `n/a` with the reason. Test invented data in light,
   dark and at the largest text.
5. **Weigh.** Order the changes by what a person meets daily, not by how easy they are. Name what the
   app loses, if anything.
6. **Mock-up.** Draw the main screen and each changed one, taken from `../ui/maui.html`, with the
   app's real sections and invented content. The operator confirms it before anything is built.
7. **Build.** Server and web first where a client draws what the server declares, then iPhone and
   Android. One place per role in each client's code, shared by all apps.
8. **Check.** Measure the positions: open each section and compare the frames of P1 to P8. They are
   equal or absent. Then walk the journeys.
9. **Promote.** A finding that another app would meet becomes a rule here, in the same sitting.

The score, as it stands in the issue:

| Rule | State | Now | Change |
|---|---|---|---|
| P7 | change | search at the top left | bottom right, on the sections' line |
| P4 | n/a | nothing is acted on in bulk | |
| B2 | ok | | |

**Order of worth:** first the places (P1 to P8), since they are what is learnt twice; then menus, then
behaviour, then look.
