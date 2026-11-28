

import sqlite3
from pathlib import Path
#from flask import Flask, jsonify, send_from_directory, abort, url_for

from flask import Flask, jsonify, send_from_directory, abort, url_for, request


# Chemins des dossiers
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

DB_PATH = PROJECT_DIR / "04_ia_python" / "smartdoorbell.db"
CAPTURES_DIR = PROJECT_DIR / "04_ia_python" / "captures"

app = Flask(__name__)
#####-------------------------------------

@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin", "")

    if origin.startswith(("http://127.0.0.1:", "http://localhost:")):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"

    return response
#-------------------------------------------
# Connexion en lecture seule à SQLite
def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database introuvable : {DB_PATH}")

    connection = sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    )
    connection.row_factory = sqlite3.Row
    return connection


# Route : historique des passages
@app.route("/api/logs", methods=["GET"])
def get_logs():
    try:
        conn = get_connection()

        rows = conn.execute("""
            SELECT id, visitor_name, status, image_path, timestamp
            FROM access_logs
            ORDER BY timestamp DESC, id DESC
        """).fetchall()

        logs = []

        for row in rows:
            log = dict(row)

            if log["image_path"]:
                filename = Path(log["image_path"]).name
                log["photo_url"] = url_for(
                    "serve_capture",
                    filename=filename
                )
            else:
                log["photo_url"] = None

            logs.append(log)

        conn.close()
        return jsonify(logs)

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# Route : liste des utilisateurs autorisés
@app.route("/api/users", methods=["GET"])
def get_users():
    try:
        conn = get_connection()

        rows = conn.execute("""
            SELECT id, name, role, created_at
            FROM users
            ORDER BY name ASC
        """).fetchall()

        users = [dict(row) for row in rows]

        conn.close()
        return jsonify(users)

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# Route : affichage des photos archivées
@app.route("/captures/<path:filename>", methods=["GET"])
def serve_capture(filename):
    if not CAPTURES_DIR.exists():
        abort(404)

    return send_from_directory(CAPTURES_DIR, filename)


# Lancement du serveur Flask
if __name__ == "__main__":
    print("Smart Doorbell API demarree !")
    print(f"Database : {DB_PATH}")

    app.run(host="127.0.0.1", port=5000, debug=True)
