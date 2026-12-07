import unittest

from runtime.hardware import select_profile
from runtime.inference import LocalInference


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.hp = {
            "ram_gib": 32,
            "available_ram_gib": 20,
            "physical_cores": 10,
            "logical_cores": 12,
            "gpu_free_mib": 0,
        }

    def test_customer_profile(self):
        profile = select_profile(self.hp)
        self.assertEqual(profile["model"], "qwen3.5:2b")
        self.assertEqual(profile["acceleration"], "cpu")
        self.assertEqual(profile["num_thread"], 6)

    def test_gpu_profile(self):
        hardware = dict(self.hp, gpu_free_mib=7000)
        profile = select_profile(hardware)
        self.assertEqual(profile["model"], "qwen3.5:4b")
        self.assertEqual(profile["acceleration"], "auto")

    def test_force_cpu(self):
        hardware = dict(self.hp, gpu_free_mib=7000)
        profile = select_profile(hardware, force_cpu=True)
        self.assertEqual(profile["acceleration"], "cpu")

    def test_low_memory(self):
        hardware = dict(self.hp, available_ram_gib=2)

        with self.assertRaises(RuntimeError):
            select_profile(hardware)

    def test_cpu_payload(self):
        client = LocalInference(select_profile(self.hp))

        try:
            payload = client.build_payload([
                {"role": "user", "content": "Hello"}
            ])

            self.assertEqual(payload["options"]["num_gpu"], 0)
            self.assertFalse(payload["think"])
        finally:
            client.close()

    def test_context_limit(self):
        client = LocalInference(select_profile(self.hp))

        try:
            with self.assertRaises(ValueError):
                client.build_payload([
                    {"role": "user", "content": "x" * 50000}
                ])
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
