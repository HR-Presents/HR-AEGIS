
import unittest
import threading

from voice.wakeword import WakeGate, WakeDetector


class WakeTests(unittest.TestCase):
    def test_silence(self):
        gate = WakeGate()
        self.assertFalse(any(gate.accept(0) for _ in range(100)))

    def test_consecutive_detection(self):
        gate = WakeGate()
        self.assertFalse(gate.accept(0.4))
        self.assertTrue(gate.accept(0.4))

    def test_high_score(self):
        self.assertTrue(WakeGate().accept(0.8))

    def test_reset(self):
        gate = WakeGate()
        gate.accept(0.4)
        gate.reset()
        self.assertFalse(gate.accept(0.4))

    def test_noise_rejection(self):
        gate = WakeGate()
        for score in [0.4, 0.1] * 20:
            self.assertFalse(gate.accept(score))

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            WakeGate(0.01)

    def test_cancel_before_capture(self):
        class FakeModel:
            def reset(self):
                pass

        detector = WakeDetector.__new__(WakeDetector)
        detector.model = FakeModel()

        stop = threading.Event()
        stop.set()

        self.assertFalse(detector.wait(stop))


if __name__ == "__main__":
    unittest.main()
