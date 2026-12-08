"""Development-only inference supervisor for A.E.G.I.S."""

import os
import socket
import subprocess
import time
from pathlib import Path

import httpx

from runtime.inference import ENDPOINT
from runtime.lifecycle import ProcessJob

ROOT = Path(__file__).resolve().parents[1]
PORT = 18214


class InferenceService:
    def __init__(self, executable, models):
        self.executable = Path(executable)
        self.models = Path(models)
        self.process = None
        self.job = None
        self.log = None

    def start(self):
        if not self.executable.is_file():
            raise RuntimeError("Inference executable missing")

        if not self.models.is_dir():
            raise RuntimeError("Model directory missing")

        with socket.socket() as probe:
            probe.bind(("127.0.0.1", PORT))

        directory = Path.cwd() / ".runtime" / "logs"
        directory.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env.update({
            "OLLAMA_HOST": "127.0.0.1:18214",
            "OLLAMA_MODELS": str(self.models),
            "OLLAMA_NO_CLOUD": "1",
            "OLLAMA_NUM_PARALLEL": "1",
            "OLLAMA_MAX_LOADED_MODELS": "1",
        })

        self.log = open(
            directory / "inference.log", "ab"
        )

        try:
            self.job = ProcessJob()
            self.process = subprocess.Popen(
                [str(self.executable), "serve"],
                env=env,
                cwd=str(ROOT),
                stdin=subprocess.DEVNULL,
                stdout=self.log,
                stderr=self.log,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                ),
            )

            self.job.attach(self.process.pid)

            deadline = time.monotonic() + 60

            with httpx.Client(
                timeout=2,
                trust_env=False,
                follow_redirects=False,
            ) as client:

                while time.monotonic() < deadline:
                    if self.process.poll() is not None:
                        raise RuntimeError(
                            "Inference service exited"
                        )

                    try:
                        response = client.get(
                            ENDPOINT + "/api/version"
                        )

                        if response.status_code == 200:
                            return response.json()

                    except httpx.RequestError:
                        pass

                    time.sleep(0.5)

            raise RuntimeError("Inference startup timed out")

        except BaseException:
            self.stop()
            raise

    def stop(self):
        try:
            if (
                self.process is not None
                and self.process.poll() is None
            ):
                self.process.terminate()

                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
        finally:
            if self.job is not None:
                self.job.close()
                self.job = None

            if self.log:
                self.log.close()
                self.log = None
