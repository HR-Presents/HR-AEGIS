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

        if result["status"] == "project_created":
            from agents.coding.project_quality import ProjectQuality

            from agents.coding.acceptance import generate_acceptance
            from agents.coding.workspace import CodingWorkspace

            acceptance = generate_acceptance(
                inference, result["path"]
            )

            if acceptance is not None:
                workspace = CodingWorkspace(result["path"])

                workspace.write(
                    "verification/acceptance.py",
                    acceptance,
                    None,
                )

            quality = ProjectQuality(inference).verify(
                result["path"],
                acceptance=acceptance,
            )

            result["acceptance_generated"] = (
                acceptance is not None
            )

            from agents.coding.quality_checks import architecture_issues

            workspace = CodingWorkspace(result["path"])

            current_sources = {
                item["path"]: workspace.read(item["path"])["content"]
                for item in quality["files"]
            }

            result["architecture_issues"] = architecture_issues(
                current_sources
            )

            result["quality"] = quality
            result["files"] = quality["files"]
            result["runtime_tested"] = quality["runtime_tested"]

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
                + "Verification: "
            )

            quality_status = result["quality"]["status"]

            if quality_status == "acceptance_passed":
                answer += (
                    "The generated functional tests passed "
                    "in the isolated environment. "
                    "Independent acceptance testing is still recommended."
                )
            elif quality_status == "execution_passed":
                answer += (
                    "The project ran successfully, but functional "
                    "correctness has not been established."
                )
            else:
                answer += (
                    "I created the source files, but could not "
                    "fully verify the requested functionality."
                )

            if result.get("architecture_issues"):
                answer += (
                    "\n\nThe project contains repeated function names "
                    "across modules. Architectural review is recommended."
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
