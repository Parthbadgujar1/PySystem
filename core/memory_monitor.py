import psutil


def read_memory():
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "total": ram.total,
        "available": ram.available,
        "used": ram.used,
        "percent": ram.percent,
        "swap": {
            "total": swap.total,
            "used": swap.used,
            "free": swap.free,
            "percent": swap.percent,
        },
    }
