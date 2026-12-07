"""Dashboard parent : reçoit les données MQTT et les affiche dans le navigateur."""
import json

import paho.mqtt.client as mqtt

from src import config
from src.alerts.alert_service import ALERTS_FILE
from src.dashboard.state import DashboardState
from src.dashboard.web import create_server

state = DashboardState()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        state.mqtt_connected = True
        client.subscribe(f"{config.TOPIC_ROOT}/+/+", qos=config.QOS)
        print("Connecté au broker MQTT.")
    else:
        print(f"Échec de connexion MQTT : {reason_code}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    state.mqtt_connected = False
    print("Connexion MQTT perdue, nouvelle tentative automatique...")


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")
    if len(parts) != 3 or parts[0] != config.TOPIC_ROOT:
        return
    _, child_id, measure = parts

    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return

    if measure == config.ALERTS_TOPIC_NAME:
        state.add_alert(payload)
    else:
        state.update(child_id, measure, payload)


def main():
    loaded = state.load_alerts(ALERTS_FILE)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="sg-dashboard")
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    # connect_async + loop_start : le dashboard démarre même si le broker est éteint
    # et se reconnecte automatiquement.
    client.connect_async(config.BROKER_HOST, config.BROKER_PORT, keepalive=60)
    client.loop_start()

    httpd = create_server(state, config.DASHBOARD_HOST, config.DASHBOARD_PORT)
    print("=" * 60)
    print("  DASHBOARD PARENT SMARTGUARDIAN")
    print(f"  Ouvre http://{config.DASHBOARD_HOST}:{config.DASHBOARD_PORT} dans ton navigateur")
    print(f"  {loaded} alerte(s) rechargée(s) depuis l'historique")
    print("  Ctrl+C pour arrêter")
    print("=" * 60)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard arrêté par l'utilisateur.")
    finally:
        httpd.server_close()
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
