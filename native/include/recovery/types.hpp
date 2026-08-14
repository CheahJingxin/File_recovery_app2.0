#pragma once
// Shared data types for the recovery engine.
// MUST stay field-for-field in sync with python/app/engine/base.py.

#include <cstdint>
#include <string>
#include <vector>

namespace recovery {

enum class ScanMode { Quick, Deep, Raw };

enum class ItemCategory { Photo, File };

enum class ConfidenceLevel { Excellent, Good, Partial, Corrupted };

enum class ConnectionStatus { Connected, Disconnected, Unauthorized, Offline };

// NOTE: "None" is a reserved word in Python, so the pybind11 binding exposes
// this value as ErrorCode.None_ on the Python side. The C++ name stays None.
enum class ErrorCode {
    None,
    UsbDisconnected,
    DeviceLocked,
    UsbDebuggingDisabled,
    PermissionDenied,
    CorruptedStorage,
    UnsupportedDevice,
    ScanInterrupted,
    RecoveryFailed,
    AdbNotFound,
    Unknown
};

struct DeviceInfo {
    std::string id;
    std::string name;
    std::string manufacturer;
    std::string model;
    std::string android_version;
    uint64_t storage_total_bytes = 0;
    uint64_t storage_free_bytes = 0;
    ConnectionStatus status = ConnectionStatus::Disconnected;
    bool is_rooted = false;
    bool is_mock = false;
};

struct RecoverableItem {
    std::string id;
    std::string name;
    std::string extension;
    std::string original_path;
    std::string file_type;
    uint64_t size_bytes = 0;
    int64_t deleted_at_epoch = 0;
    int width = 0;
    int height = 0;
    ItemCategory category = ItemCategory::File;
    ConfidenceLevel confidence = ConfidenceLevel::Partial;
    std::string thumbnail_path;
    bool is_carved = false;
    std::string local_source_path;
};

struct ScanProgress {
    double percent = 0.0;
    std::string current_operation;
    int items_found = 0;
    double speed_items_per_sec = 0.0;
    double elapsed_seconds = 0.0;
    double eta_seconds = 0.0;
    bool paused = false;
    bool cancelled = false;
    bool completed = false;
    std::string message;
    ErrorCode error = ErrorCode::None;
};

struct RecoveryProgress {
    double percent = 0.0;
    std::string current_file;
    int success_count = 0;
    int failed_count = 0;
    bool completed = false;
    ErrorCode error = ErrorCode::None;
};

struct RecoveryReport {
    int success_count = 0;
    int failed_count = 0;
    std::vector<std::string> recovered_paths;
    std::vector<std::string> failed_items;
    std::string report_path;
};

// One entry in the file-signature carving table (recovery_algorithm.cpp).
struct FileSignature {
    std::string extension;
    std::string file_type;
    std::vector<uint8_t> header;
    std::vector<uint8_t> footer;   // empty = no footer, use max_size cap instead
    size_t header_offset = 0;      // some signatures (e.g. MP4 ftyp) start at an offset
    size_t max_size = 20 * 1024 * 1024; // safety cap when there's no footer to bound it
};

} // namespace recovery
