#pragma once
#include <atomic>
#include <functional>
#include <string>
#include <vector>
#include "recovery/adb_client.hpp"
#include "recovery/types.hpp"

namespace recovery {

class FsScanner {
public:
    using ProgressCallback = std::function<void(const ScanProgress&)>;
    using ItemCallback = std::function<void(const RecoverableItem&)>;

    explicit FsScanner(const AdbClient& adb) : adb_(adb) {}

    // Quick-scan search paths (trash / media folders likely to hold
    // recoverable items without root).
    static const std::vector<std::string>& quick_scan_paths();

    // Deep-scan adds broader shared-storage enumeration on top of the
    // quick-scan paths.
    static const std::vector<std::string>& deep_scan_extra_paths();

    // Runs the scan for the given mode, invoking on_progress/on_item as it
    // goes, honoring `cancelled`/`paused` flags set by the caller (typically
    // RecoveryEngine reacting to pause_scan/cancel_scan). Returns the final
    // list of found items.
    std::vector<RecoverableItem> scan(const std::string& device_id, ScanMode mode,
                                       const std::string& scan_id,
                                       std::atomic<bool>& cancelled,
                                       std::atomic<bool>& paused,
                                       const ProgressCallback& on_progress,
                                       const ItemCallback& on_item) const;

private:
    std::vector<RecoverableItem> scan_paths(const std::vector<std::string>& paths,
                                             const std::string& device_id,
                                             std::atomic<bool>& cancelled,
                                             std::atomic<bool>& paused,
                                             const ProgressCallback& on_progress,
                                             const ItemCallback& on_item) const;

    std::vector<RecoverableItem> scan_raw(const std::string& device_id, ScanMode mode,
                                           const std::string& scan_id,
                                           const ProgressCallback& on_progress,
                                           const ItemCallback& on_item) const;

    RecoverableItem make_item_from_path(const std::string& path, int index) const;

    const AdbClient& adb_;
};

} // namespace recovery
