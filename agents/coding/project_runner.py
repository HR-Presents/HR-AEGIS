"""Multi-file execution through the existing restricted runner."""

import json
import re

from agents.coding.runner import IsolatedRunner


def build_bundle(files, acceptance=None):
    if type(files) is not dict or not 2 <= len(files) <= 5:
        raise ValueError("Invalid project files")

    if "main.py" not in files:
        raise ValueError("Missing project entrypoint")

    for name, content in files.items():
        if not re.fullmatch(
            r"[a-z][a-z0-9_]{0,39}\.py", name
        ):
            raise ValueError("Unsafe module filename")

        if not isinstance(content, str):
            raise ValueError("Invalid module content")

        if len(content.encode("utf-8")) > 32768:
            raise ValueError("Module too large")

        compile(content, name, "exec")

    if acceptance is not None:
        if not isinstance(acceptance, str):
            raise ValueError("Invalid acceptance source")

        if len(acceptance.encode("utf-8")) > 8192:
            raise ValueError("Acceptance source too large")

        compile(acceptance, "acceptance.py", "exec")

    payload = json.dumps(files, ensure_ascii=True)

    bootstrap = """
import json
import os
import pathlib
import runpy
import sys
import tempfile

files = json.loads(PAYLOAD)

root = pathlib.Path(
    tempfile.mkdtemp(prefix="aegis-project-", dir="/tmp")
)

for filename, content in files.items():
    (root / filename).write_text(
        content, encoding="utf-8"
    )

os.chdir(root)
sys.path.insert(0, str(root))
"""

    bootstrap = bootstrap.replace(
        "PAYLOAD", repr(payload), 1
    )

    if acceptance is None:
        bootstrap += (
            '\nrunpy.run_path(str(root / "main.py"), '
            'run_name="__main__")\n'
        )
    else:
        bootstrap += (
            "\nexec(compile("
            + repr(acceptance)
            + ', "acceptance.py", "exec"), '
            '{"__name__": "__main__"})\n'
        )

    return bootstrap


class ProjectRunner:

    def __init__(self, runner=None):
        self.runner = (
            runner if runner is not None
            else IsolatedRunner()
        )

    def run(self, files, acceptance=None, timeout=15):
        source = build_bundle(files, acceptance)

        return self.runner.run(
            source,
            timeout=timeout,
        )


def execution_passed(result):
    return (
        result.get("status") == "completed"
        and result.get("exit_code") == 0
        and result.get("cleanup_confirmed") is True
    )
