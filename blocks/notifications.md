# Talking to people outside the app

## One chat, one job

Three Telegram chats, each with one purpose: **commands**, **alerts + dev feed**, and **the
assistant**. An app that notifies sends to the alerts chat, never to the command chat.
For: mixed chats bury the message that matters.

## Never hardcode a channel id

Upgrading a Telegram group to a supergroup **changes its id**, and every send to the old id fails,
silently for Grafana and the backup tool. A `notify_on_failure` on a backup tool then cannot report
that backups broke.

- The id lives in **one** place per producer (env or config, never a literal in code).
- Where the platform has named entities, reference the **name** and let it resolve: a Home
  Assistant automation that references `notify.family_tech` survives a chat migration; one that
  references the underlying `telegram_bot_<bot>_<chat>` entity does not.

For: an id hardcoded outside a repo is invisible to `/diff`.

## Escaping, or the message is lost

**HTML, never Markdown**, and escape every interpolated value. Markdown breaks on `_ * [ (`, all of
which occur in real filenames and place names. HTML's escape surface is only `< > &`, and a bare
`&` ("Retiro Park & Movistar Arena") makes Telegram answer 400 and the message is lost silently.
Use only `<b>` and `<code>`; unknown tags are rejected.

## One consumer per bot token

Telegram allows a single `getUpdates` consumer per token. Senders are unlimited, but a second
poller on the same token breaks the first, so each polling service has its own bot. An app that
polls needs its own token, stated where the token is stored.

## Say the useful thing

Reply to a pile of dropped files with one digest, a line per record, not one acknowledgement per
file. Build the digest as a function tests can call without a bot token; it then also answers an
on-demand command.
