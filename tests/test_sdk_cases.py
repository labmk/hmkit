"""The SDK conformance cases (spec.md §14), proven in both directions: the reference adapter
passes every case against mock-hmc, and an altered case, an unknown operation and a client
that skips the §5 retry each fail. A suite only ever seen passing proves nothing about an SDK.

    python3 -m unittest discover -s tests
"""
import copy, importlib.machinery, importlib.util, json, os, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOL = KIT / "tools" / "sdk-cases"

def load():
    loader = importlib.machinery.SourceFileLoader("sdk_cases", str(TOOL))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("sdk_cases", loader))
    loader.exec_module(mod)
    return mod

sc = load()
DOC = json.loads(sc.CASES.read_text())
def case(cid): return next(c for c in DOC["cases"] if c["id"] == cid)

class SdkCases(unittest.TestCase):
    def test_reference_passes_every_case(self):
        # Each case starts its own mock (~0.35 s), so the 100-odd cases run in a few worker
        # processes through the tool's own `--only`: the same tool, the same cases, the same
        # verdict as one serial `run`, in a fraction of the wall time (hmkit#430). `run` also
        # refuses a manifest `check` rejects, so a malformed cases file fails here too.
        ids = [c["id"] for c in DOC["cases"]]
        n = max(1, min(os.cpu_count() or 1, 6))
        def run_part(part):
            args = [a for i in part for a in ("--only", i)]
            out = subprocess.run([sys.executable, str(TOOL), "run", "--json", *args], capture_output=True, text=True, timeout=300)
            return out.returncode, json.loads(out.stdout)
        with ThreadPoolExecutor(n) as pool:
            parts = list(pool.map(run_part, [ids[i::n] for i in range(n)]))
        cases = [c for _, rep in parts for c in rep["cases"]]
        bad = [c for c in cases if c["outcome"] == "failed"]
        self.assertEqual([rc for rc, _ in parts], [0] * n, bad)
        self.assertEqual(sum(1 for c in cases if c["outcome"] == "passed"), len(ids))
        self.assertEqual({rep["format"] for _, rep in parts}, {"hm-sdk-cases/1"})

    def test_report_carries_no_credential(self):
        out = subprocess.run([sys.executable, str(TOOL), "run", "--json", "--only", "auth.refresh-rotates"],
                             capture_output=True, text=True, timeout=60).stdout
        self.assertNotIn("alice-pass", out); self.assertNotIn("bob-pass", out)
        self.assertNotIn("eyJ", out)          # no JWT
        self.assertEqual(json.loads(out)["totals"]["not-run"], len(DOC["cases"]) - 1)

    def test_altered_case_fails(self):
        c = copy.deepcopy(case("auth.login-me-apps"))
        next(s for s in c["steps"] if s["op"] == "me")["expect"]["result"]["sub"] = "bob"
        self.assertIn("$.sub", sc.run_case(c, DOC))

    def test_dropped_automatic_choices_fail(self):
        """A decoder retaining only old staged fields must fail the native routing case."""
        original = sc.Client.call
        def without_automatic(self, method, url, body=None, form=None):
            result = original(self, method, url, body, form)
            if isinstance(result, dict) and "automatic" in result:
                result = {k: v for k, v in result.items() if k != "automatic"}
            return result
        sc.Client.call = without_automatic
        try:
            self.assertIn("$.automatic", sc.run_case(case("routing.automatic-metadata"), DOC))
        finally:
            sc.Client.call = original

    def test_altered_vendored_file_is_refused_by_check(self):
        d = copy.deepcopy(DOC)
        d["cases"][0]["steps"][0]["op"] = "teleport"
        d["cases"].append(copy.deepcopy(d["cases"][1]))
        errs = sc.check(d)
        self.assertTrue(any("unknown operation" in e for e in errs), errs)
        self.assertTrue(any("duplicate id" in e for e in errs), errs)

    def test_a_named_now_keeps_a_replay_identical_across_a_second(self):
        """hmkit#636: photo.bin's exact replay is the same request when the steps straddle a UTC
        second; with a per-step "$now" the mock rightly answers 409 to the changed payload."""
        orig = sc.Run.step
        def slow(self, st, where):
            if where == "steps[6]": time.sleep(1.1)
            return orig(self, st, where)
        sc.Run.step = slow
        try:
            self.assertIsNone(sc.run_case(case("photo.bin"), DOC))
            per_step = json.loads(json.dumps(case("photo.bin")).replace("$now:deleted", "$now"))
            self.assertIn("409", sc.run_case(per_step, DOC) or "")
        finally:
            sc.Run.step = orig
        self.assertEqual(sc.check(DOC), [])
        self.assertTrue(any("unknown substitute" in e for e in sc.matcher_errors("$now:Bad Name", "$")))

    def test_check_refuses_unbound_handle_and_unknown_matcher(self):
        d = copy.deepcopy(DOC)
        c = d["cases"][0]
        c["steps"] = [{"op": "me", "args": {"client": "ghost"}, "expect": {"result": {"sub": {"$regex": "a"}}}}]
        errs = sc.check(d)
        self.assertTrue(any("not bound" in e for e in errs), errs)
        self.assertTrue(any("unknown matcher" in e for e in errs), errs)

    def test_auth_regression_fails(self):
        """A client that does not renew on a 401 fails the §5 case, not just a unit test."""
        orig = sc.Client.call
        def no_retry(self, method, url):
            if not self.signed_in(): raise sc.SdkError("unauthenticated")
            st, b = sc.http(method, url, token=self.token())
            if st // 100 != 2: sc.fail(st, b)
            return b
        sc.Client.call = no_retry
        try: self.assertIsNotNone(sc.run_case(case("auth.401-renews-once"), DOC))
        finally: sc.Client.call = orig

    def test_shared_refresh_regression_fails(self):
        """Concurrent callers that each refresh rotate each other's token dead."""
        orig = sc.Client.renew
        def each_refreshes(self, stale):
            self.refresh(); return self.access[0]
        sc.Client.renew = each_refreshes
        try: self.assertIsNotNone(sc.run_case(case("auth.concurrent-401s-share-one-refresh"), DOC))
        finally: sc.Client.renew = orig

    def test_unbatched_claim_fails(self):
        """501 items in one claim is a 400; the case catches a client that does not batch."""
        orig = sc.CLAIM_BATCH
        sc.CLAIM_BATCH = 10_000
        try: self.assertIsNotNone(sc.run_case(case("routing.claim-batches"), DOC))
        finally: sc.CLAIM_BATCH = orig

    def test_cursor_loop_guard_is_what_passes(self):
        """A client that trusts every next fails the repeated-cursor case (bounded here at 5 pages)."""
        orig = sc.sources_all
        def trusting(c, **kw):
            rows, after = [], None
            for _ in range(5):
                page = sc.sources_page(c, after=after, **kw); rows += page["sources"]
                if page["next"] is None: break
                after = page["next"]
            return {"sources": rows}
        sc.sources_all = trusting
        try: self.assertIsNotNone(sc.run_case(case("routing.repeated-cursor"), DOC))
        finally: sc.sources_all = orig

    def fails_with(self, cid, name, value):
        """The case fails once the reference adapter's `name` is swapped for a regressed `value`."""
        orig = getattr(sc, name)
        setattr(sc, name, value)
        try: self.assertIsNotNone(sc.run_case(case(cid), DOC), f"{cid} passed with a regressed {name}")
        finally: setattr(sc, name, orig)

    def test_views_regressions_fail(self):
        """Each views client rule (spec.md §13) has a case that a client breaking it fails."""
        self.fails_with("views.unknown-type-dropped", "FIELD_TYPES", sc.FIELD_TYPES | {"sound"})   # keeps it, so refuses the document
        self.fails_with("views.language", "text", lambda t, lang: None if t is None else t.get(lang))   # no en fallback
        self.fails_with("views.layout-fallback", "layout", lambda v, kind, modules: v.entity(kind)["layouts"][0])
        self.fails_with("views.open-ref", "open_ref", lambda app, v, uri: {"via": "resolve", **app.client.call(
            "GET", app.client.api("resolve?uri=" + sc.quote(uri, safe="")))})
        def trusting(app, v, kind, **kw):
            items, after = [], None
            for _ in range(5):
                page = sc.view_list(app, v, kind, after=after, **kw); items += page["items"]
                if page["next"] is None: break
                after = page["next"]
            return {"items": items}
        self.fails_with("views.repeated-cursor", "view_list_all", trusting)
        send = sc.App.send
        sc.App.send = lambda self, m, path, body=None: send(self, m, path, {k: v for k, v in (body or {}).items() if k != "ids"})
        try: self.assertIsNotNone(sc.run_case(case("views.many-action"), DOC), "a many action without ids passed")
        finally: sc.App.send = send

    def test_person_regressions_fail(self):
        """Each person API client rule (spec.md §4) has a case that a client breaking it fails."""
        ex = sc.Client.exchange
        def renews_on_404(self, method, url, body=None, form=None):
            st, b = ex(self, method, url, body, form)
            if st == 404: self.refresh(); st, b = ex(self, method, url, body, form)
            return st, b
        sc.Client.exchange = renews_on_404   # treats a hidden admin route as a dead session
        try: self.assertIsNotNone(sc.run_case(case("person.admin-routes-hidden"), DOC))
        finally: sc.Client.exchange = ex
        ops = dict(sc.PERSON_OPS)
        try:
            sc.PERSON_OPS["change_passphrase"] = lambda c, a, h: (c.call("POST", c.api("account/passphrase"),
                {"current": a["current"], "new": a["new"]}), {"user": "alice"})[1]   # drops the new pair
            self.assertIsNotNone(sc.run_case(case("person.passphrase-change"), DOC))
        finally: sc.PERSON_OPS.clear(); sc.PERSON_OPS.update(ops)
        def trusting(c, **kw):
            events, before = [], None
            for _ in range(5):
                page = sc.audit_page(c, before=before, **kw); events += page["events"]
                if page["next"] is None: break
                before = page["next"]
            return {"events": events}
        self.fails_with("person.audit-repeated-cursor", "audit_all", trusting)

    def test_attention_action_regressions_fail(self):
        """Attention update.action (spec.md §4, hmkit#306): a client that drops the action on read,
        or dispatches every item as `update` (hmobile#131: HMC's own update went to
        ops/apps/hmc/update, 404), or guesses an unknown action, or treats a missing one as
        unknown, fails a case. Was checked once by hand in PR 313; kept here so it stays true."""
        def dispatch(route):
            """An attention_update whose action -> (method, path) is `route`'s; None starts nothing."""
            def run(c, a, h):
                u = next(i for i in c.call("GET", c.api("attention"))["items"] if i["key"] == a["key"])["update"]
                to = route(u.get("action"), u["app"])
                if to is None: return {"action": u.get("action"), "started": None}
                r = c.call("POST", c.api(to), {"tag": u["tag"]})
                return {"action": u.get("action"), "started": {"tag": r.get("tag")} if to == "system/update" else {"op": r.get("op")}}
            return run
        def drops_action(c, a, h):
            b = sc.attention(c.call("GET", c.api("attention")))
            for i in b["items"]:
                if i["update"]: i["update"] = {k: v for k, v in i["update"].items() if k != "action"}
            return b
        regressions = {
            "person.attention.actions": {
                "read drops action": ("attention", drops_action),
                "forced to update": ("attention_update", dispatch(lambda act, app: f"ops/apps/{app}/update")),
                "hmc as an app": ("attention_update", dispatch(lambda act, app: f"ops/apps/{app}/{act or 'update'}"
                                                               if act in (None, "update", "refresh", "hmc") else None)),
                "unknown guessed": ("attention_update", dispatch(lambda act, app: "system/update" if act == "hmc"
                                                                 else f"ops/apps/{app}/{act if act == 'refresh' else 'update'}")),
            },
            "person.attention.legacy": {
                "missing as unknown": ("attention_update", dispatch(lambda act, app: "system/update" if act == "hmc"
                                                                    else f"ops/apps/{app}/{act}" if act in ("update", "refresh") else None)),
            },
        }
        ops = dict(sc.PERSON_OPS)
        for cid, broken in regressions.items():
            for name, (op, fn) in broken.items():
                with self.subTest(case=cid, regression=name):
                    sc.PERSON_OPS[op] = fn
                    try: self.assertIsNotNone(sc.run_case(case(cid), DOC), f"{cid} passed with {name}")
                    finally: sc.PERSON_OPS.clear(); sc.PERSON_OPS.update(ops)

    def test_mock_without_flag_has_no_test_interface(self):
        p, origin = sc.start_mock()
        try:
            self.assertTrue(origin, "mock-hmc did not start")
            for path, method in (("/_mock/requests", "GET"), ("/_mock/control", "POST"), ("/_mock/mint", "POST")):
                req = urllib.request.Request(origin + path, data=b"{}" if method == "POST" else None, method=method)
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req, timeout=2)
                self.assertEqual(e.exception.code, 404, path)
        finally:
            p.terminate(); p.wait(5); p.stdout.close()

if __name__ == "__main__": unittest.main()
