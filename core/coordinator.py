import re
from uuid import uuid4

from core.router import route_instruction
from agents.windows.intent import desktop_plan
from agents.coding.intent import programming_objective
from agents.coding.project_intent import project_objective
from agents.research.intent import research_objective
from agents.research.deep_intent import deep_research_objective


SEPARATOR = re.compile(
    r"(?:,\s*|\s+)(?:and\s+)?then\s+",
    re.IGNORECASE,
)


def normalize_step(command):
    from core.conversational import normalize_conversation

    text = command.strip()

    if re.search(
        r"\b(?:not|never|don't|dont|cannot|can't|"
        r"unless|if|pretend|imagine|instead|"
        r"without|before|after)\b",
        text, re.IGNORECASE,
    ):
        raise ValueError("Conditional or negated instruction")

    text = re.sub(
        r"^(?:(?:hey|hello|hi|aegis|okay|ok)[\s,!.]+)+",
        "", text, flags=re.IGNORECASE,
    )

    text = re.sub(
        r"^(?:can|could|would|will)\s+you\s+",
        "", text, flags=re.IGNORECASE,
    )

    text = re.sub(
        r"^please\s+", "", text,
        flags=re.IGNORECASE,
    )

    text = text.rstrip(" .!?")

    text = re.sub(
        r"(?:\s*,?\s+(?:please|for me))+$",
        "", text, flags=re.IGNORECASE,
    ).strip()

    if not text:
        raise ValueError("Empty task step")

    return normalize_conversation(text)


def classify(command):
    if route_instruction(command) == "system_information":
        return "system"

    plan = desktop_plan(command)

    if plan and len(plan) == 1:
        if plan[0]["action"] in {"launch", "calculate"}:
            return "windows"

    from core.native_windows import native_request

    request = native_request(command)

    if request and request["action"] in {
        "gpu", "hardware", "inventory"
    }:
        return "native_read"

    objective = programming_objective(command)
    if objective and len(objective) <= 600:
        return "programming"

    if project_objective(command):
        return "project"

    query = deep_research_objective(command)
    if query and len(query) <= 300:
        return "deep_research"

    query = research_objective(command)
    if query and len(query) <= 300:
        return "research"

    return None


def build_plan(message):
    if not SEPARATOR.search(message):
        return None

    if len(message) > 1000:
        raise ValueError("Task too long")

    if any(c in message for c in ('"', '`', ';', '\n')):
        raise ValueError("Ambiguous task boundaries")

    if re.search(
        r"\b(?:never|not|unless|if|pretend|hypothetical|"
        r"don't|ignore|instead|otherwise)\b",
        message,
        re.IGNORECASE,
    ):
        raise ValueError("Conditional or negated task")

    commands = [
        normalize_step(part.strip(" ,.!?"))
        for part in SEPARATOR.split(message)
    ]

    if not 2 <= len(commands) <= 5:
        raise ValueError("Task must contain 2 to 5 steps")

    if len(set(c.casefold() for c in commands)) != len(commands):
        raise ValueError("Duplicate steps")

    plan = []

    for command in commands:
        capability = classify(command)

        if capability is None:
            raise ValueError("Unsupported step: " + command)

        plan.append({
            "command": command,
            "capability": capability,
        })

    return plan


def outcome(capability, result):
    if not isinstance(result, dict):
        return "unverified"

    key, allowed = {
        "system": ("task", {"verified"}),
        "windows": ("desktop", {"verified"}),
        "native_read": ("desktop", {"observed", "verified"}),
        "programming": ("programming", {"execution_passed"}),
        "project": ("project", {"project_created"}),
        "research": ("research", {"research_completed"}),
        "deep_research": ("research", {"research_completed"}),
    }[capability]

    evidence = result.get(key)

    if not isinstance(evidence, dict):
        return "unverified"

    if evidence.get("status") not in allowed:
        return "unverified"

    if capability == "project":
        quality = evidence.get("quality") or {}

        if quality.get("status") not in {
            "execution_passed", "acceptance_passed"
        }:
            return "unverified"

        if quality.get("runtime_tested") is not True:
            return "unverified"

    if capability in {"research", "deep_research"}:
        if not evidence.get("sources"):
            return "unverified"

    return "completed"


def dispatch(session, step):
    capability = step["capability"]
    command = step["command"]
    journal = session.execution.journal
    inference = session.inference

    if capability == "system":
        task = session.execution.run(
            "system_information",
            authorized_capabilities={"system_information"},
        )

        data = task.get("evidence", {})
        if task.get("status") == "verified":
            response = (
                f"Your computer runs "
                f"{data.get('operating_system', 'Windows')} "
                f"{data.get('release', '')}. "
            )
            cpu = data.get("logical_processors",
                           data.get("logical_cpus"))
            ram = data.get("memory_total_gib",
                           data.get("total_ram_gib"))
            if cpu is not None:
                response += f"It has {cpu} logical processors. "
            if ram is not None:
                response += f"Total RAM is {ram} GiB."
            response = response.strip()
        else:
            response = "I couldn't verify your system information."

        return {
            "task": task,
            "response": response,
        }

    if capability == "windows":
        from core.windows import execute_desktop
        return execute_desktop(command, journal)

    if capability == "native_read":
        from core.native_windows import (
            native_request, execute_native
        )

        request = native_request(command)

        if not request or request["action"] not in {
            "gpu", "hardware", "inventory"
        }:
            raise PermissionError("Invalid diagnostic request")

        return execute_native(request, journal)

    if capability == "programming":
        from core.programming import execute_programming
        return execute_programming(
            inference, programming_objective(command), journal
        )

    if capability == "project":
        from core.project_engineering import execute_project
        return execute_project(
            inference, project_objective(command), journal
        )

    if capability == "research":
        from core.research import execute_research
        return execute_research(
            inference, research_objective(command), journal
        )

    if capability == "deep_research":
        from core.deep_research import execute_deep_research
        return execute_deep_research(
            inference, deep_research_objective(command), journal
        )

    raise PermissionError("Unsupported capability")


def coordinate(session, message):
    try:
        plan = build_plan(message)

        if plan is None:
            from core.objective_planner import expand_objective
            plan = expand_objective(message)

    except ValueError as exc:
        return {
            "response": "Multi-step task rejected: " + str(exc),
            "model": "task-coordinator",
            "task": {"status": "rejected"},
        }

    if plan is None:
        return None

    task_id = uuid4().hex
    journal = session.execution.journal
    history = []
    answers = []

    journal.record(
        task_id, "multi_step", "planned",
        {"step_count": len(plan)},
    )

    for index, step in enumerate(plan, 1):
        journal.record(
            task_id, "multi_step", "executing",
            {"current_step": index, "history": history},
        )

        try:
            from agents.windows.native import check_cancel

            check_cancel()

            from core.objective_planner import execute_step

            result, status = execute_step(
                session, step, dispatch, outcome
            )

            child = result.get("task") or {}
            child_id = result.get("task_id") or child.get("task_id")

            answers.append(
                result.get(
                    "response", "No response available."
                )
            )

            history.append({
                "step": index,
                "capability": step["capability"],
                "status": status,
                "child_task_id": child_id,
            })

        except Exception as exc:
            from core.cancellation import TaskCancelled

            status = (
                "cancelled"
                if isinstance(exc, TaskCancelled)
                else "failed"
            )

            history.append({
                "step": index,
                "capability": step["capability"],
                "status": status,
                "error_type": type(exc).__name__,
            })

        if status != "completed":
            break

    completed = sum(
        item["status"] == "completed"
        for item in history
    )

    status = (
        "completed"
        if completed == len(plan)
        else "stopped"
    )

    evidence = {
        "status": status,
        "step_count": len(plan),
        "completed_steps": completed,
        "history": history,
    }

    journal.record(
        task_id, "multi_step", status, evidence
    )

    summary = "\n\n".join(answers)

    if status == "stopped":
        summary += (
            "\n\nI couldn't complete the remaining actions. "
            "Any actions already performed may remain in effect."
        )

    if not summary.strip():
        summary = "I couldn't complete this request."

    return {
        "response": summary.strip(),
        "model": "task-coordinator",
        "task_id": task_id,
        "task": evidence,
    }
