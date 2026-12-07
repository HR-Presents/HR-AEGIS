"""Controlled programming workspace."""

import os
import re
import stat
import hashlib
import tempfile

from pathlib import Path


ALLOWED_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx",
    ".html", ".css", ".json", ".md",
    ".txt", ".toml", ".yaml", ".yml",
}

MAX_FILE_BYTES = 256 * 1024

BLOCKED_NAMES = {
    ".git", ".env", ".venv", "node_modules",
    "__pycache__", "credentials", "secrets",
}


class CodingWorkspace:
    def __init__(self, root):
        self.root = Path(root).absolute()
        self.root.mkdir(parents=True, exist_ok=True)
        self._check_link(self.root)

    @staticmethod
    def _check_link(path):
        if path.is_symlink():
            raise PermissionError("Symbolic links are blocked")

        if path.exists():
            attributes = getattr(
                path.lstat(), "st_file_attributes", 0
            )

            if attributes & getattr(
                stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024
            ):
                raise PermissionError("Reparse points are blocked")

    def resolve(self, relative):
        if not isinstance(relative, str) or not relative:
            raise ValueError("Invalid file path")

        parts = relative.replace("\\", "/").split("/")

        for part in parts:
            if (
                not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
                or part in {".", ".."}
                or part.startswith(".")
                or part.endswith(".")
                or part.lower() in BLOCKED_NAMES
            ):
                raise PermissionError("Unsafe file path")

            if part.split(".")[0].upper() in {
                "CON", "PRN", "AUX", "NUL",
                *[f"COM{i}" for i in range(1, 10)],
                *[f"LPT{i}" for i in range(1, 10)],
            }:
                raise PermissionError("Reserved Windows filename")

        current = self.root

        for part in parts:
            current = current / part
            self._check_link(current)

        if current.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise PermissionError("Unsupported file type")

        if not current.resolve().is_relative_to(
            self.root.resolve()
        ):
            raise PermissionError("Workspace boundary exceeded")

        return current

    def read(self, relative):
        path = self.resolve(relative)

        if not path.is_file():
            raise FileNotFoundError(relative)

        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("File exceeds size limit")

        data = path.read_bytes()

        return {
            "path": relative,
            "content": data.decode("utf-8"),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    def write(self, relative, content, expected_hash=None):
        if not isinstance(content, str):
            raise ValueError("Invalid file content")

        data = content.encode("utf-8")

        if len(data) > MAX_FILE_BYTES:
            raise ValueError("File exceeds size limit")

        path = self.resolve(relative)

        if path.exists():
            previous = self.read(relative)

            if expected_hash != previous["sha256"]:
                raise RuntimeError("File revision mismatch")
        elif expected_hash is not None:
            raise RuntimeError("Expected file does not exist")

        path.parent.mkdir(parents=True, exist_ok=True)
        path = self.resolve(relative)

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                dir=path.parent,
                delete=False,
            ) as output:
                temporary = Path(output.name)
                output.write(data)
                output.flush()
                os.fsync(output.fileno())

            os.replace(temporary, path)

        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

        result = self.read(relative)

        if result["sha256"] != hashlib.sha256(data).hexdigest():
            raise RuntimeError("File verification failed")

        return result

    def inventory(self):
        files = []

        for directory, folders, names in os.walk(
            self.root, followlinks=False
        ):
            base = Path(directory)

            safe_folders = []

            for name in folders:
                if name.startswith(".") or name.lower() in BLOCKED_NAMES:
                    continue

                try:
                    self._check_link(base / name)
                    safe_folders.append(name)
                except PermissionError:
                    continue

            folders[:] = safe_folders

            for name in names:
                relative = (base / name).relative_to(
                    self.root
                ).as_posix()

                try:
                    path = self.resolve(relative)

                    if path.is_file():
                        files.append(relative)

                except (PermissionError, ValueError):
                    continue

                if len(files) >= 500:
                    return sorted(files)

        return sorted(files)
