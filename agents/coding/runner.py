"""Restricted container execution for generated Python programs."""

import subprocess
import shutil
import threading
import time

from uuid import uuid4

from core.cancellation import checkpoint, TaskCancelled


IMAGE = (
    "python@sha256:"
    "5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
)

MAX_SOURCE_BYTES = 256 * 1024
MAX_OUTPUT_BYTES = 64 * 1024


class IsolatedRunner:
    def __init__(self):
        self.docker = shutil.which("docker")

        if not self.docker:
            raise RuntimeError("Optional Docker backend unavailable")

    def run(self, source, timeout=15):
        if not isinstance(source, str):
            raise ValueError("Invalid Python source")

        data = source.encode("utf-8")

        if not data or len(data) > MAX_SOURCE_BYTES:
            raise ValueError("Invalid source size")

        if not 1 <= timeout <= 60:
            raise ValueError("Invalid execution timeout")

        checkpoint()

        name = "aegis-" + uuid4().hex

        command = [
            self.docker,
            "run",
            "--rm",
            "--interactive",
            "--name", name,
            "--pull", "never",
            "--network", "none",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--memory", "256m",
            "--memory-swap", "256m",
            "--cpus", "1",
            "--pids-limit", "32",
            "--user", "65534:65534",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",
            "--log-driver", "none",
            "--ulimit", "nofile=256:256",
            "--ulimit", "core=0:0",
            IMAGE,
            "python", "-I", "-B", "-u", "-",
        ]

        started = time.monotonic()

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
        )

        output = {
            "stdout": bytearray(),
            "stderr": bytearray(),
        }

        exceeded = threading.Event()
        errors = []

        def collect(stream, key):
            try:
                while True:
                    chunk = stream.read1(4096)

                    if not chunk:
                        break

                    remaining = (
                        MAX_OUTPUT_BYTES - len(output[key])
                    )

                    output[key].extend(
                        chunk[:max(0, remaining)]
                    )

                    if len(chunk) > remaining:
                        exceeded.set()

            except Exception as exc:
                errors.append(type(exc).__name__)

        def send():
            try:
                process.stdin.write(data)
                process.stdin.close()
            except (BrokenPipeError, OSError):
                pass

        workers = [
            threading.Thread(
                target=collect,
                args=(process.stdout, "stdout"),
                daemon=True,
            ),
            threading.Thread(
                target=collect,
                args=(process.stderr, "stderr"),
                daemon=True,
            ),
            threading.Thread(
                target=send,
                daemon=True,
            ),
        ]

        for worker in workers:
            worker.start()

        status = None
        cleanup_confirmed = False

        try:
            while process.poll() is None:
                checkpoint()

                if exceeded.is_set():
                    status = "output_limit"
                    break

                if time.monotonic() - started > timeout:
                    status = "timeout"
                    break

                time.sleep(0.05)

        except TaskCancelled:
            status = "cancelled"

        finally:
            if process.poll() is None:
                process.kill()

            process.wait(timeout=5)

            try:
                cleanup = subprocess.run(
                    [self.docker, "rm", "-f", name],
                    capture_output=True,
                    timeout=10,
                )

                cleanup_confirmed = (
                    cleanup.returncode == 0
                    or b"No such container" in cleanup.stderr
                )

            except (OSError, subprocess.TimeoutExpired):
                cleanup_confirmed = False

            for worker in workers:
                worker.join(timeout=2)

            for stream in (
                process.stdin,
                process.stdout,
                process.stderr,
            ):
                if stream and not stream.closed:
                    stream.close()

        if exceeded.is_set() and status != "cancelled":
            status = "output_limit"

        if errors or not cleanup_confirmed:
            status = "infrastructure_error"

        if status is None:
            status = (
                "completed"
                if process.returncode == 0
                else "failed"
            )

        return {
            "status": status,
            "exit_code": process.returncode,
            "stdout": output["stdout"].decode(
                "utf-8", errors="replace"
            ),
            "stderr": output["stderr"].decode(
                "utf-8", errors="replace"
            ),
            "cleanup_confirmed": cleanup_confirmed,
            "seconds": round(
                time.monotonic() - started, 3
            ),
        }
