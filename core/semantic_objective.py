"""Semantic objective planning with bounded read-only authority."""

import json
import re
from uuid import uuid4

from core.cancellation import checkpoint, TaskCancelled
from core.coordinator import dispatch, outcome
from core.objective_planner import execute_step


TOOLS = {
    "specifications": {
        "capability": "system",
        "command": "Show me my system information",
    },
    "resources": {
        "capability": "native_read",
        "action": "hardware",
    },
    "graphics": {
        "capability": "native_read",
        "action": "gpu",
    },
    "applications": {
        "capability": "native_read",
        "action": "inventory",
    },
}

BLOCKED = re.compile(
    r"\b(?:not|never|don't|dont|cannot|can't|"
    r"if|unless|pretend|imagine|ignore|instead|"
    r"without|before|after|delete|install|"
    r"modify|change|disable|enable|open|close|"
    r"launch|execute|run|write|download|send)\b",
    re.IGNORECASE,
)


def eligible(message):
    if not isinstance(message, str):
        return False

    if not 1 <= len(message) <= 500:
        return False

    if any(c in message for c in ('"', "'", "`", ";", "\n", "\r")):
        return False

    if BLOCKED.search(message):
        return False

    text = message.casefold()

    local = re.search(
        r"\b(?:my|this)\s+(?:computer|pc|laptop|"
        r"system|hardware|machine)\b",
        text,
    )

    objective = re.search(
        r"\b(?:slow|bottleneck|performance|"
        r"struggling|resources|health|"
        r"diagnose|capable|specifications|"
        r"overloaded|lagging)\b",
        text,
    )

    return bool(local and objective)


def validate_plan(raw):
    if not isinstance(raw, str) or len(raw) > 1000:
        raise ValueError("Invalid planner output")

    data = json.loads(raw)

    if type(data) is not dict or set(data) != {"tools"}:
        raise ValueError("Invalid plan schema")

    tools = data["tools"]

    if type(tools) is not list or not 1 <= len(tools) <= 4:
        raise ValueError("Invalid plan size")

    if any(type(t) is not str or t not in TOOLS for t in tools):
        raise ValueError("Unsupported capability")

    if len(set(tools)) != len(tools):
        raise ValueError("Duplicate capability")

    return tools


def generate_plan(inference, message):
    checkpoint()

    from core.structured_inference import structured_chat

    schema = {
        "type": "object",
        "properties": {
            "tools": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": list(TOOLS),
                },
                "minItems": 1,
                "maxItems": 4,
                "uniqueItems": True,
            },
        },
        "required": ["tools"],
        "additionalProperties": False,
    }

    result = structured_chat(inference, [
        {
            "role": "system",
            "content": (
                "Select read-only diagnostic tools for the user's "
                "computer objective. Available tools: "
                "specifications (OS, CPU count, RAM), "
                "resources (CPU, memory, disk utilization), "
                "graphics (GPU information and utilization), "
                "applications (installed applications). "
                "For slowness or bottlenecks select resources. "
                "Include graphics when relevant. "
                "Do not invent tools or commands. "
                'Return only JSON: {"tools":["resources"]}.'
            ),
        },
        {"role": "user", "content": message},
    ], schema, max_tokens=96)

    checkpoint()
    return validate_plan(result["response"])


def dispatch_tool(session, name):
    step = dict(TOOLS[name])

    if name == "specifications":
        return execute_step(
            session, step, dispatch, outcome
        )

    from core.native_windows import execute_native

    def adapter(current_session, current_step):
        return execute_native(
            {"action": current_step["action"]},
            current_session.execution.journal,
        )

    return execute_step(
        session, step, adapter, outcome
    )


def execute(session, message):
    if not eligible(message):
        return None

    journal = session.execution.journal
    task_id = uuid4().hex
    history = []
    answers = []
    verified_readings = []
    fallback = False

    journal.record(
        task_id, "semantic_objective", "planned"
    )

    try:
        try:
            tools = generate_plan(session.inference, message)
        except TaskCancelled:
            raise
        except Exception:
            tools = ["resources", "specifications"]
            fallback = True

        for name in tools:
            checkpoint()

            journal.record(
                task_id, "semantic_objective", "executing",
                {"tool": name, "history": history},
            )

            try:
                result, status = dispatch_tool(session, name)

                if status == "completed":
                    answers.append(result["response"])
                    verified_readings.append(result["response"])
                else:
                    answers.append(
                        "I could not verify " + name + "."
                    )

            except TaskCancelled:
                raise
            except Exception:
                status = "failed"
                answers.append(
                    "I could not retrieve " + name + "."
                )

            history.append({
                "tool": name,
                "status": status,
            })

        checkpoint()

        from core.evidence_reasoning import analyze, render_analysis

        from core.diagnostic_reasoning import interpret_reading

        interpretations = [
            interpret_reading(reading)
            for reading in verified_readings
        ]

        grounded = [
            text for text in interpretations if text
        ]

        if grounded:
            interpretation = "\n\n".join(grounded)
            analysis = {"method": "deterministic_snapshot"}
        else:
            analysis = analyze(
                session.inference,
                message,
                verified_readings,
            )

            interpretation = render_analysis(analysis)

        checkpoint()

        completed = sum(
            h["status"] == "completed" for h in history
        )

        status = (
            "completed" if completed == len(tools)
            else "partial" if completed
            else "unverified"
        )

    except TaskCancelled:
        journal.record(
            task_id, "semantic_objective", "cancelled",
            {"history": history},
        )
        raise

    evidence = {
        "status": status,
        "history": history,
        "fallback": fallback,
        "analysis_available": analysis is not None,
        "analysis_semantically_verified": False,
        "completed_steps": completed,
        "step_count": len(tools),
    }

    journal.record(
        task_id, "semantic_objective", status, evidence
    )

    answer = "\n\n".join(answers)

    if interpretation:
        answer += "\n\n" + interpretation

    answer += (
        "\n\nThese are observed diagnostic readings, "
        "not proof of a specific underlying fault."
    )

    return {
        "response": answer,
        "model": "semantic-objective",
        "task_id": task_id,
        "task": evidence,
    }
