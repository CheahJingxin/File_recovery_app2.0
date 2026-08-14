#pragma once
#include <atomic>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include "recovery/adb_client.hpp"
#include "recovery/device_manager.hpp"
#include "recovery/fs_scanner.hpp"
#include "recovery/types.hpp"

namespace recovery {

struct ScanHandle {
    std::string id;
};

// Public façade the pybind11 module exposes to Python. Owns scan state,
// runs scans on a background thread, and answers progress/results queries
// from the UI thread.
class RecoveryEngine {
public:
    using ProgressCallback = std::function<void(const ScanProgress&)>;
    using ItemCallback = std::function<void(const RecoverableItem&)>;
    using RecoveryProgressCallback = std::function<void(const RecoveryProgress&)>;

    RecoveryEngine();
    ~RecoveryEngine();

    std::vector<DeviceInfo> list_devices() const;

    ScanHandle start_scan(const std::string& device_id, ScanMode mode,
                           ProgressCallback on_progress = nullptr,
                           ItemCallback on_item = nullptr);

    void pause_scan(const std::string& scan_id);
    void resume_scan(const std::string& scan_id);
    void cancel_scan(const std::string& scan_id);

    std::vector<RecoverableItem> get_scan_items(const std::string& scan_id) const;
    ScanProgress get_scan_progress(const std::string& scan_id) const;

    RecoveryReport recover_items(const std::string& device_id,
                                  const std::vector<RecoverableItem>& items,
                                  const std::string& destination,
                                  RecoveryProgressCallback on_progress = nullptr);

    std::vector<uint8_t> get_preview_bytes(const std::string& device_id,
                                            const RecoverableItem& item,
                                            const std::string& temp_dir) const;

    std::vector<std::string> recent_logs() const;

private:
    struct ScanState {
        std::atomic<bool> cancelled{false};
        std::atomic<bool> paused{false};
        std::thread worker;
        mutable std::mutex items_mutex;
        std::vector<RecoverableItem> items;
        mutable std::mutex progress_mutex;
        ScanProgress progress;
    };

    AdbClient adb_;
    DeviceManager device_manager_;
    FsScanner scanner_;

    mutable std::mutex scans_mutex_;
    std::map<std::string, std::shared_ptr<ScanState>> scans_;

    std::string next_scan_id();
    std::atomic<uint64_t> scan_counter_{0};
};

} // namespace recovery
