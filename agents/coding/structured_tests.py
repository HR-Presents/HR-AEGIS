"""Structured functional test generation."""

import ast
import json
import math
import re

from agents.coding.workspace import CodingWorkspace
from agents.coding.quality_checks import normalize_test_response


SYSTEM = """
Generate functional test cases for the supplied Python functions.
Return only a JSON object in this format:
{"cases":[{"module":"maths","function":"add","args":[2,3],"expected":5}]}

Generate 3 to 6 distinct cases.
Use the original objective to determine expected results.
Include normal and edge cases within the supported requirements.
When the objective explicitly lists supported input values,
use only those values for that parameter.
Vary other parameters to generate distinct cases.
Do not assume support for additional input values.
Do not generate exception tests in this schema.
Finish the complete JSON object, including its final closing brace.
Only test functions listed in the supplied interfaces.
Use JSON literals for arguments and expected values.
Do not generate Python code or explanations.
""".strip()


def discover_functions(files):
    functions = {}

    for filename, source in files.items():
        module = filename.removesuffix(".py")

        if module == "main":
            continue

        if not re.fullmatch(r"[a-z][a-z0-9_]*", module):
            continue

        for node in ast.parse(source).body:
            if not isinstance(node, ast.FunctionDef):
                continue

            if node.name.startswith("_") or node.name == "main":
                continue

            args = node.args

            if (
                args.vararg or args.kwarg
                or args.kwonlyargs or args.defaults
            ):
                continue

            parameters = args.posonlyargs + args.args

            functions[(module, node.name)] = [
                arg.arg for arg in parameters
            ]

    return functions


def literal(value, depth=0):
    if depth > 4:
        raise ValueError("Nested value too deep")

    if value is None or type(value) is bool:
        return repr(value)

    if type(value) is int:
        if abs(value) > 10**12:
            raise ValueError("Integer outside range")
        return repr(value)

    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Nonfinite value")
        return repr(value)

    if type(value) is str:
        if len(value) > 500:
            raise ValueError("String too long")
        return repr(value)

    if type(value) is list and len(value) <= 20:
        return "[" + ", ".join(
            literal(item, depth + 1) for item in value
        ) + "]"

    if type(value) is dict and len(value) <= 20:
        return "{" + ", ".join(
            literal(key, depth + 1) + ": "
            + literal(item, depth + 1)
            for key, item in value.items()
        ) + "}"

    raise ValueError("Unsupported test value")


def parse_cases(raw):
    text = normalize_test_response(raw).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        if (
            text.startswith("{")
            and text.endswith("]")
            and exc.pos == len(text)
        ):
            return json.loads(text + "}")
        raise


def compile_cases(raw, functions):
    data = parse_cases(raw)

    if type(data) is not dict or set(data) != {"cases"}:
        raise ValueError("Invalid test schema")

    cases = data["cases"]

    if type(cases) is not list or not 3 <= len(cases) <= 6:
        raise ValueError("Expected 3 to 6 cases")

    imports = set()
    statements = []
    seen = set()

    for case in cases:
        if type(case) is not dict or set(case) != {
            "module", "function", "args", "expected"
        }:
            raise ValueError("Invalid case fields")

        module = case["module"]
        function = case["function"]

        if type(module) is not str or type(function) is not str:
            raise ValueError("Invalid function identifier")

        key = (module, function)

        if key not in functions:
            raise ValueError("Unknown project function")

        args = case["args"]

        if type(args) is not list or len(args) != len(functions[key]):
            raise ValueError("Incorrect argument count")

        arguments = ", ".join(literal(arg) for arg in args)
        expected = literal(case["expected"])

        fingerprint = (module, function, arguments)

        if fingerprint in seen:
            raise ValueError("Duplicate test input")

        seen.add(fingerprint)
        imports.add(module)

        call = f"{module}.{function}({arguments})"

        if type(case["expected"]) is float:
            assertion = (
                f"assert math.isclose({call}, {expected}, "
                "rel_tol=1e-9, abs_tol=1e-9)"
            )
        else:
            assertion = f"assert {call} == {expected}"

        statements.append(assertion)

    source = "\n".join(
        ["import math"]
        + ["import " + module for module in sorted(imports)]
        + statements
        + [f'print("PASS: {len(cases)} structured cases")']
    )

    compile(source, "acceptance.py", "exec")

    return source


def generate_structured_acceptance(inference, root):
    workspace = CodingWorkspace(root)

    manifest = json.loads(
        workspace.read("manifest.json")["content"]
    )

    files = {}

    for item in manifest["files"]:
        record = workspace.read(item["path"])

        if record["sha256"] != item["sha256"]:
            raise RuntimeError("Project integrity mismatch")

        files[item["path"]] = record["content"]

    functions = discover_functions(files)

    if not functions:
        return None

    interfaces = [
        {
            "module": module,
            "function": function,
            "parameters": parameters,
        }
        for (module, function), parameters in functions.items()
    ]

    feedback = ""

    for attempt in range(3):
        try:
            response = inference.chat([
                {"role": "system", "content": SYSTEM},
                {
                    "role": "user",
                    "content": json.dumps({
                        "objective": manifest["objective"],
                        "interfaces": interfaces,
                        "correction": feedback,
                    }),
                },
            ])

            return compile_cases(
                response["response"], functions
            )

        except (ValueError, TypeError, SyntaxError) as exc:
            feedback = str(exc)[:150]

    return None
