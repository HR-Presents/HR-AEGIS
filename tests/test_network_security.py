import unittest
import socket
from unittest.mock import patch

from security.network_policy import require_public_address
from agents.research.network import (
    validate_url,
    public_addresses,
    PinnedHTTPSConnection,
)


class NetworkSecurityTests(unittest.TestCase):

    def test_public_ipv4(self):
        self.assertEqual(
            require_public_address("8.8.8.8"),
            "8.8.8.8",
        )

    def test_public_ipv6(self):
        self.assertEqual(
            require_public_address("2606:4700::1111"),
            "2606:4700::1111",
        )

    def test_loopback(self):
        for address in ("127.0.0.1", "::1"):
            with self.subTest(address=address):
                with self.assertRaises(PermissionError):
                    require_public_address(address)

    def test_private_addresses(self):
        for address in (
            "10.0.0.1",
            "172.16.0.1",
            "192.168.1.1",
            "fc00::1",
        ):
            with self.subTest(address=address):
                with self.assertRaises(PermissionError):
                    require_public_address(address)

    def test_link_local(self):
        for address in ("169.254.169.254", "fe80::1"):
            with self.assertRaises(PermissionError):
                require_public_address(address)

    def test_shared_address_space(self):
        with self.assertRaises(PermissionError):
            require_public_address("100.64.0.1")

    def test_multicast(self):
        with self.assertRaises(PermissionError):
            require_public_address("224.0.0.1")

    def test_mapped_ipv4(self):
        with self.assertRaises(PermissionError):
            require_public_address("::ffff:127.0.0.1")

    def test_transition_addresses(self):
        for address in (
            "2002:7f00:1::",
            "2001::1",
            "64:ff9b::7f00:1",
        ):
            with self.assertRaises(PermissionError):
                require_public_address(address)

    def test_encoded_authority(self):
        with self.assertRaises(PermissionError):
            validate_url("https://%65xample.com/")

    def test_whitespace_in_url(self):
        with self.assertRaises(ValueError):
            validate_url("https://example.com/a b")

    def test_credentials_in_url(self):
        with self.assertRaises(PermissionError):
            validate_url("https://user:pass@example.com/")

    def test_non_https(self):
        with self.assertRaises(PermissionError):
            validate_url("http://example.com/")

    def test_nonstandard_port(self):
        with self.assertRaises(PermissionError):
            validate_url("https://example.com:8080/")

    def test_mixed_dns_answers_rejected(self):
        answers = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6, "",
                ("8.8.8.8", 443),
            ),
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6, "",
                ("127.0.0.1", 443),
            ),
        ]

        with patch(
            "socket.getaddrinfo", return_value=answers
        ):
            with self.assertRaises(PermissionError):
                public_addresses("example.com")

    def test_private_pinned_connection_rejected(self):
        with self.assertRaises(PermissionError):
            PinnedHTTPSConnection(
                "example.com", "127.0.0.1"
            )

    def test_duplicate_dns_answers(self):
        answer = (
            socket.AF_INET,
            socket.SOCK_STREAM,
            6, "",
            ("8.8.8.8", 443),
        )

        with patch(
            "socket.getaddrinfo",
            return_value=[answer, answer],
        ):
            self.assertEqual(
                public_addresses("example.com"),
                ["8.8.8.8"],
            )
