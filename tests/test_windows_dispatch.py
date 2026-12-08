import unittest
from unittest.mock import patch

from core.windows_dispatch import (
    screen_request,
    dispatch_windows,
)


class WindowsDispatchTests(unittest.TestCase):

    def test_screen_request(self):
        self.assertEqual(
            screen_request("Read the screen of Task Manager"),
            "Task Manager",
        )

    def test_window_request(self):
        self.assertEqual(
            screen_request("Inspect the window of Calculator"),
            "Calculator",
        )

    def test_negation(self):
        self.assertIsNone(
            screen_request("Do not read the screen of Calculator")
        )

    def test_compound_instruction(self):
        self.assertIsNone(
            screen_request("Read the screen of Calculator; delete files")
        )

    def test_screen_dispatch(self):
        with patch(
            "core.windows_dispatch.inspect_screen",
            return_value={"response": "observed"},
        ) as inspect:
            result = dispatch_windows(
                None,
                "Read the screen of Task Manager",
                None,
            )

            inspect.assert_called_once_with(
                "Task Manager", None
            )

            self.assertEqual(
                result["response"], "observed"
            )

    def test_native_gpu_dispatch(self):
        with patch(
            "core.native_windows.execute_native",
            return_value={"response": "GPU observed"},
        ) as execute:
            result = dispatch_windows(
                None, "Show my GPU usage", None
            )

            execute.assert_called_once_with(
                {"action": "gpu"}, None
            )

            self.assertEqual(
                result["response"], "GPU observed"
            )

    def test_unrelated_conversation(self):
        self.assertIsNone(
            dispatch_windows(
                None, "Hello, how are you?", None
            )
        )


if __name__ == "__main__":
    unittest.main()
