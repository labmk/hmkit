# Federation: retired as a peer contract

**Products exchange nothing with each other, in either mode.** Every cross-app flow goes through
HMC (`governance.md`, HMC `docs/architecture.md`, "Routing"). This file keeps what survives and the reason the
rest is dropped.

For: peer federation meant N² relationships, an authorisation model for every pair, and each app
carrying code to discover, call and degrade around every other; routing through one governor is one
contract per app. What made peers safe (loose coupling, cached labels, degrade in one direction)
is kept below, pointed at HMC.

## What survives

### Reference by URI, and cache the label

An app that shows another app's entity stores only:

```
entity_uri     https://hmc.example.com/hmtree/api/v1/entity/person/207
entity_label   "Стелла Новак"        <- denormalised, for drawing the page
entity_kind    "person"
fetched_at     2026-09-05T11:04:00Z
```

**Store the label; never look it up on render.** The page draws from its own database with no
network call, so HMC or the other app being down costs a stale name, never a blank page. Refresh
lazily **through HMC's `resolve`**, never by calling the other app. Never a foreign key, never a
join, never a shared database file. Store the URI, not the id.

**A bulk read or a write for another app goes through HMC's relay** (contract 1.37, spec.md §4
Task tokens and the relay): the calling app holds a task token the person confirmed, and HMC
calls the other app as that person. The bulk read is a read the other app already has, its
`sync` walk or its views' list paths, so no app grows a query route for one caller.

### Generic nouns in the contract

`entity`, `kind`, `id`, `label`, never `meme`, `painting` or `relative`. They are the app contract
(`/.well-known/hm-app.json`).

### Degrade in one direction only

| HMC is | The page shows |
|---|---|
| reachable | the live label, refreshed |
| unreachable | the cached label, plus a quiet note if it is very old |
| absent (a test or local run, no HMC) | no link control at all, not a disabled one |

### No joined query

HMC answers a cross-app question ("every photograph of everyone born before 1950") by asking each
app and merging; one app never reads another's data.

## What was dropped

- Discovery of peers, peer URLs in config, peer GET routes and peer tokens.
- A federated user directory. Identity is HMC's in managed mode (`accounts.md`).

## Rules

- **An app never calls another app.** It calls HMC or nobody.
- **URI plus cached label, refreshed through HMC.** Never a foreign key.
- **Decide the degraded behaviour** for each cross-app feature before building it.
