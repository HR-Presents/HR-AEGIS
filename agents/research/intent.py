"""Explicit research instruction routing."""

import re


def research_objective(message):
    match = re.fullmatch(
        r"(?:please\s+)?"
        r"(?:research|search the web for|"
        r"search online for|look up|"
        r"find information about)"
        r"\s+(.+)",
        message.strip(),
        flags=re.IGNORECASE | re.DOTALL,
    )

    if not match:
        return None

    query = match.group(1).strip()

    return query if query else None
