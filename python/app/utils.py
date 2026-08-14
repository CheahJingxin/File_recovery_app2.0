"""Small formatting helpers shared across the UI."""
from __future__ import annotations

import datetime


def format_bytes(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def format_epoch(epoch_seconds: int) -> str:
    if not epoch_seconds:
        return "Unknown"
    try:
        dt = datetime.datetime.fromtimestamp(epoch_seconds)
        return dt.strftime("%Y-%m-%d %H:%M")
    except (OSError, OverflowError, ValueError):
        return "Unknown"


def format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}h {m}m {s}s"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def default_recovery_dir() -> str:
    import os
    return os.path.join(os.path.expanduser("~"), "Recovered")
