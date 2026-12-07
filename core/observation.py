"""Shared desktop observation interface."""

from uuid import uuid4

from agents.windows.observation_intent import observation_request


def execute_observation(message, journal):
    from agents.windows.native import LOCK, discover
    from agents.windows.observation import (
        applications,
        DesktopObservation,
    )

    request = observation_request(message)

    if request is None:
        raise PermissionError("Unsupported observation")

    task_id = uuid4().hex

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another desktop task is running.",
            "model": "native-observation",
            "observation": {"status": "busy"},
        }

    try:
        journal.record(task_id, "observation", "executing")

        if request["action"] == "list":
            windows = applications()

            evidence = {"windows": windows}

            names = sorted({
                item["application"] for item in windows
            })

            answer = (
                "Detected supported applications: "
                + ", ".join(names)
                if names else
                "No supported application windows detected."
            )

        else:
            candidates = discover(request["application"])

            if not candidates:
                raise RuntimeError("Application is not open")

            import win32gui

            active = [
                item for item in candidates
                if item["hwnd"] == win32gui.GetForegroundWindow()
            ]

            if len(active) == 1:
                identity = active[0]

            elif len(candidates) == 1:
                identity = candidates[0]

            else:
                raise RuntimeError(
                    "Multiple windows found; select the target window"
                )

            evidence = DesktopObservation(identity).observe()

            answer = (
                f"I inspected {request['application']} and "
                f"identified {evidence['element_count']} "
                "supported interface elements."
            )

        status = "observed"

    except Exception as exc:
        status = "failed"

        evidence = {
            "error_type": type(exc).__name__,
            "reason": str(exc)[:160],
        }

        answer = "Desktop observation could not be completed."

    finally:
        LOCK.release()

    # Avoid storing UI labels or document information in the journal.
    journal.record(
        task_id,
        "observation",
        status,
        {"action": request["action"]},
    )

    return {
        "response": answer,
        "model": "native-observation",
        "task_id": task_id,
        "observation": {
            "status": status,
            "evidence": evidence,
        },
    }
