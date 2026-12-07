import json
import unittest

from src.sensors.gps_sensor import GPSSensor
from src.sensors.movement_sensor import MovementSensor
from src.sensors.temperature_sensor import TemperatureSensor
from src.sensors.humidity_sensor import HumiditySensor
from src.sensors.sos_sensor import SOSSensor
from src.simulator import Simulator


class TestSensors(unittest.TestCase):
    def test_gps_near_reference(self):
        pos = GPSSensor(34.0209, -6.8416).read()
        self.assertAlmostEqual(pos["latitude"], 34.0209, delta=0.0011)
        self.assertAlmostEqual(pos["longitude"], -6.8416, delta=0.0011)

    def test_movement_normal_and_abnormal(self):
        for _ in range(50):
            n = MovementSensor().read()
            self.assertTrue(-1.0 <= n["x"] <= 1.0 and -1.0 <= n["y"] <= 1.0)
            a = MovementSensor().read(abnormal=True)
            self.assertGreaterEqual(a["x"], 2.5)

    def test_environment_ranges(self):
        for _ in range(50):
            self.assertTrue(18.0 <= TemperatureSensor().read() <= 35.0)
            self.assertTrue(30.0 <= HumiditySensor().read() <= 80.0)

    def test_sos(self):
        self.assertTrue(SOSSensor().read(activated=True)["activated"])
        self.assertFalse(SOSSensor().read()["activated"])

    def test_simulator_is_json_serialisable(self):
        data = Simulator("child01").measure()
        self.assertEqual(json.loads(json.dumps(data))["child_id"], "child01")


class TestMessages(unittest.TestCase):
    def test_build_messages(self):
        try:
            from src.communication.publisher import build_messages
        except ModuleNotFoundError:
            self.skipTest("paho-mqtt non installé")
        msgs = build_messages(Simulator("child01").measure())
        topics = [t for t, _ in msgs]
        self.assertEqual(len(msgs), 5)
        self.assertIn("smartguardian/child01/gps", topics)
        self.assertIn("smartguardian/child01/sos", topics)


if __name__ == "__main__":
    unittest.main()
