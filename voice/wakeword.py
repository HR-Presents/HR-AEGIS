
import time
from pathlib import Path


class WakeGate:
    def __init__(self, threshold=0.35):
        if not 0.2 <= threshold <= 0.9:
            raise ValueError("Invalid wake threshold")
        self.threshold = threshold
        self.consecutive = 0

    def accept(self, score):
        if score >= self.threshold:
            self.consecutive += 1
        else:
            self.consecutive = 0

        return (
            score >= 0.75 or
            self.consecutive >= 2
        )

    def reset(self):
        self.consecutive = 0


class WakeDetector:
    """Offline keyword spotting with bounded microphone sessions."""

    def __init__(self):
        from pocketsphinx import Decoder

        self.Decoder = Decoder

    def wait(self, stop_event, threshold=0.35, seconds=20):
        import sounddevice as sd

        if not 1 <= seconds <= 30:
            raise ValueError("Invalid listening duration")

        if not 0.2 <= threshold <= 0.9:
            raise ValueError("Invalid wake threshold")

        if stop_event.is_set():
            return False

        # PocketSphinx thresholds are not neural confidence scores.
        # These are provisional keyword sensitivity settings.
        sensitivity = (
            1e-30 if threshold >= 0.6 else 1e-20
        )

        decoder = self.Decoder(
            keyphrase="hey aegis",
            kws_threshold=sensitivity,
            samprate=16000,
            loglevel="ERROR",
        )

        deadline = time.monotonic() + seconds

        decoder.start_utt()

        try:
            with sd.RawInputStream(
                samplerate=16000,
                channels=1,
                dtype="int16",
                blocksize=1280,
            ) as stream:

                while time.monotonic() < deadline:
                    if stop_event.is_set():
                        return False

                    audio, overflow = stream.read(1280)

                    if stop_event.is_set():
                        return False

                    if overflow:
                        decoder.end_utt()
                        decoder.start_utt()
                        continue

                    decoder.process_raw(
                        bytes(audio), False, False
                    )

                    hypothesis = decoder.hyp()

                    if hypothesis is not None:
                        phrase = hypothesis.hypstr.lower().strip()

                        if phrase == "hey aegis":
                            return not stop_event.is_set()

            return False

        finally:
            decoder.end_utt()
