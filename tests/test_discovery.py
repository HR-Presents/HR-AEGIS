"""Research discovery and integration tests."""

import unittest

from agents.research.discovery import SearchDiscovery
from agents.research.intent import research_objective
from agents.research.relevance import relevant_excerpt


class DiscoveryTests(unittest.TestCase):
    def test_provider_fallback(self):
        def unavailable(query):
            raise RuntimeError("Provider unavailable")

        discovery = SearchDiscovery([
            ("first", unavailable),
            ("second", lambda q: ["https://example.com"]),
        ])

        self.assertEqual(
            discovery.discover("Python"),
            ["https://example.com"],
        )

        self.assertEqual(
            discovery.history[0]["status"],
            "unavailable",
        )

    def test_empty_provider(self):
        discovery = SearchDiscovery([
            ("empty", lambda q: []),
        ])

        self.assertEqual(
            discovery.discover("Python"), []
        )

    def test_duplicate_sources(self):
        discovery = SearchDiscovery([
            ("test", lambda q: [
                "https://example.com",
                "https://example.com",
            ]),
        ])

        self.assertEqual(
            len(discovery.discover("Python")), 1
        )

    def test_research_intent(self):
        self.assertEqual(
            research_objective("Research Linux containers"),
            "Linux containers",
        )

    def test_negation(self):
        self.assertIsNone(
            research_objective("Do not research Linux")
        )

    def test_general_chat(self):
        self.assertIsNone(
            research_objective("Hello AEGIS")
        )

    def test_relevance(self):
        text = (
            "Welcome to our website and navigation menu. "
            "Python supports scientific computing and "
            "numerical analysis through its libraries."
        )

        result = relevant_excerpt(
            text, "Python scientific computing", 100
        )

        self.assertTrue(
            result.startswith("Python supports")
        )


if __name__ == "__main__":
    unittest.main()
