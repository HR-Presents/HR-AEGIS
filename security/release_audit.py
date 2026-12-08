"""Inspect release staging without modifying its contents."""

import json
import os
import stat
import sys
from pathlib import Path


BLOCKED_DIRECTORIES = frozenset({
    ".git",
    ".runtime",
    ".venv",
    "__pycache__",
    "credentials",
    "secrets",
    "logs",
    "node_modules",
})

BLOCKED_SUFFIXES = (
    ".bak",
    ".pyc",
    ".pyo",
    ".sqlite",
    ".sqlite3",
    ".sqlite-wal",
    ".sqlite-shm",
    ".sqlite3-wal",
    ".sqlite3-shm",
    ".db",
    ".db-wal",
    ".db-shm",
    ".log",
    ".pem",
    ".pfx",
    ".p12",
    ".key",
)

BLOCKED_NAMES = frozenset({
    "credentials.json",
    "secrets.json",
    "personal.sqlite3",
    "tasks.sqlite3",
    "id_rsa",
    "id_ed25519",
})


def is_reparse_point(path):
    metadata = path.lstat()

    return (
        stat.S_ISLNK(metadata.st_mode)
        or bool(
            getattr(
                metadata,
                "st_file_attributes",
                0,
            ) & 1024
        )
    )


def audit_release(root):
    root = Path(root).absolute()

    if not root.is_dir():
        raise ValueError("Release directory does not exist")

    if is_reparse_point(root):
        raise ValueError("Release root is a link")

    findings = []
    count = 0

    def walk_error(error):
        raise error

    for directory, folders, files in os.walk(
        root,
        followlinks=False,
        onerror=walk_error,
    ):
        base = Path(directory)

        for name in list(folders):
            path = base / name
            relative = path.relative_to(root).as_posix()

            if (
                name.casefold() in BLOCKED_DIRECTORIES
                or is_reparse_point(path)
            ):
                findings.append(relative)
                folders.remove(name)

        for name in files:
            count += 1

            path = base / name
            relative = path.relative_to(root).as_posix()
            lower = name.casefold()

            if (
                lower in BLOCKED_NAMES
                or lower == ".env"
                or lower.startswith(".env.")
                or lower.endswith(BLOCKED_SUFFIXES)
                or is_reparse_point(path)
            ):
                findings.append(relative)

    return {
        "status": "passed" if not findings else "blocked",
        "files_scanned": count,
        "findings": sorted(findings),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m security.release_audit RELEASE_ROOT"
        )

    result = audit_release(sys.argv[1])

    print(json.dumps(result, indent=2))

    raise SystemExit(
        0 if result["status"] == "passed" else 1
    )
