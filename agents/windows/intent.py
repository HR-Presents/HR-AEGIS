"""Explicit desktop instruction parsing."""

import re


APP = r"(?:notepad|calculator|paint|file explorer|explorer)"


def normalize_app(value):
    value = value.lower()
    return "explorer" if value == "file explorer" else value


def desktop_plan(message):
    message = message.strip()

    from agents.windows.calculation_intent import parse_calculation

    expression = parse_calculation(message)

    if expression is not None:
        return [{
            "action": "calculate",
            "application": "calculator",
            "expression": expression,
        }]

    typing = re.fullmatch(
        r'(?:please\s+)?(?:open|launch|start)\s+notepad'
        r'\s+and\s+(?:type|write)\s+(.+)',
        message,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if typing:
        text = typing.group(1).strip()

        if len(text) >= 2 and text[0] == text[-1] == '"':
            text = text[1:-1]

        if not text or len(text) > 1000:
            return None

        if any(ord(c) < 32 for c in text):
            return None

        return [{
            "action": "write_notepad",
            "application": "notepad",
            "text": text,
        }]

    match = re.fullmatch(
        rf"(?:please\s+)?(?:open|launch|start|bring up)"
        rf"\s+(?:the\s+)?({APP})"
        rf"((?:\s+(?:and then|followed by|then|and)"
        rf"\s+(?:(?:open|launch|start)\s+)?"
        rf"(?:the\s+)?{APP}){{0,4}})"
        rf"[.!]?",
        message,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    apps = [normalize_app(match.group(1))]

    apps.extend(
        normalize_app(item)
        for item in re.findall(
            APP, match.group(2), re.IGNORECASE
        )
    )

    return [
        {"action": "launch", "application": app}
        for app in apps
    ]
