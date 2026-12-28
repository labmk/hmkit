# Licensing and publishing a repository

The HM repositories are published on GitHub under one organisation, this kit included: the apps name
its contract files and tools. A repository that describes one house stays private.

## What a public repository holds

Before its first public push:

- **MIT** in `LICENSE`, apps and this kit alike.
- **`THIRD-PARTY.md`** naming what the repository or its image carries from others: code, packages,
  programs, fonts, models, data. Name, licence, source, and the attribution the licence asks for. Exact
  versions stay in the requirements file. A data set under a share-alike licence says which file it is.
  The image holds it too, beside `LICENSE`. `tools/docs-check` names a package that is missing.
- **Credit where the licence asks for it to be seen**: CC BY and ODbL data are named on the app's About
  screen or beside the map, with the licence.
  For: a file in the repository reaches nobody who only uses the app.
- **`AI-DECLARATION.md`**, a copy of this kit's own, linked from the README: requirements by a human,
  development by AI, testing led by a human and supported by AI. The format is
  <https://ai-declaration.md>, with one level per process. A repository made another way changes the levels.
  For: whoever uses the software knows how it was made before relying on it.
- `SECURITY.md` with a real threat model and a private way to report a hole; `CONTRIBUTING.md`
  with this kit's section "What you can do", word for word.
  For: a visitor learns in one place what is allowed and how a change gets in, the same in every repository.
- `README.md`, the guides and `CHANGELOG.md` as `docs.md` describes them; `tools/docs-check` checks.
- For a server app `hm-deploy.json`, its half of how HMC deploys it (`deployment.md`), and
  `.env.example` with names and no values. An external user installs HMC, then the app.
- **One initial commit.** The history from before stays private.
  For: old commits carry names and addresses that the present tree no longer does.
- **`main` is protected** on GitHub: no force push, no deletion. Private vulnerability reports are on.
  For: `SECURITY.md` points there, and a published history does not change.
- **CI that a fork can run**: the suite needs no credentials, and only the publish job on `main` may
  write packages. A published version tag is never overwritten; there is no `latest`.

Added when somebody needs them, not a condition: an SBOM, issue templates, a code of conduct, signed
images. arm64 images beside amd64 are wanted, and their absence is said in the README.

## Why MIT, and one licence

One licence across the family.
For: apps that vendor one another's files cannot carry three licences.

A release already published keeps the licence it was published with. Under MIT a source link on the
sign-in screen is a courtesy, not the AGPL's section 13 offer, so it may stay but nothing depends
on it. Apache-2.0 was considered and is not preferred.

## Before integrating someone else's work

Read the licence at its source, for the exact version, before the first line is copied. This covers
code, firmware, fonts, icons, pictures, sounds, models, data sets and services. Follow the chain:
a fork carries the terms of what it derives from. Name the licence and the source in the PR.

| licence | integrate? |
|---|---|
| MIT, BSD, ISC, Apache-2.0, zlib, SIL OFL (fonts), CC0 | yes, with its notice in `THIRD-PARTY.md` |
| CC BY | yes, with the attribution it asks for |
| CC BY-SA (data, text) | yes as its own data file, under its own licence, with attribution; not mixed into MIT text |
| LGPL, MPL-2.0 | as an unmodified library, with its notice |
| GPL, AGPL | only as a separate, unmodified program; ship the licence and the source link; never copy or link its code |
| non-commercial, no derivatives, "free for hobby use" | no |
| none stated | no: without a licence nobody may redistribute it |

A service that is free for non-commercial use only is not in the repository, so it may be offered, but it
is **off until an administrator accepts its terms**. The same screen offers the way for commercial use: the
person's own key or own server.
For: an app under MIT may be used commercially, and the terms bind the person who runs it.

Anything else, or a wish for an exception, is the operator's decision before the work starts.
For: a restricted part found at publishing time costs its whole feature.

## One way to run

An app runs **under HMC from its install** (contract 2.0). No standalone route, and no path that
installs an app on its own and has HMC adopt it later.
For: a take-over branch nobody new would use, and a second mode that only confirms itself, are dead
weight in every app.

- HMC is the one route and the one the README describes.
- An external user runs HMC and installs the app from its image; the image carries no house's value.
- A deployment's own manifests, hostnames and allocations are not in the app's repository.
- A household default (time zone, home, a local model's address, feeds a page reads) is never a
  code default. HMC holds it and hands it over at install, and until then the feature that needs it
  is off and says so.

## The blocking item: no real people

**Before any publish, the repo and the image must contain no real person's data.** A `COPY seed
/seed` of real relatives (names and birth years, most of them living) in a Containerfile ships
them in the image and imports them at first start.

**The deployment and the public repo are different artifacts.** What runs at home may be full of
family data; the repo must be installable by an external user who has none. Use a synthetic seed (see
`testing.md`) and keep any real corpus outside the publishable tree entirely: *moved*, never
deleted, because it is the actual family's data.

**Nor one deployment's details as a code default.** A LAN address, a domain, a registry, an
account's OAuth client: each belongs to one house, so it is typed on a page or set in that
deployment's stack file, and the built-in default is what an external user's fresh install sees (for a
rootless pod, `host.containers.internal`), or empty.
For: a default of one host's address, port range and registry leaves a new host's first installs
"health unreachable", and an OAuth client owned by the operator would ship in the image.
Check: `git grep -nE '<your domain>|<your LAN prefix>' -- app agent install` shows only comments.

Check before pushing:

```
grep -ril "<a real surname>" . | grep -v node_modules   # must be empty
```

## Choosing to publish at all

Publishing costs an issue tracker, a security inbox, and external users running your code. Say why in
the README. "It might help someone" is a fine reason; drive-by publication of something that holds
a family's data is not.
