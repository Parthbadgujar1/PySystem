import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.memory_monitor import read_memory


class MemoryTests(unittest.TestCase):
    def test_live_memory(self):
        value = read_memory()
        self.assertGreater(value["total"], 0)
        self.assertLessEqual(value["available"], value["total"])
        self.assertTrue(0 <= value["percent"] <= 100)

    @patch(
        "core.memory_monitor.psutil.swap_memory",
        return_value=SimpleNamespace(total=0, used=0, free=0, percent=0),
    )
    def test_swap_disabled(self, swap):
        self.assertEqual(read_memory()["swap"]["total"], 0)
