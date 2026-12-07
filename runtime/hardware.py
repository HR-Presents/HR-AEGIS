"""Hardware-adaptive runtime policy for A.E.G.I.S."""

import os
import platform
import shutil
import subprocess

import psutil

GIB = 1024 ** 3


def detect_hardware():
    memory = psutil.virtual_memory()
    logical = psutil.cpu_count(logical=True) or 1
    physical = psutil.cpu_count(logical=False) or logical

    gpu_memory = 0
    executable = shutil.which("nvidia-smi")

    if executable:
        try:
            result = subprocess.run(
                [
                    executable,
                    "--query-gpu=memory.free",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                ),
            )

            gpu_memory = max(
                [
                    int(line.strip())
                    for line in result.stdout.splitlines()
                    if line.strip().isdigit()
                ],
                default=0,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    return {
        "platform": platform.system(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "physical_cores": physical,
        "logical_cores": logical,
        "ram_gib": round(memory.total / GIB, 2),
        "available_ram_gib": round(memory.available / GIB, 2),
        "gpu_free_mib": gpu_memory,
        "disk_free_gib": round(
            shutil.disk_usage(os.getcwd()).free / GIB, 2
        ),
    }


def select_profile(hardware, force_cpu=False):
    ram = hardware["ram_gib"]
    available = hardware["available_ram_gib"]

    if ram < 4 or available < 3:
        raise RuntimeError("Insufficient available memory")

    gpu = (
        hardware["gpu_free_mib"] >= 5120
        and ram >= 8
        and available >= 5
        and not force_cpu
    )

    if gpu:
        model = "qwen3.5:4b"
        acceleration = "auto"
    elif ram >= 8 and available >= 5:
        model = "qwen3.5:2b"
        acceleration = "cpu"
    else:
        model = "qwen3.5:0.8b"
        acceleration = "cpu"

    threads = max(
        1,
        min(
            hardware["physical_cores"],
            max(1, hardware["logical_cores"] - 2),
            6,
        ),
    )

    return {
        "model": model,
        "acceleration": acceleration,
        "num_thread": threads,
        "num_ctx": 4096 if available >= 6 else 2048,
        "num_batch": 128,
        "keep_alive": "10m",
        "runtime_validated": False,
    }
