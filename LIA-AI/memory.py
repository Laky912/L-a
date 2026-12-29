import sqlite3
from datetime import datetime, timezone
from pathlib import Path

class MemoryStore:
    def __init__(self, database_path: str):
        self.database_path = database_path
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS global_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS channel_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id INTEGER NOT NULL,
                    speaker TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS idx_channel_messages ON channel_messages(channel_id, id)")

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def add_global_fact(self, fact: str, created_by: str):
        fact = fact.strip()
        if not fact:
            return
        with self._connect() as db:
            db.execute(
                "INSERT INTO global_facts(fact, created_by, created_at) VALUES (?, ?, ?)",
                (fact[:1000], created_by[:100], datetime.now(timezone.utc).isoformat())
            )

    def get_global_facts(self, limit: int = 40):
        with self._connect() as db:
            rows = db.execute(
                "SELECT id, fact FROM global_facts ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [f"#{row[0]} {row[1]}" for row in reversed(rows)]

    def delete_global_fact_by_number(self, number: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM global_facts WHERE id = ?", (number,))
            return cursor.rowcount > 0

    def add_message(self, channel_id: int, speaker: str, content: str):
        with self._connect() as db:
            db.execute(
                "INSERT INTO channel_messages(channel_id, speaker, content, created_at) VALUES (?, ?, ?, ?)",
                (channel_id, speaker[:100], content[:4000], datetime.now(timezone.utc).isoformat())
            )
            db.execute("""
                DELETE FROM channel_messages
                WHERE channel_id = ? AND id NOT IN (
                    SELECT id FROM channel_messages WHERE channel_id = ?
                    ORDER BY id DESC LIMIT 30
                )
            """, (channel_id, channel_id))

    def get_recent_messages(self, channel_id: int, limit: int = 12):
        with self._connect() as db:
            rows = db.execute(
                "SELECT speaker, content FROM channel_messages WHERE channel_id = ? ORDER BY id DESC LIMIT ?",
                (channel_id, limit)
            ).fetchall()
        return [{"speaker": row[0], "content": row[1]} for row in reversed(rows)]
