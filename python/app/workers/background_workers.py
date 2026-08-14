"""QThread wrappers so engine calls never block the UI thread.

Engine callbacks (progress_cb/item_cb) may fire from a non-Qt thread (the
mock engine's daemon thread, or a C++ thread calling back into Python via
pybind11). Emitting a Qt signal from any thread is safe — Qt automatically
queues the delivery onto the receiving QObject's thread — so workers simply
forward every callback straight into a signal emission.
"""
from __future__ import annotations

import threading
from typing import List, Optional

from PySide6.QtCore import QThread, Signal

from ..engine.base import (
    DeviceInfo,
    EngineBase,
    RecoverableItem,
    RecoveryProgress,
    RecoveryReport,
    ScanMode,
    ScanProgress,
)


class DeviceWorker(QThread):
    devices_ready = Signal(list)  # List[DeviceInfo]
    error = Signal(str)

    def __init__(self, engine: EngineBase, parent=None):
        super().__init__(parent)
        self.engine = engine

    def run(self) -> None:
        try:
            devices: List[DeviceInfo] = self.engine.list_devices()
            self.devices_ready.emit(devices)
        except Exception as exc:  # noqa: BLE001 - surface any engine error to the UI
            self.error.emit(str(exc))


class ScanWorker(QThread):
    progress_updated = Signal(object)  # ScanProgress
    item_found = Signal(object)        # RecoverableItem
    scan_finished = Signal(str)        # scan_id
    error = Signal(str)

    def __init__(self, engine: EngineBase, device_id: str, mode: ScanMode, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.device_id = device_id
        self.mode = mode
        self.scan_id: Optional[str] = None
        self._done_event = threading.Event()

    def _on_progress(self, progress: ScanProgress) -> None:
        self.progress_updated.emit(progress)
        if progress.completed or progress.cancelled:
            self._done_event.set()

    def _on_item(self, item: RecoverableItem) -> None:
        self.item_found.emit(item)

    def run(self) -> None:
        try:
            handle = self.engine.start_scan(
                self.device_id, self.mode,
                progress_cb=self._on_progress, item_cb=self._on_item,
            )
            self.scan_id = handle.id
            # The engine scans on its own thread; wait here until it signals done
            # (with a generous timeout so a stuck engine can't hang the UI forever).
            self._done_event.wait(timeout=600)
            self.scan_finished.emit(self.scan_id)
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))

    def pause(self) -> None:
        if self.scan_id:
            self.engine.pause_scan(self.scan_id)

    def resume(self) -> None:
        if self.scan_id:
            self.engine.resume_scan(self.scan_id)

    def cancel(self) -> None:
        if self.scan_id:
            self.engine.cancel_scan(self.scan_id)


class RecoveryWorker(QThread):
    progress_updated = Signal(object)  # RecoveryProgress
    finished_report = Signal(object)   # RecoveryReport
    error = Signal(str)

    def __init__(self, engine: EngineBase, device_id: str, items: List[RecoverableItem],
                 destination: str, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.device_id = device_id
        self.items = items
        self.destination = destination

    def run(self) -> None:
        try:
            report: RecoveryReport = self.engine.recover_items(
                self.device_id, self.items, self.destination,
                progress_cb=lambda p: self.progress_updated.emit(p),
            )
            self.finished_report.emit(report)
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))
