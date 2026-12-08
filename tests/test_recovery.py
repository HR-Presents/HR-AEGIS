
import tempfile
import unittest
from pathlib import Path

from core.cancellation import (
    CancellationToken,
    TaskCancelled,
    cancellation_scope,
    checkpoint,
)
from core.journal import TaskJournal


class RecoveryTests(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "tasks.sqlite3"
        self.journal = TaskJournal(self.path)

    def tearDown(self):
        self.folder.cleanup()

    def test_event_history(self):
        for status in ("planned", "executing", "verified"):
            self.journal.record("a", "system", status)

        self.assertEqual(
            [e["status"] for e in self.journal.events("a")],
            ["planned", "executing", "verified"],
        )

    def test_recover_executing(self):
        self.journal.record("a", "windows", "executing")
        recovered = self.journal.recover_interrupted()

        self.assertEqual(len(recovered), 1)
        self.assertFalse(recovered[0]["automatic_retry"])
        self.assertEqual(
            self.journal.recent()[0]["status"],
            "interrupted",
        )

    def test_recover_planned(self):
        self.journal.record("a", "windows", "planned")
        self.assertEqual(
            len(self.journal.recover_interrupted()), 1
        )

    def test_completed_preserved(self):
        self.journal.record("a", "windows", "verified")
        self.assertEqual(
            self.journal.recover_interrupted(), []
        )

    def test_recovery_idempotent(self):
        self.journal.record("a", "windows", "executing")
        self.journal.recover_interrupted()

        self.assertEqual(
            self.journal.recover_interrupted(), []
        )

    def test_recovery_preserves_evidence(self):
        self.journal.record(
            "a", "windows", "executing", {"step": 2}
        )

        before = self.journal.recent()[0]["evidence"]
        self.journal.recover_interrupted()

        self.assertEqual(
            self.journal.recent()[0]["evidence"], before
        )

    def test_persistent_events(self):
        self.journal.record("a", "system", "verified")
        reopened = TaskJournal(self.path)

        self.assertEqual(
            reopened.events("a")[0]["status"], "verified"
        )

    def test_recovery_event(self):
        self.journal.record("a", "windows", "executing")
        self.journal.recover_interrupted()

        self.assertEqual(
            self.journal.events("a")[-1]["status"],
            "interrupted",
        )

    def test_cancel_token(self):
        token = CancellationToken()
        token.cancel()

        with self.assertRaises(TaskCancelled):
            token.check()

    def test_active_scope(self):
        token = CancellationToken()

        with cancellation_scope(token):
            checkpoint()
            token.cancel()

            with self.assertRaises(TaskCancelled):
                checkpoint()

    def test_scope_cleanup(self):
        token = CancellationToken()

        with cancellation_scope(token):
            token.cancel()

        checkpoint()

    def test_new_task_independent(self):
        old = CancellationToken()
        old.cancel()

        with cancellation_scope(CancellationToken()):
            checkpoint()

    def test_cancel_before_start(self):
        token = CancellationToken()
        token.cancel()

        with self.assertRaises(TaskCancelled):
            with cancellation_scope(token):
                self.fail("Cancelled task started")


if __name__ == "__main__":
    unittest.main()
