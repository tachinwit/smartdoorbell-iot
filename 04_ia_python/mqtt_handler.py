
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
        image_filename = os.path.basename(str(result_image)) if result_image else ""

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

        recognition_payload = {
            "visitor": name,
            "authorized": status == "authorized",
            "score": round(float(score), 2) if score is not None else None,
            "image": image_filename,
        }

        client.publish(
            RECOGNITION_TOPIC,
            json.dumps(recognition_payload),
            qos=1,
        )

        logger.info(
            "Reconnaissance publiee sur %s : %s",
            RECOGNITION_TOPIC,
            recognition_payload,
        )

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
    if reason_code == 0:
        client.subscribe(PIR_TOPIC, qos=1)
        logger.info("Connecte au broker MQTT. Abonne a %s", PIR_TOPIC)
    else:
        logger.error("Connexion MQTT echouee : %s", reason_code)


def on_message(client, userdata, msg):
    """Traiter les messages MQTT recus."""
    if msg.topic != PIR_TOPIC:
        return

    try:
        data = json.loads(msg.payload.decode("utf-8"))
        if data.get("event") == "approach":
            threading.Thread(
                target=process_approach,
                args=(client,),
                daemon=True,
            ).start()
    except Exception:
        logger.exception("Erreur lors du traitement du message MQTT.")


def main():
    init_db()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=CLIENT_ID,
    )

    client.on_connect = on_connect
    client.on_message = on_message

    logger.info("Connexion au broker %s:%s", BROKER_HOST, BROKER_PORT)

    client.connect(BROKER_HOST, BROKER_PORT, 60)
    client.loop_forever()


if __name__ == "__main__":
    main()