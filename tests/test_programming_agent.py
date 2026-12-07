"""Programming planner and repair tests."""

import json
import tempfile
import unittest

from agents.coding.agent import ProgrammingAgent
from agents.coding.workspace import CodingWorkspace


class FakeInference:
    def __init__(self, responses):
        self.responses = iter(responses)

    def chat(self, messages):
        return {"response": next(self.responses)}


class ProgrammingAgentTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.workspace = CodingWorkspace(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def agent(self, responses):
        return ProgrammingAgent(
            FakeInference(responses),
            self.workspace,
        )

    def test_generate_module(self):
        agent = self.agent([
            json.dumps({
                "filename": "calculator.py",
                "content": "def add(a, b):\n    return a + b\n",
            })
        ])

        result = agent.generate("Create a calculator")

        self.assertEqual(result["status"], "created")
        self.assertTrue(result["syntax_validated"])
        self.assertFalse(result["runtime_tested"])

    def test_repair_invalid_syntax(self):
        agent = self.agent([
            json.dumps({
                "filename": "main.py",
                "content": "def broken(",
            }),
            json.dumps({
                "filename": "main.py",
                "content": "def fixed():\n    return 42\n",
            }),
        ])

        result = agent.generate("Create a function")

        self.assertEqual(result["status"], "created")
        self.assertEqual(len(result["history"]), 2)

    def test_reject_path_escape(self):
        agent = self.agent([
            json.dumps({
                "filename": "../outside.py",
                "content": "print(42)",
            })
        ])

        result = agent.generate(
            "Create a module", max_attempts=1
        )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(self.workspace.inventory(), [])

    def test_reject_invalid_json(self):
        agent = self.agent(["not JSON"])

        result = agent.generate(
            "Create a module", max_attempts=1
        )

        self.assertEqual(result["status"], "failed")

    def test_prevent_overwrite(self):
        self.workspace.write("main.py", "original = True")

        agent = self.agent([
            json.dumps({
                "filename": "main.py",
                "content": "replacement = True",
            })
        ])

        result = agent.generate(
            "Create a module", max_attempts=1
        )

        self.assertEqual(result["status"], "failed")

        self.assertEqual(
            self.workspace.read("main.py")["content"],
            "original = True",
        )


if __name__ == "__main__":
    unittest.main()
