"""Command routing. Use python main.py --help for the complete interface."""

import argparse
import subprocess
import sys

import psutil
from rich.console import Console
from rich.pretty import Pretty
from rich.text import Text

from analyzers.duplicate_detector import find_duplicates
from analyzers.file_analyzer import analyze_folder
from core.disk_monitor import read_disks
from core.memory_monitor import read_memory
from core.system_info import get_system_info
from dashboard import terminal_dashboard as ui
from services.alert_engine import AlertEngine
from services.background_monitor import snapshot
from services.report_generator import as_json, save_reports
from utils.helpers import ROOT
from utils.logger import get_logger
from utils.validators import bounded, load_config


def parser():
    app = argparse.ArgumentParser(
        prog="python main.py",
        description="PySystem | Local computer diagnostics. Defaults to overview.",
    )
    sub = app.add_subparsers(dest="command")
    commands = {
        "overview": "Show current usage and top processes",
        "info": "Show hardware, operating system and uptime",
        "cpu": "Show frequency and per-core percentages",
        "memory": "Show RAM and swap in bytes",
        "disk": "Show mounted volumes",
        "network": "Show interfaces, totals and transfer rates",
        "processes": "Rank processes by CPU or memory, or inspect one PID",
        "health": "Check usage thresholds",
        "scan": "Analyze sizes and types in one folder",
        "duplicates": "Find byte-identical files in one folder",
        "report": "Write a snapshot to JSON and CSV",
        "monitor": "Print successive snapshots and alert transitions",
        "dashboard": "Open the live terminal display",
        "web": "Start the local Streamlit dashboard",
    }
    for name, help_text in commands.items():
        cmd = sub.add_parser(name, help=help_text, description=help_text)
        if name not in ("monitor", "dashboard", "web"):
            cmd.add_argument("--json", action="store_true", help="Print machine-readable JSON")
        if name == "info":
            cmd.add_argument(
                "--private", action="store_true", help="Include username and local paths"
            )
        if name in ("processes", "scan"):
            cmd.add_argument(
                "--limit", type=int, help="Number of processes or largest files (1 to 100)"
            )
        if name == "processes":
            cmd.add_argument("--sort", choices=["cpu", "memory"], default="cpu")
            cmd.add_argument("--pid", type=int, help="Inspect this process only")
        if name in ("scan", "duplicates"):
            cmd.add_argument("folder", help="Local directory to inspect")
        if name == "report":
            cmd.add_argument("--output", default=ROOT / "reports", help="Output directory")
        if name in ("monitor", "dashboard"):
            cmd.add_argument("--interval", type=float, help="Seconds between samples (0.5 to 3600)")
            cmd.add_argument("--count", type=int, help="Stop after this many samples")
        if name == "web":
            cmd.add_argument("--port", type=int, default=8501)
    return app


def execute(args, console, logger, settings, limits):
    command = args.command or "overview"
    if getattr(args, "limit", None) is not None:
        settings["top_processes"] = bounded(args.limit, 1, 100, "limit", True)
    if command == "web":
        port = bounded(args.port, 1024, 65535, "port", True)
        return subprocess.call(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "dashboard/web_dashboard.py",
                "--server.address=127.0.0.1",
                f"--server.port={port}",
                "--browser.gatherUsageStats=false",
                "--server.headless=true",
            ],
            cwd=ROOT,
        )
    if command in ("dashboard", "monitor"):
        if args.interval is not None:
            settings["interval_seconds"] = bounded(args.interval, 0.5, 3600, "interval")
        if settings["interval_seconds"] < settings["sample_seconds"]:
            raise ValueError("Choose an interval at least as long as sample_seconds")
        if args.count is not None:
            bounded(args.count, 1, 1_000_000, "count", True)
        ui.monitor(console, settings, limits, logger, args.count, live=command == "dashboard")
        return 0

    if command == "info":
        result = get_system_info(args.private)
    elif command == "memory":
        result = read_memory()
    elif command == "disk":
        result = read_disks()
    elif command == "scan":
        result = analyze_folder(args.folder, args.limit or 10)
    elif command == "duplicates":
        result = find_duplicates(args.folder)
    else:
        pid = getattr(args, "pid", None)
        if pid is not None:
            bounded(pid, 1, 2**32 - 1, "pid", True)
        data = snapshot(settings, limits, getattr(args, "sort", "cpu"), pid)
        AlertEngine(logger).update(data["health"])
        if command == "report":
            result = {"saved": save_reports(data, args.output)}
        elif command == "overview":
            result = data
        else:
            result = data[command]
        if pid is not None and not result:
            raise ValueError(f"PID {pid} exited or is inaccessible")

    if getattr(args, "json", False):
        print(as_json(result), end="")
    elif command == "overview":
        console.print(ui.overview(result))
    elif command == "processes":
        console.print(ui.processes(result))
    elif command == "disk":
        console.print(ui.disks(result))
        if result["skipped"]:
            console.print(Text("Skipped: " + ", ".join(result["skipped"])))
    elif command in ("scan", "duplicates"):
        console.print(ui.analysis_view(result))
    elif command == "info":
        console.print(ui.fields("System information", result))
    elif command == "report":
        for path in result["saved"]:
            console.print(Text(f"Saved {path}", style="green"))
    else:
        console.print(Pretty(result))
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    logger = None
    try:
        settings, limits = load_config()
        logger = get_logger(settings["log_level"])
        logger.info("Command: %s", args.command or "overview")
        return execute(args, Console(), logger, settings, limits)
    except KeyboardInterrupt:
        print("\nPySystem stopped.", file=sys.stderr)
        return 130
    except (ValueError, OSError, RuntimeError, psutil.Error) as exc:
        if logger:
            logger.error("%s", exc)
        print(f"PySystem error: {exc}", file=sys.stderr)
        return 1
