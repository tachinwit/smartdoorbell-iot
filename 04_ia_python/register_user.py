  
import cv2
from pathlib import Path
import re

NB_PHOTOS = 5
KNOWN_FACES_DIR = Path("known_faces")

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


def register_user():

    print("===== SMART DOORBELL : REGISTER USER =====")

    name = input("Entrez le nom de la personne : ").strip()

    if not name:
        print("Erreur : le nom ne peut pas etre vide.")
        return

    folder_name = re.sub(r'[<>:"/\\|?*]', "_", name)

    user_folder = KNOWN_FACES_DIR / folder_name
    user_folder.mkdir(parents=True, exist_ok=True)

    # Ouvrir la webcam avec DirectShow sur Windows
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("Erreur : impossible d'ouvrir la webcam.")
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    photo_count = 0

    print("\nWebcam active !")
    print("Placez votre visage devant la camera.")
    print("Appuyez sur ESPACE pour capturer une photo.")
    print("Appuyez sur Q pour quitter.\n")

    while photo_count < NB_PHOTOS:

        ret, frame = camera.read()

        if not ret:
            print("Erreur lors de la lecture de la webcam.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(80, 80)
        )

        for (x, y, w, h) in faces:
            cv2.rectangle(
                frame,
                (x, y),
                (x + w, y + h),
                (0, 255, 0),
                2
            )

        cv2.putText(
            frame,
            f"Photos: {photo_count}/{NB_PHOTOS}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        cv2.imshow("Smart Doorbell - Registration", frame)

        key = cv2.waitKey(30) & 0xFF

        if key == 32:
           print("ESPACE detecte !")

        if key == 32:

            if len(faces) == 0:
                print("Aucun visage detecte. Reessayez.")
                continue

            if len(faces) > 1:
                print("Plusieurs visages detectes. Gardez une seule personne.")
                continue

            x, y, w, h = faces[0]

            face_image = frame[y:y+h, x:x+w]

            photo_count += 1

            photo_path = user_folder / f"photo_{photo_count}.jpg"

            cv2.imwrite(str(photo_path), face_image)

            print(f"Photo {photo_count}/{NB_PHOTOS} enregistree !")

        elif key == ord('q'):
            print("Enregistrement interrompu.")
            break

    camera.release()
    cv2.destroyAllWindows()

    if photo_count == NB_PHOTOS:
        print(f"\nUtilisateur {name} enregistre avec succes !")
        print(f"Photos sauvegardees dans : {user_folder}")
    else:
        print(f"\nEnregistrement incomplet : {photo_count}/{NB_PHOTOS} photos.")


if __name__ == "__main__":
    register_user()
