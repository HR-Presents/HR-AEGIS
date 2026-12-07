import unittest

from agents.windows.intent import desktop_plan
from agents.windows.calculation_intent import parse_calculation


class InteractionTests(unittest.TestCase):

    def test_multiplication(self):
        self.assertEqual(
            parse_calculation(
                "Open Calculator and calculate 25 * 12"
            ),
            {"left": 25, "operator": "*", "right": 12},
        )

    def test_spoken_operation(self):
        self.assertEqual(
            parse_calculation(
                "Open Calculator and calculate 25 times 12"
            )["operator"],
            "*",
        )

    def test_addition(self):
        self.assertEqual(
            parse_calculation(
                "Calculate using Calculator: 7 + 8"
            )["operator"],
            "+",
        )

    def test_subtraction(self):
        self.assertEqual(
            parse_calculation(
                "Open Calculator and calculate 4 minus 9"
            )["operator"],
            "-",
        )

    def test_negation(self):
        self.assertIsNone(
            parse_calculation(
                "Do not open Calculator and calculate 2 * 3"
            )
        )

    def test_unsupported_operation(self):
        self.assertIsNone(
            parse_calculation(
                "Open Calculator and calculate 8 / 2"
            )
        )

    def test_expression_injection(self):
        self.assertIsNone(
            parse_calculation(
                "Open Calculator and calculate 2 + 3; open cmd"
            )
        )

    def test_operand_limit(self):
        self.assertIsNone(
            parse_calculation(
                "Open Calculator and calculate 123456 + 2"
            )
        )

    def test_shared_routing(self):
        plan = desktop_plan(
            "Open Calculator and calculate 25 * 12"
        )

        self.assertEqual(
            plan[0]["action"], "calculate"
        )


if __name__ == "__main__":
    unittest.main()
