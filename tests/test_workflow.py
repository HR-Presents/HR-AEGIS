"""Autonomous programming workflow tests."""

import json
import tempfile
import unittest

from agents.coding.intent import programming_objective
from agents.coding.workflow import ProgrammingWorkflow


class FakeInference:
    def __init__(self):
        self.calls = 0

    def chat(self, messages):
        self.calls += 1

        source = (
            "raise ValueError('failure')"
            if self.calls == 1
            else "print(42)"
        )

        return {
            "response": json.dumps({
                "filename": "main.py",
                "content": source,
            })
        }


class FakeRunner:
    def __init__(self):
        self.calls = 0

    def run(self, source):
        self.calls += 1

        failed = self.calls == 1

        return {
            "status": "failed" if failed else "completed",
            "exit_code": 1 if failed else 0,
            "stderr": "ValueError" if failed else "",
            "stdout": "" if failed else "42",
            "cleanup_confirmed": True,
        }


class WorkflowTests(unittest.TestCase):
    def test_programming_intent(self):
        self.assertIsNotNone(
            programming_objective(
                "Create a Python program that adds numbers"
            )
        )

    def test_negation(self):
        self.assertIsNone(
            programming_objective(
                "Do not create a Python program"
            )
        )

    def test_general_question(self):
        self.assertIsNone(
            programming_objective("What is Python?")
        )

    def test_automatic_repair(self):
        with tempfile.TemporaryDirectory() as root:
            workflow = ProgrammingWorkflow(
                FakeInference(),
                runner=FakeRunner(),
                root=root,
            )

            result = workflow.execute(
                "Create a demonstration"
            )

            self.assertEqual(
                result["status"], "execution_passed"
            )

            self.assertEqual(len(result["history"]), 2)

    def test_attempt_limit(self):
        with tempfile.TemporaryDirectory() as root:
            workflow = ProgrammingWorkflow(
                FakeInference(),
                runner=FakeRunner(),
                root=root,
            )

            result = workflow.execute(
                "Create a demonstration",
                max_attempts=1,
            )

            self.assertEqual(result["status"], "failed")
            self.assertEqual(len(result["history"]), 1)


if __name__ == "__main__":
    unittest.main()
