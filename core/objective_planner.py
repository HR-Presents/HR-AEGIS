"""Bounded objective planning over existing execution adapters."""

import re

from core.coordinator import classify, normalize_step
from core.cancellation import checkpoint, TaskCancelled


UNSAFE = re.compile(
    r"\b(?:not|never|don't|dont|cannot|can't|"
    r"unless|if|pretend|imagine|instead|"
    r"without|before|after|ignore|otherwise)\b",
    re.IGNORECASE,
)

CONNECTOR = re.compile(
    r"\s*,?\s+(?:and\s+also|and|also)\s+",
    re.IGNORECASE,
)

ACTION = re.compile(
    r"^(?:please\s+)?(?:open|launch|start|"
    r"show|check|inspect|list|calculate|"
    r"research|deep research|create|build|"
    r"generate|write|develop)\b",
    re.IGNORECASE,
)

RETRYABLE = {"system", "native_read"}


def discover_capabilities():
    return {
        "system": "Local computer specifications",
        "native_read": "Hardware and application diagnostics",
        "windows": "Supported application actions",
        "programming": "Python program generation",
        "project": "Multi-file Python projects",
        "research": "Internet research",
        "deep_research": "Extended evidence research",
    }


def expand_objective(message):
    if not isinstance(message, str):
        return None

    if not 1 <= len(message) <= 1000:
        return None

    if any(c in message for c in ('"', "'", "`", ";", "\n", "\r")):
        return None

    if UNSAFE.search(message):
        return None

    parts = CONNECTOR.split(message)

    if len(parts) < 2:
        return None

    # Only expand explicit action clauses.
    # Ordinary phrases containing "and" remain unchanged.
    if not all(ACTION.match(p.strip()) for p in parts[1:]):
        return None

    commands = [normalize_step(p) for p in parts]

    if not ACTION.match(commands[0]):
        return None

    if not 2 <= len(commands) <= 5:
        raise ValueError("Too many objective steps")

    if len({c.casefold() for c in commands}) != len(commands):
        raise ValueError("Duplicate objective steps")

    plan = []

    for command in commands:
        capability = classify(command)

        if capability not in discover_capabilities():
            raise ValueError("Unsupported objective step")

        plan.append({
            "command": command,
            "capability": capability,
        })

    return plan


def execute_step(session, step, dispatcher, verifier):
    checkpoint()

    result = dispatcher(session, step)
    checkpoint()

    status = verifier(step["capability"], result)

    evidence_key = (
        "task" if step["capability"] == "system"
        else "desktop"
    )

    evidence = (
        result.get(evidence_key, {})
        if isinstance(result, dict) else {}
    )

    # Retry only explicitly read-only operations.
    # Never retry cancellation or repeat a write action.
    if (
        status != "completed"
        and step["capability"] in RETRYABLE
        and isinstance(evidence, dict)
        and evidence.get("status") == "failed"
    ):
        checkpoint()
        result = dispatcher(session, step)
        checkpoint()

        status = verifier(step["capability"], result)

    return result, status
