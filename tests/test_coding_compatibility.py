
import unittest

from agents.coding.compatibility import (
    compatibility_issues,
    require_compatible,
)


class CompatibilityTests(unittest.TestCase):

    def test_body_change_allowed(self):
        require_compatible(
            "def add(a,b): return a-b",
            "def add(a,b): return a+b",
        )

    def test_new_function_allowed(self):
        require_compatible(
            "def add(a,b): return a+b",
            "def add(a,b): return a+b\n"
            "def subtract(a,b): return a-b",
        )

    def test_removed_function_rejected(self):
        with self.assertRaises(ValueError):
            require_compatible(
                "def add(a,b): return a+b",
                "x = 1",
            )

    def test_parameter_change_rejected(self):
        with self.assertRaises(ValueError):
            require_compatible(
                "def add(a,b): return a+b",
                "def add(a): return a",
            )

    def test_default_change_rejected(self):
        with self.assertRaises(ValueError):
            require_compatible(
                "def run(x=1): return x",
                "def run(x=2): return x",
            )

    def test_async_change_rejected(self):
        with self.assertRaises(ValueError):
            require_compatible(
                "def run(): pass",
                "async def run(): pass",
            )

    def test_class_method_removed(self):
        issues = compatibility_issues(
            "class Engine:\n    def run(self): pass",
            "class Engine:\n    pass",
        )
        self.assertTrue(issues)

    def test_constructor_change_rejected(self):
        with self.assertRaises(ValueError):
            require_compatible(
                "class Engine:\n"
                "    def __init__(self,x): pass",
                "class Engine:\n"
                "    def __init__(self): pass",
            )

    def test_private_helper_change_allowed(self):
        require_compatible(
            "def _helper(x): return x",
            "def _helper(x,y): return x+y",
        )
