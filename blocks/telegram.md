# Telegram as an input, not a control panel

A bot is the cheapest good phone client: the documents are already there, sharing to a chat is one
tap, and there is nothing to install. It is also the easiest thing to over-build.

## Keep it minimal

- **Receive, process, reply. That is the whole surface.** A bot is a long-poller with a couple of
  read-only verbs; it is not ChatOps and never a way to run things on the box. Anything that
  executes belongs behind the separate, allowlisted ChatOps service with its own confirm tokens.
- **The bot is a plugin of the instance** (`plugins.md`, contract 2.12): the token, the off
  switch and the approved chats are the app's plugin values, set by the admin in the app's
  Plugins nodes; nobody links a chat from Account. A file a bot receives is posted to HMC as a
  receipt, so the upload ledger sees it.
- **"Off" is a switch that keeps the token, and every Telegram call goes through it.** Use one
  `bot_token()` that every call site uses, returning nothing while off (e.g. `<APP>_TELEGRAM_BOT=off`).
  While off, the poller keeps its heartbeat, so liveness stays green.
  For: a stored `is_enabled` nobody reads, or clearing the token (a credential re-entered by hand),
  does not turn a bot off; a switch checked only by the poller still lets replies and reminders
  through.
- **No menu of ten verbs.** Infer the intent from what was sent (a file, a photograph, a question)
  and ask only when genuinely ambiguous (a ticket versus a holiday snap).
  For: a menu is a list of things to get wrong.
- **Run the poller in its own container.** Same image, a second container in the pod with its own
  command, and the web container told by an environment switch **not** to poll (one consumer per
  token, below).
  For: a wedged long poll against a third party must not take the web UI down.
  Moving it out breaks three things that worked by accident in one process:
  - **A save in the web container cannot reach it.** "Restart on save" (below) becomes "re-read
    the token from the database on a short timer (30s) and restart when it changed".
  - **The instance policy has to travel with the token.** Extraction runs where the message
    arrives, so an admin switch such as "hosted models off" that only the web process reloads is
    never heard by the poller. Reload settings and policy together, and read the row *before*
    resetting the in-memory copy, or a message handled mid-reload sees the defaults.
  - **Only one container migrates.** The poller waits until the schema version reaches the latest
    instead of running the migration.

  Its liveness is a **heartbeat file touched only while the poll loop is cycling**, not "the
  process exists".
  For: a wedged `getUpdates` is exactly a process that exists.
- **One `getUpdates` consumer per token.** Senders are unlimited, pollers are not: a second poller
  on the same token breaks the first. Each polling service needs its own bot, stated next to where
  the token is stored.
- **The token is in every request URL, so redact it at the log formatter.** The Bot API puts it in
  the path (`/bot<id>:<secret>/getMe`); `httpx` logs each request URL at INFO, and an
  `HTTPStatusError` repeats the URL in its message, so a failed poll logs it again through
  `logger.exception`. Silencing `httpx` is not enough: **redact at the log formatter**, the one
  place every line passes, with a pattern for `bot\d+:[A-Za-z0-9_-]{20,}`. A plain script that
  writes exceptions to stderr leaks it too (`requests` copies the URL into a connection error):
  wrap `sys.stderr`. A token that was logged is a token to rotate with BotFather, not one to delete
  from the log.
  **The scrub's own test uses a synthetic token** such as `123456789:AAAA...` (30+ url-safe chars),
  which matches the same pattern.
  For: a live token as the test sample sits in git history, where it is rotated, not removed.
- **A token set at runtime restarts the poller on save.** Start, stop and restart are one function,
  called at startup and by the save.
  For: a poller started only at boot makes a saved token do nothing until restart, and every
  symptom reads "the bot is quiet".
- **The bot wears its app's icon.** When the poller first sees a token (enroll, or the first start
  of a release for a bot connected before), call `setMyProfilePhoto` with the icon as a 512 px JPG,
  a static photo uploaded in multipart as `attach://<name>`, and keep `<token sha>:<photo sha>` in
  durable state so the same token and photo are not sent again; a refusal leaves no mark and is
  asked again at the next start. Ship the JPG beside the icon; Telegram takes no SVG or PNG here.
  For: each upload adds to the bot's photo history, and a bot named after an app that wears
  Telegram's default looks like someone else's.
- **A webhook address is derived from the public URL on every start, never stored.** Store only an
  explicit override; compute the rest from `PUBLIC_URL`, so a move is one restart. The same holds
  for any address an app hands a third party to call it back.
  For: a stored `webhook_url` re-registers the old hostname after the app is mounted under HMC
  (`PUBLIC_URL=https://hmc.../<app>`), and Telegram answers `530` to every update while the pod
  reports healthy.
- **Linking a person is a one-time code in a deep link, redeemed in a private chat.** The web app
  issues a random, single-use code with a short life, the person opens `t.me/<bot>?start=<code>`,
  and the bot binds *that* chat to the account that asked. The code is the whole authorisation, so
  refuse it in a group (whoever pasted it last would decide whose data the group feeds). Never
  tell people to link "in Settings" before that page exists.

## One chat is one thing

**A chat maps to exactly one subject**: one trip, one household, one project. Membership of the
chat *is* the authorisation decision, so the web path's "which trip does this belong to?" does not
arise. Senders are created on first message and attached to that subject.

A basic group that becomes a supergroup changes its id, and every send to the old id fails. Follow
the migration (`migrate_to_chat_id` comes back in the error) rather than waiting for someone to
notice.

## Answer once, not twenty times

**Batch the replies.** A run of messages is answered when the chat goes quiet, with one digest:
what was filed, and what the thing looks like now. Build the digest as a function the tests can
call without a bot token; the same function answers an on-demand command.

## Photographs and files: the constraints that shape the feature

- **`getFile` hands a bot at most 20 MB.** A scanned passport photo from a modern phone exceeds it.
  The size limit is a product decision, and the user is told when a file is too big, never met with
  silence.
- **Sent as "photo", Telegram recompresses and strips.** For evidence (a ticket, a document, a
  receipt) the original must be sent *as a document*. Say so in the bot's own words when quality
  matters; accept both, and prefer the document when both arrive.
- **Telegram renames files on its side.** Fallback order for naming and context: the caption, then
  the file's own internal metadata, then nothing.
- **`media_group_id` groups an album into one logical drop**; handle the group, not each photo.
- Send *back* as a photo when it should preview inline, as a document when the bytes matter.
  Captions are capped (~1000 characters): the digest must fit or be split deliberately.

## Messages get lost silently

**HTML, never Markdown**, and escape every interpolated value. Markdown breaks on `_ * [ (`; HTML's
surface is only `< > &`. One unescaped `&` in a real place name makes Telegram answer 400 and the
message is lost with no error visible to the user. Only `<b>` and `<code>`; unknown tags are
rejected. See `notifications.md`.

## Be honest about the threat model

Documents transit Telegram's servers. For an on-prem-first app that is a **deliberate, bounded
exception**. Write the exception down where the integration lives, and keep the
permanent-identity documents out of it entirely.
For: a booking confirmation carries names, an address and a door code, a heavier thing to hand a
third party than a log line.
