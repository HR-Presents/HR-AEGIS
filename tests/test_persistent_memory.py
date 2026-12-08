import tempfile
import unittest
from pathlib import Path

from memory.store import MemoryStore
from memory.commands import handle_memory


class PersistentMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.path)

    def test_persistence(self):
        self.assertTrue(self.store.save("name", "Haziq"))
        reopened = MemoryStore(self.path)
        self.assertEqual(reopened.get("name"), "Haziq")

    def test_update(self):
        self.store.save("name", "Alex")
        self.store.save("name", "Haziq")
        self.assertEqual(self.store.get("name"), "Haziq")

    def test_forget(self):
        self.store.save("name", "Haziq")
        self.assertTrue(self.store.forget("name"))
        self.assertIsNone(MemoryStore(self.path).get("name"))

    def test_sensitive_key(self):
        with self.assertRaises(ValueError):
            self.store.save("password", "example")

    def test_sensitive_value(self):
        with self.assertRaises(ValueError):
            self.store.save("note", "My password is example")

    def test_memory_command(self):
        result = handle_memory(
            self.store, "Remember my name is Haziq."
        )
        self.assertEqual(result["memory"]["status"], "completed")

        result = handle_memory(
            self.store, "What is my name?"
        )
        self.assertIn("Haziq", result["response"])

    def test_no_implicit_storage(self):
        self.assertIsNone(handle_memory(
            self.store, "My name is Haziq"
        ))
        self.assertEqual(self.store.list(), {})

    def test_clear_confirmation(self):
        self.store.save("name", "Haziq")
        handle_memory(self.store, "Forget all memories")
        self.assertEqual(self.store.get("name"), "Haziq")

        handle_memory(self.store, "Confirm forget all memories")
        self.assertEqual(self.store.list(), {})

    def test_negated_command(self):
        handle_memory(
            self.store, "Do not remember my name is Alex"
        )
        self.assertEqual(self.store.list(), {})

    def test_hardware_request_passthrough(self):
        self.assertIsNone(handle_memory(
            self.store, "What is my GPU usage?"
        ))

    def test_sql_injection_key(self):
        with self.assertRaises(ValueError):
            self.store.save("name'; DROP TABLE memories", "test")

    def test_assistant_integration(self):
        from core.assistant import AssistantSession
        from core.journal import TaskJournal

        journal = TaskJournal(
            Path(self.temp.name) / "tasks.sqlite3"
        )

        session = AssistantSession(
            None, journal=journal, memory=self.store
        )

        session.respond("Remember my name is Haziq")

        restarted = AssistantSession(
            None,
            journal=journal,
            memory=MemoryStore(self.path),
        )

        result = restarted.respond("What is my name?")
        self.assertIn("Haziq", result["response"])
