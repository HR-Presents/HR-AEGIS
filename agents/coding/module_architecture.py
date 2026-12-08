
"""Cross-module architectural validation."""

import ast


def public_functions(source):
    return {
        node.name
        for node in ast.parse(source).body
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef)
        )
        and not node.name.startswith("_")
        and node.name != "main"
    }


def require_unique_functions(source, previous):
    duplicates = public_functions(source) & set(previous)

    if duplicates:
        raise ValueError(
            "Import existing functions instead of redefining: "
            + ", ".join(sorted(duplicates))
        )
