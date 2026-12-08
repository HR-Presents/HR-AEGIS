"""Bounded multi-query research orchestration."""

import json
import re
import time

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from agents.research.discovery import wikipedia_search
from agents.research.search import search
from agents.research.providers import (
    crossref_search,
    openalex_search,
)
from agents.research.agent import ResearchAgent
from agents.research.official_sources import official_search
from agents.research.relevance import keywords


SYSTEM = """
Generate two short research search queries that investigate
different aspects of the user's question.

Return exactly this JSON structure:
{"queries":["first query","second query"]}

Do not answer the question.
Do not include instructions, URLs or personal information.
Keep each query under 120 characters.
""".strip()


def normalize_queries(question, response):
    data = json.loads(response)

    if type(data) is not dict or set(data) != {"queries"}:
        raise ValueError("Invalid query schema")

    queries = data["queries"]

    if type(queries) is not list or len(queries) > 2:
        raise ValueError("Invalid query count")

    result = [question]

    for query in queries:
        if type(query) is not str:
            continue

        query = query.strip()

        if not 3 <= len(query) <= 120:
            continue

        if any(ord(c) < 32 for c in query):
            continue

        if "://" in query:
            continue

        if not keywords(question).intersection(keywords(query)):
            continue

        if query.lower() not in {
            item.lower() for item in result
        }:
            result.append(query)

    return result


def rank_urls(urls, limit=6):
    unique = list(dict.fromkeys(urls))

    selected = []
    remaining = []
    hosts = set()

    for url in unique:
        try:
            parsed = urlsplit(url)

            if parsed.scheme != "https":
                continue

            if not parsed.hostname:
                continue

            if parsed.username or parsed.password:
                continue

            if parsed.port not in (None, 443):
                continue

            if len(url) > 2048:
                continue

            host = parsed.hostname.lower()

        except ValueError:
            continue

        if host not in hosts:
            hosts.add(host)
            selected.append(url)
        else:
            remaining.append(url)

    return (selected + remaining)[:limit]


class DeepResearch:

    def __init__(self, inference, providers=None):
        self.inference = inference
        self.use_official_sources = providers is None

        self.providers = providers if providers is not None else [
            ("duckduckgo", search),
            ("wikipedia", wikipedia_search),
            ("crossref", crossref_search),
            ("openalex", openalex_search),
        ]

    def queries(self, question):
        try:
            result = self.inference.chat([
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": question},
            ])

            return normalize_queries(
                question,
                result["response"],
            )

        except Exception:
            return [question]

    @staticmethod
    def discover_one(job):
        name, provider, query = job

        started = time.monotonic()

        try:
            urls = provider(query)

            return {
                "provider": name,
                "query": query,
                "status": "completed" if urls else "empty",
                "urls": urls[:5],
                "seconds": round(
                    time.monotonic() - started, 3
                ),
            }

        except Exception as exc:
            return {
                "provider": name,
                "query": query,
                "status": "unavailable",
                "error_type": type(exc).__name__,
                "urls": [],
            }

    def research(self, question):
        if not isinstance(question, str):
            raise ValueError("Invalid question")

        question = question.strip()

        if not 1 <= len(question) <= 300:
            raise ValueError("Question outside supported range")

        queries = self.queries(question)

        jobs = [
            (name, provider, query)
            for query in queries
            for name, provider in self.providers
        ][:12]

        with ThreadPoolExecutor(max_workers=3) as pool:
            discovery = list(
                pool.map(self.discover_one, jobs)
            )

        official = (
            official_search(question)
            if self.use_official_sources else []
        )

        discovered = [
            url
            for item in discovery
            for url in item["urls"]
        ]

        candidates = list(dict.fromkeys(
            official + rank_urls(discovered)
        ))[:6]

        agent = ResearchAgent(
            self.inference,
            search_provider=lambda query: candidates,
        )

        result = agent.research(question)

        result["queries"] = queries
        result["discovery"] = discovery
        result["candidate_count"] = len(candidates)

        result["source_domains"] = sorted({
            urlsplit(source["url"]).hostname
            for source in result.get("sources", [])
            if urlsplit(source["url"]).hostname
        })

        return result
