import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path

from mqtt_handler import start_mqtt_listener

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "smartdoorbell.db"
CAPTURES_DIR = BASE_DIR / "captures"


def cleanup_old_captures(days=7):
    """Purge RGPD : supprime les photos et entrées SQLite vieilles de plus de `days` jours."""
    cutoff_ts = time.time() - (days * 86400)
    cutoff_str = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    deleted_files = 0

    if CAPTURES_DIR.exists():
        for file_path in CAPTURES_DIR.iterdir():
            if file_path.is_file() and file_path.name != ".gitkeep":
                if file_path.stat().st_mtime < cutoff_ts:
                    try:
                        file_path.unlink()
                        deleted_files += 1
                    except OSError as error:
                        print(f"[RGPD] Erreur suppression {file_path.name} : {error}")

    deleted_rows = 0
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.execute(
                "DELETE FROM access_logs WHERE timestamp < ?",
                (cutoff_str,),
            )
            deleted_rows = cursor.rowcount
            conn.commit()
            conn.close()
        except sqlite3.Error as error:
            print(f"[RGPD] Erreur purge SQLite : {error}")

    print(
        f"[RGPD] Purge ({days} jours) : "
        f"{deleted_files} photo(s) et {deleted_rows} log(s) supprime(s)."
    )


if __name__ == "__main__":
    cleanup_old_captures(days=7)
    start_mqtt_listener()