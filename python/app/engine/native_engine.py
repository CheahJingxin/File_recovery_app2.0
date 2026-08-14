"""
NativeRecoveryEngine — thin adapter around the compiled `recovery_engine`
pybind11 module, converting between its structs/enums and the plain
dataclasses/enums in engine/base.py so MainWindow only ever deals with the
EngineBase interface.

Importing this module raises ImportError if `recovery_engine` isn't built
yet — engine/__init__.py catches that and falls back to MockRecoveryEngine.
"""
from __future__ import annotations

from typing import List, Optional

import recovery_engine as _native  # the compiled .pyd/.so — raises ImportError if missing

from .base import (
    ConfidenceLevel,
    ConnectionStatus,
    DeviceInfo,
    EngineBase,
    ErrorCode,
    ItemCallback,
    ItemCategory,
    ProgressCallback,
    RecoverableItem,
    RecoveryProgress,
    RecoveryProgressCallback,
    RecoveryReport,
    ScanHandle,
    ScanMode,
    ScanProgress,
)

_SCAN_MODE_TO_NATIVE = {
    ScanMode.QUICK: _native.ScanMode.Quick,
    ScanMode.DEEP: _native.ScanMode.Deep,
    ScanMode.RAW: _native.ScanMode.Raw,
}
_CATEGORY_FROM_NATIVE = {
    _native.ItemCategory.Photo: ItemCategory.PHOTO,
    _native.ItemCategory.File: ItemCategory.FILE,
}
_CONFIDENCE_FROM_NATIVE = {
    _native.ConfidenceLevel.Excellent: ConfidenceLevel.EXCELLENT,
    _native.ConfidenceLevel.Good: ConfidenceLevel.GOOD,
    _native.ConfidenceLevel.Partial: ConfidenceLevel.PARTIAL,
    _native.ConfidenceLevel.Corrupted: ConfidenceLevel.CORRUPTED,
}
_STATUS_FROM_NATIVE = {
    _native.ConnectionStatus.Connected: ConnectionStatus.CONNECTED,
    _native.ConnectionStatus.Disconnected: ConnectionStatus.DISCONNECTED,
    _native.ConnectionStatus.Unauthorized: ConnectionStatus.UNAUTHORIZED,
    _native.ConnectionStatus.Offline: ConnectionStatus.OFFLINE,
}
_ERROR_FROM_NATIVE = {
    _native.ErrorCode.None_: ErrorCode.NONE,
    _native.ErrorCode.UsbDisconnected: ErrorCode.USB_DISCONNECTED,
    _native.ErrorCode.DeviceLocked: ErrorCode.DEVICE_LOCKED,
    _native.ErrorCode.UsbDebuggingDisabled: ErrorCode.USB_DEBUGGING_DISABLED,
    _native.ErrorCode.PermissionDenied: ErrorCode.PERMISSION_DENIED,
    _native.ErrorCode.CorruptedStorage: ErrorCode.CORRUPTED_STORAGE,
    _native.ErrorCode.UnsupportedDevice: ErrorCode.UNSUPPORTED_DEVICE,
    _native.ErrorCode.ScanInterrupted: ErrorCode.SCAN_INTERRUPTED,
    _native.ErrorCode.RecoveryFailed: ErrorCode.RECOVERY_FAILED,
    _native.ErrorCode.AdbNotFound: ErrorCode.ADB_NOT_FOUND,
    _native.ErrorCode.Unknown: ErrorCode.UNKNOWN,
}


def _device_from_native(d) -> DeviceInfo:
    return DeviceInfo(
        id=d.id, name=d.name, manufacturer=d.manufacturer, model=d.model,
        android_version=d.android_version, storage_total_bytes=d.storage_total_bytes,
        storage_free_bytes=d.storage_free_bytes,
        status=_STATUS_FROM_NATIVE.get(d.status, ConnectionStatus.DISCONNECTED),
        is_rooted=d.is_rooted, is_mock=d.is_mock,
    )


def _item_from_native(i) -> RecoverableItem:
    return RecoverableItem(
        id=i.id, name=i.name, extension=i.extension, original_path=i.original_path,
        file_type=i.file_type, size_bytes=i.size_bytes, deleted_at_epoch=i.deleted_at_epoch,
        width=i.width, height=i.height,
        category=_CATEGORY_FROM_NATIVE.get(i.category, ItemCategory.FILE),
        confidence=_CONFIDENCE_FROM_NATIVE.get(i.confidence, ConfidenceLevel.PARTIAL),
        thumbnail_path=i.thumbnail_path, is_carved=i.is_carved,
        local_source_path=i.local_source_path,
    )


def _item_to_native(item: RecoverableItem):
    n = _native.RecoverableItem()
    n.id, n.name, n.extension = item.id, item.name, item.extension
    n.original_path, n.file_type = item.original_path, item.file_type
    n.size_bytes, n.deleted_at_epoch = item.size_bytes, item.deleted_at_epoch
    n.width, n.height = item.width, item.height
    n.is_carved, n.local_source_path = item.is_carved, item.local_source_path
    return n


def _progress_from_native(p) -> ScanProgress:
    return ScanProgress(
        percent=p.percent, current_operation=p.current_operation, items_found=p.items_found,
        speed_items_per_sec=p.speed_items_per_sec, elapsed_seconds=p.elapsed_seconds,
        eta_seconds=p.eta_seconds, paused=p.paused, cancelled=p.cancelled,
        completed=p.completed, message=p.message,
        error=_ERROR_FROM_NATIVE.get(p.error, ErrorCode.UNKNOWN),
    )


class NativeRecoveryEngine(EngineBase):
    def __init__(self):
        self._engine = _native.RecoveryEngine()

    def list_devices(self) -> List[DeviceInfo]:
        return [_device_from_native(d) for d in self._engine.list_devices()]

    def start_scan(
        self, device_id: str, mode: ScanMode,
        progress_cb: Optional[ProgressCallback] = None,
        item_cb: Optional[ItemCallback] = None,
    ) -> ScanHandle:
        native_progress_cb = (lambda p: progress_cb(_progress_from_native(p))) if progress_cb else None
        native_item_cb = (lambda i: item_cb(_item_from_native(i))) if item_cb else None

        handle = self._engine.start_scan(
            device_id, _SCAN_MODE_TO_NATIVE[mode], native_progress_cb, native_item_cb
        )
        return ScanHandle(id=handle.id)

    def pause_scan(self, scan_id: str) -> None:
        self._engine.pause_scan(scan_id)

    def resume_scan(self, scan_id: str) -> None:
        self._engine.resume_scan(scan_id)

    def cancel_scan(self, scan_id: str) -> None:
        self._engine.cancel_scan(scan_id)

    def get_scan_items(self, scan_id: str) -> List[RecoverableItem]:
        return [_item_from_native(i) for i in self._engine.get_scan_items(scan_id)]

    def recover_items(
        self, device_id: str, items: List[RecoverableItem], destination: str,
        progress_cb: Optional[RecoveryProgressCallback] = None,
    ) -> RecoveryReport:
        native_items = [_item_to_native(i) for i in items]
        native_cb = None
        if progress_cb:
            def native_cb(p):
                progress_cb(RecoveryProgress(
                    percent=p.percent, current_file=p.current_file,
                    success_count=p.success_count, failed_count=p.failed_count,
                    completed=p.completed, error=_ERROR_FROM_NATIVE.get(p.error, ErrorCode.UNKNOWN),
                ))

        report = self._engine.recover_items(device_id, native_items, destination, native_cb)
        return RecoveryReport(
            success_count=report.success_count, failed_count=report.failed_count,
            recovered_paths=list(report.recovered_paths), failed_items=list(report.failed_items),
            report_path=report.report_path,
        )

    def get_preview_bytes(self, device_id: str, item: RecoverableItem, temp_dir: str) -> bytes:
        return self._engine.get_preview_bytes(device_id, _item_to_native(item), temp_dir)

    def recent_logs(self) -> List[str]:
        return list(self._engine.recent_logs())
