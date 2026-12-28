# Administration: the surface and the levers

**The page itself is `../ui/admin.html`**: canonical section order (health → people → content →
recent activity → backups → logs → repair), ordered by what an operator opens the page to find
out, worst first. Vendor the structure, fill in your own fields.

**Every section is a fold, and every person is a fold inside the People section**: one scannable
line each, opening to their form. The rule, the counts that make a closed page readable, and what
starts open: `settings.md` → "The fold". The markup and the `<details>` trap:
`../design/primitives.css` → "FOLDS".
For: it is the longest page an app has, it grows with the household, and it is read far more often
than it is used; folded, the summaries alone answer "is anything wrong".

## Managed only: no Administration page, the app's menu is HMC's

**An app keeps Account and its working screens, nothing else** (contract 1.71). Reset, imports, a
bot's chat approval, duplicates, bulk edits, reports, jobs, translations and status are menu nodes
the app declares (`menu` in its document, spec §4 Menu *An app's own nodes*), and HMC draws them
under Settings › Apps › app, proxying each call with the governor's token. Not a link into the app.
For: the household is administered in one place, and a link is a second door that has to be
secured, styled and kept working on its own.

- The menu route and every route it names take the governor's token and refuse a person's (403);
  HMC has already checked that the person is its admin. Write `X-HM-Actor` into your own record of
  who did it; it is never authority.
- Ids are the app's own (`reset`, `telegram/chats`), paths its own routes. No `settings` node (that
  is HMC's Configuration) and no `poll`: a long job answers at once and shows in a `resource` of
  jobs or a `log` node. A job that waits on a model also says, in its facts, its phase, its call
  n of m and the time so far, and a failure its reason; each step goes to the app's own log, not a
  menu node. For: a model call in flight looks the same as a stuck one, and a per-step log node is
  opened once and never again.
- An upload is a form `file` input, sent as multipart (the file under its key, every other value in
  a `body` part).
- Check `confirm` and a file's type and size on your side too: HMC checks first, the app again.
- A read answers within HMC's 5 s menu bound, whatever it asks behind it: call outside services
  (model providers, a bot API) at once, each with a deadline under that bound, and show one that
  did not answer as `no answer` instead of waiting. Four providers asked in turn at 10 s each hold
  the read when one is unreachable, and `contract-check` times out.
- A form built from your data when HMC reads the menu (one input per row: a `set` per trip, a
  `bool` per chat) applies only the keys its body carries, and only the rows it showed. A bad key
  or value is a 400 with nothing written.
  For: HMC keeps the menu it last read, so a row added since has no key, and treating an absent
  key as "none" revokes it unseen; a row the form never listed (a Telegram-only sender) is not the
  form's to remove.
- Remove the Administration tab and the routes behind it in the same release that declares the
  nodes. `contract-check --gov-token` walks the menu and every read it names.

The sections below describe the page an app had before the menu. An app under HMC has no such
page, so they stand as the inventory of what an app's menu should cover, in the same order.
**There is no break-glass local admin sign-in** (contract 2.0, `accounts.md`): HMC is the one way
in, and a person who cannot reach HMC is HMC's to recover.

## Two surfaces, and the bug that proves the split

**`/admin` is the instance. `/settings` is you.** Anything a person should control for
*themselves* (two-factor, for one) belongs in personal settings even when an admin can also see it.
For: two-factor only under `/admin` means an ordinary family member cannot enable it, and the sole
administrator experiments on the account that can lock everyone out.

## What the admin surface must show

The baseline:

- **Users**: who exists, role, last seen, and who is currently **locked out** (with the ban list
  and a way to clear one)
- **Content counts**: rows per table, storage in MB. Cheap, and the first thing that tells you
  something is wrong
- **Recent activity**: the last N writes, which turns "something changed" into "who"
- **Backups**: list, run one now, download one, delete one, and the schedule (`/api/admin/backup*`)
- **Logs**: readable in the UI so diagnosing does not require shell access; shown in the
  log box (`ui.md`: Copy top right, level filter)
- **Ops / health**: the same facts the monitoring sees, in the app's own words
- **Records repair**: edit, merge, delete, detach at the record level

## Repairs go through the app

Repair data **through the app's own admin API**, not by hand in SQLite. If a repair is not
expressible through the API, the missing endpoint is the bug.
For: the app knows the invariants (membership, provenance, cascade), a `sqlite3` shell does not,
and a hand-repair leaves no audit trail and cannot be tested.

## One out-of-band lever

There is exactly one thing the web interface cannot do that the host can, and it is documented:
**recovering an administrator who has locked themselves out.** Example:
`podman exec hmtrip-app python3 -m app.recover <user> [--password NEW]` clears two-factor and
optionally resets a password.
For: a sole admin who has lost their phone cannot sign in, and nobody else has the authority; shell
access to the box is the right level of authority for that job.

Rules for the lever: it never prints or reveals existing credentials, it lives in the image (so it
is always the right version), and it is the *only* one; every other admin action stays in the API.

## Resetting data: a declared part, never without the snapshot

Contract `admin.reset` (`contract/spec.md` §15). An app may offer to **empty a declared part of its
data**. The undo is the snapshot taken a moment before, and the app checks for it itself rather
than trusting the caller to have taken one.
For: re-importing is often cheaper than repairing, and a source experiment leaves rows that are
easier to drop than to fix.

- **Scopes are declared, not free-form.** `all` plus the app's own (a source, a kind of record).
  Accounts, people, settings and snapshots are in no scope: after a reset the app still signs in
  and still knows who governs it.
- **The fold** ("Reset data", fold pattern, admin only, web only): a scope picker that shows each
  scope's **counts now**, the app's id typed to confirm, then the snapshot, then the reset. The
  result names the snapshot it can be restored from. The counts on the closed summary are the
  current totals, so nobody opens it to learn how much is there.
- **One transaction per scope**, dependent rows included; owned files removed after the commit.
- **Not on the phone** and not by the governor's own token: a reset is one person's decision and
  the audit line names them.

## Bulk operations

A long list with a filter, checkboxes and a row of verbs. Five rules; each prevents destroying
something nobody asked to destroy.

- **Send IDS, never "everything matching the filter."** The list is what was on screen and ticked.
  For: the server evaluates a filter at a different moment from the one the operator was looking
  at, so "delete all 4,000 matches" can delete something that arrived between the search and the
  click.
- **The selection must survive a re-render.** Hold the ids in a `Set`, not in the DOM. Clear it
  when the page is *entered*.
  For: the list reloads after every action and every keystroke of the filter, so "delete the thirty
  I ticked" becomes "delete the twelve still on screen"; a set of ticks that outlives a navigation
  is a delete waiting to happen.
- **Report what it DID, not what it was asked.** Hiding thirty of which twelve were already hidden
  affected twelve. Name the ids that were not found, too.
  For: echoing the request back is a number the operator cannot check.
- **An "add to X" verb ADDS.** Never replaces. Skip the rows that already have it rather than
  re-inserting.
  For: a bulk action that silently unfiled everything else is data loss dressed as a convenience,
  and a membership table with a composite primary key turns a re-insert into a 500.
- **Cap the batch** in the schema (`max_length`), so one request cannot be asked to walk the whole
  archive.

The filter is **`LIKE`, not the full-text index**: it matches a fragment in the middle of a
filename, which a tokenising index cannot do. Lower-case both sides.
For: SQLite's `LIKE` is case-insensitive for ASCII only, and OCR text is not ASCII.

## Hidden is not deleted, and the admin list is the one screen that sees it

A moderation state (hidden, quarantined, archived) is worth having only if it is honest in both
directions.

**Hidden must be hidden everywhere.** Enumerate the routes that can reach the object before you
write the filter (list, random, get, file, thumbnail, search), write **one** predicate and pass
every query through it. Hiding something from the grid while leaving it readable at
`/api/thing/<id>/file` is not hiding it.
For: a rule applied to four of six routes is quietly contradicted by the other two.

**404, not 403.** For: a 403 confirms the id exists and that something is being kept from this
reader, which is the fact the hiding is about.

**The admin list still shows it,** marked, with the way back. A hidden thing that is hidden from the
person who hid it has been deleted, badly.

## Roles

`admin` and `user`, plus **membership as a separate relation**. An admin is not implicitly a member
of every trip or tree: they can administer the instance without appearing inside someone else's
itinerary.
For: one household runs one instance without everyone seeing everything.
