import json
import logging
import os
import ssl
import time
import uuid
from pathlib import Path

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from database import init_db, log_access
from face_recognizer import verify_visitor

# Chargement des secrets depuis .env à la racine du projet
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / ".env")

BROKER_HOST = os.getenv("MQTT_HOST", "ge11fedf.aka.eu-central-1.emqxsl.com")
BROKER_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_USER = os.getenv("MQTT_USER_IA", "ai_service")
MQTT_PASS = os.getenv("MQTT_PASS_IA", "pythonaiai")

TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach"
TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition"
TOPIC_CMD = "smartdoorbell/uca/home/door/cmd"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        logger.info(f"Connecte en TLS au broker {BROKER_HOST}:{BROKER_PORT}")
        client.subscribe(TOPIC_APPROACH, qos=1)
        logger.info(f"Abonnement demande : {TOPIC_APPROACH}")
    else:
        logger.error(f"Echec connexion MQTT (code={reason_code})")


def on_subscribe(client, userdata, mid, reason_code_list, properties=None):
    logger.info("Abonnement PIR confirme. En attente d'une approche...")


def on_message(client, userdata, msg):
    topic = msg.topic
    raw_payload = msg.payload.decode("utf-8", errors="ignore").strip()

    if topic != TOPIC_APPROACH:
        return

    logger.info(f"Approche PIR detectee : {raw_payload}")

    is_authorized, visitor_name, image_path = verify_visitor()
    image_filename = Path(image_path).name if image_path else None
    status = "authorized" if is_authorized else "unknown"

    # Journalisation SQLite
    log_access(
        visitor_name=visitor_name,
        status=status,
        image_path=image_path,
    )

    # Publication du verdict IA vers le Dashboard et le Jumeau 3D
    rec_payload = json.dumps({
        "visitor": visitor_name,
        "authorized": is_authorized,
        "status": status,
        "image": image_filename,
        "ts": int(time.time()),
    })
    client.publish(TOPIC_RECOGNITION, rec_payload, qos=1)
    logger.info(f"Resultat IA publie : {rec_payload}")

    # Si autorisé, ouverture automatique avec timestamp anti-rejeu
    if is_authorized:
        cmd_payload = json.dumps({
            "action": "OPEN",
            "ts": int(time.time()),
        })
        client.publish(TOPIC_CMD, cmd_payload, qos=1)
        logger.info(f"Commande OPEN envoyee (anti-rejeu ts) : {cmd_payload}")


def start_mqtt_listener():
    init_db()
    logger.info("Base de donnees initialisee.")

    client_id = f"smartdoorbell-ia-{uuid.uuid4().hex[:8]}"
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        clean_session=True,
    )

    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message

    logger.info(f"Connexion securisee a {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("Arret demande par l'utilisateur.")
        client.disconnect()


if __name__ == "__main__":
    start_mqtt_listener()