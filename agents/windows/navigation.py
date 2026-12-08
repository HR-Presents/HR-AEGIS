
"""Verified navigation of existing Windows applications."""

import re
import time
from pathlib import Path
from uuid import uuid4

import win32gui
import win32con

from agents.windows.native import LOCK, check_cancel
from agents.windows.universal import (
    window_inventory,
    identify_window,
    same_window,
)
from agents.windows.activation import activate_window


def navigation_intent(message):
    if not isinstance(message, str):
        return None

    match = re.fullmatch(
        r"(?:please\s+)?"
        r"(switch to|focus|bring to front|"
        r"minimize|maximize|restore)"
        r"\s+(?:the\s+)?"
        r"([A-Za-z0-9 ._()+-]{1,100})",
        message.strip().rstrip(".!"),
        re.IGNORECASE,
    )

    if not match:
        return None

    action, name = match.groups()

    if re.search(
        r"\b(?:and|then|except|unless|"
        r"not|never|all|every)\b",
        name,
        re.IGNORECASE,
    ):
        return None

    action = action.lower()

    if action in {
        "switch to", "focus", "bring to front"
    }:
        action = "focus"

    return {
        "action": action,
        "name": name.strip(),
    }


ALIASES = {
    "notepad": {"notepad"},
    "calculator": {"calculator", "calculatorapp"},
    "paint": {"mspaint"},
    "file explorer": {"explorer"},
    "explorer": {"explorer"},
    "task manager": {"taskmgr"},
    "edge": {"msedge"},
    "microsoft edge": {"msedge"},
    "chrome": {"chrome"},
    "visual studio code": {"code"},
    "vs code": {"code"},
}


def resolve_window(name, windows):
    name = name.strip().casefold()

    exact = [
        item for item in windows
        if item["title"].strip().casefold() == name
    ]

    if len(exact) == 1:
        return exact[0]

    if len(exact) > 1:
        raise RuntimeError("Ambiguous window title")

    aliases = ALIASES.get(name, {name})

    matches = [
        item for item in windows
        if Path(
            item["process"]["executable"]
        ).stem.casefold() in aliases
    ]

    if len(matches) != 1:
        raise RuntimeError(
            "A unique matching window is required"
        )

    return matches[0]


def guard(identity):
    check_cancel()

    current = identify_window(identity["hwnd"])

    if not same_window(identity, current):
        raise RuntimeError("Window identity changed")

    if current["title"] != identity["title"]:
        raise RuntimeError("Window title changed")

    return current


def is_maximized(hwnd):
    import ctypes
    from ctypes import wintypes

    function = ctypes.windll.user32.IsZoomed
    function.argtypes = [wintypes.HWND]
    function.restype = wintypes.BOOL

    return bool(function(hwnd))


def state_matches(action, identity):
    current = guard(identity)
    hwnd = current["hwnd"]

    if action == "focus":
        return (
            current["foreground"]
            and not current["minimized"]
        )

    if action == "minimize":
        return current["minimized"]

    if action == "maximize":
        return (
            not current["minimized"]
            and bool(is_maximized(hwnd))
        )

    if action == "restore":
        return (
            not current["minimized"]
            and not is_maximized(hwnd)
        )

    return False


def navigate(request):
    action = request["action"]

    if action not in {
        "focus", "minimize", "maximize", "restore"
    }:
        raise PermissionError("Unsupported action")

    identity = resolve_window(
        request["name"],
        window_inventory(),
    )

    guard(identity)

    if state_matches(action, identity):
        return {
            "status": "verified",
            "action": action,
            "already_satisfied": True,
        }

    if action == "focus":
        activate_window(identity)

    else:
        operations = {
            "minimize": win32con.SW_MINIMIZE,
            "maximize": win32con.SW_MAXIMIZE,
            "restore": win32con.SW_RESTORE,
        }

        guard(identity)

        win32gui.ShowWindow(
            identity["hwnd"],
            operations[action],
        )

        if action == "restore":
            deadline = time.monotonic() + 3

            while time.monotonic() < deadline:
                current = guard(identity)

                if not current["minimized"]:
                    break

                time.sleep(0.1)

            current = guard(identity)

            if current["minimized"]:
                raise RuntimeError("Window remains minimized")

            if is_maximized(identity["hwnd"]):
                guard(identity)

                win32gui.ShowWindow(
                    identity["hwnd"],
                    win32con.SW_RESTORE,
                )

    deadline = time.monotonic() + 5

    while time.monotonic() < deadline:
        check_cancel()

        if state_matches(action, identity):
            return {
                "status": "verified",
                "action": action,
                "already_satisfied": False,
            }

        time.sleep(0.15)

    return {
        "status": "unverified",
        "action": action,
    }


def execute_navigation(request, journal):
    task_id = uuid4().hex

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another Windows task is running.",
            "model": "window-navigation",
            "desktop": {"status": "busy"},
        }

    try:
        journal.record(
            task_id, "window_navigation", "executing"
        )

        result = navigate(request)

        if result["status"] == "verified":
            descriptions = {
                "focus": "Switched to",
                "minimize": "Minimized",
                "maximize": "Maximized",
                "restore": "Restored",
            }

            answer = (
                descriptions[request["action"]]
                + " " + request["name"] + "."
            )

        else:
            answer = (
                "I attempted the requested window action, "
                "but could not verify its result."
            )

    except Exception as exc:
        result = {
            "status": "incomplete",
            "error_type": type(exc).__name__,
        }

        answer = (
            "I could not complete that window action. "
            "Make sure the application is open and "
            "only one matching window exists."
        )

    finally:
        LOCK.release()

    journal.record(
        task_id,
        "window_navigation",
        result["status"],
        result,
    )

    return {
        "response": answer,
        "model": "window-navigation",
        "task_id": task_id,
        "desktop": result,
    }
