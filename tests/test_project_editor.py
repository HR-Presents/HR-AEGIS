import unittest

from agents.coding.project_editor import modification_intent


class ProjectEditorTests(unittest.TestCase):

    def test_valid_request(self):
        self.assertEqual(
            modification_intent(
                "Modify project project-123456789abc "
                "file maths.py: Add input validation"
            ),
            (
                "project-123456789abc",
                "maths.py",
                "Add input validation",
            ),
        )

    def test_absolute_path_rejected(self):
        self.assertIsNone(
            modification_intent(
                "Modify project C:/Windows "
                "file main.py: Change settings"
            )
        )

    def test_traversal_rejected(self):
        self.assertIsNone(
            modification_intent(
                "Modify project project-123456789abc "
                "file ../main.py: Modify"
            )
        )

    def test_unrelated_request(self):
        self.assertIsNone(
            modification_intent("Open Calculator")
        )

    def test_non_python_rejected(self):
        self.assertIsNone(
            modification_intent(
                "Modify project project-123456789abc "
                "file config.json: Modify"
            )
        )
