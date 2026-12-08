import unittest
from types import SimpleNamespace

from voice.quality import (
    assess_segments,
    assess_transcript,
)


def segment(
    text="Open Calculator",
    logprob=-0.2,
    silence=0.1,
    compression=1.2,
):
    return SimpleNamespace(
        text=text,
        avg_logprob=logprob,
        no_speech_prob=silence,
        compression_ratio=compression,
    )


class VoiceQualityTests(unittest.TestCase):

    def test_clear_speech(self):
        result = assess_segments([segment()])
        self.assertEqual(result["quality"], "accepted")
        self.assertEqual(result["text"], "Open Calculator")

    def test_low_probability(self):
        result = assess_segments([
            segment(logprob=-1.5)
        ])
        self.assertEqual(result["quality"], "uncertain")

    def test_background_silence(self):
        result = assess_segments([
            segment(silence=0.9)
        ])
        self.assertEqual(result["quality"], "uncertain")

    def test_repetition_metric(self):
        result = assess_segments([
            segment(compression=3.0)
        ])
        self.assertEqual(result["quality"], "uncertain")

    def test_partial_command_rejected(self):
        result = assess_segments([
            segment("Do not", logprob=-1.5),
            segment("Open Calculator"),
        ])
        self.assertEqual(
            assess_transcript(result), "uncertain"
        )

    def test_empty_audio(self):
        result = assess_segments([])
        self.assertEqual(result["quality"], "no_speech")

    def test_repeated_words(self):
        self.assertEqual(
            assess_transcript({
                "text": "open open open open open open"
            }),
            "uncertain",
        )

    def test_invalid_metrics(self):
        result = assess_segments([
            segment(logprob=float("nan"))
        ])
        self.assertEqual(result["quality"], "uncertain")

    def test_normal_conversation(self):
        self.assertEqual(
            assess_transcript({
                "text": "Can you tell me about Python?",
                "quality": "accepted",
            }),
            "accepted",
        )

    def test_oversized_transcript(self):
        self.assertEqual(
            assess_transcript({"text": "x" * 1001}),
            "uncertain",
        )

    def test_uncertain_speech_never_dispatched(self):
        from voice.conversation import VoiceConversation
        from unittest.mock import Mock

        conversation = VoiceConversation.__new__(
            VoiceConversation
        )

        conversation.speech = Mock()
        conversation.session = Mock()

        conversation.speech.transcribe.return_value = {
            "text": "Open Calculator",
            "quality": "uncertain",
        }

        result = conversation.handle_audio("test.wav")

        self.assertEqual(result["status"], "uncertain")
        conversation.session.respond.assert_not_called()

    def test_multiple_clear_segments(self):
        result = assess_segments([
            segment("Hello"),
            segment("How are you"),
        ])

        self.assertEqual(
            result["text"], "Hello How are you"
        )
        self.assertEqual(result["quality"], "accepted")
