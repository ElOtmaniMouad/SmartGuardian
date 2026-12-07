import random


class HumiditySensor:
    def read(self):
        """Génère un taux d'humidité simulé."""
        return round(random.uniform(30.0, 80.0), 2)
