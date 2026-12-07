"""Observation-grounded local system capability."""

import platform
import psutil

from core.tools import Tool


def system_information():
    memory = psutil.virtual_memory()

    return {
        "operating_system": platform.system(),
        "release": platform.release(),
        "architecture": platform.machine(),
        "logical_processors": psutil.cpu_count(),
        "memory_total_gib": round(memory.total / 2**30, 2),
        "memory_available_gib": round(memory.available / 2**30, 2),
    }


def verify_system_information(result):
    return (
        isinstance(result, dict)
        and bool(result.get("operating_system"))
        and isinstance(result.get("logical_processors"), int)
        and result["logical_processors"] > 0
        and result.get("memory_total_gib", 0) > 0
        and 0 <= result.get("memory_available_gib", -1)
        <= result["memory_total_gib"]
    )


def register_capabilities(registry):
    registry.register(Tool(
        name="system_information",
        execute=system_information,
        verify=verify_system_information,
        read_only=True,
    ))
