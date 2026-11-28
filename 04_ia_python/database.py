import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "smartdoorbell.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Table des utilisateurs autorisés
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            role TEXT DEFAULT 'Membre',
            created_at TEXT NOT NULL
        )
    """)

    # Table de l'historique des passages devant la porte
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visitor_name TEXT NOT NULL,
            status TEXT NOT NULL,
            score REAL,
            image_path TEXT,
            timestamp TEXT NOT NULL
        )
    """)

    # Migration : ajouter score aux anciennes bases si nécessaire
    columns = [
        row[1] for row in cursor.execute(
            "PRAGMA table_info(access_logs)"
        ).fetchall()
    ]

    if "score" not in columns:
        cursor.execute(
            "ALTER TABLE access_logs ADD COLUMN score REAL"
        )

    conn.commit()
    conn.close()
    print(f"[DB] Base de donnees initialisee : {DB_PATH}")

def add_user(name: str, role: str = "Membre"):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT OR IGNORE INTO users (name, role, created_at) VALUES (?, ?, ?)",
        (name, role, now)
    )
    conn.commit()
    conn.close()

def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, role, created_at FROM users")
    rows = cursor.fetchall()
    conn.close()
    return rows

def log_access(visitor_name: str, status: str,
               image_path: str = "", score=None):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO access_logs
        (visitor_name, status, score, image_path, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (visitor_name, status, score, image_path, now))

    conn.commit()
    conn.close()

    print(
        f"[DB] Passage enregistre : {visitor_name} | "
        f"Statut : {status} | Score : {score} | {now}"
    )

if __name__ == "__main__":
    init_db()