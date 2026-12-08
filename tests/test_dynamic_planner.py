import unittest
from unittest.mock import Mock

from core.dynamic_planner import (
    eligible, validate_plan, plan, execute,
)


class DynamicPlannerTests(unittest.TestCase):

    def test_diagnostic_request(self):
        self.assertTrue(
            eligible("Check my computer resources")
        )

    def test_performance_request(self):
        self.assertTrue(
            eligible("Assess my laptop performance")
        )

    def test_negated_request(self):
        self.assertFalse(
            eligible("Do not check my computer resources")
        )

    def test_unrelated_request(self):
        self.assertFalse(eligible("Open Calculator"))

    def test_mixed_request(self):
        self.assertFalse(
            eligible("Check my computer and delete files")
        )

    def test_valid_plan(self):
        self.assertEqual(
            validate_plan('{"tools":["hardware","gpu"]}'),
            ["hardware", "gpu"],
        )

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            validate_plan('{"tools":["shell"]}')

    def test_duplicate_tool(self):
        with self.assertRaises(ValueError):
            validate_plan('{"tools":["gpu","gpu"]}')

    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            validate_plan(
                '{"tools":["gpu"],"command":"test"}'
            )

    def test_model_planning(self):
        inference = Mock()
        inference.chat.return_value = {
            "response": '{"tools":["hardware","gpu"]}'
        }
        self.assertEqual(
            plan(inference, "Check my computer resources"),
            ["hardware", "gpu"],
        )

    def test_unrelated_execution(self):
        session = Mock()
        self.assertIsNone(execute(session, "Hello"))
        session.inference.chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()
