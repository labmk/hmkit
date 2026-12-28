# Backup, from inside the app

The server-side half (restic schedules, retention, the read-only `/host_root` mount) is
`../guardrails.md` §7 and `hm/docs/backup-model.md`. This file is what the *app* must do so that
the server-side half can save it.

## Two directories, and nothing else

`/config` (operator-dropped language files) and `/data` (SQLite + WAL, media, inbox, logs,
backups). **Nothing of value lives in the image.** Restoring is "put those two back and start the
container".
For: that makes the external backup a one-line job.

## A hot copy of SQLite is corruption

In WAL mode recent commits are in the `-wal` sidecar, and a plain `cp` during a write yields a
database that opens fine and is missing or corrupting the last transactions, silently.

The app takes its own snapshot through **SQLite's online backup API**, which is consistent while
writers continue, and restic snapshots that file as well as the live one.
For: the external backup cannot do it correctly on its own.

## The internal backup: on request, never on a timer

The app takes a snapshot when it is asked to and at no other time (contract 1.3, `contract/spec.md`
§8). HMC asks (`POST admin.backup`) and then runs zerobyte for the app's directory, in that order.

For:
- One caller doing both removes the ordering bug. A timer in the app and another in restic only
  line up if somebody lines them up by hand: a 03:00 snapshot against a 02:00 restic run puts a
  copy 23 hours old off the box.
- A schedule per app is N places to look. HMC records the last success per app in one list.

What stays the app's:

- **The snapshot itself**, WAL-safe, written under a temporary name, fsynced and renamed into the
  `snapshots` directory before it is reported.
  For: the caller starts restic on that answer, so a success for a half-written file is a corrupt
  backup with a green tick.
- **A name that is unique, listable and never reused.** Two snapshots in one second need a suffix.
  The pattern that lists, prunes and resolves an `id` must match the suffix. The next suffix is one
  past the highest present, never a freed one. The list sorts by mtime, not by name.
  For: a pattern that stops at the seconds writes a `-2.zip` that is never listed, pruned or
  downloadable; a reused `-2` sorts as the oldest of its second and is deleted as it is written.
- **Run-now in the admin UI**, and the list, download and delete in the admin API.
  For: a backup you cannot fetch without shell access is a backup the household does not have.
- **Short retention** (keep 3 by default), pruned after a successful snapshot, never before. The
  history is zerobyte's retention.
  For: two policies over one set of files is one too many.
- **The snapshot before a pending migration** (`architecture.md`), outside the retention count.
  It is the rollback, triggered by the upgrade, not by a clock.
- **The CLI entry**, an operator's tool for taking one snapshot by hand (before a manual move, with
  HMC away); it is not a way to run the app without HMC, and the app ships no timer for it.

**Migrating an app that has a timer:** the timer keeps running until the app adopts contract 1.3
and is managed; then it goes, in the same release that adds `admin.backup` and `storage`. The "take
one at start when the newest is older than a day" catch-up goes with it: HMC sees a missed night in
its own record.

**The timer's own snapshots stay in the list.** They carry no trigger in their name, and the
contract's four words have no "schedule": report them as `cli` (the nearest of the four) and a
pre-migration copy under its old tag as `migration`, and keep the listing pattern matching the old
names, or retention never prunes them. Put the trigger in the new name
(`<app>-<stamp>[-N]-<trigger>.db`) when the archive has no manifest to carry it.

## Restore is part of the feature

**A restore that has never been run is not a backup.** Exercise one, and record the result where
the next person will look (`hm/docs/backup-model.md`). The app's own archive is the same:
importing it back is a supported path.

- **Read a snapshot as `file:<path>?mode=ro&immutable=1`.** A snapshot made by the backup API from
  a WAL database is itself in WAL format, and a plain read-only open creates `-wal` and `-shm`
  beside it, in `backups/`, where restic carries them. Immutable also hides a WAL write never
  checkpointed, which is right for a file nothing writes.
- **No snapshot of an instance nobody has set up.** A fresh install's first daily snapshot is of an
  empty database, and on a host being rebuilt it sorts above the snapshot put back to restore from.
  Skip the snapshot until the first admin exists.
- **Check the file whole before the first write**: SQLite header, `integrity_check`, the app's own
  tables, at least one admin who could sign in. Then copy it in with the backup API, under the lock
  the first-admin path takes.
  For: the copy replaces the whole database, so an account created between the check and the copy
  is erased without a word.
- **A key that others trust comes back with the database.** A signing key whose public half other
  programs hold (HMC's JWKS in every deployed app, a session or link-signing key) lives beside the
  data, not in it. Restore the key with the data, start only on the restored key, and have the
  restore say who trusts a key it does not have.
  For: restoring the database alone makes a new key, and everything that trusted the old one
  refuses the restored instance with 401, silently.
- **Prove a restored copy by its user tables, not its FTS5 shadow tables.** Compare rows per table
  for every table except `<x>_fts_data` and `<x>_fts_idx`, and compare the FTS table itself against
  its source (`memes_fts` = `memes`).
  For: those two are FTS5's segment storage; an app that refreshes its index at start writes new
  segments for the same rows, so a good copy reads as changed.

## Off-box

Anything whose loss is unacceptable needs a copy that is not on this machine. State plainly in the
app's docs what is covered and what is not.
For: originals moved to a new path existed in one copy until the backup was told the path.
