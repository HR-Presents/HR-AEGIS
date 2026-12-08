import unittest

from core.diagnostic_reasoning import interpret_reading


class DiagnosticReasoningTests(unittest.TestCase):

    def test_normal_snapshot(self):
        result = interpret_reading(
            "CPU utilization is 12.0 percent. "
            "RAM usage is 76.7 percent. "
            "Your system drive is 51.5 percent full."
        )

        self.assertIn("does not establish CPU saturation", result)
        self.assertIn("does not measure disk activity", result)
        self.assertNotIn("disk cleanup", result)

    def test_high_utilization(self):
        result = interpret_reading(
            "CPU utilization is 98 percent. "
            "RAM usage is 95 percent. "
            "Your system drive is 99 percent full."
        )

        self.assertIn("CPU utilization is high", result)
        self.assertIn("Memory utilization is high", result)
        self.assertIn("little remaining capacity", result)

    def test_invalid_percentage(self):
        self.assertIsNone(interpret_reading(
            "CPU utilization is 150 percent. "
            "RAM usage is 50 percent. "
            "Your system drive is 50 percent full."
        ))

    def test_missing_measurement(self):
        self.assertIsNone(
            interpret_reading("CPU utilization is 12 percent.")
        )

    def test_no_diagnostics(self):
        self.assertIsNone(
            interpret_reading("Windows 11")
        )


if __name__ == "__main__":
    unittest.main()
