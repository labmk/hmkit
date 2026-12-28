# Plugins: what feeds an app and what it exposes

A plugin is a way in or out of an app instance: a mailbox it reads, a mail server a device sends
to, a Telegram bot and its chats, a source it syncs, a feed it serves, and the third-party key such
a plugin needs. Contract 2.12 (§4 Menu, *Plugins*; §6).

## The rule

- **A plugin belongs to the instance, not to a person.** An instance serves one household; its
  admin sets each plugin up once. Nothing is set up per person in Account. Separation is a second
  instance with its own name and its own plugins.
  For: a mailbox bound to the person who added it is invisible to everyone else in the household,
  and nobody can fix it while that person is away.
- **The app draws, checks and stores its plugins.** Its menu holds a top-level group with
  `place: plugins`; HMC draws it in the app's own card under the caption Plugins. Values are the
  app's own rows, a secret sealed with a deploy secret (`generate: true`), never a settings item. A
  bot whose values live here declares `"bots": [{"id": "telegram", "settings": []}]`: the list names
  HMC settings only, and contract-check fails a key that is not declared.
  For: the code that uses a value is the code that can tell whether it is right.
- **Every connector says whom its input concerns** (`household` handles, `blocks/accounts.md`),
  set by the admin on the connector, defaulting to the whole household.
- **A secret is write-only.** A form's `read` never returns it; an empty secret input keeps the
  stored value. A secret a person must copy into a device (a password for a printer) is set by the
  admin and shown again by a command answering `once`.

## Shapes to reuse

Ids are the app's own; HMC prefixes them.

**Telegram** (`plugins/telegram`, a group):
- `state`, facts: the bot's name, polling or off, chats approved.
- `token`, form: the bot token (secret) and an off switch that keeps the token
  (`blocks/telegram.md`).
- `chats`, resource: a chat that wrote `/start` appears as waiting; Approve (with whom it
  concerns), Concerns, Revoke.
- each waiting chat is listed in the app's `attention` (contract 2.14, spec §11) with `node`
  `plugins/telegram/chats`, so HMC's Attention shows it until it is approved or revoked.
  For: a chat waiting in a plugin's list was seen only by opening that list.

**Mail** (`plugins/mail`, a resource of mailboxes):
- `create`: provider (a preset, or host and port), login, password (secret), folder, allowed
  senders, concerns.
- actions: Check now, Edit (the same form, the password kept when empty), Remove (confirm word).
- each item's facts: state (last check or the error), folder, concerns.

**Mail server** (`plugins/mail-server`, one `facts` node), a local SMTP intake for a device such
as a printer, and **a network folder** (an SMB share) the same way:
- facts: on or off, what to type into the device (server, port, account), whom its documents
  concern, the last message or pickup.
- a `settings` command with `open: true` labelled Save: on, password (secret, empty keeps), server
  name, whom the documents concern, each `default` the stored value.
- a `show` command answering `once`: the stored password.
- The listener sits behind the reverse proxy, which terminates TLS and sends PROXY protocol; the
  app refuses a connection without it, so a login never crosses the network in clear.

**A key a plugin needs** (Google Places, Imgflip): a form under that plugin's node, secret
write-only, with a Check command that calls the service and answers what it said.
