"""App state (spec.md §4): the mock's routes, the `apps` claim and the vendored
hmstate client, over HTTP. Stdlib only:

    python3 -m unittest discover -s tests
"""
import base64, json, subprocess, sys, time, unittest, urllib.error, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "tools"))
import hmstate  # noqa: E402

KEY = "hma_" + "m" * 43

def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class AppStateRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.proc = subprocess.Popen([sys.executable, str(KIT / "tools" / "mock-hmc"), "--port", str(cls.port),
                                     "--test-control"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.proc.stdout.readline()
        cls.url = f"http://127.0.0.1:{cls.port}"
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(); cls.proc.stdout.close()

    def req(self, method, path, tok=None, body=None, headers=None):
        h = {"Content-Type": "application/json", **(headers or {})}
        if tok: h["Authorization"] = "Bearer " + tok
        data = json.dumps(body).encode() if body is not None else None
        try:
            r = urllib.request.urlopen(urllib.request.Request(self.url + path, data=data, method=method, headers=h))
            st, raw, hd = r.status, r.read(), r.headers
        except urllib.error.HTTPError as e: st, raw, hd = e.code, e.read(), e.headers
        return st, json.loads(raw) if raw else None, hd

    def test_key_required(self):
        self.assertEqual(self.req("GET", "/_hmc/api/app/state")[0], 401)
        self.assertEqual(self.req("GET", "/_hmc/api/app/state", "hma_" + "x" * 43)[0], 401)
        alice = self.req("POST", "/_hmc/api/login", body={"user": "alice", "passphrase": "alice-pass"})[1]["access_token"]
        self.assertEqual(self.req("GET", "/_hmc/api/app/state", alice)[0], 401)

    def test_state_and_304(self):
        st, b, hd = self.req("GET", "/_hmc/api/app/state", KEY)
        self.assertEqual(st, 200)
        self.assertEqual(hd["ETag"], f'"{b["version"]}"')
        self.assertIn("units", b["settings"])
        self.assertEqual({p["handle"]: p["level"] for p in b["people"]}, {"alice": "admin", "bob": "user"})
        self.assertEqual(self.req("GET", "/_hmc/api/app/state", KEY, headers={"If-None-Match": hd["ETag"]})[0], 304)

    def test_household_birth_date(self):
        # 2.11: a household entry carries the person's birth date, null while unset, and a change wakes the poll
        b = self.req("GET", "/_hmc/api/app/state", KEY)[1]
        self.assertTrue(all("birth_date" in h for h in b["household"]))
        alice = self.req("POST", "/_hmc/api/login", body={"user": "alice", "passphrase": "alice-pass"})[1]["access_token"]
        self.assertEqual(self.req("PATCH", "/_hmc/api/account", alice, {"profile": {"birth_date": "1980-02-03"}})[0], 200)
        after = self.req("GET", "/_hmc/api/app/state", KEY)[1]
        self.assertEqual({h["handle"]: h["birth_date"] for h in after["household"]}["alice"], "1980-02-03")
        self.assertNotEqual(after["version"], b["version"])
        self.req("PATCH", "/_hmc/api/account", alice, {"profile": {"birth_date": None}})

    def test_import_is_gone(self):
        # 2.0: the one-time 1.65 migration route went; every app has run it
        self.assertGreaterEqual(self.req("POST", "/_hmc/api/app/import", KEY, {"settings": {"units": "imperial"}})[0], 400)
        self.assertFalse(hasattr(hmstate.AppState, "import_settings"))

    def test_token_carries_levels(self):
        for user, want in (("alice", "admin"), ("bob", "user")):
            tok = self.req("POST", "/_hmc/api/login", body={"user": user, "passphrase": f"{user}-pass"})[1]["access_token"]
            c = tok.split(".")[1]; claims = json.loads(base64.urlsafe_b64decode(c + "=" * (-len(c) % 4)))
            self.assertEqual(hmstate.level(claims, "demo"), want)
            self.assertIsNone(hmstate.level(claims, "other"))

    def test_long_poll(self):
        tag = f'"{self.req("GET", "/_hmc/api/app/state", KEY)[1]["version"]}"'
        t0 = time.monotonic()
        self.assertEqual(self.req("GET", "/_hmc/api/app/state?wait=1", KEY, headers={"If-None-Match": tag})[0], 304)
        self.assertGreaterEqual(time.monotonic() - t0, 0.9)

    def test_client_follows_a_change(self):
        s = hmstate.AppState(self.url, KEY, "demo", wait=30)
        s.start()
        try:
            self.assertTrue(s.ready.wait(5))
            v0 = s.version
            time.sleep(0.3)                     # the loop's request is now held by HMC
            t0 = time.monotonic()
            self.req("POST", "/_mock/control", body={"app_values": {"units": "imperial"}})
            while s.get("units") != "imperial" and time.monotonic() - t0 < 5: time.sleep(0.05)
            self.assertEqual(s.get("units"), "imperial")
            self.assertLess(time.monotonic() - t0, 2)   # answered on the change, not after `wait`
            self.assertNotEqual(s.version, v0)
        finally:
            s.stop()
            self.req("POST", "/_mock/control", body={"app_values": {"units": "metric"}})

    def test_client_keeps_sync_boards(self):
        # 1.66: a photo app gates board-driven actions on the copy it pulled (spec.md §17)
        s = hmstate.AppState(self.url, KEY, "demo")
        board = {"revision": 2, "sync": True, "rows": {}, "cleanup": {}}
        s._call = lambda *a, **k: (200, {"version": "v", "settings": {}, "people": [], "sync_boards": {"s1": board}})
        self.assertTrue(s.refresh())
        self.assertEqual(s.sync_boards, {"s1": board})
        s._call = lambda *a, **k: (200, {"version": "w", "settings": {}, "people": []})
        s.refresh()
        self.assertEqual(s.sync_boards, {})

    def test_client_keeps_siblings(self):
        # 2.24: a `file` app offers Send to only while another instance is named
        s = hmstate.AppState(self.url, KEY, "demo")
        sib = [{"app": "demo2", "label": "HMdemo · Two"}]
        s._call = lambda *a, **k: (200, {"version": "v", "settings": {}, "people": [], "siblings": sib})
        self.assertTrue(s.refresh())
        self.assertEqual(s.siblings, sib)
        s._call = lambda *a, **k: (200, {"version": "w", "settings": {}, "people": []})
        s.refresh()
        self.assertEqual(s.siblings, [])

    def test_start_does_not_wait_for_hmc(self):
        # HMC reads the document from the running app; waiting for HMC first was a deadlock
        s = hmstate.AppState(self.url, "hma_" + "x" * 43, "demo", wait=30)
        t0 = time.monotonic()
        s.start()
        try:
            self.assertLess(time.monotonic() - t0, 0.5)
            self.assertFalse(s.ready.wait(0.5))         # 401: no copy, every value unset
            self.assertIsNone(s.get("units"))
        finally:
            s.stop()

    def test_client_refuses_to_run_without_hmc(self):
        with self.assertRaises(RuntimeError): hmstate.AppState("", KEY, "demo")
        with self.assertRaises(RuntimeError): hmstate.AppState(self.url, None, "demo")

class DeclaredSettings(unittest.TestCase):
    """contract-check on `settings` in the document (spec.md §1)."""
    def run_check(self, doc):
        import hmcontract
        rep = hmcontract.Report("t")
        hmcontract.declared_settings(doc, rep)
        return rep

    def test_good_bad_and_purposes(self):
        good = [{"key": "units", "layer": "instance", "type": "enum", "choices": ["metric"], "label": "Units"}]
        self.assertTrue(self.run_check({"settings": good}).passed)
        bad = self.run_check({"settings": [{"key": "units", "layer": "instance", "type": "nope", "label": "U"}]})
        self.assertFalse(bad.passed)
        purpose = {"key": "ai", "layer": "instance", "type": "purpose", "ref": "ai/ocr", "label": "P",
                   "choices": ["onnx"], "default": {"backend": "onnx", "model": "m"}}
        self.assertTrue(self.run_check({"settings": good + [purpose], "ai": {"purposes": ["ocr"]}}).passed)
        self.assertFalse(self.run_check({"settings": good, "ai": {"purposes": ["ocr"]}}).passed)   # no setting for it
        self.assertFalse(self.run_check({"settings": good + [purpose]}).passed)                  # not declared in ai
        bots = self.run_check({"settings": good, "bots": [{"settings": ["token"]}]})
        self.assertFalse(bots.passed)

if __name__ == "__main__":
    unittest.main()
