"""Coordinates fetching + rendering the right-hand preview pane: pulls bytes
from the engine, converts to a QPixmap, and tracks rotation/zoom state for
the currently previewed item."""
from __future__ import annotations

import tempfile
from typing import Optional

from PySide6.QtGui import QPixmap

from ..engine.base import EngineBase, RecoverableItem
from ..preview_image import pixmap_from_bytes, rotate_pixmap, scale_pixmap


class PreviewManager:
    def __init__(self, engine: EngineBase):
        self.engine = engine
        self.current_item: Optional[RecoverableItem] = None
        self._base_pixmap: QPixmap = QPixmap()
        self.rotation_degrees = 0
        self.zoom_factor = 1.0

    def load(self, device_id: str, item: RecoverableItem) -> QPixmap:
        self.current_item = item
        self.rotation_degrees = 0
        self.zoom_factor = 1.0

        with tempfile.TemporaryDirectory(prefix="phonerecovery_preview_") as tmp:
            data = self.engine.get_preview_bytes(device_id, item, tmp)
        self._base_pixmap = pixmap_from_bytes(data)
        return self._base_pixmap

    def rotate(self, delta_degrees: int) -> QPixmap:
        self.rotation_degrees = (self.rotation_degrees + delta_degrees) % 360
        return rotate_pixmap(self._base_pixmap, self.rotation_degrees)

    def zoom(self, factor_delta: float, target_size) -> QPixmap:
        self.zoom_factor = max(0.25, min(4.0, self.zoom_factor + factor_delta))
        rotated = rotate_pixmap(self._base_pixmap, self.rotation_degrees)
        return scale_pixmap(rotated, self.zoom_factor, target_size)

    def current_pixmap(self) -> QPixmap:
        return rotate_pixmap(self._base_pixmap, self.rotation_degrees)
