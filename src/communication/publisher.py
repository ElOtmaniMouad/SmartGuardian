"""Publie les mesures simulées vers le broker MQTT (un topic par capteur)."""
import json
import time

import paho.mqtt.client as mqtt

from src import config
from src.simulator import Simulator


def build_messages(data):
    """Transforme une mesure complète en liste (topic, payload JSON)."""
    child = data["child_id"]
    ts = data["timestamp"]

    parts = {
        "gps": data["gps"],
        "movement": data["movement"],
        "temperature": {"value": data["temperature"], "unit": "C"},
        "humidity": {"value": data["humidity"], "unit": "%"},
        "sos": data["sos"],
    }

    messages = []
    for name, value in parts.items():
        payload = {"child_id": child, "timestamp": ts, **value}
        messages.append((config.topic(child, name),
                         json.dumps(payload, ensure_ascii=False)))
    return messages


def main():
    simulator = Simulator(config.CHILD_ID)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"sg-publisher-{config.CHILD_ID}")

    try:
        client.connect(config.BROKER_HOST, config.BROKER_PORT, keepalive=60)
    except OSError as error:
        print(f"Impossible de joindre le broker {config.BROKER_HOST}:"
              f"{config.BROKER_PORT} -> {error}")
        print("Vérifie que Mosquitto est démarré (voir README).")
        return

    client.loop_start()
    print("=" * 60)
    print(f"  PUBLISHER - broker {config.BROKER_HOST}:{config.BROKER_PORT}")
    print("=" * 60)

    try:
        while True:
            data = simulator.measure()
            for topic, payload in build_messages(data):
                client.publish(topic, payload, qos=config.QOS)
                print(f"[PUB] {topic} -> {payload}")
            print()
            time.sleep(config.PUBLISH_INTERVAL)
    except KeyboardInterrupt:
        print("\nPublisher arrêté par l'utilisateur.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
