"""Explicit programming instruction routing."""

import re


def programming_objective(message):
    match = re.fullmatch(
        r"(?:please\s+)?(?:create|build|generate|write)"
        r"\s+(?:me\s+)?(?:a\s+)?"
        r"python\s+(?:program|script|module|application)"
        r"\s+(.+)",
        message.strip(),
        flags=re.IGNORECASE | re.DOTALL,
    )

    if match:
        return match.group(1).strip()

    return None
