"""Task-scoped native desktop execution."""

from uuid import uuid4

from agents.windows.intent import desktop_plan


def execute_desktop(message, journal):
    plan = desktop_plan(message)

    if not plan:
        raise PermissionError("Unsupported desktop instruction")

    from agents.windows.native import (
        LOCK, launch, write_notepad, check_cancel
    )

    task_id = uuid4().hex
    history = []

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another desktop task is running.",
            "model": "native-windows",
            "desktop": {"status": "busy"},
        }

    try:
        journal.record(task_id, "windows", "executing")

        for step in plan:
            check_cancel()

            if step["action"] == "launch":
                identity = launch(step["application"])

                evidence = {
                    "application": identity["application"],
                    "hwnd": identity["hwnd"],
                    "verified": True,
                }

            elif step["action"] == "calculate":
                from agents.windows.interaction import calculate

                evidence = calculate(step["expression"])

            elif step["action"] == "write_notepad":
                evidence = write_notepad(step["text"])

            else:
                raise PermissionError("Unsupported action")

            history.append(evidence)

            journal.record(
                task_id, "windows", "executing",
                {"history": history},
            )

        status = "verified"

        if plan[0]["action"] == "calculate":
            answer = (
                "I calculated the result in Windows Calculator "
                f"and verified that it is {history[-1]['actual']}."
            )

        elif plan[0]["action"] == "write_notepad":
            answer = "I opened Notepad and verified the requested text."
        else:
            names = ", ".join(
                item["application"] for item in history
            )

            answer = f"I opened and verified {names}."

    except Exception as exc:
        status = "unverified"

        history.append({
            "error_type": type(exc).__name__,
            "reason": str(exc)[:200],
        })

        answer = (
            "The desktop task stopped before full verification. "
            "Some actions may already have occurred."
        )

    finally:
        LOCK.release()

    journal.record(
        task_id, "windows", status,
        {"history": history},
    )

    return {
        "response": answer,
        "model": "native-windows",
        "task_id": task_id,
        "desktop": {
            "status": status,
            "history": history,
        },
    }
