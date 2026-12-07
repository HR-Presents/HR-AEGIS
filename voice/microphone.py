"""Native Windows microphone capture using WinMM."""

import ctypes
import time
from pathlib import Path


def record_audio(destination, seconds=5):
    if not 1 <= seconds <= 30:
        raise ValueError("Recording duration must be 1-30 seconds")

    path = Path(destination).resolve()

    if path.exists():
        raise FileExistsError("Recording destination already exists")

    path.parent.mkdir(parents=True, exist_ok=True)

    mci = ctypes.windll.winmm.mciSendStringW

    def command(value):
        result = mci(value, None, 0, None)

        if result:
            message = ctypes.create_unicode_buffer(512)
            ctypes.windll.winmm.mciGetErrorStringW(
                result, message, len(message)
            )
            raise RuntimeError(message.value)

    command("open new type waveaudio alias aegis_microphone")

    try:
        command(
            "set aegis_microphone time format milliseconds "
            "bitspersample 16 channels 1 samplespersec 16000 "
            "bytespersec 32000 alignment 2"
        )

        print("[LISTENING] Speak now...", flush=True)

        command("record aegis_microphone")

        time.sleep(seconds)

        command("stop aegis_microphone")

        command(f'save aegis_microphone "{path}"')

    finally:
        mci("close aegis_microphone", None, 0, None)

    if not path.is_file() or path.stat().st_size <= 44:
        raise RuntimeError("Microphone recording is empty")

    return path
