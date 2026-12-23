"""Measure mounted local volumes, including the operating system drive."""

import os
from pathlib import Path

import psutil


def read_disks():
    system = Path(os.environ.get("SystemRoot", "/")).anchor or "/"
    mounts = [system]
    try:
        for part in psutil.disk_partitions(all=False):
            if (
                "cdrom" in part.opts
                or "remote" in part.opts
                or part.fstype.lower() in {"nfs", "nfs4", "cifs", "smbfs"}
            ):
                continue
            # Containers may bind-mount individual files as virtual partitions.
            if os.name != "nt" and os.path.isfile(part.mountpoint):
                continue
            mounts.append(part.mountpoint)
    except (psutil.Error, OSError):
        pass
    disks, skipped, seen = [], [], set()
    for mount in mounts:
        key = os.path.normcase(os.path.normpath(mount))
        if key in seen:
            continue
        seen.add(key)
        try:
            usage = psutil.disk_usage(mount)
        except (OSError, psutil.Error):
            skipped.append(mount)
            continue
        if usage.total:
            disks.append(
                {
                    "mount": mount,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                    "percent": usage.percent,
                }
            )
        else:
            skipped.append(mount)
    return {"volumes": disks, "skipped": skipped}
