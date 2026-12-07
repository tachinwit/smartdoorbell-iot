import argparse
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

# 1 - CONFIGURATION
BASE_DIR = Path(__file__).resolve().parent

KNOWN_FACES_DIR = BASE_DIR / "known_faces"
CAPTURES_DIR = BASE_DIR / "captures"
TEST_IMAGES_DIR = BASE_DIR / "test_images"

KNOWN_FACES_DIR.mkdir(parents=True, exist_ok=True)
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
TEST_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

FACE_CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
EYE_CASCADE_PATH = cv2.data.haarcascades + "haarcascade_eye.xml"

face_detector = cv2.CascadeClassifier(FACE_CASCADE_PATH)
eye_detector = cv2.CascadeClassifier(EYE_CASCADE_PATH)

CONFIDENCE_THRESHOLD = 85  # Seuil LBPH (plus bas = plus strict)
FACE_SIZE = (200, 200)


# 2 - OUTILS & ANTI-SPOOFING
def detect_faces_in_frame(frame):
    """Détecte les visages dans une image."""
    if frame is None or face_detector.empty():
        return []

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(30, 30),
    )


def check_liveness_single(face_gray):
    """Vérifie la netteté Laplacienne et la présence d'yeux détectables."""
    if face_gray is None or face_gray.size == 0:
        return False, "Visage invalide"

    laplacian_var = cv2.Laplacian(face_gray, cv2.CV_64F).var()
    if laplacian_var < 35.0:
        return False, f"Image trop floue / ecran detecte (nettete={laplacian_var:.1f})"

    upper_face = face_gray[0:int(face_gray.shape[0] * 0.6), :]
    eyes = eye_detector.detectMultiScale(
        upper_face,
        scaleFactor=1.1,
        minNeighbors=4,
        minSize=(20, 20),
    )
    if len(eyes) < 1:
        return False, "Aucun oeil detecte (spoofing suspecte)"

    return True, "Vivacite validee"


def check_temporal_liveness(frames_gray, face_boxes):
    """Vérifie un mouvement naturel ou un clignement sur une séquence de trames."""
    if len(frames_gray) < 2 or len(face_boxes) < 2:
        return False, "Sequence insuffisante"

    # 1. Variation de position du visage (micro-mouvement naturel d'une personne réelle)
    centers = [(x + w / 2.0, y + h / 2.0) for (x, y, w, h) in face_boxes]
    max_shift = max(
        np.hypot(centers[i][0] - centers[0][0], centers[i][1] - centers[0][1])
        for i in range(1, len(centers))
    )

    # 2. Variation d'intensité dans la zone des yeux (clignement / mouvement oculaire)
    eye_diffs = []
    for i in range(1, len(frames_gray)):
        x0, y0, w0, h0 = face_boxes[i - 1]
        x1, y1, w1, h1 = face_boxes[i]
        roi0 = cv2.resize(frames_gray[i - 1][y0:y0 + int(h0 * 0.5), x0:x0 + w0], (100, 50))
        roi1 = cv2.resize(frames_gray[i][y1:y1 + int(h1 * 0.5), x1:x1 + w1], (100, 50))
        eye_diffs.append(float(np.mean(cv2.absdiff(roi0, roi1))))

    mean_eye_diff = np.mean(eye_diffs) if eye_diffs else 0.0

    if max_shift < 1.5 and mean_eye_diff < 2.2:
        return False, "Image statique detectee (photo/ecran immobile)"

    return True, f"Vivacite temporelle OK (deplacement={max_shift:.1f}px, var_yeux={mean_eye_diff:.1f})"


def save_capture(image, prefix="visitor"):
    """Enregistre une capture horodatée."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_path = CAPTURES_DIR / f"{prefix}_{timestamp}.jpg"
    if cv2.imwrite(str(output_path), image):
        return str(output_path)
    return None


# 3 - ENTRAINEMENT LBPH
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
            if image_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
                continue

            image = cv2.imread(str(image_path))
            if image is None:
                continue

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = detect_faces_in_frame(image)
            if len(faces) == 0:
                continue

            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            face = cv2.resize(gray[y:y + h, x:x + w], FACE_SIZE)

            training_faces.append(face)
            labels.append(label_id)
            valid_person = True

        if valid_person:
            label_names[label_id] = person_path.name
            label_id += 1

    return training_faces, np.array(labels), label_names


def train_recognizer():
    if not hasattr(cv2, "face"):
        print("Erreur : installer opencv-contrib-python.")
        return None, {}

    faces, labels, label_names = load_known_faces()
    if len(faces) == 0:
        print("Aucun visage autorise trouve.")
        return None, {}

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(faces, labels)
    return recognizer, label_names


# 4 - RECONNAISSANCE SUR UNE IMAGE UNIQUE
def recognize_visitor(image_path):
    result = {"name": "unknown", "status": "unknown", "score": None, "image": None}

    image = cv2.imread(str(image_path))
    if image is None:
        return result

    recognizer, label_names = train_recognizer()
    if recognizer is None:
        return result

    faces = detect_faces_in_frame(image)
    if len(faces) == 0:
        return result

    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    face = cv2.resize(gray[y:y + h, x:x + w], FACE_SIZE)

    is_live, live_reason = check_liveness_single(face)
    if not is_live:
        print(f"[ANTI-SPOOFING] Rejet : {live_reason}")
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 165, 255), 2)
        cv2.putText(
            image, "SPOOF SUSPECTE", (x, max(y - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 165, 255), 2
        )
        out = save_capture(image, "spoof")
        return {"name": "unknown", "status": "spoof_detected", "score": None, "image": out}

    label, score = recognizer.predict(face)
    if label in label_names and score < CONFIDENCE_THRESHOLD:
        name = label_names[label]
        status = "authorized"
        color = (0, 255, 0)
    else:
        name = "unknown"
        status = "unknown"
        color = (0, 0, 255)

    cv2.rectangle(image, (x, y), (x + w, y + h), color, 2)
    cv2.putText(
        image, f"{name} ({score:.1f})", (x, max(y - 10, 20)),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2
    )

    output_path = save_capture(image, "visitor")
    if output_path:
        result = {
            "name": name,
            "status": status,
            "score": float(score),
            "image": output_path,
        }
    return result


# 5 - VERIFICATION MULTI-TRAMES (2/3) + VIVACITE TEMPORELLE (APPELÉE PAR MQTT)
def verify_visitor():
    """
    Capture 3 trames espacées de 0.5s, vérifie la vivacité temporelle (mouvement/clignement)
    et exige au moins 2 reconnaissances positives sur 3 avant d'autoriser l'accès.
    Retourne : (is_authorized, person_name, image_path)
    """
    recognizer, label_names = train_recognizer()
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Erreur : impossible d'ouvrir la camera.")
        return False, "unknown", None

    captured_frames = []
    gray_frames = []
    face_boxes = []

    try:
        # Préchauffage rapide du capteur caméra (0.5s)
        warmup_end = time.time() + 0.5
        while time.time() < warmup_end:
            camera.read()
            time.sleep(0.05)

        # Capture de 3 trames espacées de 0.5s
        for idx in range(3):
            success, frame = camera.read()
            if success and frame is not None:
                captured_frames.append(frame.copy())
                faces = detect_faces_in_frame(frame)
                if len(faces) > 0:
                    box = max(faces, key=lambda f: f[2] * f[3])
                    face_boxes.append(box)
                    gray_frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
            if idx < 2:
                time.sleep(0.5)
    finally:
        camera.release()

    if not captured_frames:
        return False, "unknown", None

    best_frame = captured_frames[-1].copy()

    if recognizer is None or len(face_boxes) < 2:
        img_path = save_capture(best_frame, prefix="visitor")
        return False, "unknown", img_path

    # 1. Contrôle anti-spoofing temporel entre les trames
    is_live, live_msg = check_temporal_liveness(gray_frames, face_boxes)
    print(f"[LIVENESS] {live_msg}")
    if not is_live:
        x, y, w, h = face_boxes[-1]
        cv2.rectangle(best_frame, (x, y), (x + w, y + h), (0, 165, 255), 2)
        cv2.putText(
            best_frame, "SPOOF SUSPECTE", (x, max(y - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 165, 255), 2
        )
        img_path = save_capture(best_frame, prefix="spoof")
        return False, "unknown", img_path

    # 2. Validation multi-trames : au moins 2 reconnaissances valides sur 3
    votes = {}
    valid_count = 0
    for gray, (x, y, w, h) in zip(gray_frames, face_boxes):
        face_roi = cv2.resize(gray[y:y + h, x:x + w], FACE_SIZE)
        live_ok, _ = check_liveness_single(face_roi)
        if not live_ok:
            continue
        label, score = recognizer.predict(face_roi)
        if label in label_names and score < CONFIDENCE_THRESHOLD:
            person = label_names[label]
            votes[person] = votes.get(person, 0) + 1
            valid_count += 1

    x, y, w, h = face_boxes[-1]
    if valid_count >= 2 and votes:
        winner = max(votes, key=votes.get)
        if votes[winner] >= 2:
            cv2.rectangle(best_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(
                best_frame, f"{winner} ({votes[winner]}/3)", (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2
            )
            img_path = save_capture(best_frame, prefix="visitor")
            return True, winner, img_path

    cv2.rectangle(best_frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
    cv2.putText(
        best_frame, "unknown", (x, max(y - 10, 20)),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2
    )
    img_path = save_capture(best_frame, prefix="visitor")
    return False, "unknown", img_path


# 6 - ENREGISTREMENT & CLI
def register_from_webcam(name, number_of_photos=5):
    if not name or not name.strip():
        return
    person_dir = KNOWN_FACES_DIR / name.strip()
    person_dir.mkdir(parents=True, exist_ok=True)
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        return

    count = 0
    while count < number_of_photos:
        success, frame = camera.read()
        if not success:
            break
        faces = detect_faces_in_frame(frame)
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(
            frame, f"Photos : {count}/{number_of_photos} (ESPACE)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2
        )
        cv2.imshow("Enregistrement", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == 32 and len(faces) == 1:
            x, y, w, h = faces[0]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            face = cv2.resize(gray[y:y + h, x:x + w], FACE_SIZE)
            count += 1
            cv2.imwrite(str(person_dir / f"photo_{count}.jpg"), face)

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Doorbell - IA Vision")
    parser.add_argument("mode", choices=["test", "register", "verify"])
    parser.add_argument("--image", type=str)
    parser.add_argument("--name", type=str)
    parser.add_argument("--photos", type=int, default=5)
    args = parser.parse_args()

    if args.mode == "test" and args.image:
        print(recognize_visitor(args.image))
    elif args.mode == "register" and args.name:
        register_from_webcam(args.name, args.photos)
    elif args.mode == "verify":
        print(verify_visitor())