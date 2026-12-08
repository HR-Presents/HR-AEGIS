"""Native Windows application discovery and hardware monitoring."""

import json
import os
import re
import subprocess
import time
from pathlib import Path

import psutil
import win32gui
import win32process


WINDOWS = Path(os.environ["SystemRoot"])
POWERSHELL = (
    WINDOWS / "System32" / "WindowsPowerShell"
    / "v1.0" / "powershell.exe"
)

SYSTEM_APPS = {
    "task manager": "Taskmgr.exe",
    "control panel": "control.exe",
    "system information": "msinfo32.exe",
    "resource monitor": "resmon.exe",
    "performance monitor": "perfmon.exe",
}


def powershell(script):
    result = subprocess.run(
        [
            str(POWERSHELL),
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop';"
            "[Console]::OutputEncoding="
            "[System.Text.Encoding]::UTF8;" + script,
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    if result.returncode != 0:
        raise RuntimeError("Windows query failed")

    return json.loads(result.stdout.strip() or "null")


def discover_apps():
    data = powershell(
        "Get-StartApps | Select-Object Name,AppID "
        "| ConvertTo-Json -Compress"
    )

    if isinstance(data, dict):
        data = [data]

    return [
        {"name": item["Name"], "id": item["AppID"]}
        for item in (data or [])
        if isinstance(item.get("Name"), str)
        and isinstance(item.get("AppID"), str)
    ]


def resolve_app(name, inventory):
    matches = [
        app for app in inventory
        if app["name"].casefold() == name.casefold()
    ]

    if len(matches) != 1:
        raise ValueError("Application missing or ambiguous")

    return matches[0]


def visible_process_windows(executable):
    matches = []

    def inspect(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return

            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process = psutil.Process(pid)

            if Path(process.exe()).resolve() != executable.resolve():
                return

            title = win32gui.GetWindowText(hwnd)

            if title:
                matches.append({
                    "hwnd": hwnd,
                    "pid": pid,
                    "title": title,
                })
        except (OSError, psutil.Error):
            pass

    win32gui.EnumWindows(inspect, None)
    return matches


def launch_application(name):
    normalized = name.casefold()

    if normalized in SYSTEM_APPS:
        executable = (
            WINDOWS / "System32" / SYSTEM_APPS[normalized]
        )

        if not executable.is_file():
            raise RuntimeError("System application unavailable")

        subprocess.Popen([str(executable)], shell=False)

        deadline = time.monotonic() + 10

        while time.monotonic() < deadline:
            windows = visible_process_windows(executable)

            if windows:
                return {
                    "application": name,
                    "status": "verified_visible",
                    "windows": windows,
                }

            time.sleep(0.25)

        return {
            "application": name,
            "status": "launch_unverified",
        }

    app = resolve_app(name, discover_apps())
    app_id = app["id"]

    if (
        not app_id
        or len(app_id) > 512
        or any(ord(c) < 32 for c in app_id)
        or '"' in app_id
    ):
        raise ValueError("Invalid application identity")

    subprocess.Popen(
        [
            str(WINDOWS / "explorer.exe"),
            "shell:AppsFolder\\" + app_id,
        ],
        shell=False,
    )

    from agents.windows.universal import verify_application

    window = verify_application(app_id)

    if window is not None:
        return {
            "application": app["name"],
            "status": "verified_visible",
            "window": window,
        }

    return {
        "application": app["name"],
        "status": "launch_requested",
        "verification": "Window identity not yet established",
    }


def gpu_telemetry():
    result = {
        "adapters": [],
        "engines": [],
        "adapter_memory": [],
        "unavailable": [],
    }

    queries = {
        "adapters": (
            "Get-CimInstance Win32_VideoController | "
            "Select-Object Name,DriverVersion,Status"
        ),
        "engines": (
            "Get-CimInstance "
            "Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
            "| Select-Object Name,UtilizationPercentage"
        ),
        "adapter_memory": (
            "Get-CimInstance "
            "Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory "
            "| Select-Object Name,DedicatedUsage,SharedUsage"
        ),
    }

    for key, query in queries.items():
        try:
            data = powershell(
                query + " | ConvertTo-Json -Compress"
            )

            result[key] = (
                [data] if isinstance(data, dict)
                else data or []
            )

        except Exception:
            result["unavailable"].append(key)

    # Aggregate process counters by physical GPU engine.
    totals = {}

    for row in result["engines"]:
        name = str(row.get("Name", ""))

        match = re.fullmatch(
            r"pid_\d+_(luid_.+_phys_\d+_eng_\d+_engtype_.+)",
            name,
            re.IGNORECASE,
        )

        if not match:
            continue

        try:
            value = float(row["UtilizationPercentage"])
        except (ValueError, TypeError, KeyError):
            continue

        if 0 <= value <= 100:
            key = match.group(1)
            totals[key] = totals.get(key, 0) + value

    result["busiest_engine_percent"] = (
        round(min(100, max(totals.values())), 1)
        if totals else None
    )

    result["sampled_at"] = time.time()
    return result


def hardware_telemetry():
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(WINDOWS.anchor))

    return {
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "ram_percent": memory.percent,
        "ram_total_gib": round(memory.total / 2**30, 2),
        "ram_available_gib": round(memory.available / 2**30, 2),
        "system_disk_percent": disk.percent,
        "system_disk_free_gib": round(disk.free / 2**30, 2),
    }
