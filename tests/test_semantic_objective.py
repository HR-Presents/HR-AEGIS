import unittest
from unittest.mock import Mock, patch

from core.semantic_objective import (
    eligible,
    validate_plan,
    execute,
)

from core.cancellation import TaskCancelled


class SemanticObjectiveTests(unittest.TestCase):

    def test_slow_computer(self):
        self.assertTrue(
            eligible("Why is my computer so slow?")
        )

    def test_bottleneck(self):
        self.assertTrue(
            eligible("Find the bottleneck in my laptop")
        )

    def test_general_question(self):
        self.assertFalse(
            eligible("Why are computers sometimes slow?")
        )

    def test_negation(self):
        self.assertFalse(
            eligible("Do not diagnose my computer")
        )

    def test_write_request(self):
        self.assertFalse(
            eligible("Change my computer performance settings")
        )

    def test_valid_plan(self):
        self.assertEqual(
            validate_plan('{"tools":["resources","graphics"]}'),
            ["resources", "graphics"],
        )

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            validate_plan('{"tools":["powershell"]}')

    def test_duplicate_tool(self):
        with self.assertRaises(ValueError):
            validate_plan('{"tools":["resources","resources"]}')

    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            validate_plan(
                '{"tools":["resources"],"command":"test"}'
            )

    @patch("core.semantic_objective.dispatch_tool")
    def test_verified_execution(self, dispatch):
        session = Mock()
        session.inference.chat.return_value = {
            "response": '{"tools":["resources"]}'
        }

        dispatch.return_value = (
            {"response": "Observed CPU usage"},
            "completed",
        )

        result = execute(
            session, "Why is my computer slow?"
        )

        self.assertEqual(result["task"]["status"], "completed")
        dispatch.assert_called_once()

    @patch("core.semantic_objective.dispatch_tool")
    def test_invalid_model_fallback(self, dispatch):
        session = Mock()
        session.inference.chat.return_value = {
            "response": '{"tools":["unknown"]}'
        }

        dispatch.return_value = (
            {"response": "Observed"},
            "completed",
        )

        result = execute(
            session, "Why is my computer slow?"
        )

        self.assertTrue(result["task"]["fallback"])
        self.assertEqual(dispatch.call_count, 2)

    @patch("core.semantic_objective.dispatch_tool")
    def test_cancelled_planner(self, dispatch):
        session = Mock()
        session.inference.chat.side_effect = TaskCancelled()

        with self.assertRaises(TaskCancelled):
            execute(session, "Why is my computer slow?")

        dispatch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
