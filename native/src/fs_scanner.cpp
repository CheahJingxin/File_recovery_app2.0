#include "recovery/fs_scanner.hpp"
#include "recovery/logger.hpp"
#include "recovery/metadata_extractor.hpp"
#include "recovery/recovery_algorithm.hpp"

#include <chrono>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <thread>

namespace fs = std::filesystem;

namespace recovery {

namespace {
constexpr size_t kQuickFileCap = 5000;
constexpr size_t kDeepFileCap = 5000;
constexpr size_t kBlockSize = 4096;
constexpr size_t kRawBlockCount = 2048;   // spec: RAW recovery ~2048 blocks
constexpr size_t kDeepCarveBlockCount = 512; // spec: Deep-mode carve ~512 blocks
}

const std::vector<std::string>& FsScanner::quick_scan_paths() {
    static const std::vector<std::string> paths = {
        "/sdcard/DCIM",
        "/sdcard/Pictures",
        "/sdcard/Download",
        "/sdcard/.Trash",
        "/sdcard/.trashed",
        "/sdcard/Android/media/com.google.android.apps.photos/files/trash",
        "/storage/emulated/0/DCIM",
        "/storage/emulated/0/Pictures",
        "/storage/emulated/0/Download",
    };
    return paths;
}

const std::vector<std::string>& FsScanner::deep_scan_extra_paths() {
    static const std::vector<std::string> paths = {
        "/sdcard",
        "/storage/emulated/0",
    };
    return paths;
}

RecoverableItem FsScanner::make_item_from_path(const std::string& path, int index) const {
    RecoverableItem item;
    item.id = "item_" + std::to_string(index) + "_" + std::to_string(std::hash<std::string>{}(path) % 100000);
    auto slash = path.find_last_of('/');
    item.name = slash == std::string::npos ? path : path.substr(slash + 1);
    item.extension = MetadataExtractor::extension_of(path);
    item.original_path = path;
    item.file_type = MetadataExtractor::friendly_type(item.extension);
    item.category = MetadataExtractor::category_of(item.extension);
    item.confidence = MetadataExtractor::confidence_of(path);
    item.is_carved = false;
    item.size_bytes = 0;        // a follow-up `stat` call could fill this in
    item.deleted_at_epoch = 0;  // unknown without extra metadata round-trips
    return item;
}

std::vector<RecoverableItem> FsScanner::scan_paths(
    const std::vector<std::string>& paths, const std::string& device_id,
    std::atomic<bool>& cancelled, std::atomic<bool>& paused,
    const ProgressCallback& on_progress, const ItemCallback& on_item) const {

    std::vector<RecoverableItem> items;
    auto start = std::chrono::steady_clock::now();
    size_t cap = kQuickFileCap;

    for (size_t p = 0; p < paths.size(); ++p) {
        if (cancelled) break;
        while (paused && !cancelled) {
            std::this_thread::sleep_for(std::chrono::milliseconds(200));
        }
        if (cancelled) break;

        const std::string& path = paths[p];
        std::string find_cmd = "find \"" + path + "\" -type f 2>/dev/null";
        std::string out = adb_.shell(device_id, find_cmd);

        std::istringstream iss(out);
        std::string line;
        while (std::getline(iss, line) && items.size() < cap) {
            if (cancelled) break;
            while (!line.empty() && (line.back() == '\r' || line.back() == '\n')) line.pop_back();
            if (line.empty()) continue;

            RecoverableItem item = make_item_from_path(line, static_cast<int>(items.size()));
            items.push_back(item);
            if (on_item) on_item(item);

            if (on_progress) {
                double elapsed = std::chrono::duration<double>(
                    std::chrono::steady_clock::now() - start).count();
                ScanProgress progress;
                progress.percent = std::min(99.0, 100.0 * static_cast<double>(p + 1) / paths.size());
                progress.current_operation = "Scanning " + path;
                progress.items_found = static_cast<int>(items.size());
                progress.elapsed_seconds = elapsed;
                progress.speed_items_per_sec = elapsed > 0 ? items.size() / elapsed : 0.0;
                on_progress(progress);
            }
        }
    }

    return items;
}

std::vector<RecoverableItem> FsScanner::scan_raw(const std::string& device_id, ScanMode mode,
                                                  const std::string& scan_id,
                                                  const ProgressCallback& on_progress,
                                                  const ItemCallback& on_item) const {
    std::vector<RecoverableItem> items;

    if (!adb_.has_root_access(device_id)) {
        Logger::instance().log("RAW scan requested but device is not rooted — skipping block carve");
        ScanProgress progress;
        progress.percent = 100.0;
        progress.completed = true;
        progress.error = ErrorCode::PermissionDenied;
        progress.message = "Device is not rooted; RAW recovery needs root access to read raw storage blocks.";
        if (on_progress) on_progress(progress);
        return items;
    }

    size_t block_count = (mode == ScanMode::Raw) ? kRawBlockCount : kDeepCarveBlockCount;
    std::string dump_cmd = "dd if=/dev/block/by-name/userdata bs=" + std::to_string(kBlockSize) +
                            " count=" + std::to_string(block_count) + " 2>/dev/null";

    if (on_progress) {
        ScanProgress progress;
        progress.percent = 10.0;
        progress.current_operation = "Dumping raw storage blocks (requires root)";
        on_progress(progress);
    }

    std::string raw = adb_.exec_out(device_id, dump_cmd);
    std::vector<uint8_t> buffer(raw.begin(), raw.end());

    if (on_progress) {
        ScanProgress progress;
        progress.percent = 50.0;
        progress.current_operation = "Carving known file signatures";
        on_progress(progress);
    }

    auto chunks = RecoveryAlgorithm::carve(buffer);

    fs::path cache_dir = fs::path("data") / "carve_cache" / scan_id;
    std::error_code ec;
    fs::create_directories(cache_dir, ec);

    int index = 0;
    for (const auto& chunk : chunks) {
        std::string filename = "carved_" + std::to_string(chunk.offset) + "." + chunk.extension;
        fs::path out_path = cache_dir / filename;

        std::ofstream ofs(out_path, std::ios::binary);
        if (ofs) {
            ofs.write(reinterpret_cast<const char*>(buffer.data() + chunk.offset),
                       static_cast<std::streamsize>(chunk.length));
        }

        RecoverableItem item;
        item.id = "carved_" + std::to_string(index++);
        item.name = filename;
        item.extension = chunk.extension;
        item.original_path = "(carved from raw storage block)";
        item.file_type = chunk.file_type;
        item.size_bytes = chunk.length;
        item.category = MetadataExtractor::category_of(chunk.extension);
        item.confidence = ConfidenceLevel::Partial;
        item.is_carved = true;
        item.local_source_path = out_path.string();

        items.push_back(item);
        if (on_item) on_item(item);
    }

    if (on_progress) {
        ScanProgress progress;
        progress.percent = 100.0;
        progress.completed = true;
        progress.items_found = static_cast<int>(items.size());
        progress.current_operation = "Carve complete";
        on_progress(progress);
    }

    return items;
}

std::vector<RecoverableItem> FsScanner::scan(const std::string& device_id, ScanMode mode,
                                              const std::string& scan_id,
                                              std::atomic<bool>& cancelled,
                                              std::atomic<bool>& paused,
                                              const ProgressCallback& on_progress,
                                              const ItemCallback& on_item) const {
    if (mode == ScanMode::Raw) {
        return scan_raw(device_id, mode, scan_id, on_progress, on_item);
    }

    std::vector<std::string> paths = quick_scan_paths();
    if (mode == ScanMode::Deep) {
        const auto& extra = deep_scan_extra_paths();
        paths.insert(paths.end(), extra.begin(), extra.end());
    }

    auto items = scan_paths(paths, device_id, cancelled, paused, on_progress, on_item);

    if (on_progress) {
        ScanProgress progress;
        progress.percent = 100.0;
        progress.completed = cancelled ? false : true;
        progress.cancelled = cancelled;
        progress.items_found = static_cast<int>(items.size());
        on_progress(progress);
    }

    return items;
}

} // namespace recovery
