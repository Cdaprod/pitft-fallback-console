"""Low-overhead Linux metrics for the system page."""

from __future__ import annotations

import shutil
import socket
import subprocess
from pathlib import Path


def first_ip_address() -> str:
    try:
        addresses = subprocess.check_output(
            ["hostname", "-I"], text=True, timeout=2
        ).split()
        return addresses[0] if addresses else "NO NETWORK"
    except (OSError, subprocess.SubprocessError):
        return "NO NETWORK"


def memory_usage() -> tuple[int, int, float]:
    values: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, value = line.split(":", 1)
            values[key] = int(value.strip().split()[0])
        total = values["MemTotal"]
        used = total - values["MemAvailable"]
        return used // 1024, total // 1024, used * 100 / total
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        return 0, 0, 0.0


def cpu_temperature() -> float:
    try:
        value = Path("/sys/class/thermal/thermal_zone0/temp").read_text().strip()
        return int(value) / 1000
    except (OSError, ValueError):
        return 0.0


def uptime_text() -> str:
    try:
        total = int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError):
        return "unknown"
    days, remainder = divmod(total, 86_400)
    hours, remainder = divmod(remainder, 3_600)
    minutes = remainder // 60
    return f"{days}d {hours}h" if days else f"{hours}h {minutes}m"


def system_lines() -> tuple[str, ...]:
    try:
        load = Path("/proc/loadavg").read_text().split()[0]
    except (OSError, IndexError):
        load = "?"
    used_mem, total_mem, mem_percent = memory_usage()
    disk = shutil.disk_usage("/")
    used_disk = disk.used / 1024**3
    total_disk = disk.total / 1024**3
    disk_percent = disk.used * 100 / disk.total
    return (
        f"IP: {first_ip_address()}",
        f"CPU Load: {load}",
        f"Mem: {used_mem}/{total_mem} MB {mem_percent:.0f}%",
        f"Disk: {used_disk:.0f}/{total_disk:.0f} GB {disk_percent:.0f}%",
        f"CPU Temp: {cpu_temperature():.1f} C",
    )


def hostname() -> str:
    return socket.gethostname()
