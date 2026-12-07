import unittest

from agents.windows.intent import desktop_plan


class DesktopTests(unittest.TestCase):
    def test_launch(self):
        self.assertEqual(
            desktop_plan("Open Calculator"),
            [{"action": "launch", "application": "calculator"}],
        )

    def test_sequence(self):
        plan = desktop_plan(
            "Open Calculator and then Paint"
        )

        self.assertEqual(
            [step["application"] for step in plan],
            ["calculator", "paint"],
        )

    def test_explorer(self):
        self.assertEqual(
            desktop_plan("Open File Explorer")[0]["application"],
            "explorer",
        )

    def test_exact_text(self):
        plan = desktop_plan(
            'Open Notepad and type "Hello AEGIS"'
        )

        self.assertEqual(
            plan[0]["text"], "Hello AEGIS"
        )

    def test_negation(self):
        self.assertIsNone(
            desktop_plan("Do not open Calculator")
        )

    def test_shell_blocked(self):
        self.assertIsNone(
            desktop_plan("Open PowerShell")
        )

    def test_unknown_app(self):
        self.assertIsNone(
            desktop_plan("Open unknown.exe")
        )

    def test_control_characters(self):
        self.assertIsNone(
            desktop_plan("Open Notepad and type a\nb")
        )


if __name__ == "__main__":
    unittest.main()
