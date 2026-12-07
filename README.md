# SmartGuardian

Système intelligent de sécurité et de suivi pour enfants.

## Avancement

- **D02** - Simulation des capteurs (GPS, mouvement, température, humidité, SOS)
- **D03** - Communication MQTT : un *publisher* envoie les mesures, un *subscriber* les reçoit et les enregistre
- **D04** - Moteur d'alertes : sortie de zone, mouvement brusque, température/humidité élevées, SOS
- **D05** - Dashboard parent (navigateur) : état en direct, carte de la zone, alertes récentes, historique filtrable

## Installation (PowerShell)

```powershell
cd "$HOME\Desktop\SmartGuardian"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si l'activation est bloquée :
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

## D02 - Simulation locale (sans MQTT)

```powershell
python -m src.main
```

## D03 - MQTT

### 1. Installer et démarrer le broker Mosquitto

Télécharger l'installateur Windows sur https://mosquitto.org/download/ puis, dans un **premier terminal** :

```powershell
& "C:\Program Files\mosquitto\mosquitto.exe" -v
```

(En local, Mosquitto 2.x accepte les connexions depuis `localhost` sans configuration.)

### 2. Lancer le subscriber (terminal 2, environnement activé)

```powershell
python -m src.communication.subscriber
```

### 3. Lancer le publisher (terminal 3, environnement activé)

```powershell
python -m src.communication.publisher
```

Les messages apparaissent dans le terminal du subscriber et sont enregistrés dans
`data/received_messages.jsonl`. Arrêt : `Ctrl + C` dans chaque terminal.

### Topics utilisés

| Topic | Contenu |
|---|---|
| `smartguardian/child01/gps` | latitude, longitude |
| `smartguardian/child01/movement` | x, y, z (en g) |
| `smartguardian/child01/temperature` | value, unit (C) |
| `smartguardian/child01/humidity` | value, unit (%) |
| `smartguardian/child01/sos` | activated (true/false) |

### Configuration (variables d'environnement, optionnel)

`SG_BROKER_HOST` (défaut `localhost`), `SG_BROKER_PORT` (`1883`), `SG_CHILD_ID` (`child01`), `SG_INTERVAL` (`2`).

## D04 - Alertes

Un 4e terminal (environnement activé) lance le service d'alertes. Il écoute les capteurs,
applique les règles, affiche les alertes, les enregistre dans `data/alerts.jsonl`
et les republie sur `smartguardian/<enfant>/alerts`.

```powershell
python -m src.alerts.alert_service
```

Ordre conseillé : Mosquitto, alert_service, subscriber, publisher.

| Alerte | Gravité | Règle (modifiable dans `src/config.py`) |
|---|---|---|
| `SOS` | critique | bouton SOS activé (jamais filtrée) |
| `SORTIE_DE_ZONE` | critique | distance au centre > 100 m (formule de haversine) |
| `MOUVEMENT_BRUSQUE` | attention | norme de l'accélération > 3,0 g |
| `TEMPERATURE_ELEVEE` | attention | température > 32 °C |
| `HUMIDITE_ELEVEE` | attention | humidité > 75 % |

Un délai de 10 s (`ALERT_COOLDOWN_S`) évite de répéter la même alerte à chaque mesure.

## D05 - Dashboard parent

Un 5e terminal (environnement activé) lance le dashboard :

```powershell
python -m src.dashboard.server
```

Puis ouvrir **http://127.0.0.1:8000** dans le navigateur (rafraîchissement automatique toutes les 2 s).

Il affiche : le bandeau d'état (alerte récente), la zone, la température, l'humidité, le mouvement et le SOS,
la carte de la zone sécurisée avec le trajet GPS, les alertes récentes et l'historique filtrable par type
(rechargé depuis `data/alerts.jsonl` au démarrage). Aucune bibliothèque supplémentaire n'est nécessaire
(serveur HTTP de la bibliothèque standard, carte dessinée sans service externe).

Ordre conseillé : Mosquitto, alert_service, dashboard, publisher (le subscriber D03 reste optionnel).
Le dashboard est accessible uniquement depuis votre PC (`127.0.0.1`) ; `SG_DASHBOARD_HOST` / `SG_DASHBOARD_PORT` permettent de changer cela.

## Tests

```powershell
python -m unittest discover -s tests -t . -v
```

## Structure

```
SmartGuardian/
├── src/
│   ├── config.py
│   ├── simulator.py
│   ├── main.py
│   ├── sensors/            (gps, movement, temperature, humidity, sos)
│   ├── alerts/
│   │   ├── geofence.py
│   │   ├── engine.py
│   │   └── alert_service.py
│   ├── dashboard/
│   │   ├── state.py
│   │   ├── web.py
│   │   ├── server.py
│   │   └── static/index.html
│   └── communication/
│       ├── publisher.py
│       └── subscriber.py
├── data/                   (received_messages.jsonl, alerts.jsonl générés)
├── tests/
├── docs/
├── requirements.txt
└── README.md
```
