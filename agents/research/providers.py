"""Independent public research discovery providers."""

import json

from urllib.parse import urlencode, urlsplit

from agents.research.network import fetch


def crossref_search(query):
    url = "https://api.crossref.org/works?" + urlencode({
        "query": query,
        "rows": 5,
        "select": "title,URL,DOI",
    })

    data = json.loads(fetch(url)["html"])

    results = []

    for item in data["message"]["items"]:
        candidate = item.get("URL", "")

        if urlsplit(candidate).scheme == "https":
            results.append(candidate)

    return list(dict.fromkeys(results))[:5]


def openalex_search(query):
    url = "https://api.openalex.org/works?" + urlencode({
        "search": query,
        "per_page": 5,
    })

    data = json.loads(fetch(url)["html"])

    results = []

    for item in data.get("results", []):
        location = item.get("primary_location") or {}

        candidate = (
            location.get("landing_page_url")
            or item.get("doi")
            or ""
        )

        if urlsplit(candidate).scheme == "https":
            results.append(candidate)

    return list(dict.fromkeys(results))[:5]
