"""Select relevant passages instead of navigation text."""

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


def relevant_excerpt(text, query, budget=650):
    terms = keywords(query)

    passages = re.split(
        r"(?<=[.!?])\s+", text
    )

    chunks = []

    for passage in passages:
        words = passage.split()

        for start in range(0, len(words), 45):
            chunk = " ".join(words[start:start + 45])

            if len(chunk) >= 40:
                chunks.append(chunk)

    def score(chunk):
        words = set(re.findall(
            r"[a-z0-9]+", chunk.lower()
        ))

        return len(words & terms)

    ranked = sorted(
        chunks,
        key=score,
        reverse=True,
    )

    if not ranked:
        return text[:budget]

    return " ".join(ranked)[:budget]
