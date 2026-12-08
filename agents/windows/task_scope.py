"""Scoped arithmetic task authorization."""

import operator


OPERATIONS = {
    "+": ("plusButton", operator.add),
    "-": ("minusButton", operator.sub),
    "*": ("multiplyButton", operator.mul),
}


def arithmetic_task(expression):
    if set(expression) != {
        "left", "right", "operator"
    }:
        raise ValueError("Invalid arithmetic expression")

    left = expression["left"]
    right = expression["right"]
    symbol = expression["operator"]

    if any(
        type(value) is not int or not 0 <= value <= 99999
        for value in (left, right)
    ):
        raise ValueError("Invalid arithmetic operands")

    if symbol not in OPERATIONS:
        raise ValueError("Unsupported operation")

    operation_id, calculate = OPERATIONS[symbol]

    steps = [{
        "objective": "Clear the calculator",
        "allowed": ["clearButton"],
    }]

    for digit in str(left):
        steps.append({
            "objective": "Enter digit " + digit,
            "allowed": ["num" + digit + "Button"],
        })

    steps.append({
        "objective": "Select arithmetic operator " + symbol,
        "allowed": [operation_id],
    })

    for digit in str(right):
        steps.append({
            "objective": "Enter digit " + digit,
            "allowed": ["num" + digit + "Button"],
        })

    steps.append({
        "objective": "Calculate the result",
        "allowed": ["equalButton"],
    })

    return steps, calculate(left, right)
