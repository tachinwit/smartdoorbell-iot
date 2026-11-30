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
    """Ouvrir la webcam avec apercu visuel en direct pendant 3s et capturer."""
    logger.info("Ouverture de la webcam...")
    camera = cv2.VideoCapture(0)

    try:
        if not camera.isOpened():
            raise RuntimeError(
                "Impossible d'ouvrir la webcam. "
                "Verifie les autorisations et les autres applications."
            )

        frame = None
        deadline = time.monotonic() + 3.0
        window_name = "Camera SmartDoorbell - Verification en cours"

        while time.monotonic() < deadline:
            success, current_frame = camera.read()
            if success and current_frame is not None:
                frame = current_frame
                preview = current_frame.copy()
                remaining = max(0.0, deadline - time.monotonic())
                cv2.putText(
                    preview,
                    f"Analyse visiteur... {remaining:.1f}s",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 255, 0),
                    2,
                )
                cv2.imshow(window_name, preview)
                cv2.waitKey(1)
            time.sleep(0.03)

        cv2.destroyAllWindows()

        if frame is None:
            raise RuntimeError("La webcam ne fournit aucune image.")

        image_path = save_capture(frame, prefix="pir")
        if image_path is None:
            raise RuntimeError("Impossible d'enregistrer la capture.")

        logger.info("Photo enregistree : %s", image_path)
        return image_path

    finally:
        cv2.destroyAllWindows()
        camera.release()
        logger.info("Webcam liberee.")


processing_lock = threading.Lock()


def process_approach(client):
    """Capturer, reconnaitre, afficher sur Dashboard et decider acces direct ou attente."""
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

        authorized = (status == "authorized")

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
            "visitor": name if authorized else "Visiteur Inconnu",
            "authorized": authorized,
            "score": round(float(score), 2) if score is not None else None,
            "image": image_filename,
        }
        client.publish(RECOGNITION_TOPIC, json.dumps(recognition_payload), qos=1)
        logger.info(
            "Reconnaissance publiee sur %s : %s",
            RECOGNITION_TOPIC,
            recognition_payload,
        )

        if authorized:
            # Acces direct automatique pour les personnes reconnues
            client.publish(CMD_TOPIC, "OPEN", qos=1)
            logger.info("Acces direct : commande OPEN publiee sur %s", CMD_TOPIC)
        else:
            # Visiteur inconnu : on attend la decision de l'utilisateur sur le Dashboard
            logger.info("Visiteur inconnu : en attente de decision manuelle sur le Dashboard.")

    except Exception:
        logger.exception("Erreur pendant le traitement de l'approche.")

    finally:
        processing_lock.release()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        logger.error("Connexion MQTT refusee : %s", reason_code)
        return

    logger.info("Connecte au broker %s:%s", BROKER_HOST, BROKER_PORT)
    result, _ = client.subscribe(PIR_TOPIC, qos=1)
    if result != mqtt.MQTT_ERR_SUCCESS:
        logger.error("Impossible de demander l'abonnement au topic PIR.")
        return

    logger.info("Abonnement demande : %s", PIR_TOPIC)


def on_subscribe(client, userdata, mid, reason_code_list, properties):
    if any(code.is_failure for code in reason_code_list):
        logger.error("Abonnement refuse par le broker.")
        return

    logger.info("Abonnement PIR confirme. En attente d'une approche...")


def on_message(client, userdata, message):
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
        return

    logger.info("Approche PIR valide recue : %s", data)
    process_approach(client)


def start_mqtt_listener():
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