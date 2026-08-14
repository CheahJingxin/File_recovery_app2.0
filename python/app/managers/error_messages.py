from ..engine.base import ErrorCode

_MESSAGES = {
    ErrorCode.NONE: "",
    ErrorCode.USB_DISCONNECTED: "The device was disconnected. Reconnect the USB cable and try again.",
    ErrorCode.DEVICE_LOCKED: "The phone screen is locked. Unlock it and try again.",
    ErrorCode.USB_DEBUGGING_DISABLED: "USB debugging is disabled. Enable it in Developer Options.",
    ErrorCode.PERMISSION_DENIED: "Permission denied — the device may not be rooted or the storage isn't accessible.",
    ErrorCode.CORRUPTED_STORAGE: "The device's storage appears corrupted or unreadable.",
    ErrorCode.UNSUPPORTED_DEVICE: "This device isn't supported.",
    ErrorCode.SCAN_INTERRUPTED: "The scan was interrupted before it could finish.",
    ErrorCode.RECOVERY_FAILED: "Recovery failed for one or more files.",
    ErrorCode.ADB_NOT_FOUND: "adb was not found. Install Android Platform Tools or set FILE_RECOVERY_ADB_PATH.",
    ErrorCode.UNKNOWN: "An unknown error occurred.",
}


def message_for(error: ErrorCode) -> str:
    return _MESSAGES.get(error, _MESSAGES[ErrorCode.UNKNOWN])
