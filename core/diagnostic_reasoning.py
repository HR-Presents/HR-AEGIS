"""Conservative interpretation of hardware snapshots."""

import re


def percentage(text, pattern):
    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        return None

    value = float(match.group(1))

    return value if 0 <= value <= 100 else None


def interpret_reading(text):
    cpu = percentage(
        text,
        r"CPU utilization is ([0-9.]+) percent",
    )

    ram = percentage(
        text,
        r"RAM usage is ([0-9.]+) percent",
    )

    disk = percentage(
        text,
        r"system drive is ([0-9.]+) percent full",
    )

    if cpu is None or ram is None or disk is None:
        return None

    findings = []

    if cpu >= 90:
        findings.append(
            "CPU utilization is high in this snapshot. "
            "Sustained measurements are needed."
        )
    else:
        findings.append(
            "This snapshot does not establish CPU saturation."
        )

    if ram >= 90:
        findings.append(
            "Memory utilization is high. Check available "
            "memory and paging activity."
        )
    else:
        findings.append(
            "Memory utilization alone does not establish "
            "memory pressure."
        )

    if disk >= 95:
        findings.append(
            "The system drive has little remaining capacity. "
            "This does not establish a disk bottleneck."
        )
    else:
        findings.append(
            "Drive capacity usage does not measure "
            "disk activity or response latency."
        )

    return (
        " ".join(findings)
        + " Monitor resource usage while the slowdown occurs "
        "to identify the likely bottleneck."
    )
