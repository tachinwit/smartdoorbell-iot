import json
import logging
import os
import time
import threading
import uuid

import cv2
import paho.mqtt.client as mqtt

from face_recognizer import save_capture, recognize_visitor
from database import log_access, init_db

BROKER_HOST = os.getenv("MQTT_HOST", "broker.hivemq.com")
BROKER_PORT = int(os.getenv("MQTT_PORT", "1883"))

PIR_TOPIC = "smartdoorbell/uca/home/door/approach"
CMD_TOPIC = "smartdoorbell/uca/home/door/cmd"
RECOGNITION_TOPIC = "smartdoorbell/uca/home/door/recognition"
<<<<<<< HEAD

=======
>>>>>>> 2fb0615 (feat(ia): publish detailed JSON recognition payload over MQTT)

CLIENT_ID = f"smartdoorbell-ia-{uuid.uuid4().hex[:8]}"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def capture_visitor():
    """Capturer une image avec la webcam et retourner son chemin."""

    logger.info("Ouverture de la webcam...")
    camera = cv2.VideoCapture(0)

    try:
        if not camera.isOpened():
            raise RuntimeError(
                "Impossible d'ouvrir la webcam. "
                "Verifie les autorisations et les autres applications."
            )

        frame = None
        deadline = time.monotonic() + 3

        # Lire plusieurs images pour laisser la caméra s'ajuster.
        while time.monotonic() < deadline:
            success, current_frame = camera.read()

            if success and current_frame is not None:
                frame = current_frame

            time.sleep(0.05)

        if frame is None:
            raise RuntimeError("La webcam ne fournit aucune image.")

        image_path = save_capture(frame, prefix="pir")

        if image_path is None:
            raise RuntimeError("Impossible d'enregistrer la capture.")

        logger.info("Photo enregistree : %s", image_path)
        return image_path

    finally:
        camera.release()
        logger.info("Webcam liberee.")


processing_lock = threading.Lock()


def process_approach(client):
    """Capturer, reconnaître, journaliser puis publier la reconnaissance et OPEN/ALARM."""

    if not processing_lock.acquire(blocking=False):
        logger.warning("Traitement deja en cours, evenement ignore.")
        return

    try:
        image_path = capture_visitor()

        logger.info("Lancement de la reconnaissance faciale...")
        result = recognize_visitor(image_path)
        status = result.get("status", "unknown")
        name = result.get("name", "Inconnu")
        score = result.get("score")
        result_image = result.get("image") or image_path
        image_filename = os.path.basename(result_image) if result_image else ""

        logger.info(
            "Resultat reconnaissance : status=%s, name=%s, score=%s",
            status,
            name,
            score,
        )

        try:
            log_access(name, status, result_image)
            logger.info("Passage enregistre dans la base de donnees.")
        except Exception:
            logger.exception("Echec de l'enregistrement en base.")

<<<<<<< HEAD

        image_file = result.get("image") or image_path
        recognition_payload = {
            "visitor": name,
            "authorized": status == "authorized",
            "score": result.get("score"),
            "image": os.path.basename(str(image_file)),
        }
        client.publish(RECOGNITION_TOPIC, json.dumps(recognition_payload), qos=1)
        logger.info("Reconnaissance publiee sur %s : %s", RECOGNITION_TOPIC, recognition_payload)

=======
        recognition_payload = {
            "visitor": name,
            "authorized": (status == "authorized"),
            "score": round(float(score), 2) if score is not None else None,
            "image": image_filename,
        }
        client.publish(RECOGNITION_TOPIC, json.dumps(recognition_payload), qos=1)
        logger.info(
            "Reconnaissance publiee sur %s : %s",
            RECOGNITION_TOPIC,
            recognition_payload,
        )
>>>>>>> 2fb0615 (feat(ia): publish detailed JSON recognition payload over MQTT)

        if status == "authorized":
            command = "OPEN"
        else:
            command = "ALARM"

        client.publish(CMD_TOPIC, command, qos=1)
        logger.info("Commande publiee sur %s : %s", CMD_TOPIC, command)

    except Exception:
        logger.exception("Erreur pendant le traitement de l'approche.")
        client.publish(CMD_TOPIC, "ALARM", qos=1)
        logger.info("Commande ALARM publiee apres erreur.")

    finally:
        processing_lock.release()


def on_connect(client, userdata, flags, reason_code, properties):
    """S'abonner au topic PIR après chaque connexion réussie."""

    if reason_code.is_failure:
        logger.error("Connexion MQTT refusee : %s", reason_code)
        return

    logger.info("Connecte au broker %s:%s", BROKER_HOST, BROKER_PORT)

    result, message_id = client.subscribe(PIR_TOPIC, qos=1)

    if result != mqtt.MQTT_ERR_SUCCESS:
        logger.error("Impossible de demander l'abonnement au topic PIR.")
        return

    logger.info("Abonnement demande : %s", PIR_TOPIC)


def on_subscribe(client, userdata, mid, reason_code_list, properties):
    """Vérifier la réponse du broker à notre abonnement."""

    if any(code.is_failure for code in reason_code_list):
        logger.error("Abonnement refuse par le broker.")
        return

    logger.info("Abonnement PIR confirme. En attente d'une approche...")


def on_message(client, userdata, message):
    """Vérifier les messages reçus du capteur PIR."""

    if message.retain:
        logger.warning("Message conserve ignore.")
        return

    try:
        payload = message.payload.decode("utf-8")
        data = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError):
        logger.warning("Message ignore : contenu JSON invalide.")
        return

    if not isinstance(data, dict):
        logger.warning("Message ignore : un objet JSON est attendu.")
        return

    valid_approach = (
        message.topic == PIR_TOPIC
        and data.get("event") == "approach"
        and data.get("source") == "esp32_pir"
        and type(data.get("status")) is int
        and data["status"] == 1
    )

    if not valid_approach:
        logger.info("Message ignore : ce n'est pas l'approche attendue.")
        return

    logger.info("Approche PIR valide recue : %s", data)
    process_approach(client)


def start_mqtt_listener():
    """Point d'entrée utilisé par main_ai.py."""

    init_db()
    logger.info("Base de donnees initialisee.")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=CLIENT_ID,
        protocol=mqtt.MQTTv311,
    )

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message

    client.reconnect_delay_set(min_delay=1, max_delay=30)

    try:
        logger.info("Connexion a %s:%s...", BROKER_HOST, BROKER_PORT)

        client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=60)
        client.loop_forever(retry_first_connection=True)

    except KeyboardInterrupt:
        logger.info("Arret demande par l'utilisateur.")

    finally:
        client.disconnect()


if __name__ == "__main__":
    start_mqtt_listener()