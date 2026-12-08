"""Offline Windows OCR with bounded local processing."""

import json
import os
import subprocess
import tempfile
from pathlib import Path


POWERSHELL = (
    Path(os.environ["SystemRoot"])
    / "System32"
    / "WindowsPowerShell"
    / "v1.0"
    / "powershell.exe"
)

SCRIPT = Path(__file__).with_name("native_ocr.ps1")


def recognize(image):
    if not 0 < image.width <= 10000:
        raise ValueError("Unsupported image width")

    if not 0 < image.height <= 10000:
        raise ValueError("Unsupported image height")

    if image.width * image.height > 16000000:
        raise ValueError("Image exceeds processing limit")

    with tempfile.TemporaryDirectory(
        prefix="aegis-ocr-"
    ) as folder:

        path = Path(folder) / "capture.png"
        image.save(path, format="PNG")

        result = subprocess.run(
            [
                str(POWERSHELL),
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(SCRIPT),
                "-ImagePath",
                str(path),
            ],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
            raise RuntimeError(
                "Native OCR failed: " + result.stderr[-500:]
            )

        data = json.loads(result.stdout.strip())

        if not isinstance(data, dict):
            raise ValueError("Invalid OCR result")

        if not isinstance(data.get("text"), str):
            raise ValueError("Invalid OCR text")

        if not isinstance(data.get("lines"), list):
            raise ValueError("Invalid OCR lines")

        return data
