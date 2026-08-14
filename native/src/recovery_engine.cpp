#include "recovery/recovery_engine.hpp"
#include "recovery/logger.hpp"

#include <chrono>
#include <filesystem>
#include <fstream>
#include <sstream>

namespace fs = std::filesystem;

namespace recovery {

RecoveryEngine::RecoveryEngine()
    : adb_(), device_manager_(adb_), scanner_(adb_) {
    Logger::instance().log("RecoveryEngine initialized");
}

RecoveryEngine::~RecoveryEngine() {
    std::lock_guard<std::mutex> lock(scans_mutex_);
    for (auto& [id, state] : scans_) {
        state->cancelled = true;
        if (state->worker.joinable()) state->worker.join();
    }
}

std::string RecoveryEngine::next_scan_id() {
    uint64_t n = ++scan_counter_;
    return "scan_" + std::to_string(n);
}

std::vector<DeviceInfo> RecoveryEngine::list_devices() const {
    return device_manager_.list_devices();
}

ScanHandle RecoveryEngine::start_scan(const std::string& device_id, ScanMode mode,
                                       ProgressCallback on_progress, ItemCallback on_item) {
    std::string scan_id = next_scan_id();
    auto state = std::make_shared<ScanState>();

    {
        std::lock_guard<std::mutex> lock(scans_mutex_);
        scans_[scan_id] = state;
    }

    Logger::instance().log("Starting scan " + scan_id + " on device " + device_id);

    state->worker = std::thread([this, device_id, mode, scan_id, state, on_progress, on_item] {
        auto wrapped_progress = [state, on_progress](const ScanProgress& p) {
            {
                std::lock_guard<std::mutex> lock(state->progress_mutex);
                state->progress = p;
            }
            if (on_progress) on_progress(p);
        };
        auto wrapped_item = [state, on_item](const RecoverableItem& item) {
            {
                std::lock_guard<std::mutex> lock(state->items_mutex);
                state->items.push_back(item);
            }
            if (on_item) on_item(item);
        };

        auto items = scanner_.scan(device_id, mode, scan_id, state->cancelled, state->paused,
                                    wrapped_progress, wrapped_item);

        std::lock_guard<std::mutex> lock(state->items_mutex);
        if (state->items.empty()) {
            state->items = items;
        }
    });

    return ScanHandle{scan_id};
}

void RecoveryEngine::pause_scan(const std::string& scan_id) {
    std::lock_guard<std::mutex> lock(scans_mutex_);
    auto it = scans_.find(scan_id);
    if (it != scans_.end()) it->second->paused = true;
}

void RecoveryEngine::resume_scan(const std::string& scan_id) {
    std::lock_guard<std::mutex> lock(scans_mutex_);
    auto it = scans_.find(scan_id);
    if (it != scans_.end()) it->second->paused = false;
}

void RecoveryEngine::cancel_scan(const std::string& scan_id) {
    std::lock_guard<std::mutex> lock(scans_mutex_);
    auto it = scans_.find(scan_id);
    if (it != scans_.end()) it->second->cancelled = true;
}

std::vector<RecoverableItem> RecoveryEngine::get_scan_items(const std::string& scan_id) const {
    std::shared_ptr<ScanState> state;
    {
        std::lock_guard<std::mutex> lock(scans_mutex_);
        auto it = scans_.find(scan_id);
        if (it == scans_.end()) return {};
        state = it->second;
    }
    std::lock_guard<std::mutex> lock(state->items_mutex);
    return state->items;
}

ScanProgress RecoveryEngine::get_scan_progress(const std::string& scan_id) const {
    std::shared_ptr<ScanState> state;
    {
        std::lock_guard<std::mutex> lock(scans_mutex_);
        auto it = scans_.find(scan_id);
        if (it == scans_.end()) return {};
        state = it->second;
    }
    std::lock_guard<std::mutex> lock(state->progress_mutex);
    return state->progress;
}

RecoveryReport RecoveryEngine::recover_items(const std::string& device_id,
                                              const std::vector<RecoverableItem>& items,
                                              const std::string& destination,
                                              RecoveryProgressCallback on_progress) {
    RecoveryReport report;
    fs::create_directories(destination);

    int index = 0;
    for (const auto& item : items) {
        bool ok = false;
        fs::path dest_path = fs::path(destination) / item.name;

        if (item.is_carved && !item.local_source_path.empty() && fs::exists(item.local_source_path)) {
            std::error_code ec;
            fs::copy_file(item.local_source_path, dest_path, fs::copy_options::overwrite_existing, ec);
            ok = !ec;
        } else if (!item.original_path.empty()) {
            ok = adb_.pull(device_id, item.original_path, dest_path.string());
        }

        if (ok) {
            report.success_count++;
            report.recovered_paths.push_back(dest_path.string());
        } else {
            report.failed_count++;
            report.failed_items.push_back(item.name);
        }

        if (on_progress) {
            RecoveryProgress progress;
            progress.percent = items.empty() ? 100.0 : 100.0 * (++index) / static_cast<double>(items.size());
            progress.current_file = item.name;
            progress.success_count = report.success_count;
            progress.failed_count = report.failed_count;
            progress.completed = (index == static_cast<int>(items.size()));
            on_progress(progress);
        }
    }

    // Write recovery_report.txt alongside recovered files.
    fs::path report_path = fs::path(destination) / "recovery_report.txt";
    std::ofstream ofs(report_path);
    if (ofs) {
        ofs << "Phone File Recovery - Recovery Report\n";
        ofs << "Recovered: " << report.success_count << "\n";
        ofs << "Failed: " << report.failed_count << "\n\n";
        for (const auto& p : report.recovered_paths) ofs << "OK    " << p << "\n";
        for (const auto& f : report.failed_items) ofs << "FAIL  " << f << "\n";
    }
    report.report_path = report_path.string();

    Logger::instance().log("Recovery complete: " + std::to_string(report.success_count) +
                            " ok, " + std::to_string(report.failed_count) + " failed");

    return report;
}

std::vector<uint8_t> RecoveryEngine::get_preview_bytes(const std::string& device_id,
                                                         const RecoverableItem& item,
                                                         const std::string& temp_dir) const {
    if (item.is_carved && !item.local_source_path.empty()) {
        std::ifstream ifs(item.local_source_path, std::ios::binary);
        if (!ifs) return {};
        return std::vector<uint8_t>((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    }

    fs::create_directories(temp_dir);
    fs::path local_path = fs::path(temp_dir) / item.name;
    if (!adb_.pull(device_id, item.original_path, local_path.string())) {
        return {};
    }

    std::ifstream ifs(local_path, std::ios::binary);
    if (!ifs) return {};
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
}

std::vector<std::string> RecoveryEngine::recent_logs() const {
    return Logger::instance().recent();
}

} // namespace recovery
