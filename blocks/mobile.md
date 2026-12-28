# The mobile ladder: view → PWA → offline → (native, later)

Four rungs. Climb only as far as the app actually needs — **but never build a rung in a way that
blocks the next one.** That is the whole point of this file.

## Rung 1 — the mobile view

Design at **390px first**, then let it grow, not a breakpoint bolted on afterwards.
For: a table authored wide and squeezed onto a phone stacks the name field, the count and the verb
on top of each other with buttons wrapping mid-word.

- 44px targets, 16px fields (`../design/style.md`), safe-area insets on every edge
- Stacked blocks instead of tables below ~600px
- **No hover-only affordance.** If it only appears on hover it does not exist on a phone
- `min-width: 0` on flex/grid children, or one long string scrolls the page sideways
- The first screen must be usable one-handed, on the move, in sunlight

*Blocks the next rung if:* layout depends on the browser chrome being present (an address bar you
can type into, a browser Back button you can press).

## Rung 2 — the PWA

Everything in `../design/webapp.md`: the `HM<App>` name, the head block, hashed icons, the service
worker, the connection light, and a real `href` Back on every sub-page, because **installed, there
is no browser chrome at all**.

*Blocks the next rung if:* the only way to do something is a server-rendered form post. A native
client cannot use that.

## Rung 3 — offline, where it is warranted

Four tiers in `../design/webapp.md` §4: cached shell (always), explicit save-for-offline (where
content is portable), a carried artifact (where being offline *is* the use case), and the carried
copy (full automatic sync with offline writes, `sync.md`). Never cache personal data by URL.

*Blocks the next rung if:* offline state lives only in Cache Storage and the app has no notion of
"what this device has". A native app cannot read your service worker's cache.

### A carried map needs its geographic context too

Carried coordinates and pin labels do not carry a system map's basemap. A cold, unvisited region
stays geographically readable without tiles retained by an operating-system cache. Bundle or
durably carry the needed map geometry with known provenance and render it locally. A country-outline
map can be a truthful local surface while optional street detail explicitly requires a connection;
do not imply that country geometry includes roads.

Read every page of a complete local snapshot when drawing its map. A cap that protects remote
pagination must not silently hide authorized carried records. Preserve native pan/zoom, pin and
cluster routes, inline geographic previews and an accessible close control. Qualify an unvisited
cold region and a pin beyond the former remote cap, cluster membership, detail Back and actual
camera motion. Independent rendered pixels must reject an empty or water-only canvas. Record
physical airplane-mode and gesture acceptance separately from Simulator evidence.

## Rung 4 — native, and its first job is upload

The web interface and its PWA are the primary client, permanently. Native is not a migration and not
a port: it is an addition for the one thing the web cannot do on iOS, **receiving a file from the
share sheet**.

Two paths are rejected, and the reasons generalise:

- **A Shortcut** wired to the share sheet can POST to an upload endpoint with no App Store account.
  Rejected: **it needs per-device setup by the user.** A path that must be configured before it
  works does not get used, however cheap it was to build.
- **A chat bot as the ingest path** works with no setup, but it is **auxiliary, not the strategy**:
  it routes the household's documents through a third party, a bounded exception rather than the
  destination. Keep it, do not build on it.

So the order is: **make the web upload as good as the platform allows → then a native upload
client**; the second starts only when the first has stopped improving.

**Under HMC the native client talks to HMC, not to apps** (`governance.md`,
`hmobile/REQUIREMENTS.md`): managed apps are reached only through it, including auto upload and
cross-app workflows. The same SDK can address an app's own base with a device token, which is a test
or a local run (`tools/mock-hmc`); a real app is reached through HMC.

### First, exhaust the web path

- `<input type="file" multiple>` with a `<label>` styled as a button gives iOS the Photos / Files /
  Scan sheet — the native picker, inside the web app, with no install
- One request per file, **progress per file**; a single percentage for a batch hides which file is
  stuck
- Tell the user immediately when a file is **already here** (content hash), before the upload
- State size limits in the UI rather than failing at the end

### What must be true so the native client is a small job

These cost nothing today and turn "we should do an app" from a rewrite into a week:

- **Bearer-token auth, not cookies alone**: an endpoint that issues a per-device token, tokens
  listed and revocable per device, and the **same authorisation module** deciding both
  (`accounts.md`). For: cookie-only auth is the most common blocker of a native client, and a share
  extension runs *outside* the app process, so the token must be readable from shared storage
  without a second login.
- **Upload is a real API endpoint**: multipart in, content-hash dedupe, explicit size limit, and the
  created record back in the response. The share extension calls exactly this; so does the web UI.
- **API-first for anything a second client needs.** The web client is one client, not *the* client.
- **No business rule in the frontend**; invariants live in the model (`architecture.md`). For: the
  second client reimplements them and they diverge.
- **Stable, meaningful URLs per entity** (`/trip/12/item/44`) become universal links for free.
- **Notifications produced server-side and channel-agnostic.** For: a native app adds APNs later; a
  producer that only knows how to send a Telegram message is a rewrite.
- **Strings stay in data files** (`i18n.md`) so the native client reuses the translations.
- **Version the API** the moment a second client exists.

### Keep the native surface small

Settings and administration are web pages in the phone app too: `settings.md`, "A phone app opens
these pages".

A carried native client waits for its verified account's launcher before consuming a sync throttle
or recording a sync attempt. Ignore work requests while their required metadata is absent, and
qualify initial automatic sync of unopened apps before disconnecting. A launcher tile is not
completion.
For: session activation and Home loading are asynchronous; an early empty walk can finish before the
launcher arrives, then suppress the first real walk, leaving apps visible online without data.

A reader allocated before capability discovery must not intercept online writes when the validated
public app declaration omits `sync`. Detach that unused reader and use the normal authenticated
remote routes. Do not reinterpret a failed, refused or locked cached-metadata read as absence of the
capability: those states remain fail-closed. Online-only test fixtures also omit inherited sync
routes they do not serve and list their actual view entities. Qualify the exact remote
refusal/retry writes as well as retained supported-offline/account protections.
For: an inconsistent fixture hides that a valid no-sync declaration still sends Save into an
unavailable local cache, so no request reaches the server's deliberate refusal.

A refresh caller's UI lifetime is not the network's health. SwiftUI can cancel its `refreshable` or
scene task while a healthy read is completing. Coalesce refresh triggers onto an owned,
account-scoped read and let callers await it; reject cancelled/retired results instead of publishing
an offline failure. Keep the refresh modifier on the scroll view that owns the gesture, clear an
earlier failure on authoritative success, and keep usable cached tiles enabled during reads. Qualify
repeated pulls, held-read foreground return, explicit progress and failure/recovery without
relaunch, with independent request capture. This does not authorize retries of arbitrary writes or
relaxed read deadlines. Record cancellation separately in private diagnostics.
For: otherwise an ordinary pull shows a false offline warning against a healthy server.

A launcher read and each carried app walk have different outcomes. A successful launcher or second
app cannot erase the first app's failure. Attribute the failed copy, keep it usable, and offer retry
where the failure is shown; an explicit Home refresh bypasses a background sync throttle or retains
one follow-up if work is already active. Qualify failed metadata, another app succeeding, then
button and pull recovery without restarting, with independent per-app reads. Read failures must not
imply an uncertain write; retain that warning and durable replay rules for actual outbox writes.
Cancelled or retired work must not publish a fresh failure.
For: an unlabelled timeout on a green Home screen otherwise recovers only after relaunch.

The first build is an **upload client**, not the app: sign in, receive from the share sheet, pick
from Photos/Files, upload with per-file progress, confirm what was filed. Everything else stays
web; a thin shell around the PWA is a legitimate first version, because the share extension is the
part that cannot be done any other way.

Grow it only when a second named limit bites: **background upload** of a large scan, **real push**,
or **Files provider**. "It would feel nicer" is not on that list; an App Store account, review
cycles and a second codebase are the price.

### Preserve import provenance before deduplication

When a selected source grants an ingest hint (for example Photos' Favorites smart album), merge that
membership across overlapping sources before the upload-index or queue-known filter. Identify a
smart album by platform identity, not its translated title. Keep provenance outside a bounded
delivery ledger so pruning, adoption of already-held sources, retry and restart do not erase it.
Remembering provenance is not a reason to mutate an already-held item's current flag.

Hinted automatic imports use the staged flow in `contract/spec.md` §4: persist the staging response,
copy HMC's `automatic` destinations, attach only an advertised hint, and preserve every other
destination and existing nonempty hint. Never infer a fallback from offered apps or empty workflow
preselection. Persist the stage/send boundary and use durable background tasks for both phases; a
transient send retry does not re-upload the file. An expired or consumed spool may require
restaging, which preserves provenance and the server's duplicate semantics. Do not follow a
duplicate response with a forced favourite PATCH.
For: it would undo a person's later un-favourite.

### SwiftUI: keep primary navigation outside an intrinsically sized loading view

A canvas that replaces a full-screen scroll view with only `ProgressView` collapses to the spinner's
intrinsic size, and a navigation row attached through `safeAreaInset` jumps towards the screen
centre until content arrives. Keep the primary row in a stable top-aligned container and give the
canvas a full-width, full-height viewport in loading, success, empty and error states. A spinner's
own size must not size the app frame. When promoting layouts into primary tabs, remove the competing
entity/layout row while preserving supporting destinations and selected filters. Verify delayed and
failed reads by measuring the same row before and after loading, including the largest text
setting.

### Swift: clean a header value by unicode scalar, not by Character

Swift's `Character` is a grapheme cluster, and `"\r\n"` is **one** Character. A filter written as
`s.map { "\"\r\n".contains($0) ? "_" : $0 }` therefore matches only the pair: a bare `"\r"` or
`"\n"` in a filename passes into a multipart part header (or any HTTP header) and can end it early.
Filter `s.unicodeScalars` instead, and replace every control scalar
(`properties.generalCategory == .control`), `"` and `\`. Test with `"a\"b\r\n\n.jpg"`.

### Swift: no typed throws inside a task group's child task; run the tests once under -O

A child task written as `g.addTask { do throws(E) { try await f(id) } catch { ... } }`, where `f`
is an `async throws(E)` closure, aborts in an optimised build with `Pure virtual function
called!` (`__cxa_pure_virtual` under `swift::AsyncTask::completeFuture` in the crash log). The
debug build and its tests pass, so it surfaces only on a phone running Release. Call a plain
function from the child that returns a `Result` instead, and run the package's tests once with
`swift test -Xswiftc -O` before a phone build.

### Xcode Device Hub: verify two-finger delivery before diagnosing a pinch

Xcode's Device Hub is not the earlier Simulator app. Apple's
[Xcode release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-27-release-notes)
list two-finger touch delivery to both simulators and devices as unsupported (169537162): Option-drag
scrolls with one finger and produces no pinch recognizer callbacks, even with native input posting
authorized. That cannot establish that an app revision broke pinching. Check the installed toolchain
and prove that the input method sends two touches before bisecting app revisions. Use a suitable
test runner or a toolchain that supports the required gesture; a phone check stays with the
operator. If the acceptance spec mandates Option-drag on an unsupported toolchain, report the
mismatch before replacing its input method.

### SwiftUI: a pinch must not start on a tappable child

- A SwiftUI drawing hosted in a `UIScrollView` for pan and zoom: a `Button` or `contextMenu` on a
  card takes the touch, and a pinch whose fingers land on cards neither zooms nor pans. Make the
  drawing `allowsHitTesting(false)` and put a single tap (`require(toFail:)` the double tap) and a
  long press on the scroll view, hit-testing the point (`location(in: hostedView)`, already in
  drawing coordinates) against the layout. Keep VoiceOver with `accessibilityAction` on each card.
- A grid of tappable tiles with a `MagnifyGesture` as `simultaneousGesture`: the pinch steps the
  grid and the tile under the fingers opens too. Attach it with `highPriorityGesture`: one finger
  never makes a magnification, so a tap still reaches the tile and a drag still scrolls.
- Clipping a thumbnail's pixels does not constrain an oversized image overlay's interaction or
  accessibility bounds. Give the tile label and Button an explicit rectangular
  `contentShape([.interaction, .accessibility], Rectangle())` where supported. Unconstrained
  accessibility frames select a different nominal picture and report large anchor errors; confirm
  the app and independent view measurement refer to the same held picture before diagnosing the
  maths.
- A grid pinch that steps the column count at a fixed threshold (1.25 / 0.8) jumps: the tiles snap
  to a new size and the tile under the fingers scrolls away. Changing the count WHILE the fingers
  move is no better on a real archive: every step lays the whole grid out again, tiles are remade
  and decode their thumbnails on the main thread, and `scrollTo` with the pinch point as anchor only
  roughly keeps the tile under the fingers; on a gallery of a thousand photos it stutters and
  drifts. What holds: while the fingers move only `scaleEffect` about the pinch's start point (then
  `clipped`), so nothing is laid out and the picture under them stays there; on release take the
  count nearest `columns / scale` (a deliberate pinch moves at least one step) and, in one
  `withAnimation`, set it, return the scale to 1 and `scrollTo` the held tile with the anchor that
  puts it under the finger: `scrollTo` lines up the tile's point `a` with the viewport's point `a`,
  so a tile `t` high whose top belongs at `y` needs `a = y / (H - t)`. Tile frames come from
  `onGeometryChange` into a plain class, not state (they change every scroll frame). A tile made
  again must draw a cached picture on its first frame (seed its `@State` in `init`), and thumbnails
  are decoded off the main thread, or the grid flashes and stutters anyway.

### Flexible popover rows need a readable proposed width

A SwiftUI popover containing rows with `frame(maxWidth: .infinity)` has no useful ideal width from
those rows. It can collapse to a narrow anchor-sized column and clip most of the content at
accessibility text sizes. Give the popover a phone-safe readable width proposal and allow vertical
text wrapping; making rows vertically fixed alone does not repair the missing width. Preserve the
native anchored presentation. Verify all rows and actions fit and remain reachable at the largest
supported text size, and distinguish subpixel frame rounding from an actually undersized touch
target.

`ViewThatFits` can accept a horizontal label row by compressing its names into letter-width
columns. Measure complete labels in the horizontal candidate and use explicit vertical controls at
accessibility sizes. Let a grid's card width grow with text rather than truncating names and counts
beneath its pictures. Verify rendered words as well as separate button geometry: an accessibility
label can remain complete while the painted name is clipped, and a probe that rejects the compressed
chip-row geometry catches what an edit/navigation story passes.

### A gallery's metadata must not wait behind its pictures

For a metadata-first archive, publish each declared page immediately and continue building the
structure independently of thumbnail downloads. Preserve server order and opaque cursor semantics;
detect repeated cursors, keep partial usable content on failure, and discard responses from obsolete
query/filter generations. A client with only cursor pagination cannot invent the total count or
arbitrary-index seek.

Metadata-first does not mean archive-wide eager paging. Bound speculative metadata to a window ahead
of measured visible tiles, then resume as the reader advances. Offscreen lazy construction must not
move that window. Keep explicit full synchronization separate: its complete dataset belongs in a
durable store, not in the gallery's live layout array. Verify a large invented archive stays bounded
while stationary, resumes after scrolling and leaves controls responsive; retain the
metadata-before-images check with the bounded window as its completion condition.
For: a large archive can answer each page quickly while repeated appends and layout work freeze the
native main actor.

Lazy UI creation is not viewport visibility. Gate high-quality reads by measured tile intersection
and cancel when the tile leaves; otherwise a fast scroll queues the pictures the reader passed and
loads the current one last. Bound/coalesce image work, reserve capacity for visible resources, and
let speculative thumbnails use spare capacity. One consumer leaving must not cancel another reader of
the same resource. Keep a cancelling transport's slot until it actually finishes, including an
uncooperative transport; removing it early breaks the concurrency bound. New readers during
cancellation need a fresh read.

Verify with delayed invented images while metadata completes, distant viewport changes, coalesced
readers, cancellation races, retry and stale queries. Assert actual request order and concurrency,
not only the presence of placeholders. A decoded memory cache is not a durable offline store;
offline synchronization has its own completeness/ownership rules.

After a lazy reflow, an outgoing cell can still report the held identifier while its replacement is
mounting. Require the new layout's dimensions before settling against that frame. A missing held
tile is failed anchoring evidence; missing geometry must never be treated as zero drift. Fresh tile
dimensions also do not prove that a scroll proxy request has taken effect. Reissue absolute
placement against the new layout before refining it, and accumulate residual corrections only after
the measured position changes. For: in a dense fast-scroll reflow, unchanged frames drive repeated
corrections past the native top and leave the held point below the fingers. Bound retries and
independently prove the native boundary before accepting residual drift; an unchanged frame alone is
not that proof.

A filled grid's overall horizontal bounds do not prove its leading row is filled. Phase spacer cells
used to keep a held picture near the centroid leave empty first-row slots after a denser pinch
reflow. Restore ordinary item alignment when that row becomes visible during settling, then measure
and refine the replacement layout. Independently count the visible leading row at the native top
boundary; other complete rows can conceal its holes in a bounding-box check.

### Native hold-to-select must preserve the scroll view's ordinary pan

In a time grid, a hold followed by a drag selects a time, while an ordinary drag scrolls. Do not
assume a sequenced SwiftUI long press and zero-distance drag on the content can coexist with its
parent scroll view: the grid moves upward but the reverse pan stays stationary, and a simultaneous
attachment fails ordinary pans too.

For this hold-to-select interaction, observe a native long press on the existing scroll view, track
the point in content coordinates, and pause the pan only once the hold is recognized. Restore its
previous state on release, cancellation and removal. Ordinary pans and event taps keep their native
recognizers. This does not replace the separate pinch/tap arbitration rules above.

Acceptance measures movement in both directions from empty content and a tappable child, then
repeats after cancelling selection. It also checks that taps still open the child, a held point
prefills the expected value, and cancellation sends no saving request. For: a successful pan in one
direction alone does not catch this failure.

An interactive custom renderer also owns its empty presentation. A calendar with no occurrences
still has a useful time grid and hold-to-create targets; do not cover it with the generic list's
empty placeholder. Verify both a populated source and a genuinely empty API response, rather than
only a blank area inside a populated grid.

### SwiftUI: a `List` reports its scroll offset but not its scroll phase

`onScrollPhaseChange` on a `List` reports only the first `idle` while `onScrollGeometryChange`
follows every frame, so "pulled past the top and let go" never sees the letting go. A pull-down-to-
close (a detail back to its gallery) acts during the pull instead: past ~100 pt of overscroll, and
only when the list had been at rest at the top for a moment before, since a fling up the page
bounces past the top too. A pull to refresh on the same list would fire on the same pull: drop one
of them.

### Declared reference filters must survive multi-valued fields

A declared field filter can name a reference whose value is a list. The selected target is still
sent as the ordinary filter key and item id; the server tests membership. Do not reuse a
primitive-array exclusion to discard these declared reference filters.
For: a discarded key silently broadens the request and can make a person's photo page show the whole
library while its title still names that person.

Keep unsupported primitive-array filters excluded. Qualify the difference with captured public SDK
requests and a native scoped gallery containing a photograph outside the selected person's
membership. Merely decoding the array or showing a People tab does not establish that navigation
narrows its data.

### A decoder built on mock-hmc is checked against the real HMC's answer

`tools/mock-hmc` is the reference for what the spec says, not for every shape a deployed HMC or app
sends where the spec is silent. Before a native screen ships, fetch the real answer once (the test
account, or the source of the handler) and decode it in a test. Decode lists one element at a time,
so one odd entry drops itself and not the screen.
For: the mock hides breaks every real install hits (apps list `list` first where the mock puts
`gallery` first; HMC sends a catalogue entry's `cannot` as a list where the mock sends a string, so
a `String` decoder empties the whole Apps screen).

### Android household language needs bundled translations

A native app can select the signed-in household's language independently of the device. Scope that
locale to the native content's Resources, Context and Compose configuration; do not change the
person's device language. Disable app-bundle language splitting
(`bundle.language.enableSplit = false`) when this selection can change at runtime.
For: otherwise an installed bundle may contain only the device language, and the household selection
has no resources to load (Android lint's AppBundleLocaleChanges flags it). Verify a household
language that differs from the emulator, including English fallback for untranslated declarations
and native form controls.

### Android content matching reads unredacted original bytes

A backup/upload client hashes the bytes it will send. Scoped MediaStore access can redact GPS
metadata, and compatibility reads can transcode media; either changes the hash and defeats a server
content claim after reinstall. Ask for runtime `ACCESS_MEDIA_LOCATION` consent with an explanation
before reading MediaStore originals, use `MediaStore.setRequireOriginal`, and request
`EXTRA_ACCEPT_ORIGINAL_MEDIA_FORMAT` through `openTypedAssetFileDescriptor`. If original access is
denied or revoked, pause photo sync with an actionable explanation rather than send a changed copy.
Ordinary document providers can only promise the bytes they supply.

These guarantees apply to MediaStore library URIs. Android photo-picker URIs refuse
`requireOriginal` even with metadata permission; use the Storage Access Framework for manual
original-photo selection. Do not silently accept a redacted picker representation as the library
original. A shared picker URI must explain the limitation and offer original-file selection.
MediaProvider document URIs can also redact GPS until metadata access is granted. Request
visual-read, selected-visual and metadata permissions together, following Android's combined
consent flow (an isolated metadata request is refused on the emulator). Keep limited access
available. Permission to read originals never enables automatic sync: retain the person's explicit
purpose through activity recreation, and enable sync only from that action. Explain embedded
locations before the grant. Validate the chosen JPEG's hash through the real document-picker UI
while automatic sync remains off.
Android documents the [combined request](https://developer.android.com/about/versions/14/changes/partial-photo-video-access);
the picker distinction is explicit in its
[MediaProvider picker resolver](https://android.googlesource.com/platform/packages/providers/MediaProvider/+/refs/heads/main/src/com/android/providers/media/PickerUriResolver.java).

Include the opaque `MediaStore.getVersion(context, volume)` in cached provenance along with per-file
generation: a rebuilt database can reuse identifiers. Validate this with an invented JPEG containing
GPS metadata, an actual uninstall/reinstall, server index claims and zero byte transfers. Revoking
metadata permission while sync is enabled must not upload a redacted replacement. An EXIF-free PNG
alone cannot catch this failure.

References: Android's [shared media guidance](https://developer.android.com/training/data-storage/shared/media)
and [MediaStore API](https://developer.android.com/reference/android/provider/MediaStore).

### Live Photos are paired resources, not one image

PhotoKit advertises a Live Photo bundle. An activation rule accepting only images and PDFs rejects a
real native provider. Test the installed rule with the framework's actual readable type
identifiers, not an assumed image subtype. Load the PHLivePhoto through the native object reader;
object-backed NSSecureCoding providers may instead need the public item reader even when
`canLoadObject` returned true. Do not invent a private bundle encoding to make a fixture appear to
decode.

Export the provided photo and paired-video resources with PHAssetResourceManager and keep both
byte-identical. Validate their matching content identifiers before handing either off; never repair
a server conversion problem by rewriting the source. An advertised Live Photo that cannot be read is
an error, not permission to silently fall back to a still image.

Stage durable copies before the extension deletes its temporary files. If handoff fails after one
part, report the partial count and require re-sharing the pair; an absent second queue entry cannot
be retried from Uploads. Report handoff separately from server pairing/delivery. Native checks use
invented matching resources, a real NSItemProvider, pair reconstruction and video readability. Hold
the transport until temporary source copies are deleted, then check wire hashes and receipts
independently. This catches lifetime bugs that a fast network hides; real Photos sharing and server
pairing remain separate phone acceptance.

A cleanup or deletion decision enumerates expected resources independently of those successfully
exported. A missing motion or edited resource is an explicit failure, never an omitted dictionary
entry that lets the still pass alone. Compare each required part's hash and size with live uploads,
and test absent as well as mismatched resources. For: skipping a missing PhotoKit resource removes
the requirement itself. A receipt for inbound bytes also does not prove that a server retained those
bytes after conversion: explain an accepted lossy storage policy before deletion.

Saving a downloaded pair is a separate output operation. A stored JPEG converted from HEIC may have
lost its Apple MakerNote identifier even after the server linked its motion resource. Reconstruct
the saved pair with a fresh shared identifier in both the image and movie, preserving ordinary
original-only downloads and upload sources. Preserve the movie's compressed tracks, orientation and
timed still-image metadata. Check reconstruction through PHLivePhoto using invented resources with
absent and mismatched identifiers, compare compressed samples and retained image metadata, and
verify failure cleanup. Framework reconstruction is Mac/simulator evidence; saving and playing the
result in the phone's Photos library remains an operator check.

For an original-only save into Photos, add the original file URL with
`PHAssetResourceCreationOptions.shouldMoveFile`, keeping its format and extension.
For: `addResource(with: .photo, data:)` injects EXIF into a metadata-free stored JPEG, so the
original file hash differs; file-based import retains the exact downloaded bytes. An independent
check compares the resource actually stored in the simulator library with the served file, not
merely the data passed to PhotoKit. Keep failure cleanup and add-only authorization; never broaden
library reads just to save a file.

### Native library albums need owned identities and crash-safe creation

A server collection may be mirrored into a native photo-library album only after explicit local
consent and sufficient library authorization. Scope consent, metadata and ownership by the verified
account and full origin. Never adopt an existing album by title: titles collide, change and belong
to the person. Store only album identifiers created by the integration. Rename/reorder that same
owned album on republish; after a complete authorized sync, remove missing owned albums or their
membership, never their photo assets. Disable, sign-out, permission refusal and partial/failed sync
stop new mutations. An already submitted platform transaction must finish ownership bookkeeping.

Match original hashes against the authenticated upload index, resolve only known platform source
identifiers and verify the referenced asset still exists. A server source channel is not a device
identifier. Reuse imports across collections by content hash; verify foreign original bytes before
importing. Keep collection-only metadata separate from gallery reads: an album manifest is not a
carried copy of the entire photo archive.

Creation crosses two durable stores: the app ledger and the platform library. Persist an intent
before creation and, where the platform supports it, persist its reserved identifier before
submitting the transaction. On retry/relaunch, resolve that identifier rather than creating again.
If an interrupted creation cannot be confirmed, stop with an actionable status instead of guessing
from an album title or creating a duplicate. Only a confirmed failed transaction permits discarding
the intent and retrying creation. The same applies to other native clients.

Qualify against an isolated invented library: pre-existing asset reuse, exact original resource
bytes, owned identifier retention, ordered replacement, repeated hashes, cold retry,
interrupted/ambiguous creation, authorization scope changes and tombstones. Independently inspect
library identifiers and content, including an unrelated same-title album and all retained assets.
Preserve separate physical-device/iCloud acceptance for platform behavior that a Simulator cannot
establish.

### Sign-in input continuity and momentary reveal

Use Username as the sign-in label while preserving the authentication protocol's field names. A
client accepting a server address defaults an unprefixed host to HTTPS, preserves an explicit
HTTP(S) scheme, and rejects ambiguous or credential-bearing addresses without echoing them. Never
make a failed TLS request retry with plaintext HTTP.

When a passphrase has a hold-to-reveal control, keep one input and its autofill identity, text,
selection and focus while changing only its mask. Conceal on release inside or outside,
cancellation, drag exit, editing focus loss, deactivation, disablement and teardown. Reveal state is
memory-only. Label the hold behavior for accessibility and measure the actual touch region: UIKit's
password-field right-view fitting shrinks the button below the touch floor, so use explicit
right-view layout. Test the production mask transitions and drive actual press/release,
cancellation and failed-login retry; report physical accessibility/password-manager checks
separately.

### App and share extension: one refresh token, one writer

The extension is a second process holding the same refresh token. Refresh tokens rotate and a reused
one revokes the family (`contract/spec.md` §4), so the app (woken for background uploads) and the
extension refreshing at the same moment sign the person out. **Hold a file lock in the App Group
around "read the stored token, refresh, store the new one"**, and read the token only once the lock
is held: the second holder then uses the token the first just stored. Test it with two clients on
one token and five concurrent refreshes: they fail with `invalid refresh token` without the lock and
pass with it. Hold it for that one request only.
For: a process iOS suspends while holding a lock in a shared container is killed (0xdead10cc).

**Only the app writes the upload ledger.** The extension hands over through files the app imports
(an entry, then the answer if it lives to see it).
For: two processes rewriting one ledger file lose each other's updates.

### Upload pause is durable user intent, shared by every sender

Keep an explicit user pause separate from a temporary authentication failure. Scope it to the origin
and account, persist it before reporting the paused state, and preserve it through foregrounding,
sign-in renewal, background handoff and process restart. Resume is explicit. Already submitted
transfers may finish; their completion must not start another queued file.

Check the pause again after asynchronous request/body preparation and immediately before task
creation. The app and share extension must serialize that final check and task creation with pause
changes under a short cross-process lock. A missing lock or failed persistence must not pretend that
pause succeeded. Never hold the lock during network work or while waiting for a transfer. Shares
made while paused retain durable queued bytes and report that they are queued. Resuming preserves
settled receipts and source identities, sending only pending work.

For: reusing the authentication-pause flag would be cleared by foreground resume and bypassed by the
extension's own transfers. Qualify actual completion while paused, cold restart, extension handoff,
explicit resume, account isolation and independently counted requests without duplicates.

### Pending receipts retain the original for failed-delivery recovery

Persist the receipt IDs scoped to the uploading account. A Pending receipt means HMC has the bytes
and owns the active delivery. Retain the staged original until the receipt is final. Keep failed
originals out of successful-history pruning. On a later foreground receipt read, surface final
Failed or Refused as retryable. Keep item names visible when their original cannot be restored.
Verify the restored bytes against the original hash before sending.

An explicit Resend creates a fresh attempt and preserves the source identity and original target
fields. Resend only the failed destinations when some took the file. A successful content claim
cannot stand in for delivery to the intended destination.

For: HMC cannot replay final failures after its spool is cleared, and a client that removed its own
original at Pending has no durable copy to resend. Verify both immediate HTTP refusal and late
receipt failure after a restart, including successful recovery and an unavailable source.

### Explicit upload destinations survive every handoff

A manual destination is durable user intent, separate from the destination reported by a receipt.
Persist the complete explicit target fields before starting a transfer. Extension-to-app collection,
pause, cold recovery, refusal and retry reuse those targets rather than replacing them with
automatic routing. Entries written before explicit routing may retain their original automatic
behavior.

Show only publicly declared eligible destinations. Item-only ingest stays inside a supported item as
the contract requires; never guess an item or a fallback app. Choosing and preparing are not
sending: no upload begins until the person submits. Cancel before submission sends nothing; already
submitted transfers may complete and must be reported truthfully. A content-hash claim proves the
bytes are held, not that they were delivered into the selected item. Do not replace an explicit item
destination with a global content claim; retain and submit the complete target even when the same
bytes already exist elsewhere (a booking document already held for another destination still needs
the person's chosen trip). Validate every resource of a paired asset before handing off either one,
and retain one destination across the pair.

For: a share chooser has a hidden second sender: the extension can send the selected target
correctly while a paused handoff or later app retry silently uses automatic routing. Check initial
multipart fields and independent receipts after collection, restart and retry, including old
ledgers.

### Transient uploads keep durable capped retry deadlines

After a lost connection or gateway-unavailable answer, keep a file upload queued with its original
source, SHA and staged bytes. Persist the next retry deadline, use capped backoff and distinguish
transient failures from the refusal budget.
For: immediate retries exhaust that budget before a restarting service is ready, and the file stays
failed despite the server having recovered.

Preserve explicit user pause across retry wakes and cold launch. Cancel owned wakes at shutdown and
reject stale timer generations. Settled receipts stop retries and release staged bytes. Keep
definitive refusals and authentication gates; do not infer retryability of old failures from
localized human-readable messages. This replay is for documented idempotent file delivery, not
arbitrary POST/PATCH actions. Qualify a real accepted reply being lost, cold reopening and duplicate
recovery with unchanged bytes/source, outages beyond the former budget and actual background
transport. Report physical OS scheduling separately from synthetic tests.

### Foreground safe reads recover through a session-owned policy

A restarting service can be healthy again before a native screen's error is noticed. Share opt-in
transient read recovery between the governor and mounted app clients, with capped backoff and a
visible Reconnecting bar. Count recovering requests independently: a successful unrelated read must
not clear another's status. Suspend new foreground attempts while inactive, wake retained reads and
refresh the launcher on return, and retire the old account/origin generation. Cancellation and
retirement stop further attempts and reject late answers.

Keep retry waits inside the complete-body deadline; a dripping response or a suspended app must not
hold a walk indefinitely. A prolonged outage still returns an honest error. Durable background
synchronization owns its own retry/deadline policy and must not inherit the foreground gate. Newly
started background reads, especially session verification within an OS grant, retain their
fail-fast policy; only retained foreground retries wait for reactivation. Keep generation rejection
even when a request does not opt into retry. Keep the default SDK policy off so background owners
and extensions opt in deliberately.

Retry only safe reads and explicitly transient transport/gateway failures. Never replay login,
rotating refresh tokens or arbitrary business writes. A business-partial gateway answer can be a
valid write result. After an uncertain write, explain that the request did not complete and ask the
person to review current state before retrying; do not leave a claim that the service is still
unreachable after it has recovered.

Separate a completed mutation from its follow-up readback. Once the server has accepted the write,
retire the submission draft even if refreshing the parent or related lists fails. Show a reload
error whose retry only reads; never leave Save armed to send the accepted action again (action and
refresh must not share one failure boundary). Qualify it by accepting the note, refusing the next
trip read, then retrying: exactly one mutation and the refreshed note remain. Qualify independent
request spacing, foreground suspension/resume, cancellation, account retirement, deadline expiry and
unchanged write/refusal behavior using invented transport state. Actual server restarts and OS
execution remain separate evidence.

### A root recovery band must preserve painted navigation chrome

A top safe-area inset outside a SwiftUI navigation stack can obscure its toolbar while accessibility
still reports Home and status controls as hittable. Reserve separate space below the root content,
or use another placement whose rendered navigation is independently verified. Keep the content group
structurally stable so the band does not reset forms or navigation state. Check geometry and actual
screenshots in both appearances and at maximum text; a hittable identifier alone misses this defect.

### Xcode: embed the extension before a script that edits Info.plist

A run-script phase that edits the processed Info.plist (a version stamp) placed **before** "Embed
Foundation Extensions" makes the build fail with "Cycle inside <target>". Put the embed phase first.

### Sharing a file from a page: the standard API, nothing HMobile-specific

A viewer's **Share…** calls `navigator.share({files})` and is hidden where
`navigator.canShare({files})` is false. Inside HMobile's web view that call works: where WebKit
shares files itself the app's own call is used, and where it does not, HMobile installs a stand-in
for both calls that hands the files to the iOS share sheet. An app never sniffs for HMobile and
never posts to a native handler by name.
For: a second path is a second thing to keep in step, and the standard one already degrades to
"button hidden" in any browser that lacks it. Call it from a tap (WebKit's own share requires user
activation), and keep one share to tens of megabytes: the stand-in moves the files as base64 in one
message and refuses past 200 MB.

**The button, for any app with a media or document viewer.** The `share` glyph (`ui/icons.js`), on
the viewer's action row between the heart and the details where the app has both. A tap opens a
small menu, not the share sheet, for two reasons:

- **The file is fetched while the menu is open.** WebKit's `navigator.share` needs the tap's user
  activation, and an `await fetch()` of a large file between the tap and the call can outlast it:
  the share then fails with `NotAllowedError`. Chromium is more forgiving, so a desktop check
  passing proves nothing about a phone. The item in the menu is a second tap with the bytes already
  in hand; it stays disabled until they are.
- **There are two places to send it.** *Share…* is the OS sheet (`navigator.share({files})`,
  shown only where `canShare({files})` is true; otherwise *Download*, a plain `<a download>`).
  *Send to an hm app…* is shown only when HMC answers (`<hm-bar>` found it): a real `<form method=post
  enctype=multipart/form-data action=/_hmc/share>` with the file in its `file` input (set through
  `DataTransfer`), submitted, so the browser navigates to HMC's send table. Not `fetch()`:
  `/_hmc/share` answers with that page, and a fetch would swallow it. HMC spools it as any
  upload; receipts and undo are HMC's.

The file shared is the original, not the thumbnail, with the name it was stored under so the
receiving app sees a real extension.

### A native web view answers the page's dialogs, new windows and downloads

A `WKWebView` with no `uiDelegate` answers every `confirm()` with false and every `prompt()` with
null, drops `alert()`, and opens nothing for a same-origin `target="_blank"` link; with no download
handling, an `a.download` (blob or link) does nothing or replaces the page. All silently: the page
cannot tell a declined confirm from an absent one, so a `confirm()`-gated delete just never happens.
This is fixed **in the client, once, for every app**: the native host implements the three
JavaScript panels and `createWebViewWith`, and hands downloads to the share sheet. An app keeps
using the browser's own dialogs and `download`; it does not grow an in-page replacement for one
host. A browser harness accepts or dismisses the dialog explicitly (`blocks/testing.md`), which is
why this gap is invisible there: check a new dialog or download on the phone.

Bind delegates again when taking a pooled web view, and settle pending dialog replies exactly once
when its screen leaves. Verify the host's actual share surface: UIKit can present a dismissible
popover with no Close button. Temporary download files must be removed after outside dismissal as
well as after a completed share, failure or teardown. In native UI checks, do not count
accessibility web-view wrappers as browser tabs; check the visible destination and host navigation
instead (the wrapper count can change although navigation stays in the existing view).

### System-browser sign-in is one origin-bound attempt

When a native client uses the system authentication browser and a custom callback scheme, generate
fresh state and S256 PKCE per attempt. Bind the selected full origin before opening the browser; do
not exchange a callback against a newly edited server address. Validate the exact callback
authority/path, unique state and code fields and expected state before any token request. Never
place the verifier or tokens in the callback, logs or persisted view state.

Retain the system browser through completion. Cancellation must release its continuation exactly
once and leave ordinary sign-in usable. Scope completion and cancellation to the attempt generation:
a late old callback must not settle a new browser session. A code exchange is single-use; after an
ambiguous failure, start a fresh sign-in instead of blindly resending the code. Adopt the resulting
tokens through the existing native credential store, with no browser cookie jar.

Verify malformed and duplicate callback fields produce zero exchanges, the PKCE challenge matches an
independent implementation, cancellation issues no exchange, and retry signs in. A synthetic
system-browser redirect can verify the handoff but cannot prove an actual passkey ceremony or
associated-domain entitlement; report that device check separately.

### Android WebView: observe deletion before loading another account

`WebStorage.deleteAllData()` returns without a completion callback. A launcher that calls it, then
immediately opens another account cannot establish that the former account's origin storage was
removed. Use AndroidX WebKit's feature-gated `WebStorageCompat.deleteBrowsingData` completion,
followed by `CookieManager.removeAllCookies`'s completion, before publishing the new browser owner
or installing its short-lived cookie. Test the provider feature, not just the Android API level. If
observable cleanup is unavailable, keep native sign-in and Home usable but require a System WebView
update before opening content.

The one native session owns refresh; the browser receives only the access cookie. Keep browser
navigation and subresources within the full origin, including the port: a host-scoped cookie does
not itself enforce that boundary. An independent service worker would outlive the visible browser's
ownership, so disable worker network access until that lifecycle is explicitly designed. Pause
off-screen JavaScript and renew the native grant before resuming the browser.

Verify with invented accounts on the real emulator WebView: leave an origin-storage marker as one
account, sign out, then sign in as another and assert the marker is gone. Check foreign-port
subresources and external navigation without leaking credentials, expired-cookie renewal, native
Back, dialogs, new windows and exact download bytes. A desktop page test cannot establish this
boundary.

### A haptic tick from a page: `navigator.vibrate`, the same rule

Selection gestures (a long press that starts selecting, each card a drag adds) call
`navigator.vibrate(8)` where it exists, and nothing else. iOS WebKit has no Vibration API, so in
Safari the call is skipped; inside HMobile's web view a stand-in plays one light impact through the
Taptic Engine. The duration and pattern are ignored there, so keep it a short single buzz meant as a
tick, not a pattern that carries meaning. Guard with `navigator.vibrate?.(8)` at the call, not a
flag computed once at load.
For: the stand-in is installed at document start, and a guard that cached `"vibrate" in navigator`
earlier misses it.

### An unset date input is a Set button, not a picker

A native date picker always shows a date, so an empty `date` or `datetime` action input (§13) drawn
as one reads as today's value while nothing is set, and a form that sends only what the person
touched then refuses to save "today" until they move it off and back. Draw an unset input as its
label with a **Set** button; the tap puts the current date (or time) in and shows the picker. Send
`YYYY-MM-DD`, or RFC 3339 with the device's offset.
For: SwiftUI's `DatePicker` and Compose's `DatePicker` have no empty state.

### Preserve the field that selects an operation

A native SDK's typed model preserves a declared operation discriminator, and the UI uses it when
choosing the endpoint. Keeping an app and tag while dropping its action is not a harmless
projection: an Attention row sent HMC itself through a managed-app operation and got 404 even though
the dedicated System path worked. The pinned text already distinguished managed update, manifest
refresh and HMC self-update; the mock omitted the discriminator.

Honor the declared action, leave unknown future operations as explicit supported destinations, and
qualify older missing-field compatibility deliberately. HMC offers can open native System version
selection and its existing confirmation rather than creating a second restart flow. Capture exact
requests independently for every branch, including the unchanged managed case; prove the old route
fails. Acceptance of a queued update is separate from reading its running target. Diagnostic routing
evidence includes method/path/status categories, never auth values or server response bodies.
Normative fixtures must not hide a routing field the live API sends.

### An action may wait on a model: a long timeout and a busy button

An item action can be a model call (`describe`, §13) that answers after a vision run of up to 60 s.
Give action requests (any method but `GET`) at least **120 s**, and while one runs show its button
busy and the other actions off, so a second tap does not send it twice. End the busy state before
any "Done" message, not after it.
For: URLSession's default request timeout is 60 s and cuts the answer off at its end; OkHttp's
default read timeout is 10 s and fails every one.

### A native request needs a deadline for its complete body

Foundation's request timeout measures inactivity. A server that keeps sending a few bytes can
outlive it indefinitely, retaining a carried walk or outbox lock. Bound the complete response or
upload/download operation, not only its headers, and cancel the URLSession task before releasing the
caller. Retain the longer action allowance above. A timeout is a transport failure, not proof that
the server rejected a write: retain the uncertain operation UUID and staged bytes.

Exercise a real loopback response that sends headers and keeps dripping body bytes. The walk must
fail within its total deadline, preserve the previous complete snapshot, and allow a subsequent
walk. Also hold accepted stage and action replies, restart and retry their exact identities, and
verify one effect. Disable only the overall bound as a negative check; an idle connection alone
would also time out under Foundation's old behavior and would not prove the fix.

Scale that total bound by the declared size of a download. Allow at least the request's own minute,
or the declared bytes at 32 KB/s, whichever is longer, and keep the inactivity timeout short so a
dead path still fails fast.
For: a flat 60 s cuts every carried resource larger than a minute's worth of a weak path (LTE, VPN)
while working on Wi-Fi. Qualify all three paths, including a download to disk.

Name the request and the bound when that deadline fires. For: a bare `URLError(.timedOut)` reads
"NSURLErrorDomain error -1001" on the phone, naming neither, and cannot be told apart from a server
stall. Do not mark a sync the person waits for as background traffic (iOS `.background` service
class): the system may throttle it on cellular.

Hash a content-addressed object once per process, and count progress without hashing. Objects
renamed into place under their hash stay whole; a read that returns an object still hashes it.
For: hashing every stored object after each download to report "resources remaining" does quadratic
SHA-256 work and Home's spinner runs for minutes.

### Persistent status must leave the content reachable at large text sizes

A bottom sync panel can grow past the usable viewport when accessibility text wraps dates and
connection errors, and native accessibility may still expose a list row while its tap point is
covered by that panel. Bound the status region and keep the complete status independently readable
by scrolling or opening its details. Keep primary failure state and actions before secondary
freshness text. Verify cold offline restart with a long error at maximum text size, tap the actual
content row, and open its original. Existence alone misses the overlap.

### Editable prose must wrap as well as its proposal preview

A model proposal can wrap correctly beside an editable field that still truncates to one line, so
the stored text and accepted proposal are ellipsized. Render arbitrary string prose with a
vertically growing input (`TextField(axis: .vertical)` in SwiftUI); keep numeric and URL controls
suited to their input types. Check long stored text and the same field after Use proposal, inspect
the rendered lines, and assert that explicit Save sends the complete chosen text. Accessibility value
alone does not prove that the person can read the full description.

### SwiftUI: disclosure state belongs to the summary's accessibility element

Put a `DisclosureGroup`'s custom accessibility value on its summary label, not on the container
holding editable children. Attaching `Expanded` to the disclosure container makes a nested
`TextField` expose `Expanded` instead of its actual text; the form looks correct and programmatic
field focus works, so a screenshot or keyboard check misses it.

Keep each field's label and value independent from its ancestor's state. In native acceptance,
expand the fold, follow a search destination into it, and assert the nested input's actual
accessibility value before editing and after saving. A summary can describe expansion or highlight
without replacing what assistive technology reads from the form's controls.

### SwiftUI: embedded folds need independent controls

An app's expanded settings can be one `List` cell containing several disclosure summaries, nested
forms and actions. Native accessibility evidence shows sibling folds opening together while a
selected field group closes: a correct hierarchy on paper does not give independent hit behavior.

For that embedded cell, use explicit disclosure buttons with their own expanded binding, plain
button behavior and a full touch region; keep child actions independent from the List's automatic
row action. Avoid putting a second scrolling List inside the fold. Keep editable state in a
screen-scoped model when collapsing its owner removes the form; retain drafts only in memory,
including invalid text, and provide an explicit discard.

A value NavigationLink nested in an embedded settings cell can expose a button and chevron without
pushing. When the embedded row opens a page, use an explicit button that sends the value to the
owning navigation stack. Drive the button and check the destination appears, then select a value
and check the parent draft.

The native regression opens one fold and verifies unrelated folds stay closed, edits a real input,
collapses the owning app until its content disappears, reopens it and reads the input value before
saving or discarding. Respect a retained expansion state when driving the test; blindly toggling an
already-open fold hides the field being measured. Verify exact writes and unchanged unrelated state
independently of the UI, including a no-write Cancel.

Apply the same independent hit behavior to destination links in that cell: use an explicit plain
link and a value route registered on the owning stack. Do not leave a List's automatic whole-row
navigation beside explicit web buttons. A tap on one link can open its adjacent web destination; a
tap being accepted does not prove the selected destination. Assert the resulting native screen and
resource, and also exercise neighboring links, child Cancel and collapse/reopen. This extends the
same independent control rule to navigation rather than adding a second row-wide action.

A lazy fold starts its read from the stable disclosure owner, keyed by expansion. A task on an
initially empty content Group may never enter the view tree, leaving an expanded fold blank without
a request. Test the first expansion with an independent request recorder, not only a model whose
values were preloaded.

Refresh after a submission without removing the active form from the hierarchy. Clearing its loaded
flag during the awaited refresh discards the form's success state and its shown-once result sheet.
Retain the loaded body while reading, and keep the new temporary result separate from cached node
values. Verify refusal preserves input, success is visible, a shown-once value can be dismissed, and
dismissal forgets it.

Present that result sheet from the stable page or Form container, outside a Group that a List splits
into reusable rows. Keep its answer in temporary presentation state, separate from metadata and
configured values. Refreshing rows or clearing a draft must not replace its presenter. A parent's
disappearance can also accompany modal presentation: scrub sensitive input without replacing the
completed form. Verify the actual answer appears, dismissal forgets it, and reopening the page does
not reveal it again. For: a row-owned sheet is lost after a successful submission; the page-owned
presenter passes the same check.

A pushed page also owns its confirmations and freshly loaded values. Do not present a confirmation
from its hidden parent or push a closure that captures the parent's old response. Give the visible
page its own loading, confirmation and completion state. Verify Cancel sends nothing, confirmation
sends once, and refreshing changes the value on that same visible page. Qualify the actual platform
presentation: a confirmation can be a popover dismissed outside its bounds, without a separate
Cancel button.

A configuration switch needs a declared current value or an explicit default. When neither is
present, render an unanswered On/Off choice and require the person to choose before submitting. Do
not convert missing state into a disable request. Preserve ordinary action flags and their declared
defaults. The client must not infer the boolean from a human-readable status sentence when the
menu's read does not contain what its PUT edits. Verify an untouched form sends nothing, explicit
On/Off produces the exact intended boolean, and a later declared value prefills normally.

Content actions and administrative forms may share typed inputs without sharing input metadata.
Render declared ordered item lists and chapter lines in content forms too; do not silently reduce a
list to one id or leave a supported input read-only. Convert reference URIs to selected ids while
retaining order, and keep unseen selections when searching available choices. A whole-resource
replacement includes unchanged declared values; a partial action still sends only edits.
For: a shared renderer that knows lines only as menu inputs, and a changed-fields submission that
omits the title and chapters an album replacement requires. Verify exact request bodies, prefilled
order, add/remove/reorder, Cancel sending nothing and reopening the saved result. Include photo
previews and independently inspect accessible text wrapping.

Put a touch floor inside a button's label/content shape; a frame around a borderless Button can
enlarge layout while accessibility still reports only the small text. Measure and tap the actual
controls in embedded forms and resource actions. Wait for a modal to finish closing before acting on
its parent; an immediately issued second tap may hit the departing sheet instead of the intended
control.

### SwiftUI: a map form owns its scrolling list

A pushed form containing a UIKit map owns its page-level `List`. Do not erase an embedded form into
one outer list cell: its fields, map and footer become a single tall cell, and navigation/toolbar
hit handling can become inert after a pin edits the draft. A fold hosting a self-contained list
skips its usual outer list. Keep the standard Back route; do not replace it with an unproved
dismissal workaround.

Bound the represented map inside a clipped UIKit container and its visible SwiftUI hit region.
Native acceptance scrolls beside the map, not across its interactive canvas, and brings lazy
coordinate fields into view before reading their values. Check Back with retained draft, Cancel with
zero writes, Save/reopen and a complete accuracy circle.

### SwiftUI: expanded facts must show the value actually painted

An accessibility label can contain a full value while `LabeledContent` paints an ellipsis; a short
value can be compressed even though longer text takes another layout path. Give the value its full
vertical size, for example `fixedSize(horizontal: false, vertical: true)`, or use an explicit
wrapping layout. A character-count threshold is not proof that a value fits at the current width and
text setting.

Qualify the exact failing value in its settled rendered row: accessibility text and row height alone
pass while the final words are invisible. Inspect the screenshot, and when automating use a
rendered-text or equivalent visual check that fails on the truncated baseline. Include normal and
large text; keep actual field text synthetic.

### Swift Codable: a required nullable cursor must survive a storage round trip

A required JSON key whose final value is `null` is different from an absent key. Synthesized
`Encodable` omits a nil optional property, so a decoder that correctly requires `next` refuses its
own persisted final sync page, and normalization loses the explicit final cursor. Encode that key
explicitly, including nil, instead of using `encodeIfPresent` or relying on synthesis.

Before using a decoded response as durable staging state, encode it, decode that encoding and check
both the semantic value and required key presence. Include the final page, not only a page with a
cursor. Keep the decoder strict; allowing a missing required key hides the serialization defect and
can mislabel an interrupted walk as complete.

### SwiftUI: a pushed screen takes the stack's environment, and pushes are all by value

A screen pushed on a `NavigationStack` gets the environment where the stack is declared, not the one
of the view that pushed it: an app's `.tint` and accent set on its host screen do not reach its item
details, which draw in HMC's orange. Apply an app's theme on each destination itself (or inside the
destination view). And inside one stack, push by value only: `navigationDestination(isPresented:)`
mixed with `NavigationLink(value:)` rows on the pushed screen resets that screen and drops the row's
push; a `Hashable` route registered with `navigationDestination(for:)` works.

Include `navigationDestination(item:)` in this boundary. A value-based reference of the same
item-route type above an item-bound booking destination initializes the requested note underneath a
duplicated booking: route logs show the note loaded while the recorded screen and native body
assertion show it is not visible. Use the stack's shared value page route for both the parent and
nested references; changing only the child leaves the retained parent binding in place. Assert the
referenced body plus Back through the original item to its parent. A title update or destination
initialization alone cannot qualify navigation.

### A hidden Back button still needs a qualified left-edge route

When the HMC mark replaces SwiftUI's Back button, the native app root loses its interactive edge
transition. Scope a UIKit bridge to that visible hosting page, check the navigation stack and
transition state before beginning, and restore the previous recognizer delegate when the page
leaves. On iOS 26 the navigation controller also has an `interactiveContentPopGestureRecognizer`: an
edge-only fix must account for that companion without turning ordinary gallery, tree or map pans
into Back. Pushed detail screens retain their own one-level transition, including cancellation.

A web page has another Back stack. Qualify page-three to page-two to page-one to Home, then repeat
after leaving with the Home mark and reopening a pooled web view with history: fresh-view history
checks can pass while the pooled view's final Home swipe fails, and observing `canGoBack` alone is
not acceptance. Give the edge a single owner and use public WebKit history APIs. Check a cancelled
short edge and the mark separately; keep gestures away from the edge with the content. Record
simulator evidence separately from the operator's phone check.

### An app's accent decides the label colour on its fills

`theme.accent` is whatever the app picked, and some are light (`#00e5ff`). SwiftUI's
`.borderedProminent` keeps its label white whatever the tint, and so does a white icon on an accent
circle, so a label reads at about 1.5:1. Derive the colour drawn on an accent fill from the accent
itself: black when its WCAG relative luminance is over 0.179 (where black's contrast overtakes
white's), white otherwise, and draw every filled accent control with it (a custom button style, not
`.borderedProminent`). Compose's `onPrimary` is set the same way when the scheme is built from an
app's accent.

### A native Home draws SVG icons too

An app's `icon` may be SVG, and the platform's stock image loaders decode none: SwiftUI's
`AsyncImage` and `UIImage(data:)` give nothing, so the tile falls back to its letter while the web
draws the picture. A native Home decodes bitmaps as before and draws SVG itself. On iOS, two easy
routes come back fully transparent: the SVG as a data-URL `<img>` in an offscreen `WKWebView`, and
`takeSnapshot` of a web view not on show. What works: the SVG markup inline in a page of its own (no
script, no base URL), `WKWebView.pdf(configuration:)`, the PDF page drawn into a bitmap, cached by
URL. On Android, a bitmap-only loader needs an SVG decoder the same way.
