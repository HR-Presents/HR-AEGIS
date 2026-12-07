"""Shared programming capability adapter."""

from agents.coding.workflow import ProgrammingWorkflow


def execute_programming(inference, objective, journal):
    from uuid import uuid4

    task_id = uuid4().hex

    journal.record(
        task_id, "programming", "planned"
    )

    try:
        journal.record(
            task_id, "programming", "executing"
        )

        result = ProgrammingWorkflow(
            inference
        ).execute(objective)

        status = result["status"]

        journal.record(
            task_id,
            "programming",
            status,
            {
                "project_id": result["project_id"],
                "file": result.get("file"),
                "attempts": len(result["history"]),
            },
        )

        if status == "execution_passed":
            answer = (
                "I created the Python program and it ran "
                "successfully in the isolated environment. "
                "Its full functional correctness has not "
                "been independently verified."
            )

        elif status == "created_unexecuted":
            answer = (
                "I created the Python source and validated "
                "its syntax. Isolated execution is unavailable."
            )

        else:
            answer = (
                "I could not complete the programming task "
                "successfully. The attempt history is available."
            )

        return {
            "response": answer,
            "model": "local-programming-agent",
            "task_id": task_id,
            "programming": result,
        }

    except Exception as exc:
        journal.record(
            task_id,
            "programming",
            "failed",
            {"error_type": type(exc).__name__},
        )

        return {
            "response": "The programming task failed.",
            "model": "local-programming-agent",
            "task_id": task_id,
        }
