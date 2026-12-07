"""Bounded public HTTPS retrieval."""

import http.client
import ipaddress
import socket
import ssl

from urllib.parse import urlsplit, urljoin


MAX_BYTES = 1024 * 1024


def public_addresses(host):
    addresses = socket.getaddrinfo(
        host, 443, type=socket.SOCK_STREAM
    )

    if not addresses:
        raise ValueError("Host resolution failed")

    results = []

    for entry in addresses:
        address = entry[4][0]
        ip = ipaddress.ip_address(address)

        if not ip.is_global or ip.is_multicast:
            raise PermissionError(
                "Non-public network address blocked"
            )

        results.append(address)

    return results


def validate_url(url):
    if not isinstance(url, str) or len(url) > 2048:
        raise ValueError("Invalid URL")

    if any(ord(c) < 32 for c in url) or "\\" in url:
        raise ValueError("Unsafe URL")

    parsed = urlsplit(url)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise PermissionError(
            "Only public HTTPS URLs are permitted"
        )

    return parsed


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, address):
        super().__init__(
            host,
            port=443,
            timeout=8,
            context=ssl.create_default_context(),
        )
        self.address = address

    def connect(self):
        raw = socket.create_connection(
            (self.address, 443), timeout=self.timeout
        )

        try:
            self.sock = self._context.wrap_socket(
                raw, server_hostname=self.host
            )
        except Exception:
            raw.close()
            raise


def fetch(url):
    for _ in range(4):
        parsed = validate_url(url)

        addresses = public_addresses(parsed.hostname)

        connection = PinnedHTTPSConnection(
            parsed.hostname, addresses[0]
        )

        target = parsed.path or "/"

        if parsed.query:
            target += "?" + parsed.query

        try:
            connection.request(
                "GET",
                target,
                headers={
                    "User-Agent": "AEGIS-Research/0.1",
                    "Accept": "text/html,text/plain,application/json",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )

            response = connection.getresponse()

            if response.status in (301, 302, 303, 307, 308):
                location = response.getheader("Location")

                if not location:
                    raise ValueError("Invalid redirect")

                url = urljoin(url, location)
                continue

            if response.status != 200:
                raise RuntimeError(
                    f"HTTP status {response.status}"
                )

            content_type = response.getheader(
                "Content-Type", ""
            ).lower()

            if not content_type.startswith(
                ("text/html", "text/plain",
                 "application/xhtml+xml", "application/json")
            ):
                raise ValueError("Unsupported content type")

            encoding = response.getheader(
                "Content-Encoding", "identity"
            )

            if encoding.lower() != "identity":
                raise ValueError("Unsupported encoding")

            data = response.read(MAX_BYTES + 1)

            if len(data) > MAX_BYTES:
                raise ValueError("Response exceeds limit")

            return {
                "url": url,
                "html": data.decode(
                    "utf-8", errors="replace"
                ),
            }

        finally:
            connection.close()

    raise RuntimeError("Redirect limit exceeded")

