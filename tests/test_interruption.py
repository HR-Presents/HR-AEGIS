
import threading
import unittest

from voice.interruption import InterruptionMonitor


class InterruptionTests(unittest.TestCase):
    def test_detection_callback(self):
        called = threading.Event()

        class Detector:
            def wait(self, stop, threshold, seconds):
                return True

        with InterruptionMonitor(
            Detector(), called.set
        ):
            self.assertTrue(called.wait(1))

    def test_monitor_shutdown(self):
        called = threading.Event()

        class Detector:
            def wait(self, stop, threshold, seconds):
                stop.wait()
                return False

        with InterruptionMonitor(
            Detector(), called.set
        ) as monitor:
            pass

        self.assertFalse(monitor.thread.is_alive())
        self.assertFalse(called.is_set())

    def test_detector_failure(self):
        class Detector:
            def wait(self, *args, **kwargs):
                raise RuntimeError("Microphone unavailable")

        with InterruptionMonitor(
            Detector(), lambda: None
        ) as monitor:
            monitor.thread.join(1)

        self.assertEqual(
            monitor.error, "RuntimeError"
        )

    def test_callback_once(self):
        calls = []

        class Detector:
            def wait(self, *args, **kwargs):
                return True

        with InterruptionMonitor(
            Detector(), lambda: calls.append(True)
        ) as monitor:
            monitor.thread.join(1)

        self.assertEqual(calls, [True])


if __name__ == "__main__":
    unittest.main()
