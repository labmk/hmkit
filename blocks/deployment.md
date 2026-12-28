# Deployment targets

One codebase, four places it can land. Decide which you support **before** the first release, and
say so in the README; each one costs something. **Every one of them runs HMC beside the app**: an
app runs only under HMC (contract 2.0, `governance.md`) and refuses to start without HMC's key,
audience and `managed_by`.

| Target | What it is | Cost |
|---|---|---|
| **homesrv (home)** | rootless podman quadlet pod under `hmapps`, managed by HMC, own uid, Traefik on the LAN, optional Cloudflare Tunnel for WAN | the full `../guardrails.md` checklist |
| **Someone else's server** | HMC installed there, the app from its published multi-arch image | you own the defaults, the env docs and the upgrade notes |
| **A PC / laptop** | HMC and the app on the one machine | no reverse proxy, no TLS, `localhost` only |
| **Air-gapped** | single binary with everything embedded | no CDN, no webfont, no update check — kopusha is the reference |

## The home deployment

`../guardrails.md` §2, §3, §5 in full: pod manifest in `/cnfg/apps/kube/<app>.yaml` (HMC writes it), own uid in the
101xx band, `runAsUser` + `drop ALL` + `readOnlyRootFilesystem` + a `/tmp` emptyDir, data under
`/data/<app>` and never `/cnfg`, pinned image tag, `exec` probes, entry in `paths.map` so `/diff`
sees drift, secrets SOPS-encrypted.

**The default is a rootless pod, everywhere.** Check the memory-controller delegation; never escape
to root for it (`../guardrails.md` §3). Rootful is HMC's host-policy allowlist only, each entry
with its reason.
For: a memory limit under rootless podman writes `memory.max` into the user slice's cgroup, so the
controller must be delegated to that user first; without it the container refuses to start and
`kube play --replace` has already removed the old pod, so the app is *down*, not merely unlimited.

**SELinux: homesrv runs it off; a default openSUSE Leap 16 enforces it, and a pod that works on one
fails on the other.** `kube play` does not relabel a `hostPath` volume (a quadlet `Volume=…:Z`
does), so the container (`container_t`) cannot open data whose type is `var_t`: sqlite says "unable
to open database file", nothing says SELinux, and no denial reaches the journal without auditd.
Label the data root once with a file context (`container_file_t`), never per app by hand, and never
by `spc_t` or `label=disable`. A host socket a pod connects to needs both the socket labelled
`container_file_t` and an explicit `connectto` allow for the serving domain (HMC's installer
carries both as a three-line CIL module). **Test on a stock image, not only on homesrv.**
For: homesrv's hand-made setup hides exactly this class.

**An app ships no deploy script of its own** (contract 2.0): HMC deploys it from the `hm.deploy`
label (`../contract/spec.md` §9). A script that remains is rootless as the user who runs it: it
installs into that user's `~/.config/containers/systemd/`, **refuses to run as root**, and
**refuses a deployment HMC manages** (the first line of `/cnfg/apps/kube/<app>.yaml` is
`# hmc-agent: managed`).
For: a script writing a rootful unit for an app HMC moved rootless starts a second pod on the same
SQLite database.

## The portable deployment

- **Publish multi-arch.** For: amd64-only fails on a Pi or an Apple-silicon VM with "exec format
  error", which reads as a broken app rather than a missing architecture.
- A compose file, where the repo keeps one, is documentation and a development aid: a comment per
  environment variable, and defaults that work. The app in it still needs HMC's values (the kit's
  `tools/mock-hmc` stands in for HMC in a local run).
- **Assume no reverse proxy.** The app is correct when it is the only thing listening, because auth
  never lives in the proxy.
- An app creates **no account** on first run: HMC signs people in and the token carries their
  level (`accounts.md`). The one-time, inert bootstrap of `onboarding.md` §1 is HMC's.
- **The empty state is part of the deployment.** A fresh instance has no project and no data,
  and every route out of that is on the screen. `onboarding.md`.

## A stranger's deployment

The architecture must not quietly require a wildcard domain, a reverse proxy or a Cloudflare
tunnel, because somebody who clones this and runs it on a laptop has none of them. The test to hold
every design against:

> **Someone installs HMC and the app's image on `http://192.168.1.40:8080`, and everything the app
> promises still works — or is honestly absent with a reason.**

No DNS, no TLS, no reverse proxy, no tunnel, no external service, no account anywhere.

### The stranger's route in is HMC, and five decisions

**Every app repo carries `hm-deploy.json` and a `.env.example`** (and a working `docker-compose.yml`
where it keeps a development one), and the README names the four things to decide before the first
start: **the uid that owns the data, the data directory, the port and which deployment this is**
(the profile or the app name). HMC supplies its own key, audience and URL. Nothing else may be
required to get to the first screen.

A compose file is for development only: it starts the app beside a mock HMC. Nobody is told to
install an app with it.

**Start it once from a clean clone with nothing but `.env.example` and a mock HMC.** That run is
also the empty-instance check (`blocks/onboarding.md` §5); the two want the same fixture.
For: a compose file nobody has ever started is a paragraph.

**Clean means `git archive HEAD`, not the working tree.** For: the tree you develop in has a `.env`
somebody made, a data directory from the last run and an installed `node_modules`; a compose file
that only starts in their presence is what this check exists to catch. hmtree's
`tools/verify_compose.py` is the worked example, and it asserts the five decisions are still
*named* in `.env.example`, so deleting one is a failure rather than a silence.

**The compose file's data directory is not a directory the repository already uses.** Name it after
the app (`./hmtree-data`), gitignore it, and exclude it from the build context.
For: otherwise somebody's database, photographs and backups sit next to the committed reference
data, and a later build picks them up.

### Never hardcode a hostname, a scheme, or a port

Not in a config default, not in a link, not in a CORS list, not in a cookie domain, not in an OTLP
resource attribute. Derive it from the request or from one setting. `example.com` anywhere in
application code is a bug, as `hmeme` in shared kit code would be.

### Every capability that needs a secure context degrades, and says so

On plain HTTP over an IP address the browser withholds a whole tier of the platform:

| Wants a secure context | On `http://ip:port` | So |
|---|---|---|
| **Passkeys / WebAuthn** (HMC's sign-in; an app has none) | impossible — and there is no registrable domain to be the RP ID either | **the passphrase is the floor, never a legacy fallback** |
| Service worker, offline, install | not offered | the app must work as an ordinary page |
| Async clipboard read | absent | keep the picker and the drop zone |
| Geolocation, camera | absent | manual entry stays |

**Passkeys are an enhancement, everywhere.** A design in which a deployment can end up with
passkeys as the only way in is wrong.
For: the same code has to serve a laptop on a LAN with no name.

The RP ID is **configuration with no default that assumes a domain**. Unset means the feature is not
offered; it does not mean guess.

### HMC is one full URL, and there is no parent domain

Apps have no peers (`federation.md`). The one address an app knows is HMC's,
`https://hmc.example.org` or `http://192.168.1.41:8081`, configured whole (`<PREFIX>_HMC_URL`).
Nothing infers it from a shared parent domain. An app assumes HMC exists and refuses to start
without it (contract 2.0): one code path, not a managed one beside a standalone one.

### First run must complete with nothing but the image, HMC's values and a port

No mail server to verify an address, no object store, no model download at boot, no external
identity provider. If a feature needs one, it is **off until configured**, and its absence is
stated once in About rather than as a broken control on every screen.

**Write down what a plain deployment does NOT have.**
For: a feature list that quietly assumes a tunnel costs somebody an evening discovering that the
interesting half of the app was never theirs.

**No signing key has a default in the repository, and none is required either.** A key that
signs sessions or tokens, left unset, is **generated on the first start and kept in the data
directory, mode 0600**.
For:
- Not a constant: a default printed in the repo, or a different one in the compose file, has every
  stranger signing sessions with a public key, and anybody can mint an administrator's token.
- Not per-process: a key regenerated on every start signs everybody out whenever the container is
  replaced.
- The data directory is the one directory every deployment already persists and backs up.

**Treat a previously published default value as unset**, so a `.env` copied forward from an earlier
release gets a real key rather than keeping the public one.

## Publishing to the internet

Dedicated Cloudflare Tunnel per app, as a sidecar, origin `http://localhost:<port>`. The full trap
list (stale DNS giving 1016, Access breaking both native clients and the blackbox probe, WAF rules
that must never challenge `/api/*`, split-brain DNS making a LAN `curl` test Traefik instead of the
tunnel) is `../guardrails.md` §5. Read it before opening anything.

**A tunnel pointed directly at the backend bypasses Traefik**, so LAN-only middleware is not
a WAN control on that path. A tunnel whose origin is Traefik does pass through its middleware.
The app authenticates every route itself in either case.

### Allowed web subnets belong to the resource

Use a dedicated IPAllowList policy for each web resource, shared only by routers serving that
resource. Preserve authentication and unrelated middleware when adopting a hand-written route;
updates and router regeneration retain the policy.
For: widening the shared `intranet` middleware to grant one service access would expose unrelated
services, including APIs with no authentication.

State which address the rule evaluates. A connection-address policy that permits a reverse
proxy also permits clients behind it; it cannot claim to filter their original addresses.
Do not enable arbitrary forwarded-header trust to make a subnet test pass. Verify allowed and
refused real source addresses, forged forwarding headers, and an unrelated resource. A written
file is pending proxy reload, not proof of live acceptance. HMC's administrator API is specified
in `../contract/spec.md` §4, System web access.

## Offline as a deployment

Where being without a network is the actual use case, the answer is a **self-contained artifact**
the user carries, not a better cache: an offline package is HTML plus the original documents,
zipped, opening from Files with no network and no app. Cache Storage is a courtesy for a flaky
signal (Safari evicts it); the package is the plan.
