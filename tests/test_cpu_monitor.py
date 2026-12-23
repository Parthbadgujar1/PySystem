import unittest
from unittest.mock import patch

from core.cpu_monitor import read_cpu, start_cpu


class CpuTests(unittest.TestCase):
    @patch("core.cpu_monitor.psutil.cpu_freq", side_effect=NotImplementedError)
    @patch("core.cpu_monitor.psutil.cpu_percent", side_effect=[0, [0, 0], 50, [20, 80]])
    def test_prime_before_reading(self, percent, frequency):
        start_cpu()
        sample = read_cpu()
        self.assertEqual(sample["per_core_percent"], [20, 80])
        self.assertEqual(sample["percent"], 50)
        self.assertIsNone(sample["current_mhz"])

    def test_live_cpu(self):
        start_cpu()
        cpu = read_cpu()
        self.assertTrue(0 <= cpu["percent"] <= 100)
        self.assertTrue(cpu["per_core_percent"])
