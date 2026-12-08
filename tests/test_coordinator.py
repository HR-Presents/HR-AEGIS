import unittest
from unittest.mock import patch, Mock

from core.coordinator import (
    build_plan, coordinate, outcome,
)


class CoordinatorTests(unittest.TestCase):

    def test_single_instruction_unchanged(self):
        self.assertIsNone(build_plan("Open Calculator"))

    def test_cross_agent_plan(self):
        plan = build_plan(
            "Show me my system information, "
            "then open Calculator, "
            "then research Python automation"
        )
        self.assertEqual(
            [s["capability"] for s in plan],
            ["system", "windows", "research"],
        )

    def test_unknown_step(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator, then delete all files"
            )

    def test_negation(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator, then do not open Paint"
            )

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator, then open Calculator"
            )

    def test_project_not_runtime_verified(self):
        result = {
            "project": {
                "status": "project_created",
                "quality": {
                    "status": "created_unexecuted",
                    "runtime_tested": False,
                },
            }
        }
        self.assertEqual(
            outcome("project", result), "unverified"
        )

    def test_research_without_sources(self):
        self.assertEqual(
            outcome("research", {
                "research": {
                    "status": "research_completed",
                    "sources": [],
                }
            }),
            "unverified",
        )

    @patch("core.coordinator.dispatch")
    def test_stop_on_failure(self, dispatch):
        session = Mock()
        dispatch.return_value = {
            "desktop": {"status": "unverified"},
            "response": "Could not verify",
        }

        result = coordinate(
            session,
            "Open Calculator, then open Paint",
        )

        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(result["task"]["status"], "stopped")

    @patch("core.coordinator.dispatch")
    def test_successful_sequence(self, dispatch):
        session = Mock()

        dispatch.return_value = {
            "desktop": {"status": "verified"},
            "response": "Opened",
        }

        result = coordinate(
            session,
            "Open Calculator, then open Paint",
        )

        self.assertEqual(dispatch.call_count, 2)
        self.assertEqual(result["task"]["completed_steps"], 2)

    @patch("core.coordinator.dispatch")
    def test_preflight_rejection(self, dispatch):
        result = coordinate(
            Mock(),
            "Open Calculator, then delete files",
        )

        dispatch.assert_not_called()
        self.assertEqual(result["task"]["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
