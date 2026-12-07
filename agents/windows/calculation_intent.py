import re


def parse_calculation(message):
    match = re.fullmatch(
        r"(?:please\s+)?(?:open\s+(?:the\s+)?calculator"
        r"\s+and\s+calculate|calculate\s+using\s+calculator:?)"
        r"\s+(\d{1,5})\s*"
        r"(\+|-|\*|x|times|plus|minus|\u00d7)"
        r"\s*(\d{1,5})[.!]?",
        message.strip(),
        re.IGNORECASE,
    )

    if not match:
        return None

    left, operation, right = match.groups()

    operation = {
        "x": "*",
        "times": "*",
        "\u00d7": "*",
        "plus": "+",
        "minus": "-",
    }.get(operation.lower(), operation)

    return {
        "left": int(left),
        "operator": operation,
        "right": int(right),
    }


