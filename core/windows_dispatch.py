"""Shared Windows capability dispatch."""

import re
from uuid import uuid4


def screen_request(message):
    match = re.fullmatch(
        r"(?:please )?(?:read|inspect|describe) "
        r"(?:the )?(?:screen|window) (?:of|for) "
        r"([A-Za-z0-9 .+()_-]{1,80})[.!]?",
        message.strip(),
        re.IGNORECASE,
    )

    return match.group(1).strip() if match else None


def inspect_screen(name, journal):
    from agents.windows.native import LOCK, check_cancel
    from agents.windows.universal import window_inventory
    from agents.windows.adaptive import AdaptiveObserver

    task_id = uuid4().hex
    evidence = {}
    status = "unavailable"

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another Windows task is running.",
            "model": "adaptive-observation",
            "observation": {"status": "busy"},
        }

    try:
        journal.record(task_id, "screen", "executing")
        check_cancel()

        matches = [
            window for window in window_inventory()
            if window["title"].strip().casefold()
                == name.casefold()
            and not window["minimized"]
        ]

        if len(matches) != 1:
            raise RuntimeError(
                "A unique matching window is required"
            )

        window = matches[0]

        if not window["foreground"]:
            raise RuntimeError(
                "Bring the requested window to the foreground"
            )

        evidence = AdaptiveObserver(window).observe(
            visual=True
        )

        check_cancel()

        visual = evidence.get("visual") or {}
        semantic = evidence.get("semantic") or {}

        text = visual.get("text", "").strip()
        count = semantic.get("control_count", 0)

        if text:
            status = "observed"
            answer = (
                f"I inspected {name}. "
                "The visible text includes: "
                + text[:1200]
            )

        elif count:
            status = "observed"
            answer = (
                f"I identified {count} interface controls "
                f"in {name}, but visual text was unavailable."
            )

        else:
            answer = "I could not read the requested window."

    except Exception as exc:
        status = "unavailable"
        answer = (
            "I could not inspect that window. "
            "Ensure its exact title matches your request "
            "and it is visible in the foreground."
        )
        evidence = {"error_type": type(exc).__name__}

    finally:
        LOCK.release()

    # Never persist recognized screen contents.
    journal.record(
        task_id, "screen", status,
        {"method": "adaptive"}
    )

    return {
        "response": answer,
        "model": "adaptive-observation",
        "task_id": task_id,
        "observation": {
            "status": status,
            "evidence": evidence,
        },
    }


def dispatch_windows(inference, message, journal):
    from agents.windows.intent import desktop_plan
    from agents.windows.observation_intent import (
        observation_request,
    )
    from agents.windows.planner import eligible
    from core.native_windows import (
        native_request, execute_native,
    )

    from agents.windows.navigation import (
        navigation_intent, execute_navigation,
    )

    navigation = navigation_intent(message)

    if navigation is not None:
        return execute_navigation(navigation, journal)

    from agents.windows.application_tasks import (
        application_intent, execute_application,
    )

    application = application_intent(message)

    if application is not None:
        return execute_application(application, journal)

    name = screen_request(message)

    if name is not None:
        return inspect_screen(name, journal)

    if desktop_plan(message) is not None:
        from core.windows import execute_desktop
        return execute_desktop(message, journal)

    if observation_request(message) is not None:
        from core.observation import execute_observation
        return execute_observation(message, journal)

    request = native_request(message)

    if request is not None:
        return execute_native(request, journal)

    if eligible(message):
        from core.desktop_planning import (
            execute_planned_desktop,
        )

        return execute_planned_desktop(
            inference, message, journal
        )

    return None
