"""Revision-controlled programming operations."""

from uuid import uuid4


class RevisionManager:
    def __init__(self, workspace):
        self.workspace = workspace
        self.revisions = {}

    def apply(self, path, content, expected_hash=None):
        target = self.workspace.resolve(path)

        previous = (
            self.workspace.read(path)
            if target.exists()
            else None
        )

        result = self.workspace.write(
            path, content, expected_hash
        )

        revision_id = uuid4().hex

        self.revisions[revision_id] = {
            "path": path,
            "previous": previous,
            "current_hash": result["sha256"],
        }

        return {
            "revision_id": revision_id,
            "path": path,
            "sha256": result["sha256"],
            "status": "verified",
        }

    def rollback(self, revision_id):
        revision = self.revisions[revision_id]
        path = revision["path"]

        current = self.workspace.read(path)

        if current["sha256"] != revision["current_hash"]:
            raise RuntimeError(
                "File changed since revision; rollback refused"
            )

        previous = revision["previous"]

        if previous is None:
            self.workspace.resolve(path).unlink()

            if self.workspace.resolve(path).exists():
                raise RuntimeError("Rollback verification failed")

        else:
            restored = self.workspace.write(
                path,
                previous["content"],
                current["sha256"],
            )

            if restored["sha256"] != previous["sha256"]:
                raise RuntimeError("Rollback verification failed")

        del self.revisions[revision_id]

        return {
            "revision_id": revision_id,
            "status": "rolled_back",
        }
