import json
import unittest

from agents.windows.planner import (
    eligible,
    validate_plan,
    DesktopPlanner,
)


def response(*commands):
    return json.dumps({"commands": list(commands)})


class FakeInference:

    def chat(self, messages):
        return {
            "response": response(
                "Open Calculator",
                "Open Paint",
            )
        }


class PlannerTests(unittest.TestCase):

    def test_valid_plan(self):
        result = validate_plan(
            "Bring up Calculator followed by Paint",
            response("Open Calculator", "Open Paint"),
        )

        self.assertEqual(len(result), 2)

    def test_ai_planner(self):
        result = DesktopPlanner(FakeInference()).propose(
            "Bring up Calculator followed by Paint"
        )

        self.assertEqual(
            result, ["Open Calculator", "Open Paint"]
        )

    def test_unauthorized_application(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                "Open Calculator",
                response("Open Notepad"),
            )

    def test_shell_blocked(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                "Open Calculator",
                response("Open PowerShell"),
            )

    def test_negation(self):
        self.assertFalse(
            eligible("Do not open Calculator")
        )

    def test_conditional(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                "Open Calculator if necessary",
                response("Open Calculator"),
            )

    def test_exact_text(self):
        result = validate_plan(
            'Launch Notepad and write "Hello AEGIS"',
            response('Open Notepad and type "Hello AEGIS"'),
        )

        self.assertEqual(len(result), 1)

    def test_invented_text(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                'Launch Notepad and write "Hello"',
                response('Open Notepad and type "Changed"'),
            )

    def test_arithmetic(self):
        result = validate_plan(
            "Use Windows Calculator to multiply 25 by 12",
            response("Open Calculator and calculate 25 * 12"),
        )

        self.assertEqual(len(result), 1)

    def test_changed_arithmetic(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                "Use Calculator to multiply 25 by 12",
                response("Open Calculator and calculate 25 * 13"),
            )

    def test_duplicate_action(self):
        with self.assertRaises(PermissionError):
            validate_plan(
                "Open Calculator",
                response("Open Calculator", "Open Calculator"),
            )

    def test_general_question(self):
        self.assertFalse(
            eligible("How does Windows Calculator work?")
        )

    def test_invalid_schema(self):
        with self.assertRaises(ValueError):
            validate_plan(
                "Open Calculator",
                '{"actions":[]}',
            )


if __name__ == "__main__":
    unittest.main()
