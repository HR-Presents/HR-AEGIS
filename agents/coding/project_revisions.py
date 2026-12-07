"""Persistent project revision checkpoints."""

import hashlib
import json
import re

from uuid import uuid4
from datetime import datetime, timezone

from agents.coding.workspace import CodingWorkspace


class ProjectRevisions:

    def __init__(self, workspace):
        self.workspace = workspace

    def checkpoint(self, files):
        revision_id = uuid4().hex

        records = [
            self.workspace.read(path)
            for path in files
        ]

        snapshot = {
            "revision_id": revision_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": records,
        }

        self.workspace.write(
            f"revisions/{revision_id}.json",
            json.dumps(snapshot, ensure_ascii=False),
            None,
        )

        return revision_id

    def load(self, revision_id):
        if not re.fullmatch(r"[a-f0-9]{32}", revision_id):
            raise ValueError("Invalid revision ID")

        record = self.workspace.read(
            f"revisions/{revision_id}.json"
        )

        snapshot = json.loads(record["content"])

        if snapshot["revision_id"] != revision_id:
            raise RuntimeError("Revision identity mismatch")

        for item in snapshot["files"]:
            self.workspace.resolve(item["path"])

            digest = hashlib.sha256(
                item["content"].encode("utf-8")
            ).hexdigest()

            if digest != item["sha256"]:
                raise RuntimeError("Revision integrity mismatch")

        return snapshot

    def restore(self, revision_id, expected_hashes):
        snapshot = self.load(revision_id)

        records = snapshot["files"]

        for item in records:
            current = self.workspace.read(item["path"])

            if current["sha256"] != expected_hashes.get(
                item["path"]
            ):
                raise RuntimeError(
                    "Concurrent modification; restore refused"
                )

        restored = []

        for item in records:
            result = self.workspace.write(
                item["path"],
                item["content"],
                expected_hashes[item["path"]],
            )

            if result["sha256"] != item["sha256"]:
                raise RuntimeError("Restore verification failed")

            restored.append(item["path"])

        return {
            "status": "rolled_back",
            "revision_id": revision_id,
            "files": restored,
        }
