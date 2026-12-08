
import unittest

from agents.research.evidence import (
    fingerprint, rank_evidence, audit_citations,
)
from agents.research.cache import EvidenceCache


def page(url, text):
    return {
        "url": url,
        "title": "",
        "text": text,
    }


class EvidenceTests(unittest.TestCase):

    def test_normalized_fingerprint(self):
        self.assertEqual(
            fingerprint("Python  Functions"),
            fingerprint("python functions"),
        )

    def test_duplicate_evidence(self):
        pages = [
            page("https://example.com/a", "Python functions"),
            page("https://example.org/b", "Python functions"),
        ]

        self.assertEqual(
            len(rank_evidence(pages, "Python")), 1
        )

    def test_irrelevant_source(self):
        pages = [
            page("https://example.com", "Football scores")
        ]

        self.assertEqual(
            rank_evidence(pages, "Python functions"), []
        )

    def test_domain_diversity(self):
        pages = [
            page("https://example.com/a", "Python functions"),
            page("https://example.com/b", "Python modules"),
            page("https://example.org/a", "Python syntax"),
        ]

        result = rank_evidence(pages, "Python")

        self.assertEqual(
            result[1]["domain"], "example.org"
        )

    def test_invalid_reference(self):
        result = audit_citations(
            "Answer [2]",
            [{"id": 1, "url": "https://example.com"}],
        )

        self.assertFalse(result["references_valid"])

    def test_no_false_semantic_verification(self):
        result = audit_citations(
            "Answer [1]",
            [{"id": 1, "url": "https://example.com"}],
        )

        self.assertTrue(result["references_valid"])
        self.assertFalse(result["semantic_verification"])

    def test_cache_capacity(self):
        cache = EvidenceCache(capacity=1)

        cache.put("a", {"text": "first"})
        cache.put("b", {"text": "second"})

        self.assertIsNone(cache.get("a"))
        self.assertEqual(cache.get("b")["text"], "second")

    def test_cache_expiry(self):
        cache = EvidenceCache(ttl=0)

        cache.put("a", {"text": "expired"})

        self.assertIsNone(cache.get("a"))

    def test_cache_copy(self):
        cache = EvidenceCache()

        cache.put("a", {"text": "original"})

        value = cache.get("a")
        value["text"] = "modified"

        self.assertEqual(
            cache.get("a")["text"], "original"
        )
