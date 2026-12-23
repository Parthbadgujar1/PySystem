"""Prime both non-blocking counters before each measurement window."""

import psutil


def start_cpu():
    psutil.cpu_percent(interval=None)
    psutil.cpu_percent(interval=None, percpu=True)


def read_cpu():
    total = psutil.cpu_percent(interval=None)
    cores = psutil.cpu_percent(interval=None, percpu=True)
    try:
        freq = psutil.cpu_freq()
    except (OSError, NotImplementedError, psutil.Error):
        freq = None
    return {
        "percent": total,
        "per_core_percent": cores,
        "logical_cores": psutil.cpu_count(),
        "physical_cores": psutil.cpu_count(logical=False),
        "current_mhz": round(freq.current, 1) if freq else None,
        "max_mhz": round(freq.max, 1) if freq else None,
    }
