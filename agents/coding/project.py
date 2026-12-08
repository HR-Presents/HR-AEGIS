"""Bounded autonomous multi-file Python project generation."""

import ast

from agents.coding.structured_generation import generate
import hashlib
import json
import re

from pathlib import Path
from uuid import uuid4

from agents.coding.workspace import CodingWorkspace
from agents.coding.module_architecture import (
    public_functions, require_unique_functions,
)


PLAN_SYSTEM = """
You are a Python software architect.
Design a small working Python project for the user's objective.

Return only JSON:
{"files":[{"path":"module.py","purpose":"description"}]}

Rules:
- Between 2 and 5 Python files.
- Include main.py as the final file.
- Use simple lowercase filenames.
- Use only Python standard library dependencies.
- Generate dependency modules before main.py.
- Keep the architecture small and practical.
- Do not access credentials, networks or system settings.
""".strip()


FILE_SYSTEM = """
You are a Python software engineer.
Generate one complete Python source file for the supplied project.

Return only JSON:
{"content":"complete Python source code"}

Use the existing project interfaces.
Use only Python standard library dependencies.
Do not use Markdown fences.
Do not access credentials, networks or system settings.
Keep the implementation concise.
""".strip()


def validate_plan(response):
    data = json.loads(response)

    if type(data) is not dict or set(data) != {"files"}:
        raise ValueError("Invalid project schema")

    files = data["files"]

    if type(files) is not list or not 2 <= len(files) <= 5:
        raise ValueError("Invalid project size")

    names = set()

    for item in files:
        if type(item) is not dict:
            raise ValueError("Invalid file specification")

        if set(item) != {"path", "purpose"}:
            raise ValueError("Unexpected file fields")

        path = item["path"]
        purpose = item["purpose"]

        if type(path) is not str or not re.fullmatch(
            r"[a-z][a-z0-9_]{0,39}\.py", path
        ):
            raise ValueError("Invalid filename")

        if path in names:
            raise ValueError("Duplicate project file")

        if type(purpose) is not str or not 1 <= len(purpose) <= 200:
            raise ValueError("Invalid file purpose")

        names.add(path)

    if files[-1]["path"] != "main.py":
        raise ValueError("Final file must be main.py")

    return files


def validate_source(response, filename):
    data = json.loads(response)

    if type(data) is not dict or set(data) != {"content"}:
        raise ValueError("Invalid source schema")

    source = data["content"]

    if type(source) is not str or not source.strip():
        raise ValueError("Empty source")

    if len(source.encode("utf-8")) > 32768:
        raise ValueError("Source too large")

    tree = ast.parse(source, filename=filename)

    if not tree.body:
        raise ValueError("Empty Python module")

    compile(tree, filename, "exec")

    return source


def interfaces(source):
    tree = ast.parse(source)

    result = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.append(
                f"def {node.name}({ast.unparse(node.args)})"
            )

        elif isinstance(node, ast.ClassDef):
            result.append(f"class {node.name}")

            for member in node.body:
                if isinstance(member, ast.FunctionDef):
                    result.append(
                        f"  def {member.name}({ast.unparse(member.args)})"
                    )

    return "\n".join(result)[:1000]


class ProjectEngineer:

    def __init__(self, inference, root=None):
        self.inference = inference

        self.root = Path(
            root or ".runtime/projects"
        ).absolute()

    def request(self, system, prompt):
        result = generate(
            self.inference,
            [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "plan" if system == PLAN_SYSTEM else "source",
        )

        return result["response"]

    def create(self, objective):
        if type(objective) is not str:
            raise ValueError("Invalid objective")

        objective = objective.strip()

        if not 1 <= len(objective) <= 500:
            raise ValueError("Invalid objective length")

        plan = None
        history = []
        feedback = ""

        for attempt in range(1, 4):
            try:
                plan = validate_plan(self.request(
                    PLAN_SYSTEM,
                    objective + feedback,
                ))
                break

            except (ValueError, TypeError) as exc:
                feedback = (
                    "\nCorrect this planning error: "
                    + str(exc)[:150]
                )

                history.append({
                    "phase": "planning",
                    "attempt": attempt,
                    "status": "validation_failed",
                })

        if plan is None:
            return {
                "status": "planning_failed",
                "history": history,
            }

        project_id = "project-" + uuid4().hex[:12]

        root = self.root / project_id
        root.mkdir(parents=True, exist_ok=False)

        workspace = CodingWorkspace(root)

        generated = []
        context = []
        existing_functions = set()

        for item in plan:
            filename = item["path"]
            feedback = ""
            source = None

            for attempt in range(1, 4):
                prompt = json.dumps({
                    "objective": objective,
                    "target_file": filename,
                    "purpose": item["purpose"],
                    "project_plan": plan,
                    "existing_interfaces": context[-4:],
                    "architecture_rules": (
                        "Import existing shared functions from their "
                        "original modules. Do not redefine them. "
                        "Keep main.py focused on application orchestration. "
                        "Protect interactive execution with a main guard."
                    ),
                    "correction": feedback,
                })

                try:
                    candidate = validate_source(
                        self.request(FILE_SYSTEM, prompt),
                        filename,
                    )

                    require_unique_functions(
                        candidate, existing_functions
                    )

                    source = candidate
                    break

                except (ValueError, TypeError, SyntaxError) as exc:
                    feedback = str(exc)[:150]

                    history.append({
                        "phase": "generation",
                        "file": filename,
                        "attempt": attempt,
                        "status": "validation_failed",
                    })

            if source is None:
                return {
                    "status": "generation_failed",
                    "project_id": project_id,
                    "path": str(root),
                    "files": generated,
                    "history": history,
                }

            workspace.write(filename, source, None)
            existing_functions.update(public_functions(source))

            stored = workspace.read(filename)

            expected = hashlib.sha256(
                source.encode("utf-8")
            ).hexdigest()

            if stored["sha256"] != expected:
                raise RuntimeError("File integrity mismatch")

            generated.append({
                "path": filename,
                "sha256": expected,
                "syntax_validated": True,
            })

            context.append({
                "file": filename,
                "interfaces": interfaces(source),
            })

            history.append({
                "phase": "generation",
                "file": filename,
                "status": "syntax_validated",
            })

        manifest = {
            "project_id": project_id,
            "objective": objective,
            "entrypoint": "main.py",
            "plan": plan,
            "files": generated,
            "runtime_tested": False,
        }

        workspace.write(
            "manifest.json",
            json.dumps(manifest, indent=2),
            None,
        )

        return {
            "status": "project_created",
            "project_id": project_id,
            "path": str(root),
            "files": generated,
            "entrypoint": "main.py",
            "runtime_tested": False,
            "history": history,
        }
