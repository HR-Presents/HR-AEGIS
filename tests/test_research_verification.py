
import json
import unittest

from agents.research.verification import (
    parse_assessment,
    needs_followup,
    apply_assessment,
)


SOURCES = [
    {"id": 1, "url": "https://example.com"},
    {"id": 2, "url": "https://example.org"},
]


def payload(status="supported", refs=None, followup=""):
    return json.dumps({
        "claims": [{
            "claim": "Python functions return values.",
            "status": status,
            "sources": [1] if refs is None else refs,
        }],
        "followup": followup,
    })


class VerificationTests(unittest.TestCase):

    def test_supported_claim(self):
        result = parse_assessment(
            payload(), SOURCES, "Python functions"
        )

        self.assertEqual(result["supported"], 1)

    def test_unknown_reference(self):
        with self.assertRaises(ValueError):
            parse_assessment(
                payload(refs=[9]),
                SOURCES,
                "Python functions",
            )

    def test_support_requires_source(self):
        with self.assertRaises(ValueError):
            parse_assessment(
                payload(refs=[]),
                SOURCES,
                "Python functions",
            )

    def test_conflict_requires_two_sources(self):
        with self.assertRaises(ValueError):
            parse_assessment(
                payload("conflicting", [1]),
                SOURCES,
                "Python functions",
            )

    def test_conflict_detected(self):
        result = parse_assessment(
            payload("conflicting", [1, 2]),
            SOURCES,
            "Python functions",
        )

        self.assertEqual(result["conflicting"], 1)

    def test_followup_scope(self):
        result = parse_assessment(
            payload(followup="football results"),
            SOURCES,
            "Python functions",
        )

        self.assertEqual(result["followup"], "")

    def test_valid_followup(self):
        result = parse_assessment(
            payload(followup="Python return semantics"),
            SOURCES,
            "Python functions",
        )

        self.assertEqual(
            result["followup"],
            "Python return semantics",
        )

    def test_no_independence_claim(self):
        result = parse_assessment(
            payload(refs=[1, 2]),
            SOURCES,
            "Python functions",
        )

        self.assertFalse(
            result["independence_verified"]
        )

    def test_insufficient_requires_followup(self):
        self.assertTrue(needs_followup({
            "status": "insufficient_evidence"
        }))

    def test_unsupported_changes_status(self):
        assessment = parse_assessment(
            payload("unsupported", []),
            SOURCES,
            "Python functions",
        )

        result = apply_assessment(
            {
                "status": "research_completed",
                "answer": "Example answer",
            },
            assessment,
        )

        self.assertEqual(
            result["status"], "partially_supported"
        )
