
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
    def __init__(self):
        import openwakeword
        from openwakeword.model import Model

        root = Path(openwakeword.__file__).parent
        models = list(root.rglob("hey_jarvis_v0.1.onnx"))

        if len(models) != 1:
            raise RuntimeError("Wake-word model unavailable")

        self.model = Model(
            wakeword_models=[str(models[0])],
            inference_framework="onnx",
        )

    def wait(self, stop_event, threshold=0.35, seconds=20):
        import numpy as np
        import sounddevice as sd

        if not 1 <= seconds <= 30:
            raise ValueError("Invalid listening duration")

        gate = WakeGate(threshold)
        self.model.reset()
        deadline = time.monotonic() + seconds

        if stop_event.is_set():
            return False

        with sd.InputStream(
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
                    self.model.reset()
                    gate.reset()
                    continue

                scores = self.model.predict(
                    np.asarray(audio).reshape(-1)
                )

                score = max(
                    (float(v) for v in scores.values()),
                    default=0.0,
                )

                if gate.accept(score):
                    return not stop_event.is_set()

        return False
