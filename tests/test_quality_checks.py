import unittest

from agents.coding.quality_checks import (
    architecture_issues,
    normalize_test_response,
    validate_test_structure,
)


class QualityChecksTests(unittest.TestCase):

    def test_duplicate_functions(self):
        files = {
            "converter.py": "def convert(x): return x",
            "main.py": "def convert(x): return x",
        }

        self.assertEqual(len(architecture_issues(files)), 1)

    def test_shared_import(self):
        files = {
            "converter.py": "def convert(x): return x",
            "main.py": "from converter import convert",
        }

        self.assertEqual(architecture_issues(files), [])

    def test_main_functions(self):
        files = {
            "a.py": "def main(): pass",
            "main.py": "def main(): pass",
        }

        self.assertEqual(architecture_issues(files), [])

    def test_fenced_json(self):
        self.assertEqual(
            normalize_test_response('```json\n{"a":1}\n```'),
            '{"a":1}',
        )

    def test_plain_json(self):
        self.assertEqual(
            normalize_test_response('{"a":1}'),
            '{"a":1}',
        )

    def test_nested_assertions(self):
        source = (
            "def test():\n"
            "    assert f(1) == 1\n"
            "    assert f(2) == 2\n"
            "    assert f(3) == 3\n"
            "test()\n"
        )

        self.assertEqual(
            validate_test_structure(source), source
        )

    def test_duplicate_assertions(self):
        with self.assertRaises(ValueError):
            validate_test_structure(
                "assert f(1)\n" * 3
            )

    def test_trivial_assertions(self):
        with self.assertRaises(ValueError):
            validate_test_structure(
                "assert True\nassert False\nassert 1"
            )


if __name__ == "__main__":
    unittest.main()
