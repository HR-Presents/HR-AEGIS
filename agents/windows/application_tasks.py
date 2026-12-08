
"""Explicit, observation-grounded application navigation."""

import re
import time
from uuid import uuid4

from agents.windows.native import (
    LOCK, check_cancel, discover, guard
)
from agents.windows.universal import identify_window
from agents.windows.session import InteractionSession


APPLICATIONS = {
    "notepad": "notepad",
    "calculator": "calculator",
    "paint": "paint",
    "file explorer": "explorer",
    "explorer": "explorer",
}

# Only known navigation controls are authorized.
# Screen labels alone do not grant permission.
ALLOWED = {
    "calculator": {
        ("expand", "MenuItem", "NavigationMenu"),
    },
    "notepad": set(),
    "paint": set(),
    "explorer": set(),
}


def application_intent(message):
    from agents.windows.workflow_intent import workflow_intent

    workflow = workflow_intent(message)

    if workflow is not None:
        return workflow

    if not isinstance(message, str):
        return None

    if not 1 <= len(message) <= 500:
        return None

    match = re.fullmatch(
        r'(?:please\s+)?'
        r'(?:in|inside)\s+'
        r'(notepad|calculator|paint|file explorer|explorer)'
        r',?\s+(.+)',
        message.strip(),
        re.IGNORECASE,
    )

    if not match:
        return None

    application, body = match.groups()

    steps = []

    for command in re.split(
        r'\s+then\s+', body, flags=re.IGNORECASE
    ):
        action = re.fullmatch(
            r'(select|expand|collapse)\s+'
            r'(?:the\s+)?'
            r'(tab|item|menu|tree item)\s+'
            r'"([^"\r\n]{1,100})"',
            command.strip(),
            re.IGNORECASE,
        )

        if not action:
            return None

        operation, kind, label = action.groups()

        control_type = {
            "tab": "TabItem",
            "item": "ListItem",
            "menu": "MenuItem",
            "tree item": "TreeItem",
        }[kind.lower()]

        steps.append({
            "operation": operation.lower(),
            "type": control_type,
            "label": label,
        })

    if not 1 <= len(steps) <= 5:
        return None

    return {
        "application": APPLICATIONS[application.lower()],
        "steps": steps,
    }


def resolve_control(elements, step):
    matches = [
        item for item in elements
        if item["type"] == step["type"]
        and item["name"].strip().casefold()
            == step["label"].strip().casefold()
    ]

    if len(matches) != 1:
        raise RuntimeError(
            "Requested control missing or ambiguous"
        )

    return matches[0]


def authorize(application, step, element):
    key = (
        step["operation"],
        element["type"],
        element["automation_id"],
    )

    if key not in ALLOWED.get(application, set()):
        raise PermissionError(
            "Control is not approved for routine navigation"
        )


def execute_steps(request, session, native_identity):
    application = request["application"]
    steps = request["steps"]

    if application not in APPLICATIONS.values():
        raise PermissionError("Unsupported application")

    if not 1 <= len(steps) <= 5:
        raise ValueError("Invalid step count")

    history = []
    started = time.monotonic()

    try:
        for step in steps:
            check_cancel()

            if time.monotonic() - started > 60:
                raise RuntimeError("Task deadline exceeded")

            guard(native_identity, foreground=True)

            snapshot = session.observe()

            element = resolve_control(
                snapshot["elements"], step
            )

            authorize(application, step, element)

            # Refresh once before acting.
            fresh = session.observe()

            current = resolve_control(
                fresh["elements"], step
            )

            if current["automation_id"] != element["automation_id"]:
                raise RuntimeError("Control identity changed")

            authorize(application, step, current)
            guard(native_identity, foreground=True)

            result = session.perform(
                fresh["snapshot_id"],
                current["id"],
                step["operation"],
                authorized=True,
            )

            history.append({
                "operation": step["operation"],
                "status": result["status"],
            })

            if result["status"] != "verified":
                raise RuntimeError("Action not verified")

        return {
            "status": "verified",
            "history": history,
        }

    except Exception as exc:
        return {
            "status": "incomplete",
            "history": history,
            "error_type": type(exc).__name__,
        }


def execute_application(request, journal):
    task_id = uuid4().hex

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another Windows task is running.",
            "model": "application-interaction",
            "desktop": {"status": "busy"},
        }

    try:
        journal.record(
            task_id, "application_interaction", "executing"
        )

        windows = discover(request["application"])

        if len(windows) != 1:
            raise RuntimeError(
                "A unique application window is required"
            )

        native_identity = windows[0]

        identity = identify_window(
            native_identity["hwnd"]
        )

        session = InteractionSession(
            identity, native_identity=native_identity
        )
        session.activate()

        if request.get("workflow") == "calculator_mode":
            from agents.windows.calculator_modes import execute_mode

            result = execute_mode(
                request, session, native_identity
            )
        else:
            result = execute_steps(
                request, session, native_identity
            )

        if result["status"] == "verified":
            answer = "Completed and verified the requested actions."

        elif result.get("error_type") == "PermissionError":
            answer = (
                "That control is not yet approved for "
                "automatic application interaction."
            )

        else:
            answer = (
                "I could not verify all requested actions. "
                "I stopped rather than guessing."
            )

    except Exception as exc:
        result = {
            "status": "incomplete",
            "error_type": type(exc).__name__,
            "reason": str(exc)[:200],
        }

        answer = (
            "I could not complete the application workflow."
        )

    finally:
        LOCK.release()

    journal.record(
        task_id,
        "application_interaction",
        result["status"],
        result,
    )

    return {
        "response": answer,
        "model": "application-interaction",
        "task_id": task_id,
        "desktop": result,
    }
