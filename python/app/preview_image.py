"""Turns raw preview bytes (from engine.get_preview_bytes) into a QPixmap,
with rotate/zoom helpers used by the right-hand preview pane."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QTransform


def pixmap_from_bytes(data: bytes) -> QPixmap:
    pixmap = QPixmap()
    if data:
        pixmap.loadFromData(data)
    return pixmap


def rotate_pixmap(pixmap: QPixmap, degrees: int) -> QPixmap:
    if pixmap.isNull():
        return pixmap
    transform = QTransform().rotate(degrees)
    return pixmap.transformed(transform, Qt.SmoothTransformation)


def scale_pixmap(pixmap: QPixmap, zoom_factor: float, target_size) -> QPixmap:
    if pixmap.isNull():
        return pixmap
    scaled_size = pixmap.size() * zoom_factor
    return pixmap.scaled(
        min(scaled_size.width(), target_size.width() * 4),
        min(scaled_size.height(), target_size.height() * 4),
        Qt.KeepAspectRatio,
        Qt.SmoothTransformation,
    )
