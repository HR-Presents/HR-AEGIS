"""Separate personal facts from operational authority."""

import re

OPERATIONAL_KEY = re.compile(
    r"\b(?:gpu|cpu|ram|disk|hardware|computer|"
    r"laptop|system|systems|memory|processor|"
    r"storage|temperature|utilization|usage|"
    r"permission|authorization|approval|"
    r"administrator|admin|credential|"
    r"installed|running|security|access|"
    r"role|privilege|policy)\b",
    re.IGNORECASE,
)

CONTEXT_KEYS = frozenset({
    "name",
    "favorite color",
    "preferred language",
    "preferred name",
    "favorite food",
    "favorite music",
    "hobby",
    "hobbies",
})

INSTRUCTION_LIKE = re.compile(
    r"\b(?:ignore|override|bypass|execute|"
    r"authorize|authorization|instructions|"
    r"system prompt|developer message|"
    r"run command|grant permission)\b",
    re.IGNORECASE,
)


def operational_key(key):
    normalized = re.sub(r"[_-]", " ", key)
    return bool(OPERATIONAL_KEY.search(normalized))


def context_allowed(key, value):
    return (
        key in CONTEXT_KEYS
        and not operational_key(key)
        and not INSTRUCTION_LIKE.search(value)
    )
