# SmartDoorbell IoT * Sonnette Connectée Sécurisée & Jumeau Numérique 3D

Système IoT complet combinant simulation embarquée ESP32 (Wokwi), reconnaissance faciale avec anti-spoofing (OpenCV LBPH), supervision Web en temps réel et Jumeau Numérique 3D (Three.js), interconnectés via un broker **EMQX Cloud** chiffré de bout en bout.

## Architecture du Projet

* **`01_firmware_wokwi/`** : Firmware ESP32 (`sketch.ino`) gérant le capteur de mouvement PIR, le servomoteur de serrure, les LEDs d'état et le buzzer via MQTTS (TLS port `8883`).
* **`02_jumeau_3d/`** : Scène interactive Three.js synchronisée en temps réel via WebSockets sécurisés (WSS port `8084`).
* **`03_broker_mqtt/`** : Configuration broker et politique de sécurité MQTT.
* **`04_ia_python/`** : Service IA (`mqtt_handler.py`, `face_recognizer.py`) avec détection de vivacité (anti-spoofing), reconnaissance faciale LBPH et journalisation SQLite (`smartdoorbell.db`).
* **`05_dashboard_app/`** : Centre de contrôle Web (`index.html`, `app.js`, `realtime_alerts.js`) et API REST Flask durcie (`api_logs.py`).

## Sécurité Implémentée

1. **Chiffrement Transport (TLS / WSS) :**
   * Firmware ESP32 et service IA Python connectés en **MQTTS (`8883`)**.
   * Dashboard Web et Jumeau 3D connectés en **WSS (`8084`)**.
2. **Contrôle d'Accès Granulaire (ACL EMQX Cloud — Whitelist) :**
   * `esp32_user` : `Publish` sur `.../approach` | `Subscribe` sur `.../cmd`
   * `ai_service` : `Subscribe` sur `.../approach` | `Publish` sur `.../recognition` et `.../cmd`
   * `dashboard_user` : `Subscribe` sur `smartdoorbell/uca/home/door/#` | `Publish` sur `.../cmd` et `.../approach`
   * Règle globale `All Users` : `Deny` sur `#` par défaut.
3. **Durcissement Applicatif :**
   * Isolation des identifiants dans `.env` et `config.js` (exclus via `.gitignore`).
   * API Flask (`api_logs.py`) limitée à `127.0.0.1`, restriction CORS stricte, validation `secure_filename()` et en-têtes HTTP de sécurité.
   * Vérification anti-spoofing (netteté Laplacienne + détection des yeux) avant validation faciale.

## Lancement Rapide

1. **Installer les dépendances Python :**
   ```bash
   pip install -r 04_ia_python/requirements.txt