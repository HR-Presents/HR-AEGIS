"""Schema-constrained local inference."""

from runtime.inference import LocalInference
from core.cancellation import checkpoint


def structured_chat(inference, messages, schema, max_tokens=256):
    checkpoint()

    if isinstance(inference, LocalInference):
        result = inference.chat(
            messages,
            max_tokens=max_tokens,
            response_schema=schema,
        )
    else:
        result = inference.chat(messages)

    checkpoint()
    return result
