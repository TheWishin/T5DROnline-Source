/* One bounded replay checkpoint job. Frame APIs only try the mailbox lock
 * and swap ownership; preparation and reclamation happen on the worker. */
#pragma once
#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <condition_variable>
#include <cstdint>
#include <functional>
#include <mutex>
#include <thread>
#include <utility>

namespace rv {
template<class Raw, class Packed = Raw> class CheckpointWorker {
public:
    using Pack = std::function<Packed(Raw&)>;
    using Init = std::function<void()>;
    using Prepare = std::function<Raw()>;
    explicit CheckpointWorker(Pack pack, Init init = {}, Prepare prepare = {})
        : pack_(std::move(pack)), init_(std::move(init)), prepare_(std::move(prepare)),
          preparing_(bool(prepare_)), thread_([this] { run(); }) {}
    CheckpointWorker(const CheckpointWorker&) = delete;
    CheckpointWorker& operator=(const CheckpointWorker&) = delete;
    ~CheckpointWorker()
    {
        stop_requested_.store(true, std::memory_order_release);
        wake_.notify_one();
        if (thread_.joinable()) thread_.join();
    }
    bool busy() const
    {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        return !lock.owns_lock() || preparing_ || slot_ != Slot::idle ||
               retiring_ || retired_count_ || spare_cleanup_ || cleaning_spare_;
    }
    bool cancelled() const noexcept
    {
        return stop_requested_.load(std::memory_order_acquire) ||
               generation_.load(std::memory_order_acquire) != packing_generation_.load(std::memory_order_relaxed);
    }
    /* Nonempty outputs swap their previous allocation into the mailbox for
     * worker reclamation; no payload is destroyed on this calling thread. */
    bool take_buffer(Raw* out)
    {
        if (!out) return false;
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock.owns_lock() || stopped() || !spare_ready_) return false;
        using std::swap; swap(*out, spare_);
        spare_ready_ = false; spare_cleanup_ = !vacant(spare_, 0);
        wake_.notify_one();
        return true;
    }
    bool request_buffer()
    {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock.owns_lock() || stopped() || preparing_ || slot_ != Slot::idle ||
            retiring_ || retired_count_ || spare_ready_ || !prepare_) return false;
        preparing_ = true; wake_.notify_one();
        return true;
    }
    bool submit(uint32_t frame, Raw&& raw)
    {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock.owns_lock() || stopped() || preparing_ || slot_ != Slot::idle ||
            retiring_ || retired_count_ || spare_cleanup_ || cleaning_spare_) return false;
        using std::swap; swap(job_.raw, raw);
        job_.frame = frame; job_.generation = generation_.load(std::memory_order_acquire);
        slot_ = Slot::pending; wake_.notify_one();
        return true;
    }
    /* False leaves the caller's state unchanged, including on contention. */
    bool retire(Packed&& state)
    {
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock.owns_lock() || stopped() || retiring_ || retired_count_ == retired_.size()) return false;
        using std::swap; swap(retired_[retired_count_++], state);
        wake_.notify_one();
        return true;
    }
    bool collect(uint32_t* frame, Packed* packed, Raw* recycle = nullptr)
    {
        if (!frame || !packed) return false;
        std::unique_lock<std::mutex> lock(mu_, std::try_to_lock);
        if (!lock.owns_lock() || stopped() || slot_ != Slot::complete) return false;
        const uint64_t generation = generation_.load(std::memory_order_acquire);
        if (job_.generation != generation) return false;
        using std::swap; swap(*packed, job_.packed);
        if (recycle) swap(*recycle, job_.raw);
        // Atomic clear may race this transfer: undo it before exposing an
        // obsolete generation. Successful collection linearizes at this check.
        if (generation_.load(std::memory_order_acquire) != generation) {
            if (recycle) swap(*recycle, job_.raw);
            swap(*packed, job_.packed); wake_.notify_one();
            return false;
        }
        *frame = job_.frame;
        slot_ = vacant(job_.raw, 0) && vacant(job_.packed, 0) ? Slot::idle : Slot::cleanup;
        wake_.notify_one();
        return true;
    }
    void clear() noexcept
    {
        generation_.fetch_add(1, std::memory_order_acq_rel);
        wake_.notify_one();
    }
private:
    enum class Slot { idle, pending, working, complete, cleanup };
    enum class Action { none, stop, retire, spare_cleanup, prepare, cleanup, pack, discard };
    struct Job { uint32_t frame = 0; uint64_t generation = 0; Raw raw{}; Packed packed{}; };
    // Empty vectors with nonzero capacity still own storage. Unknown payload
    // types conservatively get worker cleanup rather than frame destruction.
    template<class T> static auto vacant(const T& value, int) -> decltype(value.capacity(), bool())
    { return value.capacity() == 0; }
    template<class T> static auto vacant(const T& value, long) -> decltype(bool(value), bool())
    { return !bool(value); }
    template<class T> static bool vacant(const T&, ...) { return false; }
    bool stopped() const noexcept { return stop_requested_.load(std::memory_order_acquire); }
    bool ready() const
    {
        return stopped() || retired_count_ || spare_cleanup_ || preparing_ ||
               slot_ == Slot::pending || slot_ == Slot::cleanup ||
               (slot_ == Slot::complete && job_.generation != generation_.load(std::memory_order_acquire));
    }
    void discard()
    {
        Raw recycled{}; Packed garbage{};
        using std::swap;
        // Slot::working prevents every frame API from touching this payload.
        swap(recycled, job_.raw); swap(garbage, job_.packed);
        {
            std::lock_guard<std::mutex> lock(mu_);
            if (!stopped() && !spare_ready_ && !spare_cleanup_ && !cleaning_spare_ && !preparing_) {
                swap(spare_, recycled); spare_ready_ = true;
            }
        }
        recycled = Raw{}; garbage = Packed{};
        { std::lock_guard<std::mutex> lock(mu_); slot_ = Slot::idle; }
    }
    void run()
    {
        try { if (init_) init_(); } catch (...) {}
        for (;;) {
            Raw garbage_raw{}, garbage_spare{};
            Packed garbage_packed{};
            std::array<Packed, 9> garbage{};
            Action action = Action::none;
            {
                std::unique_lock<std::mutex> lock(mu_);
                // clear() takes no lock. A timed wait closes its notification
                // race so an obsolete completed job cannot remain stranded.
                wake_.wait_for(lock, std::chrono::milliseconds(10), [this] { return ready(); });
                using std::swap;
                if (stopped()) {
                    swap(garbage_raw, job_.raw); swap(garbage_packed, job_.packed);
                    swap(garbage_spare, spare_);
                    for (size_t i = 0; i < retired_.size(); ++i) swap(garbage[i], retired_[i]);
                    action = Action::stop;
                } else if (retired_count_) {
                    for (size_t i = 0; i < retired_count_; ++i) swap(garbage[i], retired_[i]);
                    retired_count_ = 0; retiring_ = true; action = Action::retire;
                } else if (spare_cleanup_) {
                    swap(garbage_spare, spare_);
                    spare_cleanup_ = false; cleaning_spare_ = true; action = Action::spare_cleanup;
                } else if (preparing_) action = Action::prepare;
                else if (slot_ == Slot::cleanup) {
                    swap(garbage_raw, job_.raw); swap(garbage_packed, job_.packed);
                    slot_ = Slot::working; action = Action::cleanup;
                } else if (slot_ == Slot::pending) {
                    slot_ = Slot::working;
                    packing_generation_.store(job_.generation, std::memory_order_relaxed);
                    action = job_.generation == generation_.load(std::memory_order_acquire) ? Action::pack : Action::discard;
                } else if (slot_ == Slot::complete && job_.generation != generation_.load(std::memory_order_acquire)) {
                    slot_ = Slot::working; action = Action::discard;
                }
            }
            if (action == Action::stop) return; // Locals release payloads on this worker.
            if (action == Action::retire) {
                for (Packed& state : garbage) state = Packed{};
                std::lock_guard<std::mutex> lock(mu_); retiring_ = false;
            } else if (action == Action::spare_cleanup) {
                garbage_spare = Raw{};
                std::lock_guard<std::mutex> lock(mu_); cleaning_spare_ = false;
            } else if (action == Action::cleanup) {
                garbage_raw = Raw{}; garbage_packed = Packed{};
                std::lock_guard<std::mutex> lock(mu_); slot_ = Slot::idle;
            } else if (action == Action::prepare) {
                Raw prepared{}; bool ok = false;
                try { prepared = prepare_(); ok = true; } catch (...) {}
                {
                    std::lock_guard<std::mutex> lock(mu_);
                    if (ok && !stopped() && !spare_ready_ && !spare_cleanup_) {
                        using std::swap; swap(spare_, prepared); spare_ready_ = true;
                    }
                    preparing_ = false;
                }
            } else if (action == Action::pack) {
                try { job_.packed = pack_(job_.raw); } catch (...) { job_.packed = Packed{}; }
                {
                    std::lock_guard<std::mutex> lock(mu_);
                    if (!stopped() && job_.generation == generation_.load(std::memory_order_acquire)) {
                        slot_ = Slot::complete;
                        continue;
                    }
                }
                discard();
            } else if (action == Action::discard) discard();
        }
    }
    Pack pack_;
    Init init_;
    Prepare prepare_;
    mutable std::mutex mu_;
    std::condition_variable wake_;
    std::atomic<uint64_t> generation_{0}, packing_generation_{0};
    std::atomic<bool> stop_requested_{false};
    bool preparing_ = false, spare_ready_ = false, spare_cleanup_ = false;
    bool cleaning_spare_ = false, retiring_ = false;
    Slot slot_ = Slot::idle;
    Job job_{};
    Raw spare_{};
    std::array<Packed, 9> retired_{};
    size_t retired_count_ = 0;
    std::thread thread_;
};
} // namespace rv
