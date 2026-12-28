# Frontend and backend, and where the rules live

## The split

**The backend owns the model, the invariants and the authorisation. The frontend owns nothing
that matters.**
For: an app has or will have more than one client (web UI, Telegram bot, offline package,
admin/CLI), and a rule implemented in a form handler is a rule the other paths do not have.

**Invariants live in the model, not the routes.** Example: tree membership belongs in
`tools.add_person()`, with the *relationship* supplying the tree (`inherit_trees()`), so no caller
can omit it. **If a caller can forget it, it is in the wrong layer.**
For: membership bolted onto 2 of the 4 endpoints that create a person yields people who belong to no
tree, created and returned successfully and invisible in every view, because every view scopes on
membership.

## Which shape of frontend

| | Server-rendered HTML + small JS | SPA |
|---|---|---|
| Use when | the subject is documents, lists, forms | the subject is a canvas, map or live graph |
| Example | hmtrip | hmtree |
| Buys you | works with JS off, no build step in the app, cheap pages | direct manipulation, client-side layout |
| Costs you | no rich direct manipulation | a build step, hydration, a bigger cache story |

Both are correct choices; picking the SPA *by default* is not. Server-rendered pages are readable
and submittable with JavaScript disabled, and dialogs degrade to inline blocks.
For: a flaky phone connection then degrades instead of breaking.

## Rules

- **The API is the contract.** If the web UI can do it, a client without a browser can do it too.
  For: data repair through the admin API rather than by hand-editing SQLite is possible only when
  the API is complete.
- **Never move authentication into the reverse proxy.** State this in code.
  For: with a Cloudflare Tunnel, WAN arrives on `localhost` and never traverses Traefik, so proxy
  middleware protects the LAN half only.
- **Jobs are rows, not a queue service.** An asyncio worker plus a `jobs` table; every job
  idempotent and re-runnable, so re-extracting a corpus after a parser improves is the same
  mechanism as the first run. No Redis, no Celery at family scale.
  **Whatever consumes the input (archive the file, delete the message, ack the update) runs after
  the job succeeded, never when it is queued.**
  For: archiving on queue silently archives documents nobody read when a model is down.
  Queue the job only once the input holds still (size and mtime unchanged for 5 s; a one-second
  sleep loses to a slow SMB copy), with a key that includes that signature, so a replaced file is a
  new job and the same file is never two.
- **The frontend build lives in stage 1 of the image.** Node never lands on the host.
- **One job per container**: web, poller and tunnel are separate.
  For: a wedged long-poll against a third party cannot take the UI down.

## Two arguments of the same type fail silently: close the set

`has_module(name, key)` takes two strings. Swapped, an unknown profile resolves to the default and
the profile's own *name* is asked against its module list, which is False every time: **the feature
is off, everywhere, with nothing said.** Nothing catches this: not types (both are `str`), not a
linter, not a test of the function, not the caller, because a plausible False is exactly what a
gate returns when the answer really is no.

**Close the set and raise on a member that is not in it.** A frozenset of every legal module name
turns a swapped call into an exception at the call site, with the known names in the message. One
constant removes a whole class of silent nothing.

Generalised: **any helper taking two arguments of the same type where one has a known, closed range
validates that one.** Ordering, id-versus-name, source-versus-destination are the same shape.
Prefer keyword arguments at the call site where the language allows it.

The companion failure is the control that gates on a name nothing declares: a nav that hides one
button by id and draws the rest regardless; or, gating every button from a table, adding `upload`
to it hides the upload button on **every** deployment, because uploading was never a module. A
test that every name the UI gates on is one some profile declares catches both directions.

## Two routers claiming one path fail silently

Two routers declaring `POST /api/admin/import` under the same prefix: FastAPI resolves a duplicate
path by **registration order** with no warning, no startup error, nothing in the logs, so the first
registered answers every request. Both halves are correct and the wiring between them does not
exist. In any framework that mounts routers by prefix a collision is not a conflict, it is a
shadowing.

- **Give each feature its own namespace** rather than hanging verbs off a shared prefix
  (`/api/admin/backup/`).
- **Test the round trip through the ROUTE at least once**: post the export route's own output at the
  import route, and assert against the symptom, not the status code.
  For: a module test cannot see a route that belongs to somebody else.
- **Walk the mounted routes and refuse a duplicate.** One check for the whole app. **Assert the walk
  found something before asserting what it found.**
  For: an included router is not a plain route object, so a naive walk counts a fraction of the
  routes and reports zero duplicates while the duplicate is there.

## Storage

SQLite in WAL mode plus originals on disk, for five users. Postgres is ceremony. Two consequences
that are not optional: a hot `cp` of the database is corruption (see `backup.md`), and all durable
state sits in **two directories** so that a restore is "put these back and start it".

### `create_all` is not a migration

SQLAlchemy's `create_all` (and every "create tables if missing" helper) creates missing *tables*
and never touches an existing one. The first added column works on a fresh test database and is
absent from the live one, and the failure is a query error weeks later, far from the change. The
shape that works costs one small module:

- **Number the schema with `PRAGMA user_version`** and keep an ordered list of steps; run every
  step above the stored number on start. A fresh DB and an old one take **the same path**: freeze
  the schema already shipped as step 1 (`CREATE TABLE IF NOT EXISTS`, dumped from the live
  `sqlite_master`) and never edit it or any shipped step again.
- **A test builds a DB from the steps alone and compares it to the models.**
  For: "forgot the migration" becomes a red test, not a production error.
- **Run each step in an explicit `BEGIN IMMEDIATE` on a plain `sqlite3` connection opened with
  `isolation_level=None`**, before the ORM opens the file.
  For: Python's `sqlite3` does not open a transaction for DDL on its own, so through the driver a
  failed step leaves half its tables behind with the version unchanged, and the next start trips
  over them.
- **Snapshot before a pending migration** (tagged, outside the retention count; it is the
  rollback) and **refuse a DB newer than the code**.
  For: an old image over a migrated file writes rows the new columns do not expect; a downgrade is
  a restore, not an accident.
