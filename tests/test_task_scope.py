import unittest
from agents.windows.task_scope import arithmetic_task


class TaskScopeTests(unittest.TestCase):

    def test_multiplication(self):
        steps, expected = arithmetic_task({
            "left": 25,
            "right": 12,
            "operator": "*",
        })

        self.assertEqual(expected, 300)
        self.assertEqual(len(steps), 7)

    def test_action_scope(self):
        steps, _ = arithmetic_task({
            "left": 2,
            "right": 3,
            "operator": "+",
        })

        self.assertEqual(
            steps[2]["allowed"], ["plusButton"]
        )

    def test_subtraction(self):
        _, expected = arithmetic_task({
            "left": 2,
            "right": 5,
            "operator": "-",
        })

        self.assertEqual(expected, -3)

    def test_invalid_operator(self):
        with self.assertRaises(ValueError):
            arithmetic_task({
                "left": 2,
                "right": 3,
                "operator": "/",
            })

    def test_invalid_operand(self):
        with self.assertRaises(ValueError):
            arithmetic_task({
                "left": -1,
                "right": 3,
                "operator": "+",
            })

    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            arithmetic_task({
                "left": 2,
                "right": 3,
                "operator": "+",
                "command": "unexpected",
            })


if __name__ == "__main__":
    unittest.main()
