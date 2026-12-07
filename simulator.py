import random
from datetime import datetime

from src.sensors.gps_sensor import GPSSensor
from src.sensors.movement_sensor import MovementSensor
from src.sensors.temperature_sensor import TemperatureSensor
from src.sensors.humidity_sensor import HumiditySensor
from src.sensors.sos_sensor import SOSSensor


class Simulator:
    """Rassemble les cinq capteurs virtuels et produit une mesure complète."""

    def __init__(self, child_id="child01"):
        self.child_id = child_id
        self.gps = GPSSensor()
        self.movement = MovementSensor()
        self.temperature = TemperatureSensor()
        self.humidity = HumiditySensor()
        self.sos = SOSSensor()

    def measure(self, abnormal_rate=0.10, sos_rate=0.02):
        abnormal_movement = random.random() < abnormal_rate
        sos_activated = random.random() < sos_rate

        return {
            "child_id": self.child_id,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "gps": self.gps.read(),
            "movement": self.movement.read(abnormal=abnormal_movement),
            "temperature": self.temperature.read(),
            "humidity": self.humidity.read(),
            "sos": self.sos.read(activated=sos_activated),
        }
