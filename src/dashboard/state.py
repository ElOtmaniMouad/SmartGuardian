"""État en mémoire du dashboard : dernières mesures, trajet GPS, alertes."""
import json
import math
import threading
import time
from collections import deque
from pathlib import Path

from src import config
from src.alerts.geofence import is_outside


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _valid(measure, payload):
    """Vérifie la structure d'un message avant de l'accepter."""
    if not isinstance(payload, dict):
        return False
    if measure == "gps":
        return _is_number(payload.get("latitude")) and _is_number(payload.get("longitude"))
    if measure == "movement":
        return all(_is_number(payload.get(k)) for k in ("x", "y", "z"))
    if measure in ("temperature", "humidity"):
        return _is_number(payload.get("value"))
    if measure == "sos":
        return isinstance(payload.get("activated"), bool)
    return False


class DashboardState:
    def __init__(self, clock=time.monotonic, trail_size=100, alert_size=500, status_window_s=30):
        self._lock = threading.Lock()
        self._clock = clock
        self._trail_size = trail_size
        self._window = status_window_s
        self._children = {}
        self._alerts = deque(maxlen=alert_size)
        self._last_update = None
        self._last_critical = None
        self._last_warning = None
        self._last_alert = None
        self.mqtt_connected = False

    # ------------------------------------------------------------------
    def update(self, child_id, measure, payload):
        """Enregistre une mesure. Retourne False si le message est invalide."""
        if not _valid(measure, payload):
            return False
        with self._lock:
            child = self._children.setdefault(
                str(child_id), {"trail": deque(maxlen=self._trail_size)})
            child[measure] = payload
            if measure == "gps":
                child["trail"].append({
                    "latitude": payload["latitude"],
                    "longitude": payload["longitude"],
                    "timestamp": payload.get("timestamp"),
                })
            self._last_update = self._clock()
        return True

    def add_alert(self, alert, live=True):
        """Ajoute une alerte. live=False pour l'historique rechargé au démarrage."""
        if not isinstance(alert, dict) or "type" not in alert or "severity" not in alert:
            return False
        with self._lock:
            self._alerts.append(alert)
            if live:
                now = self._clock()
                self._last_alert = alert
                if alert["severity"] == "critical":
                    self._last_critical = now
                else:
                    self._last_warning = now
        return True

    def load_alerts(self, path):
        """Recharge l'historique depuis data/alerts.jsonl (lignes invalides ignorées)."""
        path = Path(path)
        if not path.exists():
            return 0
        count = 0
        with path.open(encoding="utf-8") as f:
            for line in f:
                try:
                    if self.add_alert(json.loads(line), live=False):
                        count += 1
                except json.JSONDecodeError:
                    continue
        return count

    # ------------------------------------------------------------------
    def _status(self, now):
        def recent(t):
            return t is not None and now - t <= self._window

        message = self._last_alert["message"] if self._last_alert else ""
        if recent(self._last_critical):
            return {"level": "critical", "message": message}
        if recent(self._last_warning):
            return {"level": "warning", "message": message}
        return {"level": "ok", "message": "Aucune alerte récente."}

    def snapshot(self, alert_limit=20):
        with self._lock:
            now = self._clock()
            children = {}
            for cid, c in self._children.items():
                info = {k: v for k, v in c.items() if k != "trail"}
                info["trail"] = list(c["trail"])
                gps = c.get("gps")
                if gps:
                    outside, dist = is_outside(
                        gps["latitude"], gps["longitude"],
                        config.SAFE_ZONE_LAT, config.SAFE_ZONE_LON, config.SAFE_ZONE_RADIUS_M)
                    info["inside_zone"] = not outside
                    info["distance_m"] = round(dist, 1)
                mv = c.get("movement")
                if mv:
                    info["movement_norm"] = round(math.sqrt(mv["x"] ** 2 + mv["y"] ** 2 + mv["z"] ** 2), 2)
                children[cid] = info

            counts = {}
            for a in self._alerts:
                counts[a["type"]] = counts.get(a["type"], 0) + 1

            return {
                "connected": self.mqtt_connected,
                "seconds_since_update": (None if self._last_update is None
                                         else round(now - self._last_update, 1)),
                "status": self._status(now),
                "zone": {"lat": config.SAFE_ZONE_LAT, "lon": config.SAFE_ZONE_LON,
                         "radius_m": config.SAFE_ZONE_RADIUS_M},
                "children": children,
                "alert_counts": counts,
                "alerts": list(self._alerts)[::-1][:alert_limit],
            }

    def alert_history(self, limit=100, alert_type=None, child_id=None):
        with self._lock:
            items = list(self._alerts)[::-1]
        if alert_type:
            items = [a for a in items if a.get("type") == alert_type]
        if child_id:
            items = [a for a in items if a.get("child_id") == child_id]
        return items[:limit]
