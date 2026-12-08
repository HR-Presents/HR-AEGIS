
import unittest

from core.conversational import normalize_conversation
from core.semantic import normalize_instruction


class ConversationalTests(unittest.TestCase):

    def test_original_voice_failure(self):
        self.assertEqual(
            normalize_conversation(
                "Hello Aegis, can you open the calculator please?"
            ),
            "Open calculator",
        )

    def test_polite_request(self):
        self.assertEqual(
            normalize_conversation(
                "Could you launch the Calculator for me?"
            ),
            "Open Calculator",
        )

    def test_greeting(self):
        self.assertEqual(
            normalize_conversation(
                "Hey Aegis, bring up Calculator"
            ),
            "Open Calculator",
        )

    def test_natural_request(self):
        self.assertEqual(
            normalize_conversation(
                "I need to use Calculator"
            ),
            "Open Calculator",
        )

    def test_dynamic_application(self):
        self.assertEqual(
            normalize_conversation(
                "Can you open Visual Studio Code please?"
            ),
            "Open Visual Studio Code",
        )

    def test_negation(self):
        text = "Please do not open Calculator"
        self.assertEqual(normalize_conversation(text), text)

    def test_conditional(self):
        text = "Open Calculator if needed"
        self.assertEqual(normalize_conversation(text), text)

    def test_multiple_actions(self):
        text = "Open Calculator and then open Notepad"
        self.assertEqual(normalize_conversation(text), text)

    def test_quoted_instruction(self):
        text = 'Explain "Open Calculator"'
        self.assertEqual(normalize_conversation(text), text)

    def test_hypothetical(self):
        text = "Imagine you open Calculator"
        self.assertEqual(normalize_conversation(text), text)

    def test_general_question(self):
        text = "Can you explain how Python works?"
        self.assertEqual(normalize_conversation(text), text)

    def test_shared_normalization(self):
        result = normalize_instruction(
            "Hello Aegis, can you open the calculator please?"
        )

        self.assertEqual(
            result.lower().strip(),
            "open calculator",
        )
