"""Portable JSON and long-form CSV, using atomic replacement per file."""

import csv
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from utils.helpers import ROOT


def flatten(value, path=""):
    if isinstance(value, dict):
        for name, child in value.items():
            yield from flatten(child, f"{path}.{name}" if path else name)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from flatten(child, f"{path}[{i}]")
    else:
        yield path, value


def as_csv(data):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["metric", "value"])
    for path, value in flatten(data):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            value = "'" + value
        writer.writerow((path, value))
    return stream.getvalue()


def as_json(data):
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def save_reports(data, folder=ROOT / "reports"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext, content in (("json", as_json(data)), ("csv", as_csv(data))):
        target = folder / f"system_report.{ext}"
        temp = NamedTemporaryFile(dir=folder, delete=False, encoding="utf-8", mode="w", newline="")
        try:
            with temp:
                temp.write(content)
            os.replace(temp.name, target)
        finally:
            Path(temp.name).unlink(missing_ok=True)
        paths.append(str(target))
    return paths
