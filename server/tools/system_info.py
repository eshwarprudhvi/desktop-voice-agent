import platform
import socket
import sys
import psutil


def get_system_info() -> dict:
    """Retrieve basic information about the computer."""

    return {
        "operating_system": platform.system(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "computer_name": socket.gethostname(),
        "python_version": sys.version.split()[0],
    }


def get_cpu_usage() -> dict:
    """Retrieve current CPU utilization."""

    return {
        "cpu_usage_percent": psutil.cpu_percent(interval=1),
        "cpu_cores": psutil.cpu_count(logical=False),
        "logical_processors": psutil.cpu_count(logical=True),
    }


def get_memory_usage() -> dict:
    """Retrieve current RAM utilization."""

    memory = psutil.virtual_memory()

    return {
        "total_memory_gb": round(memory.total / (1024 ** 3), 2),
        "available_memory_gb": round(memory.available / (1024 ** 3), 2),
        "used_memory_gb": round(memory.used / (1024 ** 3), 2),
        "memory_usage_percent": memory.percent,
    }


def get_disk_usage() -> dict:
    """Retrieve usage for every mounted disk drive."""

    drives = []
    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts or not part.fstype:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        drives.append({
            "drive": part.mountpoint,
            "total_gb": round(usage.total / (1024 ** 3), 1),
            "used_gb": round(usage.used / (1024 ** 3), 1),
            "free_gb": round(usage.free / (1024 ** 3), 1),
            "usage_percent": usage.percent,
        })
    return {"drives": drives}


def get_battery_status() -> dict:
    """Retrieve battery level and charging state."""

    battery = psutil.sensors_battery()
    if battery is None:
        return {"has_battery": False, "message": "No battery detected."}

    minutes_left = (
        None
        if battery.secsleft in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN)
        else round(battery.secsleft / 60)
    )
    return {
        "has_battery": True,
        "percent": round(battery.percent),
        "plugged_in": battery.power_plugged,
        "minutes_remaining": minutes_left,
    }


def get_network_status() -> dict:
    """Retrieve network interfaces, local IPs and data transferred."""

    import socket

    interfaces = []
    stats = psutil.net_if_stats()
    for name, addrs in psutil.net_if_addrs().items():
        if name not in stats or not stats[name].isup:
            continue
        ipv4 = [a.address for a in addrs if a.family == socket.AF_INET]
        if ipv4 and not ipv4[0].startswith("127."):
            interfaces.append({"interface": name, "ipv4": ipv4[0]})

    io = psutil.net_io_counters()
    return {
        "active_interfaces": interfaces,
        "sent_mb": round(io.bytes_sent / (1024 ** 2), 1),
        "received_mb": round(io.bytes_recv / (1024 ** 2), 1),
    }


def get_uptime() -> dict:
    """Retrieve how long the computer has been running."""

    import time

    seconds = int(time.time() - psutil.boot_time())
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    return {"days": days, "hours": hours, "minutes": rem // 60}


def get_top_processes(count: int = 5, sort_by: str = "memory") -> list:
    """Retrieve the processes using the most memory or CPU."""

    count = max(1, min(int(count), 15))
    key = "cpu_percent" if sort_by == "cpu" else "memory_percent"

    procs = list(psutil.process_iter(["name", "cpu_percent", "memory_percent"]))
    if key == "cpu_percent":
        psutil.cpu_percent(interval=0.5)  # let per-process CPU counters settle
        procs = [
            p for p in psutil.process_iter(["name", "cpu_percent", "memory_percent"])
        ]

    # Merge duplicates by name (e.g. many chrome.exe processes)
    totals: dict[str, float] = {}
    for p in procs:
        name = p.info["name"] or "unknown"
        if name in ("System Idle Process", "Idle"):
            continue
        value = p.info[key] or 0.0
        if key == "cpu_percent":
            value /= psutil.cpu_count(logical=True) or 1  # share of total CPU
        totals[name] = totals.get(name, 0.0) + value

    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:count]
    label = "cpu_percent" if key == "cpu_percent" else "memory_percent"
    return [{"name": n, label: round(v, 1)} for n, v in ranked]


def get_current_datetime() -> dict:
    """Retrieve the current local date, time and weekday."""

    from datetime import datetime

    now = datetime.now()
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%I:%M %p"),
        "weekday": now.strftime("%A"),
    }
