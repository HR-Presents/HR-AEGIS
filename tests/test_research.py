"""Research capability regression tests."""

import unittest

from unittest.mock import patch

from agents.research.network import (
    validate_url, public_addresses
)
from agents.research.extract import (
    extract_evidence, extract_search_results
)
from agents.research.agent import ResearchAgent


class FakeInference:
    def build_payload(self, messages):
        return messages

    def chat(self, messages):
        return {"response": "Python supports functions [1]."}


class ResearchTests(unittest.TestCase):
    def test_http_blocked(self):
        with self.assertRaises(PermissionError):
            validate_url("http://example.com")

    def test_credentials_blocked(self):
        with self.assertRaises(PermissionError):
            validate_url("https://user:pass@example.com")

    def test_port_blocked(self):
        with self.assertRaises(PermissionError):
            validate_url("https://example.com:8080")

    def test_private_address_blocked(self):
        with self.assertRaises(PermissionError):
            public_addresses("127.0.0.1")

    def test_link_local_blocked(self):
        with self.assertRaises(PermissionError):
            public_addresses("169.254.169.254")

    def test_ipv6_loopback_blocked(self):
        with self.assertRaises(PermissionError):
            public_addresses("::1")

    def test_mixed_dns_blocked(self):
        with patch("socket.getaddrinfo", return_value=[
            (2, 1, 6, "", ("8.8.8.8", 443)),
            (2, 1, 6, "", ("127.0.0.1", 443)),
        ]):
            with self.assertRaises(PermissionError):
                public_addresses("example.com")

    def test_html_extraction(self):
        result = extract_evidence(
            "<title>Documentation</title>"
            "<script>Hidden code</script>"
            "<p>Visible evidence</p>"
        )

        self.assertIn("Visible evidence", result["text"])
        self.assertNotIn("Hidden code", result["text"])

    def test_search_extraction(self):
        result = extract_search_results(
            '<a class="result__a" '
            'href="https://docs.python.org">Python</a>'
        )

        self.assertEqual(
            result, ["https://docs.python.org"]
        )

    def test_research_pipeline(self):
        agent = ResearchAgent(
            FakeInference(),
            search_provider=lambda q: [
                "https://example.com"
            ],
            fetcher=lambda url: {
                "url": url,
                "html": "<p>" + (
                    "Python supports functions. " * 20
                ) + "</p>",
            },
        )

        result = agent.research("Python functions")

        self.assertEqual(
            result["status"], "assessment_unavailable"
        )

        self.assertEqual(len(result["sources"]), 1)

    @patch.object(ResearchAgent, "_followup_urls", return_value=[])
    def test_no_evidence(self, mock_followup):
        agent = ResearchAgent(
            FakeInference(),
            search_provider=lambda q: [],
        )

        result = agent.research("Python")

        self.assertEqual(
            result["status"], "no_evidence"
        )


if __name__ == "__main__":
    unittest.main()
