"""Optional browser-backed research discovery."""

from agents.research.discovery import (
    SearchDiscovery,
    wikipedia_search,
)

from agents.research.search import search


def browser_provider(query):
    from agents.research.browser import browser_search

    return browser_search(query)


def create_discovery():
    return SearchDiscovery(providers=[
        ("duckduckgo", search),
        ("edge_bing", browser_provider),
        ("wikipedia", wikipedia_search),
    ])
