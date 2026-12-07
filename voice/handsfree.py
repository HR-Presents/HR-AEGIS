"""Hands-free local voice development session."""

import os
import tempfile
import time
from pathlib import Path

from runtime.hardware import detect_hardware, select_profile
from runtime.inference import LocalInference
from runtime.service import InferenceService

from voice.engine import SpeechEngine
from voice.listener import listen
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
        raise RuntimeError("Runtime assets missing")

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

        print("\n=== A.E.G.I.S. HANDS-FREE SESSION ===")
        print("Microphone active while listening.")
        print("Say 'stop listening' or press Ctrl+C to exit.")

        speech.speak(
            "Aegis online. I am ready to listen."
        )

        while True:
            with tempfile.TemporaryDirectory(
                prefix="aegis-voice-"
            ) as directory:

                sample = Path(directory) / "input.wav"

                print("\n[LISTENING]", flush=True)

                if not listen(sample):
                    print("[IDLE] No speech detected.")
                    continue

                print("[PROCESSING]", flush=True)

                started = time.perf_counter()
                result = conversation.handle_audio(sample)

                if result["status"] == "stop":
                    speech.speak("Listening stopped.")
                    break

                if result["status"] == "no_speech":
                    continue

                print("YOU:", result["transcription"])
                print("AEGIS:", result["response"])

                print(
                    "Processing seconds:",
                    round(time.perf_counter() - started, 3),
                )

                speech.speak(result["response"][:2000])

    except KeyboardInterrupt:
        print("\n[STOPPED] Voice session ended.")

    finally:
        if inference is not None:
            inference.close()

        service.stop()


if __name__ == "__main__":
    main()
