import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cli import main
from core.disk_monitor import read_disks
from core.network_monitor import read_network
from services.background_monitor import BackgroundMonitor, snapshot
from utils.validators import bounded, load_config


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.settings, self.limits = load_config()
        self.settings["sample_seconds"] = 0.1

    def test_pid_filter(self):
        pid = os.getpid()
        data = snapshot(self.settings, self.limits, pid=pid)
        self.assertEqual([row["pid"] for row in data["processes"]], [pid])
        self.assertNotIn("username", data["system"])

    def test_thread_lifecycle(self):
        with BackgroundMonitor(self.settings, self.limits, Mock()) as monitor:
            self.assertIn("events", monitor.get())
        self.assertFalse(monitor.worker.is_alive())

    @patch("services.background_monitor.snapshot", side_effect=OSError("sample failed"))
    def test_thread_error(self, sample):
        with BackgroundMonitor(self.settings, self.limits, Mock()) as monitor:
            with self.assertRaisesRegex(OSError, "sample failed"):
                monitor.get()

    @patch("core.network_monitor.start_network")
    def test_network_rates_and_counter_reset(self, start):
        start.return_value = (SimpleNamespace(bytes_sent=200, bytes_recv=20), 3)
        data = read_network((SimpleNamespace(bytes_sent=100, bytes_recv=25), 1))
        self.assertEqual(data["upload_Bps"], 50)
        self.assertIsNone(data["download_Bps"])

    @patch("core.disk_monitor.psutil.disk_usage", side_effect=PermissionError)
    def test_disk_unreadable(self, usage):
        result = read_disks()
        self.assertTrue(result["skipped"])
        self.assertEqual(result["volumes"], [])

    def test_invalid_settings(self):
        for sample in (float("nan"), float("inf"), True, "5", -1):
            with self.assertRaises(ValueError):
                bounded(sample, 0, 10, "check")
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            self.limits["cpu"] = {"warning": 80, "critical": 79}
            (folder / "thresholds.json").write_text(json.dumps(self.limits))
            (folder / "settings.json").write_text(json.dumps(self.settings))
            with self.assertRaises(ValueError):
                load_config(folder)

    def test_cli_json(self):
        result = StringIO()
        with redirect_stdout(result):
            self.assertEqual(main(["info", "--json"]), 0)
        self.assertIn("uptime", json.loads(result.getvalue()))

    def test_cli_invalid_count(self):
        with redirect_stderr(StringIO()):
            self.assertEqual(main(["monitor", "--count", "0"]), 1)

    @patch("cli.subprocess.call", return_value=0)
    def test_local_web(self, call):
        self.assertEqual(main(["web", "--port", "8511"]), 0)
        self.assertIn("--server.address=127.0.0.1", call.call_args.args[0])
        self.assertIn("--server.port=8511", call.call_args.args[0])
