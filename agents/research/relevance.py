
"""Query-aware passage retrieval."""

import re

STOPWORDS = {
    "what", "which", "where", "when", "how",
    "does", "with", "from", "that", "this",
    "about", "used", "research", "please",
    "into", "have", "will", "the", "and",
    "for", "are", "can", "its", "is",
}


def keywords(query):
    return {
        word for word in re.findall(
            r"[a-z0-9]+", query.lower()
        )
        if len(word) >= 3 and word not in STOPWORDS
    }


def normalized_terms(text):
    return {
        word[:-1] if len(word) > 4
        and word.endswith("s") else word
        for word in keywords(text)
    }


def relevant_excerpt(text, query, budget=650):
    if not text or budget <= 0:
        return ""

    terms = normalized_terms(query)

    sentences = re.split(
        r"(?<=[.!?])\s+", text
    )

    candidates = []
    seen = set()

    for sentence in sentences:
        words = sentence.split()

        for start in range(0, len(words), 35):
            chunk = " ".join(
                words[start:start + 35]
            ).strip()

            if not chunk or chunk in seen:
                continue

            seen.add(chunk)

            matched = normalized_terms(chunk) & terms

            if terms and not matched:
                continue

            score = len(matched) * 10

            if re.search(
                r"\b(def|defined|returns?|called|means|allows)\b",
                chunk.lower(),
            ):
                score += 3

            if re.search(
                r"table of contents|previous topic|"
                r"next topic|skip to content|navigation",
                chunk.lower(),
            ):
                score -= 8

            candidates.append((score, chunk))

    candidates.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    selected = []
    used = 0

    for score, chunk in candidates:
        remaining = budget - used

        if remaining <= 0:
            break

        if len(chunk) > remaining:
            if selected:
                continue

            chunk = chunk[:remaining]

            if " " in chunk:
                chunk = chunk.rsplit(" ", 1)[0]

        selected.append(chunk)
        used += len(chunk) + 1

    return " ".join(selected)[:budget] or text[:budget]
