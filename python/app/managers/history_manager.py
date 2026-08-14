"""SQLite-backed recovery history (data/history.db)."""
from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from typing import List

DEFAULT_DB_PATH = os.path.join("data", "history.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS recovery_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  scan_date TEXT NOT NULL,
  device_name TEXT NOT NULL,
  files_recovered INTEGER NOT NULL,
  destination TEXT NOT NULL,
  duration_seconds REAL NOT NULL
);
"""


@dataclass
class HistoryEntry:
    id: int
    scan_date: str
    device_name: str
    files_recovered: int
    destination: str
    duration_seconds: float


class HistoryManager:
    def __init__(self, path: str = DEFAULT_DB_PATH):
        self.path = path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute(_SCHEMA)
        self._conn.commit()

    def add_entry(self, scan_date: str, device_name: str, files_recovered: int,
                  destination: str, duration_seconds: float) -> None:
        self._conn.execute(
            "INSERT INTO recovery_history (scan_date, device_name, files_recovered, "
            "destination, duration_seconds) VALUES (?, ?, ?, ?, ?)",
            (scan_date, device_name, files_recovered, destination, duration_seconds),
        )
        self._conn.commit()

    def list_entries(self) -> List[HistoryEntry]:
        cur = self._conn.execute(
            "SELECT id, scan_date, device_name, files_recovered, destination, "
            "duration_seconds FROM recovery_history ORDER BY id DESC"
        )
        return [HistoryEntry(*row) for row in cur.fetchall()]

    def close(self) -> None:
        self._conn.close()
