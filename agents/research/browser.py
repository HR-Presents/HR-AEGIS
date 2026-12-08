"""Isolated, read-only browser research."""

import re
import time
import threading

from urllib.parse import urlsplit, urlencode

from playwright.sync_api import sync_playwright

from agents.research.network import (
    validate_url,
    public_addresses,
)


BROWSER_LOCK = threading.Lock()

ALLOWED_HOSTS = {
    "python.org",
    "www.python.org",
    "docs.python.org",
    "en.wikipedia.org",
    "www.bing.com",
}


def authorize_url(url, hosts):
    validate_url(url)

    parsed = urlsplit(url)
    host = parsed.hostname.lower()

    if host not in hosts:
        raise PermissionError("Host outside browser scope")

    public_addresses(host)

    return url


class ResearchBrowser:

    def __init__(self, hosts=None):
        self.hosts = frozenset(
            ALLOWED_HOSTS if hosts is None else hosts
        )

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.locked = False

    def __enter__(self):
        if not BROWSER_LOCK.acquire(blocking=False):
            raise RuntimeError("Browser research already running")

        self.locked = True

        try:
            self.playwright = sync_playwright().start()

            self.browser = self.playwright.chromium.launch(
                channel="msedge",
                headless=False,
                args=[
                    "--disable-background-networking",
                    "--disable-sync",
                    "--no-proxy-server",
                    "--disable-quic",
                    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                    "--no-first-run",
                ],
            )

            self.context = self.browser.new_context(
                accept_downloads=False,
                java_script_enabled=False,
                service_workers="block",
                ignore_https_errors=False,
                viewport={"width": 1280, "height": 720},
            )

            self.context.set_default_timeout(8000)
            self.context.set_default_navigation_timeout(15000)

            self.context.route("**/*", self._route)

            if not hasattr(self.context, "route_web_socket"):
                raise RuntimeError(
                    "Browser WebSocket protection unavailable"
                )

            self.context.route_web_socket(
                "**/*", lambda socket: socket.close()
            )

            self.page = self.context.new_page()

            return self

        except Exception:
            self.close()
            raise

    def _route(self, route):
        request = route.request

        try:
            if request.method not in {"GET", "HEAD"}:
                route.abort()
                return

            if request.resource_type in {
                "image", "media", "font", "websocket",
                "script", "xhr", "fetch", "eventsource"
            }:
                route.abort()
                return

            authorize_url(request.url, self.hosts)

        except Exception:
            route.abort()
            return

        route.continue_()

    def navigate(self, url):
        authorize_url(url, self.hosts)

        response = self.page.goto(
            url,
            wait_until="domcontentloaded",
        )

        authorize_url(self.page.url, self.hosts)

        if response is None or response.status >= 400:
            raise RuntimeError("Page retrieval unsuccessful")

        return self.observe()

    def observe(self):
        authorize_url(self.page.url, self.hosts)

        title = self.page.title()[:200]

        text = self.page.locator("body").inner_text(
            timeout=8000
        )

        text = re.sub(r"\s+", " ", text).strip()

        links = self.page.locator("a[href]").evaluate_all(
            """elements => elements.slice(0, 300).map(a => ({
                title: (a.innerText || "").trim().slice(0, 120),
                url: a.href
            }))"""
        )

        clean_links = []
        seen = set()

        for item in links:
            url = item["url"]

            try:
                parsed = urlsplit(url)

                if parsed.scheme != "https":
                    continue

                if parsed.username or parsed.password:
                    continue

                if parsed.port not in (None, 443):
                    continue

                if not parsed.hostname:
                    continue

                if len(url) > 2048:
                    continue

                if url in seen:
                    continue

                seen.add(url)

                clean_links.append({
                    "title": item["title"],
                    "url": url,
                })

            except ValueError:
                continue

            if len(clean_links) >= 100:
                break

        return {
            "url": self.page.url,
            "title": title,
            "text": text[:12000],
            "links": clean_links,
        }

    def search(self, query):
        if not isinstance(query, str):
            raise ValueError("Invalid query")

        if not 1 <= len(query.strip()) <= 300:
            raise ValueError("Invalid query length")

        url = (
            "https://www.bing.com/search?"
            + urlencode({"q": query})
        )

        self.navigate(url)

        results = self.page.locator(
            "li.b_algo h2 a"
        ).evaluate_all(
            """elements => elements.slice(0, 10).map(a => ({
                title: (a.innerText || "").trim(),
                url: a.href
            }))"""
        )

        urls = []

        for item in results:
            candidate = item["url"]

            try:
                parsed = urlsplit(candidate)

                if parsed.scheme != "https":
                    continue

                if parsed.hostname == "www.bing.com":
                    continue

                if parsed.username or parsed.password:
                    continue

                if parsed.port not in (None, 443):
                    continue

                if candidate not in urls:
                    urls.append(candidate)

            except ValueError:
                continue

        return urls[:6]

    def close(self):
        for resource, method in [
            (self.context, "close"),
            (self.browser, "close"),
            (self.playwright, "stop"),
        ]:
            if resource is not None:
                try:
                    getattr(resource, method)()
                except Exception:
                    pass

        self.context = None
        self.browser = None
        self.playwright = None
        self.page = None

        if self.locked:
            self.locked = False
            BROWSER_LOCK.release()

    def __exit__(self, exc_type, exc, traceback):
        self.close()


def browser_search(query):
    with ResearchBrowser(
        hosts={"www.bing.com"}
    ) as browser:
        return browser.search(query)
