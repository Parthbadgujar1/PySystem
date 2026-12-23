"""Read-only process explorer. Keep process objects across the sample."""

import psutil

PROCESS_ERRORS = (psutil.Error, OSError)


def start_processes():
    processes = []
    for proc in psutil.process_iter():
        if proc.pid == 0:  # Windows System Idle Process
            continue
        try:
            proc.cpu_percent(None)
            processes.append(proc)
        except PROCESS_ERRORS:
            continue
    return processes


def read_processes(processes, limit=10, sort="cpu", pid=None):
    rows = []
    for proc in processes:
        if pid is not None and proc.pid != pid:
            continue
        try:
            with proc.oneshot():
                rows.append(
                    {
                        "pid": proc.pid,
                        "name": proc.name(),
                        "status": proc.status(),
                        "cpu_percent": proc.cpu_percent(None),
                        "rss": proc.memory_info().rss,
                    }
                )
        except PROCESS_ERRORS:
            continue
    key = "cpu_percent" if sort == "cpu" else "rss"
    return sorted(rows, key=lambda row: (row[key], row["rss"]), reverse=True)[:limit]
