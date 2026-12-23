"""Evaluate CPU, memory and each volume against configured thresholds."""


def assess(cpu, memory, disk, thresholds):
    readings = [("cpu", "CPU", cpu["percent"]), ("memory", "RAM", memory["percent"])]
    readings.extend(("disk", f"Disk {v['mount']}", v["percent"]) for v in disk["volumes"])
    alerts = []
    for kind, label, value in readings:
        for level in ("critical", "warning"):
            limit = thresholds[kind][level]
            if value >= limit:
                alerts.append(
                    {"resource": label, "level": level, "percent": value, "threshold": limit}
                )
                break
    status = "normal"
    if disk["skipped"] or not disk["volumes"]:
        status = "partial"
    if alerts:
        status = "critical" if any(a["level"] == "critical" for a in alerts) else "warning"
    return {"status": status, "alerts": alerts, "unreadable_volumes": disk["skipped"]}
