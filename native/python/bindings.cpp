// PYBIND11_MODULE(recovery_engine, ...)
//
// Exposes the C++ recovery engine to Python as `recovery_engine`.
// python/app/engine/native_engine.py wraps this module behind the same
// EngineBase interface that mock_engine.py implements, so MainWindow never
// has to know which one it's talking to.

#include <pybind11/functional.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "recovery/recovery_engine.hpp"
#include "recovery/types.hpp"

namespace py = pybind11;
using namespace recovery;

PYBIND11_MODULE(recovery_engine, m) {
    m.doc() = "Native C++ recovery engine for Phone File Recovery";

    py::enum_<ScanMode>(m, "ScanMode")
        .value("Quick", ScanMode::Quick)
        .value("Deep", ScanMode::Deep)
        .value("Raw", ScanMode::Raw);

    py::enum_<ItemCategory>(m, "ItemCategory")
        .value("Photo", ItemCategory::Photo)
        .value("File", ItemCategory::File);

    py::enum_<ConfidenceLevel>(m, "ConfidenceLevel")
        .value("Excellent", ConfidenceLevel::Excellent)
        .value("Good", ConfidenceLevel::Good)
        .value("Partial", ConfidenceLevel::Partial)
        .value("Corrupted", ConfidenceLevel::Corrupted);

    py::enum_<ConnectionStatus>(m, "ConnectionStatus")
        .value("Connected", ConnectionStatus::Connected)
        .value("Disconnected", ConnectionStatus::Disconnected)
        .value("Unauthorized", ConnectionStatus::Unauthorized)
        .value("Offline", ConnectionStatus::Offline);

    // "None" is reserved in Python — exposed as ErrorCode.None_.
    py::enum_<ErrorCode>(m, "ErrorCode")
        .value("None_", ErrorCode::None)
        .value("UsbDisconnected", ErrorCode::UsbDisconnected)
        .value("DeviceLocked", ErrorCode::DeviceLocked)
        .value("UsbDebuggingDisabled", ErrorCode::UsbDebuggingDisabled)
        .value("PermissionDenied", ErrorCode::PermissionDenied)
        .value("CorruptedStorage", ErrorCode::CorruptedStorage)
        .value("UnsupportedDevice", ErrorCode::UnsupportedDevice)
        .value("ScanInterrupted", ErrorCode::ScanInterrupted)
        .value("RecoveryFailed", ErrorCode::RecoveryFailed)
        .value("AdbNotFound", ErrorCode::AdbNotFound)
        .value("Unknown", ErrorCode::Unknown);

    py::class_<DeviceInfo>(m, "DeviceInfo")
        .def(py::init<>())
        .def_readwrite("id", &DeviceInfo::id)
        .def_readwrite("name", &DeviceInfo::name)
        .def_readwrite("manufacturer", &DeviceInfo::manufacturer)
        .def_readwrite("model", &DeviceInfo::model)
        .def_readwrite("android_version", &DeviceInfo::android_version)
        .def_readwrite("storage_total_bytes", &DeviceInfo::storage_total_bytes)
        .def_readwrite("storage_free_bytes", &DeviceInfo::storage_free_bytes)
        .def_readwrite("status", &DeviceInfo::status)
        .def_readwrite("is_rooted", &DeviceInfo::is_rooted)
        .def_readwrite("is_mock", &DeviceInfo::is_mock);

    py::class_<RecoverableItem>(m, "RecoverableItem")
        .def(py::init<>())
        .def_readwrite("id", &RecoverableItem::id)
        .def_readwrite("name", &RecoverableItem::name)
        .def_readwrite("extension", &RecoverableItem::extension)
        .def_readwrite("original_path", &RecoverableItem::original_path)
        .def_readwrite("file_type", &RecoverableItem::file_type)
        .def_readwrite("size_bytes", &RecoverableItem::size_bytes)
        .def_readwrite("deleted_at_epoch", &RecoverableItem::deleted_at_epoch)
        .def_readwrite("width", &RecoverableItem::width)
        .def_readwrite("height", &RecoverableItem::height)
        .def_readwrite("category", &RecoverableItem::category)
        .def_readwrite("confidence", &RecoverableItem::confidence)
        .def_readwrite("thumbnail_path", &RecoverableItem::thumbnail_path)
        .def_readwrite("is_carved", &RecoverableItem::is_carved)
        .def_readwrite("local_source_path", &RecoverableItem::local_source_path);

    py::class_<ScanProgress>(m, "ScanProgress")
        .def(py::init<>())
        .def_readwrite("percent", &ScanProgress::percent)
        .def_readwrite("current_operation", &ScanProgress::current_operation)
        .def_readwrite("items_found", &ScanProgress::items_found)
        .def_readwrite("speed_items_per_sec", &ScanProgress::speed_items_per_sec)
        .def_readwrite("elapsed_seconds", &ScanProgress::elapsed_seconds)
        .def_readwrite("eta_seconds", &ScanProgress::eta_seconds)
        .def_readwrite("paused", &ScanProgress::paused)
        .def_readwrite("cancelled", &ScanProgress::cancelled)
        .def_readwrite("completed", &ScanProgress::completed)
        .def_readwrite("message", &ScanProgress::message)
        .def_readwrite("error", &ScanProgress::error);

    py::class_<RecoveryProgress>(m, "RecoveryProgress")
        .def(py::init<>())
        .def_readwrite("percent", &RecoveryProgress::percent)
        .def_readwrite("current_file", &RecoveryProgress::current_file)
        .def_readwrite("success_count", &RecoveryProgress::success_count)
        .def_readwrite("failed_count", &RecoveryProgress::failed_count)
        .def_readwrite("completed", &RecoveryProgress::completed)
        .def_readwrite("error", &RecoveryProgress::error);

    py::class_<RecoveryReport>(m, "RecoveryReport")
        .def(py::init<>())
        .def_readwrite("success_count", &RecoveryReport::success_count)
        .def_readwrite("failed_count", &RecoveryReport::failed_count)
        .def_readwrite("recovered_paths", &RecoveryReport::recovered_paths)
        .def_readwrite("failed_items", &RecoveryReport::failed_items)
        .def_readwrite("report_path", &RecoveryReport::report_path);

    py::class_<ScanHandle>(m, "ScanHandle")
        .def(py::init<>())
        .def_readwrite("id", &ScanHandle::id);

    py::class_<RecoveryEngine>(m, "RecoveryEngine")
        .def(py::init<>())
        .def("list_devices", &RecoveryEngine::list_devices)
        .def("start_scan", &RecoveryEngine::start_scan,
             py::arg("device_id"), py::arg("mode"),
             py::arg("on_progress") = nullptr, py::arg("on_item") = nullptr)
        .def("pause_scan", &RecoveryEngine::pause_scan)
        .def("resume_scan", &RecoveryEngine::resume_scan)
        .def("cancel_scan", &RecoveryEngine::cancel_scan)
        .def("get_scan_items", &RecoveryEngine::get_scan_items)
        .def("get_scan_progress", &RecoveryEngine::get_scan_progress)
        .def("recover_items", &RecoveryEngine::recover_items,
             py::arg("device_id"), py::arg("items"), py::arg("destination"),
             py::arg("on_progress") = nullptr)
        .def("get_preview_bytes", [](const RecoveryEngine& self, const std::string& device_id,
                                      const RecoverableItem& item, const std::string& temp_dir) {
            auto bytes = self.get_preview_bytes(device_id, item, temp_dir);
            return py::bytes(reinterpret_cast<const char*>(bytes.data()), bytes.size());
        })
        .def("recent_logs", &RecoveryEngine::recent_logs);
}
