"""Shared conversation entry point."""

SYSTEM = (
    "You are A.E.G.I.S., developed by HR-Presents. "
    "You are a helpful local AI assistant. "
    "Respond naturally, accurately and concisely. "
    "Never claim to have performed an action "
    "unless verified execution evidence is available."
)


def respond(inference, message):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Empty instruction")

    return inference.chat([
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": message},
    ])
