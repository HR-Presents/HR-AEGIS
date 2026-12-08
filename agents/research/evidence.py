
"""Evidence ranking, provenance and citation auditing."""

import hashlib
import re

from urllib.parse import urlsplit
from agents.research.relevance import keywords


def fingerprint(text):
    normalized = " ".join(text.lower().split())
    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


def rank_evidence(pages, question, limit=3):
    terms = keywords(question)
    candidates = []
    seen = set()

    for page in pages:
        if not page:
            continue

        text = page["text"]
        digest = fingerprint(text)

        if digest in seen:
            continue

        seen.add(digest)

        matches = keywords(
            page["title"] + " " + text
        ).intersection(terms)

        if terms and not matches:
            continue

        candidate = dict(page)
        candidate["fingerprint"] = digest
        candidate["relevance"] = len(matches)
        candidate["domain"] = (
            urlsplit(page["url"]).hostname or ""
        )

        candidates.append(candidate)

    candidates.sort(
        key=lambda item: item["relevance"],
        reverse=True,
    )

    selected = []
    remaining = []
    domains = set()

    for candidate in candidates:
        domain = candidate["domain"]

        if domain not in domains:
            selected.append(candidate)
            domains.add(domain)
        else:
            remaining.append(candidate)

    return (selected + remaining)[:limit]


def audit_citations(answer, sources):
    citations = {
        int(value)
        for value in re.findall(r"\[(\d+)\]", answer)
    }

    valid_ids = {
        source["id"] for source in sources
    }

    invalid = sorted(citations - valid_ids)

    cited = [
        source for source in sources
        if source["id"] in citations
    ]

    domains = {
        urlsplit(source["url"]).hostname
        for source in cited
    }

    return {
        "references_valid": bool(citations) and not invalid,
        "invalid_references": invalid,
        "cited_sources": len(cited),
        "cited_domains": len(domains),
        "multiple_domains": len(domains) >= 2,
        "semantic_verification": False,
    }
