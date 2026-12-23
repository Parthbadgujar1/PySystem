"""Collect one synchronized snapshot or stream the latest on a worker thread."""

import threading
import time
from queue import Empty, Queue

from analyzers.health_analyzer import assess
from core.cpu_monitor import read_cpu, start_cpu
from core.disk_monitor import read_disks
from core.memory_monitor import read_memory
from core.network_monitor import read_network, start_network
from core.process_manager import read_processes, start_processes
from core.system_info import get_system_info
from services.alert_engine import AlertEngine


def snapshot(settings, limits, sort="cpu", pid=None):
    processes = start_processes()
    net = start_network()
    start_cpu()
    time.sleep(settings["sample_seconds"])
    cpu = read_cpu()
    network = read_network(net)
    rows = read_processes(processes, settings["top_processes"], sort, pid)
    memory, disk = read_memory(), read_disks()
    return {
        "system": get_system_info(),
        "cpu": cpu,
        "memory": memory,
        "disk": disk,
        "network": network,
        "processes": rows,
        "health": assess(cpu, memory, disk, limits),
    }


class BackgroundMonitor:
    """Only retain the latest sample if the display is slower than the collector."""

    def __init__(self, settings, limits, logger):
        self.settings = settings
        self.limits = limits
        self.logger = logger
        self.alerts = AlertEngine(logger)
        self.stop_event = threading.Event()
        self.queue = Queue(maxsize=1)
        self.worker = threading.Thread(target=self._run, name="pysystem-monitor", daemon=True)

    def _publish(self, item):
        try:
            self.queue.get_nowait()
        except Empty:
            pass
        self.queue.put_nowait(item)

    def _run(self):
        try:
            while not self.stop_event.is_set():
                start = time.monotonic()
                data = snapshot(self.settings, self.limits)
                data["events"] = self.alerts.update(data["health"])
                self._publish(data)
                remaining = self.settings["interval_seconds"] - (time.monotonic() - start)
                self.stop_event.wait(max(0, remaining))
        except Exception as exc:
            self.logger.exception("Monitor stopped")
            self._publish(exc)

    def __enter__(self):
        self.worker.start()
        return self

    def get(self):
        while True:
            try:
                item = self.queue.get(timeout=0.25)
            except Empty:
                if not self.worker.is_alive() and self.queue.empty():
                    raise RuntimeError("Collector stopped")
                continue
            if isinstance(item, Exception):
                raise item
            return item

    def __exit__(self, *args):
        self.stop_event.set()
        self.worker.join(timeout=self.settings["sample_seconds"] + 2)
