import unittest

from agents.windows.interaction_planner import (
    validate_selection,
)


class InteractionPlannerTests(unittest.TestCase):

    def setUp(self):
        self.elements = [
            {
                "id": "1",
                "type": "Button",
                "name": "Example",
            }
        ]

    def test_observed_control(self):
        result = validate_selection(
            '{"action":"invoke","id":"1"}',
            self.elements,
        )

        self.assertEqual(result["id"], "1")

    def test_unknown_control(self):
        with self.assertRaises(PermissionError):
            validate_selection(
                '{"action":"invoke","id":"99"}',
                self.elements,
            )

    def test_unsupported_action(self):
        with self.assertRaises(PermissionError):
            validate_selection(
                '{"action":"delete","id":"1"}',
                self.elements,
            )

    def test_stop(self):
        self.assertIsNone(
            validate_selection(
                '{"action":"stop","id":""}',
                self.elements,
            )
        )

    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            validate_selection(
                '{"action":"invoke","id":"1","command":"x"}',
                self.elements,
            )

    def test_invalid_id_type(self):
        with self.assertRaises(ValueError):
            validate_selection(
                '{"action":"invoke","id":1}',
                self.elements,
            )


if __name__ == "__main__":
    unittest.main()
