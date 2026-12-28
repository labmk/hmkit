# The carried copy: full sync, offline use and offline writes

**Status: the agreed semantics.** The wire is contract 1.29, `../contract/spec.md` §16, with
mock-hmc's demo and the `sync.*` SDK cases; this file is why. Nothing here is implemented in an app
until its changelog says so.

**Settled by the wire:** the write's answer carries `ETag` (the rev it took) and, for a create,
`Location` (the new item's uri), so a queued edit bases on the write before it rather than 412
against its own predecessor, and a `local:` id is replaced without guessing which item a create
made. A page never carries a change after its walk's `as_of`: an item written during a walk leaves
it and comes in the walk `since=<as_of>` that follows at once, which a server can answer from its
revision column without holding a read transaction across requests. `sync.kinds` says which kinds
are carried whole; a kind outside it stays a network read.

**The model:** hmtrip and hmtree carry the person's whole authorized data on the device, sync it
automatically whenever a connection exists, and keep working without one, writes included. This
replaces the explicit save-for-offline baseline (`../design/webapp.md` §4); the "decision about
personal data at rest" that section says must not arrive by accident is made here, on purpose,
with the bounds below.

## The story

After one successful connected sync, take the app away. Start it cold without internet; browse
everything the person may see, search it locally, follow references, use every local feature.
Whenever the network is there, the full authorized dataset syncs by itself, not only pages
visited. The copy survives process death, restart and app upgrades. Writes made offline wait in
a durable outbox and reach the server exactly once.

## Server: a revision log

1. **One revision counter per app**, a monotonically increasing integer. Every create, edit,
   delete and permission change takes the next value. An item carries **`rev`**, the revision
   of its last change.
2. **Deletes leave tombstones** `{uri, rev, deleted: true}`, kept at least **90 days**.
   For: a phone that slept through a delete must learn it, or the record comes back on its next
   write.
3. **`GET <sync>`** with no cursor answers a **snapshot**; with `?since=<revision>` the changes
   after it. Both page with `next`. Every page of one walk answers as of the revision of the
   first page (`as_of`), so a write during a long download cannot tear the copy.
4. **A cursor older than the kept tombstones answers 410.** The client starts a full snapshot
   and keeps using its old copy until the new one is complete.
5. **Permissions are per person and are rechecked on every walk.** An item the person can no
   longer see arrives as a tombstone with `reason: "revoked"`. A change to what the person may
   see (a trip shared or unshared, a tree granted) moves **`scope`**, an opaque token in every
   answer; a client whose stored `scope` differs walks a full snapshot.
6. **Resources** (a booking's PDF and its rendered pages, a pass, a portrait) are listed per
   item as `{path, sha256, bytes, mime, optional}`. The client fetches each `path` with its
   token and checks the hash. `optional: true` marks what may be left behind under storage
   pressure (photo and media originals); booking documents, their previews, passes, notes and
   itinerary data are **never** optional.
   **A heavy app budgets its files by class** (`sync.offline`, contract §16): thumbnails and
   originals each get an age and a size limit, whichever is reached first, and a mode, `carry`
   ahead of time or `cache` on first view. The defaults are the app's; the person's values stay
   on the device. The item always stays; only a classed file leaves, oldest first.
   For: an archive carried whole does not fit a phone, and the person, not the app, knows what
   the space is for.
   **A kind with no natural end is carried for a window** (`sync.window`): its last days by its
   date role, aged out on the device with no tombstone, older items a network read behind
   **More**. For: a news feed carried to its start is slow to walk and nobody reads it.
7. **A restore lifts the log, and the lift is its own marker.** The import that replaces the
   database reads the old counter first (before the old `-wal` is removed: the latest revision
   may be only there), then sets counter and floor in the restored file to **one past**
   `max(its counter, its floor, the old counter)` before renaming it into place. One past,
   because a cursor *at* the old counter is otherwise `not < floor` and answers 200 with
   nothing: a device that never learns. Record the lift under its own key (`sync_lifted`) and
   answer 410 to an `after` cursor whose `as_of` is below it; not below the floor, because
   pruning raises the floor too and a walk begun before a prune must still resume. Test the
   import route itself, not the helper (a `lift` with a test and no caller does nothing).
   **An app with no restore route** is never told: HMC puts the file back with the app stopped. It
   keeps every `as_of` it hands out and answers 410 to a cursor it does not hold, and every start
   lifts the counter to the clock in milliseconds.
   For: "ahead of the counter is 410" holds only until new changes pass the old cursor, and the
   device then keeps what the restore undid.
8. **Hash the bytes the route serves.** A JSON resource at a read path (`api/graph?tree=<id>`) is
   serialized by one function the route and the walk both call, so the `sha256` is of what a
   device downloads.
   For: a framework's own response rendering is a second serializer that can drift from the hash.

9. **An item drawn from more than its row is logged by digest.** When its answer also shows counts
   under way in memory, files on disk or another app's figures, no trigger sees it move. Draw the
   person's items at the start of each page and before each write, and give one that differs from
   its stored digest the next revision. Fits tens to hundreds of items; triggers fit the rest.
    **A digest walk skips what has not moved.** Triggers count the writes to the tables an item reads,
    per container where there is one (a trip); a walk draws again only what has another count, day,
    settings or files read outside the database. A test holds the list of counted tables against what
    SQLite reports as read (its authorizer), so a new table cannot be missed. Take the triggers off
    before a migration: SQLite refuses to drop a column a trigger names.
    For: a walk that draws everything to say "nothing changed" grows with the record, on every request.
10. **The idempotency layer stores and sends the answer at its last body message**, not when the
    app call returns.
    For: Starlette runs background tasks inside that call, so the phone waits for the job the
    action started, and a job that fails loses the answer.

## Client: a complete copy or the previous one

- **A snapshot is complete only after its last page and every non-optional resource landed.**
  Until then the previous complete copy stays the one shown. A partial walk is never marked
  complete; an interrupted one resumes from its last page, not from zero.
- **Publication invalidates read projections, even when identities stay the same.**
  Observe the carried publication revision when loading an open itinerary, graph, supporting notes
  or other derived view. Do not rely on a local write to invalidate those caches, and do not reset
  captured editable drafts as part of read refresh. Qualify an already open view through
  independent remote changes, repeated publication and cold offline readback.
  For: item ids and reference lists can stay unchanged while their contents change (a native task
  keyed only by trip id).
- **A carried resource read retains its carried boundary through redraw.** Capture that boundary
  when launching the image/file read and recheck the current authorized publication before fetching
  or caching it. An absent formerly carried path is retired content, not a cache miss to satisfy
  through the ordinary online reader. Cancel obsolete consumers without cancelling another current
  reader of a shared hash. Qualify deletion while the preview is open, no later original read,
  cleanup of unreferenced private blobs and continued access to shared members.
  For: a tombstone or scope publication can retire a resource before asynchronous navigation
  removes its open preview, and a second download then follows.
- **Storage is scoped by origin, account and app.** Sign-out locks or wipes it; another
  account never opens the first one's copy. On a shared device the app asks before carrying.
- **Network loss is not refusal.** No connection: keep the copy, say "offline since". A 401:
  sign in again, keep the copy and the outbox. A 403/404 on a walk: the scope changed, walk a
  snapshot. Never wipe on a network error.
- **Show what is true**: last complete sync time, progress of the current one, resources still
  missing, and storage errors, each in words.
- **Retain failures per app until that app recovers.** Show those failures beside the
  still-usable carried content as well as in the launcher. A later successful app must not clear an
  earlier app's error; remove it only on that app's recovery or removal. Qualify app A's metadata
  refusal, then app B's successful walk, retained readable A content and A's recovery.
  For: metadata can fail before a snapshot walk starts, so a ready store alone is not the current
  sync status, and a single shared error is cleared by the last app.
- **A sync asked for while one runs gets exactly one more after it**, never the running one's
  promise.
  For: the running walk may have flushed its outbox already, so a decision made meanwhile ("Send
  mine over it", a just-queued file) waits for the next trigger.
- **Testing the deadline** (design/webapp.md §5): a request held by Playwright's `route` and
  aborted by the page's own deadline takes the HttpOnly session cookie with it in the playwright
  image's Chromium (no deletion is sent). Restore the jar before the recovery, without a reload, or
  the recovery proves nothing about the lock.

### The screen belongs to the account too

Scope retained view state by the verified origin and account, as well as files on disk. Replacing a
session property does not necessarily recreate a native view's state: a launcher, navigation path
or selected item can otherwise keep the previous person's content. Reset that view identity at the
account boundary, lock old readers before opening the next namespace, and make cold-start checks
open an unvisited detail through the normal native read path. An offline launcher label alone is
not evidence that its app declarations and resources were carried.

On explicit refusal, a storage lock must also hide values already rendered in native views and
dismiss their previews. Keep an escape to Home and a retry, and uncover the copy only after a
complete authorized snapshot. A healthy transport or a newly visible app name does not reauthorize
the previous rows.

### Local filters need public item values

A declared choice endpoint supplies selectable ids, not local membership rules. Evaluate its filter
from public declared item fields; never infer a private graph or compare a missing field and report
an invented empty result. If the field is absent, keep the complete unfiltered copy and use the
declared remote list as a compatibility read. Without a connection, show that read's unavailability
rather than a false empty tree. The missing declaration remains a server dependency for full
filtered offline parity, not a reason to invent membership in the client.

Qualify this boundary with an invented carried dataset: the unsupported filter attempts its
declared remote read, a disconnected transport refuses it, and a cold unfiltered read still works
without HTTP.

## Writes: direct first, the outbox when there is no connection

**With a connection a change is sent at once, to its own app, and the form waits for the answer.**
It does not wait for a sync walk, nor for another app's. The operation is still stored before the
send, so a lost answer is repeated under the same `op_id` and lands once.

- **Accepted**: the answer's item and `rev` go into the carried copy, and the app alone walks its
  changes afterwards, in the background. The list shows the change before that walk.
- **Refused** (400, 403, 404, 409): the form shows it and keeps what was typed; nothing is queued.
- **No connection, or no answer within the deadline**: the operation stays queued, and the form
  closes with "saved here, not sent yet".
- **An unsent operation on the same target, or on a `local:` id it names**: the new one goes behind
  it, and both are sent now, in order.
- **On reconnect each app sends its queue before it pulls**, apps side by side: a slow or broken app
  delays no other.

For: a native client that queued every write and drained it inside a walk of all apps made each
online save wait for the slowest one.

1. **Every offline write is an operation** `{op_id, action, target, base_rev, form, files}`,
   stored durably before the UI says "saved". `op_id` is a client UUID.
2. **Sent as the ordinary action** (§13) with `Idempotency-Key: <op_id>` and, for an edit or
   delete, `If-Match: "<base_rev>"`. The server keeps `op_id → answer` for at least 30 days
   and answers a repeat with the stored answer.
   For: the request may have landed before the connection dropped; a retry must not create a
   second booking.
3. **Creates use local ids.** A new record is `local:<uuid>` until its create answers with the
   server id; the client rewrites that id in later queued operations and local references.
   Operations go in order per target; one naming a local id waits for its create. A local id in
   an `item` form input (`../contract/spec.md` §13) is a reference to name too: attaching a
   relative made offline waits for, and then carries, the relative's real id.
   Confirmed identity also replaces retained native selection and transient create rows. Resolve
   stored local selections through the durable create ledger when reconnecting and on cold start;
   refresh or retire the temporary row so a menu cannot show both identities. Never match titles to
   guess that resolution. Qualify reconnect and cold selection without corrective taps, and one
   confirmed menu entry.
4. **The latest change to arrive wins.** `If-Match` older than the item's `rev` answers **412**
   with the current item. A 412 wrote nothing, so the client takes `rev` from the answer as the new
   `base_rev` and sends the same form again under a **new `op_id`**, without asking. It does so at
   most three times per operation, then keeps the draft as failed. A delete is resent the same way.
   Only the fields the form carries are replaced; the other person's other fields stay.
   For: the server stored the 412 as the old key's answer, so the old key only repeats it; and a
   queued write moves a relative's `rev` too, so most 412s are the client's own doing.
   An edit of a deleted item answers **410** with the tombstone; there is nothing to win over, so
   the draft stays, offered for recreation or discard.
5. **Retry rules**: network error, 429 and 5xx retry with backoff; 401 waits for sign-in; 400,
   403, 404, 409 and 410 stop and show the operation as failed, with its draft. Nothing
   in the outbox is dropped without the person seeing it. A connection that returns clears the
   backoff. A stopped operation holds back only those on the same target or naming its `local:` id.
   For: one refused edit otherwise parks every later change of the app behind it.
6. **Attachments** upload first as a staged file under its own UUID (`PUT <stage>/<uuid>`,
   `../contract/spec.md` §16 Staged files), then the write names it in a `file` input. The same
   UUID and bytes answer the same stage, so a lost reply is resent, never re-chosen; other bytes
   under it are 409. The action attaches all its stages or none. An expired stage (410) is
   staged again under a new UUID from the client's own copy, which it keeps until the write
   succeeds. Cancelling a draft deletes its stages.
   For: a phone that loses the answer to an upload must not file the same PDF twice, and a private
   page upload has no idempotency.
7. **A web client sends the actions with its session cookie, so every action refuses a body
   that is not `application/json` with 415** (spec §7's CSRF guard), not only the admin routes:
   a cross-site form cannot set that type without a preflight. A bearer-only client does not need
   the guard; a page that drives the §13 routes does.
8. **A save's "saved" outlives the redraw it causes.** It stays until the person navigates.
   For: the send and walk a save starts redraw the view within milliseconds, and a notice cleared
   by any redraw is gone before anyone reads it.
9. **The outbox replays the §13 action, never a private route.** A web client whose online
   writes go to its own private API queues only the writes that have a §13 action with the
   same form, and sends those; everything else says it needs a connection. A write that fails
   online is not queued for the same reason.
   For: a private route has no `Idempotency-Key`, so a create whose answer was lost lands twice,
   and no `If-Match`, so an edit over an older copy overwrites silently.
10. **A file in the outbox is read when it is picked**, and its bytes are kept as an
    `ArrayBuffer` with their sha256, then staged (spec §16) before the action names them.
    For: a handle read later can be gone. The playwright WebKit cannot read a picked file at all
    once its offline switch has been on, and its route also misses a multipart `PUT`; so a harness
    makes WebKit's file actions online with the session cookie taken away (each send waits on a
    401), not under that switch or a route.

### A related command's answer need not be its target kind

An item POST may return a refreshed parent of another entity kind while Location names the new
related record. Keep that answer for reconciliation, but do not insert its body into the target
kind's carried rows: a parent id can collide with an existing target id and silently replace its
displayed fields. Until authoritative sync publishes the changed kinds and tombstones, keep the
last confirmed target copy; the command draft does not establish a newly confirmed target. Entity
creates and ordinary typed field edits retain their own qualified projections. Exercise both a
foreign response id and a colliding id, then cold read before the next walk.

### A pending identity is internal, not a display title

An entity create may accept editable components while its title is computed by the server (a person
form with given and surname inputs and a server-supplied name). Keep the local identity for durable
references, but show a truthful generic pending label in native lists, detail headers and typed
item pickers until a declared title is available. Preserve any title actually supplied in the
public form. Never synthesize a business title from unrelated fields or expose the local UUID as
ordinary product text.

### Freeze a send before attempting it

Persist the resolved target, item-input ids, base revision and form before the first network
attempt. A lost answer may already have committed: retry the same operation UUID with that same wire
content, including after process restart. Do not refresh its base revision or rewrite its payload
from a newer snapshot on retry; the server must recognize the original request. Later operations
may use the preceding accepted write's identity and revision.

Keep an uncertain operation until its answer is reconciled. A transport failure or malformed
success response is not proof that nothing changed remotely, so it must not become a discardable
unsent draft. Retain explicit conflict/current values and require a person's choice for a
replacement operation. Exercise native lost-answer, restart and malformed-success cases.

## What needs the network

AI (classification, proposals, ask), weather, live feeds and Immich-backed photos cannot be
made offline. Their last answer stays, marked with its age; a new request is queued only when
it is a write the person asked for, else the feature says it needs a connection. It never
blocks the rest of the app. Each app keeps a **capability matrix** in its own docs: every
feature, and whether it reads offline, writes offline (queued), or needs the network.

**Every read a carried view makes is carried, kept as interface, or caught.** A constant identical
for every caller is interface and may sit in the shell cache beside the strings; a personal read is
carried or the view catches its failure. The offline check opens a detail, not only the list.
For: a person sheet that also reads the list of link kinds, neither carried nor caught, takes the
whole app down to its crash screen on the first card opened offline, by an unhandled rejection.

## Who owns what

- hmkit: this file, then the contract section, mock-hmc and SDK cases (one PR, before apps).
- hmtrip, hmtree: the revision log, tombstones, idempotency store, `If-Match`, the sync route,
  the PWA's local store and outbox, and the capability matrix.
- hmobile, hmdroid: native stores and outboxes built from the contract text, not from an app.
