
import unittest
import threading
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np

from voice.listener import SpeechDetector, listen


class ContinuousVoiceTests(unittest.TestCase):

    def setUp(self):
        self.silence = np.zeros((480, 1), dtype=np.int16)
        self.speech = np.full(
            (480, 1), 1500, dtype=np.int16
        )

    def test_silence_does_not_activate(self):
        detector = SpeechDetector()

        for _ in range(100):
            detector.feed(self.silence)

        self.assertFalse(detector.started)
        self.assertIsNone(detector.audio())

    def test_speech_activation(self):
        detector = SpeechDetector()

        for _ in range(3):
            detector.feed(self.speech)

        self.assertTrue(detector.started)

    def test_short_noise_rejected(self):
        detector = SpeechDetector()

        for _ in range(3):
            detector.feed(self.speech)

        for _ in range(27):
            detector.feed(self.silence)

        self.assertIsNone(detector.audio())

    def test_speech_endpoint(self):
        detector = SpeechDetector()

        for _ in range(20):
            detector.feed(self.speech)

        for _ in range(26):
            self.assertFalse(detector.feed(self.silence))

        self.assertTrue(detector.feed(self.silence))
        self.assertIsNotNone(detector.audio())

    def test_preroll_preserved(self):
        detector = SpeechDetector()

        for _ in range(10):
            detector.feed(self.silence)

        for _ in range(8):
            detector.feed(self.speech)

        self.assertGreater(
            len(detector.audio()),
            8 * 480,
        )

    def test_cancelled_capture(self):
        event = threading.Event()
        event.set()

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.wav"

            with patch("voice.listener.sd.InputStream"):
                self.assertFalse(
                    listen(path, stop_event=event)
                )

            self.assertFalse(path.exists())

    def test_invalid_timeout(self):
        with self.assertRaises(ValueError):
            listen("unused.wav", wait_seconds=0)

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            listen("unused.wav", max_seconds=100)
