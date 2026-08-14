#pragma once
#include <atomic>
#include <condition_variable>
#include <functional>
#include <mutex>
#include <queue>
#include <thread>
#include <vector>

namespace recovery {

// Small fixed-size worker pool. Not required by the current scan/recover
// flow (those use one detached thread each via RecoveryEngine), but kept
// available for future work that wants to parallelize, e.g. per-file
// metadata extraction or thumbnail generation across several files at once.
class ThreadManager {
public:
    explicit ThreadManager(size_t worker_count = 4);
    ~ThreadManager();

    void enqueue(std::function<void()> job);

private:
    void worker_loop();

    std::vector<std::thread> workers_;
    std::queue<std::function<void()>> jobs_;
    std::mutex mutex_;
    std::condition_variable cv_;
    std::atomic<bool> stop_{false};
};

} // namespace recovery
