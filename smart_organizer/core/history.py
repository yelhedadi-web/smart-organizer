import sqlite3
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import uuid


DB_PATH = Path.home() / ".smart_organizer_history.db"


def init_db():
    """Initialise la table d'historique des opérations."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                source_path TEXT NOT NULL,
                destination_path TEXT NOT NULL,
                action_type TEXT NOT NULL, -- 'MOVE', 'RENAME', 'DELETE_DUPLICATE'
                status TEXT NOT NULL -- 'APPLIED', 'ROLLED_BACK'
            )
        """)
        conn.commit()


class HistoryManager:
    def __init__(self):
        init_db()

    def create_session(self) -> str:
        return str(uuid.uuid4())[:8]

    def log_operation(self, session_id: str, source: Path, destination: Path, action_type: str = "MOVE"):
        """Enregistre une opération effectuée sur un fichier."""
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO operations (session_id, timestamp, source_path, destination_path, action_type, status)
                VALUES (?, ?, ?, ?, ?, 'APPLIED')
                """,
                (
                    session_id,
                    datetime.now().isoformat(),
                    str(source.resolve()),
                    str(destination.resolve()),
                    action_type
                )
            )
            conn.commit()

    def get_recent_sessions(self, limit: int = 10) -> List[Dict]:
        """Récupère les sessions récentes."""
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT session_id, timestamp, COUNT(*) as count, status
                FROM operations
                GROUP BY session_id
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,)
            )
            rows = cursor.fetchall()
            return [
                {"session_id": r[0], "timestamp": r[1], "count": r[2], "status": r[3]}
                for r in rows
            ]

    def rollback_session(self, session_id: Optional[str] = None) -> List[Dict]:
        """
        Annule une session complète d'organisation en restaurant les fichiers à leur source.
        Si session_id est None, annule la dernière session appliquée.
        """
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            if not session_id:
                cursor.execute(
                    "SELECT session_id FROM operations WHERE status = 'APPLIED' ORDER BY id DESC LIMIT 1"
                )
                row = cursor.fetchone()
                if not row:
                    return []
                session_id = row[0]

            cursor.execute(
                """
                SELECT id, source_path, destination_path, action_type, status
                FROM operations
                WHERE session_id = ? AND status = 'APPLIED'
                ORDER BY id DESC
                """,
                (session_id,)
            )
            records = cursor.fetchall()
            results = []

            for op_id, src_str, dst_str, action, status in records:
                src = Path(src_str)
                dst = Path(dst_str)
                res = {"id": op_id, "from": dst_str, "to": src_str, "success": False, "error": None}

                try:
                    if dst.exists():
                        src.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(dst), str(src))
                        res["success"] = True
                        cursor.execute("UPDATE operations SET status = 'ROLLED_BACK' WHERE id = ?", (op_id,))
                    else:
                        res["error"] = "Le fichier de destination n'existe plus."
                except Exception as e:
                    res["error"] = str(e)

                results.append(res)

            conn.commit()
            return results
