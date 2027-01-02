"""The contract tools, proven in both directions: the mock's demo passes, and an
app breaking each mount-gate rule fails on exactly that rule. A gate only ever
seen passing is a gate nobody knows works. Stdlib only:

    python3 -m unittest discover -s tests
"""
import hashlib, http.server, json, os, subprocess, sys, threading, time, unittest, urllib.parse, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "tools"))
import hmtoken, hmcontract

def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

BAD_HTML = """<!doctype html><html><head><link rel="stylesheet" href="/assets/x.css">
<script src="app.js"></script><script>window.x=1</script></head>
<body><button onclick="go()">go</button><a href="/_hmc/login?next=%2Fbad%2F">HMC</a></body></html>"""
BAD_JS = """localStorage.clear();
localStorage.setItem('token', 'x');
caches.keys().then(ks => ks.forEach(k => caches.delete(k)));
indexedDB.open('db');
navigator.serviceWorker.register('/sw.js');
fetch('/api/v1/things');
fetch(BASE + "/login/passkey/begin");
"""
BAD_CONTRACT = {"contract": "2.0", "app": "bad", "version": "1.0.0", "base_path": "/bad",
                "health": "healthz", "anonymous": True, "settings": [], "admin": {"backup": "api/admin"}}

class Bad(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path
        routes = {"/bad/": (BAD_HTML, "text/html"), "/bad/app.js": (BAD_JS, "text/javascript"),
                  "/bad/.well-known/hm-app.json": (json.dumps(BAD_CONTRACT), "application/json"),
                  "/bad/healthz": ("ok", "text/plain"), "/bad/api/admin": ("{}", "application/json")}
        if p not in routes: self.send_response(404); self.end_headers(); return
        body, ct = routes[p]
        self.send_response(200); self.send_header("Content-Type", ct)
        if ct == "text/html":
            self.send_header("Content-Security-Policy", "script-src 'self' 'unsafe-inline'")
            self.send_header("Set-Cookie", "session=1; Path=/")
        self.end_headers(); self.wfile.write(body.encode())

# Documents 2.0 refuses: a 1.x one, and a 2.0 one declaring a key 2.0 removed (spec.md §0).
OLD_CONTRACT = {"contract": "1.71", "app": "old", "version": "1.0.0", "base_path": "/old",
                "health": "healthz", "anonymous": False, "managed_by": "hmc", "settings": []}
REMOVED_CONTRACT = {"contract": "2.0", "app": "removed", "version": "1.0.0", "base_path": "/removed",
                    "health": "healthz", "anonymous": False, "managed_by": "hmc", "settings": [],
                    "admin": {"config": "admin/config", "users": "admin/users"}}

class Served(http.server.BaseHTTPRequestHandler):
    """Serves the documents above and nothing else."""
    def log_message(self, *a): pass
    def do_GET(self):
        body = {"/old/.well-known/hm-app.json": OLD_CONTRACT, "/old/healthz": {"ok": True},
                "/removed/.well-known/hm-app.json": REMOVED_CONTRACT, "/removed/healthz": {"ok": True},
                }.get(self.path)
        self.send_response(404 if body is None else 200); self.send_header("Content-Type", "application/json")
        self.end_headers(); self.wfile.write(json.dumps(body or {"error": "x"}).encode())

def run(tool, *args):
    r = subprocess.run([sys.executable, str(KIT / "tools" / tool), *args, "--json"],
                       capture_output=True, text=True, timeout=60)
    return r.returncode, json.loads(r.stdout)

class Tools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mp = free_port()
        cls.mock = subprocess.Popen([sys.executable, str(KIT / "tools" / "mock-hmc"), "--port", str(cls.mp)],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.mock.stdout.readline()
        cls.bp = free_port()
        cls.bad = http.server.ThreadingHTTPServer(("127.0.0.1", cls.bp), Bad)
        threading.Thread(target=cls.bad.serve_forever, daemon=True).start()
        cls.lp = free_port()
        cls.served = http.server.ThreadingHTTPServer(("127.0.0.1", cls.lp), Served)
        threading.Thread(target=cls.served.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.mock.terminate(); cls.mock.wait()
        cls.bad.shutdown(); cls.served.shutdown()

    def call(self, path, data=None, token=None, method=None):
        h = {"Content-Type": "application/json"}
        if token: h["Authorization"] = "Bearer " + token
        req = urllib.request.Request(f"http://127.0.0.1:{self.mp}" + path, method=method, headers=h,
                                     data=json.dumps(data).encode() if data is not None else None)
        try:
            r = urllib.request.urlopen(req); return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")

    def raw(self, path, token=None):
        """(status, Content-Type, length) of a non-JSON answer, a file route (1.25)."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.mp}" + path,
                                     headers={"Authorization": "Bearer " + token} if token else {})
        try:
            r = urllib.request.urlopen(req); return r.status, r.headers["Content-Type"], len(r.read())
        except urllib.error.HTTPError as e: return e.code, e.headers["Content-Type"], 0

    def gov(self, port=None):
        return hmtoken.issue(bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"),
                             "mock-1", "hmc", f"http://127.0.0.1:{port or self.mp}", "hmc")

    def login(self, user):
        return self.call("/_hmc/api/login", {"user": user, "passphrase": user + "-pass"})[1]["access_token"]

    def test_demo_contract_2_0(self):
        # spec.md §0, §1, §6: the demo passes as a 2.0 document with the tokens; HMC holds its values.
        u, tok = f"http://127.0.0.1:{self.mp}/demo/", self.login("alice")
        rc, out = run("contract-check", u, "--base", "/demo", "--token", tok, "--gov-token", self.gov())
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] != "PASS"])
        self.assertFalse([r for r in out["results"] if r["status"] == "WARN"])
        # 2.8: the demo's people route was read as the governor and probed with an unknown id
        self.assertEqual({r["check"] for r in out["results"] if r["check"].startswith("people")},
                         {"people refuses a person's token", "people answers the governor",
                          "people body matches spec.md §11", "people PUT answers 404 for an unknown id"})
        # 1.71: the app's menu and each read it names were walked, as the governor only
        menu = {r["check"] for r in out["results"] if r["check"].startswith("menu")}
        self.assertTrue({"menu refuses a person's token", "menu body matches spec.md §4 Menu (1.71)",
                         "menu telegram/chats list is {items: [{id, title, facts}]}", "menu jobs read matches its kind"} <= menu, menu)
        rc, out = run("contract-check", u, "--base", "/demo")
        self.assertEqual(rc, 0)
        doc = self.call("/demo/.well-known/hm-app.json")[1]
        self.assertEqual((doc["contract"], doc["managed_by"], sorted(doc["admin"])),
                         ("2.0", "hmc", ["backup", "benchmark", "reset"]))
        self.assertTrue(doc["settings"])
        # the app serves no settings route: the values are HMC's, read through App state
        for gone in ("admin/config", "admin/schema", "admin/users", "admin/users/governed"):
            self.assertEqual(self.call("/demo/api/v1/" + gone, token=tok)[0], 404, gone)
        # HMC's stored values: a member is refused, a write is all-or-nothing, a secret never comes back
        cfg = "/_hmc/api/registry/demo/settings/config"
        self.assertEqual(self.call(cfg, token=self.login("bob"))[0], 404)
        st, _ = self.call(cfg, {"units": {"value": "imperial"}, "data_dir": {"value": "/x"}}, tok, "PUT")
        self.assertEqual(st, 400)
        self.assertEqual(self.call(cfg, token=tok)[1]["values"]["units"]["value"], "metric")
        st, got = self.call(cfg, {"openai_key": {"value": "sk-one", "ref": "llm/openai"}}, tok, "PUT")
        row = got["values"]["openai_key"]
        self.assertEqual((st, row["ref"], row["set"]), (200, "llm/openai", True))
        self.assertNotIn("sk-one", json.dumps(got))
        self.assertEqual(self.call(cfg, {"units": {"value": "x"}}, tok, "PUT")[0], 400)

    def test_1x_and_removed_keys_refused(self):
        # spec.md §0: HMC speaks one major. A 1.71 document, and a 2.0 one declaring admin.config
        # or admin.users, fail with the reason, not with a pattern.
        rc, out = run("contract-check", f"http://127.0.0.1:{self.lp}/old/")
        self.assertEqual(rc, 1)
        self.assertIn("contract 1.71 is refused", " | ".join(r["why"] for r in out["results"] if r["status"] == "FAIL"))
        rc, out = run("contract-check", f"http://127.0.0.1:{self.lp}/removed/")
        fails = " | ".join(r["why"] for r in out["results"] if r["status"] == "FAIL")
        self.assertEqual(rc, 1)
        self.assertIn("admin.config was removed in contract 2.0", fails)
        self.assertIn("admin.users was removed in contract 2.0", fails)
        self.assertTrue(hmcontract.removed_errors(OLD_CONTRACT))
        self.assertEqual(hmcontract.removed_errors({**REMOVED_CONTRACT, "admin": {"backup": "b"}}), [])
        self.assertTrue(hmcontract.validate(OLD_CONTRACT))                       # the schema refuses it too
        self.assertTrue(hmcontract.validate(REMOVED_CONTRACT))
        self.assertFalse(hmcontract.validate({**REMOVED_CONTRACT, "admin": {"backup": "b"}}))

    def test_settings_rules(self):
        e = hmcontract.settings_errors
        ok = {"key": "k", "layer": "instance", "type": "secret", "label": "K"}
        self.assertEqual(e({"schema": "hm-settings/1", "settings": [ok]}), [])
        self.assertTrue(e({"schema": "hm-settings/1", "settings": [{**ok, "default": "x"}]}))
        self.assertTrue(e({"schema": "hm-settings/1", "settings": [ok, ok]}))
        self.assertTrue(e({"schema": "hm-settings/1", "settings": [{**ok, "type": "enum"}]}))
        self.assertTrue(e({"schema": "hm-settings/1", "settings": [{**ok, "ref": "gemini"}]}))

    def test_purpose_without_choices(self):
        # spec.md §6 (2.27): a text or picture purpose names no backends and takes any; the others still list theirs
        st = lambda **k: {"key": "ai_x", "layer": "instance", "type": "purpose", "ref": "ai/text.ask", "label": "X", **k}
        se = lambda s: hmcontract.settings_errors({"schema": "hm-settings/1", "settings": [s]})
        self.assertEqual(se(st()), [])
        self.assertEqual(se(st(default={"backend": "anthropic", "model": "m"})), [])
        self.assertTrue(se(st(choices=[])))
        self.assertTrue(se(st(ref="ai/ocr")))
        self.assertTrue(se(st(choices=["ollama"], default={"backend": "anthropic", "model": "m"})))
        read = {"values": {"ai_x": {"value": {"backend": "gemini", "model": "m"}, "ref": None}}}
        self.assertEqual(hmcontract.config_errors(read, {"settings": [st()]}), [])

    def test_ai_purposes(self):
        # spec.md §10 (1.6): every declared purpose has one purpose setting, and HMC's write refuses a wrong one.
        u, tok = f"http://127.0.0.1:{self.mp}/demo/", self.login("alice")
        rc, out = run("contract-check", u, "--base", "/demo", "--token", tok)
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] != "PASS"])
        checks = [r["check"] for r in out["results"]]
        self.assertIn("every declared purpose has a purpose setting", checks)
        self.assertIn("one setting per purpose", checks)
        cfg = "/_hmc/api/registry/demo/settings/config"
        put = lambda body: self.call(cfg, body, tok, "PUT")[0]
        val = lambda v, ref="ai/text.extract": {"ai_extract": {"value": v, "ref": ref}}
        self.assertEqual(put(val({"backend": "gemini", "model": "g"})), 400)   # not in choices
        self.assertEqual(put(val({"backend": "ollama"})), 400)                 # no model
        self.assertEqual(put(val({"backend": "none"}, "ai/ocr")), 400)        # another purpose
        self.assertEqual(put(val({"backend": "none"}, "ai")), 400)
        # the rules the schema subset cannot say
        e = hmcontract.settings_errors
        p = {"key": "p", "layer": "instance", "type": "purpose", "ref": "ai/ocr", "label": "P",
             "choices": ["onnx"], "default": {"backend": "onnx", "model": "pp-ocrv5"}}
        doc = lambda s: {"schema": "hm-settings/1", "settings": [s]}
        self.assertEqual(e(doc(p)), [])
        self.assertEqual(e(doc({**p, "default": {"backend": "none"}})), [])     # none needs no choice
        self.assertTrue(e(doc({k: v for k, v in p.items() if k != "choices"})))
        self.assertTrue(e(doc({**p, "choices": ["tensorrt"]})))
        self.assertTrue(e(doc({**p, "ref": "llm"})))
        self.assertTrue(e(doc({**p, "default": {"backend": "openai", "model": "x"}})))
        self.assertTrue(e(doc({**p, "ref": "ai/ocr", "type": "string", "choices": None})))
        self.assertTrue(e(doc({**p, "ref": "ai/translate"})))
        doc20 = lambda ai: {"contract": "2.0", "app": "xy", "version": "1.0.0", "health": "h",
                            "settings": [], "ai": ai}
        self.assertTrue(hmcontract.validate(doc20({"purposes": ["chat"]})))
        # 1.7: vision.extract is a purpose; a purpose setting may reference it.
        self.assertFalse(hmcontract.validate(doc20({"purposes": ["vision.extract"]})))
        self.assertFalse(e(doc({**p, "ref": "ai/vision.extract"})))
        # 1.62: embed.text is a purpose, and a purpose setting may reference it
        self.assertFalse(hmcontract.validate(doc20({"purposes": ["embed.text"]})))
        self.assertFalse(e(doc({**p, "ref": "ai/embed.text"})))

    def test_deploy_label(self):
        """contract 1.4 §9: a good label passes the tool; each rule the schema subset
        cannot say fails on its own line, and the house's variables stay the house's."""
        good = {"contract": "1.4", "name": "hmdemo", "port": 8000, "health": "/healthz",
                "env": {"TZ": "UTC", "HMDEMO_URL": "{origin}{base}"},
                "secrets": [{"name": "HMDEMO_SECRET", "generate": True},
                            {"name": "HMDEMO_BOT", "optional": True, "help": "Telegram"}],
                "volumes": [{"name": "data", "mount": "/data"}],
                "tmpfs": [{"mount": "/tmp", "size_mb": 64}], "limits": {"memory": "256Mi"},
                "probe": {"exec": ["curl", "-fsS", "http://127.0.0.1:8000{base}/healthz"]}}
        self.assertEqual(hmcontract.deploy_errors(good), [])
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "hm-deploy.json"
            f.write_text(json.dumps(good))
            r = subprocess.run([sys.executable, str(KIT / "tools" / "deploy-check"), str(f)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)
            f.write_text(json.dumps({**good, "port": 70000}))
            r = subprocess.run([sys.executable, str(KIT / "tools" / "deploy-check"), str(f)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("$.port", r.stdout)
        cases = [({"env": {"HMDEMO_HMC_JWKS": "{}"}}, "set by HMC"),
                 ({"volumes": [{"name": "files", "mount": "/f"}]}, "named data"),
                 ({"limits": {}}, "needs limits.memory"),
                 ({"secrets": [{"name": "A", "generate": True, "optional": True}]}, "mean nothing"),
                 ({"secrets": [{"name": "TZ"}]}, "both a plain env"),
                 ({"rootful": True}, "unknown key 'rootful'"),
                 ({"sidecars": [{"name": "w", "command": ["x"], "readonly": ["nope"]}]}, "names from volumes")]
        for change, want in cases:
            errs = hmcontract.deploy_errors({**good, **change})
            self.assertTrue(any(want in e for e in errs), (change, errs))

    def test_storage_and_backup_errors(self):
        # spec.md §8: what the schema cannot say about storage, and the GET admin.backup body.
        se, be = hmcontract.storage_errors, hmcontract.backup_errors
        self.assertEqual(se({"storage": {"data": "/data", "snapshots": "/data/backups"},
                             "admin": {"backup": "b"}}), [])
        self.assertEqual(se({}), [])  # 1.3 is additive: no storage, no backup, still valid
        self.assertTrue(se({"admin": {"backup": "b"}}))                      # backup, nowhere to put it
        self.assertTrue(se({"storage": {"data": "/data"}, "admin": {"backup": "b"}}))
        self.assertTrue(se({"storage": {"data": "/data", "config": "/data/"}}))  # one dir, two names
        v = hmcontract.validate
        base = {"contract": "2.0", "app": "x1", "version": "1.00.0", "health": "h", "settings": []}
        self.assertEqual(v({**base, "storage": {"data": "/data"}}), [])
        for bad in ("data", "/", "/a/../b", "/x y"):
            self.assertTrue(v({**base, "storage": {"data": bad}}), bad)
        one = {"id": "s-2", "created": 20, "bytes": 5, "trigger": "hmc"}
        two = {"id": "s-1", "created": 10, "bytes": 5, "trigger": "admin"}
        self.assertEqual(be({"keep": 3, "snapshots": [one, two]}), [])
        self.assertTrue(be({"keep": 3, "snapshots": [two, one]}))            # oldest first
        self.assertTrue(be({"keep": 0, "snapshots": []}))
        self.assertTrue(be({"keep": 3, "snapshots": [{**one, "id": "../etc/passwd"}]}))
        self.assertTrue(be({"keep": 3, "snapshots": [{**one, "trigger": "cron"}]}))
        self.assertTrue(be({"keep": 3, "snapshots": [{**one, "path": "/data"}]}))

    def test_admin_backup(self):
        # spec.md §8, end to end against the demo: admins and the governor may snapshot,
        # nobody else; the governor's token opens nothing but admin.backup.
        b = "/demo/api/v1/admin/backup"
        alice, bob = self.login("alice"), self.login("bob")
        gov = hmtoken.issue(bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"),
                            "mock-1", "hmc", f"http://127.0.0.1:{self.mp}", "hmc")
        self.assertEqual(self.call(b)[0], 401)
        self.assertEqual(self.call(b, token=bob)[0], 403)
        self.assertEqual(self.call(b, {}, bob, "POST")[0], 403)
        req = urllib.request.Request(f"http://127.0.0.1:{self.mp}{b}", data=b"{}", method="POST",
                                     headers={"Authorization": "Bearer " + alice, "Content-Type": "text/plain"})
        with self.assertRaises(urllib.error.HTTPError) as cm: urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 415)
        st, e = self.call(b, {}, alice, "POST")
        self.assertEqual((st, e["trigger"]), (201, "admin"))
        st, e2 = self.call(b, {}, gov, "POST")
        self.assertEqual((st, e2["trigger"]), (201, "hmc"))
        self.assertEqual(self.call("/demo/api/v1/admin/reset", token=gov)[0], 403)   # the governor opens admin.backup only
        for _ in range(3): self.call(b, {}, alice, "POST")
        st, body = self.call(b, token=gov)
        self.assertEqual((st, hmcontract.backup_errors(body)), (200, []))
        self.assertEqual(len(body["snapshots"]), body["keep"])            # pruned after, to keep
        self.assertNotIn(e["id"], [x["id"] for x in body["snapshots"]])
        r = urllib.request.urlopen(urllib.request.Request(
            f"http://127.0.0.1:{self.mp}{b}/{body['snapshots'][0]['id']}", headers={"Authorization": "Bearer " + alice}))
        self.assertEqual((r.status, len(r.read())), (200, body["snapshots"][0]["bytes"]))
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertEqual(self.call(b + "/nope", token=alice)[0], 404)

    def test_reset_errors(self):
        # spec.md §15: what GET admin.reset must say, and admin.reset without admin.backup.
        re_ = hmcontract.reset_errors
        a = {"key": "all", "label": "Everything", "description": "d", "counts": {"notes": 2}}
        n = {"key": "source:schulmanager", "label": "Schulmanager", "description": "d", "counts": {"events": 0}}
        self.assertEqual(re_({"scopes": [a, n]}), [])
        self.assertTrue(re_({"scopes": [n]}))                                  # no `all`
        self.assertTrue(re_({"scopes": [a, a]}))                               # a key twice
        self.assertTrue(re_({"scopes": [a, {**n, "key": "Bad Key"}]}))
        self.assertTrue(re_({"scopes": [a, {**n, "counts": {"events": -1}}]}))
        self.assertTrue(re_({"scopes": [a, {**n, "counts": {}}]}))
        self.assertTrue(re_({"scopes": [{**a, "label": ""}]}))
        se = hmcontract.storage_errors
        self.assertTrue(se({"admin": {"reset": "r"}}))                         # no snapshot, no undo
        self.assertEqual(se({"storage": {"data": "/data", "snapshots": "/s"},
                             "admin": {"backup": "b", "reset": "r"}}), [])

    def test_benchmark_doc_errors(self):
        # spec.md §10 (1.50): ai.benchmark is a subset of ai.purposes, and comes with its route.
        be = hmcontract.benchmark_doc_errors
        ok = {"admin": {"benchmark": "b"}, "ai": {"purposes": ["ocr", "embed.image"], "benchmark": ["ocr"]}}
        self.assertEqual(be(ok), [])
        self.assertEqual(be({"ai": {"purposes": ["ocr"]}}), [])                   # neither: not offered
        self.assertTrue(be({**ok, "ai": {"purposes": ["ocr"], "benchmark": ["embed.image"]}}))
        self.assertTrue(be({**ok, "ai": {"purposes": ["ocr"], "benchmark": ["ocr", "ocr"]}}))
        self.assertTrue(be({"ai": ok["ai"]}))                                     # a list nobody can call
        self.assertTrue(be({"admin": {"benchmark": "b"}, "ai": {"purposes": ["ocr"]}}))  # a route with nothing
        b = hmcontract.benchmark_errors
        good = {"purpose": "ocr", "backend": "onnx", "model": "pp-ocrv5", "s_per_job": 1.8, "jobs": 1}
        self.assertEqual(b(good, "ocr"), [])
        self.assertTrue(b(good, "embed.image"))
        self.assertTrue(b({**good, "s_per_job": 0}, "ocr"))                       # 0 s reads as free
        self.assertTrue(b({**good, "backend": "none"}, "ocr"))
        self.assertTrue(b({**good, "jobs": 3}, "ocr"))

    def test_ai_reads_is_an_open_word(self):
        # spec.md §10 (2.37): a later kind must not make an older HMC refuse the app.
        doc = self.call("/demo/.well-known/hm-app.json")[1]
        for reads, ok in (("finance", True), ("recipes", True), (3, False), ("Two words", False)):
            self.assertEqual(hmcontract.validate({**doc, "ai": {"purposes": ["ocr"], "reads": reads}}) == [], ok, reads)

    def test_admin_benchmark(self):
        # hmkit#375 verify: the demo declares admin.benchmark, contract-check accepts it, and the
        # route answers 200 for the purpose it times and 404 for one it declares but does not time.
        u, alice, bob = f"http://127.0.0.1:{self.mp}/demo/", self.login("alice"), self.login("bob")
        rc, out = run("contract-check", u, "--base", "/demo", "--token", alice, "--benchmark")
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] != "PASS"])
        names = [r["check"] for r in out["results"]]
        self.assertIn("admin.benchmark times embed.image", names)
        self.assertIn("admin.benchmark answers 404 for text.extract, which it does not time", names)
        p = "/demo/api/v1/admin/benchmark"
        self.assertEqual(self.call(p, {"purpose": "embed.image"})[0], 401)
        self.assertEqual(self.call(p, {"purpose": "embed.image"}, bob, "POST")[0], 403)
        self.assertEqual(self.call(p, {"purpose": "text.extract"}, alice, "POST")[0], 404)
        self.assertEqual(self.call(p, {}, alice, "POST")[0], 400)
        st, body = self.call(p, {"purpose": "embed.image"}, self.gov(), "POST")   # HMC's scheduled job
        self.assertEqual((st, hmcontract.benchmark_errors(body, "embed.image")), (200, []))
        self.assertEqual(body["model"], "siglip2-vit-b16")

    def test_file_route(self):
        # spec.md §11 `file` (1.63): the governor reads an item's original bytes, with its digest
        alice, gov = self.login("alice"), self.gov()
        def get(uri, tok):
            req = urllib.request.Request(f"http://127.0.0.1:{self.mp}/demo/api/v1/file?uri=" + urllib.parse.quote(uri),
                                         headers={"Authorization": "Bearer " + tok} if tok else {})
            try:
                r = urllib.request.urlopen(req); return r.status, r.headers, r.read()
            except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
        st, h, body = get("hm://demo/note/1", gov)
        self.assertEqual((st, body, h["Content-Type"].split(";")[0]), (200, b"first note", "text/plain"))
        self.assertEqual(h["X-HM-Sha256"], hashlib.sha256(b"first note").hexdigest())
        self.assertIn('filename="first-note.txt"', h["Content-Disposition"])
        ev = self.call("/demo/api/v1/events?limit=1", token=gov)[1]["events"][0]
        self.assertFalse(hmcontract.file_errors(st, h, body, ev["sha256"]))
        # an item made by the person's own UI is served too, as its text
        st, made = self.call("/demo/api/v1/notes", {"label": "Own", "text": "own intake"}, alice, "POST")
        st, h, body = get("hm://demo/note/" + made["id"], gov)
        self.assertEqual((st, body), (200, b"own intake"))
        self.assertEqual(h["X-HM-Sha256"], hashlib.sha256(b"own intake").hexdigest())
        # 404 unknown or another app's, 403 a person, 401 none
        self.assertEqual(get("hm://demo/note/999999", gov)[0], 404)
        self.assertEqual(get("hm://other/note/1", gov)[0], 404)
        self.assertEqual(get("hm://demo/note/1", alice)[0], 403)
        self.assertEqual(get("hm://demo/note/1", None)[0], 401)
        # the reader's checks name what is wrong
        class H(dict): get = dict.get
        good = {"X-HM-Sha256": hashlib.sha256(b"x").hexdigest(), "Content-Type": "text/plain",
                "Content-Disposition": 'attachment; filename="a.txt"'}
        self.assertEqual(hmcontract.file_errors(200, H(good), b"x"), [])
        self.assertTrue(hmcontract.file_errors(200, H(good), b"y"))                       # digest of other bytes
        self.assertTrue(hmcontract.file_errors(200, H(good), b"x", "0" * 64))             # differs from the event
        self.assertTrue(hmcontract.file_errors(200, H({**good, "X-HM-Sha256": good["X-HM-Sha256"].upper()}), b"x"))
        self.assertTrue(hmcontract.file_errors(200, H({**good, "Content-Disposition": 'attachment; filename="\u00e9.txt"'}), b"x"))
        self.assertTrue(hmcontract.file_errors(200, H({**good, "Content-Disposition": "attachment"}), b"x"))
        self.assertTrue(hmcontract.file_errors(404, H(good), b""))
        # contract-check probes it with the governor's token, and a person gets 403 from it
        rc, out = run("contract-check", f"http://127.0.0.1:{self.mp}/demo/", "--base", "/demo", "--token", alice, "--gov-token", gov)
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] != "PASS"])
        self.assertTrue(any("file answers the item's bytes" in str(r) for r in out["results"]), out["results"][-5:])
        self.assertTrue(any("file refuses a person's token" in str(r) for r in out["results"]))

    def test_attention_errors(self):
        e = hmcontract.attention_errors
        ok = {"items": [{"id": "chat:1", "text": "Chat Family waits for approval", "node": "plugins/telegram/chats"}]}
        self.assertEqual(e(ok), [])
        self.assertEqual(e(ok, nodes={"plugins/telegram/chats"}), [])
        self.assertTrue(e(ok, nodes={"plugins"}))                           # a node the menu does not have
        self.assertTrue(e({"items": [ok["items"][0], ok["items"][0]]}))     # an id twice
        self.assertTrue(e({"items": [{"id": "a", "text": "x" * 201, "node": "n"}]}))
        self.assertTrue(e({"items": [{"id": "a", "text": "t"}]}))           # no node
        self.assertTrue(e({"items": [{"id": "a b", "text": "t", "node": "n"}]}))
        self.assertTrue(e({"items": {}}))

    def test_badge_errors(self):
        # spec.md §11 badge (1.51): distinct ids of the app's own, nothing else in the body.
        e = hmcontract.badge_errors
        self.assertEqual(e({"items": []}), [])
        self.assertEqual(e({"items": ["p:12", "m.3_a-b"]}), [])
        self.assertTrue(e({"items": ["a", "a"]}))                                   # once each
        self.assertTrue(e({"items": ["a b"]}))
        self.assertTrue(e({"items": [3]}))
        self.assertTrue(e({"items": [], "count": 0}))                               # HMC counts, not the app
        self.assertTrue(e({"items": [str(i) for i in range(hmcontract.BADGE_MAX + 1)]}))

    def test_badges_errors(self):
        # spec.md §4 Badges (1.51): the arithmetic a client relies on without redoing it.
        e = hmcontract.badges_errors
        row = {"app": "hmbi", "state": "ok", "attention": 1, "incoming": 2, "count": 3, "as_of": "2026-11-14T10:00:00Z"}
        good = {"as_of": "2026-11-14T10:00:00Z", "complete": True, "total": 4, "hmc": {"attention": 1}, "apps": [row]}
        self.assertEqual(e(good), [])
        self.assertTrue(e({**good, "total": 3}))                                     # hmc counts toward it
        self.assertTrue(e({**good, "apps": [{**row, "count": 2}]}))                  # max is not sum
        self.assertTrue(e({**good, "apps": [row, row], "total": 7}))                 # one row per app
        failed = {**row, "state": "failed", "incoming": None, "as_of": None, "count": 1}
        self.assertEqual(e({**good, "apps": [failed], "total": 2, "complete": False}), [])
        self.assertTrue(e({**good, "apps": [failed], "total": 2}))                   # failed is not complete
        self.assertTrue(e({**good, "apps": [{**failed, "incoming": 0}], "total": 2, "complete": False}))  # never a 0
        stale = {**row, "state": "stale"}
        self.assertEqual(e({**good, "apps": [stale], "complete": False}), [])

    def test_badge_route(self):
        # hmkit#398: the demo declares badge, contract-check reads it twice and it changes nothing.
        u, alice = f"http://127.0.0.1:{self.mp}/demo/", self.login("alice")
        rc, out = run("contract-check", u, "--base", "/demo", "--token", alice)
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] != "PASS"])
        names = [r["check"] for r in out["results"]]
        for n in ("badge refuses a stranger", "badge body matches spec.md §11", "reading the badge changes nothing"):
            self.assertIn(n, names)
        self.assertEqual(self.call("/demo/api/v1/badge", token=self.gov())[0], 403)  # the person's, not the governor's
        st, body = self.call("/_hmc/api/badges", token=alice)
        self.assertEqual((st, hmcontract.badges_errors(body)), (200, []))

    def test_home_errors(self):
        # spec.md §4 Home (1.52): rows come in home.order, the unplaced after by app, one default.
        e = hmcontract.home_errors
        row = lambda a, d=False: {"app": a, "default": d}
        good = {"apps": [row("b"), row("a", True), row("c")], "home": {"order": ["b", "a"], "default": "a"}}
        self.assertEqual(e(good), [])
        self.assertTrue(e({**good, "apps": [row("a", True), row("b"), row("c")]}))      # not in order
        self.assertTrue(e({**good, "apps": [row("b"), row("a", True), row("d"), row("c")]}))  # unplaced by app
        self.assertTrue(e({**good, "apps": [row("b"), row("a"), row("c")]}))            # default unmarked
        self.assertTrue(e({**good, "home": {"order": ["b", "b"], "default": None}}))
        self.assertTrue(e({"apps": [], "home": {"order": []}}))                       # default is required
        self.assertEqual(hmcontract.home_order_errors(["link:3", "hmbi"]), [])
        self.assertTrue(hmcontract.home_order_errors(["x" * 129]))

    def test_admin_reset(self):
        # spec.md §15 end to end, on its own mock: a reset really deletes, and the shared one
        # serves notes and events to the other tests. The hmkit#273 verify: dropping one scope
        # leaves the other's counts as they were, and only against a fresh snapshot.
        port = free_port()
        mock = subprocess.Popen([sys.executable, str(KIT / "tools" / "mock-hmc"), "--port", str(port)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            mock.stdout.readline()
            def call(path, data=None, token=None, method=None, ctype="application/json"):
                h = {"Content-Type": ctype}
                if token: h["Authorization"] = "Bearer " + token
                req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, method=method, headers=h,
                                             data=json.dumps(data).encode() if data is not None else None)
                try: r = urllib.request.urlopen(req); return r.status, json.loads(r.read() or b"{}")
                except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
            login = lambda u: call("/_hmc/api/login", {"user": u, "passphrase": u + "-pass"})[1]["access_token"]
            r, b = "/demo/api/v1/admin/reset", "/demo/api/v1/admin/backup"
            alice, bob, gov = login("alice"), login("bob"), self.gov(port)
            self.assertEqual(call(r)[0], 401)
            self.assertEqual(call(r, token=bob)[0], 403)
            self.assertEqual(call(r, token=gov)[0], 403)                      # never the governor
            st, body = call(r, token=alice)
            self.assertEqual((st, hmcontract.reset_errors(body)), (200, []))
            counts = {s["key"]: s["counts"] for s in body["scopes"]}
            self.assertTrue(counts["notes"]["notes"] > 0 and counts["events"]["events"] > 0)
            ask = {"scope": "events", "confirm": "demo"}
            self.assertEqual(call(r, {**ask, "snapshot": "none"}, alice, "POST")[0], 409)
            snap = call(b, {}, alice, "POST")[1]["id"]
            self.assertEqual(call(r, {**ask, "snapshot": snap}, alice, "POST", "text/plain")[0], 415)
            self.assertEqual(call(r, {**ask, "confirm": "other", "snapshot": snap}, alice, "POST")[0], 400)
            self.assertEqual(call(r, {**ask, "scope": "nope", "snapshot": snap}, alice, "POST")[0], 400)
            self.assertEqual(call(r, {**ask, "snapshot": snap}, gov, "POST")[0], 403)
            st, done = call(r, {**ask, "snapshot": snap}, alice, "POST")
            self.assertEqual((st, done), (200, {"scope": "events", "removed": counts["events"], "snapshot": snap}))
            after = {s["key"]: s["counts"] for s in call(r, token=alice)[1]["scopes"]}
            self.assertEqual(after["events"], {"events": 0})
            self.assertEqual(after["notes"], counts["notes"])                  # the other scope untouched
            code, rep = run("contract-check", f"http://127.0.0.1:{port}/demo/", "--token", alice)
            names = {c["check"]: c["status"] == "PASS" for c in rep["results"]}
            for k in ("admin.reset refuses a stranger", "admin.reset GET matches spec.md §15",
                      "admin.reset POST without JSON content type refuses",
                      "admin.reset refuses a confirm naming another app"):
                self.assertTrue(names.get(k), k)
            self.assertEqual(call(r, token=alice)[1]["scopes"][0]["counts"]["notes"], counts["notes"]["notes"])
        finally:
            mock.terminate(); mock.wait()

    def test_demo_passes_both(self):
        u = f"http://127.0.0.1:{self.mp}/demo/"
        rc, out = run("contract-check", u, "--base", "/demo")
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] == "FAIL"])
        seen = {r["check"] for r in out["results"] if r["status"] == "PASS"}
        self.assertIn("every declared series is exposed", seen)                # §12, 1.10
        self.assertIn("dashboard observability/dashboard.json is a Grafana dashboard model", seen)
        rc, out = run("mount-check", u, "--base", "/demo")
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] == "FAIL"])

    def test_bad_app_fails_every_rule(self):
        rc, out = run("mount-check", f"http://127.0.0.1:{self.bp}/bad/", "--base", "/bad")
        self.assertEqual(rc, 1)
        fails = " | ".join(r["check"] + " " + r["why"] for r in out["results"] if r["status"] == "FAIL")
        for needle in ["anonymous is false", "script-src is strict", "object-src 'none'",
                       "no inline script", "no inline handlers", "renders <hm-bar>", "root-relative link[href]='/assets/x.css'",
                       "clears the whole origin", "'token' not prefixed bad:", "deletes every app's caches",
                       "IndexedDB name 'db'", "service worker '/sw.js'", "root-relative URL '/api/v1/things'",
                       "session prefixed with bad", "session Path under /bad/", "api/admin refuses a stranger"]:
            self.assertIn(needle, fails)
        # Allowed, and must not be flagged: HMC's own prefix in a link, and a
        # path suffix joined onto a runtime base (spec §2 rule 2).
        self.assertNotIn("/_hmc/", fails)
        self.assertNotIn("/login/passkey/begin", fails)

    def test_schema_rejects(self):
        v = hmcontract.validate
        ok = {"contract": "2.0", "app": "x1", "version": "1.0.0", "health": "healthz", "settings": []}
        self.assertEqual(v(ok), [])
        self.assertTrue(v({**ok, "health": "/healthz"}))                                   # absolute
        self.assertTrue(v({**ok, "health": "https://e/h"}))
        self.assertTrue(v({k: x for k, x in ok.items() if k != "health"}))                 # missing
        self.assertTrue(v({k: x for k, x in ok.items() if k != "settings"}))               # 2.0: required
        self.assertTrue(v({**ok, "extra": 1}))
        self.assertTrue(v(ok, {"type": "object", "oneOf": []}))
        self.assertTrue(v({**ok, "managed_by": None}))                                     # 2.0: always hmc
        self.assertFalse(v({**ok, "managed_by": "hmc"}))
        for key in ("schema", "config", "users"):
            self.assertTrue(v({**ok, "admin": {key: "x"}}), key)                           # 2.0: removed
        self.assertFalse(v({**ok, "admin": {"backup": "b", "reset": "r", "benchmark": "m"}}))

    def test_sso_flow(self):
        base = f"http://127.0.0.1:{self.mp}"
        def call(path, data=None, token=None):
            h = {"Content-Type": "application/json"}
            if token: h["Authorization"] = "Bearer " + token
            req = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers=h)
            try:
                r = urllib.request.urlopen(req); return r.status, json.loads(r.read() or b"{}"), r.headers
            except urllib.error.HTTPError as e: return e.code, {}, e.headers
        self.assertEqual(call("/_hmc/api/apps")[0], 401)
        self.assertEqual(call("/_hmc/api/login", {"user": "alice", "passphrase": "nope"})[0], 401)
        st, tok, h = call("/_hmc/api/login", {"user": "alice", "passphrase": "alice-pass"})
        self.assertEqual(st, 200)
        cookies = h.get_all("Set-Cookie")
        self.assertTrue(any(c.startswith("hm_refresh=") and "Path=/_hmc/" in c for c in cookies))
        st, apps, _ = call("/_hmc/api/apps", token=tok["access_token"])
        self.assertEqual([a["app"] for a in apps["apps"]], ["demo"])
        self.assertEqual(call("/demo/api/v1/whoami", token=tok["access_token"])[1], {"sub": "alice"})
        st, tok2, _ = call("/_hmc/api/refresh", {"refresh_token": tok["refresh_token"]})
        self.assertEqual(st, 200)
        self.assertEqual(call("/_hmc/api/refresh", {"refresh_token": tok["refresh_token"]})[0], 401)  # rotated
        keys = call("/_hmc/api/keys")[1]["keys"]
        pub = hmtoken.unb64u(keys[0]["x"])
        self.assertEqual(hmtoken.check(tok2["access_token"], {keys[0]["kid"]: pub}, "hmc", base)["sub"], "alice")

    def test_observability(self):
        # spec.md §12 (1.10): the schema shape, and the exposition check.
        v, doc = hmcontract.validate, {"contract": "2.0", "app": "x1", "version": "1.0.0", "health": "h", "settings": []}
        ok = {"metrics": "metrics", "series": [{"name": "x1_rows", "meaning": "rows"}], "dashboard": "d.json"}
        self.assertEqual(v({**doc, "observability": ok}), [])
        for bad in ({"series": []},                                          # metrics required
                    {"metrics": "/metrics"},                                 # relative, §1
                    {"metrics": "m", "series": [{"name": "x1-rows", "meaning": "rows"}]},
                    {"metrics": "m", "series": [{"name": "x1_rows"}]},       # meaning required
                    {"metrics": "m", "series": [{"name": "x1_rows", "meaning": " "}]},
                    {"metrics": "m", "unit": "s"}):
            self.assertTrue(v({**doc, "observability": bad}), bad)
        text = "# TYPE a_hist histogram\na_hist_bucket{le=\"1\"} 0\nb_total{x=\"1\"} 2\nc 1\n"
        for n in ("a_hist", "b_total", "c"):
            self.assertTrue(hmcontract.series_seen(text, n), n)
        for n in ("b", "a", "c_total"):
            self.assertFalse(hmcontract.series_seen(text, n), n)

    def test_every_schema_keyword_is_known(self):
        """hmcontract's validator refuses a keyword it does not implement, and only when a document
        reaches that branch: 7.05.0's `uniqueItems` under `profile` passed every hmkit test and failed
        the first app to declare `profile`. So every keyword of hm-app.schema.json is checked here."""
        schema = json.loads((KIT / "contract" / "hm-app.schema.json").read_text())
        bad = set()
        def walk(node, props=False):
            if isinstance(node, dict):
                if not props:
                    bad.update(set(node) - hmcontract.KNOWN)
                for k, v in node.items():
                    if k in ("properties", "$defs", "patternProperties"):
                        for sub in v.values(): walk(sub)
                    elif k not in ("enum", "const", "default", "examples", "required", "description", "title"):
                        walk(v)
            elif isinstance(node, list):
                for x in node: walk(x)
        walk(schema)
        self.assertEqual(bad - {"$schema", "$id"}, set())

    def test_newer_minor_keys_ignored(self):
        # spec.md §1 (hmkit#121): refused at our own minor, ignored at a higher one.
        v, doc = hmcontract.validate, {"app": "x1", "version": "1.0.0", "health": "h", "extra": 1,
                                       "settings": [], "admin": {"later": "x"}}
        self.assertTrue(v({**doc, "contract": "2.0"}))
        seen = []
        self.assertEqual(v({**doc, "contract": "2.17"}, ignored=seen), [])
        self.assertEqual(sorted(seen), ["$.admin.later", "$.extra"])
        self.assertTrue(v({**doc, "contract": "2.17", "health": "/h"}, ignored=[]))  # known keys still checked
        # 2.4 `kinds`: a relative path like classify and file
        self.assertFalse([e for e in v({**doc, "contract": "2.4", "kinds": "api/v1/kinds"}) if "kinds" in str(e)])
        self.assertTrue([e for e in v({**doc, "contract": "2.4", "kinds": "/abs"}) if "kinds" in str(e)])
        # 2.8 `people`: the same
        self.assertFalse([e for e in v({**doc, "contract": "2.8", "people": "api/v1/people"}) if "people" in str(e)])
        self.assertTrue([e for e in v({**doc, "contract": "2.8", "people": "/abs"}) if "people" in str(e)])
        # 2.3 `profile`: the schema's keywords are ones this validator knows (7.05.0 used uniqueItems,
        # and every app declaring `profile` failed contract-check)
        errs = v({**doc, "contract": "2.3", "profile": ["birth_date", "tax_class"]})
        self.assertFalse([e for e in errs if "profile" in str(e)], errs)
        self.assertTrue([e for e in v({**doc, "contract": "2.3", "profile": ["shoe_size"]}) if "profile" in str(e)])
        major, minor = hmcontract.SUPPORTED
        self.assertTrue(hmcontract.newer_minor({"contract": f"{major}.{minor + 1}"}))
        self.assertFalse(hmcontract.newer_minor({"contract": f"{major}.{minor}"}))
        self.assertIn("DISPLAY_NAME", hmcontract.HOUSE_ENV)               # 2.23: the house names each install
        self.assertFalse(hmcontract.newer_minor({"contract": "2.9"}))   # numeric, not "2.9" > "2.10"
        self.assertFalse(hmcontract.newer_minor({"contract": "1.72"}))  # another major is refused, not "newer"
        self.assertFalse(hmcontract.newer_minor({"contract": "3.1"}))

    def test_prepared_forms_never_save_before_submission(self):
        alice, bob = self.login("alice"), self.login("bob")
        st, made = self.call("/demo/api/v1/notes", {"label": "Original", "text": "Synthetic"}, alice, "POST")
        self.assertEqual(st, 201)
        path = "/demo/api/v1/notes/" + made["id"]
        action = next(a for a in self.call("/demo/api/v1/views", token=alice)[1]["entities"][0]["actions"] if a["id"] == "suggest")
        st, prepared = self.call(path + "/suggest", {}, alice, "POST")
        self.assertEqual((st, hmcontract.prepared_form_errors(prepared, action)), (200, []))
        self.assertEqual(prepared["values"]["label"], "Original")
        self.assertEqual(self.call(path, token=alice)[1]["label"], "Original")
        self.assertEqual(self.call(path + "/suggest", {}, bob, "POST")[0], 404)
        self.assertEqual(self.call(path + "/suggest", {}, method="POST")[0], 401)
        self.assertEqual(self.call(path, {"label": prepared["proposals"]["label"]}, alice, "PATCH")[0], 200)
        self.assertEqual(self.call(path, token=alice)[1]["label"], "A suggested label")

    def test_action_when(self):
        # spec.md §13 (1.28): `when` names enum fields and their choices, on item actions only
        alice = self.login("alice")
        views = self.call("/demo/api/v1/views", token=alice)[1]
        place = next(e for e in views["entities"] if e["kind"] == "place")
        city, sight = place["actions"]
        self.assertTrue(hmcontract.offered(city, {"kind": "city"}))
        self.assertFalse(hmcontract.offered(city, {"kind": "sight"}))
        self.assertFalse(hmcontract.offered(city, {}))
        self.assertTrue(hmcontract.offered({"id": "x"}, {"kind": "sight"}))
        def errs(when, **kw):
            doc = json.loads(json.dumps(views))
            a = next(e for e in doc["entities"] if e["kind"] == "place")["actions"][0]
            a.update(kw); a["when"] = when
            return [x for x in hmcontract.views_errors(doc) if ".when" in x]
        self.assertEqual(errs({"kind": ["city"]}), [])
        self.assertIn("not an enum field", errs({"name": ["A city"]})[0])
        self.assertIn("not among the field's choices", errs({"kind": ["town"]})[0])
        self.assertIn("at least one choice", errs({"kind": []})[0])
        self.assertIn("listed twice", errs({"kind": ["city", "city"]})[0])
        self.assertIn("at least one field", errs({})[0])
        self.assertIn("only an item action", errs({"kind": ["city"]}, path="api/v1/places", method="POST")[0])
        # the app checks too: another kind's edit is 400 and changes nothing
        self.assertEqual(self.call("/demo/api/v1/places/s1/city", {"name": "No"}, alice, "PATCH")[0], 400)
        self.assertEqual(self.call("/demo/api/v1/places/s1", token=alice)[1]["name"], "A sight")

    def test_map_index(self):
        # spec.md §13 (1.61, hmkit#498): every placed item in one answer, an ETag, 304 to it
        alice = self.login("alice")
        views = self.call("/demo/api/v1/views", token=alice)[1]
        place = next(e for e in views["entities"] if e["kind"] == "place")
        self.assertEqual(place["map"], {"path": "api/v1/places-map"})
        u = f"http://127.0.0.1:{self.mp}/demo/api/v1/places-map"
        auth = {"Authorization": "Bearer " + alice}
        self.assertEqual(hmcontract.fetch(u)[0], 401)
        st, h, body = hmcontract.fetch(u, auth)
        got = json.loads(body)
        self.assertEqual((st, hmcontract.map_index_errors(got)), (200, []))
        self.assertEqual([x["id"] for x in got["items"]], ["c1", "s1"])
        st, _, body = hmcontract.fetch(u, dict(auth, **{"If-None-Match": h["ETag"]}))
        self.assertEqual((st, body), (304, b""))
        self.assertEqual(hmcontract.fetch(u, dict(auth, **{"If-None-Match": '"other"'}))[0], 200)
        self.assertIn("geo", hmcontract.map_index_errors({"items": [{"id": "x", "geo": {"lat": 91, "lon": 0}}]})[0])
        self.assertIn("twice", hmcontract.map_index_errors({"items": [{"id": "x", "geo": {"lat": 1, "lon": 2}}] * 2})[0])
        def decl(**change):
            doc = json.loads(json.dumps(views))
            e = next(e for e in doc["entities"] if e["kind"] == "place")
            e.update(change)
            return hmcontract.views_errors(doc)
        self.assertEqual(decl(), [])
        self.assertIn("map layout", decl(layouts=["list"])[0])
        self.assertIn("not the list's", decl(map={"path": "api/v1/places"})[0])
        self.assertIn("not the list's", decl(map={"path": "api/v1/places/{id}"})[0])

    def test_item_input(self):
        # spec.md §13 (1.30): an `item` input carries `of`, one of the document's entities, and only it does
        alice = self.login("alice")
        views = self.call("/demo/api/v1/views", token=alice)[1]
        photo = next(e for e in views["entities"] if e["kind"] == "photo")
        self.assertEqual(next(a for a in photo["actions"] if a["id"] == "set-place")["form"],
                         [{"key": "place", "type": "item", "of": "place", "label": "Place"}])
        self.assertEqual(hmcontract.views_errors(views), [])
        # 1.43: list.preview names one roleless image field, beside a thumb
        def pv(key, **field):
            doc = json.loads(json.dumps(views))
            e = next(e for e in doc["entities"] if e["kind"] == "photo")
            e["list"]["preview"] = key
            next(f for f in e["fields"] if f["key"] == "preview").update(field)
            return hmcontract.views_errors(doc)
        self.assertEqual(pv("preview"), [])
        self.assertIn("list.preview", pv("caption")[0])                    # a text field
        self.assertIn("list.preview", pv("nothing")[0])                    # no such field
        self.assertIn("list.preview", pv("preview", many=True)[0])
        self.assertIn("list.preview", pv("image")[0])                      # the thumb itself has a role
        # 1.44: a field filter may name a many ref, never a many bool or enum
        def flt(key, field):
            doc = json.loads(json.dumps(views))
            e = next(e for e in doc["entities"] if e["kind"] == "photo")
            e["fields"].append({"key": key, **field})
            e["list"].setdefault("filters", []).append({"key": key})
            return hmcontract.views_errors(doc)
        self.assertEqual(flt("who", {"type": "ref", "of": "place", "many": True}), [])
        self.assertIn("not many unless a ref", flt("flags", {"type": "bool", "many": True})[0])
        def errs(**inp):
            doc = json.loads(json.dumps(views))
            a = next(e for e in doc["entities"] if e["kind"] == "photo")["actions"][-1]
            a["form"] = [{"key": "place", "label": "Place", **inp}]
            return hmcontract.views_errors(doc)
        self.assertEqual(errs(type="item", of="place"), [])
        self.assertIn("only of those", errs(type="item")[0])               # item without of
        self.assertIn("only of those", errs(type="string", of="place")[0])  # of on a string
        self.assertIn("not one of the document's entities", errs(type="item", of="nothing")[0])
        self.assertTrue(errs(type="item", of="Place Kind"))                          # of is a word
        # 1.39: items is an ordered pick of one kind, lines a list of texts with an optional max
        self.assertEqual(errs(type="items", of="place"), [])
        self.assertEqual(errs(type="lines", max=12), [])
        self.assertEqual(errs(type="lines"), [])
        self.assertIn("only of those", errs(type="items")[0])
        self.assertIn("only of those", errs(type="lines", of="place")[0])
        self.assertIn("max only on a lines input", errs(type="items", of="place", max=3)[0])
        self.assertIn("takes no default", errs(type="lines", default="a")[0])
        self.assertTrue(errs(type="lines", max=0))                                   # max is positive
        # the app checks: an id that is no place is 400 and changes nothing, a place is taken
        self.assertEqual(self.call("/demo/api/v1/photos/p2/place", {"place": "nowhere"}, alice, "PATCH")[0], 400)
        self.assertEqual(self.call("/demo/api/v1/photos/p2/place", {"place": ["s1"]}, alice, "PATCH")[0], 400)
        self.assertEqual(self.call("/demo/api/v1/photos/p2/place", {}, alice, "PATCH")[0], 400)
        self.assertEqual(self.call("/demo/api/v1/photos/p9/place", {"place": "s1"}, alice, "PATCH")[0], 404)
        self.assertEqual(self.call("/demo/api/v1/photos/p2", token=alice)[1]["place"], "hm://demo/place/c1")
        st, row = self.call("/demo/api/v1/photos/p2/place", {"place": "s1"}, alice, "PATCH")
        self.assertEqual((st, row["place"]), (200, "hm://demo/place/s1"))
        self.call("/demo/api/v1/photos/p2/place", {"place": "c1"}, alice, "PATCH")

    def test_sync(self):
        # spec.md §16 (1.29): the declaration, the page and change shapes, contract-check's walk,
        # and the write headers. The mock is shared, so revisions are read, never assumed.
        alice = self.login("alice")
        doc = self.call("/demo/.well-known/hm-app.json")[1]
        self.assertEqual(hmcontract.sync_doc_errors(doc), [])
        for kinds, why in (([], "empty"), (["note", "note"], "twice"), (["nope"], "not in entities")):
            self.assertIn(why, hmcontract.sync_doc_errors({**doc, "sync": {"url": "s", "kinds": kinds}})[0])
        self.assertTrue(hmcontract.validate({**doc, "sync": {"url": "/abs", "kinds": ["note"]}}))
        item = {"uri": "hm://demo/note/1", "rev": 3, "item": {"id": "1"}, "resources": []}
        page = {"as_of": 3, "scope": "s", "next": None, "changes": [item, {"uri": "hm://demo/note/2", "rev": 2, "deleted": True}]}
        self.assertEqual(hmcontract.sync_page_errors(page, "demo", {"note"}), [])
        for bad in ({**item, "rev": 4},                                           # after as_of
                    {**item, "deleted": True},                                    # a tombstone carries nothing else
                    {"uri": "hm://demo/note/2", "rev": 1, "deleted": True, "reason": "gone"},
                    {**item, "uri": "hm://demo/trip/t1"},                         # not a carried kind
                    {**item, "resources": [{"path": "/abs", "sha256": "0" * 64, "bytes": 1, "mime": "a/b", "optional": False}]}):
            self.assertTrue(hmcontract.sync_page_errors({**page, "changes": [bad]}, "demo", {"note"}), bad)
        # 2.25: storage classes, a Resource's class and at, windows by the date role
        s = doc["sync"]
        self.assertTrue(hmcontract.validate({**doc, "sync": {**s, "offline": [{"id": "x", "label": {"en": "X"}, "default": {"days": 0, "bytes": None}, "mode_default": "carry"}]}}))
        self.assertTrue(hmcontract.validate({**doc, "sync": {**s, "offline": [{"id": "x", "label": {"en": "X"}, "default": {"days": None, "bytes": None}, "mode_default": "keep"}]}}))
        twice = s["offline"] * 2
        self.assertIn("twice", hmcontract.sync_doc_errors({**doc, "sync": {**s, "offline": twice}})[0])
        views = self.call("/demo/api/v1/views", token=alice)[1]
        self.assertEqual(hmcontract.sync_doc_errors({**doc, "sync": {**s, "window": {"photo": 30}}}, views), [])
        for window, why in (({"nope": 30}, "not a carried kind"), ({"photo": 0}, "at least 1"), ({"note": 30}, "role date")):
            self.assertIn(why, " ".join(hmcontract.sync_doc_errors({**doc, "sync": {**s, "window": window}}, views)))
        res = {"path": "o.jpg", "sha256": "0" * 64, "bytes": 1, "mime": "image/jpeg", "optional": True, "class": "originals", "at": "2026-01-11T00:00:00Z"}
        self.assertEqual(hmcontract.resource_errors(res, "$", {"originals"}), [])
        self.assertEqual(hmcontract.resource_errors({**res, "at": None}, "$", {"originals"}), [])
        for bad, why in (({k: v for k, v in res.items() if k != "at"}, "together"), ({**res, "class": "thumbs"}, "not one of"),
                         ({**res, "at": "2026-01-11"}, "ISO 8601"), ({**res, "optional": False}, "optional")):
            self.assertIn(why, " ".join(hmcontract.resource_errors(bad, "$", {"originals"})), bad)
        u = f"http://127.0.0.1:{self.mp}/demo/"
        rc, out = run("contract-check", u, "--base", "/demo", "--token", alice)
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] == "FAIL"])
        self.assertTrue(any(r["check"].startswith("sync walks a snapshot") for r in out["results"] if r["status"] == "PASS"))

        def write(method, path, body, **hd):
            req = urllib.request.Request(u + path, data=None if body is None else json.dumps(body).encode(), method=method,
                                         headers={"Authorization": "Bearer " + alice, "Content-Type": "application/json", **hd})
            try:
                with urllib.request.urlopen(req) as r: return r.status, r.headers, r.read()
            except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
        st, h, _ = write("POST", "api/v1/notes", {"label": "Synced"}, **{"Idempotency-Key": "t-sync-1"})
        self.assertEqual(st, 201)
        made, rev = h["Location"], int(h["ETag"].strip('"'))
        self.assertEqual(write("POST", "api/v1/notes", {"label": "Synced"}, **{"Idempotency-Key": "t-sync-1"})[1]["Location"], made)
        self.assertEqual(write("POST", "api/v1/notes", {"label": "Else"}, **{"Idempotency-Key": "t-sync-1"})[0], 409)
        iid = made.rsplit("/", 1)[1]
        self.assertEqual(write("PATCH", f"api/v1/notes/{iid}", {"label": "x"}, **{"If-Match": "12"})[0], 400)
        self.assertEqual(write("PATCH", f"api/v1/notes/{iid}", {"label": "x"}, **{"If-Match": f'"{rev - 1}"'})[0], 412)
        st, h, _ = write("DELETE", f"api/v1/notes/{iid}", None, **{"If-Match": f'"{rev}"'})
        self.assertEqual((st, int(h["ETag"].strip('"')) > rev), (204, True))
        st, _, b = write("PATCH", f"api/v1/notes/{iid}", {"label": "x"}, **{"If-Match": f'"{rev}"'})
        self.assertEqual((st, json.loads(b)["tombstone"]["uri"]), (410, made))

    def test_views(self):
        # spec.md §13 (1.13): the demo's document, every list and detail, the edit action,
        # contract-check with a token, and the rules the schema subset cannot say.
        alice, bob = self.login("alice"), self.login("bob")
        u = f"http://127.0.0.1:{self.mp}/demo/"
        rc, out = run("contract-check", u, "--base", "/demo", "--token", alice)
        self.assertEqual(rc, 0, [r for r in out["results"] if r["status"] == "FAIL"])
        seen = {r["check"] for r in out["results"] if r["status"] == "PASS"}
        self.assertIn("views match hm-views.schema.json and spec.md §13", seen)
        self.assertEqual(self.call("/demo/api/v1/views")[0], 401)
        st, views = self.call("/demo/api/v1/views", token=alice)
        doc = self.call("/demo/.well-known/hm-app.json")[1]
        self.assertEqual((st, hmcontract.views_errors(views, doc)), (200, []))
        layouts = {l for e in views["entities"] for l in e["layouts"]}
        self.assertTrue({"list", "gallery", "timeline", "map", "custom:demo.board"} <= layouts)
        ents = {e["kind"]: e for e in views["entities"]}
        st, page = self.call("/demo/api/v1/photos?limit=2", token=alice)
        self.assertEqual((st, len(page["items"]), hmcontract.page_errors(page, ents["photo"])), (200, 2, []))
        st, rest = self.call("/demo/api/v1/photos?limit=10&after=" + page["next"], token=alice)
        self.assertEqual((st, rest["next"], len(rest["items"])), (200, None, 3))
        self.assertEqual(self.call("/demo/api/v1/photos?after=garbage", token=alice)[0], 400)
        st, trip = self.call("/demo/api/v1/trips/t1", token=alice)
        self.assertEqual((st, hmcontract.item_errors(trip, ents["trip"])), (200, []))
        self.assertEqual(self.call("/demo/api/v1/trips/none", token=alice)[0], 404)
        st, hit = self.call("/demo/api/v1/notes?q=apples", token=alice)
        self.assertEqual([i["id"] for i in hit["items"]], ["1"])
        # the edit action: owner only, answers the fresh item; bob sees the shared note, cannot edit
        self.assertEqual(self.call("/demo/api/v1/notes/1", {"label": "Renamed"}, bob, "PATCH")[0], 403)
        self.assertEqual(self.call("/demo/api/v1/notes/1", {"owner": "bob"}, alice, "PATCH")[0], 400)
        st, n = self.call("/demo/api/v1/notes/1", {"label": "Renamed"}, alice, "PATCH")
        self.assertEqual((st, n["label"], hmcontract.item_errors(n, ents["note"])), (200, "Renamed", []))
        self.assertEqual(self.call("/demo/api/v1/notes/1", {"label": "First note"}, alice, "PATCH")[0], 200)
        # 1.14: random, histogram, until, and a detail-only video
        for c in ("photo list answers order=random (1.14)", "photo list answers histogram=month (1.14)",
                  "photo list refuses a malformed until"):
            self.assertIn(c, seen)
        self.assertTrue(any(c.startswith("photo list answers until=") for c in seen), seen)
        st, r = self.call("/demo/api/v1/photos?order=random&limit=2", token=alice)
        self.assertEqual((st, len(r["items"]), r["next"], hmcontract.page_errors(r, ents["photo"])), (200, 2, None, []))
        st, h = self.call("/demo/api/v1/photos?histogram=month", token=alice)
        self.assertEqual((st, hmcontract.histogram_errors(h), sum(b["count"] for b in h["buckets"])), (200, [], 5))
        st, u3 = self.call("/demo/api/v1/photos?until=2026-03", token=alice)
        self.assertEqual((st, [i["taken"] for i in u3["items"]]), (200, ["2026-03-13", "2026-02-12", "2026-01-11"]))
        self.assertEqual(self.call("/demo/api/v1/photos?until=2026-3", token=alice)[0], 400)
        st, p1 = self.call("/demo/api/v1/photos/p1", token=alice)
        self.assertEqual((st, "clip" in p1, "clip" in page["items"][0]), (200, True, False))
        # 1.46: newest first by the date role, order=oldest reverses, a next keeps its order
        self.assertIn("photo list orders by its date role (1.46)", seen)
        st, n1 = self.call("/demo/api/v1/photos?limit=2", token=alice)
        st2, o1 = self.call("/demo/api/v1/photos?order=oldest&limit=2", token=alice)
        self.assertEqual(([i["taken"] for i in n1["items"]], [i["taken"] for i in o1["items"]]),
                         (["2026-05-15", "2026-04-14"], ["2026-01-11", "2026-02-12"]))
        self.assertEqual(self.call("/demo/api/v1/photos?order=oldest&after=" + n1["next"], token=alice)[0], 400)
        self.assertEqual(self.call("/demo/api/v1/photos?order=sideways", token=alice)[0], 400)
        oe = hmcontract.order_errors
        self.assertTrue(oe({"items": [{"t": "2026-01"}, {"t": "2026-02"}]}, {"items": []}, "t"))
        self.assertTrue(oe({"items": []}, {"items": [{"t": None}, {"t": "2026-02"}]}, "t"))
        self.assertEqual(oe({"items": [{"t": "2026-02"}, {"t": None}]}, {"items": [{"t": "2026-01"}, {"t": None}]}, "t"), [])
        he = hmcontract.histogram_errors
        self.assertTrue(he({"buckets": [{"key": "2026-01", "count": 1}, {"key": "2026-02", "count": 1}]}))  # oldest first
        self.assertTrue(he({"buckets": [{"key": "2026-1", "count": 1}]}))
        self.assertTrue(he({"buckets": [{"key": "2026-01", "count": 0}]}))
        self.assertTrue(hmcontract.value_errors("https://x/y.mp4", {"type": "video"}, "$"))     # relative only
        self.assertEqual(hmcontract.value_errors("api/clip.mp4", {"type": "video"}, "$"), [])
        # 1.25: a file value is {path, mime, name, bytes?}, many each by element; the demo serves its two
        fv = lambda v, **k: hmcontract.value_errors(v, {"type": "file", **k}, "$")
        f1 = {"path": "api/v1/files/kit.pdf", "mime": "application/pdf", "name": "kit.pdf", "bytes": 12}
        self.assertEqual(fv(f1), [])
        self.assertEqual(fv({k: f1[k] for k in ("path", "mime", "name")}), [])            # bytes optional
        self.assertEqual(fv(None), [])
        self.assertEqual(fv([f1, {**f1, "mime": "application/vnd.apple.pkpass"}], many=True), [])
        for bad in ({k: f1[k] for k in ("path", "name")},                                 # no mime
                    {**f1, "mime": "pdf"}, {**f1, "mime": ""},
                    {**f1, "path": "https://x/kit.pdf"}, {**f1, "path": "/api/kit.pdf"},  # relative only
                    {**f1, "name": "a/kit.pdf"}, {**f1, "name": ""},
                    {**f1, "extra": 1}, {**f1, "bytes": -1}, {**f1, "bytes": True}, {**f1, "bytes": 1.5},
                    "api/kit.pdf", [f1]):
            self.assertTrue(fv(bad), bad)
        self.assertEqual(len(fv([f1, {**f1, "name": "a/b"}, f1, {**f1, "bytes": -1}], many=True)), 2)   # per element
        self.assertTrue(fv(f1, many=True))                                                # a many field is a list
        self.assertEqual(p1["attachment"], [{"path": "api/v1/files/kit.pdf", "mime": "application/pdf", "name": "kit.pdf", "bytes": 45},
                                            {"path": "api/v1/files/ticket.pkpass", "mime": "application/vnd.apple.pkpass",
                                             "name": "ticket.pkpass", "bytes": 22}])
        self.assertEqual(hmcontract.item_errors(p1, ents["photo"]), [])
        for a in p1["attachment"]:
            self.assertEqual(self.raw("/demo/" + a["path"], alice), (200, a["mime"], a["bytes"]))
        self.assertEqual(self.raw("/demo/api/v1/files/kit.pdf", None)[0], 401)
        self.assertEqual(self.raw("/demo/api/v1/files/nope.pdf", alice)[0], 404)
        # 1.15: the albums filter and the gallery tiling
        for c in ("photo filter album answers its choices (1.15)", "photo list answers album= (1.15)",
                  "photo list answers 404 for an unknown album"):
            self.assertIn(c, seen)
        self.assertEqual(self.call("/demo/api/v1/albums")[0], 401)
        st, al = self.call("/demo/api/v1/albums", token=alice)
        self.assertEqual((st, hmcontract.filter_errors(al), [a["id"] for a in al["items"]]), (200, [], ["a1", "a2"]))
        st, a1 = self.call("/demo/api/v1/photos?album=a1", token=alice)
        self.assertEqual((st, [i["id"] for i in a1["items"]], hmcontract.page_errors(a1, ents["photo"])), (200, ["p1", "p2"], []))
        st, h1 = self.call("/demo/api/v1/photos?album=a2&histogram=month", token=alice)
        self.assertEqual((st, sum(b["count"] for b in h1["buckets"])), (200, 3))
        st, r1 = self.call("/demo/api/v1/photos?album=a1&order=random&limit=5", token=alice)
        self.assertEqual((st, sorted(i["id"] for i in r1["items"])), (200, ["p1", "p2"]))
        self.assertEqual(self.call("/demo/api/v1/photos?album=zz", token=alice)[0], 404)
        # the rules
        e = lambda **k: {"schema": "hm-views/1", "entities": [{**ents["place"], **k}]}
        ve = lambda d: hmcontract.views_errors(d, doc)
        self.assertEqual(ve(e()), [])
        self.assertTrue(ve(e(list={"path": "api/v1/places", "histogram": True})))        # no date role
        self.assertTrue(ve(e(list={"path": "api/v1/places", "order": True})))            # no date role (1.46)
        self.assertTrue(ve(e(list={"path": "api/v1/places", "window": 30})))             # no date role (2.25)
        self.assertTrue(ve(e(list={"path": "api/v1/places", "window": 0})))
        te = lambda **k: {"schema": "hm-views/1", "entities": [{**ents["trip"], "list": {**ents["trip"]["list"], "range": k}}, ents["place"]]}
        self.assertEqual(ve(te(end="end", days=42)), [])                                 # 2.26
        self.assertTrue(ve(te(end="name", days=42)))
        self.assertTrue(ve(te(end="end", days=7)))
        self.assertTrue(ve(e(list={"path": "api/v1/places", "range": {"end": "at", "days": 42}})))
        # 2.26 range: a day in the middle of a long item, a printed month, the day after, the refusals
        trips = lambda q: self.call("/demo/api/v1/trips?" + q, token=alice)
        got = lambda q: [i["id"] for i in trips(q)[1]["items"]]
        self.assertEqual(got("from=2026-02-10&to=2026-02-10"), ["t2"])
        self.assertEqual(got("from=2026-03-02&to=2026-04-01"), ["t2", "t1"])
        self.assertEqual(got("from=2026-03-03&to=2026-03-31"), [])
        self.assertEqual(got("from=2026-04-30&to=2026-04-30&q=spring"), ["t1"])
        for q in ("from=2026-04-01", "to=2026-04-01", "from=x&to=2026-04-01", "from=2026-02-30&to=2026-04-01",
                  "from=2026-04-02&to=2026-04-01", "from=2026-01-01&to=2027-01-02", "from=2026-01-01&to=2026-01-02&until=2026-01"):
            self.assertEqual(trips(q)[0], 400, q)
        days = lambda a, b=None: hmcontract.item_days({"a": a, "b": b}, "a", "b")
        self.assertEqual(days("2026-12-22T22:00+01:00", "2026-12-24T00:00+01:00"), ("2026-12-22", "2026-12-23"))
        self.assertEqual(days("2026-12-22T22:00:00Z", "2026-12-24T00:00:00Z"), ("2026-12-22", "2026-12-23"))
        self.assertEqual(days("2026-12-22T22:00Z", "2026-12-24T00:30Z"), ("2026-12-22", "2026-12-24"))
        self.assertEqual(days("2026-12-22T00:00Z", "2026-12-22T00:00Z"), ("2026-12-22", "2026-12-22"))
        self.assertEqual(days("2026"), ("2026-01-01", "2026-12-31"))
        self.assertIsNone(days(None))
        pe = lambda **k: {"schema": "hm-views/1", "entities": [{**ents["photo"], "list": {**ents["photo"]["list"], **k}}, ents["place"]]}
        self.assertEqual([x for x in ve(pe(window=30)) if "window" in x], [])
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "v", "type": "video", "role": "thumb"}])))
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "v", "type": "file", "role": "subtitle"}])))   # no role takes a file
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "v", "type": "file", "role": "thumb"}])))
        self.assertEqual(ve(e(fields=ents["place"]["fields"] + [{"key": "v", "type": "file", "many": True}])), [])
        fl = {"key": "tree", "label": {"en": "Trees"}, "path": "api/v1/trees"}
        pl = ents["place"]["list"]
        self.assertEqual(ve(e(list={**pl, "filters": [fl]}, gallery={"tile": "square", "columns": [3, 1, 6]})), [])
        self.assertTrue(ve(e(list={**pl, "filters": [{**fl, "key": "q"}]})))             # a list parameter
        self.assertTrue(ve(e(list={**pl, "filters": [fl, fl]})))                         # key twice
        self.assertTrue(ve(e(list={**pl, "filters": [{**fl, "path": "api/v1/{x}"}]})))   # placeholder
        self.assertTrue(ve(e(list={**pl, "filters": [{**fl, "label": {"english": "T"}}]})))
        self.assertTrue(ve(e(gallery={"tile": "square", "columns": [7]})))               # 1 to 6
        self.assertTrue(ve(e(gallery={"tile": "square", "columns": [2, 2]})))            # once each
        self.assertTrue(ve(e(gallery={"tile": "square", "columns": []})))                # empty
        self.assertTrue(ve(e(gallery={"tile": "round"})))                                # not a tile
        # 2.30: the unfiltered choice's name, a seen route, unread counts
        self.assertEqual(ve(e(list={**pl, "filters": [{**fl, "default_label": {"en": "Now"}, "seen": "api/v1/seen"}]})), [])
        self.assertTrue(ve(e(list={**pl, "filters": [{**fl, "default_label": {"english": "N"}}]})))
        self.assertTrue(ve(e(list={**pl, "filters": [{**fl, "seen": "api/v1/{id}/seen"}]})))
        self.assertTrue(ve(e(list={**pl, "filters": [{"key": "kind", "seen": "api/v1/seen"}]})))   # a field filter has none
        fe = hmcontract.filter_errors
        self.assertEqual(fe({"items": [{"id": "t1", "title": "A", "unread": 1}, {"id": "t2", "title": "B", "unread": 0}], "unread": 9}), [])
        for bad in (-1, True, "3", None, 1.5):
            self.assertTrue(fe({"items": [{"id": "t1", "title": "A", "unread": bad}]}))
            self.assertTrue(fe({"items": [], "unread": bad}))
        self.assertEqual(fe({"items": [{"id": "t1", "title": "A"}, {"id": "t2", "title": "B"}]}), [])
        self.assertTrue(fe({"items": [{"id": "t1"}]}))                                   # no title
        self.assertTrue(fe({"items": [{"id": "t1", "title": ""}]}))
        self.assertTrue(fe({"items": [{"id": "t1", "title": "A"}, {"id": "t1", "title": "B"}]}))
        self.assertTrue(fe({"items": [{"id": "a b", "title": "A"}]}))                    # bad id
        self.assertTrue(fe({"items": {}}))
        # 1.16: field filters, picture search, entity and many actions, help, theme, ask
        for c in ("photo list answers favorite=true (1.16)", "photo list refuses a malformed favorite",
                  "photo list answers place=c1 (1.16)", "photo list answers 404 for an unknown place",
                  "photo list answers match=picture (1.16)", "photo list refuses a malformed match"):
            self.assertIn(c, seen)
        self.assertEqual((views["theme"], views["ask"]), ({"scheme": "light", "accent": "#3366cc"}, {"path": "api/v1/ask"}))
        st, fv = self.call("/demo/api/v1/photos?favorite=true", token=alice)
        self.assertEqual((st, [i["id"] for i in fv["items"]]), (200, ["p3", "p1"]))
        st, fa = self.call("/demo/api/v1/photos?favorite=true&album=a1&order=random&limit=9", token=alice)
        self.assertEqual((st, [i["id"] for i in fa["items"]]), (200, ["p1"]))           # AND, with random
        st, pc = self.call("/demo/api/v1/photos?place=c1&histogram=month", token=alice)
        self.assertEqual((st, sum(b["count"] for b in pc["buckets"])), (200, 2))
        self.assertEqual(self.call("/demo/api/v1/photos?favorite=false", token=alice)[0], 400)
        self.assertEqual(self.call("/demo/api/v1/photos?place=zz", token=alice)[0], 404)
        st, pk = self.call("/demo/api/v1/photos?q=photo%201&match=picture&limit=6", token=alice)
        self.assertEqual((st, [i["id"] for i in pk["items"]], pk["next"]), (200, ["p5", "p4"], None))
        self.assertEqual(self.call("/demo/api/v1/photos?q=x&match=words", token=alice)[0], 400)
        self.assertTrue(ve(e(list={**pl, "picture": True})))                                # needs search
        # 1.41: near, the same shot by the app's own model
        self.assertIn("photo list answers near= (1.41)", seen)
        self.assertIn("photo list refuses an empty near", seen)
        st, nr = self.call("/demo/api/v1/photos?near=p5,p2,zz,p1,p3", token=alice)
        self.assertEqual((st, nr), (200, {"model": "demo-embed", "groups": [["p2", "p1"]], "missing": ["p5"]}))
        for bad in ("", "p1,,p2", ",".join(f"p{i}" for i in range(201))):
            self.assertEqual(self.call("/demo/api/v1/photos?near=" + bad, token=alice)[0], 400)
        self.assertTrue(ve(e(list={**pl, "near": True})))                                   # no thumb role
        ne = hmcontract.near_errors
        self.assertEqual(ne({"model": None, "groups": [], "missing": ["a"]}, ["a"]), [])
        self.assertTrue(ne({"model": None, "groups": [["a", "b"]], "missing": []}, ["a", "b"]))   # model off
        self.assertTrue(ne({"model": "m", "groups": [["a"]], "missing": []}, ["a"]))              # one is no group
        self.assertTrue(ne({"model": "m", "groups": [["a", "z"]], "missing": []}, ["a", "b"]))    # not asked
        self.assertTrue(ne({"model": "m", "groups": [["a", "b"]], "missing": ["a"]}, ["a", "b"]))  # twice
        st, nn = self.call("/demo/api/v1/notes", {"label": "From the +", "text": "made by an entity action"}, alice, "POST")
        self.assertEqual((st, nn["label"], hmcontract.item_errors(nn, ents["note"])), (201, "From the +", []))
        self.assertEqual(self.call(f"/demo/api/v1/notes/{nn['id']}", token=bob)[0], 404)  # alice's own
        self.assertEqual(self.call("/demo/api/v1/notes", {"text": "no label"}, alice, "POST")[0], 400)
        st, dd = self.call("/demo/api/v1/photos/date", {"ids": ["p4", "p5"], "taken": "2026-03"}, alice, "POST")
        self.assertEqual((st, [i["taken"] for i in dd["items"]]), (200, ["2026-03", "2026-03"]))
        self.call("/demo/api/v1/photos/date", {"ids": ["p4"], "taken": "2026-04-14"}, alice, "POST")
        self.call("/demo/api/v1/photos/date", {"ids": ["p5"], "taken": "2026-05-15"}, alice, "POST")
        self.assertEqual(self.call("/demo/api/v1/photos/date", {"ids": ["p9"], "taken": "2026"}, alice, "POST")[0], 404)
        st, na = self.call("/demo/api/v1/albums", {"title": "Autumn"}, alice, "POST")
        self.assertEqual((st, hmcontract.filter_errors({"items": [na]})), (201, []))
        self.assertEqual(self.call("/demo/api/v1/albums", {"title": ""}, alice, "POST")[0], 400)
        DEMO_FL = {"key": "tree", "label": {"en": "Trees"}, "path": "api/v1/trees",
                   "create": {"label": {"en": "Create a tree"}, "form": [{"key": "name", "type": "string", "label": "Name"}]}}
        self.assertEqual(ve(e(list={**pl, "filters": [DEMO_FL]})), [])
        self.assertTrue(ve(e(list={**pl, "filters": [{**DEMO_FL, "create": {"label": {"en": "x"}, "form": [{"key": "n", "type": "colour", "label": "N"}]}}]})))
        self.assertTrue(ve(e(list={**pl, "filters": [{"key": "kind", "create": DEMO_FL["create"]}]})))  # a field filter has no create
        st, ans = self.call("/demo/api/v1/ask", {"q": "what is here?", "lang": "en"}, alice, "POST")
        self.assertEqual((st, hmcontract.ask_errors(ans)), (200, []))
        self.assertEqual(self.call("/demo/api/v1/ask", {"q": " "}, alice, "POST")[0], 400)
        self.assertTrue(hmcontract.ask_errors({"answer": "x", "refs": ["https://x"]}))   # refs are hm uris
        fd = lambda **k: {"key": "kind", **k}
        self.assertEqual(ve(e(list={**pl, "filters": [fd()]})), [])                       # an enum field
        self.assertTrue(ve(e(list={**pl, "filters": [fd(key="name")]})))                 # a text field
        self.assertTrue(ve(e(list={**pl, "filters": [fd(key="nope")]})))                 # no such field
        self.assertTrue(ve(e(list={**pl, "filters": [{"key": "tree", "path": "api/v1/trees"}]})))  # choice needs a label
        self.assertTrue(ve(e(list={**pl, "filters": [fd(key="match")]})))                 # a list parameter
        act = {"id": "add", "label": {"en": "Add"}, "method": "POST", "path": "api/v1/places"}
        self.assertEqual(ve(e(actions=[act, {**act, "id": "tag", "many": True}])), [])
        self.assertTrue(ve(e(actions=[{**act, "method": "PATCH"}])))                     # entity action is a POST
        self.assertTrue(ve(e(actions=[{**act, "many": True, "path": "api/v1/places/{id}"}])))  # many names no {id}
        self.assertTrue(ve(e(actions=[{**act, "path": "api/v1/{x}"}])))                  # only {id}
        when = {**act, "form": [{"key": "at", "type": "datetime", "label": "At"}, {"key": "d", "type": "date", "label": "D"}]}
        self.assertEqual(ve(e(actions=[when])), [])                                       # date inputs in a form
        # lens (2.38): a path, a frame's size, and an action that takes the picture a tap sends
        takes = {"id": "shoot", "method": "POST", "path": "api/v1/places", "label": {"en": "Photo"},
                 "form": [{"key": "photo", "type": "file", "label": "Photo", "accepts": ["image/jpeg"], "max_bytes": 1000}]}
        look = {"path": "api/v1/lens", "edge": 640, "max_bytes": 1048576}
        lens = lambda acts=(takes,), **m: [x for x in ve(e(actions=list(acts), lens={**look, **m})) if "lens" in x]
        self.assertEqual(lens(), [])
        self.assertTrue(lens(()))                                                         # nothing takes the picture
        self.assertTrue(lens(path="api/v1/lens/{id}"))
        self.assertTrue(lens(edge=4000))
        self.assertTrue(lens(edge=10))
        self.assertTrue(lens(every=2))                                                    # no other key
        self.assertTrue(ve({**e(), "theme": {"scheme": "sepia"}}))
        self.assertTrue(ve({**e(), "theme": {"accent": "blue"}}))
        self.assertTrue(ve({**e(), "help": {"ru": "только"}}))                            # en always
        self.assertTrue(ve({**e(), "ask": {"path": "/abs"}}))
        self.assertTrue(ve(e(kind="person")))                                            # not in entities
        self.assertTrue(ve(e(layouts=["gallery"])))                                      # no thumb
        self.assertTrue(ve(e(layouts=["custom:hmtree.canvas"])))                         # another app's module
        self.assertTrue(ve(e(layouts=["map", "map"])))
        self.assertTrue(ve(e(detail={"path": "api/v1/places"})))                         # no {id}
        self.assertTrue(ve(e(fields=[{"key": "name", "type": "text"}])))                 # no title
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "near", "type": "ref"}])))   # ref without of
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "x", "type": "text", "of": "place"}])))
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "k", "type": "enum"}])))     # no choices
        self.assertTrue(ve(e(fields=ents["place"]["fields"] + [{"key": "id", "type": "text"}])))
        self.assertTrue(ve(e(fields=[{"key": "name", "type": "image", "role": "title"}])))  # title is text
        self.assertTrue(ve(e(title={"en": "Places", "russian": "x"})))
        self.assertTrue(ve(e(type="x")))                                                 # schema: unknown key
        act = {"id": "rm", "label": {"en": "Remove"}, "method": "DELETE", "path": "api/v1/places/{id}"}
        self.assertEqual(ve(e(actions=[act])), [])
        self.assertTrue(ve(e(actions=[{**act, "form": [{"key": "a", "type": "string", "label": "A"}]}])))
        self.assertTrue(ve(e(actions=[{**act, "method": "PATCH", "form": [{"key": "a", "type": "enum", "label": "A"}]}])))
        self.assertTrue(ve(e(actions=[{**act, "method": "PATCH", "form": [{"key": "a", "type": "purpose", "label": "A"}]}])))
        # item values
        f = lambda t, **k: {"key": "v", "type": t, **k}
        va = hmcontract.value_errors
        for t, ok, bad in [("date", "1871", "1871-13"), ("date", "1871-02-28", "28.02.1871"),
                           ("datetime", "2026-10-23T10:00:00+02:00", "2026-10-23 10:00"),
                           ("geo", {"lat": 1, "lon": 2}, {"lat": 91, "lon": 0}),
                           ("image", "media/1.jpg", "/media/1.jpg"), ("uri", "https://x.org/", "ftp://x"),
                           ("bool", False, 0), ("number", 2.5, True)]:
            self.assertEqual(va(ok, f(t), "$"), [], t)
            self.assertTrue(va(bad, f(t), "$"), (t, bad))
        self.assertEqual(va(["hm://demo/place/c1"], f("ref", of="place", many=True), "$"), [])
        self.assertTrue(va("hm://demo/trip/t1", f("ref", of="place"), "$"))           # the wrong kind
        self.assertTrue(va("hm://demo/place/c1", f("ref", of="place", many=True), "$"))  # many is a list
        self.assertEqual(va(None, f("geo"), "$"), [])

    def test_routing(self):
        # spec.md §11 (1.8), end to end against the demo: ingest as the person (dedupe by
        # sha256, refusals), search and resolve as the person, undo through DELETE, events
        # and classify for the governor only, and HMC's own resolve.
        import hashlib, uuid
        alice, bob, gov = self.login("alice"), self.login("bob"), self.gov()
        base = f"http://127.0.0.1:{self.mp}"
        def ingest(tok, data, ctype="text/plain", **fields):
            b = uuid.uuid4().hex
            parts = [f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="n.txt"\r\n'
                     f"Content-Type: {ctype}\r\n\r\n".encode() + data + b"\r\n"]
            parts += [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
            req = urllib.request.Request(base + "/demo/api/v1/ingest", data=b"".join(parts) + f"--{b}--\r\n".encode(),
                                         method="POST", headers={"Authorization": "Bearer " + tok,
                                                                 "Content-Type": f"multipart/form-data; boundary={b}"})
            try: r = urllib.request.urlopen(req); return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
        body = b"Pears on a plate\nstill life in oil"
        sha = hashlib.sha256(body).hexdigest()
        st, got = ingest(alice, body, hint="note", sha256=sha)
        self.assertEqual((st, got["duplicate"], hmcontract.ingest_errors(got, "demo")), (201, False, []))
        uri = got["from"]["uri"]
        st, again = ingest(alice, body)
        self.assertEqual((st, again["duplicate"], again["from"]["uri"]), (200, True, uri))   # a retry, no copy
        self.assertEqual(ingest(bob, body)[0], 201)                                        # per person
        self.assertEqual(ingest(alice, b"x", "application/pdf")[0], 415)
        self.assertEqual(ingest(alice, b"y", hint="booking")[0], 400)
        self.assertEqual(ingest(alice, b"z", sha256="0" * 64)[0], 400)
        # 1.26 into: a declared kind of this app, an item that exists; a refusal stores nothing
        self.assertEqual(ingest(alice, b"into", into="hm://demo/trip/t1")[0], 201)
        self.assertEqual(ingest(alice, b"into2", into="hm://demo/place/c1")[0], 400)
        self.assertEqual(ingest(alice, b"into2", into="hm://other/trip/t1")[0], 400)
        self.assertEqual(ingest(alice, b"into2", into="hm://demo/trip/t9")[0], 404)
        self.assertEqual(ingest(alice, b"into2")[1]["duplicate"], False)                   # the 404 kept nothing
        self.assertEqual(ingest(gov, b"w")[0], 403)
        self.assertEqual(self.call("/demo/api/v1/ingest", {}, alice, "POST")[0], 415)
        # search and resolve, as the person; the item is alice's own, not shared
        q = urllib.parse.quote
        st, res = self.call("/demo/api/v1/search?q=pears", token=alice)
        self.assertEqual((st, hmcontract.search_errors(res, "demo")), (200, []))
        self.assertIn(uri, [r["from"]["uri"] for r in res["rows"]])
        self.assertEqual(self.call("/demo/api/v1/search?q=", token=alice)[0], 400)
        st, r = self.call("/demo/api/v1/resolve?uri=" + q(uri), token=alice)
        self.assertEqual((st, hmcontract.resolve_errors(r, "demo", ["note"])), (200, []))
        for thumb, ok in (("api/v1/notes/1/thumb", True), ("/abs", False), ("https://x.invalid/t", False), (3, False)):
            self.assertEqual(hmcontract.resolve_errors({**r, "thumb": thumb}, "demo", ["note"]) == [], ok, thumb)
        self.assertEqual(self.call("/demo/api/v1/resolve?uri=" + q(uri), token=bob)[0], 404)
        self.assertEqual(self.call("/demo/api/v1/resolve?uri=" + q("hm://other/note/1"), token=alice)[0], 400)
        st, h = self.call("/_hmc/api/resolve?uri=" + q(uri), token=alice)
        self.assertEqual((st, h["app"], h["url"]), (200, "demo", "/demo/" + r["url"]))
        # undo: the shared note is bob's to see, not to remove
        self.assertEqual(self.call("/demo/api/v1/resolve?uri=" + q("hm://demo/note/1"), token=bob, method="DELETE")[0], 403)
        self.assertEqual(self.call("/demo/api/v1/resolve?uri=" + q(uri), token=alice, method="DELETE")[0], 204)
        self.assertEqual(self.call("/demo/api/v1/resolve?uri=" + q(uri), token=alice, method="DELETE")[0], 404)
        st, again = ingest(alice, body)
        self.assertEqual(st, 201)
        self.assertNotEqual(again["from"]["uri"], uri)                                   # ids never come back
        # events: the governor's, oldest first, resumable; the person is refused
        self.assertEqual(self.call("/demo/api/v1/events", token=alice)[0], 403)
        st, ev = self.call("/demo/api/v1/events", token=gov)
        self.assertEqual((st, hmcontract.events_errors(ev, "demo")), (200, []))
        mine = [(e["type"], e["via"]) for e in ev["events"] if e["from"]["uri"] == uri]
        self.assertEqual(mine, [("added", "ingest"), ("removed", "ingest")])
        st, nxt = self.call("/demo/api/v1/events?after=" + ev["cursor"], token=gov)
        self.assertEqual((st, nxt["events"], nxt["cursor"]), (200, [], ev["cursor"]))
        self.assertEqual(self.call("/demo/api/v1/events?after=garbage", token=gov)[0], 400)
        # classify: the governor's; a score per ruleset, the model named; 409 with the purpose off
        req = {"uri": "hm://demo/note/1", "rulesets": [{"id": "art", "prompts": ["paintings"]},
                                                       {"id": "food", "prompts": ["apples"], "examples": ["hm://hmfoto/photo/9"]}]}
        self.assertEqual(self.call("/demo/api/v1/classify", req, alice, "POST")[0], 403)
        st, sc = self.call("/demo/api/v1/classify", req, gov, "POST")
        self.assertEqual((st, hmcontract.classify_errors(sc, ["art", "food"])), (200, []))
        self.assertEqual(self.call("/demo/api/v1/classify", {**req, "uri": "hm://demo/note/999"}, gov, "POST")[0], 404)
        self.assertEqual(self.call("/demo/api/v1/classify", {**req, "rulesets": [{"id": "x"}]}, gov, "POST")[0], 400)
        put = lambda v: self.call("/_hmc/api/registry/demo/settings/config", {"ai_embed": {"value": v, "ref": "ai/embed.image"}}, alice, "PUT")[0]
        self.assertEqual(put({"backend": "none"}), 200)
        self.assertEqual(self.call("/demo/api/v1/classify", req, gov, "POST")[0], 409)
        self.assertEqual(put({"backend": "onnx", "model": "siglip2-vit-b16"}), 200)
        # the rules the schema subset cannot say
        d = {"contract": "2.0", "app": "xy", "version": "1.0.0", "health": "h", "classify": "c", "search": "s"}
        self.assertEqual(len(hmcontract.routing_doc_errors(d)), 2)
        self.assertFalse(hmcontract.routing_doc_errors({**d, "entities": ["n"], "ai": {"purposes": ["embed.image"]}}))
        # 1.62: classify comes with embed.text as well as embed.image, and with neither it is refused
        txt = {**d, "entities": ["n"], "ai": {"purposes": ["embed.text"]}}
        self.assertFalse(hmcontract.routing_doc_errors(txt))
        self.assertFalse(hmcontract.routing_doc_errors({**txt, "ai": {"purposes": ["embed.text", "embed.image"]}}))
        self.assertEqual(len(hmcontract.routing_doc_errors({**txt, "ai": {"purposes": ["ocr"]}})), 1)
        self.assertEqual(len(hmcontract.routing_doc_errors({k: v for k, v in txt.items() if k != "ai"})), 1)
        # 1.63: file is only beside classify
        self.assertEqual(len(hmcontract.routing_doc_errors({**txt, "classify": "c", "file": "f"})), 0)
        nocls = {k: v for k, v in txt.items() if k != "classify"}
        self.assertEqual(len(hmcontract.routing_doc_errors({**nocls, "file": "f"})), 1)
        # 1.62: an events entry may come by mail; anything else unknown still fails
        ev = {"id": "e1", "at": 1, "type": "added", "sha256": None, "person": "a",
              "from": {"app": "xy", "uri": "hm://xy/n/1", "label": "n"}}
        page = lambda via: {"events": [{**ev, "via": via}], "cursor": "e1"}
        self.assertFalse(hmcontract.events_errors(page("mail"), "xy"))
        self.assertTrue(hmcontract.events_errors(page("email"), "xy"))
        # 2.4: kinds comes with classify and file, its answer and items page are checked, and an event's kind is a word
        kd = {**txt, "classify": "c", "file": "f", "kinds": "k"}
        self.assertFalse(hmcontract.routing_doc_errors(kd))
        self.assertEqual(len(hmcontract.routing_doc_errors({k: v for k, v in kd.items() if k != "file"})), 1)
        self.assertEqual(len(hmcontract.routing_doc_errors({**txt, "classify": "c", "kinds": "k"})), 1)
        kinds = {"kinds": [{"kind": "statement", "suggest": ["hmfin"], "route": ["hmfin"]},
                           {"kind": "letter", "suggest": [], "route": []}]}
        self.assertFalse(hmcontract.kinds_errors(kinds))
        self.assertFalse(hmcontract.kinds_errors({"kinds": []}))
        one = lambda **kw: {"kinds": [{"kind": "statement", "suggest": [], "route": [], **kw}]}
        for bad in (one(kind="Statement"), one(kind="1st"), one(kind="x" * 33), one(suggest="hmfin"), one(route=[1]),
                    one(route=["Hm Fin"]), one(suggest=["hmfin", "hmfin"]), {"kinds": kinds["kinds"] * 2},
                    {"kinds": [{"kind": "letter"}]}, {"kinds": {}}, {}):
            self.assertTrue(hmcontract.kinds_errors(bad), bad)
        # 2.8: `people` is a rel path of its own (no classify or file), its list and a Person are checked
        self.assertFalse(hmcontract.routing_doc_errors({**txt, "people": "p"}))
        bound = {"id": "p1", "name": "Anna", "handle": "anna", "state": "bound", "count": 4}
        prop = {"id": "p2", "name": "Boris", "handle": None, "state": "proposed", "count": 0}
        self.assertFalse(hmcontract.people_errors({"label": "documents", "people": [bound, prop, {**prop, "id": "p3", "state": "ignored"}]}))
        self.assertFalse(hmcontract.people_errors({"label": "documents", "people": []}))
        self.assertFalse(hmcontract.person_errors(bound))
        for bad in ({"label": "documents", "people": [bound, bound]}, {"label": "", "people": []}, {"people": []},
                    {"label": "documents", "people": {}}, {"label": "documents", "people": [{**bound, "handle": None}]},
                    {"label": "documents", "people": [{**prop, "handle": "anna"}]}, {"label": "documents", "people": [{**bound, "state": "maybe"}]},
                    {"label": "documents", "people": [{**bound, "count": -1}]}, {"label": "documents", "people": [{**bound, "name": " "}]},
                    {"label": "documents", "people": [{k: v for k, v in bound.items() if k != "count"}]},
                    {"label": "documents", "people": [{**bound, "id": "a b"}]}):
            self.assertTrue(hmcontract.people_errors(bad), bad)
        # 2.5: HMC's POST of each kind rule's state
        rule = {"kind": "statement", "app": "hmfin", "state": "trying"}
        self.assertFalse(hmcontract.kind_states_errors({"rules": [rule, {**rule, "kind": "letter", "state": "live"}]}))
        self.assertFalse(hmcontract.kind_states_errors({"rules": []}))
        for bad in ({"rules": [{**rule, "state": "Live"}]}, {"rules": [{**rule, "app": "Hm Fin"}]}, {"rules": [rule, rule]},
                    {"rules": [{**rule, "kind": "Statement"}]}, {"rules": [{"kind": "statement"}]}, {"rules": {}}, {}):
            self.assertTrue(hmcontract.kind_states_errors(bad), bad)
        # 2.6: the news carrier, hm-news/1
        news = {"schema": "hm-news/1", "topic": "hm://hmnews/topic/42", "kind": "event", "headline": "Fair opens",
                "summary": "Two sentences.", "facts": ["It runs five days."], "where": None, "who": [],
                "published": 1796900000, "language": "en", "machine_written": True,
                "sources": [{"title": "Fair", "url": "https://example.org/a", "feed": "Example"}]}
        self.assertFalse(hmcontract.news_errors(news))
        self.assertFalse(hmcontract.news_errors({k: v for k, v in news.items() if k not in ("kind", "facts", "who", "where")}))
        for bad in ({**news, "schema": "hm-news/2"}, {**news, "topic": "topic/42"}, {**news, "headline": ""},
                    {**news, "summary": "x" * 1201}, {**news, "facts": ["x" * 401]}, {**news, "facts": ["f"] * 7},
                    {**news, "kind": "Event"}, {**news, "published": "now"}, {**news, "machine_written": "yes"},
                    {**news, "sources": []}, {**news, "sources": [{"title": "t", "url": "ftp://x", "feed": "f"}]},
                    {**news, "sources": [{"url": "https://x"}]}, {**news, "language": "english"}, []):
            self.assertTrue(hmcontract.news_errors(bad), bad)
        item = {"from": {"app": "xy", "uri": "hm://xy/n/7", "label": "n"}, "sha256": "a" * 64}
        page = {"items": [item], "next": "7"}
        self.assertFalse(hmcontract.kind_items_errors(page, "xy", 1))
        self.assertFalse(hmcontract.kind_items_errors({"items": [], "next": None}, "xy"))
        for bad in ({**page, "next": "8"}, {**page, "items": [item, item]}, {**page, "items": [{**item, "sha256": "A" * 64}]},
                    {**page, "items": [{**item, "scores": {}}]}, {"items": [item]}):
            self.assertTrue(hmcontract.kind_items_errors(bad, "xy", 2), bad)
        self.assertTrue(hmcontract.kind_items_errors(page, "other", 1))
        self.assertFalse(hmcontract.events_errors({"events": [{**ev, "via": "ui", "kind": "statement"}], "cursor": "e1"}, "xy"))
        for kind in ("Statement", "", 3, None):
            self.assertTrue(hmcontract.events_errors({"events": [{**ev, "via": "ui", "kind": kind}], "cursor": "e1"}, "xy"), kind)
        # 1.26: ingest.into names declared entities, each once
        ok = {**d, "entities": ["n", "t"], "ai": {"purposes": ["embed.image"]}}
        self.assertFalse(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "into": ["t"]}}))
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "into": ["x", "x"]}})), 2)
        # 1.31: into_only needs into, or no upload could reach the app
        self.assertFalse(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "into": ["t"], "into_only": True}}))
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "into_only": True}})), 1)
        # 1.64: scan is one PDF, never beside into_only, its hint one of hints
        scan = {"url": "i", "accepts": ["application/pdf"], "hints": ["bill"], "scan": {"label": "Scan a bill", "hint": "bill"}}
        self.assertFalse(hmcontract.routing_doc_errors({**ok, "ingest": scan}))
        self.assertFalse(hmcontract.routing_doc_errors({**ok, "ingest": {**scan, "accepts": ["application/*"]}}))
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {**scan, "accepts": ["image/*"]}})), 1)
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {**scan, "into": ["t"], "into_only": True}})), 1)
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {**scan, "scan": {"label": "x", "hint": "nope"}}})), 1)
        # 1.48: a label is sent as a hint, so it must be one
        self.assertFalse(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "hints": ["food"], "labels": ["food"]}}))
        self.assertEqual(len(hmcontract.routing_doc_errors({**ok, "ingest": {"url": "i", "accepts": ["a/b"], "labels": ["food"]}})), 1)
        frm = {"app": "demo", "uri": "hm://demo/photo/1", "label": "x"}
        self.assertFalse(hmcontract.ingest_errors({"from": frm, "duplicate": True, "labelled": True}, "demo"))
        self.assertTrue(hmcontract.ingest_errors({"from": frm, "duplicate": True, "labelled": False}, "demo"))

    def test_routing_client(self):
        # spec.md §4 (1.9): HMC's routing client API, as hmobile calls it. Spool then send,
        # send at once, "auto", receipts with the contract's fields only, undo, search.
        import uuid
        alice, bob = self.login("alice"), self.login("bob")
        base = f"http://127.0.0.1:{self.mp}"
        fields = ("id", "parent", "at", "sha256", "filename", "app", "hint", "uri", "label", "via", "result", "detail",
                  "source", "bytes", "recovers")
        def ingest(tok, data, ctype="text/plain", **form):
            b = uuid.uuid4().hex
            parts = [f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="c.txt"\r\n'
                     f"Content-Type: {ctype}\r\n\r\n".encode() + data + b"\r\n"]
            parts += [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in form.items()]
            req = urllib.request.Request(base + "/_hmc/api/ingest", data=b"".join(parts) + f"--{b}--\r\n".encode(),
                                         method="POST", headers={"Authorization": "Bearer " + tok,
                                                                 "Content-Type": f"multipart/form-data; boundary={b}"})
            try: r = urllib.request.urlopen(req); return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
        st, sp = ingest(alice, b"quinces in a bowl")
        self.assertEqual((st, sp["preselected"], [t["app"] for t in sp["targets"]]), (201, [], ["demo"]))
        self.assertEqual(sp["automatic"], [{"app": "demo", "hint": None}])
        st, unsupported = ingest(alice, b"unsupported", "application/x-nothing")
        self.assertEqual((st, unsupported["preselected"], unsupported["automatic"], unsupported["targets"]),
                         (201, [], [], []))
        self.assertEqual(self.call(f"/_hmc/api/ingest/{unsupported['spool']}", token=alice, method="DELETE")[0], 204)
        self.assertEqual(self.call(f"/_hmc/api/ingest/{sp['spool']}/send", {"targets": "auto"}, bob, "POST")[0], 404)
        self.assertEqual(self.call(f"/_hmc/api/ingest/{sp['spool']}/send", {"targets": [{"app": "x"}]}, alice, "POST")[0], 400)
        st, got = self.call(f"/_hmc/api/ingest/{sp['spool']}/send", {"targets": sp["automatic"]}, alice, "POST")
        [rec] = got["receipts"]
        self.assertEqual((st, set(rec), rec["result"], rec["via"]), (200, set(fields), "delivered", "upload"))
        st, got = ingest(alice, b"quinces in a bowl", targets="auto")
        self.assertEqual((st, got["receipts"][0]["result"]), (200, "duplicate"))
        st, got = ingest(alice, b"plain medlars", targets=json.dumps([{"app": "demo", "hint": "note"}]))
        self.assertEqual((st, got["receipts"][0]["hint"]), (200, "note"))
        self.assertEqual(ingest(alice, b"%PDF", "application/pdf", targets="auto")[0], 400)
        st, sp2 = ingest(alice, b"dropped")
        self.assertEqual(self.call(f"/_hmc/api/ingest/{sp2['spool']}", token=alice, method="DELETE")[0], 204)
        self.assertEqual(self.call(f"/_hmc/api/ingest/{sp2['spool']}", token=alice, method="DELETE")[0], 404)
        st, rs = self.call("/_hmc/api/receipts", token=alice)
        self.assertEqual((st, rs["receipts"][-1]["id"] < rs["receipts"][0]["id"]), (200, True))  # newest first
        self.assertEqual(self.call("/_hmc/api/receipts", token=bob)[1], {"receipts": [], "next": None})
        st, found = self.call("/_hmc/api/search?q=quinces", token=alice)
        self.assertEqual((st, found["apps"][0]["status"]), (200, "ok"))
        self.assertIn(rec["uri"], [r["from"]["uri"] for r in found["apps"][0]["rows"]])
        self.assertEqual(self.call("/_hmc/api/search?q=", token=alice)[0], 400)
        self.assertEqual(self.call(f"/_hmc/api/receipts/{rec['id']}/undo", {}, bob, "POST")[0], 404)
        self.assertEqual(self.call(f"/_hmc/api/receipts/{rec['id']}/undo", {}, alice, "POST"), (200, {"result": "undone"}))
        self.assertEqual(self.call(f"/_hmc/api/receipts/{rec['id']}/undo", {}, alice, "POST")[0], 409)
        self.assertEqual(self.call("/_hmc/api/receipts")[0], 401)

    def test_person_api(self):
        # spec.md §4 (1.12): the person API, Part A. alice is an admin, bob is not.
        alice, bob = self.login("alice"), self.login("bob")
        self.assertEqual(self.call("/_hmc/api/account")[0], 401)
        st, acc = self.call("/_hmc/api/account", token=bob)
        self.assertEqual((st, set(acc)), (200, {"handle", "display", "email", "is_admin", "language", "profile", "style"}))
        self.assertEqual(acc["language"], "en")   # the household's, readable by a non-admin (5.35.0)
        self.assertEqual(self.call("/_hmc/api/account", {"email": "bob@example.org"}, bob, "PATCH")[1]["email"],
                         "bob@example.org")
        # 2.34 `style`: the person's own, refused outside the two, and it leaves the email alone
        self.assertEqual(acc["style"], "sketchy")
        self.assertEqual(self.call("/_hmc/api/account", {"style": "oil"}, bob, "PATCH")[0], 400)
        acc = self.call("/_hmc/api/account", {"style": "brushy"}, bob, "PATCH")[1]
        self.assertEqual((acc["style"], acc["email"]), ("brushy", "bob@example.org"))
        self.assertEqual(self.call("/_hmc/api/account", token=alice)[1]["style"], "sketchy")
        # 2.35 push: signed in only, a UUID, and nothing registers before the credential is stored
        mock_push = {"platform": "apns", "token": "ab" * 32, "environment": "production", "name": "Phone"}
        self.assertEqual(self.call("/_hmc/api/push")[0], 401)
        self.assertEqual(self.call("/_hmc/api/push/0f8b3c1e-5a2d-4e7f-9b60-1c2d3e4f5a6b", mock_push, bob, "PUT")[0], 409)
        self.assertEqual(self.call("/_hmc/api/push/x", mock_push, bob, "PUT")[0], 400)
        for path in ("attention", "people", "settings/schema", "settings/config", "people/alice"):
            self.assertEqual(self.call("/_hmc/api/" + path, token=bob)[0], 404, path)   # admin only: 404
        st, att = self.call("/_hmc/api/attention", token=alice)
        self.assertEqual((st, att["summary"]["level"]), (200, "red"))
        red = next(i for i in att["items"] if i["severity"] == "red")
        self.assertEqual(self.call("/_hmc/api/attention/ack", {"key": red["key"]}, alice, "POST")[0], 400)
        st, att = self.call("/_hmc/api/attention/ack", {"key": red["key"], "reason": "known"}, alice, "POST")
        self.assertEqual((st, att["summary"]["level"], att["items"][-1]["ack"]["by"]), (200, "yellow", "alice"))
        st, ppl = self.call("/_hmc/api/people", token=alice)
        self.assertEqual(set(ppl), {"people", "apps", "links"})
        self.assertEqual(set(ppl["people"][0]), {"handle", "display", "email", "is_admin", "disabled", "created",
                                                 "access", "failed", "links"})
        self.assertEqual(self.call("/_hmc/api/people", {"handle": "carol", "display": "Carol",
                                                        "passphrase": "short"}, alice, "POST")[0], 400)
        st, carol = self.call("/_hmc/api/people", {"handle": "carol", "display": "Carol",
                                                   "passphrase": "birch amber river stone"}, alice, "POST")
        self.assertEqual((st, carol["access"]), (201, {"demo": "off"}))
        st, carol = self.call("/_hmc/api/people/carol/access", {"levels": {"demo": "user"}, "links": {"wiki": True}},
                              alice, "PUT")
        self.assertEqual((st, carol["access"]["demo"], carol["links"]), (200, "user", ["wiki"]))
        self.assertEqual(self.call("/_hmc/api/people/carol/access", {"levels": {"demo": "owner"}}, alice, "PUT")[0], 400)
        self.assertEqual(self.call("/_hmc/api/people/alice", {"is_admin": False}, alice, "PATCH")[0], 400)  # last admin
        self.assertEqual(self.call("/_hmc/api/people/nobody", token=alice)[0], 404)
        st, sch = self.call("/_hmc/api/settings/schema", token=alice)
        self.assertEqual((st, hmcontract.settings_errors(sch)), (200, []))
        st, cfg = self.call("/_hmc/api/settings/config", token=alice)
        self.assertEqual(set(cfg["values"]), {d["key"] for d in sch["settings"]})
        self.assertNotIn("value", cfg["values"]["openai_key"])
        before = cfg
        self.assertEqual(self.call("/_hmc/api/settings/config", {"theme": {"value": "dark"}, "nope": {"value": 1}},
                                   alice, "PUT")[0], 400)
        self.assertEqual(self.call("/_hmc/api/settings/config", token=alice)[1], before)   # all or nothing
        st, cfg = self.call("/_hmc/api/settings/config", {"theme": {"value": "dark"}, "openai_key": {"value": "sk-x"}},
                            alice, "PUT")
        self.assertEqual((st, cfg["values"]["theme"]["value"], cfg["values"]["openai_key"]["set"]), (200, "dark", True))
        self.assertNotIn("pushed", cfg)                                   # 2.0: nothing is pushed into an app
        # The passphrase change returns a new pair (carol: the other tests sign in as bob).
        carol_tok = self.call("/_hmc/api/login", {"user": "carol", "passphrase": "birch amber river stone"})[1]
        self.assertEqual(self.call("/_hmc/api/account/passphrase", {"current": "x", "new": "y" * 12},
                                   carol_tok["access_token"], "POST")[0], 400)
        st, out = self.call("/_hmc/api/account/passphrase", {"current": "birch amber river stone",
                                                             "new": "cedar maple stone"}, carol_tok["access_token"], "POST")
        self.assertEqual((st, out["user"]), (200, "carol"))
        self.assertEqual(set(self.call("/_hmc/api/people/carol/passphrase", {"reset": True}, alice, "POST")[1]),
                         {"passphrase"})
        self.assertEqual(self.call("/_hmc/api/people/carol", {"disabled": True}, alice, "PATCH")[1]["disabled"], True)
        self.assertEqual(self.call("/_hmc/api/login", {"user": "carol", "passphrase": "x"})[0], 401)

    def test_registry_and_ops(self):
        # spec.md §4 (1.12 Part B): registry, links, and the ops API for an admin's Bearer.
        alice, bob = self.login("alice"), self.login("bob")
        self.assertEqual(self.call("/_hmc/api/registry", token=bob)[0], 404)
        st, reg = self.call("/_hmc/api/registry", token=alice)
        self.assertEqual((st, set(reg)), (200, {"apps", "managed", "links", "catalogue"}))
        self.assertEqual(set(reg["apps"][0]), {"app", "name", "label", "version", "state", "base_path", "upstream",
                                               "icon", "health", "enrolled"})
        st, d = self.call("/_hmc/api/registry/demo", {"label": "Demo"}, alice, "PATCH")
        self.assertEqual((st, d["label"], set(d) >= {"ops", "backup", "monitoring"}), (200, "Demo", True))
        self.assertEqual(self.call("/_hmc/api/registry/demo/backup", {"enrolled": "yes"}, alice, "PUT")[0], 400)
        self.assertTrue(self.call("/_hmc/api/registry/demo/backup", {"enrolled": True}, alice, "PUT")[1]["backup"]["enrolled"])
        self.assertEqual(self.call("/_hmc/api/registry/demo/unenroll", {"force": True}, alice, "POST")[0], 400)   # 1.21 confirm
        self.assertEqual(self.call("/_hmc/api/registry/demo/unenroll", {"confirm": "demo"}, alice, "POST")[0], 409)
        for gone in ("govern", "admin/schema", "admin/config"):                       # 2.0: removed
            self.assertGreaterEqual(self.call("/_hmc/api/registry/demo/" + gone, token=alice)[0], 400, gone)
        st, link = self.call("/_hmc/api/links", {"id": "photos", "label": "Photos", "url": "https://p.example/"},
                             alice, "POST")
        self.assertEqual((st, link["icon"]), (201, None))
        self.assertEqual(self.call("/_hmc/api/links/photos/icon/site", {}, alice, "POST")[1]["icon"],
                         "/_hmc/links/photos/icon")
        self.assertEqual(self.call("/_hmc/api/links/photos", None, alice, "DELETE")[0], 204)
        # ops: Bearer header only; a cookie is not enough, a non-admin is refused
        self.assertEqual(self.call("/_hmc/api/ops/apps", token=bob)[0], 404)
        req = urllib.request.Request(f"http://127.0.0.1:{self.mp}/_hmc/api/ops/apps",
                                     headers={"Cookie": "hm_access=" + alice})
        with self.assertRaises(urllib.error.HTTPError) as cm: urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 401)
        st, ops = self.call("/_hmc/api/ops/apps", token=alice)
        row = ops["apps"][0]
        self.assertEqual((st, row["tag"], row["tags_available"]), (200, "v0001", ["v0002"]))
        self.assertEqual(self.call("/_hmc/api/ops/apps/demo/update", {"tag": "nope"}, alice, "POST")[0], 400)
        st, started = self.call("/_hmc/api/ops/apps/demo/update", {"tag": "v0002"}, alice, "POST")
        self.assertEqual(st, 202)
        self.assertEqual(self.call("/_hmc/api/ops/apps/demo/restart", {"confirm": "restart"}, alice, "POST")[0], 409)   # busy
        self.assertEqual(self.call("/_hmc/api/ops/apps/demo/restart", {}, alice, "POST")[0], 400)   # 1.45: a person repeats the word
        path = f"/_hmc/api/ops/apps/demo/operations/{started['op']}"
        self.assertEqual(self.call(path, token=alice)[1]["state"], "running")
        op = self.call(path, token=alice)[1]
        self.assertEqual((op["state"], op["who"], bool(op["finished"])), ("ok", "alice", True))
        self.assertEqual(self.call("/_hmc/api/ops/apps", token=alice)[1]["apps"][0]["tag"], "v0002")

    def test_system_files_audit(self):
        # spec.md §4 (1.12 Part C): System, Files, Audit.
        import uuid
        alice, bob = self.login("alice"), self.login("bob")
        self.assertRegex(self.call("/_hmc/api/apps", token=bob)[1]["contract"], r"^2\.\d+$")
        for path in ("system", "files", "audit/events", "audit"):
            self.assertEqual(self.call("/_hmc/api/" + path, token=bob)[0], 404, path)
        st, sysd = self.call("/_hmc/api/system", token=alice)
        self.assertEqual(set(sysd), {"version", "backup", "monitoring", "offsite", "house", "attention", "api_tokens",
                                     "scopes", "recovery", "pages"})
        self.assertEqual(self.call("/_hmc/api/system/update", {"tag": "v0001"}, alice, "POST")[0], 400)
        self.assertEqual(self.call("/_hmc/api/system/update", {"tag": sysd["version"]["newer"][0]}, alice, "POST")[0], 202)
        st, t = self.call("/_hmc/api/api-tokens", {"name": "grafana", "scopes": ["audit.read"]}, alice, "POST")
        self.assertEqual((st, t["token"][:4]), (201, "hmc_"))
        self.assertEqual(self.call(f"/_hmc/api/api-tokens/{t['id']}/scopes", {"scopes": ["nope"]}, alice, "PUT")[0], 400)
        self.assertEqual(self.call(f"/_hmc/api/api-tokens/{t['id']}", None, alice, "DELETE")[1]["revoked"] is not None, True)
        self.assertEqual(self.call(f"/_hmc/api/api-tokens/{t['id']}/scopes", {"scopes": ["apps.read"]}, alice, "PUT")[0], 404)
        root = self.call("/_hmc/api/files", token=alice)[1]["roots"][0]["name"]
        st, lst = self.call(f"/_hmc/api/files/{root}?path=demo", token=alice)
        self.assertEqual((st, [e["name"] for e in lst["entries"]]), (200, ["notes.txt"]))
        r = urllib.request.urlopen(urllib.request.Request(
            f"http://127.0.0.1:{self.mp}/_hmc/api/files/{root}/download?path=demo/notes.txt",
            headers={"Authorization": "Bearer " + alice}))
        self.assertEqual((r.read(), r.headers["Content-Type"]), (b"hello", "application/octet-stream"))
        bnd = uuid.uuid4().hex
        body = (f'--{bnd}\r\nContent-Disposition: form-data; name="path"\r\n\r\ndemo\r\n'
                f'--{bnd}\r\nContent-Disposition: form-data; name="file"; filename="a.txt"\r\n\r\nA\r\n'
                f'--{bnd}\r\nContent-Disposition: form-data; name="file"; filename="b.txt"\r\n\r\nB\r\n--{bnd}--\r\n')
        r = urllib.request.urlopen(urllib.request.Request(
            f"http://127.0.0.1:{self.mp}/_hmc/api/files/{root}/upload", data=body.encode(), method="POST",
            headers={"Authorization": "Bearer " + alice, "Content-Type": f"multipart/form-data; boundary={bnd}"}))
        self.assertEqual([e["name"] for e in json.loads(r.read())["entries"]], ["notes.txt", "a.txt", "b.txt"])
        st, lst = self.call(f"/_hmc/api/files/{root}/act", {"action": "mkdir", "path": "demo", "name": "new"}, alice, "POST")
        self.assertIn("new", [e["name"] for e in lst["entries"]])
        st, page = self.call("/_hmc/api/audit/events?limit=100", token=alice)
        self.assertEqual((st, len(page["events"]), page["events"][0]["id"] > page["events"][1]["id"]), (200, 100, True))
        st, page2 = self.call(f"/_hmc/api/audit/events?limit=100&before={page['next']}&action=setting", token=alice)
        self.assertTrue(all(e["action"] == "setting-set" and e["id"] < page["next"] for e in page2["events"]))
        self.assertEqual(self.call("/_hmc/api/audit/events?limit=501", token=alice)[0], 400)

    def test_upload_index(self):
        # spec.md §4 (1.11): source on ingest, ingest/sources paged, claim, receipts paged.
        import hashlib, uuid
        alice, bob = self.login("alice"), self.login("bob")
        base = f"http://127.0.0.1:{self.mp}"
        def ingest(tok, data, **form):
            b = uuid.uuid4().hex
            parts = [f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="p.txt"\r\n'
                     f"Content-Type: text/plain\r\n\r\n".encode() + data + b"\r\n"]
            parts += [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in form.items()]
            req = urllib.request.Request(base + "/_hmc/api/ingest", data=b"".join(parts) + f"--{b}--\r\n".encode(),
                                         method="POST", headers={"Authorization": "Bearer " + tok,
                                                                 "Content-Type": f"multipart/form-data; boundary={b}"})
            try: r = urllib.request.urlopen(req); return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
        self.assertRegex(self.call("/_hmc/api/apps", token=alice)[1]["contract"], r"^2\.\d+$")
        tag = uuid.uuid4().hex[:8]
        sent = []
        for i in range(5):
            data = f"index {tag} {i}".encode()
            st, got = ingest(alice, data, targets="auto", source=f"ios-cloud:{tag}-{i}")
            self.assertEqual((st, got["receipts"][0]["source"], got["receipts"][0]["bytes"]), (200, f"ios-cloud:{tag}-{i}", len(data)))
            sent.append((hashlib.sha256(data).hexdigest(), got["receipts"][0]["id"]))
        self.assertEqual(ingest(alice, b"x", targets="auto", source="a" * 257)[0], 400)
        self.assertEqual(ingest(alice, b"x", targets="auto", source="bad\x01")[0], 400)
        # every live row, paged in a fixed order
        st, page = self.call(f"/_hmc/api/ingest/sources?prefix=ios-cloud:{tag}&limit=2", token=alice)
        self.assertEqual((st, len(page["sources"]), set(page["sources"][0])),
                         (200, 2, {"sha256", "bytes", "source", "result", "changed"}))
        rows, nxt = page["sources"], page["next"]
        while nxt:
            st, page = self.call(f"/_hmc/api/ingest/sources?prefix=ios-cloud:{tag}&limit=2&after={nxt}", token=alice)
            rows += page["sources"]; nxt = page["next"]
        self.assertEqual(sorted(r["sha256"] for r in rows), sorted(s for s, _ in sent))
        self.assertTrue(all(r["result"] == "live" and r["changed"].endswith("Z") for r in rows))
        self.assertEqual(self.call(f"/_hmc/api/ingest/sources?prefix=ios-cloud:{tag}", token=bob)[1]["sources"], [])
        for bad in ("limit=0", "limit=5001", "since=yesterday", "after=zz"):
            self.assertEqual(self.call(f"/_hmc/api/ingest/sources?{bad}", token=alice)[0], 400, bad)
        self.assertEqual(self.call("/_hmc/api/ingest/sources")[0], 401)
        # undo drops it from the live list; `since` reports it as undone
        self.assertEqual(self.call(f"/_hmc/api/receipts/{sent[0][1]}/undo", {}, alice, "POST")[0], 200)
        live = self.call(f"/_hmc/api/ingest/sources?prefix=ios-cloud:{tag}", token=alice)[1]["sources"]
        self.assertNotIn(sent[0][0], [r["sha256"] for r in live])
        since = self.call(f"/_hmc/api/ingest/sources?prefix=ios-cloud:{tag}&since=2000-01-01T00:00:00Z", token=alice)[1]
        self.assertIn((sent[0][0], "undone"), [(r["sha256"], r["result"]) for r in since["sources"]])
        # an upload made without a source is claimed by content; the rest is unknown
        data = f"older {tag}".encode()
        self.assertEqual(ingest(alice, data, targets="auto")[0], 200)
        sha, other = hashlib.sha256(data).hexdigest(), hashlib.sha256(b"never sent " + tag.encode()).hexdigest()
        st, got = self.call("/_hmc/api/ingest/claim", {"items": [{"sha256": sha, "source": f"android-media:{tag}"},
                                                               {"sha256": other, "source": f"android-media:{tag}x"}]}, alice, "POST")
        self.assertEqual((st, got), (200, {"claimed": [sha], "unknown": [other]}))
        self.assertEqual(self.call("/_hmc/api/ingest/claim", {"items": [{"sha256": sha, "source": "x"}]}, bob, "POST")[1],
                         {"claimed": [], "unknown": [sha]})
        rows = self.call(f"/_hmc/api/ingest/sources?prefix=android-media:{tag}", token=alice)[1]["sources"]
        self.assertEqual([(r["sha256"], r["source"]) for r in rows], [(sha, f"android-media:{tag}")])
        for body in ({"items": [{"sha256": "A" * 64, "source": "x"}]}, {"items": [{"sha256": sha}]},
                     {"items": [{"sha256": sha, "source": "x"}] * 501}, {}):
            self.assertEqual(self.call("/_hmc/api/ingest/claim", body, alice, "POST")[0], 400)
        # receipts page with before / next
        st, p1 = self.call("/_hmc/api/receipts?limit=2", token=alice)
        st, p2 = self.call(f"/_hmc/api/receipts?limit=2&before={p1['next']}", token=alice)
        self.assertEqual((len(p1["receipts"]), p2["receipts"][0]["id"] < p1["receipts"][-1]["id"]), (2, True))
        self.assertEqual(self.call("/_hmc/api/receipts?limit=1001", token=alice)[0], 400)

    def test_routing_vectors(self):
        vec = json.loads((KIT / "contract" / "vectors.json").read_text())
        for c in vec["payloads"]:
            with self.subTest(c["name"]):
                errs = hmcontract.PAYLOADS[c["route"]](c["body"])
                self.assertEqual("valid" if not errs else "invalid", c["expect"], errs)

    def test_vectors(self):
        vec = json.loads((KIT / "contract" / "vectors.json").read_text())
        keys = {k["kid"]: hmtoken.unb64u(k["x"]) for k in vec["jwks"]["keys"]}
        for c in vec["cases"]:
            with self.subTest(c["name"]):
                try:
                    hmtoken.check(c["token"], keys, vec["iss"], vec["aud"], now=vec["now"]); got = "valid"
                except ValueError as e: got = str(e)
                self.assertEqual(got, c["expect"])

    def test_settings_cascade_and_action(self):
        # 1.34: HMC's Location, picked top down, with the price's Ask AI button.
        e = hmcontract.settings_errors
        rows = [{"key": "country", "layer": "instance", "type": "enum", "label": "Country",
                 "choices": ["", "DE"], "choices_labels": {"DE": "Germany"}},
                {"key": "city", "layer": "instance", "type": "string", "label": "City", "depends_on": "country",
                 "choices_url": "/api/geo/cities?country={country}"},
                {"key": "price", "layer": "instance", "type": "string", "label": "Price",
                 "action": {"label": "Ask AI", "url": "/api/price/ask", "sends": ["country", "city"]}}]
        doc = lambda rs: {"schema": "hm-settings/1", "settings": rs}
        self.assertEqual(e(doc(rows)), [])
        c, ci, p = rows
        self.assertTrue(e(doc([{**c, "choices_labels": {"FR": "France"}}, ci, p])))     # label off the list
        self.assertTrue(e(doc([{**c, "type": "string", "choices": None}, ci, p])))       # labels on a string
        self.assertTrue(e(doc([c, {**ci, "depends_on": "nowhere"}, p])))
        self.assertTrue(e(doc([c, {**ci, "depends_on": "city"}, p])))                     # on itself
        self.assertTrue(e(doc([c, {**ci, "choices_url": "/x?c={zip}"}, p])))
        self.assertTrue(e(doc([c, {**ci, "choices_url": "https://elsewhere/x"}, p])))     # same origin only
        self.assertTrue(e(doc([c, ci, {**p, "action": {**p["action"], "sends": ["address"]}}])))
        self.assertTrue(e(doc([c, ci, {**p, "layer": "deploy"}])))
        self.assertTrue(e(doc([c, ci, {**p, "action": {"label": "x"}}])))                # no url

    def test_a_location_region_and_the_removed_plugins_place(self):
        # spec.md §6 (2.28): region is the country's ISO 3166-2 subdivision; a settings item is never a plugin.
        home = {"precision": "city", "lat": 48.137, "lon": 11.575, "radius_m": 8000, "country": "DE", "city": "Munich"}
        self.assertEqual(hmcontract.location_errors(home | {"region": "DE-BY"}, "v"), [])
        for bad in ("BY", "AT-9", "de-by", 9):
            self.assertTrue(hmcontract.location_errors(home | {"region": bad}, "v"), bad)
        place = json.loads((KIT / "contract" / "hm-settings.schema.json").read_text())["$defs"]["setting"]["properties"]["place"]
        self.assertEqual(place["enum"], ["app"])

    def test_location_setting(self):
        # 1.35: the household's home, a point and a radius, never the address text.
        e, c = hmcontract.settings_errors, hmcontract.config_errors
        row = {"key": "home", "layer": "instance", "type": "location", "ref": "hm/location", "label": "Home"}
        doc = lambda rs: {"schema": "hm-settings/1", "settings": rs}
        self.assertEqual(e(doc([row])), [])
        self.assertTrue(e(doc([{**row, "ref": "hm/timezone"}])))
        self.assertTrue(e(doc([{**row, "type": "string"}])))                      # ref without the type
        self.assertTrue(e(doc([{**row, "default": {"precision": "none"}}])))
        val = {"precision": "city", "lat": 48.137, "lon": 11.575, "radius_m": 8000,
               "country": "DE", "city": "Munich", "timezone": "Europe/Berlin"}
        ok = lambda v: c({"values": {"home": {"value": v, "owner": "hmc", "ref": "hm/location"}}}, doc([row]))
        self.assertEqual(ok(val), [])
        self.assertEqual(ok({"precision": "none"}), [])
        self.assertEqual(ok(None), [])                                             # not set yet
        self.assertTrue(ok({**val, "address": "Hauptstr. 1"}))                    # never the text
        self.assertTrue(ok({**val, "lat": 91}))
        self.assertTrue(ok({**val, "precision": "street"}))
        self.assertTrue(ok({"precision": "none", "lat": 1}))

    def test_costs_setting(self):
        # 1.42: what one job costs per model, from HMC's catalogue; unknown is null with a why.
        e, c = hmcontract.settings_errors, hmcontract.config_errors
        row = {"key": "ai_costs", "layer": "instance", "type": "costs", "ref": "ai/costs", "label": "Costs"}
        doc = lambda rs: {"schema": "hm-settings/1", "settings": rs}
        self.assertEqual(e(doc([row])), [])
        self.assertTrue(e(doc([{**row, "ref": "ai/text.ask"}])))
        self.assertTrue(e(doc([{**row, "type": "string"}])))
        self.assertTrue(e(doc([{**row, "default": {}}])))
        val = {"as_of": "2026-11-11", "currency": "EUR", "kwh_price": 0.32, "models": {
            "openai/gpt-4.1-mini": {"text.ask": {"cloud": True, "currency": "USD", "per_job": 0.0011}},
            "ollama/qwen3:14b": {"text.ask": {"cloud": False, "currency": "EUR", "per_job": 0.0004,
                                              "kwh_per_job": 0.0013, "s_per_job": 23.0}},
            "ollama/vlm": {"vision.describe": {"cloud": False, "per_job": None, "why": "not measured"}}}}
        ok = lambda v: c({"values": {"ai_costs": {"value": v, "owner": "hmc", "ref": "ai/costs"}}}, doc([row]))
        self.assertEqual(ok(val), [])
        self.assertEqual(ok(None), [])                                             # not set yet
        bad = lambda path, v: ok({**val, "models": {**val["models"], "x/y": {path: v}}})
        self.assertTrue(bad("text.ask", {"cloud": False, "per_job": None}))         # unknown without why
        self.assertTrue(bad("text.ask", {"cloud": True, "per_job": 0.1}))           # money without currency
        self.assertTrue(bad("text.ask", {"cloud": True, "currency": "EUR", "per_job": -1}))
        self.assertTrue(bad("summarise", {"cloud": True, "currency": "EUR", "per_job": 1}))
        self.assertTrue(ok({**val, "currency": "euro"}))
        self.assertTrue(ok({**val, "tokens": 1}))

if __name__ == "__main__": unittest.main()
