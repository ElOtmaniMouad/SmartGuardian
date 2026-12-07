import random


class GPSSensor:
    def __init__(self, latitude=34.0209, longitude=-6.8416):
        self.latitude = latitude
        self.longitude = longitude

    def read(self):
        """Génère une position GPS simulée."""
        latitude = self.latitude + random.uniform(-0.001, 0.001)
        longitude = self.longitude + random.uniform(-0.001, 0.001)

        return {
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6)
        }
