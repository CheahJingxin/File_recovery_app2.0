#include "recovery/device_manager.hpp"
#include <cstdlib>
#include <sstream>

namespace recovery {

namespace {

uint64_t parse_df_free_bytes(const std::string& df_output) {
    // Expected line format from `df /sdcard`:
    // Filesystem  1K-blocks  Used  Available  Use%  Mounted on
    std::istringstream iss(df_output);
    std::string line;
    std::getline(iss, line); // header
    if (!std::getline(iss, line)) return 0;

    std::istringstream fields(line);
    std::string filesystem, blocks, used, available;
    fields >> filesystem >> blocks >> used >> available;
    if (available.empty()) return 0;
    try {
        return std::strtoull(available.c_str(), nullptr, 10) * 1024ULL;
    } catch (...) {
        return 0;
    }
}

uint64_t parse_df_total_bytes(const std::string& df_output) {
    std::istringstream iss(df_output);
    std::string line;
    std::getline(iss, line);
    if (!std::getline(iss, line)) return 0;
    std::istringstream fields(line);
    std::string filesystem, blocks;
    fields >> filesystem >> blocks;
    if (blocks.empty()) return 0;
    return std::strtoull(blocks.c_str(), nullptr, 10) * 1024ULL;
}

} // namespace

DeviceInfo DeviceManager::enrich(const std::string& device_id) const {
    DeviceInfo info;
    info.id = device_id;
    info.manufacturer = adb_.get_prop(device_id, "ro.product.manufacturer");
    info.model = adb_.get_prop(device_id, "ro.product.model");
    info.android_version = adb_.get_prop(device_id, "ro.build.version.release");
    info.name = info.manufacturer.empty() ? info.model : (info.manufacturer + " " + info.model);
    info.status = ConnectionStatus::Connected;
    info.is_rooted = adb_.has_root_access(device_id);
    info.is_mock = false;

    std::string df = adb_.shell(device_id, "df /sdcard");
    info.storage_free_bytes = parse_df_free_bytes(df);
    info.storage_total_bytes = parse_df_total_bytes(df);

    return info;
}

std::vector<DeviceInfo> DeviceManager::list_devices() const {
    std::vector<DeviceInfo> devices;
    for (const auto& id : usb_.poll_connected_ids()) {
        devices.push_back(enrich(id));
    }
    return devices;
}

} // namespace recovery
