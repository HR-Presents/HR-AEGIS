import unittest
from unittest.mock import patch

from core.cancellation import (
    CancellationToken,
    cancellation_scope,
    TaskCancelled,
)

from agents.coding.runner import IsolatedRunner


class ExecutionSecurityTests(unittest.TestCase):

    def test_cancelled_execution_never_launches(self):
        with patch(
            "agents.coding.runner.shutil.which",
            return_value="docker",
        ):
            runner = IsolatedRunner()

        token = CancellationToken()

        with cancellation_scope(token):
            token.cancel()

            with patch(
                "agents.coding.runner.subprocess.Popen"
            ) as launch:
                with self.assertRaises(TaskCancelled):
                    runner.run("print(42)")

                launch.assert_not_called()
