"""Multi-file project intent."""

import re


def project_objective(message):
    match = re.fullmatch(
        r"(?:please\s+)?"
        r"(?:create|build|generate|develop)\s+"
        r"(?:me\s+)?(?:a\s+)?"
        r"(?:multi-file Python project|Python project)"
        r"\s+(.+)",
        message.strip(),
        re.IGNORECASE | re.DOTALL,
    )

    if not match:
        return None

    objective = match.group(1).strip()

    return objective if 1 <= len(objective) <= 500 else None
