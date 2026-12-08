
import unittest

from agents.coding.module_architecture import (
    public_functions, require_unique_functions,
)


class ModuleArchitectureTests(unittest.TestCase):

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            require_unique_functions(
                "def convert(x): return x",
                {"convert"},
            )

    def test_import_allowed(self):
        require_unique_functions(
            "from conversion import convert\n"
            "def main(): return convert(10)",
            {"convert"},
        )

    def test_private_helper_allowed(self):
        require_unique_functions(
            "def _helper(): pass",
            {"_helper"},
        )

    def test_async_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            require_unique_functions(
                "async def convert(x): return x",
                {"convert"},
            )

    def test_class_methods_not_global(self):
        self.assertEqual(
            public_functions(
                "class Engine:\n    def run(self): pass"
            ),
            set(),
        )

    def test_distinct_functions_allowed(self):
        require_unique_functions(
            "def format_result(x): return str(x)",
            {"convert"},
        )
