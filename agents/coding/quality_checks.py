import ast
import json
import re


def architecture_issues(files):
    """Detect duplicated public functions across project modules."""

    definitions = {}
    issues = []

    for filename, source in files.items():
        tree = ast.parse(source, filename=filename)

        for node in tree.body:
            if not isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                continue

            if node.name == "main" or node.name.startswith("_"):
                continue

            definitions.setdefault(node.name, []).append(filename)

    for name, locations in definitions.items():
        if len(locations) > 1:
            issues.append(
                f"Repeated function {name}: "
                + ", ".join(locations)
            )

    return issues


def normalize_test_response(raw):
    """Accept JSON or a single fenced JSON response."""

    text = raw.strip()

    match = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        text,
        re.DOTALL | re.IGNORECASE,
    )

    if match:
        text = match.group(1)

    return text


def validate_test_structure(source):
    """Validate assertion structure, not semantic correctness."""

    tree = ast.parse(source)

    assertions = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Assert)
    ]

    if len(assertions) < 3:
        raise ValueError("At least three assertions required")

    unique = set()

    for node in assertions:
        if isinstance(node.test, ast.Constant):
            raise ValueError("Trivial assertion")

        unique.add(
            ast.dump(node.test, include_attributes=False)
        )

    if len(unique) < 3:
        raise ValueError("Repeated assertions")

    compile(tree, "acceptance.py", "exec")

    return source
