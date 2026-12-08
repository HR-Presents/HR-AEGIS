import unittest

from core.native_windows import native_request
from agents.windows.discovery import resolve_app


class NativeWindowsTests(unittest.TestCase):

    def test_gpu_request(self):
        self.assertEqual(
            native_request("Show my GPU usage")["action"],
            "gpu",
        )

    def test_combined_request(self):
        self.assertEqual(
            native_request(
                "Open Task Manager and show me how much GPU"
            )["action"],
            "task_manager_gpu",
        )

    def test_dynamic_application(self):
        self.assertEqual(
            native_request("Open Adobe Acrobat")["name"],
            "Adobe Acrobat",
        )

    def test_negation(self):
        self.assertIsNone(
            native_request("Do not open Task Manager")
        )

    def test_hypothetical(self):
        self.assertIsNone(
            native_request("If I open Task Manager")
        )

    def test_shell_injection(self):
        self.assertIsNone(
            native_request("Open Paint; whoami")
        )

    def test_exact_resolution(self):
        inventory = [
            {"name": "Camera", "id": "example"}
        ]
        self.assertEqual(
            resolve_app("camera", inventory)["id"],
            "example",
        )

    def test_ambiguous_resolution(self):
        inventory = [
            {"name": "Camera", "id": "one"},
            {"name": "Camera", "id": "two"},
        ]

        with self.assertRaises(ValueError):
            resolve_app("Camera", inventory)

    def test_unknown_application(self):
        with self.assertRaises(ValueError):
            resolve_app("Unknown", [])

    def test_inventory(self):
        self.assertEqual(
            native_request(
                "Show my installed applications"
            )["action"],
            "inventory",
        )

    def test_hardware(self):
        self.assertEqual(
            native_request(
                "Show my hardware usage"
            )["action"],
            "hardware",
        )


if __name__ == "__main__":
    unittest.main()
