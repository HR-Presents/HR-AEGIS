"""Interactive local voice conversation development console."""

import os
import tempfile
import time
from pathlib import Path

from runtime.hardware import detect_hardware, select_profile
from runtime.inference import LocalInference
from runtime.service import InferenceService

from voice.engine import SpeechEngine
from voice.microphone import record_audio
from voice.conversation import VoiceConversation


def main():
    source = Path(os.environ["AEGIS_DEV_SOURCE"])

    executables = list(
        (source / "inference-engine").rglob("ollama.exe")
    )

    voices = list(
        (source / "assets").rglob("en_GB-alan-medium.onnx")
    )

    if not executables or not voices:
        raise RuntimeError("Development runtime assets missing")

    profile = select_profile(detect_hardware())

    service = InferenceService(
        executables[0],
        source / "models",
    )

    inference = None

    try:
        service.start()

        inference = LocalInference(profile)

        speech = SpeechEngine(voices[0])

        conversation = VoiceConversation(inference, speech)

        print("\n=== A.E.G.I.S. VOICE CONSOLE ===")
        print("Press Enter to speak.")
        print("Type exit to stop.")
        print("Microphone is inactive between recordings.")

        speech.speak("Aegis online. Ready for your instructions.")

        while True:
            command = input("\nAEGIS > ").strip().lower()

            if command in {"exit", "quit"}:
                break

            if command:
                print("Press Enter to begin recording.")
                continue

            with tempfile.TemporaryDirectory(
                prefix="aegis-voice-"
            ) as directory:

                sample = Path(directory) / "input.wav"

                try:
                    record_audio(sample, seconds=6)

                    print("[PROCESSING]", flush=True)

                    started = time.perf_counter()

                    result = conversation.handle_audio(sample)

                    if result["status"] == "stop":
                        speech.speak("Listening stopped.")
                        break

                    if result["status"] == "no_speech":
                        print("No speech detected.")
                        continue

                    print("\nYOU:", result["transcription"])
                    print("\nAEGIS:", result["response"])

                    print(
                        "\nProcessing seconds:",
                        round(time.perf_counter() - started, 3)
                    )

                    speech.speak(result["response"][:2000])

                except Exception as exc:
                    print(
                        "[VOICE ERROR]",
                        type(exc).__name__,
                        str(exc)
                    )

    finally:
        if inference is not None:
            inference.close()

        service.stop()


if __name__ == "__main__":
    main()

