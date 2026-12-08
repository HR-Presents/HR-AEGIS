"""Persistent execution journal with explicit connection cleanup."""

import sqlite3
import json

from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone


class TaskJournal:
    def __init__(self, path=".runtime/tasks.sqlite3"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    capability TEXT NOT NULL,
                    status TEXT NOT NULL,
                    evidence TEXT,
                    updated TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS task_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    capability TEXT NOT NULL,
                    status TEXT NOT NULL,
                    updated TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS task_events_lookup
                ON task_events(task_id, sequence)
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(str(self.path), timeout=5)

        try:
            with db:
                yield db
        finally:
            db.close()

    def record(self, task_id, capability, status, evidence=None):
        with self.connect() as db:
            db.execute("""
                INSERT INTO tasks
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    evidence=excluded.evidence,
                    updated=excluded.updated
            """, (
                task_id,
                capability,
                status,
                json.dumps(evidence or {}, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(),
            ))

            db.execute("""
                INSERT INTO task_events
                    (task_id, capability, status, updated)
                VALUES (?, ?, ?, ?)
            """, (
                task_id,
                capability,
                status,
                datetime.now(timezone.utc).isoformat(),
            ))

    def events(self, task_id, limit=100):
        limit = max(1, min(int(limit), 1000))

        with self.connect() as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT * FROM task_events
                WHERE task_id = ?
                ORDER BY sequence DESC
                LIMIT ?
            """, (task_id, limit)).fetchall()

        return [dict(row) for row in reversed(rows)]

    def recover_interrupted(self):
        timestamp = datetime.now(timezone.utc).isoformat()

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")

            rows = db.execute("""
                SELECT id, capability, status
                FROM tasks
                WHERE status IN ('planned', 'executing')
            """).fetchall()

            for task_id, capability, previous in rows:
                db.execute("""
                    UPDATE tasks
                    SET status = ?, updated = ?
                    WHERE id = ?
                """, ("interrupted", timestamp, task_id))

                db.execute("""
                    INSERT INTO task_events
                        (task_id, capability, status, updated)
                    VALUES (?, ?, ?, ?)
                """, (
                    task_id, capability,
                    "interrupted", timestamp,
                ))

        return [
            {
                "task_id": task_id,
                "capability": capability,
                "previous_status": previous,
                "status": "interrupted",
                "automatic_retry": False,
            }
            for task_id, capability, previous in rows
        ]

    def recent(self, limit=20):
        limit = max(1, min(int(limit), 100))

        with self.connect() as db:
            db.row_factory = sqlite3.Row

            rows = db.execute(
                "SELECT * FROM tasks ORDER BY updated DESC LIMIT ?",
                (limit,),
            ).fetchall()

        return [dict(row) for row in rows]
