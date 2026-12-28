"""spec.md §11 widgets and wallpaper, §4 Widgets (2.22): what contract-check accepts and refuses."""
import json, socket, subprocess, sys, unittest, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import hmcontract as hc

STAT = {"id": "next", "title": {"en": "Next trip"}, "template": "stat", "data": {"value": "12", "unit": "days"},
        "uri": "hm://hmtrip/trip/1", "sensitivity": "personal", "refresh": 3600}


def card(**k):
    return dict(STAT, **k)


class Widgets(unittest.TestCase):
    def test_every_template_is_drawn_from_its_data(self):
        cards = [STAT,
                 card(id="a", template="list", data={"rows": [{"text": "Dentist", "at": "2026-12-19T09:00:00+01:00"}]}),
                 card(id="b", template="image", data={"image": "api/v1/photo/1", "caption": "On this day"}),
                 card(id="c", template="progress", data={"value": 410, "max": 600, "label": "Budget"}),
                 card(id="d", template="status", data={"level": "warn", "text": "One app down",
                                                         "items": [{"text": "hmbi", "level": "bad"}]})]
        self.assertEqual(hc.widgets_errors({"cards": cards}), [])

    def test_a_card_out_of_shape_is_refused(self):
        for bad in (card(id="x y"), card(title={"ru": "Поездка"}), card(template="pie"), card(sensitivity="open"),
                    card(refresh=60), card(data={"value": "x" * 25}), card(uri="https://x"),
                    card(template="list", data={"rows": [{"text": "r"}] * 6}),
                    card(template="image", data={"image": "/abs/path"}),
                    card(template="progress", data={"value": 1, "max": 0})):
            self.assertTrue(hc.widgets_errors({"cards": [bad]}), bad)

    def test_a_card_says_its_role_and_a_trip_its_places(self):
        place = {"name": "Hotel Aurora", "kind": "stay", "lat": 48.2, "lon": 16.4, "uri": "hm://hmtrip/record/1"}
        trip = card(role="trip", starts="2026-12-30T09:00:00+01:00", places=[place])
        self.assertEqual(hc.widgets_errors({"cards": [trip]}), [])
        for bad in (card(role="money"), card(starts="tomorrow"), card(role="news", places=[place]), card(places=[place]),
                    card(template="progress", data={"value": 1, "max": 2}, starts="2026-12-30T09:00:00Z"),
                    card(role="trip", places=[place] * 31), card(role="trip", places=[dict(place, kind="bar")]),
                    card(role="trip", places=[dict(place, lat=91)]), card(role="trip", places=[dict(place, note="x")])):
            self.assertTrue(hc.widgets_errors({"cards": [bad]}), bad)
        masked = dict(trip, app="hmtrip", sensitivity="private", masked=True, data={})
        feed = lambda c: {"as_of": "2026-12-22T10:00:00Z", "surface": "lock", "apps": [], "cards": [c]}
        self.assertTrue(hc.widgets_feed_errors(feed(masked)))
        self.assertEqual(hc.widgets_feed_errors(feed({k: v for k, v in masked.items() if k not in ("starts", "places")})), [])

    def test_ids_are_distinct_and_the_list_is_bounded(self):
        self.assertTrue(hc.widgets_errors({"cards": [STAT, STAT]}))
        self.assertTrue(hc.widgets_errors({"cards": [card(id=f"c{i}") for i in range(21)]}))

    def test_the_feed_keeps_each_surface_to_its_cards(self):
        feed = lambda surface, *c: {"as_of": "2026-12-18T10:00:00Z", "surface": surface, "apps": [], "cards": list(c)}
        private = card(app="hmfin", sensitivity="private")
        self.assertTrue(hc.widgets_feed_errors(feed("lock", private)))
        self.assertEqual(hc.widgets_feed_errors(feed("lock", dict(private, masked=True, data={}))), [])
        self.assertTrue(hc.widgets_feed_errors(feed("room", card(app=None))))
        self.assertEqual(hc.widgets_feed_errors(feed("room", card(app=None, sensitivity="room"))), [])
        self.assertTrue(hc.widgets_feed_errors(feed("home", dict(private, masked=True, data={}))))


class Wallpaper(unittest.TestCase):
    def test_sources_and_images(self):
        self.assertEqual(hc.wallpaper_sources_errors({"sources": [{"id": "fav", "title": {"en": "Favourites"}}]}), [])
        self.assertTrue(hc.wallpaper_sources_errors({"sources": [{"id": "fav"}]}))
        self.assertEqual(hc.wallpaper_images_errors({"images": [{"id": "1", "image": "api/v1/photo/1",
                                                                  "uri": "hm://hmedia/photo/1"}]}), [])
        self.assertTrue(hc.wallpaper_images_errors({"images": [{"id": "1", "image": "https://elsewhere/x.jpg"}]}))
        self.assertTrue(hc.wallpaper_images_errors({"images": [{"id": str(i), "image": "p"} for i in range(201)]}))


class MockFeed(unittest.TestCase):
    """The mock HMC's feed is what the validator accepts, and room is room only."""
    @classmethod
    def setUpClass(cls):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); cls.port = s.getsockname()[1]; s.close()
        cls.proc = subprocess.Popen([sys.executable, str(Path(hc.__file__).parent / "mock-hmc"), "--port", str(cls.port)],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.proc.stdout.readline()
        cls.tok = cls.get("/_hmc/api/login", body={"user": "alice", "passphrase": "alice-pass"})[1]["access_token"]

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(); cls.proc.stdout.close()

    @classmethod
    def get(cls, path, tok=None, body=None):
        h = {"Content-Type": "application/json", **({"Authorization": "Bearer " + tok} if tok else {})}
        r = urllib.request.Request(f"http://127.0.0.1:{cls.port}{path}", headers=h,
                                   data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read())
        except urllib.error.HTTPError as e: return e.code, None

    def test_feed_per_surface(self):
        self.assertEqual(self.get("/_hmc/api/widgets")[0], 401)
        for surface in ("home", "lock", "room"):
            st, b = self.get("/_hmc/api/widgets?surface=" + surface, self.tok)
            self.assertEqual(st, 200)
            self.assertEqual(hc.widgets_feed_errors(b), [], surface)
        self.assertEqual({c["sensitivity"] for c in self.get("/_hmc/api/widgets?surface=room", self.tok)[1]["cards"]}, {"room"})
        self.assertEqual(self.get("/_hmc/api/wallpaper?w=1920&h=1080", self.tok)[0], 404)


if __name__ == "__main__":
    unittest.main()
