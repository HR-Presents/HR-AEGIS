import json
import unittest
from unittest.mock import Mock

from core.evidence_reasoning import (
    validate_analysis,
    analyze,
    render_analysis,
)

from core.cancellation import TaskCancelled


def example():
    return {
        "findings": [{
            "text": "Memory pressure may affect performance.",
            "evidence": 1,
            "confidence": "possible",
        }],
        "recommendation": "Check memory usage over time.",
    }


class EvidenceReasoningTests(unittest.TestCase):

    def test_valid_analysis(self):
        data = example()
        self.assertEqual(
            validate_analysis(json.dumps(data), 1),
            data,
        )

    def test_unknown_evidence(self):
        data = example()
        data["findings"][0]["evidence"] = 2

        with self.assertRaises(ValueError):
            validate_analysis(json.dumps(data), 1)

    def test_invalid_confidence(self):
        data = example()
        data["findings"][0]["confidence"] = "guaranteed"

        with self.assertRaises(ValueError):
            validate_analysis(json.dumps(data), 1)

    def test_unknown_fields(self):
        data = example()
        data["command"] = "test"

        with self.assertRaises(ValueError):
            validate_analysis(json.dumps(data), 1)

    def test_empty_evidence(self):
        inference = Mock()

        self.assertIsNone(
            analyze(inference, "Diagnose computer", [])
        )

        inference.chat.assert_not_called()

    def test_valid_inference(self):
        inference = Mock()
        inference.chat.return_value = {
            "response": json.dumps(example())
        }

        result = analyze(
            inference,
            "Why is my computer slow?",
            ["Memory usage is 92 percent"],
        )

        self.assertIsNotNone(result)
        inference.chat.assert_called_once()

    def test_invalid_inference_bounded(self):
        inference = Mock()
        inference.chat.return_value = {
            "response": "invalid"
        }

        self.assertIsNone(
            analyze(inference, "Diagnose", ["CPU usage 10%"])
        )

        self.assertEqual(inference.chat.call_count, 2)

    def test_cancellation(self):
        inference = Mock()
        inference.chat.side_effect = TaskCancelled()

        with self.assertRaises(TaskCancelled):
            analyze(inference, "Diagnose", ["CPU usage 10%"])

    def test_uncertainty_preserved(self):
        text = render_analysis(example())

        self.assertIn("Possible explanation", text)
        self.assertIn("Suggested next check", text)

    def test_no_analysis(self):
        self.assertEqual(render_analysis(None), "")


if __name__ == "__main__":
    unittest.main()
