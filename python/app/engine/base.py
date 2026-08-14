"""
Shared data types and the abstract engine interface.

MUST stay field-for-field in sync with native/include/recovery/types.hpp.
Both MockRecoveryEngine and NativeRecoveryEngine implement EngineBase, so
MainWindow and the background workers never need to know which one they're
talking to.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, List, Optional


# --------------------------------------------------------------------------- Enums
class ScanMode(Enum):
    QUICK = "Quick"
    DEEP = "Deep"
    RAW = "Raw"


class ItemCategory(Enum):
    PHOTO = "Photo"
    FILE = "File"


class ConfidenceLevel(Enum):
    EXCELLENT = "Excellent"
    GOOD = "Good"
    PARTIAL = "Partial"
    CORRUPTED = "Corrupted"


class ConnectionStatus(Enum):
    CONNECTED = "Connected"
    DISCONNECTED = "Disconnected"
    UNAUTHORIZED = "Unauthorized"
    OFFLINE = "Offline"


class ErrorCode(Enum):
    NONE = "None"
    USB_DISCONNECTED = "UsbDisconnected"
    DEVICE_LOCKED = "DeviceLocked"
    USB_DEBUGGING_DISABLED = "UsbDebuggingDisabled"
    PERMISSION_DENIED = "PermissionDenied"
    CORRUPTED_STORAGE = "CorruptedStorage"
    UNSUPPORTED_DEVICE = "UnsupportedDevice"
    SCAN_INTERRUPTED = "ScanInterrupted"
    RECOVERY_FAILED = "RecoveryFailed"
    ADB_NOT_FOUND = "AdbNotFound"
    UNKNOWN = "Unknown"


# ----------------------------------------------------------------------- Dataclasses
@dataclass
class DeviceInfo:
    id: str
    name: str
    manufacturer: str = ""
    model: str = ""
    android_version: str = ""
    storage_total_bytes: int = 0
    storage_free_bytes: int = 0
    status: ConnectionStatus = ConnectionStatus.DISCONNECTED
    is_rooted: bool = False
    is_mock: bool = False


@dataclass
class RecoverableItem:
    id: str
    name: str
    extension: str = ""
    original_path: str = ""
    file_type: str = ""
    size_bytes: int = 0
    deleted_at_epoch: int = 0
    width: int = 0
    height: int = 0
    category: ItemCategory = ItemCategory.FILE
    confidence: ConfidenceLevel = ConfidenceLevel.PARTIAL
    thumbnail_path: str = ""
    is_carved: bool = False
    local_source_path: str = ""


@dataclass
class ScanProgress:
    percent: float = 0.0
    current_operation: str = ""
    items_found: int = 0
    speed_items_per_sec: float = 0.0
    elapsed_seconds: float = 0.0
    eta_seconds: float = 0.0
    paused: bool = False
    cancelled: bool = False
    completed: bool = False
    message: str = ""
    error: ErrorCode = ErrorCode.NONE


@dataclass
class RecoveryProgress:
    percent: float = 0.0
    current_file: str = ""
    success_count: int = 0
    failed_count: int = 0
    completed: bool = False
    error: ErrorCode = ErrorCode.NONE


@dataclass
class RecoveryReport:
    success_count: int = 0
    failed_count: int = 0
    recovered_paths: List[str] = field(default_factory=list)
    failed_items: List[str] = field(default_factory=list)
    report_path: str = ""


@dataclass
class ScanHandle:
    id: str


ProgressCallback = Callable[[ScanProgress], None]
ItemCallback = Callable[[RecoverableItem], None]
RecoveryProgressCallback = Callable[[RecoveryProgress], None]


# ------------------------------------------------------------------- Engine interface
class EngineBase(ABC):
    """Implemented identically by MockRecoveryEngine and NativeRecoveryEngine."""

    @abstractmethod
    def list_devices(self) -> List[DeviceInfo]: ...

    @abstractmethod
    def start_scan(
        self,
        device_id: str,
        mode: ScanMode,
        progress_cb: Optional[ProgressCallback] = None,
        item_cb: Optional[ItemCallback] = None,
    ) -> ScanHandle: ...

    @abstractmethod
    def pause_scan(self, scan_id: str) -> None: ...

    @abstractmethod
    def resume_scan(self, scan_id: str) -> None: ...

    @abstractmethod
    def cancel_scan(self, scan_id: str) -> None: ...

    @abstractmethod
    def get_scan_items(self, scan_id: str) -> List[RecoverableItem]: ...

    @abstractmethod
    def recover_items(
        self,
        device_id: str,
        items: List[RecoverableItem],
        destination: str,
        progress_cb: Optional[RecoveryProgressCallback] = None,
    ) -> RecoveryReport: ...

    @abstractmethod
    def get_preview_bytes(self, device_id: str, item: RecoverableItem, temp_dir: str) -> bytes: ...

    @abstractmethod
    def recent_logs(self) -> List[str]: ...
