# hm design guide — one look across our apps

Our apps should be recognisable as a family without being one codebase. This folder is what makes
that true: **`tokens.css`** (mandatory), **`primitives.css`** (optional), and the rules below.

It is not a design system. There is no component library, no npm package, no build step. The apps
that consume it share nothing:

| App | Frontend | How it takes the tokens |
|---|---|---|
| **hmtree** | React + Vite, one `styles.css` | `@import "./styles/tokens.css";` at the top |
| **hmtrip** | HTML from Python f-strings, CSS as a module string | read the file at import, emit it before `CSS` |
| **kopusha** | React + Vite embedded in a Go binary via `go:embed` | `@import "./styles/tokens.css";`, ships inside the binary |
| **hmbi** | Vue 3 + Vite, one `main.css` | `@import "./tokens.css";` at the top of `main.css` |

Plain CSS custom properties are the only layer all of them can use. That constraint is the whole
design of this folder.

---

## The look, in one paragraph

**Neutral surfaces, one loud colour, monospace as the mark.** Backgrounds and borders are greys with
no hue of their own; a single vermilion **`#ff543a`** carries primary actions and nothing else; the
app name, **wherever a name is shown**, is set in the monospace stack while all other text is the
system UI font (in a running app that is beside the
mark, top left: [`maui.md`](maui.md), P2); corners are
**8px**; categories are shown as a left border plus a pale tint, never a filled block. Light and dark
are peers: every colour is defined in both, and the accent is deliberately identical in the two so
the identity does not move when the theme does.

## Where each piece came from

| Taken | From | Why that one |
|---|---|---|
| Token structure: numbered surface ramp → named roles | **kopusha** | The only one of the three that separated "shade" from "role", which is what lets a theme swap without touching a component |
| Four type steps, 4px spacing base | **kopusha** | It had already deleted its 9px and 10px steps for carrying text people actually read — that pruning is the useful part |
| The vermilion accent on neutral greys | **zerobyte** | The distinctive thing about it; everything else there is default shadcn |
| Monospace wordmark | **kopusha** + **zerobyte** | Both brand with monospace and it costs nothing — no webfont, no logo file |
| Category `tone`/`tint` pairs | **hmtrip** | Five kinds stayed legible in a dense list without turning into a paint chart |
| Touch rules: 44px targets, 16px fields, safe-area insets, non-scrolling app frame | **hmtree** + **hmtrip** | Each one is a bug both apps hit on a phone |
| **Rejected:** the Google Fonts `@import` | zerobyte does this | Fails silently air-gapped (kopusha), inside an offline package (hmtrip), and behind a captive portal (hmtree), and leaks a request everywhere else |
| **Rejected:** Tailwind/shadcn as the shared layer | zerobyte | hmtrip has no npm and kopusha compiles its CSS into a binary; utility classes cannot cross that |

## Work has a visible progress bar

Transfers, updates, report preparation, model calls, searches and other waits show a visible linear
bar beside a short description of the current work. A changing sentence or disabled button alone is
easy to miss. Use actual byte/item progress when the total is known; otherwise use a moving
indeterminate segment without a percentage. Honor reduced motion with a static segment and an
explicit busy label.

All bytes sent means waiting for the server, not success. Keep a waiting bar until the receipt or
final operation result arrives. An accepted update request is still work: follow its operation, or
confirm the running version after a self-update. Stop the bar on completion or failure, preserve the
result and retry affordance, and never advance a percentage from elapsed time. Show individual file
progress as well as batch counts so one stalled file remains identifiable. Keep bars visible and
labelled at large text sizes and in both themes, without blocking navigation.

An app's own background work (reading documents, a migration) is shown by the work strip under
its toolbar (`../blocks/ui.md`, "Work strip"), so a person sees it from any screen of the app, not
only from the screen that started it.

Repeated background refreshes must not insert and remove space above interactive content. Reserve a
stable progress slot or use a noninteractive overlay; check control positions both while a delayed
refresh is running and after it finishes.
For: an inserted progress row makes a launcher jump every few seconds though the counts have not
changed.

Once a usable count or metadata snapshot is visible, routine background invalidations update it
quietly rather than flash a progress bar on every receipt. Preserve initial unknown-state and
explicit-refresh progress, stale or unavailable labels, and authoritative updates. A stationary
overlay can still be distracting when it repeatedly appears and disappears during ongoing uploads.

For: text-only status makes a delivered report look idle, and request acceptance does not explain
the remaining server work.

## Home and the bar are paper

One look on web, iPhone and Android; the web Home is the reference. For: the tiles are the same
everywhere, and glass cannot be matched on web or Android and weakens line artwork.

- **Bar.** Page background, one hairline under it, no capsule, box or shadow round a control. The mark
  and the name in monospace on the left, controls on the right, 44 px targets.
- **Icon ink.** Bar and section icons are `--text-muted`. The accent is for a primary action, danger and
  warning colours for a state. Search, settings and upload are not primary.
- **Attention.** One mark: the status dot with the count beside it. Never a dot and a separate red badge
  for the same number.
- **Avatar.** A neutral outlined circle with the initial.
- **App tile.** 64, radius 12, `--shadow-1`, artwork as supplied. No glass, blur or tint over it.
- **Tile name.** `--text-sm`, 600, at most two lines, broken between words, never hyphenated; a single
  word too long for the tile shrinks, then truncates. The full name stays in the accessible name. The
  person's larger text size still applies.
- **App count.** On the tile's corner, on every client.
- **Add tile.** Dashed outline, no shadow.
- **Upload** has one glyph on every client, the kit's (`blocks/ui.md`: an arrow out of a tray).
- **System glass** stays only where the platform draws it itself: sheets, menus, the keyboard, controls
  over photos and maps. An app never adds it.

## Fixed and free

**Fixed** — an app may not redefine these, or the family stops looking like one: the accent and its
ink, the surface roles, the type steps, the 4px spacing scale, `--radius`, the monospace wordmark
**where a name is shown at all**, and the no-webfont rule.

**Free** — the app owns whatever is its actual subject: person cards and their sex colours, a
timeline spine and item kinds, a query grid. Map those onto `--tone-*`/`--tint-*` where they are
categories; invent freely where they are not.
For: a shared file that tried to own the person card would be edited by three apps and right for
none.

## Several deployments of one app: a SKIN is tokens, and here is where the line is

One image deployed several times, each holding a different kind of thing (memes, paintings, recipes,
photographs). A family should be able to tell at a glance which archive they are in, and it must
still be **one app**.

**A skin redefines tokens from outside and never writes a rule.** No per-skin selector anywhere in
the app's own stylesheet.
For: that is the moment a skin stops being paint and becomes a fork, and it is not recoverable by
review because each fork is internally consistent.

**What a skin may move**, and the list is exactly this long:

| may differ | must not |
|---|---|
| the surface ramp and the accent | the control height — the tap floor |
| the **display typeface** (`--font-display`, falling back to `--font-ui`) | the spacing scale, the radii, the type steps |
| the **grid density** — the column counts offered, and the default | the nav grammar and where Back lives |
| the **media aspect policy** — crop, or the item's own shape | the card component itself |
| the app icon's subject | its style: two drawings on white, sketchy and brushy (`webapp.md` §3); the interaction model, flash timings, i18n keys |

The line is *everything a person's hands learn*. A cookbook and a gallery do not differ only in hue (a
painting is never cropped and a recipe is read rather than browsed), but which corner Back lives in
is not a matter of taste.

**Consume every new axis with a fallback** (`var(--font-display, var(--font-ui))`), so the default
skin declares nothing and `tokens.css` needs no new token. An override that restates the value it
overrides silently stops tracking the kit.

**A per-item fact that a skin may override must be a CUSTOM PROPERTY, not a declaration.** An inline
`aspect-ratio` beats every stylesheet rule at every specificity, so a cropping skin could only win
with `!important`. Writing the item's shape as `--nat-ratio` moves the whole contest inside `var()`:

```css
aspect-ratio: var(--card-media-ratio, var(--nat-ratio, auto));
```

The skin's value wins because the item's own shape is only the *fallback*. No specificity, no
`!important`, no source-order dependency. This is the general shape for "a fact the markup knows, a
policy the theme decides".

**Scope a cropping policy to the grid.** The screen that shows ONE item shows it whole, in every
skin; a crop that reaches it is the thing "tap to see it properly" promises not to do.

**A `<video>` cannot hug itself.** `width: auto` makes a card hug its picture, and an `<img>` knows
its width. A `<video>` without metadata measures as its **poster**, which is a thumbnail, and iOS
fetches no metadata before a tap, so a clip in a one-item view sits at 200px "until it's opened".
Give a video an explicit width from the stored shape, `min(100%, calc(<fit height> *
(var(--nat-ratio))))`, and test it with the clip's file blocked, which is the state a phone shows
before the tap.

**Verify by COMPARING the skins, in both themes.** Render each one and assert the shared parts still
measure the same (`hmedia tools/ui_check.py --skins`).
For: every skin passes alone (that is what a token override guarantees), so a per-skin check proves
nothing; the comparison finds a non-default skin under the documented contrast floor.

## An ink restated for one theme leaks into the other

The mirror image of "a colour defined only inside a media query". A skin that moves the ground far
enough changes what its own `--text*` measure against: `--text-faint` is 5.33:1 on white, which is
the floor, so **any** darkening of a light ramp puts it under. What `tokens.css` protects is a
measured ratio and not a hex, so restating the muted and faint inks is allowed **on one condition:
the ratio against that skin's own `--bg-raised` is measured and written next to the value.**

**And it must be restated in all three theme blocks, exactly like the ramp.** A skin file loads after
`tokens.css` and `:root[data-skin="x"]` is as specific as the kit's own dark rules, so a value written
only in the light block wins in dark mode too (`#525252`, 5.33:1 on a light ground, is **2.07:1** on
that skin's dark one, and nothing fails, because a contrast ratio is not a thing a stylesheet can be
wrong about out loud). The harness computes the ratio; a hex read back proves nothing.

## Rules, with the reason attached

- **16px minimum on every field.** `--text-md` is 16px at comfortable density; this is why compact
  density is desktop-only.
  For: Safari on iOS zooms the whole page when a focused input is under 16px.
- **44px tap targets** (`--control-h`) on anything touched.
- **8px between neighbouring targets**, side by side or stacked: a section button over its list, a
  tab rail, two lists in a row. Rows of one divided list and a segmented group count as one control.
  The render check asserts it on every screen, beside the 44px floor.
  For: a 44px button that touches the next one is still a mis-tap, and the floor check cannot see it.
- **Never white text on the accent** (3.2:1, fails). Use `--accent-ink` (6.3:1). As *text* on a
  background, use `--accent-text`, which is the one token that legitimately differs per theme.
- **Destructive controls carry the verb.** Write the word; never ship a bare red icon button.
  For: the house accent is a red-orange, so `--danger` is its neighbour on the wheel and colour alone
  cannot separate "primary" from "delete".
- **One primary per view.** Three primaries is none.
- **Labels and headings are sentence case, no letter-spacing.** Weight and colour carry the
  hierarchy; no small caps above a control or a column (the "eyebrow", as on `.field > label`, `th`,
  `.eg` and a board's column heading).
  For: they restate what the label already says and read as template decoration.
- **No menu text is smaller than the body text of its page.** A field label, a fold's title and a
  menu row are all `--text-md`; a fold and a row beside it are one scale and one weight.
  For: a 12px label above a 16px checkbox line, and a 20px fold under a 16px row, read as a
  hierarchy that is not there.
- **Categories are a border + tint, not a fill.**
  For: filled blocks fight the accent and a list of them reads as a paint chart.
- **`min-width: 0` on grid and flex children.**
  For: they default to `auto`, so one unbreakable string (a filename, a station name, a long
  surname) widens the column past the viewport and the phone scrolls sideways.
  `min-width` does not reach a block that is not a grid or flex item, such as a page's `h1`: a file
  name as the title still overflows. Keep such strings out of headings ("Receipt", the name as a fact
  below it), or give their container `overflow-wrap: anywhere`.
- **Tabular numerals** (`.num`) on any column of figures the eye scans down.
  For: digits jitter as values change.
- **Opt into `.app-frame`** if the app owns the viewport: `position: fixed` is what stops iOS
  rubber-banding, and page zoom must be off where the content pans and zooms itself, otherwise the
  top bar leaves the screen and the user is stranded. **A page that reads like a document must not
  sit in a bare `.app-frame`.**
  For: it is `overflow: hidden`, so nothing below the fold can be reached and there is no side
  gutter.
- **A document page lets the document scroll, with its bar `position: sticky`.** Make the frame
  static (`position: static; overflow: visible; min-height: 100dvh`) with a `max(var(--space-4),
  var(--safe-l|r))` inline padding. Do not make a fixed frame scroll itself (`overflow-y: auto`).
  For: iOS 26 lays its soft, theme-tinted scroll-edge effect over the top of the screen and dims the
  bar's first row whenever a fixed frame is what scrolls, and a fixed strip under the status bar does
  not stop it. Of the layouts tried on an iPhone, the document scrolling and an inner scroller under
  a fixed bar stay clear; the scrolling fixed frame, a taller strip and a fixed bar all dim. The
  document keeps tap-the-status-bar-to-top. Check with `elementFromPoint` at the bar after
  scrolling, in a fresh page (a view transition's overlay answers WebKit's hit test
  mid-navigation); the dimming itself shows only on a phone.
- **Flat hex for text, not `rgba()`.**
  For: translucent text over a tinted card shifts hue, and every category tint is a tinted card.
- **No webfonts.** See the table above.
- **When a surface changes tone, every control ON it changes with it.** Grep the app for `#fff`,
  `rgba(255,255,255,…)` and any `color:` set against the old chrome colour *before* declaring an
  adoption finished: those are the controls that were relying on it.
  For: swapping a dark slate top bar for a token surface and leaving the controls alone gives an
  invisible "Sign out", an invisible help button and a white-on-white search placeholder.

### Measured contrast (WCAG 2.1, computed not eyeballed)

| Pair | Light | Dark |
|---|---|---|
| `--text` on `--bg-raised` | 17.6:1 | 15.0:1 |
| `--text-muted` | 8.5:1 | 9.8:1 |
| `--text-faint` (the floor) | 5.3:1 | 7.1:1 |
| `--accent-text` on `--bg` | 5.5:1 | 6.5:1 |
| `--accent-ink` on `--accent` | 6.3:1 | 6.3:1 |
| white on `--accent` | **3.2:1 — banned** | **3.2:1 — banned** |

## Density

`data-density="compact"` shrinks the type and spacing steps for a mouse-driven desktop tool with
dense tables (kopusha). It changes no colours: **density and theme are independent axes.** Do not put
a phone app in compact: the 16px input rule is the reason.

## Theme switching

`:root` is the complete light palette; dark arrives from the system preference
(`prefers-color-scheme`). **Every app follows the OS, and nothing sets light or dark for the
household.**
For: a household theme applied by some apps and ignored by others (which follow the phone) makes the
apps disagree with each other on one screen.
Themes that differ per element come later, opt-in, as their own palette. The guarded dark block and an
explicit `data-theme="dark"` stay in `tokens.css` for an app's own toggle, which no app has.

**Light and dark only.** An app that still receives a retired palette name (`tron`) from an older HMC
writes nothing, so the page follows the system. A third palette comes back only on top of a finished
light/dark pair, with the rule that it restates every dark token.

## Adopting it

1. Copy `tokens.css` (and `primitives.css` if wanted) into the app.
2. Import it **first**, before any of the app's own CSS.
3. Add the path to `design/vendored.map`.
4. Replace the app's local `:root` block with the shared tokens; keep only the app-specific ones,
   defined *after* the import.
   **A token with the kit's NAME is not the kit's token until its MEANING is checked.** A local
   `--accent-text` that is white text *on* an accent fill is not the kit's, which is the accent *as*
   text on the page (`#c43417`); dropping the local block keeps every reference and paints dark
   vermilion on vermilion across the buttons, with no missing variable to warn anyone. Before
   deleting a local definition, read what the app puts it on (that one became `--accent-ink`).
5. Run `tools/design-check`.
6. **Render the signed-in application, not the login page.** An adoption looks perfect on the login
   screen and breaks somewhere behind it (a whole top bar invisible). Sign in, or build a harness
   from the app's own built CSS and its own class names, and photograph the chrome: bars, menus,
   floating buttons, empty states, an error well.
7. **Never run a bulk rename across the vendored file.** A sweep that renames the app's role names
   renames them inside `tokens.css` too, which is drift by definition (`design-check` catches it).

## Versioning and drift

Vendoring is a copy, and copies drift, so drift is made loud rather than prevented.
**`tools/design-check`** compares every registered copy against the canonical file and fails on a
difference; `--fix` pushes the canonical version back out. It also checks the one thing that is
invisible in review: the dark palette is written **twice** (plain CSS has no mixins: once under
`prefers-color-scheme`, once under `[data-theme="dark"]`), and a token added to only one of them
breaks solely for people who set the theme by hand, which is nobody testing it.

Bump the `v1` header in both files together when the tokens change, and say so in the commit, so an
app pulling the change sees it in its own diff.

## `hidden` loses to any rule of yours that sets `display`

**The browser's `[hidden] { display: none }` lives in the USER-AGENT stylesheet, and every author
rule beats every UA rule regardless of specificity.** So a component with its own `display` silently
ignores the attribute:

```css
.nav-btn { display: inline-flex; }   /* author  — wins */
[hidden]  { display: none; }         /* UA      — loses, always */
```

`el.hidden = true` then sets an attribute nothing acts on (nav buttons gated on a module list did
nothing at all: an art archive drew the meme editor's button).

The fix is one line, and it needs `!important` rather than a more specific selector, because it has
to win against components nobody has written yet:

```css
[hidden] { display: none !important; }
```

**Nothing else catches it.** The API reports the correct module list, the routes for absent modules
answer 404, and a unit test of the gating function asserts the attribute that is being ignored: every
one checks the *decision*, none checks the *pixels*, and the fault exists only there (a blank card
returning 200 and a canvas not being a picture are the same lesson).

**A control that is hidden conditionally is checked by rendering it.** `is_visible()`, not
`hasAttribute("hidden")`.

## A library's own stylesheet outranks yours by arriving later

**A map view that never renders:** `maplibre-gl.css` ships `.maplibregl-map{position:relative}`, the
class maplibre puts on *your* container when it initialises. That is specificity (0,1,0), the same as
the app's own `.mapbox{position:absolute;inset:0}`, and the library and its stylesheet are
**dynamically imported inside the effect**, so they land after the app bundle. At equal specificity
the later rule wins, `position` becomes `relative`, `inset:0` stops meaning anything, and the
container collapses to **0px** (wrapper 756px, map box 0px, every tile request answering 200).

The same shape in an app's own stylesheet: `.bar>label.btn` is (0,2,1) against `.bar>.u3` at (0,2,0),
so the base rule outranks the modifier written to beat it, and a document picker renders 83px tall in
a row of 44px buttons.

**When you style an element a library also styles, win on specificity rather than on order**:
`.mapwrap .mapbox` is (0,2,0) and outranks `.maplibregl-map` whenever it loads.
For: order is not yours to control once any import is dynamic, and it changes when a bundler decides
it should.

**Add the belt to the braces where the failure is invisible.** `.mapbox` also carries `width:100%;
height:100%`, so if a future version forces `position:relative` again the box still fills its parent
instead of vanishing. Worth it precisely where the symptom is "nothing is there": a collapsed
container throws no error, logs nothing, and looks identical to an empty dataset.

**The tell:** a container measuring 0 while its parent measures correctly, or a computed style that
disagrees with the stylesheet you wrote. Read the *computed* `position`/`display`, not your source.

**A small map under a strict CSP is one SVG, positioned by attributes.** `style-src 'self'` refuses
every `style=` attribute, so a tile grid laid out with inline `left`/`top`, or a library that writes
them, renders as a pile in the corner. SVG geometry is attributes, not style: put each tile in as
`<image href x y width height>` at its world-pixel place, centre the `viewBox` on the point and set
`preserveAspectRatio="xMidYMid slice"`, and the point stays in the middle of a box of any width with
no script. Fetch tiles through the app (`/tiles/z/x/y.png`, cached on disk) so the browser asks no
third party and `img-src 'self'` holds.

**Every interactive map pans and zooms with the hand; the page keeps its wheel.** Pinch zooms around
the fingers, one finger drags, `ctrlKey || metaKey` wheel zooms around the cursor (a trackpad pinch
sends exactly that), and `+`/`-` plus a recentre button do the same by keyboard. **A plain wheel is
never taken**: a map in the middle of a page that eats the wheel traps the scroll. `touch-action:
none` on the map box only, so a finger beside it still scrolls the page. **A tap and a drag end in
the same click**: count a move over ~6 px or a second pointer as a gesture and swallow that click, or
every pan moves a pin or opens a place. Move the `viewBox` during the gesture; a tiled map redraws at
the nearest tile zoom when it ends, so tiles are sharp and the view's centre is kept.
`setPointerCapture` throws for a pointer already gone (and for synthetic ones in a test): wrap it.
**Capture only once the gesture starts, when the map has tappable pins**: captured from the press,
every click retargets to the map element and no pin's own handler ever runs. A map that handles the
tap itself from coordinates (pin-the-house) may capture at once. Test it with synthetic two-pointer
`PointerEvent`s and a `WheelEvent` with `ctrlKey`, in both engines.

**Nothing above a drag may change height when the drag starts.** A launcher that shows its "Done" bar
above the grid on entering rearrange moves every tile 76 px down under the finger that just picked
one up, and each drop lands one row off. Put a bar that appears with the gesture below what is
dragged, or overlay it. A long press on a link tile needs `-webkit-touch-callout: none` and
`user-select: none` (iOS offers the link preview otherwise), `preventDefault` on `touchmove` once the
hold has fired (registered `passive: false`, or the page scrolls with the tile), `dragstart`
prevented (the browser's own link drag), and the click after the hold swallowed. Check a hold with
CDP `Input.dispatchTouchEvent`, not the mouse alone.
**Time the hold with touch events, not pointer events.** iOS cancels the pointer (`pointercancel`) at
about the moment its own long-press gestures start, so a hold timed on `pointerdown`/`pointerup`
works in a desktop browser and never fires on the phone. `touchstart`, `touchmove`, `touchend` go on
to the end. **Swallow only the click within ~500 ms of the hold**: iOS sends no click after a long
press, so a flag waiting for "the next click" stays set and eats the tap on the menu item the hold
just opened.

## Never write down the height of your own chrome

A sticky header, a tab strip, a toolbar: whatever you position **against** one of them, take the
number from `getBoundingClientRect()`, not from the stylesheet.
For: chrome heights are not constants; a header wraps when its nav no longer fits, and the width at
which that happens is not one you will think of (a toast at `top: calc(var(--space-4) + 56px)`, the
header's desktop height, is painted behind a 243px header on a 390px phone and reported as the
feature doing nothing; it also had `z-index: 60` against the header's `100`).

Measure the thing you are avoiding, at the moment you need the number, and **re-measure on
`resize`**: the header re-wraps on rotation, and a value taken once is the same bug in slow motion. A
sticky header sits at `top: 0`, so its rect's `bottom` *is* the offset. And stack above it: something
visible only where it does not overlap is not something you can rely on.

**Sticky bars stack: each one's `top` is the sum of the ones above it, and its `z-index` is above the
ones that scroll under it.** A select bar (Cancel, Delete) and day headers both `sticky; top: 0;
z-index: 3` slide the bar behind the app header while scrolling, and the next day's date, later in
the DOM at the same layer, paints over Delete. Chain them: bar at `top: var(--header-h)` and
`z-index` one above the day heads; day heads at `calc(var(--header-h) + var(--selectbar-h))` while
the bar shows, both heights measured by the same function on toggle, on resize and whenever the bar's
content changes (it wraps on a phone). Check with `elementFromPoint` at each button's centre after
scrolling, in Chromium and WebKit.

**A `position: fixed` element shrink-wraps its content**, so give it a width or it renders as a
narrow column of words rather than a bar (195px wide and 146px tall).

This is `webapp.md` §7b's method applied to layout: the numbers are on the device, not in the file.

## A media query that fixes a property is a control that lies

The two traps below are one selector beating another. This one is a selector beating a *person*: **a
`@media` block re-specifies the property a control was built to change**, at the same specificity and
later in the file, so the button does nothing, at exactly the width where it matters most.

A size control (one or two items across on a phone, three or six on a desktop,
`grid-template-columns: repeat(var(--cols), minmax(0, 1fr))` with `--cols` from a stored preference)
does nothing on a phone when `@media (max-width: 768px)` further down still carries
`.meme-grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }` from before the control
existed.

**What changes with the width is the DEFAULT, not the control.** Pick the default in code
(`matchMedia('(min-width: 700px)') ? [3, 6] : [1, 2]`) and let CSS read the chosen value. A media
query may not set a property that a control writes, or the two disagree and the stylesheet wins
silently.

**The tell:** a control that works at one width and not another, where nothing about the control is
width-dependent. Grep the stylesheet for the property, not for the selector: the offending rule
usually names a class you were not thinking about.

**And `minmax(0, 1fr)`, never `1fr`.**
For: a grid item's default `min-width: auto` is its content, so a wide image refuses to shrink and the
row overflows the page sideways instead of the picture getting smaller.

## Your own stylesheet outranks itself, by source order

`## A library's own stylesheet outranks yours by arriving later` is the same rule with somebody else's
file in it. It happens *inside* one stylesheet too, and that version is harder to see because both
selectors are yours and both look deliberate.

`.btn-icon { padding: 0; width: 44px }` at line 340 and `.btn { padding: 0 var(--space-5) }` at line
543 are one class each, (0,1,0), so the later one wins the property, and **the modifier written to
remove the padding loses to the base rule it was written to override**. A 44px-wide button then
carries 48px of padding, its content box clamps to zero, and the inline `<svg>` inside it renders at
**zero width** ("the button is empty").

**A modifier must outrank its base by specificity, never by position.** `.btn.btn-icon`, not
`.btn-icon`.
For: a rule that is correct because of where it sits in the file is one the next edit breaks, and the
next edit is usually somebody appending a section at the bottom.

The tell, when hunting one: the element has the right box and the wrong contents (44px in both
directions with nothing in it).

## Two actions in two forms are one row, not two blocks

**A `<form>` is a block with no margin**, so actions that each need their own form (Apply and Discard
post to different routes) stack flush, 0 px apart, at every width: on a phone, two touching tap
targets. Put such forms in one flex row with `gap` and `flex-wrap: wrap` (`.hmc-actions` in HMC), and
give a following form its own top margin. Check it by measuring every pair of buttons on the page, not
by eye: a filled button over an outlined one reads as spaced when it is not.

**16px between a button and what stands above it** (a field, a card, a list, a line of text), 8px
between two buttons. A bare label, textarea or table ends with no margin of its own, so the button
brings the 16px. For: a button on the edge of the card above reads as part of it.

## A glyph is never shrunk by its container

Every button in these apps is a flex container. A flex item's default `min-width: auto` protects
*text* (it overflows visibly) and does not protect an `<svg>`, which is compressed to whatever is
left. So a container one pixel too narrow paints **nothing at all**, silently, while the same
container with a text glyph in it looks merely cramped.

`flex: 0 0 auto` on the glyph. It costs a line and converts a whole class of invisible failure into a
visible overflow.

## A generic class that acquires a layout takes every other user with it

The specificity trap above is one selector beating another. This one is worse, because every selector
involved is correct: **a class named for what something IS gets rules that only make sense for one of
the places it is used.**

`.bar` is a row of buttons used in five places. Two of them (a page's icon rows) become a grid: every
control a whole number of 44px tap-target cells, `padding:0`, `width` computed from a cell count.
Written against `.bar`, that lands on the new-item dialog, the AI dialog, the archive confirmation and
the photo viewer as well, so every button carrying a **word** becomes a 44px square with the word
wrapped inside it. It does NOT overflow, it grows downward, so nothing is clipped and no scrollbar
appears. It just looks wrong.

**When a shared class becomes a layout, the layout takes a new name and opts in**: `.bar.cells`, not
`.bar`. The generic name keeps its generic meaning, and a page that wants the grid says so.

**The tell is a report that names the wrong subject.** The reporter describes the two dialogs where
they met it; the cause is in neither, and the same defect sits unreported in a third dialog, a photo
viewer and a gallery button nobody looked at that week. When a visual bug appears in places that have
nothing to do with each other, look for the class they share rather than for what those screens have
in common.

**And read the asymmetry.** If only *Cancel* is square in a dialog, its confirm button is wrapped in a
`<form>`, so the form, not the button, is the row's direct child. A rule that hits some siblings and
not others is a `>` selector meeting markup that differs by one wrapper, the fastest route to the
offending selector.

### A descendant selector on `input` takes the checkbox too

The same trap one level down, and it hides because the rule is old and correct for what it was
written for. `.form-group input { width:100%; padding; border }` styles the text fields; the first
checkbox anybody puts in a `.form-group` gets them too and draws as a **full-width framed bar with
the tick in its middle**. The label beside it falls onto the next line as well, because `.form-group
label` is a block and outranks a one-class `.choice { display:flex }`. The page works, it only looks
broken, so it is found by rendering at 390px and not by any check.

**A rule on bare `input` inside a container names its types**
(`input:not([type=checkbox]):not([type=radio])`), or every page that adds a checkbox writes the reset.
Where the old rule stays, the reset goes on the choice row and must out-rank both: `.form-group
.choice` for the label, `.choice input[type=checkbox]` for the box (`width:auto`, `padding:0`,
`flex:none`).

### A primitives `select` in a row takes the whole row

`primitives.css` gives every text input, `select` and `textarea` `width:100%`, which is right in a
form field and wrong the moment one sits in a flex row beside another control: `width:100%` is the
item's flex basis, so the select claims the entire row and the input beside it (`flex:1; min-width:0`)
shrinks to **zero** (a search popup's field showing no visible symbols; a 390px desktop render does
not show it because the select's label is shorter in English).

**A control that shares a row gives back the width the primitive took**, on the control, not the row:
`flex: 0 0 auto; width: auto` on the select, `flex:1; min-width:0` on the field that should stretch.
Check it at 320px with the longest translation.

## A native control's width belongs to the browser, and it will not shrink for you

`<input type="file">` renders "Choose file / no file selected" from the engine's own resources, and the
intrinsic width that produces is **353px in both Chromium and WebKit**, inside a fold body that is
**308px** on a 390px phone, so it sticks out past the border on the right.

Two rules, and both are needed because the same control appears in two layouts:

```css
input[type="file"] { max-width: 100%; min-width: 0; }
```

- As a **flex item** (a row of controls), the default `min-width: auto` forbids shrinking below the
  intrinsic width. `min-width: 0` is what bites there (the fourth time that line has been the fix in
  this house).
- Its own button is **centred in the control**: give `::file-selector-button` a height a few pixels
  under the control's and the control a `line-height` to match. For: the engine sets it on the text's
  baseline, so it sits low in a 44px field.
- As a **block child** (a form field), it cannot shrink at all but it can be capped, and
  `max-width: 100%` is what bites there.

**Keep the bare-element rule LESS specific than any rule that hides one.** A visually-hidden file
input behind a label is `(0,2,1)`; this is `(0,1,1)`, so it loses on specificity rather than on
sitting earlier in the file.

**Nothing on the page has to be wrong for this to be invisible:** the page does not scroll sideways,
so an overflow harness stays green. See `blocks/testing.md`, *a page-level overflow check is blind to
a control-level overflow*.

## A button's height is not a label's height: pad it for two lines

`min-height: 44px` makes a one-line button look right with `padding: 0 16px` and `line-height: 1`, and
that combination hides the bug until a label wraps: "Generate passphrase" breaks onto two lines whose
ascenders and descenders sit **on** the top and bottom border at 390px. `primitives.css` pads buttons
`var(--space-2)` vertically with `line-height: 1.25`; a one-line button is still exactly
`--control-h`. **An app that sets its own button padding owes the same two-line check** at the
narrowest width.
For: a short English label is a long Russian one.

## Behaviour, not looks

This file stops at colour, type and spacing. How the app behaves as an installed iPhone app (the
`HM<App>` name, the head block, offline tiers, the service-worker rules, the connection light, and the
Back-button/no-navigation rules that keep a chromeless window escapable) is **`webapp.md`**, next to
this one.

## Found a new trap?

If a second app could hit it, it belongs in the "Rules" section above rather than in the app you
found it in, with the reason attached.
For: without the reason someone deletes it later for looking arbitrary.
Land it here in its own PR, in the same sitting as the fix that found it, next to the rule it
qualifies. Routing table: `../guardrails.md` §11.
