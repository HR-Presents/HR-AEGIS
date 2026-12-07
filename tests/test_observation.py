import unittest

from agents.windows.observation_intent import observation_request


class ObservationTests(unittest.TestCase):

    def test_list_apps(self):
        self.assertEqual(
            observation_request("List running applications"),
            {"action": "list"},
        )

    def test_show_windows(self):
        self.assertEqual(
            observation_request("Show open windows"),
            {"action": "list"},
        )

    def test_inspect_calculator(self):
        self.assertEqual(
            observation_request("Inspect Calculator"),
            {
                "action": "inspect",
                "application": "calculator",
            },
        )

    def test_explorer_normalization(self):
        self.assertEqual(
            observation_request(
                "Inspect File Explorer"
            )["application"],
            "explorer",
        )

    def test_negation(self):
        self.assertIsNone(
            observation_request("Do not inspect Notepad")
        )

    def test_unsupported_application(self):
        self.assertIsNone(
            observation_request("Inspect password manager")
        )

    def test_injected_command(self):
        self.assertIsNone(
            observation_request(
                "Inspect Calculator; open cmd"
            )
        )

    def test_general_question(self):
        self.assertIsNone(
            observation_request(
                "How do applications work?"
            )
        )


if __name__ == "__main__":
    unittest.main()
