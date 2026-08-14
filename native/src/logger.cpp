#include "recovery/logger.hpp"
#include <chrono>
#include <ctime>
#include <iomanip>
#include <sstream>

namespace recovery {

Logger& Logger::instance() {
    static Logger inst;
    return inst;
}

void Logger::log(const std::string& line) {
    std::lock_guard<std::mutex> lock(mutex_);

    auto now = std::chrono::system_clock::now();
    std::time_t t = std::chrono::system_clock::to_time_t(now);
    std::tm tm_buf{};
#if defined(_WIN32)
    localtime_s(&tm_buf, &t);
#else
    localtime_r(&t, &tm_buf);
#endif
    std::ostringstream oss;
    oss << std::put_time(&tm_buf, "%H:%M:%S") << "  " << line;

    lines_.push_back(oss.str());
    if (lines_.size() > kCapacity) {
        lines_.pop_front();
    }
}

std::vector<std::string> Logger::recent(size_t max_lines) const {
    std::lock_guard<std::mutex> lock(mutex_);
    std::vector<std::string> out;
    size_t start = lines_.size() > max_lines ? lines_.size() - max_lines : 0;
    for (size_t i = start; i < lines_.size(); ++i) {
        out.push_back(lines_[i]);
    }
    return out;
}

} // namespace recovery
