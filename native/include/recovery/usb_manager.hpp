#pragma once
#include <string>
#include <vector>
#include "recovery/adb_client.hpp"

namespace recovery {

// Polls for currently-connected device ids via ADB. Enrichment into full
// DeviceInfo structs happens in DeviceManager.
class UsbManager {
public:
    explicit UsbManager(const AdbClient& adb) : adb_(adb) {}

    std::vector<std::string> poll_connected_ids() const {
        return adb_.list_devices();
    }

private:
    const AdbClient& adb_;
};

} // namespace recovery
