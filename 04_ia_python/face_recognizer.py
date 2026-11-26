import cv2
import os
import time
import argparse
import numpy as np

from pathlib import Path
from datetime import datetime

# 1-CONFIGURATION

BASE_DIR = Path(__file__).resolve().parent

KNOWN_FACES_DIR = BASE_DIR / "known_faces"
CAPTURES_DIR = BASE_DIR / "captures"
TEST_IMAGES_DIR = BASE_DIR / "test_images"

KNOWN_FACES_DIR.mkdir(parents=True, exist_ok=True)
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
TEST_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

CASCADE_PATH = (
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

face_detector = cv2.CascadeClassifier(CASCADE_PATH)

CONFIDENCE_THRESHOLD = 60  # Seuil expérimental à calibrer
FACE_SIZE = (200, 200)


# 2-OUTILS

def detect_faces_in_frame(frame):
    """Détecte les visages dans une image."""

    if frame is None or face_detector.empty():
        return []

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(30, 30)
    )

    return faces


def save_capture(image, prefix="visitor"):
    """Enregistre une capture avec un nom unique."""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_path = CAPTURES_DIR / f"{prefix}_{timestamp}.jpg"

    if cv2.imwrite(str(output_path), image):
        return str(output_path)

    return None


# 3-DETECTION SIMPLE

def detect_faces(image_path):
    image = cv2.imread(str(image_path))

    if image is None:
        print("Erreur : impossible de lire l'image.")
        return None

    faces = detect_faces_in_frame(image)

    print("Nombre de visages détectés :", len(faces))

    for (x, y, w, h) in faces:
        cv2.rectangle(
            image,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

    return image


def test_detection(image_path):
    result = detect_faces(image_path)

    if result is None:
        return None

    output_path = save_capture(result, "detection")

    if output_path:
        print("Image enregistrée :", output_path)

    return output_path


# 4-CHARGEMENT DES VISAGES AUTORISES
def load_known_faces():

    training_faces = []
    labels = []
    label_names = {}

    label_id = 0

    for person_path in sorted(KNOWN_FACES_DIR.iterdir()):

        if not person_path.is_dir():
            continue

        valid_person = False

        for image_path in sorted(person_path.iterdir()):

            if image_path.suffix.lower() not in (
                ".jpg", ".jpeg", ".png", ".bmp"
            ):
                continue

            image = cv2.imread(str(image_path))

            if image is None:
                print("Image illisible :", image_path)
                continue

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = detect_faces_in_frame(image)

            if len(faces) == 0:
                print("Aucun visage :", image_path.name)
                continue

            # Garder le visage le plus grand
            x, y, w, h = max(
                faces,
                key=lambda face: face[2] * face[3]
            )

            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, FACE_SIZE)

            training_faces.append(face)
            labels.append(label_id)
            valid_person = True

            print("Photo chargée :", image_path.name)

        if valid_person:
            label_names[label_id] = person_path.name
            label_id += 1

    return training_faces, np.array(labels), label_names


# 5-ENTRAINEMENT LBPH

def train_recognizer():

    if not hasattr(cv2, "face"):
        print("Erreur : installer opencv-contrib-python.")
        return None, {}

    faces, labels, label_names = load_known_faces()

    if len(faces) == 0:
        print("Aucun visage autorisé trouvé.")
        return None, {}

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(faces, labels)

    print("\nEntrainement LBPH terminé.")
    print("Nombre de photos :", len(faces))
    print("Personnes :", label_names)

    return recognizer, label_names


# 6-RECONNAISSANCE D'UNE IMAGE

def recognize_visitor(image_path):

    result = {
        "name": "unknown",
        "status": "unknown",
        "score": None,
        "image": None
    }

    image = cv2.imread(str(image_path))

    if image is None:
        print("Impossible de lire l'image.")
        return result

    recognizer, label_names = train_recognizer()

    if recognizer is None:
        return result

    faces = detect_faces_in_frame(image)

    if len(faces) == 0:
        print("Aucun visage détecté.")
        return result

    # Refuser l'identification si plusieurs personnes sont présentes
    if len(faces) != 1:
        print("Plusieurs visages détectés : accès refusé.")
        return result

    x, y, w, h = faces[0]

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    face = gray[y:y+h, x:x+w]
    face = cv2.resize(face, FACE_SIZE)

    label, score = recognizer.predict(face)

    print("Score LBPH :", score)

    if label in label_names and score < CONFIDENCE_THRESHOLD:
        name = label_names[label]
        status = "authorized"
    else:
        name = "unknown"
        status = "unknown"

    color = (0, 255, 0) if status == "authorized" else (0, 0, 255)

    cv2.rectangle(
        image, (x, y), (x+w, y+h), color, 2
    )

    cv2.putText(
        image,
        name,
        (x, max(y - 10, 20)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        color,
        2
    )

    output_path = save_capture(image, "visitor")

    if output_path:
        result = {
            "name": name,
            "status": status,
            "score": float(score),
            "image": output_path
        }

    print("Résultat :", result)
    return result


# 7-ENREGISTREMENT D'UNE PERSONNE

def register_from_webcam(name, number_of_photos=5):

    if not name or name.strip() == "":
        print("Nom invalide.")
        return

    person_dir = KNOWN_FACES_DIR / name.strip()
    person_dir.mkdir(parents=True, exist_ok=True)

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Impossible d'ouvrir la caméra.")
        return

    print("\nEnregistrement :", name)
    print("Placez votre visage devant la caméra.")
    print("Appuyez sur ESPACE pour enregistrer une photo.")
    print("Appuyez sur Q pour quitter.")

    count = 0

    while count < number_of_photos:

        success, frame = camera.read()

        if not success:
            print("Erreur lecture caméra.")
            break

        faces = detect_faces_in_frame(frame)

        for (x, y, w, h) in faces:
            cv2.rectangle(
                frame, (x, y), (x+w, y+h), (0, 255, 0), 2
            )

        cv2.putText(
            frame,
            f"Photos : {count}/{number_of_photos}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        cv2.imshow("Enregistrement", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key == 32:  # ESPACE

            if len(faces) != 1:
                print("Il faut exactement un visage.")
                continue

            x, y, w, h = faces[0]

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, FACE_SIZE)

            count += 1
            photo_path = person_dir / f"photo_{count}.jpg"

            cv2.imwrite(str(photo_path), face)

            print("Photo enregistrée :", photo_path)

    camera.release()
    cv2.destroyAllWindows()

    print(f"Enregistrement terminé : {count} photos.")

# 8-WEBCAM EN DIRECT

def run_webcam():

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Impossible d'ouvrir la caméra.")
        return

    recognizer, label_names = train_recognizer()

    if recognizer is None:
        camera.release()
        return

    print("Webcam active. Appuyez sur Q pour quitter.")
    print("Appuyez sur S pour reconnaître et sauvegarder.")

    while True:

        success, frame = camera.read()

        if not success:
            print("Erreur lecture caméra.")
            break

        faces = detect_faces_in_frame(frame)

        if len(faces) == 1:

            x, y, w, h = faces[0]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, FACE_SIZE)

            label, score = recognizer.predict(face)

            if label in label_names and score < CONFIDENCE_THRESHOLD:
                name = label_names[label]
                color = (0, 255, 0)
            else:
                name = "unknown"
                color = (0, 0, 255)

            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)

            cv2.putText(
                frame,
                f"{name} - {score:.1f}",
                (x, max(y-10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )

        elif len(faces) > 1:
            cv2.putText(
                frame,
                "Plusieurs visages - acces refuse",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 255),
                2
            )

        cv2.imshow("Smart Doorbell - IA Vision", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key == ord("s"):
            if len(faces) == 1:
                image_path = save_capture(frame, "live")
                if image_path:
                    print("Capture sauvegardée :", image_path)
            else:
                print("Capture refusée : un seul visage est requis.")

    camera.release()
    cv2.destroyAllWindows()


# 9-SERVEUR FLASK POUR CHROMEBOOK

def run_server():

    from flask import Flask, request, jsonify, render_template_string

    app = Flask(__name__)

    PAGE = """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>Smart Doorbell - IA Vision</title>
    </head>
    <body>
        <h2>Smart Doorbell - Reconnaissance faciale</h2>

        <video id="video" width="640" height="480"
               autoplay playsinline muted></video>

        <br>
        <button onclick="startCamera()">Activer la caméra</button>
        <button onclick="recognize()">Reconnaître le visiteur</button>

        <pre id="result"></pre>

        <script>
        const video = document.getElementById("video");

        async function startCamera() {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({
                    video: true
                });
                video.srcObject = stream;
            } catch (error) {
                document.getElementById("result").textContent =
                    "Erreur caméra : " + error.message;
            }
        }

        async function recognize() {
            if (!video.srcObject) {
                await startCamera();
            }

            if (!video.srcObject) return;

            const canvas = document.createElement("canvas");
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;

            canvas.getContext("2d").drawImage(video, 0, 0);

            const blob = await new Promise(resolve =>
                canvas.toBlob(resolve, "image/jpeg")
            );

            const form = new FormData();
            form.append("image", blob, "visitor.jpg");

            const response = await fetch("/recognize", {
                method: "POST",
                body: form
            });

            const data = await response.json();

            document.getElementById("result").textContent =
                JSON.stringify(data, null, 2);
        }

        window.addEventListener("load", startCamera);
        </script>
    </body>
    </html>
    """

    @app.route("/")
    @app.route("/camera")
    def camera_page():
        return render_template_string(PAGE)

    @app.route("/recognize", methods=["POST"])
    def recognize_route():

        if "image" not in request.files:
            return jsonify({"status": "unknown", "error": "Image absente"}), 400

        file_bytes = np.frombuffer(
            request.files["image"].read(),
            dtype=np.uint8
        )

        image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({"status": "unknown", "error": "Image invalide"}), 400

        image_path = save_capture(image, "browser")

        if image_path is None:
            return jsonify({"status": "unknown", "error": "Sauvegarde impossible"}), 500

        result = recognize_visitor(image_path)

        return jsonify(result)

    print("Serveur démarré : http://127.0.0.1:5000/camera")
    app.run(host="0.0.0.0", port=5000, debug=False)


def verify_visitor():
    """
    Ouvre la webcam, capture le visiteur, reconnaît son visage
    et retourne :
    (is_authorized, person_name, image_path)
    """

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Erreur : impossible d'ouvrir la caméra.")
        return False, "unknown", None

    frame = None
    deadline = time.time() + 3

    try:
        while time.time() < deadline:
            success, current_frame = camera.read()

            if success and current_frame is not None:
                frame = current_frame

            time.sleep(0.05)

    finally:
        camera.release()

    if frame is None:
        print("Erreur : aucune image capturée.")
        return False, "unknown", None

    image_path = save_capture(frame, prefix="visitor")

    if image_path is None:
        print("Erreur : impossible de sauvegarder l'image.")
        return False, "unknown", None

    result = recognize_visitor(image_path)

    is_authorized = result["status"] == "authorized"
    person_name = result["name"]

    return is_authorized, person_name, image_path



# 10-MENU PRINCIPAL

def main():

    parser = argparse.ArgumentParser(
        description="Smart Doorbell - IA Vision"
    )

    parser.add_argument(
        "mode",
        choices=["test", "register", "webcam", "server"]
    )

    parser.add_argument("--image", type=str)
    parser.add_argument("--name", type=str)
    parser.add_argument("--photos", type=int, default=10)

    args = parser.parse_args()

    if args.mode == "test":

        if not args.image:
            parser.error("Utilisez --image chemin/image.jpg")

        print(recognize_visitor(args.image))

    elif args.mode == "register":

        if not args.name:
            parser.error("Utilisez --name NomPersonne")

        register_from_webcam(args.name, args.photos)

    elif args.mode == "webcam":
        run_webcam()

    elif args.mode == "server":
        run_server()


if __name__ == "__main__":
    main()
