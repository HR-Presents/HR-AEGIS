"""Deterministic instruction routing."""

import re


SYSTEM_PATTERNS = (
    r"(?:please )?(?:show|check|display|get) (?:me )?(?:my |the )?(?:system|computer|pc|hardware) (?:information|info|specs|specifications)",
    r"(?:please )?tell me (?:about )?my (?:computer|system|hardware)",
    r"how much (?:ram|memory) do i have",
    r"what are my (?:computer|system|hardware) (?:specs|specifications)",
)


def route_instruction(message):
    normalized = " ".join(
        message.lower().strip(" .!?").split()
    )

    for pattern in SYSTEM_PATTERNS:
        if re.fullmatch(pattern, normalized):
            return "system_information"

    return None
