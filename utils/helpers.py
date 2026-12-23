"""Shared paths and display units."""

from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def human_bytes(value):
    if value is None:
        return "N/A"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if value < 1024 or unit == "PiB":
            return f"{value:.1f} {unit}"
        value /= 1024


def local_time(timestamp=None):
    when = datetime.now() if timestamp is None else datetime.fromtimestamp(timestamp)
    return when.astimezone().isoformat(timespec="seconds")


def duration(seconds):
    days, remainder = divmod(int(seconds), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{days}d {hours:02}:{minutes:02}:{seconds:02}"
