"""Basic machine identity. User-specific paths are opt-in."""

import getpass
import os
import platform
import socket
import sys
import time

import psutil

from utils.helpers import duration, local_time


def get_system_info(include_private=False):
    boot = psutil.boot_time()
    info = {
        "hostname": socket.gethostname(),
        "operating_system": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor() or "Unavailable",
        "python_version": platform.python_version(),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cpu_count": psutil.cpu_count() or os.cpu_count(),
        "current_time": local_time(),
        "boot_time": local_time(boot),
        "uptime": duration(max(0, time.time() - boot)),
    }
    if include_private:
        try:
            info["username"] = getpass.getuser()
        except (OSError, KeyError):
            info["username"] = "Unavailable"
        info.update(python_executable=sys.executable, working_directory=os.getcwd())
    return info
