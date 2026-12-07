import random


class TemperatureSensor:
    def read(self):
        """Génère une température ambiante simulée."""
        return round(random.uniform(18.0, 35.0), 2)
