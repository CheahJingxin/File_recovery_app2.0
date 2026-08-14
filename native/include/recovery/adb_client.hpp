#pragma once
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace recovery {

// Thin wrapper around the `adb` command-line tool.
//
// Process/pipe handling uses the Windows API (CreateProcess + anonymous
// pipes) on Windows, matching the spec. A std::popen-based fallback is
// compiled in on non-Windows platforms purely so this module — and the
// rest of the engine that depends on it — can be built and unit-tested
// during development on Linux/macOS. Production builds targeting Windows
// use the CreateProcess path.
class AdbClient {
public:
    AdbClient();
    explicit AdbClient(std::string adb_path);

    // Resolves the adb executable path in this priority order:
    //   1. FILE_RECOVERY_ADB_PATH env var
    //   2. third_party/platform-tools/adb(.exe) next to the app
    //   3. "adb" on PATH
    static std::string resolve_adb_path();

    bool is_available() const;

    // Returns raw device ids/serials as reported by `adb devices`.
    std::vector<std::string> list_devices() const;

    // Runs `adb -s <id> shell <command>` and returns captured stdout.
    std::string shell(const std::string& device_id, const std::string& command) const;

    // Runs `adb -s <id> exec-out <command>` — like shell() but preserves
    // binary stdout unmangled, used for raw block dumps in RAW recovery.
    std::string exec_out(const std::string& device_id, const std::string& command) const;

    // Runs `adb -s <id> pull <remote> <local>`. Returns true on success.
    bool pull(const std::string& device_id, const std::string& remote_path,
              const std::string& local_path) const;

    // Convenience wrapper around `getprop <key>`.
    std::string get_prop(const std::string& device_id, const std::string& key) const;

    // Best-effort root check: tries `id` then `su -c id`, looks for uid=0.
    bool has_root_access(const std::string& device_id) const;

private:
    std::string adb_path_;

    // Runs an arbitrary adb subcommand (argv after "adb") and returns stdout.
    std::string run(const std::vector<std::string>& args) const;
};

} // namespace recovery
