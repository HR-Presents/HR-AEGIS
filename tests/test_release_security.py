import tempfile
import unittest
from pathlib import Path

from security.confirmation import ConfirmationGate
from security.release_audit import audit_release
from memory.store import MemoryStore
from memory.commands import handle_memory


class ConfirmationTests(unittest.TestCase):

    def test_no_pending_request(self):
        gate = ConfirmationGate()
        self.assertFalse(gate.consume("clear_memory"))

    def test_valid_confirmation(self):
        gate = ConfirmationGate()
        gate.request("clear_memory")
        self.assertTrue(gate.consume("clear_memory"))

    def test_single_use(self):
        gate = ConfirmationGate()
        gate.request("clear_memory")
        self.assertTrue(gate.consume("clear_memory"))
        self.assertFalse(gate.consume("clear_memory"))

    def test_expired_confirmation(self):
        now = [100.0]

        gate = ConfirmationGate(
            ttl=60,
            clock=lambda: now[0],
        )

        gate.request("clear_memory")
        now[0] = 161.0

        self.assertFalse(gate.consume("clear_memory"))

    def test_wrong_action(self):
        gate = ConfirmationGate()
        gate.request("clear_memory")
        self.assertFalse(gate.consume("other_action"))

    def test_cancel_confirmation(self):
        gate = ConfirmationGate()
        gate.request("clear_memory")
        gate.cancel()
        self.assertFalse(gate.consume("clear_memory"))


class MemoryDeletionTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.store = MemoryStore(
            Path(self.temp.name) / "personal.sqlite3"
        )

        self.store.save("favorite color", "black")

    def test_unrequested_deletion_blocked(self):
        result = handle_memory(
            self.store,
            "confirm forget all memories",
        )

        self.assertEqual(
            result["memory"]["status"],
            "confirmation_required",
        )

        self.assertEqual(
            self.store.get("favorite color"),
            "black",
        )

    def test_confirmed_deletion(self):
        handle_memory(
            self.store, "forget all memories"
        )

        handle_memory(
            self.store, "confirm forget all memories"
        )

        self.assertEqual(self.store.list(), {})

    def test_intervening_message_cancels(self):
        handle_memory(
            self.store, "forget all memories"
        )

        handle_memory(
            self.store, "What is my favorite color?"
        )

        handle_memory(
            self.store, "confirm forget all memories"
        )

        self.assertEqual(
            self.store.get("favorite color"),
            "black",
        )

    def test_restart_invalidates_confirmation(self):
        handle_memory(
            self.store, "forget all memories"
        )

        reopened = MemoryStore(self.store.path)

        handle_memory(
            reopened, "confirm forget all memories"
        )

        self.assertEqual(
            reopened.get("favorite color"),
            "black",
        )


class ReleaseAuditTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def create(self, relative):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("test", encoding="utf-8")

    def test_clean_release(self):
        self.create("application/core/assistant.py")

        self.assertEqual(
            audit_release(self.root)["status"],
            "passed",
        )

    def test_memory_database_blocked(self):
        self.create("application/personal.sqlite3")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )

    def test_runtime_directory_blocked(self):
        self.create("application/.runtime/tasks.json")

        self.assertIn(
            "application/.runtime",
            audit_release(self.root)["findings"],
        )

    def test_backup_blocked(self):
        self.create("application/index.html.bak")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )

    def test_credentials_blocked(self):
        self.create("application/credentials/token.txt")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )

    def test_environment_file_blocked(self):
        self.create("application/.env")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )

    def test_database_sidecar_blocked(self):
        self.create("application/personal.sqlite3-wal")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )

    def test_private_key_blocked(self):
        self.create("application/id_rsa")

        self.assertEqual(
            audit_release(self.root)["status"],
            "blocked",
        )
