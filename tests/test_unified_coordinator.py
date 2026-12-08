
import unittest

from core.coordinator import (
    build_plan,
    normalize_step,
    outcome,
)


class UnifiedCoordinatorTests(unittest.TestCase):

    def test_polite_launch(self):
        self.assertEqual(
            normalize_step(
                "Hello Aegis, can you open Calculator please?"
            ),
            "Open Calculator",
        )

    def test_conversational_sequence(self):
        plan = build_plan(
            "Could you open Calculator please, "
            "then open Notepad for me"
        )

        self.assertEqual(
            [step["capability"] for step in plan],
            ["windows", "windows"],
        )

    def test_mixed_capabilities(self):
        plan = build_plan(
            "Show my system information then "
            "check my GPU usage then open Calculator"
        )

        self.assertEqual(
            [step["capability"] for step in plan],
            ["system", "native_read", "windows"],
        )

    def test_hardware(self):
        plan = build_plan(
            "Open Calculator then show my hardware usage"
        )
        self.assertEqual(
            plan[1]["capability"], "native_read"
        )

    def test_inventory(self):
        plan = build_plan(
            "List installed apps then open Notepad"
        )
        self.assertEqual(
            plan[0]["capability"], "native_read"
        )

    def test_unsupported_step_rejects_plan(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator then delete system files"
            )

    def test_negated_step(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator then do not open Notepad"
            )

    def test_conditional_step(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator then open Notepad if needed"
            )

    def test_duplicate_normalized_steps(self):
        with self.assertRaises(ValueError):
            build_plan(
                "Open Calculator then please open Calculator"
            )

    def test_verified_observation(self):
        self.assertEqual(
            outcome("native_read", {
                "desktop": {"status": "observed"}
            }),
            "completed",
        )

    def test_unverified_observation(self):
        self.assertEqual(
            outcome("native_read", {
                "desktop": {"status": "failed"}
            }),
            "unverified",
        )

    def test_missing_evidence(self):
        self.assertEqual(
            outcome("native_read", {}),
            "unverified",
        )


if __name__ == "__main__":
    unittest.main()
