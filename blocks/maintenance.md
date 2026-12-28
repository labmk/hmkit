# Maintenance: update, watch, troubleshoot

## The config change loop

Edit the live file → **validate** → reload the narrowest scope (targeted restart, not the whole
stack) → **verify it is healthy**. For anything visual, verification means rendering it and
looking.
For: "file written" is not "working".

Single-file bind mounts (a config, a dashboard JSON) need a container **restart**, not SIGHUP.
For: editing the host file changes its inode and the container keeps the old one.

## Updating

See `security.md` for the cycle. The traps:

- `!updatepods` cannot upgrade a pinned tag: it re-pulls the identical image and reports success.
  Edit the tag in the manifest.
- Take the backup before a major upgrade, especially where no schedule covers the data.
- Verify with numbers that mean something (asset, album, error counts), not "the container is up".

## Watching

Two probes minimum: a deep local one (the liveness signal) and a public one through the edge (an
edge/tunnel check, not liveness), plus the tunnel's own metrics. Alert latency is a four-stage
chain: **scrape interval + 60s group eval + `for:` + 30s group wait**; the scrape interval usually
dominates. Keep probe scrape intervals under 5m.
For: past the alert's lookback the series falls out → `NoData` → `noDataState: OK` → the rule can
never fire.

Watch the watcher: with a single blackbox exporter serving every probe, its death makes every probe
rule evaluate `NoData` and resolve to OK.

## Troubleshooting, in order

1. **Is it the app or the path to it?** Check the local port first; a LAN `curl` of the public name
   may test Traefik or the CF edge, depending on which record won. For "signed in, then everything
   401s", suspect the **origin** before the app: a `Secure` cookie is dropped over `http://` on a
   non-trustworthy origin such as a LAN IP (`blocks/testing.md`).
2. **`podman ps` uptime.** A container that never shows more than two minutes is restart-looping,
   almost always a probe the image cannot execute.
3. **`OOMKilled` and `cpu.stat`.** A 256Mi/250m cap on a KDF-heavy path looks like "slow login" or
   "hangs after the OTP".
4. **The app's own logs**, in the admin UI.
5. **Did a file change?** `/diff` catches deployed-vs-repo drift for anything in `paths.map`;
   things outside it drift invisibly.
6. **Restart the narrowest scope**, then verify.

## Things that fail silently — check these explicitly

- A webhook target on a private IP that the forge refuses to call (API returns 204, nothing arrives)
- A Telegram message rejected for markup and simply lost
- A chat that became a supergroup and changed its id, so every send to the old id fails
- A dashboard or e-ink card rendering **nothing** and returning 200
- A backup schedule that exists but has never had `last_backup_status` read
