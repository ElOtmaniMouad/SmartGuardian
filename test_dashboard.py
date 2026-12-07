import json
import threading
import unittest
import urllib.error
import urllib.request

from src import config
from src.dashboard.state import DashboardState
from src.dashboard.web import create_server


class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t


GPS = {"child_id": "child01", "timestamp": "2026-11-30T10:00:00",
       "latitude": config.SAFE_ZONE_LAT, "longitude": config.SAFE_ZONE_LON}


def alert(sev="critical", typ="SOS", msg="test"):
    return {"alert_id": 1, "child_id": "child01", "timestamp": "2026-11-30T10:00:00",
            "type": typ, "severity": sev, "message": msg, "details": {}}


class TestState(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.state = DashboardState(clock=self.clock, trail_size=3)

    def test_update_and_snapshot(self):
        self.assertTrue(self.state.update("child01", "gps", GPS))
        self.assertTrue(self.state.update("child01", "movement", {"x": 3, "y": 0, "z": 4}))
        child = self.state.snapshot()["children"]["child01"]
        self.assertTrue(child["inside_zone"])
        self.assertEqual(child["movement_norm"], 5.0)

    def test_outside_zone(self):
        far = dict(GPS, latitude=config.SAFE_ZONE_LAT + 0.01)
        self.state.update("child01", "gps", far)
        self.assertFalse(self.state.snapshot()["children"]["child01"]["inside_zone"])

    def test_invalid_payloads_rejected(self):
        self.assertFalse(self.state.update("c", "gps", {"latitude": "a", "longitude": 1}))
        self.assertFalse(self.state.update("c", "gps", {"latitude": float("nan"), "longitude": 1}))
        self.assertFalse(self.state.update("c", "temperature", {"value": True}))
        self.assertFalse(self.state.update("c", "sos", {"activated": "yes"}))
        self.assertFalse(self.state.update("c", "unknown", {"value": 1}))
        self.assertFalse(self.state.update("c", "gps", [1, 2]))
        self.assertEqual(self.state.snapshot()["children"], {})

    def test_trail_is_bounded(self):
        for i in range(10):
            self.state.update("child01", "gps", dict(GPS, latitude=config.SAFE_ZONE_LAT + i * 1e-5))
        self.assertEqual(len(self.state.snapshot()["children"]["child01"]["trail"]), 3)

    def test_status_levels_and_expiry(self):
        self.assertEqual(self.state.snapshot()["status"]["level"], "ok")
        self.state.add_alert(alert("warning", "TEMPERATURE_ELEVEE", "chaud"))
        self.assertEqual(self.state.snapshot()["status"]["level"], "warning")
        self.state.add_alert(alert("critical"))
        self.assertEqual(self.state.snapshot()["status"]["level"], "critical")
        self.clock.t = 31
        self.assertEqual(self.state.snapshot()["status"]["level"], "ok")

    def test_loaded_history_does_not_trigger_status(self):
        self.state.add_alert(alert("critical"), live=False)
        snap = self.state.snapshot()
        self.assertEqual(snap["status"]["level"], "ok")
        self.assertEqual(len(snap["alerts"]), 1)

    def test_history_filters_and_order(self):
        self.state.add_alert(alert("critical", "SOS", "a"))
        self.state.add_alert(alert("warning", "HUMIDITE_ELEVEE", "b"))
        hist = self.state.alert_history()
        self.assertEqual(hist[0]["message"], "b")
        self.assertEqual(len(self.state.alert_history(alert_type="SOS")), 1)
        self.assertEqual(len(self.state.alert_history(child_id="nobody")), 0)

    def test_load_alerts_file_skips_bad_lines(self, ):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "alerts.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                f.write(json.dumps(alert()) + "\nnot json\n{\"x\": 1}\n")
            self.assertEqual(self.state.load_alerts(p), 1)
        self.assertEqual(self.state.load_alerts("/nonexistent/file"), 0)


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = DashboardState()
        cls.state.update("child01", "gps", GPS)
        cls.state.add_alert(alert())
        cls.httpd = create_server(cls.state, "127.0.0.1", 0)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as r:
            return r.status, r.headers, r.read()

    def test_index(self):
        status, headers, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"SmartGuardian", body)

    def test_api_state(self):
        _, _, body = self.get("/api/state")
        data = json.loads(body)
        self.assertIn("child01", data["children"])
        self.assertEqual(data["zone"]["radius_m"], config.SAFE_ZONE_RADIUS_M)

    def test_api_alerts_and_bad_limit(self):
        _, _, body = self.get("/api/alerts?type=SOS&limit=abc")
        self.assertEqual(len(json.loads(body)), 1)

    def test_unknown_and_traversal_paths(self):
        for path in ("/nope", "/../config.py", "/static/../../src/config.py"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.get(path)
            self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
