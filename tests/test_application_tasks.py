
import unittest

from agents.windows.application_tasks import (
    application_intent,
    resolve_control,
    authorize,
)


class ApplicationTaskTests(unittest.TestCase):

    def test_explicit_navigation(self):
        result = application_intent(
            'In Calculator, expand menu "Navigation"'
        )

        self.assertEqual(
            result["application"], "calculator"
        )

        self.assertEqual(
            result["steps"][0]["operation"], "expand"
        )

    def test_multiple_steps(self):
        result = application_intent(
            'In Notepad, select tab "One" then select tab "Two"'
        )

        self.assertEqual(len(result["steps"]), 2)

    def test_unsupported_application(self):
        self.assertIsNone(
            application_intent(
                'In Chrome, select tab "Example"'
            )
        )

    def test_destructive_action(self):
        self.assertIsNone(
            application_intent(
                'In Notepad, delete item "Document"'
            )
        )

    def test_negated_action(self):
        self.assertIsNone(
            application_intent(
                'In Calculator, do not expand menu "Navigation"'
            )
        )

    def test_exact_control_resolution(self):
        step = {
            "type": "MenuItem",
            "label": "Navigation",
        }

        item = {
            "type": "MenuItem",
            "name": "Navigation",
            "automation_id": "NavigationMenu",
        }

        self.assertEqual(
            resolve_control([item], step), item
        )

    def test_ambiguous_control(self):
        item = {
            "type": "MenuItem",
            "name": "Navigation",
        }

        with self.assertRaises(RuntimeError):
            resolve_control(
                [item, item],
                {"type": "MenuItem", "label": "Navigation"}
            )

    def test_unapproved_control(self):
        with self.assertRaises(PermissionError):
            authorize(
                "notepad",
                {"operation": "select"},
                {
                    "type": "TabItem",
                    "automation_id": "unknown",
                },
            )

    def test_label_does_not_grant_authority(self):
        with self.assertRaises(PermissionError):
            authorize(
                "calculator",
                {"operation": "expand"},
                {
                    "type": "MenuItem",
                    "automation_id": "unknown",
                    "name": "Navigation",
                },
            )
