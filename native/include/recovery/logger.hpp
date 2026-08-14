#pragma once
#include <deque>
#include <mutex>
#include <string>
#include <vector>

namespace recovery {

// Simple thread-safe ring-buffer logger, ~500 lines retained.
class Logger {
public:
    static Logger& instance();

    void log(const std::string& line);
    std::vector<std::string> recent(size_t max_lines = 500) const;

private:
    Logger() = default;
    mutable std::mutex mutex_;
    std::deque<std::string> lines_;
    static constexpr size_t kCapacity = 500;
};

} // namespace recovery
