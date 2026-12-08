
import unittest

from runtime.performance import (
    adaptive_profile,
    response_budget,
)
from runtime.inference import LocalInference


HP = {
    "physical_cores": 10,
    "logical_cores": 12,
    "ram_gib": 32,
    "available_ram_gib": 24,
    "gpu_free_mib": 0,
}

MODELS = {
    "qwen3.5:2b",
    "qwen3.5:4b",
    "qwen3.5:0.8b",
}


class PerformanceTests(unittest.TestCase):
    def test_hp_profile(self):
        profile = adaptive_profile(HP, MODELS)
        self.assertEqual(profile["model"], "qwen3.5:2b")
        self.assertEqual(profile["acceleration"], "cpu")
        self.assertEqual(profile["num_thread"], 6)

    def test_battery_profile(self):
        profile = adaptive_profile(HP, MODELS, battery=True)
        self.assertEqual(profile["num_thread"], 4)
        self.assertEqual(profile["speech_threads"], 2)
        self.assertEqual(profile["keep_alive"], "2m")

    def test_gpu_profile(self):
        hardware = dict(HP, gpu_free_mib=7000)
        profile = adaptive_profile(hardware, MODELS)
        self.assertEqual(profile["model"], "qwen3.5:4b")
        self.assertEqual(profile["acceleration"], "auto")

    def test_gpu_missing_model(self):
        hardware = dict(HP, gpu_free_mib=7000)
        profile = adaptive_profile(hardware, {"qwen3.5:2b"})
        self.assertEqual(profile["model"], "qwen3.5:2b")
        self.assertEqual(profile["acceleration"], "cpu")

    def test_no_compatible_model(self):
        with self.assertRaises(RuntimeError):
            adaptive_profile(HP, set())

    def test_low_memory(self):
        hardware = dict(HP, available_ram_gib=4)
        profile = adaptive_profile(hardware, MODELS)
        self.assertEqual(profile["model"], "qwen3.5:0.8b")

    def test_response_budgets(self):
        profile = adaptive_profile(HP, MODELS)
        self.assertEqual(response_budget(profile, True), 160)
        self.assertEqual(response_budget(profile), 768)

    def test_small_context(self):
        profile = {"num_ctx": 2048}
        self.assertEqual(response_budget(profile), 512)

    def test_default_tool_budget(self):
        inference = LocalInference(
            adaptive_profile(HP, MODELS)
        )

        try:
            messages = [{"role": "user", "content": "Hello"}]
            payload = inference.build_payload(messages)
            self.assertEqual(
                payload["options"]["num_predict"], 512
            )
        finally:
            inference.close()

    def test_custom_generation_budget(self):
        inference = LocalInference(
            adaptive_profile(HP, MODELS)
        )

        try:
            messages = [{"role": "user", "content": "Hello"}]
            payload = inference.build_payload(
                messages, max_tokens=160
            )
            self.assertEqual(
                payload["options"]["num_predict"], 160
            )

            with self.assertRaises(ValueError):
                inference.build_payload(
                    messages, max_tokens=9999
                )
        finally:
            inference.close()


if __name__ == "__main__":
    unittest.main()
