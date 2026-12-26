/* Viewer mailbox: guest state stays on the game thread; all filesystem work
 * belongs to this independent, low priority worker. Each mailbox is bounded. */
#pragma once
#include "../netplay/replay_paths.h"
#include <chrono>
#include <condition_variable>
#include <cstring>
#include <mutex>
#include <thread>

namespace rv {
class ViewerIO {
public:
    ViewerIO(std::string command, std::string status)
        : command_path_(std::move(command)), status_path_(std::move(status)),
          worker_([this] { run(); }) {}
    ~ViewerIO() {
        { std::lock_guard<std::mutex> lock(mu_); stop_ = true; }
        wake_.notify_one();
        worker_.join();
    }
    ViewerIO(const ViewerIO&) = delete;
    ViewerIO& operator=(const ViewerIO&) = delete;

    // Never wait behind disk I/O (the worker releases mu_ before every syscall).
    bool command(std::string* out) {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock || command_.empty()) return false;
        out->swap(command_); command_.clear();
        return true;
    }
    void status(std::string value) {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock) return; // A newer status follows within 100 ms.
        status_.swap(value);
        wake_.notify_one();
    }
private:
    void run() {
#if defined(_WIN32)
        SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_BELOW_NORMAL);
#endif
        for (;;) {
            std::string status;
            bool poll;
            {
                std::unique_lock<std::mutex> lock(mu_);
                wake_.wait_for(lock, std::chrono::milliseconds(10), [this] { return stop_; });
                if (stop_) return;
                status.swap(status_);
                poll = command_.empty();
            }
            if (!status.empty() && !status_path_.empty()) {
                const std::string tmp = status_path_ + ".tmp";
                if (FILE* fp = replay_paths::open(tmp.c_str(), "wb")) {
                    const bool ok = fwrite(status.data(), 1, status.size(), fp) == status.size();
                    const bool closed = fclose(fp) == 0;
                    if (ok && closed) replay_paths::replace(tmp.c_str(), status_path_.c_str());
                }
            }
            if (poll && !command_path_.empty()) {
                if (FILE* fp = replay_paths::open(command_path_.c_str(), "rb")) {
                    char text[160] = {};
                    const size_t n = fread(text, 1, sizeof(text) - 1, fp);
                    const bool complete = feof(fp) != 0;
                    fclose(fp);
#if defined(_WIN32)
                    DeleteFileW(replay_paths::wide(command_path_.c_str()).c_str());
#else
                    remove(command_path_.c_str());
#endif
                    // Embedded NULs and overlong commands are always invalid.
                    std::string value = complete && n && !memchr(text, 0, n)
                                      ? std::string(text, n) : "invalid";
                    std::lock_guard<std::mutex> lock(mu_);
                    command_.swap(value);
                }
            }
        }
    }
    const std::string command_path_, status_path_;
    std::mutex mu_;
    std::condition_variable wake_;
    bool stop_ = false;
    std::string command_, status_;
    std::thread worker_;
};
} // namespace rv
