"""Independent public research discovery providers."""

import json

from urllib.parse import urlencode, quote

from agents.research.network import fetch
from agents.research.search import search


def wikipedia_search(query):
    params = urlencode({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": 5,
        "format": "json",
    })

    url = (
        "https://en.wikipedia.org/w/api.php?"
        + params
    )

    result = fetch(url)
    payload = json.loads(result["html"])

    return [
        "https://en.wikipedia.org/wiki/"
        + quote(item["title"].replace(" ", "_"), safe="")
        for item in payload.get("query", {}).get("search", [])
    ]


class SearchDiscovery:
    def __init__(self, providers=None):
        self.providers = providers or [
            ("duckduckgo", search),
            ("wikipedia", wikipedia_search),
        ]

        self.history = []

    def discover(self, query):
        self.history = []

        for name, provider in self.providers:
            try:
                urls = provider(query)

                urls = list(dict.fromkeys(urls))[:6]

                self.history.append({
                    "provider": name,
                    "status": "completed" if urls else "empty",
                    "results": len(urls),
                })

                if urls:
                    return urls

            except Exception as exc:
                self.history.append({
                    "provider": name,
                    "status": "unavailable",
                    "error_type": type(exc).__name__,
                })

        return []
