"""Independent runtime asset resolution."""

import os
from pathlib import Path


def runtime_root():
    override = os.environ.get("AEGIS_RUNTIME_ROOT")

    root = (
        Path(override).expanduser()
        if override
        else Path(os.environ["LOCALAPPDATA"])
        / "HR-Presents"
        / "AEGIS-Development"
    ).resolve()

    if not root.is_dir():
        raise RuntimeError("AEGIS runtime not installed")

    return root


def runtime_assets(root=None):
    root = Path(root or runtime_root()).resolve()

    executables = list(
        (root / "inference-engine").rglob("ollama.exe")
    )

    if len(executables) != 1:
        raise RuntimeError("Invalid inference installation")

    assets = {
        "root": root,
        "executable": executables[0],
        "models": root / "models",
        "whisper": root / "assets" / "whisper" / "base.en",
        "piper": (
            root / "assets" / "models" / "piper"
            / "en_GB-alan-medium.onnx"
        ),
    }

    required = [
        assets["executable"],
        assets["models"],
        assets["whisper"] / "model.bin",
        assets["whisper"] / "config.json",
        assets["whisper"] / "tokenizer.json",
        assets["piper"],
        Path(str(assets["piper"]) + ".json"),
    ]

    for path in required:
        if not path.exists():
            raise RuntimeError(
                "Missing runtime asset: " + str(path)
            )

    return assets
