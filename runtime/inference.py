"""Independent local inference client for A.E.G.I.S."""

import json
import threading

import httpx

ENDPOINT = "http://127.0.0.1:18214"

ALLOWED_MODELS = {
    "qwen3.5:0.8b",
    "qwen3.5:2b",
    "qwen3.5:4b",
}


class LocalInference:
    def __init__(self, profile):
        if profile["model"] not in ALLOWED_MODELS:
            raise ValueError("Unsupported local model")

        self.profile = dict(profile)
        self.lock = threading.Lock()

        self.client = httpx.Client(
            timeout=httpx.Timeout(180, connect=5),
            trust_env=False,
            follow_redirects=False,
        )

    def installed_models(self):
        response = self.client.get(ENDPOINT + "/api/tags")
        response.raise_for_status()

        return {
            item["name"]
            for item in response.json()["models"]
        }

    def build_payload(self, messages, stream=False, max_tokens=None):
        if not isinstance(messages, list) or not messages:
            raise ValueError("Invalid messages")

        for message in messages:
            if not isinstance(message, dict):
                raise ValueError("Invalid message")

            if set(message) != {"role", "content"}:
                raise ValueError("Unsupported message fields")

            if message["role"] not in {
                "system", "user", "assistant"
            }:
                raise ValueError("Invalid message role")

            if not isinstance(message["content"], str):
                raise ValueError("Invalid message content")

        reserve = 512 if max_tokens is None else max_tokens

        if type(reserve) is not int or not 32 <= reserve <= 1024:
            raise ValueError("Invalid generation budget")

        estimated = len(
            json.dumps(
                messages, ensure_ascii=False
            ).encode("utf-8")
        ) + 256

        if estimated + reserve > self.profile["num_ctx"]:
            raise ValueError(
                "Conservative context capacity exceeded"
            )

        options = {
            "num_thread": self.profile["num_thread"],
            "num_ctx": self.profile["num_ctx"],
            "num_batch": self.profile["num_batch"],
            "num_predict": reserve,
            "temperature": 0.3,
        }

        if self.profile["acceleration"] == "cpu":
            options["num_gpu"] = 0

        return {
            "model": self.profile["model"],
            "messages": messages,
            "stream": stream,
            "think": False,
            "keep_alive": self.profile["keep_alive"],
            "options": options,
        }

    def chat(self, messages, max_tokens=None, response_schema=None):
        from core.cancellation import checkpoint

        checkpoint()
        payload = self.build_payload(
            messages, max_tokens=max_tokens
        )

        if response_schema is not None:
            if type(response_schema) is not dict:
                raise ValueError("Invalid response schema")

            payload["format"] = response_schema
            payload["options"]["temperature"] = 0

        with self.lock:
            response = self.client.post(
                ENDPOINT + "/api/chat",
                json=payload,
            )
            response.raise_for_status()

        checkpoint()
        data = response.json()

        if not data.get("done"):
            raise RuntimeError("Incomplete inference response")

        answer = data.get("message", {}).get("content")

        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("Empty inference response")

        return {
            "response": answer,
            "model": self.profile["model"],
            "done_reason": data.get("done_reason"),
            "eval_count": data.get("eval_count"),
            "eval_duration": data.get("eval_duration"),
            "total_duration": data.get("total_duration"),
        }

    def warmup(self):
        import time

        started = time.monotonic()

        result = self.chat(
            [{"role": "user", "content": "Reply with OK."}],
            max_tokens=32,
        )

        return {
            "model": result["model"],
            "seconds": round(time.monotonic() - started, 3),
            "loaded": True,
        }

    def close(self):
        self.client.close()
