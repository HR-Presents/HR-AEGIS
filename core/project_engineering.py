"""Shared assistant project engineering integration."""

from uuid import uuid4

from agents.coding.project import ProjectEngineer


def execute_project(inference, objective, journal):
    task_id = uuid4().hex

    journal.record(
        task_id, "project_engineering", "executing"
    )

    try:
        result = ProjectEngineer(inference).create(objective)

        journal.record(
            task_id,
            "project_engineering",
            result["status"],
            {
                "project_id": result.get("project_id"),
                "files": result.get("files", []),
            },
        )

        if result["status"] == "project_created":
            files = "\n".join(
                "- " + item["path"]
                for item in result["files"]
            )

            answer = (
                "I created a multi-file Python project.\n\n"
                + files
                + "\n\nLocation: "
                + result["path"]
                + "\n\nAll source files passed syntax validation. "
                + "Runtime behavior has not yet been tested."
            )

        else:
            answer = (
                "Project generation was incomplete. "
                "No generated code was executed."
            )

        return {
            "response": answer,
            "model": "local-project-engineer",
            "task_id": task_id,
            "project": result,
        }

    except Exception as exc:
        journal.record(
            task_id,
            "project_engineering",
            "failed",
            {"error_type": type(exc).__name__},
        )

        return {
            "response": "Project generation failed.",
            "model": "local-project-engineer",
            "task_id": task_id,
            "project": {
                "status": "failed",
                "error_type": type(exc).__name__,
            },
        }
