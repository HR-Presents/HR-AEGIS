"""Public search with no paid API dependency."""

from urllib.parse import urlencode

from agents.research.network import fetch
from agents.research.extract import extract_search_results


def search(query):
    if not isinstance(query, str):
        raise ValueError("Invalid search query")

    query = query.strip()

    if not query or len(query) > 300:
        raise ValueError("Invalid query length")

    url = (
        "https://html.duckduckgo.com/html/?"
        + urlencode({"q": query})
    )

    result = fetch(url)

    return extract_search_results(result["html"])
