import json
import unittest

from agents.coding.structured_tests import (
    discover_functions,
    compile_cases,
    literal,
)


class StructuredTests(unittest.TestCase):

    def setUp(self):
        self.functions = {
            ("calculator", "discount"): ["price", "rate"]
        }

        self.cases = [
            {
                "module": "calculator",
                "function": "discount",
                "args": [100, rate],
                "expected": expected,
            }
            for rate, expected in [(0, 100), (25, 75), (100, 0)]
        ]

    def test_compile(self):
        source = compile_cases(
            json.dumps({"cases": self.cases}),
            self.functions,
        )
        self.assertEqual(source.count("assert "), 3)

    def test_unknown_function(self):
        self.cases[0]["function"] = "unknown"
        with self.assertRaises(ValueError):
            compile_cases(
                json.dumps({"cases": self.cases}),
                self.functions,
            )

    def test_duplicate_inputs(self):
        self.cases[1] = self.cases[0].copy()
        with self.assertRaises(ValueError):
            compile_cases(
                json.dumps({"cases": self.cases}),
                self.functions,
            )

    def test_argument_count(self):
        self.cases[0]["args"] = [100]
        with self.assertRaises(ValueError):
            compile_cases(
                json.dumps({"cases": self.cases}),
                self.functions,
            )

    def test_discovery(self):
        result = discover_functions({
            "calculator.py": "def discount(price, rate): pass",
            "main.py": "def main(): pass",
        })
        self.assertEqual(result, self.functions)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            literal(float("inf"))

    def test_literal_escaping(self):
        value = "'; print(123)"
        self.assertEqual(literal(value), repr(value))


if __name__ == "__main__":
    unittest.main()
