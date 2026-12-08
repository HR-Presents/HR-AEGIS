
"""Bounded, cancellable adaptive microphone capture."""

import time
import wave
from collections import deque

import numpy as np
import sounddevice as sd


RATE = 16000
BLOCK = 480


class SpeechDetector:
    def __init__(self):
        self.noise_floor = 100.0
        self.preroll = deque(maxlen=10)
        self.frames = []
        self.started = False
        self.voiced_blocks = 0
        self.silent_blocks = 0
        self.total_voiced = 0

    def feed(self, data):
        data = np.asarray(data, dtype=np.int16)
        samples = data.astype(np.float32)
        rms = float(np.sqrt(np.mean(samples ** 2)))

        threshold = max(
            250.0,
            self.noise_floor * 3.0
        )

        voiced = rms > threshold

        if not self.started:
            self.preroll.append(data.copy())

            if voiced:
                self.voiced_blocks += 1
            else:
                self.voiced_blocks = 0
                self.noise_floor = (
                    self.noise_floor * 0.97 +
                    rms * 0.03
                )

            if self.voiced_blocks >= 3:
                self.started = True
                self.total_voiced = self.voiced_blocks
                self.frames.extend(self.preroll)

            return False

        self.frames.append(data.copy())

        if voiced:
            self.total_voiced += 1
            self.silent_blocks = 0
        else:
            self.silent_blocks += 1

        return self.silent_blocks >= 27

    def audio(self):
        if not self.frames or self.total_voiced < 8:
            return None

        return np.concatenate(self.frames)


def listen(
    destination,
    wait_seconds=30,
    max_seconds=20,
    stop_event=None,
    on_audio=None,
):
    if not 1 <= wait_seconds <= 60:
        raise ValueError("Invalid listening timeout")

    if not 1 <= max_seconds <= 30:
        raise ValueError("Invalid recording duration")

    detector = SpeechDetector()
    deadline = time.monotonic() + wait_seconds
    speech_start = None

    with sd.InputStream(
        samplerate=RATE,
        channels=1,
        dtype="int16",
        blocksize=BLOCK,
    ) as stream:

        while True:
            if stop_event is not None and stop_event.is_set():
                return False

            now = time.monotonic()

            if not detector.started and now >= deadline:
                return False

            if speech_start is not None:
                if now - speech_start >= max_seconds:
                    break

            data, overflow = stream.read(BLOCK)

            if overflow:
                raise RuntimeError("Microphone buffer overflow")

            if stop_event is not None and stop_event.is_set():
                return False

            if on_audio is not None:
                on_audio(data, RATE)

            finished = detector.feed(data)

            if detector.started and speech_start is None:
                speech_start = time.monotonic()

            if finished:
                break

    if stop_event is not None and stop_event.is_set():
        return False

    audio = detector.audio()

    if audio is None:
        return False

    with wave.open(str(destination), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(audio.tobytes())

    return True
