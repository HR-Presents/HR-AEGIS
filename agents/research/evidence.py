
"""Evidence ranking, provenance and citation auditing."""

import hashlib
import re

from urllib.parse import urlsplit
from agents.research.relevance import normalized_terms, relevant_excerpt


def fingerprint(text):
    normalized = " ".join(text.lower().split())
    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


def rank_evidence(pages, question, limit=3):
    terms = normalized_terms(question)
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

        matches = normalized_terms(
            page["title"] + " " + text
        ).intersection(terms)

        if terms and not matches:
            continue

        candidate = dict(page)
        candidate["fingerprint"] = digest
        candidate["relevance"] = len(matches)

        title_matches = normalized_terms(page["title"]) & terms
        passage = relevant_excerpt(text, question, 1000)
        passage_matches = normalized_terms(passage) & terms

        candidate["ranking_score"] = (
            len(matches) * 3
            + len(title_matches) * 2
            + len(passage_matches) * 5
        )
        candidate["domain"] = (
            urlsplit(page["url"]).hostname or ""
        )

        candidates.append(candidate)

    selected = []
    domains = set()

    while candidates and len(selected) < limit:
        best = max(
            range(len(candidates)),
            key=lambda i: (
                candidates[i]["ranking_score"]
                + (2 if candidates[i]["domain"]
                   not in domains else 0)
            ),
        )

        candidate = candidates.pop(best)
        selected.append(candidate)
        domains.add(candidate["domain"])

    return selected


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
