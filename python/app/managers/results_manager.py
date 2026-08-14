"""Owns the full scan result set and splits it into Photos/Files buckets for
the two result tabs, applying each tab's independent FilterState."""
from __future__ import annotations

from typing import List

from ..engine.base import ItemCategory, RecoverableItem
from ..models.filters import FilterState
from ..models.results_model import ResultsModel
from . import filter_manager


class ResultsManager:
    def __init__(self):
        self.photos = ResultsModel()
        self.files = ResultsModel()
        self.photo_filters = FilterState(type_filter="All Photos")
        self.file_filters = FilterState(type_filter="All Files")

    def reset(self) -> None:
        self.photos.clear()
        self.files.clear()

    def add_item(self, item: RecoverableItem) -> None:
        if item.category == ItemCategory.PHOTO:
            self.photos.add_item(item)
        else:
            self.files.add_item(item)

    def set_all_items(self, items: List[RecoverableItem]) -> None:
        photos = [i for i in items if i.category == ItemCategory.PHOTO]
        files = [i for i in items if i.category == ItemCategory.FILE]
        self.photos.set_items(photos)
        self.files.set_items(files)

    def refresh_visible(self) -> None:
        self.photos.apply_visible(filter_manager.apply_filters(self.photos.all_items, self.photo_filters))
        self.files.apply_visible(filter_manager.apply_filters(self.files.all_items, self.file_filters))

    def reset_filters(self) -> None:
        self.photo_filters = FilterState(type_filter="All Photos")
        self.file_filters = FilterState(type_filter="All Files")
        self.refresh_visible()
