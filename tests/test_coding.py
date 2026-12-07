"""Programming workspace security and revision tests."""

import tempfile
import unittest

from agents.coding.workspace import CodingWorkspace
from agents.coding.revisions import RevisionManager


class CodingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.workspace = CodingWorkspace(self.directory.name)
        self.revisions = RevisionManager(self.workspace)

    def tearDown(self):
        self.directory.cleanup()

    def test_create_file(self):
        result = self.workspace.write(
            "src/main.py", "print('Aegis')\n"
        )
        self.assertEqual(
            result["content"], "print('Aegis')\n"
        )

    def test_path_traversal(self):
        with self.assertRaises(PermissionError):
            self.workspace.write("../outside.py", "test")

    def test_absolute_path(self):
        with self.assertRaises(PermissionError):
            self.workspace.write("C:/outside.py", "test")

    def test_reserved_filename(self):
        with self.assertRaises(PermissionError):
            self.workspace.write("CON.txt", "test")

    def test_sensitive_path(self):
        with self.assertRaises(PermissionError):
            self.workspace.write("secrets/token.txt", "test")

    def test_executable_blocked(self):
        with self.assertRaises(PermissionError):
            self.workspace.write("program.exe", "test")

    def test_unapproved_overwrite(self):
        self.workspace.write("main.py", "original")

        with self.assertRaises(RuntimeError):
            self.workspace.write("main.py", "replacement")

    def test_verified_edit(self):
        original = self.workspace.write("main.py", "original")

        result = self.workspace.write(
            "main.py", "updated", original["sha256"]
        )

        self.assertEqual(result["content"], "updated")

    def test_inventory(self):
        self.workspace.write("src/main.py", "test")
        self.assertEqual(
            self.workspace.inventory(), ["src/main.py"]
        )

    def test_creation_rollback(self):
        result = self.revisions.apply("main.py", "test")

        self.revisions.rollback(result["revision_id"])

        self.assertEqual(self.workspace.inventory(), [])

    def test_edit_rollback(self):
        original = self.workspace.write("main.py", "original")

        revision = self.revisions.apply(
            "main.py", "updated", original["sha256"]
        )

        self.revisions.rollback(revision["revision_id"])

        self.assertEqual(
            self.workspace.read("main.py")["content"],
            "original",
        )

    def test_stale_rollback_blocked(self):
        revision = self.revisions.apply("main.py", "first")

        self.workspace.write(
            "main.py", "second", revision["sha256"]
        )

        with self.assertRaises(RuntimeError):
            self.revisions.rollback(revision["revision_id"])


if __name__ == "__main__":
    unittest.main()
