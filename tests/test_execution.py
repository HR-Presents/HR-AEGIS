"""Shared intelligence and execution tests."""

import tempfile
import unittest
from pathlib import Path

from core.assistant import AssistantSession
from core.execution import ExecutionEngine
from core.journal import TaskJournal
from core.router import route_instruction
from core.tools import Tool, ToolRegistry


class FakeInference:
    def build_payload(self, messages):
        return messages

    def chat(self, messages):
        return {
            "response": "Test response",
            "model": "test-model",
        }


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()

        self.journal = TaskJournal(
            Path(self.directory.name) / "tasks.sqlite3"
        )

    def tearDown(self):
        self.directory.cleanup()

    def test_explicit_routing(self):
        self.assertEqual(
            route_instruction("Show my system information"),
            "system_information",
        )

    def test_negation_not_executed(self):
        self.assertIsNone(
            route_instruction("Do not show my system information")
        )

    def test_unknown_instruction(self):
        self.assertIsNone(
            route_instruction("Explain artificial intelligence")
        )

    def test_real_system_information(self):
        session = AssistantSession(
            FakeInference(), journal=self.journal
        )

        result = session.respond(
            "Show my system information"
        )

        self.assertEqual(
            result["task"]["status"], "verified"
        )

        self.assertEqual(
            self.journal.recent()[0]["status"], "verified"
        )

    def test_unauthorized_execution(self):
        registry = ToolRegistry()

        registry.register(Tool(
            "example",
            lambda: self.fail("Unauthorized execution"),
            lambda result: True,
        ))

        engine = ExecutionEngine(registry, self.journal)

        result = engine.run("example", set())

        self.assertEqual(result["status"], "failed")

    def test_write_capability_blocked(self):
        registry = ToolRegistry()

        registry.register(Tool(
            "write",
            lambda: self.fail("Write executed"),
            lambda result: True,
            read_only=False,
        ))

        engine = ExecutionEngine(registry, self.journal)

        result = engine.run("write", {"write"})

        self.assertEqual(result["status"], "failed")

    def test_failed_verification(self):
        registry = ToolRegistry()

        registry.register(Tool(
            "example",
            lambda: {},
            lambda result: False,
        ))

        engine = ExecutionEngine(registry, self.journal)

        result = engine.run("example", {"example"})

        self.assertEqual(result["status"], "unverified")

    def test_conversation_memory(self):
        session = AssistantSession(
            FakeInference(), journal=self.journal
        )

        session.respond("Hello")

        self.assertEqual(len(session.history), 2)

        session.respond("Another question")

        self.assertEqual(len(session.history), 4)


if __name__ == "__main__":
    unittest.main()
