import unittest

from src.alerts.engine import AlertEngine
from src.alerts.geofence import haversine_m, is_outside
from src import config


class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t


def gps(lat, lon, child="child01"):
    return {"child_id": child, "timestamp": "2026-11-30T10:00:00",
            "latitude": lat, "longitude": lon}


class TestGeofence(unittest.TestCase):
    def test_distance_zero(self):
        self.assertAlmostEqual(haversine_m(34.0, -6.8, 34.0, -6.8), 0.0)

    def test_distance_one_degree_latitude(self):
        self.assertAlmostEqual(haversine_m(34.0, -6.8, 35.0, -6.8), 111195, delta=200)

    def test_inside_outside(self):
        c = (config.SAFE_ZONE_LAT, config.SAFE_ZONE_LON)
        self.assertFalse(is_outside(c[0], c[1], *c, 100)[0])
        self.assertTrue(is_outside(c[0] + 0.002, c[1], *c, 100)[0])


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.engine = AlertEngine(cooldown_s=10, clock=self.clock)

    def test_gps_inside_no_alert(self):
        p = gps(config.SAFE_ZONE_LAT, config.SAFE_ZONE_LON)
        self.assertEqual(self.engine.process("gps", p), [])

    def test_gps_outside_alert(self):
        p = gps(config.SAFE_ZONE_LAT + 0.002, config.SAFE_ZONE_LON)
        alerts = self.engine.process("gps", p)
        self.assertEqual(alerts[0]["type"], "SORTIE_DE_ZONE")
        self.assertEqual(alerts[0]["severity"], "critical")

    def test_movement_threshold(self):
        normal = {"child_id": "c", "x": 0.5, "y": 0.5, "z": 1.0}
        brusque = {"child_id": "c", "x": 3.0, "y": 2.5, "z": 2.0}
        self.assertEqual(self.engine.process("movement", normal), [])
        self.assertEqual(self.engine.process("movement", brusque)[0]["type"], "MOUVEMENT_BRUSQUE")

    def test_temperature_and_humidity(self):
        self.assertEqual(self.engine.process("temperature", {"child_id": "c", "value": 25}), [])
        self.assertEqual(self.engine.process("temperature", {"child_id": "c", "value": 34})[0]["type"],
                         "TEMPERATURE_ELEVEE")
        self.assertEqual(self.engine.process("humidity", {"child_id": "c", "value": 79})[0]["type"],
                         "HUMIDITE_ELEVEE")

    def test_sos(self):
        self.assertEqual(self.engine.process("sos", {"child_id": "c", "activated": False}), [])
        self.assertEqual(self.engine.process("sos", {"child_id": "c", "activated": True})[0]["type"], "SOS")

    def test_cooldown(self):
        hot = {"child_id": "c", "value": 34}
        self.assertEqual(len(self.engine.process("temperature", hot)), 1)
        self.clock.t = 5
        self.assertEqual(self.engine.process("temperature", hot), [])
        self.clock.t = 11
        self.assertEqual(len(self.engine.process("temperature", hot)), 1)

    def test_sos_never_filtered(self):
        sos = {"child_id": "c", "activated": True}
        self.assertEqual(len(self.engine.process("sos", sos)), 1)
        self.assertEqual(len(self.engine.process("sos", sos)), 1)

    def test_cooldown_is_per_child(self):
        hot1 = {"child_id": "a", "value": 34}
        hot2 = {"child_id": "b", "value": 34}
        self.assertEqual(len(self.engine.process("temperature", hot1)), 1)
        self.assertEqual(len(self.engine.process("temperature", hot2)), 1)


if __name__ == "__main__":
    unittest.main()
