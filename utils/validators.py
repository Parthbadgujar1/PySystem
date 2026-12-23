"""Validate user settings before starting a monitor."""

import json
from pathlib import Path

from utils.helpers import ROOT


def bounded(value, low, high, name, integer=False):
    allowed = (int,) if integer else (int, float)
    if type(value) not in allowed or not low <= value <= high:
        raise ValueError(
            f"{name} must be {'an integer ' if integer else ''}between {low} and {high}"
        )
    return value


def directory(path):
    folder = Path(path).expanduser().resolve(strict=True)
    if not folder.is_dir():
        raise ValueError(f"Expected a directory, got {folder}")
    return folder


def load_config(folder=ROOT / "config"):
    settings, limits = [
        json.loads((folder / name).read_text(encoding="utf-8-sig"))
        for name in ("settings.json", "thresholds.json")
    ]
    if not isinstance(settings, dict) or not isinstance(limits, dict):
        raise ValueError("Both configuration files must contain JSON objects")
    bounded(settings.get("interval_seconds"), 0.5, 3600, "interval_seconds")
    bounded(settings.get("sample_seconds"), 0.1, 5, "sample_seconds")
    bounded(settings.get("top_processes"), 1, 100, "top_processes", True)
    bounded(settings.get("history_length"), 5, 600, "history_length", True)
    if settings.get("log_level") not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise ValueError("Invalid log_level")
    for name in ("cpu", "memory", "disk"):
        pair = limits.get(name)
        if not isinstance(pair, dict):
            raise ValueError(f"Missing {name} thresholds")
        warn = bounded(pair.get("warning"), 0, 100, f"{name} warning")
        critical = bounded(pair.get("critical"), 0, 100, f"{name} critical")
        if critical <= warn:
            raise ValueError(f"{name} critical must exceed warning")
    if settings["interval_seconds"] < settings["sample_seconds"]:
        raise ValueError("interval_seconds must be at least sample_seconds")
    return settings, limits
