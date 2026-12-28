# Building an in-house app for homesrv — guardrails

A checklist of defaults for a new in-house app, not a framework. Deviate where there is a reason;
write the reason in the app's own repo.

Per-app detail stays in the app's docs. This file holds only what is the same for every app.

---

## 0. Before any code

- **Try to buy first, and kill the trial on a named criterion.** Record a rejection
  as a closed issue with its reason.
  For: a criterion written first makes the trial days, not weeks, and the rejection is not re-litigated.
- **Write down what the app must NOT hold, before line one.** Passport scans stay in Vaultwarden; a
  trip app holds trip-scoped document *references* and nothing permanent.
  For: it bounds the damage of an auth bug.
- **What holds is in `docs/architecture.md`**, one line per decision that still binds; open
  questions are issues (`blocks/docs.md`).

## 1. Architecture defaults

| | Default | Why |
|---|---|---|
| Backend | Python 3.13 + FastAPI | the tooling (PDF, text, LLM, GEDCOM) is there |
| Store | SQLite (WAL) + originals on disk | family scale is 5 users; Postgres is ceremony |
| Jobs | asyncio worker + a `jobs` table | no Redis, no Celery; a job must be idempotent and re-runnable |
| Frontend | app serves its own SPA build | one container, one port, no separate web server |
| Image | multi-stage, Node only in stage 1 | homesrv never grows a Node toolchain |
| Config/i18n | set in HMC (the app declares `settings`), stored in HMC's store | **no shell and no hand-edited file to operate, customise or maintain**: every value has a form and a settings-schema entry, so HMC reaches it; an env var only seeds a fresh install; HMC's store survives redeploy |
| Look | vendor `design/tokens.css` | **`design/style.md`** is the house style — one accent, one radius scale, both themes |
| Web shell | installable PWA named `HM<App>` | **`design/webapp.md`** — cached shell at minimum, connection light, Back on every sub-page |

Rules:

- **Everything is configurable in the UI.** A setting that only an environment variable, a host
  file or a shell command can change is a defect.
  For: such a setting is a hidden admin console with no validation, audit or undo, and a self-hoster
  without SSH cannot reach it.
- **Invariants live in the model, not the routes.** Tree membership on 2 of 4 person-creating
  endpoints leaves people in no tree: created, returned, invisible in every view. If a caller can
  forget a rule, the rule is in the wrong layer.
- **Never drop a field an importer produced.** Per-field rows with provenance beat a wide nullable
  table.
  For: a wide table makes silent loss the default: nothing writes the column, nothing errors.
- **A change-detection hash covers content, never presentation.** When an importer decides "edited
  or not" by hashing what it fetched, the hashed form leaves out the display time zone, locale and
  any rendering: instants in UTC, the zone name not at all. Changing the hash later needs a
  migration that rehashes stored rows from their own payload, or the switch itself flags everything.
  For: a hash over zone-rendered timestamps flags every unchanged item as an edit when the app's zone changes.
- **A real `/health` that touches the database.** Build the endpoint before you need it.
  For: a SPA shell that answers `200` on any path proves only that a socket answered.
- **A library may report home; switch it off in the image.** `ORT_DISABLE_TELEMETRY=1` goes into the
  `Dockerfile` of every app that carries onnxruntime, before the library loads. Check a new dependency
  that ships native code: `grep -a` its `.so` files for `telemetry` and for `https://`.
  For: onnxruntime's official wheels upload usage events to Microsoft by default, and nothing but one
  warning line in the log says so.
- **One job per container.** Split web / Telegram poller / tunnel.
  For: a wedged long-poll against a third party cannot take the UI down.
- **A query on the request path is pinned by its plan, not by its result.** With two indexes that
  start with the same column (`(handle, sha256)` and `(handle, source)`) SQLite can pick the wrong
  one for a correlated subquery and walk a person's whole history per outer row; results stay right,
  so every test passes while pages take seconds to minutes. Fix the order (`CROSS JOIN` from the
  small table) or name the index (`INDEXED BY`), and keep a test that traces the function's SELECTs
  (`con.set_trace_callback`), runs `EXPLAIN QUERY PLAN` on each and fails on a search by the leading
  column alone. Triggers and joins of a sync log are the same case: check them on a database of
  live size. To find one live: `py-spy dump --pid <uvicorn>` shows where the threads wait.

## 2. Deployment shape — the one place the two apps really diverge

| | hmtrip | hmtree | rule |
|---|---|---|---|
| Runtime | rootless pod under `hmapps`, HMC-managed | rootless pod under `hmapps`, HMC-managed | **rootless** pod; rootful only on HMC's allowlist, with its reason |
| Manifest | `/cnfg/apps/kube/hmtrip.yaml` (HMC's) | `/cnfg/apps/kube/hmtree.yaml` (HMC's) | `/cnfg/apps/kube/<app>.yaml`, written by HMC |
| uid | 10141 | 10142 | own uid in the 101xx band |
| securityContext | drop ALL, no-privesc, ro rootfs | drop ALL, no-privesc, `runAsNonRoot` — **no ro rootfs** (deferred in a comment: it needs a tmpfs for both writable paths) | full |
| resources | set | **none, deliberately** — see the rootless trap in §3 | always set, *with the memory controller delegated* (§3) |
| `paths.map` | yes | yes (in git, `github.com/labmk/hmtree`) | yes |
| Secrets | SOPS `kube/*.secret.sops.yaml` | generated configmap | SOPS |

hmtree's column is a narrowing to-do list: check it before quoting it. What is left is the half of
the move that did not happen: the app went rootful and its tunnel did not; see the two-store rule below.

**Rootless is the default.** Rootful is allowed only on HMC's allowlist, with its reason.
For: a memory limit takes a rootless pod down unless the memory controller is delegated (§3);
HMC runs app pods rootless under `hmapps` with the controllers delegated, so that reason is gone.
An app ships no deploy script of its own (contract 2.0). One that exists is rootless as the calling
user, refuses root, and refuses a deployment HMC manages (first line of
`/cnfg/apps/kube/<app>.yaml`: `# hmc-agent: managed`). Under HMC a release is the image plus HMC's
update; the script installs nothing. A script that writes `/etc/containers/systemd/` as root is wrong.

Also, every time:

- **Data under `/data/<app>`, never under `/cnfg`.**
  For: uploaded documents are not configuration; in `/cnfg` every scanned ticket lands in every `cnfg` restic snapshot.
- **Pin the image tag** (`localhost/<app>:v15`). Never `:latest` for our own build.
  For: `!updatepods` can never upgrade a pinned tag and says so. The tag is the version with the dots
  taken out; see §8b.
- **A third-party tag that moves is re-pulled on every start, inside the unit's start timeout.**
  `podman kube play` pulls `:latest` (or a floating major like `:11`) whenever the quadlet starts,
  and systemd kills the start with `result 'timeout'` when the pull outlasts it. Before a planned
  restart, `podman pull` the image first; the start then finds it local. HMC's `update` and `deploy`
  pull through the agent first; a hand restart still needs the pull.
- **A pip wrapper is not the program it wraps.** `pytesseract` installs from the lock and imports
  fine; `tesseract` is an apt package, and the first call raises `TesseractNotFoundError`, while
  tests that mock the reader pass. Install the binary in the Dockerfile beside the wrapper's lock
  line, and turn "not found" into the app's own refusal (415, "reader not installed").
  For: a slimmer image degrades instead of crashing.
- **Probes are `exec`, never `httpGet`.** Podman rewrites a kube `httpGet` into an in-container
  `curl -f`, so the probe tests whether the image ships curl. Use what the image *has*: `curl`, or
  `python -c urllib…`. A shell-less sidecar (cloudflared) takes **no probe at all**.
  For: `restartPolicy: Always` restart-loops a healthy tunnel.
- **An `exec` probe sets `timeoutSeconds`** (10 is the kit's value). `hm.deploy`'s `probe.timeout`
  renders it; a hand-written manifest carries it itself.
  For: kube's 1 s default applies otherwise, `podman exec` plus a `python3` start already take
  0.8 s on an idle container, and under load podman restarts a healthy app.
- **`readOnlyRootFilesystem: true` needs a `/tmp` emptyDir.** For: parsers scribble there.
- **Podman does not enforce `emptyDir.sizeLimit`.** A `medium: Memory` emptyDir mounts as an
  unsized tmpfs (a `sizeLimit: 16Mi` showed 31.3G), and HMC's `tmpfs.size_mb` renders to that field.
  The bound is the container's memory limit, since tmpfs pages are charged to its cgroup: an app
  with a writable tmpfs sets `resources.limits.memory`, or nothing caps what it writes there.
- **An upload must not spool into a memory-backed `/tmp`.** Starlette (FastAPI) rolls every
  multipart file part over to `tempfile`'s directory past 1 MB, and in the pod that is the tmpfs
  above, charged to the memory limit: streaming the body in 1 MB steps afterwards does not help, the
  whole file already sat in memory. At startup set `tempfile.tempdir` to a directory on the data
  disk and clear what a killed process left (HMC `routing.use_disk_for_temp`, hmedia
  `storage.use_disk_for_temp`). Empty it whole only in the server's own startup (a lifespan); code
  that runs at import clears by age, or any process importing the module (a `podman exec` check
  beside the server) deletes the live uploads. **Bound concurrent decoding too:** ten phone photos
  ingested at once take over 3 GiB of heap; a semaphore around the per-upload work (hmedia
  `UPLOAD_WORKERS`) costs seconds, the kill costs every upload in flight.
- **An inventory taken as root is not an inventory of the host.** Rootful and rootless podman are
  two separate container stores, and `podman ps` shows exactly one. A rootless sidecar of a rootful
  app is invisible to every root inventory command. **Ask both, always:**

  ```sh
  podman ps --format '{{.Names}}'                    # rootful
  su - mikolas -c "podman ps --format '{{.Names}}'"  # rootless
  ```

  Corollary: **when an app changes runtime, move everything that belongs to it in the same pass**
  (sidecars, tunnel, timers).
  For: otherwise one app is in two stores and no single command describes it.
- **Nothing is deployed until systemd owns it — and a rootless `podman kube play` does not survive
  a reboot.** `restartPolicy: Always` restarts a container that *exits*; it says nothing about the
  host restarting, and `loginctl enable-linger` keeps a user manager alive with nothing to start.
  A hand-run `kube play` is up only until the next boot, and it goes **silently**: the LAN path
  usually keeps working and only a public probe notices.

  **Rootless gets a quadlet too. Same shape, three differences:**

  ```ini
  # ~/.config/containers/systemd/<name>.kube      (rootful: /etc/containers/systemd/)
  [Unit]
  Description=…
  [Kube]
  Yaml=/abs/path/to/manifest.yaml
  ConfigMap=/abs/path/to/token.configmap.yaml     # optional
  [Service]
  Restart=on-failure                              # a start lost at boot is retried
  RestartSec=10
  [Install]
  WantedBy=default.target
  ```

  **Every kube quadlet carries `Restart=on-failure`.** Its start can lose a race at boot: systemd
  ends it "Failed with result 'protocol'" a second after `kube play` started the pod, and with no
  `Restart=` it stays down until someone starts it by hand. `restartPolicy: Always` in the manifest
  does not cover it: that is podman restarting a container, not systemd retrying the unit. HMC
  writes it into `hmc.kube` and every app unit the agent writes.

  **A host service that shares a socket with a container does not use `RuntimeDirectory=`.**
  On an SELinux host the socket must be `container_file_t` for the container to connect, and
  systemd sets the directory up (a chown of what is inside, from `init_t`) before every `Exec*`
  line, `ExecStopPost` included. With `RuntimeDirectoryPreserve=yes` the old socket is still
  there, the chown is denied, and the service never starts again after its first restart. The
  service makes the directory itself. A check that reads a version file does not prove the service
  runs: ask `systemctl is-active`.

  **A container that talks to the podman API runs as `spc_t`.** Under SELinux a `container_t`
  process may not connect to a store's `podman.sock`, whatever its owner and mode, and the denial
  is not audited: the container restarts every second with exit code 0 and no log line, its socket
  active. Run by hand it says `connect: permission denied`; with `--security-opt label=disable` it
  listens. homesrv runs without SELinux, so only the VMs meet it. The pod spec says
  `securityContext.seLinuxOptions.type: spc_t` on that container alone (HMC sets it for a
  `podman_socket` grant). A silent restart loop on a new host is worth one hand run with
  `label=disable` before anything else.

  **An app reaches a root helper on the host through HMC's ops API, never a mounted socket.**
  For: a mounted socket is a host-path grant and a hand-kept uid in every household, has no audit
  line per call, and on an SELinux host a `container_t` process cannot connect to it anyway (the
  rule above). HMC's agent is already root on the host, so it relays: the app holds a token with its
  own scope, HMC writes the audit line, and a host without the helper answers "not here" rather
  than a mount error (`docs/agent-sessions.md` in HMC). A new host action is an ops route and an
  agent verb, or a backend socket that the agent relays to.

  1. **`systemctl --user daemon-reload`, as that user.** Root's `daemon-reload` does nothing to a
     user manager, so a `paths.map` reload for a rootless quadlet must be
     `su - <user> -c 'systemctl --user daemon-reload'`, with a comment there or it reads as a mistake.
  2. **`loginctl enable-linger <user>`** or the user manager does not run at boot at all, and the
     quadlet is a file nothing reads.
  3. **No cross-scope ordering.** A user unit cannot be `After=` a system unit, so a rootless
     tunnel cannot wait for a rootful app. Usually fine: cloudflared dials the edge regardless and
     recovers once the origin answers. Say so in the unit, because the next person will try to add
     the `After=` and find it silently ignored.

- **Moving a pod rootless changes things a running app never shows you:**
  1. **Only ownership is remapped; a named ACL is not.** A file owned by uid A and read by the
     app's uid B through `user:B:rwx` works rootful and is unreadable rootless, because B's host
     uid is not the one the pod runs as. Own app data by the app's own uid, no named ACL
     (`setfacl -R -b`); HMC's `move` refuses both.
  2. **A port below 1024 inside the pod fails rootless, published or not.** Without
     `NET_BIND_SERVICE` a daemon the image starts on its own (forgejo's s6 sshd on 22, whatever
     the app's SSH settings say) retries forever and floods the journal. Point it at a port
     above 1024 (forgejo: `SSH_LISTEN_PORT=2222`) before the move.
  3. **Every directory above a volume must be searchable by the rootless user itself.** Podman
     resolves a hostPath as that user (`hmapps`, 10145) before any mapping; `/data/<app>` at 0750
     under the rootful uid fails with "faccessat ... permission denied". 0751 lists nothing and is
     enough; HMC refuses it in the dry run and creates `<root>/data/<app>` 0751.
  4. **A `localhost/` image lives in one store.** After the move, HMC lists tags from hmapps's
     store and skips the pull for `localhost/`, so a root build is invisible to the update. Build,
     then `podman save <img> | runuser -u hmapps -- env XDG_RUNTIME_DIR=/run/user/10145 podman
     load`, then update from HMC (hm `docs/operations.md`, "Rootless HMC apps").
  5. **The host's own LAN IP is not the host from a rootless bridge.** pasta copies the host
     address (192.168.15.10) into the user's network namespace, so a connection to it lands there:
     it works only for ports that same user publishes (rootlessport listens inside that netns) and
     is refused for everything else, a host-network pod or another user's published port. A runner
     under `hmci` reaches the forge (hmapps, 3300) only once hmci's
     `~/.config/containers/containers.conf` sets `[network] pasta_options = ["-a", "10.0.2.0",
     "-n", "24", "-g", "10.0.2.2", "--dns-forward", "10.0.2.3"]`. Test the path from inside a
     container of the new user before cutover, not from the host.
     **A URL that must keep its public name** (an OIDC authority, whose discovered issuer must
     equal it) cannot be swapped for another address: resolve the name to the host instead,
     `hostAliases` to `169.254.1.2`, podman's `host.containers.internal` under pasta. A pod on host
     network does not need it.

  **Then hand the pod over: whatever script used to `kube play` must ask systemd instead.**
  For: two owners for one pod is a race. The script **refuses to run as root** if the unit is
  rootless; as root it starts a second, empty copy in the other store and reports success.
  **`stop` is not `disable`:** a stopped quadlet comes back at the next boot. To keep it down, move
  the `.kube` file aside and reload.

- **Prove it by doing what boot does, not by reading the unit back.** `systemctl --user start
  default.target` is what the user manager reaches at boot under linger, so it is the boot path
  itself, not a proxy. Stop the unit, confirm the thing is actually **broken** (the edge returns
  **530**), then start the target and confirm it is **back** (**200**).
  For: a check that passes before the fix checks nothing; see `blocks/testing.md`.

## 2b. Standing up a new deployment — the allocation

Every app on this host answers the same five questions the same way, so a new one is a table lookup
and nothing collides silently.

| | rule | why |
|---|---|---|
| **uid/gid** | next free `101NN`, never `root`, never a real person's | a uid nobody logs in as; `1000` is a person, and a stock image running as it owns their files |
| **host port** | `81NN`, the **same NN as the uid** | reading a `podman ps` line tells you which uid owns the data without opening anything. `hmeme` is uid 10160 on 8160 |
| **data** | `/data/<app>` on the host, `hostPath`, never a named volume | SRQ-1.1.2. A podman named volume lives under `/var/lib/containers` where nobody maps it, nobody backs it up, and restic cannot be pointed at it |
| **backup** | a restic schedule named `<app>`, `/host_root/data/<app>` | one read-only `/`→`/host_root` mount already feeds every schedule; adding one is a row, not a mount |
| **exposure** | LAN by default; a tunnel only after §5 | see below |

**The directories must exist and be owned before the first `kube play`.**
`hostPath` with `type: Directory` does not create them, and the pod fails with
a message about a path rather than about a permission:

```sh
mkdir -p /data/<app>/data && chown -R 101NN:101NN /data/<app>
```

**Two ports, not one, if there is a tunnel.** cloudflared's metrics port is how
its health is monitored (`cloudflared_tunnel_ha_connections`) because the image
is shell-less and **a kube `httpGet` probe false-restarts it** — podman rewrites
that probe into an in-container `curl` that does not exist. Allocate
sequentially from 2400 and record it in the services map.

### One image, several deployments: the deploy script takes the app as an ARGUMENT

**Name the deployment on the command line and read everything else out of the manifest that name
selects.**
For: the manifest already carries the allocation, and a second table in the script goes stale against
the first. A script that knows one deployment leaves the others deployed by hand, their `hm` mirrors
at the previous tag, and **a stale mirror is what `sync.sh --deploy` applies**: it rolls a live app back.

- **the port from `hostPort`.** A hardcoded one reports the *other* app's version after a deploy
  (§2b's "a check that cannot tell the new build from the old" with the app wrong as well as the tag);
- **the directories it insists on are the ones the manifest mounts**, not a list written by hand.
  A profile that runs no text recognition has no `ocr` directory, and a hand-written list refuses a
  correct deployment. **A check that refuses a correct deployment is one somebody works around, and
  the workaround is skipping the check.**
- **the uid in the `chown` hint from `runAsUser`**; and the secret names, and the wording of every
  refusal, from the app being deployed.
- **the version poll survives a refused connection.** Under `set -euo pipefail`,
  `GOT="$(curl … | sed …)"` fails while the pod is still starting, and `set -e` ends the script on
  the **first** poll with exit 1 and no message. The fix is `|| true` inside the substitution.
  For: **a check that always fails is read as noise**, and the next real failure is read the same way.

**A path deliberately outside a deployment's root is NAMED, never wildcarded.** Siblings that share
one copy of re-fetchable model weights keep it out of every restic schedule on purpose. The root
check knows that one path; anything else outside the root is a manifest pointing somewhere nobody
meant, which is the whole reason that check exists.

### One image, several deployments: the label ships no deployment's identity

HMC's "image and latest manifest" offers a label's value as **shipped** against the deployment's
own. A label that ships `DATABASE_URL=…/hmedia.db` or `HMEDIA_APP_ID=hmedia` lets a sibling that
takes "shipped" come up on a new empty database and fail the contract recheck as the wrong app.

**A label value that names the app is one deployment's value, not a default.** A database file, an
app id, a storage prefix, a cookie name: leave it out of the label and derive it in the app from the
base path (`/hmeme` → `hmeme`, `data/hmeme.db`), or write it with `{base}`. Then "mine" and
"shipped" are the same value and neither answer can move a deployment onto another's data.
`tests/test_label_identity.py` (hmedia) refuses a label value containing the label's `name`.

### The admin interface is reachable by name, on the LAN, over HTTPS

Every deployment gets `hm<app>.<domain>` through the reverse proxy with the
wildcard certificate, **from the day it exists**, before any tunnel, and even
if it is never published. Reasons:

- an IP and a port is not something anybody remembers;
- a wildcard record already resolves that name to the proxy, so **the moment
  the name exists it answers 404 for an app that is up** unless a router is
  added with it; a public name with no LAN name reads as "it works for me" from one machine;
- **a secure context is a capability, not a nicety.** Passkeys, the service
  worker, install-to-home-screen and the async clipboard are all withheld on
  plain `http://ip:port`. The LAN name over HTTPS is what makes them work
  without publishing anything.

Certificates are the proxy's job, from one DNS-01 wildcard — never a
per-app certificate, and never one obtained by exposing the app to get an
HTTP-01 challenge answered.

**An app's client trusts the platform's CA store, never a bundle of its own.**
A host installed without a public certificate serves its own self-signed one,
and HMC hands every pod that calls it a bundle through `SSL_CERT_FILE`,
`REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE` and `NODE_EXTRA_CA_CERTS`. A client that
reads none of them (`certifi.where()` passed in by hand, a CA list compiled
into the binary) fails `CERTIFICATE_VERIFY_FAILED` against HMC there and
nowhere else. Python's `ssl`/`urllib`, `requests`, `httpx`, Go, curl and Node honour them;
never turn verification off to get past it.

## 2c. A bought-in product, not one of ours

Same five allocations, plus the things that only apply when somebody else wrote it:

- **Pin the tag and know that pinning defeats a pull.** A pinned tag can never be upgraded by a
  pull, only by editing the tag; `!updatepods` reports success regardless.
- **Run it as our uid, not the image's.** Stock images assume `1000`, which is a real person here.
  Override `runAsUser`, and override **`args` rather than `command`**.
  For: overriding `command` loses the image's ENTRYPOINT and whatever it was reaping.
- **Read the health endpoint before trusting a probe.** Forgejo answers `303` at `/`, zerobyte
  answers `307`; a probe checking for `200` marks a healthy app dead. A distroless or shell-less
  image can take **no kube probe at all**.
- **A `200` is not "up": read the body.** UniFi's `/status` answers `200` with `"up":false` while it
  starts, and also after it gave up on a database it could not reach. Grep for the ready marker, and
  accept a migrating state.
  For: the failing probe is what makes podman restart the container; a status-code probe keeps a
  dead app "healthy".
- **Diff the image's copy of anything we shadow, on every update.**
  For: a bind-mount over a file inside the image is invisible to the changelog; a shadowed password
  policy silently discards an upstream breach-list check.
- **It gets the same name, the same certificate and the same LAN-only default** as one of ours.
  For: bought-in is not a reason to reach it by port number.

## 3. Sizing

Set limits on every container.
For: unlimited is not "no policy"; it is an OOM waiting to happen. Starting points, then correct
from measurement after a week:

| Shape | memory | cpu |
|---|---|---|
| Web app + SQLite | 512Mi | 1000m |
| Bursty parse/extract (forks per document, whole PDFs) | 1Gi | 2000m |
| Poller / worker sidecar | 512Mi | 1000m |
| cloudflared | 128Mi | 500m |

**Under HMC the number is HMC's, not the app's.** HMC's `docs/sizing.md` holds one memory limit and
storage size per app and household grade (S, M, L) and sends that memory at every install, update
and refresh; an app with no row there is refused. A limit in `hm-deploy.json` or `deploy/*.yaml` is a
starting point for that row, not what runs. A new app adds its row to HMC's table in the same
change it ships. **An app that needs more raises its row in HMC, not its own manifest.**
For: a higher figure in `hm-deploy.json` is ignored and the app runs at the row's value, OOM-killed
repeatedly. The operator's memory typed in an app's *Limits* wins over the row: for a household's
exception, not for a release.

**Size from the OOM log, not from `memory.peak`.** The cgroup counts page cache, so a container
reading big files sits at its limit while it is healthy. The kernel's `oom-kill` lines with
`anon-rss` near the limit are the signal. Size for the largest single request, not for the average.

**A Python app that decodes media or runs models in a threadpool hands memory back.** glibc
keeps what is freed in one arena per thread (8 x cores of them), so such a process idles at its
last peak and the next burst starts from there. Set `ENV MALLOC_ARENA_MAX=2` in the image, call
`malloc_trim(0)` (ctypes, best effort) after each heavy request, and run a model whose single call
is large (OCR on a 24 MP photo: ~0.5 GB) one at a time even when requests run in parallel. A kill
shows on HMC's Attention light and in the Alarm chat; do not learn of one from the phone.

**A model runtime sizes its thread pool from the host's cores, not the container's CPUs.**
onnxruntime (and torch, OpenBLAS alike) reads the machine's core count, so under a 1-2 CPU limit it
starts a thread per host core and the pages served by the same process wait behind them. Cap the
pool where the session is made (`intra_op_num_threads` 2, `inter_op_num_threads` 1; RapidOCR takes
them as `EngineConfig.onnxruntime.*`, as hmedia's `ppocr.py` does), and run background reading on a
thread with a higher nice value (Linux keeps nice per thread, and the pool's threads inherit it from
the thread that made the session).

**The pools no session sets are sized by environment, before numpy loads.** numpy's OpenBLAS,
OpenMP (tesseract, via pytesseract's subprocess) and OpenCV have no session to pass a number to:
they read `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`/`OMP_THREAD_LIMIT` and
`OPENCV_FOR_THREADS_NUM` once, when they load, and fall back to the host's cores; a 6-thread
OpenBLAS matmul in a 2-CPU scope raises loop latency from 3 to 93 ms, 1 thread keeps it at 3. Read
`/sys/fs/cgroup/cpu.max` as the first import of the entry module and `setdefault` each variable to
the quota minus one (at least 1), so the event loop keeps a core and a value the deployment sets
still wins (hmedia `app/cpu_quota.py`).

**Anything doing KDF or crypto on the login path gets ≥ 1000m.** At 250m a login reads as "hangs
after entering the OTP". Symptom shortcut: auth feels slow → check `OOMKilled` and `cpu.stat`
throttling before anything else.

> ⚠️ **Under ROOTLESS podman a memory limit can take the app down.** Podman writes `memory.max` into
> the pod's cgroup, and if systemd has not delegated the memory controller to that user slice the
> container refuses to start: `openat2 .../memory.max: no such file or directory` → `failed to
> start 1 containers`. `kube play --replace` has already removed the old pod, so the app is **down,
> not merely unlimited**. Delegate first (`Delegate=memory` on `user@.service`, then a fresh user
> session) and add the limit as its own step. **Do not go rootful for it**: homesrv delegates
> `cpuset cpu io memory pids` to `hmapps` (check
> `/sys/fs/cgroup/user.slice/user-<uid>.slice/user@<uid>.service/cgroup.controllers`), and a
> deploy script checks that file before it stops anything.

## 4. Access rules

- **The app authenticates every route itself.** Do not "simplify" auth into the reverse proxy.
  For: whenever a Cloudflare Tunnel exists the WAN path hits the app on `localhost` and **never
  traverses Traefik**; the `intranet` middleware is then a LAN control only.
- **Lockout per account and per IP**, persisted across restarts. Per-account tight (a human
  mistypes twice, not five times), per-IP loose so one bad actor on a shared NAT can't lock out the
  household. List the trusted proxy CIDRs explicitly, or the lockout bans the tunnel.
- **Unauthorised reads return 404, not 403.** For: existence is information.
- **No self-registration, and no local account in an app** (contract 2.0: the token carries the
  level). HMC's first admin is created once by a bootstrap that is inert afterwards; the SOPS secret
  is one of three legitimate sources for it (`blocks/onboarding.md` §1). Session-signing keys must
  be rotatable (rotation signs everyone out, nothing worse).

### An `<img>` can only send a cookie, so `Secure` is decided per request

An image request cannot carry an `Authorization` header. Image routes must authenticate (open ones
make the whole library readable by walking ids), so **the session cookie is the only credential
they have**, and anything that stops the browser keeping that cookie breaks every picture in the app.

`Secure` is exactly such a thing: a `Secure` cookie is silently discarded over `http://`. A static
`COOKIE_SECURE = True` makes every image route answer **401** when the app is reached on the LAN as
`http://<ip>:<port>`, reported from a phone as "image failed to load".

**It looks fine on a desktop: Chromium treats `http://localhost` as a trustworthy origin and keeps a
`Secure` cookie there; WebKit does not.** On a phone the host is not localhost, so Chrome fails
there too. **Drive both engines, and do not trust a localhost result about a cookie.**

**Decide it per request, and make the rule monotone.** `Secure` when the request really arrived over
TLS, or when a proxy says `X-Forwarded-Proto: https`, or when an operator has forced it on for an
instance that is never reachable over plain HTTP; otherwise not. A header may only ever *add*
`Secure`, never remove it.
For: a forged `https` gives the forger a stricter cookie, and a forged `http` cannot weaken a
request that genuinely came over TLS, which is what makes trusting an untrusted header safe (the same
reasoning as a `/metrics` gate read in the other direction).

**Then match the attributes on logout.** A delete is a `Set-Cookie` with a past expiry, and it only
replaces a cookie whose name, path, `SameSite` and `Secure` agree. Mismatch them and the browser
keeps the session.

**A test that patches the cause away is not covering the case; it is hiding it.** A session-cookie
test that monkeypatches `COOKIE_SECURE` off, with a docstring saying the app needs it off on the LAN,
writes the bug into the suite next to the workaround that stops anybody meeting it. Look at what the
test does before believing it.

### What a Cloudflare Tunnel does to uploads

An app published through a tunnel inherits two limits that are **not** ours and are invisible until
a real phone hits them:

- **100 MB per request body** on the free plan. Over it, the edge answers **413 in about a second**
  and the origin never sees the request, so the app cannot explain what happened. Reject oversized
  files *client-side* with a sentence.
- **~100 seconds per request.** A slow uplink turns a legal 30 MB upload into a body that is cut
  mid-stream: `cloudflared` logs *"Incoming request ended abruptly: context canceled"* and the app
  raises `ClientDisconnect` inside `await request.form()`.

**The fix is one file per request**, sequentially, from the browser, with progress, not a bigger
limit. It turns an all-or-nothing batch into independent uploads where a failure names its file.
Catch `ClientDisconnect` and answer it; a traceback in the log is not an answer to the person holding
the phone. **On the LAN neither limit exists**, so keep the plain form working for the no-JavaScript path.

### Holding a credential for another service

When one of our apps holds a key to another service:

- **Per user, not per app.** For: one service key that sees everything makes the blast radius of a
  bug in an internet-facing app the *whole other service*; a per-user key bounds it to one person.
- **Scoped at the far end.** Ask for the permission list the app needs (upload, view, download,
  album read/create/update) and **no delete**.
  For: the worst a compromise can do is add, never destroy.
- **Sealed at rest with a secret that is not in the database.** The secret lives in the pod Secret
  (SOPS+age in the repo). It protects a *copy* of the database (a restic snapshot, a stray file) and
  nothing more, because a compromised running process holds both halves.
- **Authorise by membership, not by capability.** Serve an object because a row says it belongs to
  something the caller may see, **never** because the stored credential happens to be able to fetch
  it. Put the rule in one function (hmtrip: `photos.may_serve`) so no route can forget it.
  For: the capability check turns one leaked id into a proxy over everything the key can reach.
- **Never tunnel the other service to make this easier.** The other service stays LAN-only and the
  app proxies the bytes.
  For: publishing it trades a bounded proxy for an internet-facing library.

## 5. Publishing it through Cloudflare

**Run the publication pass FIRST — `blocks/security.md`, "Before it goes on the internet".**
For: attaching a tunnel is the moment every route stops being protected by being unreachable. A
tunnel is opt-in per app, after that pass, and never bundled into the release that adds the feature
it is meant to expose.

- **A dedicated tunnel per app**, as a sidecar in the pod.
  For: separate tunnels so one outage cannot take two services down; a sidecar dials out and opens
  nothing inbound.
- **If the origin is a HOST port, the tunnel cannot be a sidecar.** It needs `hostNetwork: true` in
  a pod of its own, because a sidecar shares the app pod's network namespace and `localhost` there
  is the pod, not the host (hmtree's `cftunnel`). That is how a tunnel gets left behind in the other
  podman store when the app moves, so say in the services map row, by name, which store it is in.
  **The tunnel is part of the app, not scenery around it.**
- **A split-out tunnel gets its own quadlet, or the app is published only until the next reboot.**
  A sidecar is covered by the app's unit; a tunnel that is its own pod is its own deployment, and one
  started by hand does not come back. **The failure is silent and invisible from inside**: the LAN
  name still answers through Traefik, so the app looks healthy from the house; what is gone is the
  path used by whoever is not at home. Nothing pages, because nothing on the LAN is wrong.
- **Publishing and un-publishing is one script, and it drives systemd.** Keep the two decisions
  separate from starting the app, but make the script write the token ConfigMap and then
  `systemctl [--user] restart <tunnel>`, never `kube play` (which gives the pod a second owner).
  Have it refuse to run as the wrong user. Make it say that **`--down` stops rather than disables**,
  or a reboot quietly puts the app back on the internet.
- **The public probe is the only thing that can see this**, so it is not optional and not a
  duplicate of the local one (§6 says two probes). Alert on it separately from the app being down.
  For: they mean different things and have different fixes.
- Origin is **`http://localhost:<port>`**, plain HTTP. `https://` gives error 1002.
- **Delete any stale A/AAAA for the name** or the edge never enters the tunnel (1016). The Public
  Hostname creates the `cfargotunnel.com` CNAME itself.
- WAF: **never Bot Fight Mode**, never challenge `/api/*` or token endpoints.
  For: apps and PWAs are not browsers and will break. Rate-limit the auth endpoints only.
- **Cloudflare Access breaks the blackbox probe** (login redirect → "service down") and breaks
  native clients. If it goes on, bypass it for the prober; don't delete the local probe.
- **Split-brain DNS:** the LAN resolver answers `192.168.15.10` while the public AAAA wins for
  v6-first clients, so `curl https://<name>` *from the LAN* silently tests Traefik. Force the edge
  with `--resolve` and check the tunnel's request counter moved.
- Tunnel token goes in the app's SOPS secret.

## 6. Monitoring — before it is called done

- **Two probes**: `<app>_local` against the real health endpoint (the liveness signal), and the
  public name (an edge/tunnel check, *not* liveness). Note in `prometheus.yml` which is which, and
  how deep the health endpoint actually goes.
- **Tunnel health is Prometheus**, not a container probe: scrape
  `cloudflared_tunnel_ha_connections` on the sidecar's metrics port; `0` means down while the
  container still shows "Up".
- Keep probe scrape intervals **under 5m**.
  For: past that the series drops out of the alert's lookback → `NoData` → `noDataState: OK` → the
  rule silently can never fire.
- **An alert's text prints the value step, never the threshold step.** In Grafana's
  `$values.<refId>.Value`, a `threshold` expression's value is its verdict, `1` when firing, so
  "storing {{ $values.B.Value }} items a minute" with `B` the threshold reads "1 items a minute".
  Name the query or the reduce step (`A`), and say who is left out of a rule, and why, in its
  `description` annotation, since the chat template prints `summary` only.
- Add the row to `hm/docs/server-services-map.md` in the same pass (containers, image, ports, uid,
  ConfigMap/Secret keys, deviations).

## 7. Backups

**A data path gets a restic schedule the day it gets its first byte.** Example shape: zerobyte
schedule `<app>`, volume `data`, `include_paths: ["/<app>"]`, 02:00 daily. Verify with the
schedule's `last_backup_status`, not with the fact that it exists.
For: a path without a schedule exists in exactly one copy.

- **SQLite is not safe to hot-copy.** The app takes its own WAL-safe snapshot into its `snapshots`
  directory and restic copies that *and* the live file: the snapshot is the consistent one. It is
  taken **on request, never on a timer** (contract 1.3): HMC triggers it and then zerobyte, so the
  two cannot run out of order. The reasons are in `blocks/backup.md`.
- **One storage layout for every app HMC deploys:** `<root>/data/<app>/{data,config,snapshots}`,
  mounted at the container paths the app declares in `storage` (`contract/spec.md` §8). A restore
  and a transfer find everything by the app's name.
- A rootless app's volume under `/home` rides the `user_data` schedule. That is coverage by
  accident; write it down in the services map or the next reshuffle drops it.
- **A restore is not a backup until it has been restored once.** Do one, note the date.

## 8. Source, drift, secrets

- **Repo on the forge from the first commit.** For: image tags are not a history.
- **Manifest in `paths.map`** (`kubesec` type) so `/diff` catches deployed-vs-repo drift, and a
  rootless quadlet registered the same way.
  For: a committed copy nothing compares to the live one is a record, not a check.
- **THE MIRROR IS WRITTEN BY WHATEVER DEPLOYS, NEVER BY A PERSON REMEMBERING.**
  An app that owns its manifest and is *also* mirrored into `hm/kube/` has **two copies**, and
  `hm/sync.sh --deploy` applies the `hm` one. The mirror is a second source of truth that
  overwrites the first, and nothing in `sync.sh` knows which is newer.
  For: a stale mirror rolls a live app back several releases, and silently re-imposes a setting
  somebody removed on purpose (a `readOnly: true` on a mount). **That is worse than a rollback that
  only moves a number**, because the version is visible in `/api/version` and the mount is not.

  **For an HMC-managed app, hm pulls HMC's manifest and nothing else writes the mirror.** An
  HMC-managed app's deploy script must not copy its manifest over the mirror: it would put the repo
  copy over the rendered one. Leave the mirror **uncommitted**: committing from a deploy script
  buries a config change inside an unrelated commit, and `git status` in `hm` is then the reminder.

  `/diff` catches the live file drifting from the repo, a different question from the two repo
  copies drifting from each other, which it is blind to: both copies can be internally consistent
  with what is deployed at the moment you look. **Any app with a mirror needs this rule.**

- **A config file the app writes is `pulled` in `paths.map`, never `file`.** Once a setting moves
  into the UI (no setting needs a shell), the live file is the source and the repo copy is a record.
  Type `pulled`: `--pull` copies, `--status` reports drift, `--deploy` prints `SKIP` and never writes.
  For: a `file` entry makes `sync.sh --deploy` copy the record back over the live file, undoing a UI
  save with no error (the same failure as the mirror above, one level down: a second source of truth
  that wins by being deployed).
- **A rootless path needs its reload run as that user.** `paths.map` runs its reload commands as
  root, so a rootless entry carries `su - <user> -c 'systemctl --user daemon-reload'`.
  For: a bare `daemon-reload` exits 0 and changes nothing, the worst kind of wrong.
- Secrets in `kube/<app>.secret.sops.yaml` (SOPS+age); the live file is `0600`; never a plaintext
  `*.secret.yaml` in the repo.
- **A configuration file a repo or the declarations carry never holds a credential.** The
  credential sits in a file of its own beside it that the product reads, and that file is not
  carried: Grafana `$__file{...}`, Prometheus `authorization.credentials_file`, mktxp
  `credentials_file`.
  For: a mirror copies whatever the file holds, so a credential inside it sits in clear in git.
- **An upstream API's error body is not safe to show or log.** A validation error often echoes the
  request back, and a request that sets a credential then puts it in the error text. Parse the
  error, drop the echoed input, keep the message; never splice a raw upstream body into a message,
  audit row or log line.
- Same pass, always: the app doc, `hm/docs/server-services-map.md`, `hm/docs/operations.md`.

- **Renaming a kube pod: stop the unit while the OLD file is still installed.** Quadlet's stop is
  `podman kube down <file>`, which removes only the pods that file names. Install the renamed file
  first and the restart misses the old pod, which keeps running beside the new one: two writers on
  one SQLite database. Order: stop, install, start.
- **Stopping a kube app for a test: stop its unit, never `podman stop` the container.** A manual
  `podman stop` is a user stop, so `restart=always` does not bring it back; the
  `--service-container` then exits and the unit's `ExecStopPost` (`podman kube down`) removes the
  pod. Use `systemctl --user -M <user>@ stop|start <app>`.
- **Moving a value from a podman secret into an in-file Secret doc: remove the podman secret
  between stop and start.** `kube play` accepts a Secret doc whose name an existing podman secret
  already uses, with no error, so which content the pod gets is left to chance. Encrypt the value
  into SOPS, compare hashes, stop, `podman secret rm`, start, then compare the hash of the variable
  inside the running container.

## 8c. CI: GitHub Actions, and make it go red once

Public repos run on GitHub's hosted runners: `.github/workflows/ci.yml`, `actions/checkout`, the suite in
`python:3.13-slim`, then on `main` the image to `ghcr.io` with the job's own `GITHUB_TOKEN`
(`packages: write` on that job only). A new image package starts private: make it public once.
What follows describes a self-hosted forge and runner; the rules about tests, tags and pins hold for both.

the forge has Forgejo Actions and homesrv runs one `forgejo-runner` (the `ci` stack, uid 10131,
registered **user-scoped**, so a repo needs no runner of its own). A repo gets CI by adding
`.forgejo/workflows/ci.yml` with `runs-on: homesrv`; the job container is
`docker.io/library/node:22-bookworm`, which carries node, git **and** python3, so a typecheck and a
Python check need one image and no install step.

- **Turn Actions on for the repo, or the workflow never runs.** A repo can have Actions disabled
  (`has_actions: false`), and then a pushed `.forgejo/workflows/ci.yml` queues **nothing**: no
  failed run, no red mark, just an empty Actions list that reads as "not picked up yet". Check it
  when adding the first workflow, and fix it with
  `curl -X PATCH -H "Authorization: token $FORGE_TOKEN" -H 'Content-Type: application/json'
  -d '{"has_actions":true}' https://api.github.com/repos/labmk/<repo>`. Then wait for
  a run to appear before trusting a green PR: no run is not a pass.

- **Check out with a plain `git fetch`, not `actions/checkout`.**
  For: a JS action is fetched from code.forgejo.org on every run, which makes every CI run depend on
  somebody else's uptime (a build-time fetch answering **HTTP 429** blocks a ship). Fetch from the
  forge's own host port (`http://192.168.15.10:3300`); it also skips Traefik, its TLS and its
  `intranet` allowlist, none of which a job on that host needs. The token goes in
  `http.extraheader`, never in the remote URL: a URL is printed on error, stored in `.git/config`
  and visible in `ps`.
- **A file an image build downloads itself is retried and checked against a pinned SHA256.** Ten
  tries with a short timeout and a growing pause, catching a cut-off transfer as well as a timeout.
  For: the publish step runs only after the merge, so one stall on somebody else's server leaves
  `main` with a VERSION that has no image. `pip` and `npm` retry on their own; `urllib` and a plain
  `curl` do not (`curl --retry 10 --retry-all-errors`).
- **A version gate in CI needs the base branch, with history.** Fetch `"$GITHUB_REF" main:main`
  without `--depth`: `version-check` compares against the merge base with `main`, and a missing base
  fails.
- **A job token reads its own repo and nothing else, so CI cannot fetch hmkit.** hmkit is
  private; `${{ secrets.GITHUB_TOKEN }}` is scoped to the repository the run belongs to, and a
  fetch of `labmk/hmkit/archive/main.tar.gz` answers **404**, not 403, which reads like a wrong
  path. Do not answer it with a personal token in a repo secret: that token writes every repo.
  **Pin the tools into the app** instead, as `vendor/hmkit/` plus a `PIN` file naming the hmkit
  version and commit, and keep `vendor/` out of the image.
  For: the contract version an app passes belongs to the app, and a gate that tracks hmkit `main`
  can turn an app red with no change in the app.
- **An additive key is not additive to a consumer that checks with a pinned tool.** `hmcontract`
  refuses keys it does not list, and HMC validates every classify page with its vendored copy at
  runtime, so a producer that ships a new response key before HMC re-vendors fails every measurement
  on "unknown key". Order a new response key as **kit, then every consumer's vendor, then the
  producer**, and grep consumers for `vendor/hmkit/PIN` before shipping the producer.
- **A gate tool's fix counts only once HMC vendors it.** HMC runs `contract-check` and
  `mount-check` from its own `vendor/hmkit/` at every enrol and Update; the app's copy only runs in
  the app's CI, so an app can pass CI and be left *pending* by HMC's older copy. Same order as a new
  key: **kit, then HMC's vendor (merged and running), then the app that relies on it.**
- **Re-vendoring the kit does not raise the minor an app declares.** An app's `contract` is the
  newest minor it implements in full; an additive key from a later minor is adopted beside it, and
  HMC reads such keys at any declared minor (`ingest.scan` in HMC `app/routing.py`, `badge` the same).
  So an app that does not serve reset, menu, sync and staging declares `ingest.scan` without moving
  its number. Say which later keys are adopted in the app's `vendor/hmkit/PIN`.
  For: raising the number to the kit's minor claims features the app does not serve.
- **Typecheck separately from the build, because the build does not do it.** `vite build` hands the
  files to esbuild, which strips the types and emits regardless, so a type error ships a bundle
  that fails in somebody's browser. Run `tsc --noEmit` in CI **and** as a step in the image build,
  on the same argument as `python -m compileall` in a Python stage.
  For: a broken source must fail the build, not the pod.
- **Make the check fail once, on purpose, and watch it.** For: a green tick nobody has seen go red
  certifies that a job ran, not that it looked at anything. Example: a throwaway branch drops one
  key from `ru.json`, `tools/check_i18n.py` fails with the key named, the branch is deleted. It
  costs one push.
- **The PR head must equal the qualified local revision before merge.** Compare the forge's current
  head SHA with the clean checkout's qualified commit, and push any final local commits before
  treating earlier green checks as current. After merge, verify that main contains the qualified
  revision or its exact source before closing an issue or installing the artifact.
  For: a successful merge proves only the remote head; a merge of an older pushed head leaves later
  local commits undelivered.
- **Browser harnesses stay out of CI.**
  For: they drive a running instance with real data; CI has neither, and a suite that cannot run
  turns into a suite nobody trusts.
- **`node:22-bookworm` carries python3 and NOT pip.** `python3 -m pip` is "No module named pip" and
  `python3 -m venv` fails with *"ensurepip is not available"*; Debian ships those separately, and
  `python3 -m venv --help` works anyway, so a check that the image "has venv" passes and the
  workflow still dies. It is fine for running a stdlib script (`check_i18n.py`); it is not a python
  environment.
- **A job that needs something else takes its own `container:`.** Jobs are independent, the runner
  caches images (`force_pull: false`), and a pytest job belongs in **the runtime the app image
  ships** (`python:3.13-slim` if the image is).
  For: a CI result cannot then disagree with the image over a version. That image has no git, and the
  answer is not `apt-get`: the forge serves a commit as a tarball at
  `/api/v1/repos/<repo>/archive/<sha>.tar.gz`, which the stdlib fetches in ten lines and which keeps
  the run inside the LAN. **Do not put a distribution mirror between a push and a test result**; it
  is the `actions/checkout` dependency in another currency.
- **Trigger on `push: branches: [main]` plus `pull_request`, and run pytest with
  `pytest-xdist -n auto`.** The PR checks the branch; main's push checks the merge and publishes.
  For: a bare `push:` also fires on every branch push, so the suite runs twice per PR and a third
  time at merge on homesrv's one serial runner. `-n auto` on 6 cores cut a 266 s run to 53 s, provided
  no test shares a file once each takes `tmp_path`. A suite that fails only in parallel shares
  state: give the test its own directory, do not drop `-n`.
- **A test that asserts "these ran at the same time" meets at a `threading.Barrier`, never a
  wall-clock bound.** Under `-n auto` every core is busy, so a thread started 0.02 s after another
  can begin after the first one's 0.2 s sleep has ended, and two 0.3 s calls side by side can take
  over 0.55 s. Each call waits at a barrier for the others (with a timeout of a few seconds); run
  one after the other, the barrier breaks and the test still fails, so it proves the same thing
  without a timing guess.
- **Point every write directory at a per-worker scratch dir before the app imports its settings,
  and hash passwords at minimum cost in tests.** bcrypt cost 12 on the account every test seeds is
  0.28 s a test, a disk SQLite file rebuilt around each test waits on fsync, and an uploads dir that
  defaults to `./data` accumulates files that export tests then archive. Scratch dir per
  `PYTEST_XDIST_WORKER` on tmpfs, cost 4: a 27-minute suite ran in 40 s with `-n auto`, no test
  removed. Keep the directory's path in the environment (a conftest imported as `conftest` and
  `tests.conftest` runs twice) and remove it only from the process that made it (a subprocess test
  inherits the variable, and its exit deletes the database mid-run). A long suite is a fixture to
  profile before it is a list of tests to delete; a repo whose CI job runs no pytest is not green.
- **A suite that must run in the image under test cannot do so here**, because a job gets no podman
  socket and `valid_volumes: []` stops it mounting one. Run the same files against the checkout in
  CI as the early warning and keep the image run as the thing that gates a deploy. The suite then
  has **two layouts to resolve paths in**: `blocks/testing.md` → "A scan over a tree that is not there".
- **The runner's deviation is recorded where it is granted.** It runs rootless as host user `hmci`
  and starts jobs through hmci's own podman socket: a workflow reaches hmci's store, not root and
  not the apps under `hmapps`. `valid_volumes: []` stops a workflow bind-mounting the host into its
  own job. **Do not relax it to make a workflow convenient.**
  For: a workflow that needs the host mounted is doing a deploy, and a deploy is not CI.
- **An image is built in a job with buildah, daemonless:** `container: quay.io/buildah/stable`,
  `STORAGE_DRIVER=vfs`, `BUILDAH_ISOLATION=chroot`, then `buildah build` and `buildah push`. It needs
  no privilege the rootless runner does not give. Push with a `write:package` token held as the
  Actions secret `PACKAGE_TOKEN` (one user-level secret on `mikolas` covers every repo), on a push to
  `main` after the suite (`needs:`), and **never overwrite a published tag**.
  For: a rebuild of the same merge takes newer distribution packages under the same name, and a host
  that already pulled it disagrees with one that had not. Check the manifest first and skip **only
  when the published image's `org.opencontainers.image.revision` label is this commit**; a tag from
  another commit is a VERSION taken twice and must fail red. Two branches that both move 2.43.1 to
  2.43.2 merge without a conflict, and a bare "exists, skip" goes green while the second change never
  ships. Read the label from the manifest's `config.digest` blob (`/v2/<repo>/blobs/<digest>`,
  `curl -L`); hmtrip's `ci.yml` has the step.
- **The workflow that publishes also takes `workflow_dispatch:`**, and the publish steps run on
  `(push || workflow_dispatch) && refs/heads/main`. Re-run with
  `POST /api/v1/repos/<repo>/actions/workflows/ci.yml/dispatches {"ref": "main"}`.
  For: Forgejo has no API to re-run a job and its web re-run route needs a browser session (CSRF,
  answers 400 to a token), so a publish that failed for a reason outside the commit (a missing
  secret, a registry hiccup) is otherwise re-run only by a person clicking, or by a version bump that
  publishes a different tag.
- **Our apps carry their deploy half in the image** (contract 1.4 §9): the publish step builds with
  `--label "hm.deploy=<hm-deploy.json on one line>"`, after `tools/deploy-check` passed on the file.
  For: an image pushed without it cannot be offered on HMC's first-setup apps page of a new host,
  and nothing else notices; the label is only read there.
- **A test that reads the built frontend is marked to skip without it.** The python tests job has
  no node and no `web/dist`; a bundle test without the marker fails there and nowhere else, and
  since `publish` `needs:` the suite, it silently stops every image. Keep one marker per module
  (`built = pytest.mark.skipif(not DIST.exists(), ...)`) and use it on every test that opens a
  bundle file.
- **A CI hook that skips on a missing resource sees only an error the test itself raises.** When the
  code under test catches the error and degrades (logs it, leaves the item out), the test fails on
  its assertion instead and the hook does not apply: a sync walk that drops a kit it cannot render
  without a font turns the kit-resource test red in the font-less job and stops publish. Such a test
  asks for the resource first (`find_font()` at its top), so the absence raises where the hook can see it.
- **"Published" means the registry answers for the tag**, not that the PR merged. A red tests job
  stops `publish` silently, so before reporting a release as published, ask for the manifest
  (`GET /v2/<owner>/<app>/manifests/v<NNNN>` → 200).
- **A suite run on the server must not reach the server's own services by their default paths.**
  homesrv is also where suites run, so a default socket or `/cnfg` path in a test is the live one: a
  test client that asks the real agent socket at startup picks up live state. Stub the transport in
  the shared fixture; a test that wants a fake patches its own. **The same for the internet and for
  host caches**: a suite that fetches map tiles and forecasts live and caches them in the host's
  `/data/tiles` passes on homesrv only while that cache is warm, and fails on a Mac with no writable
  cache. Turn every outside source off and point every cache at a temp dir in the shared fixture,
  before the app is imported.
- **The push run and the PR run of one commit can run at the same time on the one host runner.**
  A step that binds a fixed port (`mock-hmc --port 8790`) then fails in one of them and passes in
  the other. Bind port 0 and read the port back, or derive it from the run number; until then, a red
  push run beside a green PR run of the same sha is re-run, not merged around.
- **Probing for a free port and passing it on is not "bind port 0".** `bind(0)`, read, close,
  then hand the number to a child: under parallel workers two probes can get the same port, the
  second child dies on `EADDRINUSE`, and a readiness poll on that port is answered by the first
  child, so the test talks to someone else's server and loses it mid-step (`RemoteDisconnected`).
  The child binds port 0 itself and reports the port (`mock-hmc --port 0` prints it on its startup
  line); the caller reads it there.
- **No job-level `if:` on a job with `needs:`** on forgejo runner 6.4.0: the runner logs
  "'runs-on' key not defined in checks/<needed job>" and terminates the job as failed, on every
  event. Put the condition on each step instead; the same warning still prints, harmless, and the
  steps are skipped. It also holds without `needs:`: a job-level `if:` that skips publish on pull
  requests shows the skipped job as "Failing after 0s", a red check.
- **A tests job's time is mostly install, not tests.** pytest is 7-20 s of a 28-180 s job; container
  start and `pip install` are the rest, and removing tests saves under 1 s. Cut CI time by running
  once per change (push to `main` plus `pull_request`) and by caching or slimming the install, not
  by deleting checks.
- **A job maps only 65536 uids.** It runs as root, so `os.geteuid() == 0` is true, but a `chown` to
  a uid past 65535 is **EINVAL**. A test double that models a real subuid range (`100000 + n`) passes
  on the host as real root and fails in CI. Keep fake host uids under 65536, and do not let a test
  ask the job's `/etc/passwd` for a host user it does not have.

## 8a-bis. A build ARG that defaults to a REAL old tag turns a forgotten flag into a green lie

A test image is built `FROM` the image under test, which removes the second copy of the code. A
`FROM` line cannot read a file, so the tag comes in as `--build-arg TAG=`. With `ARG TAG=<real tag>`
as a default, forgetting the flag **succeeds**: it builds on an old image, runs the whole suite
against that code, and comes out **tagged with the new number**, reporting a pass against code that
is not the change.

**Give the ARG no default.** `FROM localhost/<app>-backend:` is an invalid reference, so the build
fails where the mistake was made, loudly, with nothing to mistake for a pass. A default that names a
tag which does not exist would do as well; one that names a tag which *does* is the trap.

**The general form: a fallback is only safe where the wrong answer is visibly wrong.**
For: a green run against the wrong code, wearing the right label, is worse than no run; it is the
one artefact a release is signed off on.

## 8a-ter. `podman save` of several images puts every tag on the first one

Copying several images into the rootless user's store with `podman save a b c | podman load`, without
`--multi-image-archive`, produces a docker-archive of **one** image carrying all the names: the root
store shows three IDs, the rootless store one. A drill then "updates" `:good` to `:noboot` and passes
a rollback that never had a broken image to roll back from.

**Pass `--multi-image-archive` (`-m`) whenever `podman save` gets more than one image, and compare
`podman images --format '{{.Tag}} {{.ID}}'` on the receiving side.**
For: same family as 8a-bis; the wrong image under the right label is the failure no test notices.

## 8b. Versioning — one number, and the image tag IS that number

**`VERSION` at the repository root is the source of truth.** `x.yy.z`, starting at `0.00.1`: the
middle position is **always two digits**, written with its leading zero.

| position | moves when | example |
|---|---|---|
| **x** major | the technology changes — a framework, a storage engine, the shape of the thing | `1.04.2` → `2.00.0` |
| **yy** minor | new functionality | `1.01.6` → `1.02.0` |
| **z** patch | a bug fix or an improvement | `1.01.5` → `1.01.6` |

**Every code or documentation change moves exactly one position**, and moving one resets the ones
below it: `1.01.6` plus new functionality is `1.02.0`, never `1.02.6`.
For: a change with no version bump is a change nobody can name afterwards.

**The deployed image tag is the version with the dots taken out:** `1.02.0` ships as
`localhost/<app>:v1020`, and `1.01.6` as `:v1016`. Every tag is **four digits**, one for x, two for
yy, one for z.
For: `podman ps` then answers "which version is running" with no lookup table, and the tag on the
container, the string compiled into the image, the OTLP `service.version` and the line in a
diagnostics export are all the same number and **cannot drift apart**.

**The limits.** At `z` = 9 the next patch moves `yy` (`1.02.9` → `1.03.0`); at `yy` = 99 the next
feature moves `x`. `x` and `z` stay one digit. The fixed width keeps the tag unambiguous: `1.10.0` is
`:v1100` and nothing else produces it, because `11.0.0` is not a version this scheme can write.

**`yy` is two digits.**
For: with one digit the tenth feature forces a major and `x` stops meaning "the technology changed".
Zero-padding is safe here because the width is fixed at four digits, so `v0120` and `v120` cannot
both be meant.

**Migrating an existing number: pad it, do not renumber it.** `5.8.2` is `5.08.2`; majors already
spent stay spent. The adoption commit moves one position as any change does, and the running tag
changes shape at the next build (`:v582` is followed by `:v5083`, not by `:v583`).

**Put the version IN the image, never in the build command.** `COPY VERSION /app/VERSION`, read at
startup. Serve it from an **unauthenticated** `/api/version`.
For: a `--build-arg` lets the tag and the string inside the image disagree; and a version you can
only read while signed in is one you cannot quote when signing in is what is broken.

**Where a repo stands is NOT written in prose.**
For: a version in prose rots exactly like a count, while reading as authoritative. Every repo's
`VERSION` is the record and `podman ps` is the running tag; `tools/version-check <repo>` prints both.

`tools/version-check <repo>` fails when a branch changes files without moving `VERSION`.

**The deploy manifest carries the version a SECOND time, and that copy is the one that rots.** A
release can move `VERSION`, get a PR and merge while `image:` in `deploy/*.yaml` stays at the old
tag: the release lives in `main` and nowhere else, and the pods run older code. **Every other check
passes meanwhile**: `version-check` is green because `VERSION` moved, the suite is green because it
is built from a freshly built image, `podman ps` shows healthy pods without saying which release,
and `/api/version` answers correctly for whatever is actually running. Nothing in the chain compares
the tag in the manifest to the number in the file.

So **the release commit moves the manifest tag with the code.** `tools/version-check` warns when a
manifest in `deploy/` or `kube/` names a tag other than the current `VERSION`: a warning and not a
failure, because the tag legitimately lags between writing the code and deploying it.
For: the failure mode it closes is not being wrong, it is **being told nothing**.

**Templates shipped with an app need a failing release gate.** The warning remains appropriate for
HMC-owned mirrors whose pins change only after deployment. A template shipped with the app instead
selects that release's image: require every expected template to exist and match VERSION before
publication, and refuse a stale selected manifest before changing a unit installed from it. Provide
a tag-only repair path so refreshing pins cannot regenerate unrelated settings. Demonstrate that
stale and missing templates fail, and that repair preserves other bytes.
For: shipped templates stay on an old release while HMC's independent update flow and every source
check pass.

Two details of the tool. It runs **before the early exits too**, including "on `main`, nothing
changed" (a check that only fired on a feature branch would miss a stale tag on `main`). And when it
finds no manifest at all it **says so** rather than printing a clean line: manifests that live in
`hm/kube/`, not in the app's own repo, leave it sweeping an empty set. That is `blocks/testing.md`'s
vacuous-scan rule meeting the tool written to enforce this one: a check that locates its subject
with a glob can always resolve to nothing.

**And the tag only tells the truth if the image was built AFTER the last edit.** The version number
cannot catch this: build `:v300`, run the suite against it, change one more file, deploy: the earlier
build ships under the same tag, with `/api/version` answering `3.0.0` the whole time because that
string was correct. A changed `sw.js` goes out precaching a shell that no longer matches its own
`index.html`, on the stickiest thing an app ships. **Build last, or rebuild before deploying**, and if
a tag is ever rebuilt, redeploy it rather than assuming the running pod picked it up.

**A build that SUCCEEDS is not a build that runs.** An interpreted backend is copied into the image
and never compiled, so a syntax error builds, tags and ships, and falls over only when uvicorn
imports it: a pod restart-looping while the tag says the release shipped. One line in the
Containerfile, one second of build time:

```dockerfile
COPY backend /app/backend
RUN python -m compileall -q /app/backend    # a syntax error fails the BUILD, not the pod
```

It is not a test suite; it proves only that every file parses.
For: that is the class of failure a suite is least likely to be run for, the one-line fix at the end
of a sitting.

**Verify a deploy against what the EDGE SERVES, never against the checkout.** Fetch the deployed
asset and check *that*: `curl https://<app>/sw.js | grep VERSION`.
For: `grep` in the working tree answers a question nobody asked (the file on disk has the change,
you just wrote it). Same discipline as the `--resolve` rule in §5, one layer down: ask the thing
that is actually serving.

## 9. Open-sourcing it

What a public repository holds, and which third-party licences may come in: `blocks/oss.md`. This kit
is published too, so it follows the same rules as an app.

**The blocking item, ahead of all of that: no real people in the repo or the image.** A seed of real
relatives (names and birth years, most of them living) copied into the image by `COPY seed /seed` and
imported at first start is the case. Ship invented sample data (`seed/sample.ged`).

**Packaging and real data never share a tree.** Packaging lives in the git repo; a real corpus lives
somewhere that is never published.
For: a staging tree with both is one copy away from a leak.

The general rule: **the deployment and the public repo are different artifacts.** What runs at home
may be full of family data; the repo must be installable by a stranger who has none.

**Nor one deployment's details as a code default** (an address, a domain, a registry, an
account's OAuth client): typed on a page or set in the deployment's stack file, the default is what
a stranger's install sees. Evidence and the check: `blocks/oss.md`.

## 10. What we deliberately don't do

No Kubernetes, no service mesh, no OIDC/IdP (there is no Authentik here), no per-app Postgres or
Redis at family scale, no `:latest` on our own images, no secrets in ConfigMaps, and no auth
delegated to the reverse proxy.

## 11. How a finding gets in here

The session that finds something writes it down. **Land it in the same
sitting, in its own PR.**
For: a rule landed by somebody who had not hit the bug arrives without its reason, and a trap
explained in a pull request description is lost once the PR is merged.

**Does it belong here at all?** Ask: *would a second app hit this?* If yes it is guidance; if it is
true of one app only, it goes in that app's own doc and stops there.

**Then, by target:**

| The rule is about | It goes in | Who lands it |
|---|---|---|
| colour, type, spacing, a CSS trap | `design/style.md` | same session, own PR |
| PWA, offline, service worker, navigation, an iOS trap | `design/webapp.md` | same session, own PR |
| build, deploy, probes, sizing, backups, publication | this file | same session, own PR |
| how we work at all | `AGENTS.md` | same session, own PR |
| this one app's behaviour | the app's own repo docs | same session, same PR as the fix |

`promote: <the rule>` on `labmk/hmkit` is only for a rule that genuinely **cannot** be landed now:
it needs the operator or a decision that is not yours. It carries the **finished text** (not a hint
to write it later), the evidence and `--verify "grep -q '<phrase>' <file>"`. Everything else goes
straight in.

**Put it where it will be met, not at the end of the file.** The sizing trap belongs *in* §3 next to
the limits it contradicts, the probe trap *in* §2 next to the probe rule. Renumber if you must.
For: a promotion appended as a trailing section is one nobody reads, and a wrong number is cheaper
than a rule filed where the reader is not looking. Keep the reason attached: a rule without its
reason gets removed by the next person who finds it inconvenient.
