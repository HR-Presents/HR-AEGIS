"""Execute validated desktop plans through the native engine."""

from uuid import uuid4

from agents.windows.planner import DesktopPlanner


def execute_planned_desktop(inference, message, journal):
    from core.windows import execute_desktop

    task_id = uuid4().hex
    history = []

    journal.record(task_id, "desktop_plan", "planning")

    try:
        commands = DesktopPlanner(inference).propose(message)

        if not commands:
            raise ValueError("No supported plan")

    except Exception as exc:
        journal.record(
            task_id,
            "desktop_plan",
            "rejected",
            {"error_type": type(exc).__name__},
        )

        return {
            "response": (
                "I could not establish a supported desktop plan. "
                "No planned actions were executed."
            ),
            "model": "local-desktop-planner",
            "task_id": task_id,
            "desktop": {
                "status": "rejected",
                "reason": str(exc)[:160],
                "history": [],
            },
        }

    journal.record(
        task_id,
        "desktop_plan",
        "executing",
        {"commands": commands},
    )

    status = "verified"

    for command in commands:
        try:
            result = execute_desktop(command, journal)

            history.append({
                "command": command,
                "result": result,
            })

            if result.get("desktop", {}).get("status") != "verified":
                status = "unverified"
                break

        except Exception as exc:
            history.append({
                "command": command,
                "error_type": type(exc).__name__,
            })

            status = "unverified"
            break

    journal.record(
        task_id,
        "desktop_plan",
        status,
        {"history": history},
    )

    if status == "verified":
        answer = " ".join(
            item["result"]["response"]
            for item in history
        )
    else:
        answer = (
            "The desktop plan stopped before full verification. "
            "Some earlier actions may have completed."
        )

    return {
        "response": answer,
        "model": "local-desktop-planner",
        "task_id": task_id,
        "desktop": {
            "status": status,
            "commands": commands,
            "history": history,
        },
    }
