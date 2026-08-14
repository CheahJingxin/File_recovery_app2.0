"""Reads/writes data/settings.json."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from typing import List

DEFAULT_SETTINGS_PATH = os.path.join("data", "settings.json")


@dataclass
class Settings:
    demo_mode: bool = False
    default_recovery_dir: str = ""
    adb_path: str = "adb"
    splitter_sizes: List[int] = field(default_factory=lambda: [280, 700, 340])


class SettingsManager:
    def __init__(self, path: str = DEFAULT_SETTINGS_PATH):
        self.path = path
        self.settings = self._load()

    def _load(self) -> Settings:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return Settings(**{**asdict(Settings()), **data})
            except (json.JSONDecodeError, OSError, TypeError):
                pass
        return Settings()

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(asdict(self.settings), f, indent=2)

    def update(self, **kwargs) -> None:
        for key, value in kwargs.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
        self.save()
