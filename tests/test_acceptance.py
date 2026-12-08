import unittest
import json

from agents.coding.acceptance import validate_acceptance


class AcceptanceTests(unittest.TestCase):

    def test_valid_tests(self):
        source = (
            "from calculator import add\n"
            "assert add(2, 3) == 5\n"
            "assert add(0, 0) == 0\n"
            "assert add(-2, 2) == 0\n"
        )

        self.assertEqual(
            validate_acceptance(
                json.dumps({"content": source})
            ),
            source,
        )

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            validate_acceptance("invalid")

    def test_empty_source(self):
        with self.assertRaises(ValueError):
            validate_acceptance('{"content":""}')

    def test_missing_assertions(self):
        with self.assertRaises(ValueError):
            validate_acceptance(
                '{"content":"print(123)"}'
            )

    def test_trivial_assertions(self):
        with self.assertRaises(ValueError):
            validate_acceptance(json.dumps({
                "content": (
                    "assert True\n"
                    "assert True\n"
                    "assert True"
                )
            }))

    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            validate_acceptance(
                '{"content":"pass","command":"run"}'
            )

    def test_invalid_python(self):
        with self.assertRaises(SyntaxError):
            validate_acceptance(
                '{"content":"def invalid("}'
            )

    def test_oversized_source(self):
        with self.assertRaises(ValueError):
            validate_acceptance(json.dumps({
                "content": "x" * 9000
            }))


if __name__ == "__main__":
    unittest.main()
