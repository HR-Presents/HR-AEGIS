
import unittest
from unittest.mock import patch

from agents.coding.structured_generation import (
    SCHEMAS,
    generate,
)


class StructuredGenerationTests(unittest.TestCase):

    def test_module_schema(self):
        self.assertEqual(
            set(SCHEMAS["module"]["required"]),
            {"filename", "content"},
        )

    def test_source_schema(self):
        self.assertEqual(
            SCHEMAS["source"]["required"],
            ["content"],
        )

    def test_repair_schema(self):
        self.assertEqual(
            set(SCHEMAS["repair"]["required"]),
            {"path", "content"},
        )

    def test_plan_bounds(self):
        files = SCHEMAS["plan"]["properties"]["files"]
        self.assertEqual(files["minItems"], 2)
        self.assertEqual(files["maxItems"], 5)

    def test_unknown_schema_rejected(self):
        with self.assertRaises(ValueError):
            generate(None, [], "unknown")

    @patch(
        "agents.coding.structured_generation.structured_chat"
    )
    def test_generation_dispatch(self, chat):
        inference = object()
        messages = [{"role": "user", "content": "test"}]

        chat.return_value = {"response": "{}"}

        result = generate(
            inference, messages, "source"
        )

        self.assertEqual(result, {"response": "{}"})

        chat.assert_called_once_with(
            inference,
            messages,
            SCHEMAS["source"],
            max_tokens=1024,
        )

    @patch(
        "agents.coding.structured_generation.structured_chat"
    )
    def test_plan_token_budget(self, chat):
        generate(None, [], "plan")

        self.assertEqual(
            chat.call_args.kwargs["max_tokens"],
            384,
        )
