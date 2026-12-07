"""Adaptive microphone capture with silence detection."""

import time
import wave
from collections import deque

import numpy as np
import sounddevice as sd


def listen(destination, wait_seconds=30, max_seconds=20):
    rate = 16000
    block = 480
    silence_limit = 30

    frames = []
    preroll = deque(maxlen=10)
    noise_floor = 100.0
    started = False
    speech_blocks = 0
    silent_blocks = 0
    speech_start = None
    deadline = time.monotonic() + wait_seconds

    with sd.InputStream(
        samplerate=rate,
        channels=1,
        dtype="int16",
        blocksize=block,
    ) as stream:

        while True:
            now = time.monotonic()

            if not started and now >= deadline:
                return False

            if started and now - speech_start >= max_seconds:
                break

            data, overflow = stream.read(block)

            if overflow:
                raise RuntimeError("Microphone buffer overflow")

            samples = data.astype(np.float32)
            rms = float(np.sqrt(np.mean(samples ** 2)))

            threshold = max(250.0, noise_floor * 3.0)
            voiced = rms > threshold

            if not started:
                preroll.append(data.copy())

                if voiced:
                    speech_blocks += 1
                else:
                    speech_blocks = 0
                    noise_floor = (
                        noise_floor * 0.97 + rms * 0.03
                    )

                if speech_blocks >= 3:
                    started = True
                    speech_start = time.monotonic()
                    frames.extend(preroll)

                    print("[VOICE DETECTED]", flush=True)

                continue

            frames.append(data.copy())

            if voiced:
                silent_blocks = 0
            else:
                silent_blocks += 1

            if silent_blocks >= silence_limit:
                break

    if not frames:
        return False

    audio = np.concatenate(frames)

    with wave.open(str(destination), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(audio.tobytes())

    return True
