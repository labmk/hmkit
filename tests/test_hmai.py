"""The vendored hmai client (spec.md §10 The gateway): what it sends and how HMC's answers map to
its errors, against a stand-in HTTP server. Stdlib only:

    python3 -m unittest discover -s tests
"""
import base64, json, sys, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import hmai  # noqa: E402

SEEN, ANSWER = [], {}


class Gate(BaseHTTPRequestHandler):
    def do_POST(self):
        SEEN.append((self.path, self.headers["Authorization"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        code, body = ANSWER["queue"].pop(0) if ANSWER.get("queue") else ANSWER["now"]
        self.send_response(code); self.send_header("Content-Type", "application/json")
        if code == 503: self.send_header("Retry-After", "1")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *a):
        pass


class Client(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Gate)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.ai = hmai.Gateway(f"http://127.0.0.1:{cls.srv.server_port}/", "hma_test")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_a_call_sends_purpose_job_and_images_as_base64(self):
        ANSWER["now"] = (200, {"output": "{}", "model": "ollama/m", "usage": {"in": 1, "out": 2}, "cost": None})
        r = self.ai.run("text.extract", {"prompt": "p", "images": [b"\x89PNG"]}, job="doc:1")
        path, auth, body = SEEN[-1]
        self.assertEqual((path, auth), ("/_hmc/ai/run", "Bearer hma_test"))
        self.assertEqual(body["input"]["images"], [base64.b64encode(b"\x89PNG").decode()])
        self.assertEqual((body["purpose"], body["job"], body["rung"], r["model"]), ("text.extract", "doc:1", "basic", "ollama/m"))

    def test_each_refusal_is_its_own_error(self):
        for code, err in ((422, hmai.Unusable), (409, hmai.NoModel), (502, hmai.Unavailable), (404, hmai.Unavailable),
                          (401, hmai.Refused)):
            ANSWER["now"] = (code, {"error": "x", "why": f"because {code}"})
            with self.assertRaises(err) as c:
                self.ai.run("text.extract", {"prompt": "p"}, job="j")
            self.assertEqual(str(c.exception), f"because {code}")

    def test_ladder_end_is_its_own_error(self):
        ANSWER["now"] = (409, {"error": "ladder_end", "why": "past best", "skipped": []})
        with self.assertRaises(hmai.LadderEnd):
            self.ai.run("text.extract", {"prompt": "p"}, job="j", rung="next")

    def test_climb_calls_next_until_the_check_passes(self):
        ok = lambda rung, nxt: (200, {"output": rung, "rung": rung, "model": f"m/{rung}", "next": nxt,
                                      "attempts": [{"rung": rung, "model": f"m/{rung}", "outcome": "ok", "why": ""}]})
        ANSWER["queue"] = [ok("basic", "advanced"), ok("advanced", "best")]
        got = self.ai.climb("text.extract", {"prompt": "p"}, job="doc:2",
                            check=lambda r: "" if r["output"] == "advanced" else "balances differ")
        self.assertEqual(got["answer"]["rung"], "advanced")
        self.assertEqual([(a["rung"], a["outcome"]) for a in got["attempts"]], [("basic", "rejected"), ("advanced", "ok")])
        self.assertEqual([b["rung"] for _, _, b in SEEN[-2:]], ["basic", "next"])

    def test_climb_ends_with_no_answer_at_the_top(self):
        ANSWER["queue"] = [(200, {"output": "x", "rung": "basic", "model": "m/b", "next": "best"}),
                           (409, {"error": "ladder_end", "why": "past best", "skipped": []})]
        got = self.ai.climb("text.extract", {"prompt": "p"}, job="doc:3", check=lambda r: "wrong")
        self.assertIsNone(got["answer"])
        self.assertEqual((got["why"], [a["outcome"] for a in got["attempts"]]), ("past best", ["rejected"]))

    def test_a_busy_machine_is_waited_for_and_the_same_request_repeated(self):
        busy = (503, {"error": "busy", "why": "another model is at work"})
        ANSWER["queue"] = [busy, busy, (200, {"output": "x", "rung": "basic", "model": "m/b", "next": "best"})]
        with mock.patch.object(hmai.time, "sleep") as slept:
            got = self.ai.climb("text.extract", {"prompt": "p"}, job="doc:4", check=lambda r: "")
        self.assertEqual(got["answer"]["rung"], "basic")
        self.assertEqual([c.args for c in slept.call_args_list], [(1,), (1,)])
        self.assertEqual([b["rung"] for _, _, b in SEEN[-3:]], ["basic"] * 3)

    def test_patience_ends_in_busy_and_never_climbs(self):
        ANSWER["now"], n = (503, {"error": "busy", "why": "another model is at work"}), len(SEEN)
        with mock.patch.object(hmai, "PATIENCE", 0), self.assertRaises(hmai.Busy) as c:
            self.ai.climb("text.extract", {"prompt": "p"}, job="doc:5", check=lambda r: "")
        self.assertIsInstance(c.exception, hmai.Unavailable)
        self.assertEqual([b["rung"] for _, _, b in SEEN[n:]], ["basic"])

    def test_a_client_without_patience_hears_busy_at_once(self):
        ANSWER["now"], n = (503, {"error": "busy", "why": "another model is at work"}), len(SEEN)
        with mock.patch.object(self.ai, "patience", 0), self.assertRaises(hmai.Busy):
            self.ai.embed("embed.text", ["t"], job="doc:7")
        self.assertEqual(len(SEEN), n + 1)

    def test_a_503_that_is_not_busy_is_not_repeated(self):
        ANSWER["now"], n = (503, {}), len(SEEN)
        with self.assertRaises(hmai.Unavailable) as c:
            self.ai.run("text.extract", {"prompt": "p"}, job="doc:6")
        self.assertNotIsInstance(c.exception, hmai.Busy)
        self.assertEqual(len(SEEN), n + 1)

    def test_climb_raises_when_hmc_has_no_gateway(self):
        ANSWER["now"] = (404, {})
        with self.assertRaises(hmai.Unavailable):
            self.ai.climb("text.extract", {"prompt": "p"}, job="j", check=lambda r: "")

    def test_embed_sends_the_texts_and_maps_too_long(self):
        ANSWER["now"] = (200, {"vectors": [[1.0, 0.0]], "model": "ollama/e", "usage": {"in": 3, "out": 0}, "cost": None})
        r = self.ai.embed("embed.text", ["a text"], job="doc:4")
        path, _, body = SEEN[-1]
        self.assertEqual((path, body["purpose"], body["job"], body["input"]), ("/_hmc/ai/embed", "embed.text", "doc:4", {"texts": ["a text"]}))
        self.assertEqual(r["vectors"], [[1.0, 0.0]])
        ANSWER["now"] = (413, {"error": "too_long", "why": "longer than its context"})
        with self.assertRaises(hmai.TooLong):
            self.ai.embed("embed.text", ["x" * 10], job="doc:4")

    def test_an_unreachable_hmc_is_unavailable(self):
        with self.assertRaises(hmai.Unavailable):
            hmai.Gateway("http://127.0.0.1:9", "k", timeout=2).run("text.extract", {"prompt": "p"}, job="j")


if __name__ == "__main__":
    unittest.main()
