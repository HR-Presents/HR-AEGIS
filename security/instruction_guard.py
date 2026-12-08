"""Conservative preflight for ambiguous desktop instructions."""

import re

DESKTOP_START = re.compile(
    r"^(?:(?:can|could|would|will) you\s+)?"
    r"(?:please\s+)?"
    r"(?:open|launch|start|click|type|press|"
    r"select|expand|collapse|close|minimize|"
    r"maximize|restore|focus|use)\b",
    re.IGNORECASE,
)

ACTION = re.compile(
    r"\b(?:open|launch|start|click|type|press|"
    r"select|close|delete|remove|install|"
    r"uninstall|execute|run|download|disable|"
    r"enable|format|shutdown|restart|send|"
    r"transfer|purchase|modify|change|"
    r"write|copy|move|upload)\b",
    re.IGNORECASE,
)

BOUNDARY = re.compile(
    r"\s+(?:and also|and|also|then|or)\s+",
    re.IGNORECASE,
)

CONDITIONAL = re.compile(
    r"\b(?:not|never|don't|dont|unless|if|"
    r"pretend|imagine|instead|without|"
    r"before|after|otherwise)\b",
    re.IGNORECASE,
)


def unquoted_text(message):
    return re.sub(
        r'"[^"\r\n]*"|`[^`\r\n]*`',
        ' QUOTED_DATA ',
        message,
    )


def rejection_reason(message):
    text = unquoted_text(message.strip())

    if not DESKTOP_START.match(text):
        return None

    if CONDITIONAL.search(text):
        return "Conditional desktop instructions require clarification."

    if any(c in text for c in (";", "\n", "\r")):
        return "Ambiguous desktop command boundaries."

    if re.search(r"\s+or\s+", text, re.IGNORECASE):
        return "Please choose one desktop action."

    parts = BOUNDARY.split(text)

    if len(parts) < 2:
        return None

    if not any(ACTION.search(part) for part in parts[1:]):
        return None

    from core.coordinator import build_plan
    from core.objective_planner import expand_objective

    try:
        plan = build_plan(message)

        if plan is None:
            plan = expand_objective(message)

        if plan is None:
            return (
                "The complete desktop task could not "
                "be authorized. Please separate its actions."
            )

    except ValueError:
        return (
            "The desktop task contains an unsupported "
            "or ambiguous action."
        )

    return None
