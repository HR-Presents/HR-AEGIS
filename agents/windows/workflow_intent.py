"""Explicit natural-language application workflows."""

import re


MODES = {
    "standard": "Standard",
    "scientific": "Scientific",
    "programmer": "Programmer",
    "date calculation": "Date Calculation",
}


def calculator_mode(message):
    if not isinstance(message, str):
        return None

    message = message.strip().rstrip(".!")

    modes = "|".join(MODES)

    patterns = [
        rf"(?:please )?switch (?:the )?calculator to ({modes})(?: mode)?",
        rf"(?:please )?use ({modes})(?: mode)? in (?:the )?calculator",
        rf"(?:please )?set (?:the )?calculator to ({modes})(?: mode)?",
    ]

    for pattern in patterns:
        match = re.fullmatch(
            pattern, message, re.IGNORECASE
        )

        if match:
            return MODES[match.group(1).lower()]

    return None


def workflow_intent(message):
    mode = calculator_mode(message)

    if mode is None:
        return None

    return {
        "application": "calculator",
        "workflow": "calculator_mode",
        "mode": mode,
    }
