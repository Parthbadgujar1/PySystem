"""Use byte counter differences and monotonic time to calculate rates."""

import time

import psutil


def start_network():
    return psutil.net_io_counters(), time.monotonic()


def read_network(start):
    before, then = start
    after, now = start_network()
    elapsed = max(now - then, 1e-6)

    def rate(key):
        if before is None or after is None:
            return None
        delta = getattr(after, key) - getattr(before, key)
        return round(delta / elapsed, 1) if delta >= 0 else None

    try:
        interfaces = [
            {"name": name, "up": stat.isup, "speed_mbps": stat.speed}
            for name, stat in psutil.net_if_stats().items()
        ]
    except (OSError, psutil.Error, NotImplementedError):
        interfaces = []
    return {
        "sent": after.bytes_sent if after else None,
        "received": after.bytes_recv if after else None,
        "upload_Bps": rate("bytes_sent"),
        "download_Bps": rate("bytes_recv"),
        "interfaces": interfaces,
    }
