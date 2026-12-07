import random


class MovementSensor:
    def read(self, abnormal=False):
        """Génère des valeurs d'accélération simulées en g."""

        if abnormal:
            # Simulation d'un mouvement brusque
            x = random.uniform(2.5, 4.0)
            y = random.uniform(2.0, 3.5)
            z = random.uniform(1.5, 3.0)
        else:
            # Mouvement normal
            x = random.uniform(-1.0, 1.0)
            y = random.uniform(-1.0, 1.0)
            z = random.uniform(0.5, 1.5)

        return {
            "x": round(x, 2),
            "y": round(y, 2),
            "z": round(z, 2)
        }
