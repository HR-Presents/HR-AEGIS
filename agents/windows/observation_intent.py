"""Read-only desktop inspection commands."""

import re


def observation_request(message):
    message = message.strip()

    if re.fullmatch(
        r"(?:please\s+)?(?:show|list|discover)"
        r"\s+(?:my\s+|the\s+)?"
        r"(?:open|running)\s+(?:apps|applications|windows)[.!]?",
        message,
        re.IGNORECASE,
    ):
        return {"action": "list"}

    match = re.fullmatch(
        r"(?:please\s+)?(?:inspect|observe)"
        r"\s+(?:the\s+)?"
        r"(calculator|notepad|paint|file explorer|explorer)"
        r"[.!]?",
        message,
        re.IGNORECASE,
    )

    if not match:
        return None

    application = match.group(1).lower()

    if application == "file explorer":
        application = "explorer"

    return {
        "action": "inspect",
        "application": application,
    }
