import logging
import os
import sqlite3
from pathlib import Path

from flask import Flask, jsonify, send_from_directory, abort, url_for, request
from werkzeug.utils import secure_filename

# Chemins des dossiers
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

DB_PATH = PROJECT_DIR / "04_ia_python" / "smartdoorbell.db"
CAPTURES_DIR = PROJECT_DIR / "04_ia_python" / "captures"

ALLOWED_ORIGINS = {
    "http://127.0.0.1:8080",
    "http://localhost:8080",
}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

# Clé API optionnelle (laisser vide en dev local ou définir via variable d'environnement)
API_KEY = os.getenv("SMARTDOORBELL_API_KEY", "")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


# Restriction CORS stricte + en-têtes de sécurité HTTP
@app.after_request
def apply_security_headers(response):
    origin = request.headers.get("Origin")
    if origin in ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


# Vérification optionnelle de la clé API si SMARTDOORBELL_API_KEY est définie
@app.before_request
def verify_api_key():
    if request.method == "OPTIONS" or not API_KEY:
        return None
    if request.path.startswith("/api/"):
        provided_key = request.headers.get("X-API-Key", "")
        if provided_key != API_KEY:
            return jsonify({"error": "Acces non autorise"}), 401
    return None


# Connexion en lecture seule à SQLite
def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database introuvable : {DB_PATH}")

    connection = sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    return connection


# Route : historique des passages
@app.route("/api/logs", methods=["GET"])
def get_logs():
    conn = None
    try:
        conn = get_connection()
        rows = conn.execute("""
            SELECT id, visitor_name, status, image_path, timestamp
            FROM access_logs
            ORDER BY timestamp DESC, id DESC
            LIMIT 100
        """).fetchall()

        logs = []
        for row in rows:
            log = dict(row)
            if log["image_path"]:
                safe_name = secure_filename(Path(log["image_path"]).name)
                log["photo_url"] = (
                    url_for("serve_capture", filename=safe_name)
                    if safe_name
                    else None
                )
            else:
                log["photo_url"] = None

            logs.append(log)

        return jsonify(logs)

    except Exception:
        logger.exception("Erreur lors de la lecture des logs SQLite.")
        return jsonify({"error": "Erreur interne du serveur."}), 500

    finally:
        if conn is not None:
            conn.close()


# Route : liste des utilisateurs autorisés
@app.route("/api/users", methods=["GET"])
def get_users():
    conn = None
    try:
        conn = get_connection()
        rows = conn.execute("""
            SELECT id, name, role, created_at
            FROM users
            ORDER BY name ASC
        """).fetchall()

        return jsonify([dict(row) for row in rows])

    except Exception:
        logger.exception("Erreur lors de la lecture des utilisateurs SQLite.")
        return jsonify({"error": "Erreur interne du serveur."}), 500

    finally:
        if conn is not None:
            conn.close()


# Route : affichage sécurisé des photos archivées
@app.route("/captures/<filename>", methods=["GET"])
def serve_capture(filename):
    if not CAPTURES_DIR.exists():
        abort(404)

    safe_name = secure_filename(filename)
    if not safe_name or Path(safe_name).suffix.lower() not in ALLOWED_EXTENSIONS:
        abort(400)

    target_file = CAPTURES_DIR / safe_name
    if not target_file.is_file():
        abort(404)

    return send_from_directory(CAPTURES_DIR, safe_name)


# Lancement du serveur Flask
if __name__ == "__main__":
    print("Smart Doorbell API securisee demarree !")
    print(f"Database : {DB_PATH}")

    app.run(host="127.0.0.1", port=5000, debug=False)