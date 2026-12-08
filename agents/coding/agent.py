"""Local AI programming planner with bounded repair."""

import ast

from agents.coding.structured_generation import generate
import json
from pathlib import Path

from agents.coding.workspace import CodingWorkspace
from agents.coding.revisions import RevisionManager


SYSTEM = (
    "You are a Python software engineer. "
    "Generate a small working Python module for the user's objective. "
    "Return only valid JSON with exactly two keys: "
    "filename and content. "
    "The filename must be a simple Python filename. "
    "Content must contain complete Python source code. "
    "Use only the Python standard library. "
    "Do not use markdown fences. "
    "Do not access credentials, networks or system settings. "
    "Keep the implementation concise."
)


class ProgrammingAgent:
    def __init__(self, inference, workspace):
        self.inference = inference
        self.workspace = workspace
        self.revisions = RevisionManager(workspace)

    def generate(self, objective, max_attempts=3):
        if not isinstance(objective, str):
            raise ValueError("Invalid objective")

        objective = objective.strip()

        if not objective or len(objective) > 800:
            raise ValueError("Invalid objective length")

        if not 1 <= max_attempts <= 3:
            raise ValueError("Invalid attempt limit")

        history = []
        feedback = ""

        for attempt in range(1, max_attempts + 1):
            prompt = objective

            if feedback:
                prompt += (
                    "\nPrevious attempt failed validation: "
                    + feedback
                    + "\nGenerate a corrected complete module."
                )

            result = generate(
                self.inference,
                [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": prompt},
                ],
                "module",
            )

            try:
                plan = json.loads(result["response"])

                if not isinstance(plan, dict):
                    raise ValueError("Expected JSON object")

                if set(plan) != {"filename", "content"}:
                    raise ValueError("Invalid plan fields")

                filename = plan["filename"]
                content = plan["content"]

                if not isinstance(filename, str):
                    raise ValueError("Invalid filename")

                if not isinstance(content, str):
                    raise ValueError("Invalid source code")

                if (
                    "/" in filename
                    or "\\" in filename
                    or not filename.endswith(".py")
                ):
                    raise ValueError("Expected simple Python filename")

                if not content.strip():
                    raise ValueError("Empty source code")

                target = self.workspace.resolve(filename)

                if target.exists():
                    raise ValueError("File already exists")

                tree = ast.parse(content)

                if not tree.body:
                    raise ValueError("Empty Python module")

                compile(tree, filename, "exec")

            except (
                ValueError,
                TypeError,
                SyntaxError,
                PermissionError,
                RecursionError,
            ) as exc:

                feedback = str(exc)[:200]

                history.append({
                    "attempt": attempt,
                    "status": "validation_failed",
                    "reason": feedback,
                })

                continue

            revision = self.revisions.apply(
                filename, content
            )

            history.append({
                "attempt": attempt,
                "status": "syntax_validated",
            })

            return {
                "status": "created",
                "filename": filename,
                "revision": revision,
                "syntax_validated": True,
                "runtime_tested": False,
                "history": history,
            }

        return {
            "status": "failed",
            "history": history,
        }
