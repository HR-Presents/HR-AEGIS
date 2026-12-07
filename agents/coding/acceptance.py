"""Independent calculator acceptance tests."""

from agents.coding.runner import IsolatedRunner


CALCULATOR_TESTS = """
assert add(2, 3) == 5
assert add(-2, 2) == 0
assert subtract(10, 4) == 6
assert subtract(4, 10) == -6
assert multiply(6, 7) == 42
assert multiply(0, 100) == 0
assert divide(10, 2) == 5
assert divide(5, 2) == 2.5

try:
    divide(1, 0)
except ValueError:
    pass
else:
    raise AssertionError("Expected ValueError")

print("CALCULATOR_ACCEPTANCE_PASSED")
"""


def test_calculator(source):
    runner = IsolatedRunner()

    result = runner.run(
        source + "\n\n" + CALCULATOR_TESTS
    )

    result["acceptance_passed"] = (
        result["status"] == "completed"
        and result["exit_code"] == 0
        and "CALCULATOR_ACCEPTANCE_PASSED"
        in result["stdout"].splitlines()
    )

    return result
