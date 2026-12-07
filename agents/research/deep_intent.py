"""Explicit deep research instruction routing."""

import re


def deep_research_objective(message):
    match = re.fullmatch(
        r"(?:please\s+)?"
        r"(?:deep research|investigate|research in depth)"
        r"\s+(.+)",
        message.strip(),
        re.IGNORECASE | re.DOTALL,
    )

    if not match:
        return None

    question = match.group(1).strip()

    return question if 1 <= len(question) <= 300 else None
