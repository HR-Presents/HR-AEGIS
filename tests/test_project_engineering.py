import json
import tempfile
import unittest

from pathlib import Path

from agents.coding.project import (
    ProjectEngineer,
    validate_plan,
    validate_source,
    interfaces,
)

from agents.coding.project_intent import project_objective


PLAN = {
    "files": [
        {"path": "maths.py", "purpose": "Arithmetic"},
        {"path": "main.py", "purpose": "Demonstration"},
    ]
}


class FakeInference:

    def __init__(self, responses):
        self.responses = iter(responses)

    def chat(self, messages):
        return {"response": next(self.responses)}


class ProjectTests(unittest.TestCase):

    def test_valid_plan(self):
        self.assertEqual(
            len(validate_plan(json.dumps(PLAN))), 2
        )

    def test_path_traversal(self):
        with self.assertRaises(ValueError):
            validate_plan(json.dumps({
                "files": [
                    {"path": "../bad.py", "purpose": "Bad"},
                    {"path": "main.py", "purpose": "Main"},
                ]
            }))

    def test_duplicate_files(self):
        with self.assertRaises(ValueError):
            validate_plan(json.dumps({
                "files": [PLAN["files"][1]] * 2
            }))

    def test_missing_entrypoint(self):
        with self.assertRaises(ValueError):
            validate_plan(json.dumps({
                "files": [
                    {"path": "a.py", "purpose": "A"},
                    {"path": "b.py", "purpose": "B"},
                ]
            }))

    def test_invalid_syntax(self):
        with self.assertRaises(SyntaxError):
            validate_source(
                '{"content":"def broken("}', "bad.py"
            )

    def test_interfaces(self):
        self.assertIn(
            "def add(a, b)",
            interfaces("def add(a, b): return a + b"),
        )

    def test_intent(self):
        self.assertEqual(
            project_objective(
                "Build a Python project for a calculator"
            ),
            "for a calculator",
        )

    def test_negation(self):
        self.assertIsNone(
            project_objective(
                "Do not build a Python project for me"
            )
        )

    def test_complete_project(self):
        inference = FakeInference([
            json.dumps(PLAN),
            json.dumps({
                "content": "def add(a, b): return a + b\n"
            }),
            json.dumps({
                "content": "from maths import add\nprint(add(2, 3))\n"
            }),
        ])

        with tempfile.TemporaryDirectory() as root:
            result = ProjectEngineer(
                inference, root
            ).create("Build a calculator")

            self.assertEqual(
                result["status"], "project_created"
            )

            self.assertEqual(len(result["files"]), 2)

            self.assertFalse(result["runtime_tested"])

            self.assertTrue(
                (Path(result["path"]) / "manifest.json").exists()
            )

    def test_generation_recovery(self):
        inference = FakeInference([
            json.dumps(PLAN),
            '{"content":"def broken("}',
            json.dumps({
                "content": "def add(a, b): return a + b\n"
            }),
            json.dumps({
                "content": "from maths import add\nprint(add(2, 3))\n"
            }),
        ])

        with tempfile.TemporaryDirectory() as root:
            result = ProjectEngineer(
                inference, root
            ).create("Build a calculator")

            self.assertEqual(
                result["status"], "project_created"
            )

            self.assertTrue(any(
                item["status"] == "validation_failed"
                for item in result["history"]
            ))


if __name__ == "__main__":
    unittest.main()
