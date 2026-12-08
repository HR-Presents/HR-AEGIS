
import unittest

from agents.research.relevance import relevant_excerpt
from agents.research.assessment import assess_answer
from agents.research.extract import extract_evidence


class ResearchAssessmentTests(unittest.TestCase):

    def test_insufficient_answer(self):
        result = assess_answer(
            "It is not possible to explain this [1].",
            {"references_valid": True},
        )
        self.assertEqual(
            result["status"], "insufficient_evidence"
        )

    def test_valid_answer(self):
        result = assess_answer(
            "Python functions return values [1].",
            {"references_valid": True},
        )
        self.assertEqual(
            result["status"], "research_completed"
        )

    def test_invalid_citations(self):
        result = assess_answer(
            "Python functions return values [9].",
            {"references_valid": False},
        )
        self.assertEqual(
            result["status"], "citations_unverified"
        )

    def test_no_false_verification(self):
        result = assess_answer(
            "Example [1].",
            {"references_valid": True},
        )
        self.assertFalse(result["semantic_verification"])

    def test_late_evidence_preserved(self):
        html = (
            "<p>" + "Background information. " * 1000
            + "</p><p>Python functions return values.</p>"
        )

        result = extract_evidence(html)

        self.assertIn(
            "Python functions return values",
            result["text"],
        )

    def test_relevant_late_passage(self):
        text = (
            "Background information. " * 1000
            + "Python functions are defined using def. "
            + "Python functions return values. "
        )

        result = relevant_excerpt(
            text, "Python functions", 500
        )

        self.assertIn("return values", result)

    def test_excerpt_budget(self):
        result = relevant_excerpt(
            "Python functions return values. " * 100,
            "Python functions",
            250,
        )

        self.assertLessEqual(len(result), 250)
