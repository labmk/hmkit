# Carrying an app's state out and back in

**The scenario, and the only one that matters here:** back up → export → redeploy → import → carry
on.

Restic protects the data against loss. **This is a different job.** A restic snapshot is a copy of
files on one host, restored by an operator with the repository password and a shell; an export is
one file a person can download from the app, keep on a laptop, and hand back to a fresh deployment
that has nothing. The first answers "the disk died"; the second answers "I want this somewhere
else", "I want to try an upgrade" and "I want to leave", and the third makes the other two
trustworthy.

## What an export is

**One file, downloaded from the admin page, that a fresh deployment accepts.** Not a directory, not
a repository, not something needing a tool.
For: the person holding it may be restoring precisely because the machine that made it is gone.

It contains:

- the **database**, taken WAL-safely (`VACUUM INTO` or the backup API, never `cp` of a live file: a
  copy that omits the `-wal` opens perfectly happily and is missing the most recent writes)
- the **stored files**: **included by default; leaving them out is the deliberate act.** An index-only
  export stays useful for moving a deployment to a box that already has its storage, and for
  testing an upgrade, where somebody has decided, which is when a flag should be typed. **Say which
  one a file is in its name.**
  For: an export without the media is a copy of the INDEX to an archive that no longer exists, and
  nobody finds out until the day they need it; a default that silently produces less than a backup
  is the wrong default however convenient, and somebody with three files on a laptop a year later
  needs to know which is the backup without opening it.
- a **manifest**: the app, its `VERSION`, the profile or deployment shape, the schema state, when it
  was taken, and what it does *not* contain
- **nothing derived**: thumbnails, embeddings, search indexes and model weights are rebuildable, and
  shipping them can multiply the export several times over (CLIP weights alone are 582 MB against a
  207 MB archive) for no recoverable information

## What an import must refuse, and what it must not

**Refuse a newer export than the running build.** Compare `VERSION` in the manifest and say so
plainly.
For: a file written by a later version can contain columns and shapes this one has never heard of,
and the failure is silent: rows import, fields vanish.

**Refuse a different app.** The manifest names it.
For: an export from another product must not be half-imported before anybody notices.

**Do not refuse an older export.** Accepting one is the point; the schema migrations the app runs at
boot make it possible.

**The modes an import offers follow the OWNERSHIP GRAPH, not preference.** Merging two archives
asks questions an import cannot answer on its own (a colliding id, a duplicate picture, the same
username with a different passphrase), and how badly depends on what a row owns.
- An item that owns nothing can be merged: insert it without its id, let the database allocate a
  new one, and report what could not be carried across.
- A record that owns children through foreign keys (a trip owns its documents, travellers and their
  seats; a person owns their unions and media) is replace-only, with the reason in the refusal.
  For: merging means rebuilding every link between two archives, and one wrong link attaches a
  boarding pass to the wrong flight, worse than refusing.

**Replacing is confirmed by TYPING, and the default is always the refusal.** Ask once in a dialog,
then have them type the word.
For: replace deletes everything the file does not contain, with no undo, so a confirmation people
click through is not a confirmation.
- The typed word answers *may this be destroyed* and nothing else: it must not become a way past
  the newer-export and wrong-app gates (test that).
- The flag arrives from a form, so a request that omits it must refuse: `confirmed=False` is the
  default in the signature, never `True`.
  For: otherwise a caller that forgot a field empties a deployment.

**A `verify:` for portability is THE DRILL, and it must be a command.** Export from the live
deployment, import into a scratch one, and the row counts match on both sides; also the original
passphrase signs in on the copy and sample media serve their exact original byte counts.
For: a drill that has never been run is a claim; one that has produces numbers you can quote, and
finds what unit tests cannot (a route collision, `blocks/architecture.md`).

**Test the mode through the ROUTE, not only the model.** A page that promises "this REPLACES
everything" and posts a typed REPLACE, over a route that drops the field and a `check()` that
refuses every deployment holding a trip, has two individually correct, individually tested halves
and a feature that cannot work. The round trip is the only place the mismatch exists.

## Three things that decide whether it actually works

**Take the database first, and take it WAL-safely.** Everything else on disk is content-addressed
and will still be there in a second; the database is the only part where "a moment later" means a
different answer.

**Stream it, both ways.** An archive is as large as the archive, and the two ends of it are a
browser and a reverse proxy: a tunnel caps a request body (100 MB on Cloudflare's free plan) and an
upload it cannot finish is worse than one it refuses. Say the limit, and offer the LAN route for
anything above it.

**A restore that has never been exercised is a claim.** Run it: export from the live deployment,
import into a scratch one, and count the rows on both sides (`tools/restore_drill.sh` in hmedia).
Check that the drill itself mounts the right directory: a drill mounting one directory too high
passes or fails for the wrong reason.

## Two backups in the same second must not be one backup

A name built from a timestamp alone (`<app>-%Y%m%d-%H%M%S.zip`) collides, and the second write
**silently replaces the first**: the nightly job and a button press in the same second produce one
file, and the count in the admin list does not go up. **A backup that destroys another backup is
the worst shape this bug can take**, and invisible: every operation reports success.

Suffix on collision (`-2`, `-3`), in the writer rather than trusting callers to be a second apart.
A restore drill that takes two backups in a row and gets the second one back both times finds it.

The general form: **any identifier derived from a clock will collide** (a session name built from
`%m%d-%H%M` is the same bug, one field narrower).
For: "nobody does that twice in one second" is a statement about people and not about cron.

## An interchange format's vocabulary is not the app's wording

Everything above is the app's OWN export, the file it wrote and reads back. An **interchange**
format exists for somebody else's program, which has never seen your app. The test of a line in it
is not "can we read this back" (we wrote both halves) but **"is this the vocabulary the format
defines"**.

A GEDCOM writer that writes the date the way the app displays it (`2 DATE 12.05.1921`, or
`ок. 1890` as a DATE that is not a date in any dialect) round-trips through its own importer, which
is why nothing notices. **A receiving program reads `12.05.1921` as the twelfth of May or the fifth
of December depending on who wrote it, and says nothing either way**: a date filed a month wrong
looks identical to a date filed right.

**Convert into the format's vocabulary, and keep the person's wording beside it.** Both are
required: the wording is what the person typed and the app shows, and a conversion that replaces it
has lost what was recorded. Every format worth exporting has a slot for it: GEDCOM 7 has `PHRASE`,
5.5.1 has a parenthesised `DATE_PHRASE` and a `NOTE`, iCalendar has `X-` properties, JSON has
another key. Find that slot before deciding the wording cannot travel.

**Convert only as far as the data goes.** `ок. 1890` is `ABT 1890` because `ABT` means approximately
and 1890 is written in the text; `до войны` is not a date at all and takes the phrase slot with no
value invented for it. A converter that fills in a plausible day is the same failure as a parser
that reads `1910` as 1 January 1910, arriving from the other end.

**Carry a value the format already accepts straight through.** A text stored as `FROM 1914 TO 1918`
because the app could not parse it is a valid GEDCOM period; wrapping it in a phrase demotes a date
the receiving program understood.

**The two directions are one table.** One module owns both (`backend/dates.py`).
For: a vocabulary split across a reader and a writer drifts, like an exporter and an importer
holding two column lists.

## Rules

- **One file, from the admin page, with no tool needed to read it back.**
- **WAL-safe database copy**, always. Never `cp` a live SQLite file.
- **A manifest naming the app, the version and what is absent.**
- **Nothing derived** goes in the export.
- **Media is IN by default**; an index-only export is a deliberate flag and
  says so in its filename and its manifest.
- **A machine-readable manifest, not only a prose one.**
  For: prose cannot be CHECKED, and the refusals have to run before a byte is written.
- **Remove the stale `-wal`/`-shm` before the new database lands.**
  For: left behind, SQLite reads them against the replacement, the same silent corruption a
  WAL-safe copy exists to avoid, from the other direction.
- **Write beside, then rename.**
  For: a half-written database at the live path is an app that starts and answers wrongly; a rename
  is atomic, so the deployment is the old one or the new one and never a mixture.
- **Refuse a member whose path escapes the store.** An import takes a file from a person.
  `ZipFile.extract` sanitises; a hand-written stream copy does not.
- **Names built from a clock collide** — suffix them, in the writer.
- **Newer refuses, older imports**, and the reason is said in words.
- **Empty deployment only**, until merging has been designed on purpose.
- **Exercise it on a schedule**, not once at the end.
  For: a drill that has not run since the schema changed proves nothing about today.
- **Say what it does not protect against.** An export is not an off-site backup, and a person who
  thinks it is will not have one.
- **An interchange export is written in the FORMAT's vocabulary**, never the app's display wording,
  and the wording goes in the slot the format has for it. Round-tripping through your own importer
  proves neither.
- **Convert only as far as the data goes**, and pass a value the format already accepts through
  untouched.
