
"""Conservative normalization of conversational requests."""

import re


BLOCKED = re.compile(
    r"\b(?:not|never|don't|dont|cannot|can't|"
    r"if|unless|except|instead|pretend|imagine|"
    r"and|then|or|without|before|after)\b",
    re.IGNORECASE,
)


def normalize_conversation(message):
    if not isinstance(message, str):
        return message

    original = message
    text = message.strip()

    if not 1 <= len(text) <= 500:
        return original

    if any(c in text for c in ('"', '`', ';', '\n', '\r')):
        return original

    if BLOCKED.search(text):
        return original

    text = re.sub(
        r"^(?:(?:hey|hello|hi|okay|ok|aegis)"
        r"[\s,!.]+)+",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"^(?:can|could|would|will)\s+you\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"^please\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = text.rstrip(" ?.!")

    text = re.sub(
        r"(?:\s*,?\s+(?:please|for me))+$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()

    match = re.fullmatch(
        r"(?:open|launch|start|bring up|"
        r"i need to use|i want to open)"
        r"\s+(?:the\s+)?"
        r"([A-Za-z0-9 ._()+-]{1,80})",
        text,
        re.IGNORECASE,
    )

    if match:
        application = match.group(1).strip()

        if not application:
            return original

        return "Open " + application

    return original
