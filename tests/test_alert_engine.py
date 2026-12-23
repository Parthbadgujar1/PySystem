import unittest
from unittest.mock import Mock

from analyzers.health_analyzer import assess
from services.alert_engine import AlertEngine
from utils.validators import load_config


class AlertTests(unittest.TestCase):
    def setUp(self):
        self.limits = {name: {"warning": 80, "critical": 95} for name in ("cpu", "memory", "disk")}
        self.engine = AlertEngine(Mock())

    def health(self, cpu=5, memory=50, disk=40):
        return assess(
            {"percent": cpu},
            {"percent": memory},
            {"volumes": [{"mount": "/", "percent": disk}], "skipped": []},
            self.limits,
        )

    def test_severity(self):
        self.assertEqual(self.health()["status"], "normal")
        self.assertEqual(self.health(80)["status"], "warning")
        self.assertEqual(self.health(80, 95, 99)["status"], "critical")
        self.assertEqual(len(self.health(80, 95, 99)["alerts"]), 3)

    def test_changes_once(self):
        self.assertEqual(len(self.engine.update(self.health(85))), 1)
        self.assertEqual(self.engine.update(self.health(84)), [])
        self.assertEqual(len(self.engine.update(self.health(95))), 1)
        self.assertEqual(self.engine.update(self.health()), ["CPU alert cleared"])
        self.assertEqual(self.engine.update(self.health()), [])

    def test_disk_unavailable(self):
        self.engine.update(self.health(disk=99))
        result = assess(
            {"percent": 0}, {"percent": 0}, {"volumes": [], "skipped": ["/"]}, self.limits
        )
        self.assertEqual(result["status"], "partial")
        self.assertEqual(self.engine.update(result), ["Disk / unavailable"])

    def test_default_config(self):
        settings, limits = load_config()
        self.assertGreater(settings["interval_seconds"], 0)
        self.assertLess(limits["cpu"]["warning"], limits["cpu"]["critical"])
