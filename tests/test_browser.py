import unittest

from unittest.mock import patch

from agents.research.browser import authorize_url
from agents.research.browser_discovery import create_discovery


class BrowserTests(unittest.TestCase):

    @patch("agents.research.browser.public_addresses")
    def test_authorized_host(self, dns):
        dns.return_value = ["8.8.8.8"]

        url = "https://www.python.org/"

        self.assertEqual(
            authorize_url(url, {"www.python.org"}),
            url,
        )

    def test_unauthorized_host(self):
        with self.assertRaises(PermissionError):
            authorize_url(
                "https://example.com/",
                {"www.python.org"},
            )

    def test_http_blocked(self):
        with self.assertRaises((ValueError, PermissionError)):
            authorize_url(
                "http://www.python.org/",
                {"www.python.org"},
            )

    def test_private_host_blocked(self):
        with self.assertRaises((ValueError, PermissionError)):
            authorize_url(
                "https://127.0.0.1/",
                {"www.python.org"},
            )

    def test_credentials_blocked(self):
        with self.assertRaises((ValueError, PermissionError)):
            authorize_url(
                "https://user:password@www.python.org/",
                {"www.python.org"},
            )

    def test_provider_order(self):
        discovery = create_discovery()

        self.assertEqual(
            [name for name, provider in discovery.providers],
            ["duckduckgo", "edge_bing", "wikipedia"],
        )


if __name__ == "__main__":
    unittest.main()
