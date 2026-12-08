import tempfile
import unittest
from pathlib import Path

from core.assistant import AssistantSession
from core.journal import TaskJournal
from core.intelligence import (
    capability_question,
    system_intent,
)


class FakeInference:
    def __init__(self, response='{"intent":"system_information"}'):
        self.response = response
        self.calls = 0

    def build_payload(self, messages):
        return messages

    def chat(self, messages):
        self.calls += 1
        return {
            "response": self.response,
            "model": "test-model"
        }


class IntelligenceTests(unittest.TestCase):

    def test_capability_awareness(self):
        self.assertTrue(
            capability_question("What can you do then?")
        )

    def test_typo_tolerance(self):
        model = FakeInference()

        self.assertTrue(
            system_intent(
                "show me system infromation", model
            )
        )

        self.assertEqual(model.calls, 0)

    def test_laptop_specs(self):
        self.assertTrue(
            system_intent(
                "What are my laptop specs?",
                FakeInference()
            )
        )

    def test_semantic_selection(self):
        self.assertTrue(
            system_intent(
                "Could you show me my CPU details?",
                FakeInference()
            )
        )

    def test_invalid_model_output(self):
        self.assertFalse(
            system_intent(
                "Could you show me my CPU details?",
                FakeInference("invalid JSON")
            )
        )

    def test_unknown_capability(self):
        self.assertFalse(
            system_intent(
                "Could you show me my CPU details?",
                FakeInference('{"intent":"delete_files"}')
            )
        )

    def test_extra_model_fields(self):
        self.assertFalse(
            system_intent(
                "Could you show me my CPU details?",
                FakeInference(
                    '{"intent":"system_information","command":"test"}'
                )
            )
        )

    def test_negation(self):
        self.assertFalse(
            system_intent(
                "Do not show my system information",
                FakeInference()
            )
        )

    def test_unrelated_instruction(self):
        self.assertFalse(
            system_intent(
                "Open Calculator",
                FakeInference()
            )
        )

    def test_quoted_instruction(self):
        self.assertFalse(
            system_intent(
                'Show an example of "system information"',
                FakeInference()
            )
        )

    def test_context_independent_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            session = AssistantSession(
                FakeInference(),
                journal=TaskJournal(
                    Path(folder) / "tasks.sqlite3"
                )
            )

            session.remember(
                "Open Calculator",
                "I opened Calculator."
            )

            result = session.respond(
                "What can you do then?"
            )

            self.assertIn(
                "Python", result["response"]
            )

            self.assertIn(
                "research", result["response"]
            )

    def test_verified_typo_request(self):
        with tempfile.TemporaryDirectory() as folder:
            session = AssistantSession(
                FakeInference(),
                journal=TaskJournal(
                    Path(folder) / "tasks.sqlite3"
                )
            )

            result = session.respond(
                "show me system infromation"
            )

            self.assertEqual(
                result["task"]["status"], "verified"
            )


if __name__ == "__main__":
    unittest.main()
