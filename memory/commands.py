"""User-authorized memory operations, shared by voice and chat."""

import re


def handle_memory(store, message):
    text = message.strip().rstrip(".!?").strip()

    if text.casefold() not in {
        "forget all memories",
        "confirm forget all memories",
    }:
        store.confirmation.cancel()

    def response(answer, status="completed"):
        return {
            "response": answer,
            "model": "local-memory",
            "memory": {"status": status},
        }

    if text.casefold() in {
        "what do you remember about me",
        "show my memories",
        "list my memories",
    }:
        records = store.list()

        if not records:
            return response("I have no saved memories.")

        return response(
            "I remember: " + "; ".join(
                f"{key}: {value}"
                for key, value in records.items()
            ) + "."
        )

    if text.casefold() == "confirm forget all memories":
        if not store.confirmation.consume("clear_memory"):
            return response(
                "No active memory deletion request. "
                "Ask me to forget all memories first.",
                "confirmation_required",
            )

        if store.clear():
            return response("All saved memories have been cleared.")

        return response("Memory deletion could not be verified.", "failed")

    if text.casefold() == "forget all memories":
        store.confirmation.request("clear_memory")

        return response(
            "Say confirm forget all memories within 60 seconds "
            "to clear saved memory.",
            "confirmation_required",
        )

    save = re.fullmatch(
        r"remember (?:that )?my ([a-z][a-z0-9 _-]{0,39})"
        r" (?:is|are) (.{1,240})",
        text,
        re.IGNORECASE,
    )

    forget = re.fullmatch(
        r"forget my ([a-z][a-z0-9 _-]{0,39})",
        text,
        re.IGNORECASE,
    )

    recall = re.fullmatch(
        r"(?:what is|what are|what's|recall|do you remember)"
        r" my ([a-z][a-z0-9 _-]{0,39})",
        text,
        re.IGNORECASE,
    )

    try:
        if save:
            key, value = save.groups()

            if store.save(key, value):
                return response(f"I'll remember your {key}.")

            return response("Memory storage could not be verified.", "failed")

        if forget:
            key = forget.group(1)

            if store.forget(key):
                return response(f"I cleared your saved {key}.")

            return response("Memory deletion could not be verified.", "failed")

        if recall:
            from memory.policy import operational_key

            key = recall.group(1)

            if operational_key(key):
                return None

            value = store.get(key)

            if value is not None:
                return response(f"Your saved {key} is {value}.")

            if key.casefold() in {
                "name", "favorite color", "preferred language"
            } or text.casefold().startswith(("recall ", "do you remember ")):
                return response(f"I don't have your {key} saved.")

    except ValueError:
        return response(
            "That memory is invalid or potentially sensitive.",
            "rejected",
        )

    if text.casefold().startswith(("remember ", "forget ")):
        return response(
            "Use remember my name is, followed by your name, "
            "or forget my name.",
            "unsupported",
        )

    return None
