import json
import unittest
import tempfile

from pathlib import Path
from core.assistant import AssistantSession
from core.journal import TaskJournal
from core.semantic import (
    normalize_instruction,
    select_capability,
    validate_selection,
)


class FakeInference:
    def __init__(self, capability="system_information"):
        self.capability = capability

    def chat(self, messages):
        return {
            "response": json.dumps({
                "capability": self.capability
            })
        }


class SemanticTests(unittest.TestCase):

    def test_voice_normalization(self):
        self.assertEqual(
            normalize_instruction(
                "Hey, show me my systems information."
            ),
            "show me my system information.",
        )

    def test_original_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            session = AssistantSession(
                FakeInference(),
                journal=TaskJournal(
                    Path(folder) / "tasks.sqlite3"
                ),
            )

            result = session.respond(
                "Hey, show me my systems information."
            )

            self.assertEqual(
                result["task"]["status"], "verified"
            )

    def test_semantic_selection(self):
        self.assertEqual(
            select_capability(
                "Could you describe my actual computer?",
                FakeInference(),
            ),
            "system_information",
        )

    def test_unknown_capability(self):
        with self.assertRaises(ValueError):
            validate_selection(
                '{"capability":"execute_shell"}'
            )

    def test_extra_arguments(self):
        with self.assertRaises(ValueError):
            validate_selection(
                '{"capability":"gpu","command":"test"}'
            )

    def test_negation(self):
        self.assertEqual(
            select_capability(
                "Do not inspect my computer",
                FakeInference(),
            ),
            "unsupported",
        )

    def test_general_question(self):
        self.assertEqual(
            select_capability(
                "What is artificial intelligence?",
                FakeInference(),
            ),
            "conversation",
        )

    def test_invalid_model_output(self):
        self.assertEqual(
            select_capability(
                "Show my computer",
                FakeInference("invalid"),
            ),
            "unsupported",
        )


if __name__ == "__main__":
    unittest.main()
