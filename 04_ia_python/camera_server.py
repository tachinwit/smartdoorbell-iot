
from flask import Flask, request, jsonify, render_template_string
import cv2
import numpy as np
import re
from pathlib import Path
from datetime import datetime

from face_recognizer import (
    recognize_visitor,
    detect_faces_in_frame,
    KNOWN_FACES_DIR,
    train_recognizer
)

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = BASE_DIR / "captures"
CAPTURES_DIR.mkdir(exist_ok=True)

# Nombre de photos nécessaires pour l'inscription
PHOTOS_REQUIRED = 10


# PAGE WEBCAM
@app.route("/")
@app.route("/camera")
def camera_page():

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Smart Doorbell - IA Vision</title>
        <style>
            body {
                font-family: Arial;
                text-align: center;
                margin: 25px;
                background: #f4f4f4;
            }
            video {
                width: 90%;
                max-width: 640px;
                border-radius: 10px;
                background: #222;
            }
            button, input {
                padding: 12px;
                margin: 8px;
                font-size: 16px;
            }
            button {
                cursor: pointer;
            }
            #result {
                white-space: pre-wrap;
                background: white;
                padding: 15px;
                max-width: 650px;
                margin: 15px auto;
                text-align: left;
            }
        </style>
    </head>

    <body>
        <h1>Smart Doorbell - IA Vision</h1>

        <video id="video" autoplay playsinline muted></video>
        <canvas id="canvas" hidden></canvas>

        <div>
            <button onclick="startCamera()">Activer la caméra</button>
            <button onclick="captureImage()">Reconnaître le visiteur</button>
        </div>

        <hr>

        <h2>Enregistrer un nouveau visage</h2>

        <p>Nom du dossier :</p>
        <input id="personName" value="Wahiba"
               maxlength="30" placeholder="Nom">

        <br>

        <button onclick="registerFace()">
            Enregistrer 10 photos
        </button>

        <h2>Résultat</h2>
        <pre id="result">En attente...</pre>

        <script>
        const video = document.getElementById("video");
        const canvas = document.getElementById("canvas");
        const output = document.getElementById("result");

        let cameraStream = null;

        async function startCamera() {
            try {
                if (!cameraStream) {
                    cameraStream =
                        await navigator.mediaDevices.getUserMedia({
                            video: true,
                            audio: false
                        });

                    video.srcObject = cameraStream;
                }

                await video.play();
                output.textContent = "Caméra activée !";

            } catch (error) {
                output.textContent =
                    "Erreur caméra : " + error.message;
            }
        }

        function getImageBlob() {
            return new Promise((resolve, reject) => {
                if (!video.videoWidth) {
                    reject(new Error("Caméra non activée"));
                    return;
                }

                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;

                const context = canvas.getContext("2d");
                context.drawImage(video, 0, 0);

                canvas.toBlob(blob => {
                    if (blob) resolve(blob);
                    else reject(new Error("Capture impossible"));
                }, "image/jpeg", 0.9);
            });
        }

        async function captureImage() {
            try {
                const blob = await getImageBlob();
                const formData = new FormData();

                formData.append("image", blob, "visitor.jpg");

                output.textContent = "Reconnaissance en cours...";

                const response = await fetch("/recognize", {
                    method: "POST",
                    body: formData
                });

                const data = await response.json();
                output.textContent =
                    JSON.stringify(data, null, 2);

            } catch (error) {
                output.textContent = "Erreur : " + error.message;
            }
        }

        async function registerFace() {
            const name =
                document.getElementById("personName").value.trim();

            if (!/^[A-Za-z0-9_-]{2,30}$/.test(name)) {
                output.textContent =
                    "Nom invalide : utilisez 2 à 30 lettres, chiffres, _ ou -.";
                return;
            }

            try {
                if (!cameraStream) await startCamera();

                if (!video.videoWidth) {
                    throw new Error("La caméra n'est pas prête.");
                }

                const formData = new FormData();
                formData.append("name", name);

                output.textContent =
                    "Préparation de l'inscription...";

                for (let i = 0; i < 10; i++) {
                    const blob = await getImageBlob();
                    formData.append("images", blob, `photo${i + 1}.jpg`);

                    output.textContent =
                        `Capture ${i + 1}/10 : regarde la caméra et bouge légèrement la tête.`;

                    await new Promise(resolve => setTimeout(resolve, 800));
                }

                output.textContent =
                    "Envoi des photos et vérification...";

                const response = await fetch("/register", {
                    method: "POST",
                    body: formData
                });

                const data = await response.json();

                output.textContent =
                    JSON.stringify(data, null, 2);

            } catch (error) {
                output.textContent = "Erreur : " + error.message;
            }
        }

        window.addEventListener("load", startCamera);
        </script>
    </body>
    </html>
    """)


# RECONNAISSANCE D'UN VISITEUR
@app.route("/recognize", methods=["POST"])
def recognize():

    if "image" not in request.files:
        return jsonify({"error": "Image manquante"}), 400

    image_bytes = request.files["image"].read()
    image_array = np.frombuffer(image_bytes, np.uint8)

    frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if frame is None:
        return jsonify({"error": "Image invalide"}), 400

    image_path = CAPTURES_DIR / "live_capture.jpg"

    if not cv2.imwrite(str(image_path), frame):
        return jsonify({"error": "Erreur sauvegarde"}), 500

    result = recognize_visitor(image_path)

    return jsonify(result)


# INSCRIPTION D'UN NOUVEAU VISAGE
@app.route("/register", methods=["POST"])
def register():

    name = request.form.get("name", "").strip()

    if not re.fullmatch(r"[A-Za-z0-9_-]{2,30}", name):
        return jsonify({"error": "Nom invalide"}), 400

    images = request.files.getlist("images")

    if len(images) != PHOTOS_REQUIRED:
        return jsonify({
            "error": f"Il faut exactement {PHOTOS_REQUIRED} photos."
        }), 400

    person_dir = KNOWN_FACES_DIR / name
    person_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []

    for index, image_file in enumerate(images, start=1):

        image_bytes = image_file.read()
        image_array = np.frombuffer(image_bytes, np.uint8)

        frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({
                "error": f"Photo {index} invalide."
            }), 400

        faces = detect_faces_in_frame(frame)

        if len(faces) != 1:
            return jsonify({
                "error": (
                    f"Photo {index} : un seul visage doit être visible. "
                    f"Visages détectés : {len(faces)}. "
                    "Aucune nouvelle photo n'a été enregistrée."
                )
            }), 400

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output_path = person_dir / f"{name}_{timestamp}_{index}.jpg"

        if not cv2.imwrite(str(output_path), frame):
            return jsonify({
                "error": f"Impossible d'enregistrer la photo {index}."
            }), 500

        saved_files.append(str(output_path))

    # Réentraînement avec toutes les photos enregistrées
    try:
        train_recognizer()
    except Exception as error:
        return jsonify({
            "error": "Photos enregistrées, mais entraînement échoué.",
            "details": str(error),
            "photos": len(saved_files)
        }), 500

    return jsonify({
        "status": "success",
        "name": name,
        "photos_registered": len(saved_files),
        "message": "Inscription terminée et modèle réentraîné."
    })


if __name__ == "__main__":

    print("Smart Doorbell Camera Server démarré")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
