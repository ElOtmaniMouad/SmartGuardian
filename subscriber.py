"""Reçoit les messages MQTT, les affiche et les enregistre dans data/."""
import json
from pathlib import Path

import paho.mqtt.client as mqtt

from src import config

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "received_messages.jsonl"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"Connecté au broker. Abonnement à : {config.SUBSCRIBE_TOPIC}")
        client.subscribe(config.SUBSCRIBE_TOPIC, qos=config.QOS)
    else:
        print(f"Échec de connexion : {reason_code}")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print(f"[SUB] Message invalide ignoré sur {msg.topic}")
        return

    print(f"[SUB] {msg.topic} -> {json.dumps(payload, ensure_ascii=False)}")

    # Alerte immédiate si le bouton SOS est activé (la logique complète viendra plus tard)
    if msg.topic.endswith("/sos") and payload.get("activated"):
        print("!!! SOS REÇU de", payload.get("child_id"), "!!!")

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {"topic": msg.topic, **payload}
    with DATA_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id="sg-subscriber")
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
    print("  SUBSCRIBER - en attente de messages (Ctrl+C pour arrêter)")
    print("=" * 60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nSubscriber arrêté par l'utilisateur.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
