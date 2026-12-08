import json
import re
from uuid import uuid4
from core.cancellation import checkpoint, TaskCancelled

TOOLS = {
    "system_information": "Operating system, CPU count and RAM",
    "hardware": "Current CPU, RAM and disk utilization",
    "gpu": "Graphics adapters and GPU utilization",
}

def eligible(message):
    text = message.casefold().strip(" .!?")

    if len(text) > 500:
        return False

    if not re.fullmatch(
        r"(?:(?:can|could|would) you )?"
        r"(?:check|inspect|assess|diagnose|analyze|analyse|"
        r"review|monitor) (?:my|this) "
        r"(?:computer|pc|laptop|system)"
        r"(?: (?:resources|resource usage|performance|"
        r"health|hardware|utilization|usage))?",
        text,
    ):
        return False

    return True


def validate_plan(raw):
    data = json.loads(raw)

    if type(data) is not dict or set(data) != {"tools"}:
        raise ValueError("Invalid plan schema")

    tools = data["tools"]

    if type(tools) is not list or not 1 <= len(tools) <= 3:
        raise ValueError("Invalid plan size")

    if any(type(t) is not str or t not in TOOLS for t in tools):
        raise ValueError("Unsupported tool")

    if len(set(tools)) != len(tools):
        raise ValueError("Duplicate tools")

    return tools


def plan(inference, message):
    result = inference.chat([
        {
            "role": "system",
            "content": (
                "You are a local computer diagnostic planner. "
                "Select the read-only tools necessary to answer "
                "the user's request. Available tools: "
                + json.dumps(TOOLS)
                + '. Return only JSON: {"tools":["hardware"]}. '
                "For broad resource or performance assessments, "
                "include hardware and gpu. Include system_information "
                "when system specifications are useful. "
                "Never generate commands or other fields."
            ),
        },
        {"role": "user", "content": message},
    ])

    return validate_plan(result["response"])


def execute(session, message):
    if not eligible(message):
        return None

    from core.native_windows import execute_native
    from core.coordinator import dispatch

    journal = session.execution.journal
    task_id = uuid4().hex
    fallback = False

    try:
        tools = plan(session.inference, message)
    except TaskCancelled:
        raise
    except Exception:
        tools = ["hardware", "gpu"]
        fallback = True

    history = []
    answers = []

    journal.record(
        task_id, "diagnostic_plan", "planned",
        {"tools": tools, "fallback": fallback},
    )

    for tool in tools:
        status = "unverified"

        try:
            checkpoint()

            if tool == "system_information":
                result = dispatch(session, {
                    "capability": "system",
                    "command": "Show me my system information",
                })
                evidence = result.get("task", {})
                accepted = {"verified"}
            else:
                result = execute_native(
                    {"action": tool}, journal
                )
                evidence = result.get("desktop", {})
                accepted = {"observed", "verified"}

            if evidence.get("status") in accepted:
                status = "completed"
                answers.append(result["response"])
            else:
                answers.append(
                    "I couldn't verify the requested "
                    + tool.replace("_", " ") + " readings."
                )

        except TaskCancelled:
            journal.record(
                task_id, "diagnostic_plan", "cancelled",
                {"history": history},
            )
            raise
        except Exception:
            answers.append(
                "I couldn't retrieve "
                + tool.replace("_", " ") + " readings."
            )

        history.append({
            "tool": tool,
            "status": status,
        })

        journal.record(
            task_id, "diagnostic_plan", "executing",
            {"history": history},
        )

    completed = sum(
        item["status"] == "completed"
        for item in history
    )

    status = (
        "completed" if completed == len(tools)
        else "partial" if completed
        else "unverified"
    )

    evidence = {
        "status": status,
        "history": history,
        "completed_steps": completed,
        "step_count": len(tools),
        "fallback": fallback,
    }

    journal.record(
        task_id, "diagnostic_plan", status, evidence
    )

    return {
        "response": "\n\n".join(answers),
        "model": "diagnostic-planner",
        "task_id": task_id,
        "task": evidence,
    }
