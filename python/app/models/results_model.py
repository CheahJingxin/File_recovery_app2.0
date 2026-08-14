"""Backs the QTableWidget in each results tab: holds the full item list plus
whatever the current filter/sort narrows it down to."""
from __future__ import annotations

from typing import List

from ..engine.base import RecoverableItem


class ResultsModel:
    def __init__(self):
        self.all_items: List[RecoverableItem] = []
        self.visible_items: List[RecoverableItem] = []

    def set_items(self, items: List[RecoverableItem]) -> None:
        self.all_items = list(items)
        self.visible_items = list(items)

    def add_item(self, item: RecoverableItem) -> None:
        self.all_items.append(item)
        self.visible_items.append(item)

    def apply_visible(self, items: List[RecoverableItem]) -> None:
        self.visible_items = items

    def clear(self) -> None:
        self.all_items = []
        self.visible_items = []

    def __len__(self) -> int:
        return len(self.visible_items)
