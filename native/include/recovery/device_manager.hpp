#pragma once
#include <vector>
#include "recovery/adb_client.hpp"
#include "recovery/types.hpp"
#include "recovery/usb_manager.hpp"

namespace recovery {

// Turns raw connected device ids into fully-populated DeviceInfo structs
// (manufacturer/model/Android version/storage/root status).
class DeviceManager {
public:
    explicit DeviceManager(const AdbClient& adb) : adb_(adb), usb_(adb) {}

    std::vector<DeviceInfo> list_devices() const;

private:
    DeviceInfo enrich(const std::string& device_id) const;

    const AdbClient& adb_;
    UsbManager usb_;
};

} // namespace recovery
