"""Moteur de règles : transforme les mesures des capteurs en alertes."""
import math
import time
from datetime import datetime

from src import config
from src.alerts.geofence import is_outside

CRITICAL = "critical"
WARNING = "warning"


class AlertEngine:
    def __init__(self, cooldown_s=None, clock=time.monotonic):
        self.cooldown_s = config.ALERT_COOLDOWN_S if cooldown_s is None else cooldown_s
        self._clock = clock
        self._last_alert = {}   # (child_id, type) -> instant de la dernière alerte
        self._counter = 0

    # ------------------------------------------------------------------
    def process(self, measure, payload):
        """Analyse un message (nom du capteur + contenu) et retourne une liste d'alertes."""
        child = payload.get("child_id", "unknown")
        ts = payload.get("timestamp") or datetime.now().isoformat(timespec="seconds")

        candidate = None
        if measure == "sos":
            if payload.get("activated"):
                candidate = ("SOS", CRITICAL, "Bouton SOS activé par l'enfant.", {})
        elif measure == "gps":
            candidate = self._check_gps(payload)
        elif measure == "movement":
            candidate = self._check_movement(payload)
        elif measure == "temperature":
            candidate = self._check_threshold(
                payload, config.TEMPERATURE_MAX_C, "TEMPERATURE_ELEVEE",
                "Température élevée", "°C")
        elif measure == "humidity":
            candidate = self._check_threshold(
                payload, config.HUMIDITY_MAX_PCT, "HUMIDITE_ELEVEE",
                "Humidité élevée", "%")

        if candidate is None:
            return []

        alert_type, severity, message, details = candidate
        if not self._allowed(child, alert_type):
            return []

        self._counter += 1
        return [{
            "alert_id": self._counter,
            "child_id": child,
            "timestamp": ts,
            "type": alert_type,
            "severity": severity,
            "message": message,
            "details": details,
        }]

    # ------------------------------------------------------------------
    def _allowed(self, child, alert_type):
        """Le SOS n'est jamais filtré ; les autres alertes respectent un délai."""
        if alert_type == "SOS":
            return True
        now = self._clock()
        key = (child, alert_type)
        last = self._last_alert.get(key)
        if last is not None and now - last < self.cooldown_s:
            return False
        self._last_alert[key] = now
        return True

    @staticmethod
    def _check_gps(p):
        outside, dist = is_outside(
            p["latitude"], p["longitude"],
            config.SAFE_ZONE_LAT, config.SAFE_ZONE_LON, config.SAFE_ZONE_RADIUS_M)
        if not outside:
            return None
        return ("SORTIE_DE_ZONE", CRITICAL,
                f"L'enfant est sorti de la zone sécurisée ({dist:.0f} m du centre).",
                {"latitude": p["latitude"], "longitude": p["longitude"],
                 "distance_m": round(dist, 1), "radius_m": config.SAFE_ZONE_RADIUS_M})

    @staticmethod
    def _check_movement(p):
        norm = math.sqrt(p["x"] ** 2 + p["y"] ** 2 + p["z"] ** 2)
        if norm <= config.MOVEMENT_THRESHOLD_G:
            return None
        return ("MOUVEMENT_BRUSQUE", WARNING,
                f"Mouvement brusque détecté ({norm:.2f} g).",
                {"x": p["x"], "y": p["y"], "z": p["z"], "norm_g": round(norm, 2)})

    @staticmethod
    def _check_threshold(p, limit, alert_type, label, unit):
        value = p["value"]
        if value <= limit:
            return None
        return (alert_type, WARNING,
                f"{label} : {value} {unit} (seuil {limit} {unit}).",
                {"value": value, "threshold": limit})
