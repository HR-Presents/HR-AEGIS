
import unittest

from agents.research.result_selection import select_result
from agents.research.evidence import rank_evidence


def result(status, supported=0, unsupported=0):
    return {
        "status": status,
        "answer": status,
        "citation_audit": {
            "references_valid": True,
            "cited_sources": 2,
        },
        "claim_assessment": {
            "supported": supported,
            "unsupported": unsupported,
        },
    }


class ResearchSelectionTests(unittest.TestCase):

    def test_weaker_followup_rejected(self):
        selected = select_result(
            result("research_completed", 3),
            result("partially_supported", 1, 2),
        )
        self.assertFalse(selected["followup_selected"])

    def test_improved_followup_selected(self):
        selected = select_result(
            result("partially_supported", 1, 2),
            result("research_completed", 3),
        )
        self.assertTrue(selected["followup_selected"])

    def test_conflict_not_discarded(self):
        selected = select_result(
            result("research_completed", 3),
            result("conflicting_evidence"),
        )
        self.assertEqual(
            selected["status"], "conflicting_evidence"
        )

    def test_existing_conflict_preserved(self):
        selected = select_result(
            result("conflicting_evidence"),
            result("research_completed", 3),
        )
        self.assertEqual(
            selected["status"], "conflicting_evidence"
        )

    def test_equal_result_preserves_original(self):
        original = result("research_completed", 2)
        retry = dict(original)
        retry["answer"] = "different answer"

        selected = select_result(original, retry)

        self.assertEqual(
            selected["answer"], original["answer"]
        )

    def test_original_not_mutated(self):
        original = result("research_completed")
        select_result(original, result("no_evidence"))
        self.assertNotIn("followup_selected", original)

    def test_relevance_beats_domain_diversity(self):
        pages = [
            {
                "url": "https://docs.example.com/a",
                "title": "Python function return values",
                "text": "Python functions return values.",
            },
            {
                "url": "https://docs.example.com/b",
                "title": "Python function return values",
                "text": "Python function return values explained.",
            },
            {
                "url": "https://other.example.com/a",
                "title": "Python news",
                "text": "Python is popular.",
            },
        ]

        ranked = rank_evidence(
            pages, "Python function return values", limit=2
        )

        self.assertEqual(len(ranked), 2)
        self.assertTrue(all(
            "docs.example.com" in item["url"]
            for item in ranked
        ))
