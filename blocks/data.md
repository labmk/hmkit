# Data: import, export, erasure, provenance

## Never drop a field an importer produced

A wide nullable table makes loss the *default*: when an extractor hands over a full booking (times,
timezone, coach, every seat and ticket number) and only a time string and a train number reach the
database, nothing writes the column, nothing errors, and the loss is invisible. **Store extracted
values as rows with per-field provenance and confidence**, so "the importer silently dropped it" is
structurally impossible and a re-run after a parser improves is the same code path as the first run.

## A field a machine wrote needs a way for a person to write over it

And the record must say **which of the two wrote what is there now.**

## AN EXPORTER AND AN IMPORTER ARE TWO COLUMN LISTS, AND THEY DRIFT

A `to_json()` that writes a column the `from_json()` does not read makes the **fidelity** format (the
one that exists because the interchange format has nowhere to put it) silently lose that column on
every restore, from the day the column was added. Nothing catches it from either side: both halves
are long and correct in isolation, a reviewer reading the writer sees a complete list, and the
missing name is in the *other* file.

- **The round trip is the only thing that notices.** Export, import, compare the records as VALUES
  with the ids renumbered away. One test, and it fails the day a column is added to one side.
- **Compare the whole record, not the fields you were thinking about.** A comparison that names
  `given`, `surname` and `birth` is a third column list and drifts like the other two.
- **Per format, and only over what that format promises.** The interchange format may drop what it
  has no field for; demanding it back asserts against the spec rather than the code. State the
  promise, and test each format against its own.
- The same shape without a round trip to catch it: a `SELECT p.*` feeding a hand-written `INSERT`.
  See **"Never drop a field an importer produced"** above.

OCR, a model's labels, a geocoded coordinate, an extracted date: every one is a guess that is usually
right, and the ones that are wrong are wrong permanently unless somebody can reach them. A record
with no route that changes it after upload makes a misread caption a record nobody can find, and the
only remedy is deleting the picture. A column that exists so a suggestion can be un-suggested needs
a per-record route to do it ("a suggestion that cannot be un-suggested is one nobody dares turn
on").

**The provenance flag is the guard on every machine writer.** A duplicate merge that copies the
longer OCR text onto the survivor is right between two machine readings and catastrophic over a
human one: OCR emits exactly the noise a person just deleted, so "longer" replaces a hand-corrected
caption every time somebody presses *Find duplicates*. **A machine may write over a machine; nothing
writes over a person.** Write the rule in the code.

Three details:

- **Confirming an unchanged value still records a human.** Reading a caption against the picture and
  pressing save is a statement that it is right; requiring the bytes to differ throws it away and
  leaves the value exposed to the next merge.
- **Empty and absent are different.** `""` clears the field (real when the machine produced a page of
  noise); the field missing from the request means "leave it alone", which lets a form that knows
  about half the record save safely.
- **Editing away a machine's value retracts that machine's claim to it.** If the model's suggestions
  are recorded so they can be undone in bulk, a value a person has already dealt with comes off that
  list.
  For: otherwise "undo the suggestions" looks for something already handled, and "restore" puts back
  what somebody removed on purpose.

**Correcting is usually a wider permission than deleting**, argued separately: anybody who can see it
can correct it; only the owner or an admin can destroy it.
For: a record only its author can fix is a record nobody fixes (the person who knows the right
answer is usually not the one who entered it), and an edit is recorded, reversible and visible while
a deletion is none of those.

## Two export formats, because one cannot do both jobs

- **The interchange format**: old, ugly, universally read (GEDCOM 5.5.1). What leaves for another
  vendor; the receiving program must not argue with it.
- **The fidelity format**: native JSON, carrying everything the app added that the interchange format
  has nowhere to put. What a same-app move or a full backup uses.

Say plainly what neither carries: media bytes are files on disk and travel with the backup, not the
export.

## A DOWNLOAD FILENAME GOES OUT AS LATIN-1, AND `isalnum()` IS A UNICODE QUESTION

A `Content-Disposition` built like this reads as careful:

```python
safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in name)[:60]
```

`"П".isalnum()` is **`True`**: `isalnum()` asks whether a character is a letter or a digit *in
Unicode*, not whether it is ASCII. The sanitiser leaves the Cyrillic where it was, the header cannot
be encoded to latin-1, and **every export of a tree whose name is not ASCII answers 500**.

- **Header values are latin-1 on the wire.** Anything that reaches a header from user data (a
  filename, a title, a label) is a 500 waiting for the first person who does not type in ASCII.
- **Emit RFC 6266, not a sanitiser**: an ASCII `filename` for anything that cannot read more, plus a
  percent-encoded `filename*=UTF-8''…` that carries the real name. Browsers prefer the second.
  For: a file called `_____.ged` is not an export somebody can find again.
- **`isascii()` is the question you meant.** Write `ch.isascii() and ch.isalnum()` wherever a
  character class stands in for "safe", and read every other `isalnum()`, `isalpha()` and
  `isdigit()` as the Unicode question it is: `isdigit()` is `True` for `٣`.
- **This is not only a download.** Any app whose data is in a non-Latin script meets it wherever a
  value crosses into a header, and an app tested only in English never meets it until a real name
  arrives.

## Erasure, when the data is about other people

A family tree is overwhelmingly personal data about *other* people. Erasing a member's data means
her account, password, email, IP addresses, messages and sessions, **not** her grandmother's birth
date, which is not her personal data and which other members rely on.
For: treating "delete everything about me" as "drop every row I touched" lets one member destroy the
family's shared history.

So erasure is precise, the UI states exactly what goes and what stays, and containers the leaver owns
are handled by case: nobody else has access → deleted with its contents; others do → ownership
transfers.

Provide Articles 15/20/17 as three real endpoints (access, portability, erasure) even for a family
app.
For: "get my data out" and "remove me" are ordinary operations that must not require a developer.

## Reference data

Bundle it, don't call out for it: ~24k stations and ~9k airports compile into a 3 MB SQLite file,
exact, no rate limit, works with the network off. Reverse-geocoding fails on evidence: a station
centroid is surrounded by POIs and returns a restaurant name.

### The NEAREST entry is not the right entry

Resolving a photograph's GPS to the closest bundled city puts every picture taken in Madrid in a
**barrio**: a park is 0.25 km from "Retiro" (population 126,058) and 1.54 km from Madrid
(3,255,944), so the nearest name wins and "Retiro, Spain" is not where anybody says a photograph was
taken. A taxi from the Madrid flat reporting "Salamanca District" reduces to Salamanca, a different
city.

**Rank by significance inside a window, not by distance alone**: take the largest population within
`max(3 × the nearest, 5 km)`. Both terms are needed: the **3×** lets a barrio lose to the city whose
barrio it is, and the **absolute floor** stops a village beside a city being renamed to a city 20 km
off (Fürth, 132k, is 7 km from Nuremberg, 515k, and stays Fürth, which a "biggest within 30 km" rule
gets wrong).

**And a cap, past which the answer is NOTHING.** A stored key means *this thing belongs to this
place*; the nearest name 200 km away is not that, and a wrong pin is worse than an empty field.

**Check what the pass PRODUCED, not the code.** The code does exactly what it says; the distribution
of the derived value is the only place this fault is visible. Count what came out and read the names.

## A DERIVED INDEX NEEDS A TRIGGER ON EVERY TABLE THAT FEEDS IT

An FTS5 search index declaring `ocr_text`, `tags`, `categories` can have two columns empty for the
life of the feature, so searching by a tag name never matches. This generalises to any denormalised
index, materialised view or cached aggregate:

- The insert trigger computed the tag list **from the join table at the moment the parent row was
  inserted**, and the application inserts the parent first and its tags second, so the trigger ran
  against zero tags and faithfully indexed the empty string.
- Nothing watched the join tables. A tag attached after the row exists, i.e. **always**, reached the
  index only if some other watched column happened to change later.

**Enumerate the tables whose contents the index depends on, and put a refresh trigger on each of
them.** A trigger on the parent alone covers exactly the columns that live on the parent.

**Write ONE definition of the indexed text, used by every trigger and by the backfill.**
For: the same GROUP_CONCAT expression pasted into three places lets one drift unnoticed.

### A reconcile pass has THREE cases, not two

A startup backfill must handle *missing* rows (a parent stored before the index existed), *orphaned*
rows (a row for a parent since deleted) and **stale** rows (content no longer matching its source).
Stale is not hypothetical: it can be every row, and fixing the trigger alone repairs new writes and
leaves the whole existing archive unsearchable, silently, forever. **Whenever you fix what an index
stores, the same change repairs what it already stored.**

## A field nothing writes is a rule nothing has tested

A column that drives a real layout rule (`union_.divorced`: the ex-spouse is drawn to the LEFT) and
that the importer never sets means every imported file arrives with the flag unset, the rule never
runs against imported data, and nothing fails: the column has a default, the layout has a sensible
branch for `false`, and the tree looks fine.

**When you add a column that some other subsystem reads, add it to every writer in the same pass,
importers first, because they are the writer nobody remembers.** A fixture built to a shape (it
contains divorces) finds this; one built to a size never will.

## NULL is not a value two records can agree on

Flagging a person as a probable duplicate when another record shares their name and birth year lit
46 of 207 people and not one was a duplicate: 8 recorded as `сын`, 4 as `дочь`, 3 as `реб.`,
different children of different families sharing a placeholder name and a missing birth year. Two
unknowns were matched as if they were an agreement.

**A match key made of fields that are frequently absent matches absence.** Require the
discriminating field: a collision needs a birth year (46 to 0, and a person entered twice from two
imports still matches wherever the year is known). In SQL the trap runs the other way (`NULL = NULL`
is never true, so a uniqueness constraint silently permits duplicates); in a dictionary key it is
worse, because `None` compares equal to itself and the collision is *created*.

**A flag nobody counts is a flag nobody has checked**, and once it is on screen it has to be worth
reading.
For: a warning that is always lit costs you the warnings that are real.

## An invariant belongs at the funnel, not at the call site that noticed it

`people.consolidate()` collapses two readings of one journey into one row per traveller (the
passenger list knows the names, the wallet passes know name *and* seat, and the null-safe uniqueness
check correctly stores `(Mikolas, no seat)` and `(Mikolas, 27A)` as different rows). Written while
fixing a **merge**, it was called only from the merge path; two readings landing on **one** record
produced no merge, so a flight listed one passenger three times:

```
MIKOLAS NOVAK
MIKOLAS NOVAK — seat 27A
1 unnamed: seats 27A
```

The algorithm was right in every line and never ran. It is called from `attach()`, **the only
function that writes that table**. Same shape as tree membership living in the routes: two of the
four endpoints that create a person set it, and a person created by the other two is invisible in
every view.

**An invariant goes at the narrowest point every writer must pass through, and the test asserts it
WITHOUT calling it.** If a regression test has to invoke the enforcing function itself, it tests the
algorithm, not the invariant.

**The tell:** a function whose call sites you can count on one hand, enforcing a property of a table
that many things write. Grep for the callers before trusting that a rule holds; "there is a function
for that" is not the same claim.

## A wall clock is not an instant, and two of them are not a duration

A ticket states two local times, one in each city. Subtracting them is right only while both are in
the same zone, and nothing about the arithmetic says otherwise: you get a number that looks like a
duration and is wrong by the offset between the two places. Frankfurt 14:50 → Tashkent 00:10 next
morning prints **9h 20m** for a 6h 20m flight, and Tashkent 09:40 → Frankfurt 13:35 prints **3h 55m**
for 6h 55m. **The short one is the more dangerous half**: nine hours to Tashkent invites a second
look, four hours does not.

The rules, in order:

- **Store the zone beside every local time** (`start_local`+`start_tz`, `end_local`+`end_tz`) and
  keep displaying the wall clock. The zone is how long something takes; it is never what the reader
  is told the time is, because the departure board says 14:50.
- **Fill the zone from reference data**, not from the document alone: an airport or station code
  already carries its IANA zone, so the enrichment that resolves the name resolves the zone.
- **Both sides or neither.** With one zone missing there is nothing to convert against, and assuming
  the unstated side matches the stated one invents exactly the offset you are trying to remove. Fall
  back to the clock difference.
- **In Python, convert BOTH to UTC before subtracting.** Two aware datetimes that share a `tzinfo`
  object are subtracted with the tzinfo *ignored* (the documented intra-zone rule), so a night train
  leaving at 01:00 CET and arriving at 05:00 CEST comes out as four hours instead of three. Two
  different zones work; one zone is the case that silently does not.
- **A recurrence rule's `UNTIL` is UTC, and the expansion runs on wall clocks.** RFC 5545 requires
  `UNTIL=…Z` when `DTSTART` has a zone, and every calendar sends it; dateutil refuses a UTC `UNTIL`
  against the naive local start a wall-clock expansion uses ("must be specified in UTC when DTSTART
  is timezone-aware"), so validating rules that way refuses every such import as "not understood".
  Store `UNTIL` in UTC; convert it to the item's wall clock only for the expansion.
- **A view that shows dates draws occurrences, never the rows.** A recurring event's row carries its
  first date only; placing rows by `dtstart` shows a timetable accepted until July in its first week
  and the data looks lost. Every calendar, agenda or wall asks the server for the occurrences of the
  period it shows; the row list is for editing.
- **Fix it in the model, not in the renderer.** Put the duration in `Entry.duration` and one
  `duration_text()`; the proof it landed is that every renderer (card, digest, bot picture, printed
  kit) moves together in one test.
  For: four renderers each with their own copy of the same six lines leave a fix in one contradicted
  by the other three.

## A PICTURE DERIVED FROM A PHOTO MUST APPLY ITS ORIENTATION, AND A FIXED ONE NEEDS A NEW URL

A phone stores the sensor's pixels plus an EXIF tag saying "rotate 90". Every derived copy
(thumbnail, scaled rendition, transcode) is re-encoded, and the re-encode drops the tag: unless the
rotation is applied first, the copy is sideways **and carries nothing that says so**, so every client
draws it wrong, while the original looks right wherever the viewer honours the tag.

- **Apply it before resizing, in every generator**: Pillow `ImageOps.exif_transpose(img)`. One missed
  generator is enough (transposed transcodes and renditions, sideways 200 px thumbnails). A video
  still from ffmpeg is already rotated.
- **Fixing the generator mends only new files.** Remove the affected copies once (read each
  original's header, `getexif().get(0x0112, 1) not in (0, 1)`), record that the pass ran, and let the
  normal regeneration rebuild them.
- **A derived file served `immutable` needs a new URL when it is rebuilt**: a version query
  (`thumbnail?o=1`) in every URL the app hands out, page and API both.
  For: otherwise a browser and a native client keep the sideways copy for the cache lifetime.
- Test: a JPEG of landscape pixels with Orientation 6 must give a portrait thumbnail.
