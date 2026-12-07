"""Service d'alertes : écoute les capteurs (MQTT), applique les règles,
publie les alertes et les enregistre dans data/alerts.jsonl."""
import json
from pathlib import Path

import paho.mqtt.client as mqtt

from src import config
from src.alerts.engine import AlertEngine

ALERTS_FILE = Path(__file__).resolve().parents[2] / "data" / "alerts.jsonl"
ICONS = {"critical": "[CRITIQUE]", "warning": "[ATTENTION]"}

engine = AlertEngine()


def save_alert(alert, path=ALERTS_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(alert, ensure_ascii=False) + "\n")


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        print(f"Échec de connexion : {reason_code}")
        return
    print("Connecté au broker. Surveillance des capteurs :")
    for name in config.SENSOR_TOPICS:
        topic = config.topic("+", name)
        client.subscribe(topic, qos=config.QOS)
        print(f"  - {topic}")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print(f"[ALERTES] Message invalide ignoré sur {msg.topic}")
        return

    measure = msg.topic.split("/")[-1]
    try:
        alerts = engine.process(measure, payload)
    except (KeyError, TypeError) as error:
        print(f"[ALERTES] Message incomplet sur {msg.topic} : {error}")
        return

    for alert in alerts:
        print(f"{ICONS[alert['severity']]} {alert['child_id']} | "
              f"{alert['type']} | {alert['message']}")
        save_alert(alert)
        client.publish(config.topic(alert["child_id"], config.ALERTS_TOPIC_NAME),
                       json.dumps(alert, ensure_ascii=False), qos=config.QOS)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="sg-alert-service")
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(config.BROKER_HOST, config.BROKER_PORT, keepalive=60)
    except OSError as error:
        print(f"Impossible de joindre le broker {config.BROKER_HOST}:"
              f"{config.BROKER_PORT} -> {error}")
        print("Vérifie que Mosquitto est démarré (voir README).")
        return

    print("=" * 60)
    print("  SERVICE D'ALERTES - Ctrl+C pour arrêter")
    print("=" * 60)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nService d'alertes arrêté par l'utilisateur.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
