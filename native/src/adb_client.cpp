#include "recovery/adb_client.hpp"
#include "recovery/logger.hpp"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <sstream>

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <array>
#include <memory>
#endif

namespace recovery {

namespace {

std::string join_args(const std::vector<std::string>& args) {
    std::ostringstream oss;
    for (size_t i = 0; i < args.size(); ++i) {
        if (i) oss << ' ';
        // Naive quoting — sufficient for the fixed set of args this client builds.
        bool needs_quotes = args[i].find(' ') != std::string::npos;
        if (needs_quotes) oss << '"' << args[i] << '"';
        else oss << args[i];
    }
    return oss.str();
}

#if defined(_WIN32)
// Runs `command` hidden, capturing stdout via an anonymous pipe.
std::string run_hidden_process(const std::string& command) {
    SECURITY_ATTRIBUTES sa{sizeof(SECURITY_ATTRIBUTES), nullptr, TRUE};
    HANDLE read_pipe = nullptr, write_pipe = nullptr;
    if (!CreatePipe(&read_pipe, &write_pipe, &sa, 0)) return {};
    SetHandleInformation(read_pipe, HANDLE_FLAG_INHERIT, 0);

    STARTUPINFOA si{};
    si.cb = sizeof(si);
    si.dwFlags |= STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    si.hStdOutput = write_pipe;
    si.hStdError = write_pipe;

    PROCESS_INFORMATION pi{};
    std::string mutable_cmd = command; // CreateProcess needs a mutable buffer
    BOOL ok = CreateProcessA(nullptr, mutable_cmd.data(), nullptr, nullptr, TRUE,
                              CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi);
    CloseHandle(write_pipe);

    std::string output;
    if (ok) {
        char buf[4096];
        DWORD read = 0;
        while (ReadFile(read_pipe, buf, sizeof(buf), &read, nullptr) && read > 0) {
            output.append(buf, read);
        }
        WaitForSingleObject(pi.hProcess, 30000);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
    }
    CloseHandle(read_pipe);
    return output;
}
#else
// Development-only fallback so this module builds/tests on non-Windows hosts.
std::string run_hidden_process(const std::string& command) {
    std::array<char, 4096> buffer{};
    std::string output;
    std::string full_cmd = command + " 2>&1";
    std::unique_ptr<FILE, decltype(&pclose)> pipe(popen(full_cmd.c_str(), "r"), pclose);
    if (!pipe) return {};
    size_t n;
    while ((n = fread(buffer.data(), 1, buffer.size(), pipe.get())) > 0) {
        output.append(buffer.data(), n);
    }
    return output;
}
#endif

bool file_exists(const std::string& path) {
    if (FILE* f = std::fopen(path.c_str(), "rb")) {
        std::fclose(f);
        return true;
    }
    return false;
}

} // namespace

AdbClient::AdbClient() : adb_path_(resolve_adb_path()) {}
AdbClient::AdbClient(std::string adb_path) : adb_path_(std::move(adb_path)) {}

std::string AdbClient::resolve_adb_path() {
    if (const char* env = std::getenv("FILE_RECOVERY_ADB_PATH")) {
        if (env[0] != '\0') return env;
    }

#if defined(_WIN32)
    const std::string bundled = "third_party/platform-tools/adb.exe";
#else
    const std::string bundled = "third_party/platform-tools/adb";
#endif
    if (file_exists(bundled)) return bundled;

    return "adb"; // rely on PATH
}

bool AdbClient::is_available() const {
    std::string out = run({"version"});
    return out.find("Android Debug Bridge") != std::string::npos;
}

std::string AdbClient::run(const std::vector<std::string>& args) const {
    std::vector<std::string> full{adb_path_};
    full.insert(full.end(), args.begin(), args.end());
    std::string cmd = join_args(full);
    Logger::instance().log("adb: " + cmd);
    return run_hidden_process(cmd);
}

std::vector<std::string> AdbClient::list_devices() const {
    std::vector<std::string> ids;
    std::string out = run({"devices"});
    std::istringstream iss(out);
    std::string line;
    while (std::getline(iss, line)) {
        if (line.find("List of devices") != std::string::npos) continue;
        auto tab = line.find('\t');
        if (tab == std::string::npos) continue;
        std::string id = line.substr(0, tab);
        std::string state = line.substr(tab + 1);
        // trim trailing \r
        while (!state.empty() && (state.back() == '\r' || state.back() == '\n')) state.pop_back();
        if (!id.empty() && (state == "device" || state == "unauthorized" || state == "offline")) {
            ids.push_back(id);
        }
    }
    return ids;
}

std::string AdbClient::shell(const std::string& device_id, const std::string& command) const {
    return run({"-s", device_id, "shell", command});
}

std::string AdbClient::exec_out(const std::string& device_id, const std::string& command) const {
    return run({"-s", device_id, "exec-out", command});
}

bool AdbClient::pull(const std::string& device_id, const std::string& remote_path,
                      const std::string& local_path) const {
    std::string out = run({"-s", device_id, "pull", remote_path, local_path});
    return out.find("error") == std::string::npos && file_exists(local_path);
}

std::string AdbClient::get_prop(const std::string& device_id, const std::string& key) const {
    std::string out = shell(device_id, "getprop " + key);
    while (!out.empty() && (out.back() == '\n' || out.back() == '\r')) out.pop_back();
    return out;
}

bool AdbClient::has_root_access(const std::string& device_id) const {
    std::string out = shell(device_id, "id");
    if (out.find("uid=0") != std::string::npos) return true;

    out = shell(device_id, "su -c id");
    return out.find("uid=0") != std::string::npos;
}

} // namespace recovery
