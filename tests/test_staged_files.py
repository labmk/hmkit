"""Staged files and the choice filter's `of` (contract 1.33, spec.md §16 and §13): the validation
rules the schema subset cannot say, and the mock's behaviour that the SDK cases and contract-check
rely on. Stdlib only:

    python3 -m unittest discover -s tests
"""
import copy, hashlib, importlib.machinery, importlib.util, json, subprocess, sys, unittest, urllib.error, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "tools"))
import hmcontract

U1, U2, U3 = (f"0b000000-0000-4000-8000-00000000000{n}" for n in (1, 2, 3))

def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def multipart(data, name="note.txt", mime="text/plain", sha=None):
    b = "t-stage-boundary"
    body = (f'--{b}\r\nContent-Disposition: form-data; name="sha256"\r\n\r\n{sha or hashlib.sha256(data).hexdigest()}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n').encode() \
           + data + f"\r\n--{b}--\r\n".encode()
    return "multipart/form-data; boundary=" + b, body

class Validation(unittest.TestCase):
    """Views and document rules; mock's own documents are the starting point."""
    @classmethod
    def setUpClass(cls):
        loader = importlib.machinery.SourceFileLoader("mockhmc", str(KIT / "tools" / "mock-hmc"))   # no .py: load by path
        spec = importlib.util.spec_from_loader("mockhmc", loader)
        cls.mock = importlib.util.module_from_spec(spec); loader.exec_module(cls.mock)
    def docs(self):
        return copy.deepcopy(self.mock.DEMO_CONTRACT), copy.deepcopy(self.mock.DEMO_VIEWS)
    def attach(self, views):
        return next(a for a in views["entities"][0]["actions"] if a["id"] == "attach")

    def test_demo_is_valid_together(self):
        doc, views = self.docs()
        self.assertEqual(hmcontract.validate(doc), [])
        self.assertEqual(hmcontract.views_errors(views, doc), [])
        self.assertEqual(hmcontract.views_errors(views), [])   # without the document: accepted, checked in the combined path

    def test_stage_is_a_relative_path(self):
        doc, _ = self.docs()
        self.assertEqual(hmcontract.validate(doc), [])
        for bad in ("/abs", "../up", "https://x/y", 3):
            doc["sync"]["stage"] = bad
            self.assertTrue(hmcontract.validate(doc), bad)

    def test_file_input_keys_only_on_a_file_input(self):
        doc, views = self.docs()
        form = self.attach(views)["form"]
        form[0]["accepts"] = ["application/pdf", "image/*", "text/plain"]
        self.assertEqual(hmcontract.views_errors(views, doc), [])
        for key, val in (("accepts", ["pdf"]), ("accepts", ["Image/*"]), ("accepts", ["image/**"]), ("accepts", "image/*"),
                         ("max_bytes", 0), ("max_bytes", -1), ("max_bytes", "9"), ("many", "yes")):
            d, v = self.docs()
            self.attach(v)["form"][0][key] = val
            self.assertTrue(hmcontract.views_errors(v, d), (key, val))
        for t in ("string", "int", "bool", "date"):   # the keys belong to a file input only
            d, v = self.docs()
            f = self.attach(v)["form"]
            f.append({"key": "extra", "type": t, "label": "Extra", "many": True})
            self.assertTrue(any("only a file input" in m for m in hmcontract.views_errors(v, d)), t)
        d, v = self.docs()
        self.attach(v)["form"].append({"key": "n", "type": "int", "label": "N", "max_bytes": 5})
        self.assertTrue(any("max_bytes" in m for m in hmcontract.views_errors(v, d)))

    def test_file_input_needs_sync_stage(self):
        doc, views = self.docs()
        del doc["sync"]["stage"]
        errs = hmcontract.views_errors(views, doc)
        self.assertTrue(any("sync.stage" in m for m in errs), errs)
        del doc["sync"]
        self.assertTrue(any("sync.stage" in m for m in hmcontract.views_errors(views, doc)))
        self.assertEqual(hmcontract.views_errors(views), [])   # no document at hand: nothing to compare

    def test_choice_filter_of(self):
        doc, views = self.docs()
        photo = next(e for e in views["entities"] if e["kind"] == "photo")
        album = next(f for f in photo["list"]["filters"] if f["key"] == "album")
        self.assertEqual(album["of"], "album")
        member = next(f for f in photo["fields"] if f["key"] == "album")
        album["of"] = "photo"          # a carried kind is enough, the membership field naming it too (1.54)
        self.assertTrue(any("membership" in m for m in hmcontract.views_errors(views, doc)))
        member["of"] = "photo"
        self.assertEqual(hmcontract.views_errors(views, doc), [])
        member["many"] = False         # one choice per item is not a membership list
        self.assertTrue(any("membership" in m for m in hmcontract.views_errors(views, doc)))
        member["many"] = True
        album["of"] = member["of"] = "nope"   # not one of sync.kinds
        self.assertTrue(any("sync.kinds" in m for m in hmcontract.views_errors(views, doc)))
        self.assertEqual(hmcontract.views_errors(views), [])   # unknown document: accepted
        doc["sync"]["kinds"].remove("album"); doc["entities"].remove("album")
        album["of"] = member["of"] = "album"
        self.assertTrue(any("sync.kinds" in m for m in hmcontract.views_errors(views, doc)))
        d, v = self.docs()             # `of` on a field filter (no path) is refused
        photo = next(e for e in v["entities"] if e["kind"] == "photo")
        fav = next(f for f in photo["list"]["filters"] if f["key"] == "favorite")
        fav["of"] = "album"
        self.assertTrue(any("only a choice filter" in m for m in hmcontract.views_errors(v, d)))

    def test_stage_object(self):
        ok = {"id": U1, "sha256": "0" * 64, "bytes": 3, "mime": "text/plain", "name": "a.txt",
              "expires": "2026-11-11T10:00:00Z", "attached": None}
        self.assertEqual(hmcontract.stage_errors(ok), [])
        self.assertEqual(hmcontract.stage_errors({**ok, "attached": "hm://demo/note/1"}), [])
        for key, bad in (("id", "x"), ("sha256", "AB"), ("bytes", -1), ("mime", "text"), ("name", ""),
                         ("expires", "tomorrow"), ("attached", "note/1")):
            self.assertTrue(hmcontract.stage_errors({**ok, key: bad}), key)
        self.assertTrue(hmcontract.stage_errors({k: v for k, v in ok.items() if k != "name"}))

class Mock(unittest.TestCase):
    """The demo's staged files, over HTTP, as two people."""
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.proc = subprocess.Popen([sys.executable, str(KIT / "tools" / "mock-hmc"), "--port", str(cls.port), "--test-control"],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.proc.stdout.readline()
        cls.alice, cls.bob = cls.login("alice"), cls.login("bob")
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
    @classmethod
    def login(cls, u):
        return cls.req("POST", "/_hmc/api/login", body={"user": u, "passphrase": u + "-pass"})[1]["access_token"]

    def put(self, tok, uid, data, **kw):
        ct, body = multipart(data, **kw)
        return self.req("PUT", f"/demo/api/v1/stage/{uid}", tok, body, ct)
    def stage(self, tok, uid): return self.req("GET", f"/demo/api/v1/stage/{uid}", tok)
    def attach(self, tok, ids, key=None, note="1"):
        return self.req("POST", f"/demo/api/v1/notes/{note}/attach", tok, {"files": ids}, headers={"Idempotency-Key": key} if key else None)

    def test_declared_and_listed(self):
        doc = self.req("GET", "/demo/.well-known/hm-app.json")[1]
        self.assertEqual(doc["sync"]["stage"], "api/v1/stage")
        self.assertEqual(hmcontract.validate(doc), [])

    def test_put_get_delete(self):
        data = b"first bytes\n"
        self.assertEqual(self.put(None, U1, data)[0], 401)
        st, a, _ = self.put(self.alice, U1, data)
        self.assertEqual((st, hmcontract.stage_errors(a), a["attached"], a["bytes"], a["sha256"]),
                         (201, [], None, len(data), hashlib.sha256(data).hexdigest()))
        st, b, _ = self.put(self.alice, U1, data)
        self.assertEqual((st, {k: v for k, v in b.items() if k != "expires"}), (200, {k: v for k, v in a.items() if k != "expires"}))
        st, b, _ = self.put(self.alice, U1, b"other bytes\n")
        self.assertEqual((st, b["stage"]["sha256"]), (409, a["sha256"]))
        self.assertEqual(self.stage(self.alice, U1)[0], 200)
        self.assertEqual(self.req("DELETE", f"/demo/api/v1/stage/{U1}", self.alice)[0], 204)
        self.assertEqual(self.stage(self.alice, U1)[0], 404)
        self.assertEqual(self.req("DELETE", f"/demo/api/v1/stage/{U1}", self.alice)[0], 204)   # already gone

    def test_put_refusals(self):
        self.assertEqual(self.put(self.alice, "not-a-uuid", b"x")[0], 400)
        self.assertEqual(self.put(self.alice, U3, b"x", sha="0" * 64)[0], 400)
        ct, body = multipart(b"x"); body = body.replace(b'name="file"', b'name="other"')
        self.assertEqual(self.req("PUT", f"/demo/api/v1/stage/{U3}", self.alice, body, ct)[0], 400)
        self.assertEqual(self.req("PUT", f"/demo/api/v1/stage/{U3}", self.alice, {"file": "x"})[0], 415)
        self.assertEqual(self.put(self.alice, U3, b"x" * (1048576 + 1))[0], 413)
        self.assertEqual(self.stage(self.alice, U3)[0], 404)   # nothing was kept

    def test_stage_is_the_persons(self):
        self.assertEqual(self.put(self.bob, U2, b"bob's\n")[0], 201)
        self.assertEqual(self.stage(self.alice, U2)[0], 404)
        self.assertEqual(self.attach(self.alice, [U2])[0], 400)
        self.assertEqual(self.put(self.alice, U2, b"alice's\n")[0], 201)       # the same UUID, her own stage
        self.assertEqual(self.stage(self.bob, U2)[1]["name"], "note.txt")
        self.assertEqual(self.stage(self.bob, U2)[1]["sha256"], hashlib.sha256(b"bob's\n").hexdigest())

    def test_attach_is_all_or_none_and_replays(self):
        ids = ["0c000000-0000-4000-8000-00000000000%d" % n for n in range(1, 6)]
        self.put(self.alice, ids[0], b"one\n"); self.put(self.alice, ids[1], b"two\n")
        self.put(self.alice, ids[2], b"three\n", mime="application/zip")
        self.req("POST", "/_mock/control", None, {"expire_stages": True})
        self.put(self.alice, ids[3], b"four\n")
        for refused, want in (([ids[0], ids[3]], 410), ([ids[3], "0c000000-0000-4000-8000-0000000000ff"], 400),
                              ([ids[3], ids[2]], 400), ([ids[3], ids[3]], 400), ([], 400)):
            st, body, _ = self.attach(self.alice, refused)
            self.assertEqual(st, want, refused)
            self.assertEqual(self.stage(self.alice, ids[3])[1]["attached"], None, "a refusal attaches nothing")
        self.assertEqual(self.stage(self.alice, ids[0])[0], 410)
        self.assertEqual(self.attach(self.alice, [ids[0], ids[3]])[1]["stage"], ids[0])
        self.put(self.alice, ids[4], b"five\n")
        st, note, hd = self.attach(self.alice, [ids[3], ids[4]], key="t-att-1")
        self.assertEqual((st, len(note["files"]), hd["ETag"] is not None), (200, 2, True))
        self.assertEqual([f["name"] for f in note["files"]], ["note.txt", "note.txt"])
        self.assertEqual(self.stage(self.alice, ids[4])[1]["attached"], "hm://demo/note/1")
        self.assertEqual(self.attach(self.alice, [ids[3], ids[4]], key="t-att-1")[1], note)   # the stored answer, not "already attached"
        st, body, _ = self.attach(self.alice, [ids[4]], key="t-att-2")
        self.assertEqual((st, body["stage"]), (409, ids[4]))
        self.assertEqual(self.req("DELETE", f"/demo/api/v1/stage/{ids[4]}", self.alice)[0], 409)
        self.assertEqual(self.put(self.alice, ids[4], b"five\n")[0], 200)                   # still the same bytes
        self.assertEqual(self.put(self.alice, ids[4], b"six\n")[0], 409)
        # the files come with the note: as `file` values, as Resources, and as bytes
        st, item, _ = self.req("GET", "/demo/api/v1/notes/1", self.alice)
        self.assertEqual(hmcontract.item_errors(item, next(e for e in self.req("GET", "/demo/api/v1/views", self.alice)[1]["entities"] if e["kind"] == "note")), [])
        st, raw, hd = self.req("GET", "/demo/" + item["files"][0]["path"], self.alice)
        self.assertEqual((st, raw), (200, b"four\n"))
        page = self.req("GET", "/demo/api/v1/sync?limit=500", self.alice)[1]
        change = next(c for c in page["changes"] if c["uri"] == "hm://demo/note/1")
        self.assertEqual(sorted(r["bytes"] for r in change["resources"]), [5, 5])   # "four\n", "five\n"
        self.assertEqual(hmcontract.sync_page_errors(page, "demo", {"note", "photo", "trip", "place", "album"}), [])
        self.assertEqual(self.attach(self.bob, [ids[0]])[0], 403)                            # only the owner attaches

    def test_choice_create_is_an_item_create(self):
        tok = self.alice
        st, a, hd = self.req("POST", "/demo/api/v1/albums", tok, {"title": "Autumn"}, headers={"Idempotency-Key": "t-album-1"})
        self.assertEqual((st, hd["Location"], hd["ETag"] is not None), (201, f"hm://demo/album/{a['id']}", True))
        st, b, hd2 = self.req("POST", "/demo/api/v1/albums", tok, {"title": "Autumn"}, headers={"Idempotency-Key": "t-album-1"})
        self.assertEqual((st, b, hd2["Location"]), (201, a, hd["Location"]))             # replayed, created once
        titles = [x["title"] for x in self.req("GET", "/demo/api/v1/albums", tok)[1]["items"]]
        self.assertEqual(titles.count("Autumn"), 1)
        self.assertEqual(self.req("POST", "/demo/api/v1/albums", tok, {"title": "Winter again"}, headers={"Idempotency-Key": "t-album-1"})[0], 409)
        page = self.req("GET", "/demo/api/v1/sync?limit=500", tok)[1]
        self.assertIn(f"hm://demo/album/{a['id']}", [c["uri"] for c in page["changes"]])
        self.assertEqual(self.req("POST", "/demo/api/v1/albums", self.alice, {"title": ""})[0], 400)

if __name__ == "__main__": unittest.main()
