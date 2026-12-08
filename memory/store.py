"""Explicit, bounded, local user memory."""

import re
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from security.confirmation import ConfirmationGate


class MemoryStore:
    def __init__(self, path):
        self.path = Path(path)
        self.confirmation = ConfirmationGate(ttl=60)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(str(self.path), timeout=5)
        try:
            db.execute("PRAGMA secure_delete=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def normalize_key(key):
        key = " ".join(key.casefold().split())

        if not re.fullmatch(r"[a-z][a-z0-9 _-]{0,39}", key):
            raise ValueError("Invalid memory name")

        if re.search(
            r"password|passcode|secret|token|credential|"
            r"api.?key|private.?key|pin\b|credit.?card|"
            r"bank|recovery.?code",
            key,
        ):
            raise ValueError("Sensitive memory prohibited")

        return key

    def save(self, key, value):
        from memory.policy import operational_key

        key = self.normalize_key(key)

        if operational_key(key):
            raise ValueError(
                "Operational readings and authority cannot be saved as memory"
            )

        value = value.strip()

        if not 1 <= len(value) <= 240:
            raise ValueError("Invalid memory length")

        if any(ord(c) < 32 for c in value):
            raise ValueError("Invalid memory content")

        if re.search(
            r"password|passcode|api.?key|private.?key|"
            r"access.?token|bearer\s|recovery.?code",
            value,
            re.IGNORECASE,
        ):
            raise ValueError("Sensitive memory prohibited")

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            count = db.execute(
                "SELECT COUNT(*) FROM memories"
            ).fetchone()[0]

            exists = db.execute(
                "SELECT 1 FROM memories WHERE key=?",
                (key,),
            ).fetchone()

            if count >= 100 and not exists:
                raise ValueError("Memory capacity reached")

            db.execute("""
                INSERT INTO memories(key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value
            """, (key, value))

        return self.get(key) == value

    def get(self, key):
        key = self.normalize_key(key)

        with self.connect() as db:
            row = db.execute(
                "SELECT value FROM memories WHERE key=?",
                (key,),
            ).fetchone()

        return row[0] if row else None

    def list(self):
        with self.connect() as db:
            rows = db.execute(
                "SELECT key,value FROM memories ORDER BY key"
            ).fetchall()

        return dict(rows)

    def forget(self, key):
        key = self.normalize_key(key)

        with self.connect() as db:
            db.execute(
                "DELETE FROM memories WHERE key=?", (key,)
            )

        return self.get(key) is None

    def clear(self):
        with self.connect() as db:
            db.execute("DELETE FROM memories")

        return not self.list()
