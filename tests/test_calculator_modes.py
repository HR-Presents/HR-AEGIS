import unittest
from unittest.mock import Mock, patch

from agents.windows.workflow_intent import (
    calculator_mode,
    workflow_intent,
)

from agents.windows.calculator_modes import (
    unique_control,
    execute_mode,
)


class CalculatorModeTests(unittest.TestCase):

    def test_scientific(self):
        self.assertEqual(
            calculator_mode(
                "Switch Calculator to scientific mode"
            ),
            "Scientific",
        )

    def test_standard(self):
        self.assertEqual(
            calculator_mode(
                "Use standard mode in Calculator"
            ),
            "Standard",
        )

    def test_programmer(self):
        self.assertEqual(
            calculator_mode(
                "Set Calculator to programmer mode"
            ),
            "Programmer",
        )

    def test_date(self):
        self.assertEqual(
            calculator_mode(
                "Switch Calculator to date calculation mode"
            ),
            "Date Calculation",
        )

    def test_negation(self):
        self.assertIsNone(
            calculator_mode(
                "Do not switch Calculator to scientific mode"
            )
        )

    def test_extra_action(self):
        self.assertIsNone(
            calculator_mode(
                "Switch Calculator to scientific mode then delete files"
            )
        )

    def test_unknown_mode(self):
        self.assertIsNone(
            calculator_mode(
                "Switch Calculator to administrator mode"
            )
        )

    def test_workflow_scope(self):
        result = workflow_intent(
            "Switch Calculator to scientific mode"
        )

        self.assertEqual(result["application"], "calculator")
        self.assertEqual(result["workflow"], "calculator_mode")

    def test_disabled_control(self):
        self.assertIsNone(unique_control(
            [{
                "automation_id": "Scientific",
                "type": "ListItem",
                "enabled": False,
            }],
            "Scientific",
            {"ListItem"},
        ))

    def test_ambiguous_control(self):
        element = {
            "automation_id": "Scientific",
            "type": "ListItem",
            "enabled": True,
        }

        with self.assertRaises(RuntimeError):
            unique_control(
                [element, element],
                "Scientific",
                {"ListItem"},
            )

    def test_wrong_application(self):
        with self.assertRaises(PermissionError):
            execute_mode(
                {"application": "notepad", "mode": "Scientific"},
                Mock(),
                {},
            )

    @patch("agents.windows.calculator_modes.guard")
    @patch("agents.windows.calculator_modes.verify_mode")
    def test_already_satisfied(self, verify, guard):
        verify.return_value = True
        session = Mock()

        result = execute_mode(
            {
                "application": "calculator",
                "mode": "Scientific",
            },
            session,
            {},
        )

        self.assertEqual(result["status"], "verified")
        session.invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
