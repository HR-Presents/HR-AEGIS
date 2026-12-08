
import threading


class InterruptionMonitor:
    def __init__(self, detector, callback):
        self.detector = detector
        self.callback = callback
        self.stop = threading.Event()
        self.thread = None
        self.error = None

    def _run(self):
        try:
            while not self.stop.is_set():
                detected = self.detector.wait(
                    self.stop,
                    threshold=0.65,
                    seconds=10,
                )

                if detected and not self.stop.is_set():
                    self.callback()
                    return

        except Exception as exc:
            self.error = type(exc).__name__

    def __enter__(self):
        self.thread = threading.Thread(
            target=self._run,
            name="AEGIS-Interruption",
            daemon=True,
        )
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        if self.thread is not None:
            self.thread.join()
