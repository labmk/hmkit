"""Task tokens and the relay (contract 1.37, spec.md §4): the mock's reference behaviour, over HTTP.
Stdlib only:

    python3 -m unittest discover -s tests
"""
import json, subprocess, sys, unittest, urllib.error, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent

def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class Relay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.proc = subprocess.Popen([sys.executable, str(KIT / "tools" / "mock-hmc"), "--port", str(cls.port),
                                     "--test-control", "--task-app", "crunch"],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.proc.stdout.readline()
        cls.alice = cls.req("POST", "/_hmc/api/login", body={"user": "alice", "passphrase": "alice-pass"})[1]["access_token"]
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(); cls.proc.stdout.close()

    @classmethod
    def req(cls, method, path, tok=None, body=None, ctype="application/json", headers=None):
        h = {"Content-Type": ctype, **(headers or {})}
        if tok: h["Authorization"] = "Bearer " + tok
        data = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
        try:
            r = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{cls.port}{path}", data=data, method=method, headers=h))
            st, raw, hd = r.status, r.read(), r.headers
        except urllib.error.HTTPError as e: st, raw, hd = e.code, e.read(), e.headers
        try: return st, json.loads(raw) if raw else None, hd
        except ValueError: return st, raw, hd

    def task(self, **kw):
        b = {"app": "crunch", "sources": ["demo"], "window": 3600, "label": "March album"} | kw
        return self.req("POST", "/_hmc/api/task-tokens", self.alice, b)

    def test_issue_list_revoke(self):
        st, t, _ = self.task()
        self.assertEqual(st, 201)
        self.assertTrue(t["token"].startswith("hmt_") and len(t["token"]) == 47)
        self.assertEqual((t["app"], t["sources"], t["label"]), ("crunch", ["demo"], "March album"))
        st, b, _ = self.req("GET", "/_hmc/api/task-tokens", self.alice)
        mine = [x for x in b["tasks"] if x["id"] == t["id"]]
        self.assertEqual(len(mine), 1); self.assertNotIn("token", mine[0])
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/sync", t["token"])[0], 200)
        self.assertEqual(self.req("DELETE", f"/_hmc/api/task-tokens/{t['id']}", self.alice)[0], 204)
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/sync", t["token"])[0], 401)
        self.assertEqual(self.req("DELETE", f"/_hmc/api/task-tokens/{t['id']}x", self.alice)[0], 404)

    def test_issue_refusals(self):
        self.assertEqual(self.req("POST", "/_hmc/api/task-tokens", None, {})[0], 401)
        for kw in ({"app": "demo"}, {"app": "nope"}, {"sources": []}, {"sources": ["crunch"]}, {"sources": ["other"]},
                   {"sources": ["demo", "demo"]}, {"window": 59}, {"window": 604801}, {"window": True}, {"window": "60"},
                   {"label": ""}, {"label": "x" * 201}):
            self.assertEqual(self.task(**kw)[0], 400, kw)

    def test_the_bulk_read_is_sync_as_the_person(self):
        t = self.task()[1]["token"]
        st, walk, _ = self.req("GET", "/_hmc/api/relay/demo/api/v1/sync?limit=500", t)
        self.assertEqual(st, 200)
        mine = self.req("GET", "/demo/api/v1/sync?limit=500", self.alice)[1]
        self.assertEqual([c["uri"] for c in walk["changes"]], [c["uri"] for c in mine["changes"]])
        res = next(r for c in walk["changes"] if c.get("resources") for r in c["resources"])
        st, raw, hd = self.req("GET", "/_hmc/api/relay/demo/" + res["path"], t)
        self.assertEqual((st, hd["Content-Type"].split(";")[0]), (200, res["mime"]))

    def test_a_person_token_is_not_a_task_token(self):
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/sync", self.alice)[0], 401)
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/sync")[0], 401)
        t = self.task()[1]["token"]
        self.assertEqual(self.req("GET", "/demo/api/v1/sync", t)[0], 401)   # an app refuses it

    def test_scope(self):
        t = self.task()[1]["token"]
        self.assertEqual(self.req("GET", "/_hmc/api/relay/other/x", t)[0], 404)
        for path in ("api/v1/admin/reset", "api/v1/admin/backup/x", "api/v1/events", "api/v1/classify"):
            self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/" + path, t)[0], 403, path)
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/../v1/sync", t)[0], 400)
        # a write only where the views declare it
        self.assertEqual(self.req("POST", "/_hmc/api/relay/demo/api/v1/photos/1/burn", t, {})[0], 403)
        self.assertEqual(self.req("DELETE", "/_hmc/api/relay/demo/api/v1/sync", t)[0], 403)

    def test_actions_and_filing_with_one_token(self):
        t = self.task()[1]["token"]
        walk = self.req("GET", "/_hmc/api/relay/demo/api/v1/sync?limit=500", t)[1]
        pid = next(c["uri"].rsplit("/", 1)[1] for c in walk["changes"] if "/photo/" in c["uri"] and not c.get("deleted"))
        st, b, _ = self.req("POST", "/_hmc/api/relay/demo/api/v1/photos/date", t, {"ids": [pid], "taken": "2026-03"})
        self.assertEqual((st, b["items"][0]["taken"]), (200, "2026-03"))
        st, b, _ = self.req("POST", "/_hmc/api/relay/demo/api/v1/notes/1/suggest", t, {})   # a prepare
        self.assertNotEqual(st, 403)
        st, page, _ = self.req("GET", "/_hmc/api/relay/demo/api/v1/photos", t)   # a views list, for a source without sync
        self.assertEqual(st, 200); self.assertIn("items", page)
        st, album, _ = self.req("POST", "/_hmc/api/relay/demo/api/v1/albums", t, {"title": "March"})   # a choice create
        self.assertEqual((st, album["title"]), (201, "March"))
        self.assertEqual(self.req("POST", "/_hmc/api/relay/demo/api/v1/photos/date", t, {"ids": ["nope"], "taken": "2026"})[0], 404)
        b = "t-relay"
        body = (f'--{b}\r\nContent-Disposition: form-data; name="targets"\r\n\r\n[{{"app": "demo"}}]\r\n'
                f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="r.txt"\r\nContent-Type: text/plain\r\n\r\n'
                f'report\r\n--{b}--\r\n').encode()
        st, r, _ = self.req("POST", "/_hmc/api/relay/ingest", t, body, "multipart/form-data; boundary=" + b)
        self.assertEqual((st, r["receipts"][0]["result"]), (200, "delivered"))
        auto = body.replace(b'[{"app": "demo"}]', b'"auto"')
        self.assertEqual(self.req("POST", "/_hmc/api/relay/ingest", t, auto, "multipart/form-data; boundary=" + b)[0], 400)

    def test_past_the_window_is_401(self):
        t = self.task()[1]["token"]
        self.assertEqual(self.req("POST", "/_mock/control", None, {"expire_task_tokens": True})[0], 204)
        self.assertEqual(self.req("GET", "/_hmc/api/relay/demo/api/v1/sync", t)[0], 401)
        self.assertNotIn(t, json.dumps(self.req("GET", "/_hmc/api/task-tokens", self.alice)[1]))
        self.assertEqual(self.task()[0], 201)   # a new one, the person present: Continue

    def test_profile(self):
        """2.3 (spec §4 Profile): set in account by the person, read and set by the task's app."""
        st, acc, _ = self.req("PATCH", "/_hmc/api/account", self.alice, {"profile": {"birth_date": "1980-05-17", "tax_class": "III"}})
        self.assertEqual((st, acc["profile"]["birth_date"], acc["profile"]["retirement_age"]), (200, "1980-05-17", None))
        for bad in ({"birth_date": "1980"}, {"birth_date": "2999-01-01"}, {"retirement_age": 49}, {"retirement_age": 67.5},
                    {"pension_estimate": -1}, {"tax_class": "VII"}, {"full_name": ""}, {"shoe_size": 42}):
            self.assertEqual(self.req("PATCH", "/_hmc/api/account", self.alice, {"profile": bad})[0], 400, bad)
        t = self.task()[1]["token"]
        self.assertEqual(self.req("GET", "/_hmc/api/task/profile", self.alice)[0], 401)   # never the person's token
        st, prof, _ = self.req("GET", "/_hmc/api/task/profile", t)
        self.assertEqual((st, prof["tax_class"], prof["full_name"]), (200, "III", None))
        st, prof, _ = self.req("PATCH", "/_hmc/api/task/profile", t, {"retirement_age": 67, "pension_estimate": 1850.456})
        self.assertEqual((st, prof["retirement_age"], prof["pension_estimate"]), (200, 67, 1850.46))
        self.assertEqual(self.req("PATCH", "/_hmc/api/task/profile", t, {"retirement_age": 67, "tax_class": "X"})[0], 400)
        self.assertEqual(self.req("GET", "/_hmc/api/account", self.alice)[1]["profile"]["retirement_age"], 67)
        st, prof, _ = self.req("PATCH", "/_hmc/api/account", self.alice, {"profile": {"retirement_age": None}})
        self.assertIsNone(prof["profile"]["retirement_age"])

if __name__ == "__main__": unittest.main()
