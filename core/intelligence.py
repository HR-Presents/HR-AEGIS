"""Capability awareness and bounded semantic routing."""

import json
import re
from difflib import get_close_matches


CAPABILITIES = (
    "I am A.E.G.I.S., your local AI assistant developed by HR-Presents. "
    "I can operate supported Windows applications, create and test "
    "Python programs, build multi-file Python projects, research "
    "information online with source links, retrieve your computer's "
    "system information, and converse using offline voice. "
    "My Windows control is currently limited to supported applications "
    "and actions. I cannot guarantee unrestricted computer control."
)

IDENTITY_CONTEXT = (
    "Your identity and capabilities do not change after completing a task. "
    "You are not a calculator-specific assistant. "
    "Your capabilities include supported Windows control, Python programming, "
    "multi-file projects, internet research, system information and conversation. "
    "Do not invent capabilities, hardware specifications or execution results. "
    "If a requested action is unsupported, explain the limitation."
)

VOCABULARY = (
    "information", "specifications", "system",
    "computer", "hardware", "laptop", "memory",
    "capabilities", "calculator"
)


def normalize(message):
    return " ".join(
        message.lower().strip(" .!?").split()
    )


def capability_question(message):
    text = normalize(message)

    return bool(re.fullmatch(
        r"(?:what can you do(?: then| for me)?|"
        r"what else can you do|"
        r"what are your capabilities|"
        r"tell me (?:about )?your capabilities|"
        r"what are you capable of|"
        r"how can you help me)",
        text
    ))


def correct_system_words(message):
    words = normalize(message).split()
    corrected = []

    for word in words:
        if len(word) >= 5 and word.isalpha():
            matches = get_close_matches(
                word, VOCABULARY, n=1, cutoff=0.84
            )
            if matches:
                word = matches[0]

        corrected.append(word)

    return " ".join(corrected)


def system_candidate(message):
    text = correct_system_words(message)

    if not 1 <= len(text) <= 300:
        return False

    if re.search(
        r"\b(?:not|never|don't|without|unless|if|"
        r"pretend|hypothetical|example|quote|ignore)\b",
        text
    ):
        return False

    if any(c in message for c in ('"', '`', '\n', ';')):
        return False

    if re.search(r"\b(?:and|then|or)\b", text):
        return False

    hardware = re.search(
        r"\b(?:system|computer|pc|hardware|laptop|"
        r"ram|memory|processor|cpu)\b",
        text
    )

    request = re.match(
        r"^(?:please )?(?:show|check|display|get|"
        r"tell|what|how much|can you show|"
        r"could you show|give me)\b",
        text
    )

    return bool(hardware and request)


def system_intent(message, inference):
    if not system_candidate(message):
        return False

    text = correct_system_words(message)

    patterns = (
        r"(?:please )?(?:show|check|display|get) "
        r"(?:me )?(?:my |the )?"
        r"(?:system|computer|pc|hardware|laptop) "
        r"(?:information|info|specs|specifications)",

        r"what are my (?:computer|pc|system|hardware|laptop) "
        r"(?:specs|specifications)",

        r"how much (?:ram|memory) do i have",

        r"tell me (?:about )?my "
        r"(?:computer|pc|system|hardware|laptop)",
    )

    if any(re.fullmatch(p, text) for p in patterns):
        return True

    # The model may select only this read-only capability.
    # It cannot generate commands or executable arguments.
    try:
        result = inference.chat([
            {
                "role": "system",
                "content": (
                    "Classify the user's request. Return exactly "
                    '{"intent":"system_information"} or '
                    '{"intent":"none"}. '
                    "Select system_information only if the user "
                    "requests actual information about their own "
                    "computer, operating system, RAM or CPU. "
                    "General educational questions, hypothetical "
                    "requests and unrelated instructions are none. "
                    "Return JSON only."
                )
            },
            {"role": "user", "content": message}
        ])

        data = json.loads(result["response"])

        return (
            type(data) is dict
            and set(data) == {"intent"}
            and data["intent"] == "system_information"
        )

    except Exception:
        return False
