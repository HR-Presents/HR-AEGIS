
"""Shared schema-constrained programming inference."""

from core.structured_inference import structured_chat


def object_schema(properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


STRING = {"type": "string"}

SCHEMAS = {
    "module": object_schema({
        "filename": STRING,
        "content": STRING,
    }),
    "source": object_schema({
        "content": STRING,
    }),
    "repair": object_schema({
        "path": STRING,
        "content": STRING,
    }),
    "plan": object_schema({
        "files": {
            "type": "array",
            "minItems": 2,
            "maxItems": 5,
            "items": object_schema({
                "path": STRING,
                "purpose": STRING,
            }),
        },
    }),
}


def generate(inference, messages, kind):
    if kind not in SCHEMAS:
        raise ValueError("Unknown generation schema")

    return structured_chat(
        inference,
        messages,
        SCHEMAS[kind],
        max_tokens=(
            384 if kind == "plan" else 1024
        ),
    )
