
"""Conservative public interface compatibility checks."""

import ast


def public_contract(source):
    tree = ast.parse(source)
    result = {}

    def signature(node):
        return (
            type(node).__name__,
            ast.dump(node.args, include_attributes=False),
        )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                result[node.name] = signature(node)

        elif isinstance(node, ast.ClassDef):
            if node.name.startswith("_"):
                continue

            result[node.name] = (
                "class",
                tuple(ast.dump(base) for base in node.bases),
            )

            for member in node.body:
                if isinstance(
                    member, (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    if (
                        not member.name.startswith("_")
                        or member.name == "__init__"
                    ):
                        result[
                            node.name + "." + member.name
                        ] = signature(member)

    return result


def compatibility_issues(original, updated):
    before = public_contract(original)
    after = public_contract(updated)
    issues = []

    for name, signature in before.items():
        if name not in after:
            issues.append("Removed public interface: " + name)
        elif after[name] != signature:
            issues.append("Changed public interface: " + name)

    return issues


def require_compatible(original, updated):
    issues = compatibility_issues(original, updated)

    if issues:
        raise ValueError("; ".join(issues)[:500])
