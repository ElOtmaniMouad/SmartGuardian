import os

# Paramètres du broker MQTT (modifiables par variables d'environnement)
BROKER_HOST = os.getenv("SG_BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("SG_BROKER_PORT", "1883"))

# Identité de l'enfant et organisation des topics
CHILD_ID = os.getenv("SG_CHILD_ID", "child01")
TOPIC_ROOT = "smartguardian"

# Intervalle entre deux mesures (secondes)
PUBLISH_INTERVAL = float(os.getenv("SG_INTERVAL", "2"))

# Qualité de service MQTT (1 = au moins une livraison)
QOS = 1


def topic(child_id, measure):
    """Construit un topic, ex. smartguardian/child01/gps."""
    return f"{TOPIC_ROOT}/{child_id}/{measure}"


# Le subscriber écoute tous les capteurs de tous les enfants
SUBSCRIBE_TOPIC = f"{TOPIC_ROOT}/+/#"

# ----------------------------------------------------------------------
# D04 - Règles d'alerte
# ----------------------------------------------------------------------
# Zone sécurisée (géorepérage) : centre = position de référence du GPS simulé
SAFE_ZONE_LAT = 34.0209
SAFE_ZONE_LON = -6.8416
SAFE_ZONE_RADIUS_M = 100          # rayon en mètres

MOVEMENT_THRESHOLD_G = 3.0        # norme de l'accélération au-delà de laquelle le mouvement est brusque
TEMPERATURE_MAX_C = 32.0          # chaleur excessive
HUMIDITY_MAX_PCT = 75.0           # humidité excessive

ALERT_COOLDOWN_S = 10             # délai minimal entre deux alertes du même type (hors SOS)
ALERTS_TOPIC_NAME = "alerts"      # smartguardian/<child>/alerts

SENSOR_TOPICS = ["gps", "movement", "temperature", "humidity", "sos"]

# ----------------------------------------------------------------------
# D05 - Dashboard parent
# ----------------------------------------------------------------------
DASHBOARD_HOST = os.getenv("SG_DASHBOARD_HOST", "127.0.0.1")   # local uniquement par défaut
DASHBOARD_PORT = int(os.getenv("SG_DASHBOARD_PORT", "8000"))
