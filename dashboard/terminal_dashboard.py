"""Rich terminal views for snapshots, live monitoring and directory analysis."""

from rich.console import Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from services.background_monitor import BackgroundMonitor
from utils.helpers import human_bytes as size

COLORS = {"critical": "bright_red", "warning": "yellow", "partial": "cyan", "normal": "green"}


def grid(title, columns, rows):
    table = Table(
        title=title,
        title_justify="left",
        title_style="bold cyan",
        border_style="dim",
        header_style="bold",
        expand=True,
        show_lines=False,
    )
    for label in columns:
        table.add_column(label, overflow="fold")
    for row in rows:
        table.add_row(*(Text(str(v) if v is not None else "N/A") for v in row))
    return table


def fields(title, data):
    return grid(
        title,
        ["Property", "Value"],
        [(k.replace("_", " ").capitalize(), v) for k, v in data.items()],
    )


def processes(rows):
    return grid(
        "Processes  /  CPU per logical core",
        ["PID", "Name", "Status", "CPU", "RAM (RSS)"],
        [
            (p["pid"], p["name"], p["status"], f"{p['cpu_percent']:.1f}%", size(p["rss"]))
            for p in rows
        ],
    )


def disks(data):
    return grid(
        "Volumes",
        ["Mount", "Used", "Free", "Total", "Usage"],
        [
            (v["mount"], size(v["used"]), size(v["free"]), size(v["total"]), f"{v['percent']}%")
            for v in data["volumes"]
        ],
    )


def overview(data):
    sys, mem, net, cpu, health = (data[k] for k in ("system", "memory", "network", "cpu", "health"))
    status = health["status"]
    heading = Text("PYSYSTEM    ", style="bold cyan")
    heading.append(sys["hostname"] + "   " + sys["current_time"] + "   ")
    heading.append(status.upper(), style=f"bold {COLORS[status]}")
    volumes = data["disk"]["volumes"]
    highest = max(volumes, key=lambda v: v["percent"], default=None)
    rows = [
        ("CPU", f"{cpu['percent']}%", f"{cpu['logical_cores']} logical cores"),
        ("RAM", f"{mem['percent']}%", f"{size(mem['available'])} available"),
        (
            "Fullest volume",
            f"{highest['percent']}%" if highest else "N/A",
            highest["mount"] if highest else "Unavailable",
        ),
        ("Network", f"{size(net['download_Bps'])}/s down", f"{size(net['upload_Bps'])}/s up"),
    ]
    parts = [Panel(heading, border_style="cyan"), grid("", ["Resource", "Current", "Detail"], rows)]
    for alert in health["alerts"]:
        parts.append(
            Text(
                f"{alert['resource']}  {alert['level'].upper()}  {alert['percent']}% / limit {alert['threshold']}%",
                style=COLORS[alert["level"]],
            )
        )
    if health["unreadable_volumes"]:
        parts.append(
            Text("Skipped volumes: " + ", ".join(health["unreadable_volumes"]), style="yellow")
        )
    parts.extend(
        [
            processes(data["processes"]),
            Text(f"Uptime {sys['uptime']}    |    Ctrl+C stops live monitoring", style="dim"),
        ]
    )
    return Group(*parts)


def analysis_view(result):
    details = {k: v for k, v in result.items() if k not in ("largest", "types", "groups")}
    for key in ("total_bytes", "extra_bytes"):
        if key in details:
            details[key] = size(details[key])
    parts = [fields("Folder summary", details)]
    if "groups" in result:
        parts.append(
            grid(
                f"Duplicate groups ({len(result['groups'])})",
                ["Each", "Files"],
                [(size(g["bytes_each"]), "\n".join(g["paths"])) for g in result["groups"]],
            )
        )
    else:
        parts.append(
            grid(
                "Largest files",
                ["Size", "Path"],
                [(size(f["bytes"]), f["path"]) for f in result["largest"]],
            )
        )
        parts.append(
            grid(
                "File types",
                ["Extension", "Files", "Size"],
                [(f["extension"], f["count"], size(f["bytes"])) for f in result["types"]],
            )
        )
    return Group(*parts)


def monitor(console, settings, limits, logger, count=None, live=False):
    with BackgroundMonitor(settings, limits, logger) as worker:
        if live:
            with Live(console=console, auto_refresh=False) as view:
                while count is None or count > 0:
                    view.update(overview(worker.get()), refresh=True)
                    if count is not None:
                        count -= 1
        else:
            while count is None or count > 0:
                data = worker.get()
                console.print(overview(data))
                for event in data["events"]:
                    console.print(Text(event))
                if count is not None:
                    count -= 1
