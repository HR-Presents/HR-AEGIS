import unittest
from unittest.mock import Mock

from core.objective_planner import (
    expand_objective,
    execute_step,
    discover_capabilities,
)

from core.coordinator import outcome, coordinate
from core.cancellation import (
    CancellationToken,
    cancellation_scope,
    TaskCancelled,
)


class ObjectivePlannerTests(unittest.TestCase):

    def test_capability_discovery(self):
        self.assertEqual(len(discover_capabilities()), 7)

    def test_multiple_apps(self):
        plan = expand_objective(
            "Open Calculator and open Notepad"
        )
        self.assertEqual(len(plan), 2)

    def test_mixed_objective(self):
        plan = expand_objective(
            "Show my system information and open Calculator"
        )
        self.assertEqual(
            [s["capability"] for s in plan],
            ["system", "windows"],
        )

    def test_ordinary_conversation(self):
        self.assertIsNone(
            expand_objective("Explain Python and Java")
        )

    def test_negation(self):
        self.assertIsNone(
            expand_objective(
                "Open Calculator and do not open Notepad"
            )
        )

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            expand_objective(
                "Open Calculator and open Calculator"
            )

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            expand_objective(
                "Open Calculator and open nonexistentapp"
            )

    def test_read_only_retry(self):
        dispatch = Mock(side_effect=[
            {"task": {"status": "failed"}},
            {"task": {"status": "verified"}},
        ])

        result, status = execute_step(
            Mock(),
            {"capability": "system", "command": "test"},
            dispatch,
            outcome,
        )

        self.assertEqual(status, "completed")
        self.assertEqual(dispatch.call_count, 2)

    def test_no_write_retry(self):
        dispatch = Mock(return_value={
            "desktop": {"status": "failed"}
        })

        result, status = execute_step(
            Mock(),
            {"capability": "windows", "command": "test"},
            dispatch,
            outcome,
        )

        self.assertEqual(status, "unverified")
        self.assertEqual(dispatch.call_count, 1)

    def test_cancellation(self):
        token = CancellationToken()
        dispatch = Mock()

        with cancellation_scope(token):
            token.cancel()

            with self.assertRaises(TaskCancelled):
                execute_step(
                    Mock(),
                    {"capability": "system", "command": "test"},
                    dispatch,
                    outcome,
                )

        dispatch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
