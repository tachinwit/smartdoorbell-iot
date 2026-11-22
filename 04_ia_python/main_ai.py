import os
from database import init_db

BASE_DIR = os.path.dirname(__file__)
KNOWN_FACES_DIR = os.path.join(BASE_DIR, "known_faces")
CAPTURES_DIR = os.path.join(BASE_DIR, "captures")

def prepare_directories():
    os.makedirs(KNOWN_FACES_DIR, exist_ok=True)
    os.makedirs(CAPTURES_DIR, exist_ok=True)
    print("[INIT] Dossiers 'known_faces/' et 'captures/' prets.")

def main():
    print("=== Demarrage du Module IA SmartDoorbell ===")
    prepare_directories()
    init_db()

    try:
        from mqtt_handler import start_mqtt_listener
        start_mqtt_listener()
    except ImportError:
        print("[INFO] Architecture prete. En attente du module 'mqtt_handler.py' (Membre 3).")

if __name__ == "__main__":
    main()