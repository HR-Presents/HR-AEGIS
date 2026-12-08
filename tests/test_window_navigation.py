
import unittest
from unittest.mock import patch

from agents.windows.navigation import (
    navigation_intent,
    resolve_window,
    navigate,
    guard,
)


def window(title, executable):
    return {
        "hwnd": 100,
        "title": title,
        "class": "TestWindow",
        "process": {
            "pid": 200,
            "created": 123,
            "executable": executable,
            "application_id": None,
        },
        "foreground": True,
        "minimized": False,
    }


class NavigationTests(unittest.TestCase):

    def test_focus(self):
        self.assertEqual(
            navigation_intent("Switch to Notepad"),
            {"action": "focus", "name": "Notepad"},
        )

    def test_maximize(self):
        self.assertEqual(
            navigation_intent("Maximize Chrome")["action"],
            "maximize",
        )

    def test_negated(self):
        self.assertIsNone(
            navigation_intent("Do not minimize Notepad")
        )

    def test_multiple(self):
        self.assertIsNone(
            navigation_intent(
                "Minimize Notepad and Calculator"
            )
        )

    def test_destructive(self):
        self.assertIsNone(
            navigation_intent("Delete Notepad")
        )

    def test_exact_title(self):
        item = window("Example", "example.exe")

        self.assertEqual(
            resolve_window("Example", [item]),
            item,
        )

    def test_application_alias(self):
        item = window("New tab", "msedge.exe")

        self.assertEqual(
            resolve_window("Edge", [item]),
            item,
        )

    def test_ambiguous_window(self):
        first = window("One", "notepad.exe")
        second = window("Two", "notepad.exe")

        with self.assertRaises(RuntimeError):
            resolve_window(
                "Notepad", [first, second]
            )

    def test_missing_window(self):
        with self.assertRaises(RuntimeError):
            resolve_window("Notepad", [])

    @patch("agents.windows.navigation.check_cancel")
    @patch("agents.windows.navigation.identify_window")
    def test_changed_identity(self, identify, cancel):
        original = window("Example", "example.exe")
        changed = window("Example", "other.exe")

        identify.return_value = changed

        with self.assertRaises(RuntimeError):
            guard(original)

    @patch("agents.windows.navigation.guard")
    @patch("agents.windows.navigation.window_inventory")
    @patch("agents.windows.navigation.state_matches")
    @patch("agents.windows.navigation.win32gui.ShowWindow")
    def test_already_satisfied(
        self, show, state, inventory, check
    ):
        inventory.return_value = [
            window("Notepad", "notepad.exe")
        ]

        state.return_value = True

        result = navigate({
            "action": "minimize",
            "name": "Notepad",
        })

        self.assertEqual(result["status"], "verified")
        show.assert_not_called()

    def test_invalid_action(self):
        with self.assertRaises(PermissionError):
            navigate({
                "action": "delete",
                "name": "Notepad",
            })
