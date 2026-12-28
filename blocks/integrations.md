# Integrating with someone else's system

## Hold a reference, not a copy

**Integrate where the other system is already better at its job.** A trip points at an Immich
**album** and the photos stay where they are.
For: copying photos into the app would produce a worse gallery and a second place for the same
bytes to rot.

**Local must still work.** Local files are the default and the integration is opt-in; everything
downstream of the choice is identical (same rows, same grouping, same authorisation) and only
where the bytes come from differs.
For: an integration that is the only way to have a gallery is a dependency dressed up as a feature.

## The four rules for holding someone else's key

They generalise to any credential your app holds for another service:

1. **Per user, never per app.** For: one service key that sees everything makes the blast radius of
   a bug in an internet-facing app the whole other system; a per-account key bounds it to one
   person.
2. **Scoped at the far end.** Ask for the minimum the feature needs (upload, view, download, album
   read/create/update) and **never delete**.
3. **Sealed at rest**, with a secret that lives in the pod Secret rather than in the database.
   For: a database copy alone then does not yield working keys.
4. **Authorise by your own membership table, never by "the key can fetch it".** Serve an asset only
   if your own rows bind it to something the caller may see.
   For: otherwise one leaked id turns your app into an open read proxy over the whole library by id
   enumeration, invisible until someone looks.

## Proxy every byte when the two sides live in different networks

When the other system is LAN-only and your app is internet-facing, a phone abroad is on the tunnel,
so a direct `<img src="http://192.168.15.10:2283/…">` renders a broken image. **Your app is the only
party that can reach both sides**, so it proxies; that is also what makes rule 4 enforceable.

## Own the integration's model in one module

Which album a trip points at, whose key opens it, which assets may pass the proxy: all in one place,
so no route has to remember the rules (same rule as `architecture.md`: an invariant living in the
routes is missing from some of them).

## Live data: if it is not live, show nothing

Example: departures from Transitous (community MOTIS, no key, no account).

- **No spinner, no "unknown", no yesterday's platform.**
  For: a stale track number sends somebody to the wrong end of a station, worse than reading the
  board.
- **Measure what the API can actually answer before designing on it.** Nürnberg returns
  `realTime: true` with a platform; Málaga, Atocha and València return `realTime: false` and
  `track: null` (Spain publishes the timetable and not the board), so on a Spanish trip the feature
  correctly shows nothing.
- **Refuse the half-answer.** Leave flights alone: free ADS-B services answer "is that aircraft
  airborne", not the passenger's question (gate, terminal, status come from data only commercial
  providers sell). Better absent than misleading.
- **Only what is imminent**: nothing departing in six days gets a lookup. Also how you stay a good
  citizen of a volunteer-run service.
- **Never block the page.** Every lookup runs against a deadline; whatever has not answered is
  absent from the render.

## Being the system somebody else consumes

The other direction, handing out one of our credentials, has its own rules. The consumer is a wall
dashboard, a cron, a script, a Prometheus scrape, not a person in a browser:

- **A token is not an account.** The token's surface is **read-only** (no route that writes is
  registered under it at all) and it never sees what a moderator has hidden. Do not reuse the
  session authentication; the point is that it can do strictly less.
  For: a kitchen screen holds its credential forever and is readable by whoever walks past it.
- **Unset means NOBODY, never anybody.** An optional credential that, when absent, disables the
  check instead of the route is the commonest way to get this wrong.
- **404, not 401 or 403.** For: an authentication prompt confirms a route worth coming back for; a
  feature that is off is indistinguishable from one that does not exist.
- **Compare in constant time.** For: it is a secret checked on a route anybody can reach.

**An `<img>` cannot send an `Authorization` header**, and a dashboard is mostly images (the same
constraint that makes the session cookie load-bearing for media routes, `guardrails.md` §4). The one
good answer is a **short-lived signed URL**: an HMAC over *one object id and one expiry*, checked
without any token. Sign it with the key that already signs sessions, so rotating that invalidates
both. **Re-check authorisation when the URL is redeemed**: an object hidden after the URL was
signed must stop being served.
For: it is not a credential to anything else and stops working by itself; a token in a query
string is a key to the whole archive written permanently into every access log and referrer.

**A LAN-only gate is not a token gate**, and both need the `X-Forwarded-For` rule: a caller sends
their own and Cloudflare **appends** rather than replacing, so read *every* address the request
carries and admit only if none is globally routable. Use `is_global`, not `is_private`, and do not
test with `203.0.113.9`: the documentation ranges are not globally routable, so the gate admits
them whether or not it works.

**A LAN consumer calls the app by its HMC name, not its host port.**
`https://hmc.example.com/<app>/...` resolves to the LAN address on the LAN, goes through Traefik,
and the gate above still sees the caller's address. Test a consumer's URL from the consumer's box,
not from homesrv.
For: homesrv's firewall opens no app port, so another box gets "connect call failed" on
`192.168.15.10:<port>` while the same URL answers 200 from homesrv itself.

**Design the read side for a script, not for the UI.** A search is newest-first substring matching
rather than bm25 ranking, and offers whatever the consumer needs to *ask* the right question (a tag
list).
For: results that reorder because the index changed its mind are harder to build a dashboard on
than boring ones.

## A picture for a display has a freshness sibling

An e-paper tag or a screenshotter that fetches an app's picture on a timer either wastes battery
on unchanged pictures or misses changes. Serve beside the picture a JSON sibling at the same
path plus `/info` (one URL, one content type; the consumer derives one from the other by string
replace), with the same query and the same key or gate, that renders nothing:

```json
{"view": "workweek", "digest": "<sha256>", "updated_at": "<ISO Z>", "age_s": 812, "valid_until": "<ISO, local offset>"}
```

- **`digest` hashes what the picture draws**, its data and the query, never the PNG and never a
  timestamp: an edit outside the shown range or a no-op save leaves it, a date rollover moves it.
- **`valid_until`** is when the picture goes stale by time alone (midnight for a today marker), so
  the consumer needs no clock rule of its own.
- **The consumer polls and decides**: Home Assistant's REST sensor holds the digest, a blueprint
  refreshes on a change, at `valid_until` and at a daily floor, debounced. No push (a webhook per
  app).
  For: every app would need the consumer's URL and secret, and a missed call is silent; a missed
  poll heals on the next.

## General rules

- **Prefer bundled reference data to an API call.** ~24k stations and ~9k airports compile to a 3 MB
  SQLite file: exact, no rate limit, works offline. Reverse geocoding fails here: a station centroid
  is surrounded by POIs and returns a restaurant name.
- **No key is a feature.** Prefer sources that need no account; where a key is unavoidable, see the
  four rules above.
- **Pin the API version you verified against** and write it in the module header ("verified against
  the running 3.0.3").
- **A third-party widget's config is silently partial.** Gradient stops outside the forecast's own
  range render white bars, and an unknown icon name renders as *nothing* rather than erroring.
  Verify by rendering, not by reading the config back.
- **Degrade to absent, never to wrong.** Every integration fails by showing less.
- **A sync deletes only after a complete, successful fetch, and only inside the window it asked
  about.** The fetch raises, the error is stored and shown, nothing is applied; a row is judged
  deleted only when it has an occurrence inside the queried time range.
  For: a mirror applies "the server no longer has it" by comparing against what came back, so a
  failed fetch read as an empty answer wipes a calendar on the first network blip, and a series
  that ended before the window vanishes from history.
