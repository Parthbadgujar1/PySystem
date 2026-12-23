import unittest

from core.system_info import get_system_info
from utils.helpers import duration, human_bytes


class InfoTests(unittest.TestCase):
    def test_public_fields(self):
        info = get_system_info()
        self.assertTrue(info["operating_system"])
        self.assertIn("boot_time", info)
        self.assertNotIn("username", info)
        self.assertNotIn("working_directory", info)

    def test_private_fields(self):
        info = get_system_info(True)
        self.assertTrue(info["python_executable"])
        self.assertIn("username", info)
        self.assertTrue(info["working_directory"])

    def test_display_units(self):
        self.assertEqual(duration(90061), "1d 01:01:01")
        self.assertEqual(human_bytes(1024), "1.0 KiB")
        self.assertEqual(human_bytes(None), "N/A")
