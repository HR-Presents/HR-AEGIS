import unittest
from unittest.mock import patch

from agents.windows.autonomous import AutonomousExecutor


class FakeSession:
    def __init__(self):
        self.invocations = 0

    def observe(self):
        return {
            "snapshot_id": "test",
            "elements": [{
                "id": "1",
                "automation_id": "safeButton",
                "type": "Button",
                "name": "Safe",
            }],
        }

    def invoke(self, snapshot_id, element_id, authorized):
        self.invocations += 1
        return {
            "status": "invoked",
            "observation": self.observe(),
        }


class NoInference:
    def chat(self, messages):
        raise AssertionError(
            "Unnecessary inference call"
        )


class AutonomousOptimizationTests(unittest.TestCase):

    @patch("agents.windows.autonomous.check_cancel")
    def test_single_authorized_action(self, cancel):
        session = FakeSession()

        result = AutonomousExecutor(
            NoInference(), session
        ).execute(
            [{
                "objective": "Safe action",
                "allowed": ["safeButton"],
            }],
            lambda: {"verified": True},
        )

        self.assertEqual(result["status"], "verified")
        self.assertEqual(session.invocations, 1)

    @patch("agents.windows.autonomous.check_cancel")
    def test_unauthorized_action(self, cancel):
        session = FakeSession()

        result = AutonomousExecutor(
            NoInference(), session
        ).execute(
            [{
                "objective": "Unknown action",
                "allowed": ["unknownButton"],
            }],
            lambda: {"verified": True},
        )

        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(session.invocations, 0)


if __name__ == "__main__":
    unittest.main()
