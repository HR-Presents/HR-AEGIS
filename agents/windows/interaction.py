"""Bounded native Calculator interaction."""

import re
import time
import operator

import win32gui

from pywinauto import Desktop

from agents.windows.native import (
    launch,
    guard,
    check_cancel,
)


OPERATORS = {
    "+": ("plusButton", operator.add),
    "-": ("minusButton", operator.sub),
    "*": ("multiplyButton", operator.mul),
}


from agents.windows.calculation_intent import parse_calculation


class CalculatorInteraction:

    def __init__(self, identity):
        self.identity = identity

        self.window = Desktop(backend="uia").window(
            handle=identity["hwnd"]
        )

    def check(self):
        guard(self.identity, foreground=False)

        if win32gui.IsIconic(self.identity["hwnd"]):
            raise RuntimeError("Calculator window minimized")

    def control(self, automation_id, control_type):
        deadline = time.monotonic() + 5

        while time.monotonic() < deadline:
            self.check()

            matches = []

            for item in self.window.descendants(
                control_type=control_type
            ):
                try:
                    info = item.element_info

                    if info.automation_id != automation_id:
                        continue

                    if info.process_id != self.identity["content"]["pid"]:
                        continue

                    if not item.is_visible():
                        continue

                    if info.element.CurrentIsPassword:
                        continue

                    if control_type == "Button":
                        if not item.is_enabled():
                            continue

                    matches.append(item)

                except Exception:
                    continue

            if len(matches) == 1:
                return matches[0]

            time.sleep(0.15)

        raise RuntimeError(
            "Unique control unavailable: " + automation_id
        )

    def invoke(self, automation_id):
        button = self.control(
            automation_id, "Button"
        )

        self.check()

        info = button.element_info

        if info.automation_id != automation_id:
            raise RuntimeError("Control identity changed")

        if info.process_id != self.identity["content"]["pid"]:
            raise RuntimeError("Control owner changed")

        if not button.is_visible() or not button.is_enabled():
            raise RuntimeError("Control unavailable")

        button.iface_invoke.Invoke()

        time.sleep(0.12)

        self.check()

    def digits(self, number):
        for digit in str(number):
            self.invoke("num" + digit + "Button")

    def read_result(self):
        control = self.control(
            "CalculatorResults", "Text"
        )

        self.check()

        raw = control.element_info.name

        normalized = re.sub(
            r"^Display is\s*", "", raw,
            flags=re.IGNORECASE,
        )

        normalized = normalized.replace(",", "")
        normalized = normalized.replace("\u2212", "-")
        normalized = normalized.strip()

        if not re.fullmatch(r"-?\d+", normalized):
            raise RuntimeError(
                "Unsupported Calculator result: " + raw[:80]
            )

        return int(normalized)


def calculate(expression):
    if type(expression) is not dict:
        raise ValueError("Invalid calculation")

    if set(expression) != {"left", "operator", "right"}:
        raise ValueError("Invalid calculation fields")

    left = expression["left"]
    right = expression["right"]
    operation = expression["operator"]

    if type(left) is not int or type(right) is not int:
        raise ValueError("Integer operands required")

    if not 0 <= left <= 99999 or not 0 <= right <= 99999:
        raise ValueError("Operands outside supported range")

    if operation not in OPERATORS:
        raise ValueError("Unsupported operator")

    button, function = OPERATORS[operation]

    expected = function(left, right)

    check_cancel()

    identity = launch(
        "calculator", require_new=True
    )

    engine = CalculatorInteraction(identity)

    engine.invoke("clearButton")
    engine.digits(left)
    engine.invoke(button)
    engine.digits(right)
    engine.invoke("equalButton")

    deadline = time.monotonic() + 3

    actual = None

    while time.monotonic() < deadline:
        actual = engine.read_result()

        if actual == expected:
            return {
                "application": "calculator",
                "hwnd": identity["hwnd"],
                "expression": f"{left} {operation} {right}",
                "expected": expected,
                "actual": actual,
                "verified": True,
            }

        time.sleep(0.15)

    raise RuntimeError(
        f"Result mismatch: expected {expected}, observed {actual}"
    )
