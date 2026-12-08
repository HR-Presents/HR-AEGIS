"""Bounded natural-language Windows monitoring requests."""

import re
from uuid import uuid4


GPU_REQUEST = (
    r"(?:show|tell|check|display|get)"
    r"(?: me)?(?: my| the)? "
    r"(?:gpu usage|gpu utilization|gpu information|"
    r"gpu memory|how much gpu(?: i am using| i'm using)?)"
)


def native_request(message):
    text = " ".join(message.strip().split()).rstrip(".!?")
    lower = text.casefold()

    if re.search(
        r"\b(?:not|never|don't|unless|if|pretend|without)\b",
        lower,
    ):
        return None

    if any(c in message for c in ('"', '`', ';', '\n')):
        return None

    if re.fullmatch(
        rf"(?:please )?(?:open|launch|start) "
        rf"(?:the )?task manager and {GPU_REQUEST}",
        lower,
    ):
        return {"action": "task_manager_gpu"}

    if re.fullmatch(
        rf"(?:please )?{GPU_REQUEST}", lower
    ) or lower in {
        "how much gpu am i using",
        "what is my gpu usage",
        "what is my gpu utilization",
    }:
        return {"action": "gpu"}

    if re.fullmatch(
        r"(?:please )?(?:show|list) "
        r"(?:me )?(?:my |the )?installed "
        r"(?:apps|applications)",
        lower,
    ):
        return {"action": "inventory"}

    if lower in {
        "show my hardware usage",
        "show me hardware usage",
        "show system performance",
        "check my computer performance",
    }:
        return {"action": "hardware"}

    match = re.fullmatch(
        r"(?:please )?(?:open|launch|start) "
        r"(?:the )?([A-Za-z0-9][A-Za-z0-9 .+()_-]{0,79})",
        text,
        re.IGNORECASE,
    )

    if match:
        name = match.group(1).strip()

        if re.search(
            r"\b(?:and|then|or|with|using|after|before)\b",
            name,
            re.IGNORECASE,
        ):
            return None

        return {"action": "launch", "name": name}

    return None


def execute_native(request, journal):
    from agents.windows.discovery import (
        discover_apps,
        launch_application,
        gpu_telemetry,
        hardware_telemetry,
    )
    from agents.windows.native import LOCK

    task_id = uuid4().hex
    action = request["action"]

    if not LOCK.acquire(blocking=False):
        return {
            "response": "Another Windows task is running.",
            "model": "native-windows",
        }

    evidence = {}
    status = "unverified"

    try:
        journal.record(task_id, action, "executing")

        if action in {"gpu", "task_manager_gpu"}:
            if action == "task_manager_gpu":
                evidence["launch"] = launch_application(
                    "Task Manager"
                )

            data = gpu_telemetry()
            evidence["gpu"] = data

            names = [
                row["Name"]
                for row in data["adapters"]
                if row.get("Name")
            ]

            answer = (
                "Detected graphics adapters: "
                + ", ".join(names) + ". "
                if names else
                "Graphics adapter identification unavailable. "
            )

            usage = data["busiest_engine_percent"]

            if usage is not None:
                answer += (
                    f"The busiest GPU engine is currently "
                    f"at {usage} percent utilization. "
                )
                status = "observed"
            else:
                answer += (
                    "Live GPU utilization is unavailable. "
                )

            for row in data["adapter_memory"]:
                try:
                    dedicated = int(row["DedicatedUsage"]) / 2**20
                    shared = int(row["SharedUsage"]) / 2**20
                except (ValueError, TypeError, KeyError):
                    continue

                answer += (
                    f"One adapter reports {dedicated:.0f} MiB "
                    f"dedicated and {shared:.0f} MiB shared "
                    "memory usage. "
                )

            if action == "task_manager_gpu":
                launched = evidence["launch"]["status"]

                answer = (
                    "Task Manager is visible. "
                    if launched == "verified_visible"
                    else "Task Manager launch is unverified. "
                ) + answer

                answer += (
                    "These readings come from Windows performance "
                    "counters, not the Task Manager display."
                )

        elif action == "inventory":
            apps = discover_apps()
            evidence["applications"] = [
                app["name"] for app in apps
            ]
            status = "observed"

            answer = (
                f"I discovered {len(apps)} registered applications. "
                "You can view the full list in execution evidence."
            )

        elif action == "hardware":
            data = hardware_telemetry()
            evidence["hardware"] = data
            status = "observed"

            answer = (
                f"CPU utilization is {data['cpu_percent']} percent. "
                f"RAM usage is {data['ram_percent']} percent. "
                f"Your system drive is "
                f"{data['system_disk_percent']} percent full."
            )

        elif action == "launch":
            data = launch_application(request["name"])
            evidence["launch"] = data
            status = data["status"]

            if status == "verified_visible":
                answer = (
                    f"I opened and verified {data['application']}."
                )
            else:
                answer = (
                    f"I requested Windows to open "
                    f"{data['application']}, but cannot yet "
                    "verify its window."
                )

        else:
            raise ValueError("Unsupported action")

    except Exception as exc:
        status = "failed"
        evidence["error_type"] = type(exc).__name__
        answer = (
            "I could not complete the Windows request. "
            "Some requested actions may already have occurred."
        )

    finally:
        LOCK.release()

    journal.record(task_id, action, status, evidence)

    return {
        "response": answer,
        "model": "native-windows",
        "task_id": task_id,
        "desktop": {
            "status": status,
            "evidence": evidence,
        },
    }
