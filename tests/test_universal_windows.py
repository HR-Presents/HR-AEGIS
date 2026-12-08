import unittest

from agents.windows.universal import same_window


class UniversalWindowTests(unittest.TestCase):

    def identity(self):
        return {
            "hwnd": 100,
            "class": "ExampleWindow",
            "process": {
                "pid": 200,
                "created": 123.0,
                "executable": "example.exe",
                "application_id": "example",
            },
        }

    def test_matching_identity(self):
        self.assertTrue(
            same_window(self.identity(), self.identity())
        )

    def test_changed_window(self):
        actual = self.identity()
        actual["hwnd"] = 101

        self.assertFalse(
            same_window(self.identity(), actual)
        )

    def test_changed_process(self):
        actual = self.identity()
        actual["process"]["pid"] = 201

        self.assertFalse(
            same_window(self.identity(), actual)
        )

    def test_reused_process_id(self):
        actual = self.identity()
        actual["process"]["created"] = 124.0

        self.assertFalse(
            same_window(self.identity(), actual)
        )

    def test_changed_application(self):
        actual = self.identity()
        actual["process"]["application_id"] = "different"

        self.assertFalse(
            same_window(self.identity(), actual)
        )


if __name__ == "__main__":
    unittest.main()
