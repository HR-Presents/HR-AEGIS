import unittest

from agents.research.deep import (
    normalize_queries,
    rank_urls,
    DeepResearch,
)

from agents.research.deep_intent import (
    deep_research_objective,
)


class DeepResearchTests(unittest.TestCase):

    def test_query_expansion(self):
        queries = normalize_queries(
            "Linux containers",
            '{"queries":["Linux namespaces","Linux cgroups"]}',
        )

        self.assertEqual(len(queries), 3)

    def test_unrelated_query(self):
        queries = normalize_queries(
            "Linux containers",
            '{"queries":["football results"]}',
        )

        self.assertEqual(queries, ["Linux containers"])

    def test_duplicate_query(self):
        queries = normalize_queries(
            "Linux containers",
            '{"queries":["Linux containers"]}',
        )

        self.assertEqual(len(queries), 1)

    def test_domain_diversity(self):
        urls = rank_urls([
            "https://example.com/a",
            "https://example.com/b",
            "https://python.org/a",
        ])

        self.assertEqual(
            urls[1], "https://python.org/a"
        )

    def test_http_rejected(self):
        self.assertEqual(
            rank_urls(["http://example.com"]), []
        )

    def test_credentials_rejected(self):
        self.assertEqual(
            rank_urls(["https://user:pass@example.com"]),
            [],
        )

    def test_provider_failure(self):
        def unavailable(query):
            raise RuntimeError("Unavailable")

        result = DeepResearch.discover_one(
            ("test", unavailable, "Linux")
        )

        self.assertEqual(result["status"], "unavailable")

    def test_intent(self):
        self.assertEqual(
            deep_research_objective(
                "Deep research Linux containers"
            ),
            "Linux containers",
        )

    def test_negation(self):
        self.assertIsNone(
            deep_research_objective(
                "Do not investigate Linux"
            )
        )


if __name__ == "__main__":
    unittest.main()
