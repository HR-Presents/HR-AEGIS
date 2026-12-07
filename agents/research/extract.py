"""HTML evidence and search result extraction."""

from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs

import re


class EvidenceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)

        self.parts = []
        self.titles = []
        self.hidden = 0
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in (
            "script", "style", "noscript",
            "svg", "template", "iframe",
        ):
            self.hidden += 1

        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in (
            "script", "style", "noscript",
            "svg", "template", "iframe",
        ):
            self.hidden = max(0, self.hidden - 1)

        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.hidden:
            return

        data = data.strip()

        if data:
            self.parts.append(data)

            if self.in_title:
                self.titles.append(data)


class SearchParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return

        attrs = dict(attrs)

        if "result__a" not in attrs.get(
            "class", ""
        ).split():
            return

        href = attrs.get("href", "")

        if href.startswith("//"):
            href = "https:" + href

        parsed = urlsplit(href)

        if parsed.hostname in (
            "duckduckgo.com",
            "www.duckduckgo.com",
        ):
            href = parse_qs(parsed.query).get(
                "uddg", [""]
            )[0]

        if href.startswith("https://"):
            if href not in self.urls:
                self.urls.append(href)


def extract_evidence(html):
    parser = EvidenceParser()
    parser.feed(html)

    return {
        "title": " ".join(parser.titles)[:200],
        "text": re.sub(
            r"\s+", " ", " ".join(parser.parts)
        ).strip()[:12000],
    }


def extract_search_results(html):
    parser = SearchParser()
    parser.feed(html)
    return parser.urls[:8]
