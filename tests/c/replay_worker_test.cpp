#include "../../src/replay/viewer_worker.h"
#include "../../src/replay/viewer.h"
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <mutex>
#include <new>
#include <stdexcept>
#include <thread>
#include <vector>

/* Count only allocations on the simulated game thread during a mailbox call;
 * payload creation and allocations by the compressor stay outside this scope. */
static thread_local bool track_mailbox_allocations = false;
static thread_local size_t mailbox_allocations = 0, mailbox_frees = 0;
void* operator new(std::size_t size) {
    void* value = std::malloc(size ? size : 1);
    if (!value) throw std::bad_alloc();
    if (track_mailbox_allocations) ++mailbox_allocations;
    return value;
}
void operator delete(void* value) noexcept {
    if (value && track_mailbox_allocations) ++mailbox_frees;
    std::free(value);
}
void operator delete(void* value, std::size_t) noexcept { ::operator delete(value); }
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete[](void* value) noexcept { ::operator delete(value); }
void operator delete[](void* value, std::size_t) noexcept { ::operator delete(value); }
struct MailboxAllocations {
    MailboxAllocations() { mailbox_allocations = mailbox_frees = 0; track_mailbox_allocations = true; }
    ~MailboxAllocations() { track_mailbox_allocations = false; }
};

static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

using Bytes = std::vector<unsigned char>;
using Worker = rv::CheckpointWorker<Bytes>;

template<class F> static bool eventually(F predicate)
{
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(60);
    while (!predicate()) {
        if (std::chrono::steady_clock::now() >= deadline) return false;
        std::this_thread::yield();
    }
    return true;
}

template<class W> static bool submit_retry(W& worker, uint32_t frame, Bytes raw)
{
    return eventually([&] { return worker.submit(frame, std::move(raw)); });
}
template<class W> static bool take_retry(W& worker, Bytes* raw)
{
    return eventually([&] { return worker.take_buffer(raw); });
}

/* Hold a genuine worker callback in progress without making assumptions about
 * scheduler timing. Tests read stores only on the consumer (game) thread. */
struct Gate {
    std::mutex mutex;
    std::condition_variable cv;
    unsigned entered = 0, released = 0;
    Bytes pack(const Bytes& raw)
    {
        std::unique_lock<std::mutex> lock(mutex);
        const unsigned ticket = ++entered;
        cv.notify_all();
        cv.wait(lock, [&] { return released >= ticket; });
        Bytes result = raw;
        result.push_back(0xa5);
        return result;
    }
    bool await(unsigned ticket)
    {
        std::unique_lock<std::mutex> lock(mutex);
        return cv.wait_for(lock, std::chrono::seconds(60), [&] { return entered >= ticket; });
    }
    void release(unsigned ticket)
    {
        std::lock_guard<std::mutex> lock(mutex);
        released = ticket;
        cv.notify_all();
    }
};

static void publication_and_seek()
{
    Gate gate;
    std::atomic<bool> initialized{false}, initialized_before_pack{false};
    Worker worker([&](const Bytes& raw) {
        initialized_before_pack.store(initialized.load());
        return gate.pack(raw);
    }, [&] { initialized.store(true); });
    rv::Checkpoints<Bytes> store(3, 300);
    store.add(0, Bytes{0});
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(!worker.request_buffer()); // No preparation factory was supplied.
    CHECK(submit_retry(worker, 300, Bytes{3}));
    CHECK(gate.await(1));
    CHECK(initialized_before_pack.load());
    CHECK(worker.busy());
    CHECK(!worker.request_buffer());
    CHECK(!worker.submit(600, Bytes{6}));
    uint32_t frame = 999;
    Bytes packed{99}, recycled;
    CHECK(!worker.collect(&frame, &packed));
    CHECK(frame == 999 && packed == Bytes{99});
    /* A seek arriving during compression uses the earlier complete state. */
    CHECK(store.at_or_before(400)->frame == 0);
    gate.release(1);
    CHECK(eventually([&] { return worker.collect(&frame, &packed, &recycled); }));
    CHECK(frame == 300 && packed == (Bytes{3, 0xa5}));
    CHECK(recycled == Bytes{3});
    CHECK(eventually([&] { return !worker.busy(); }));
    store.add(frame, std::move(packed));
    CHECK(store.at_or_before(400)->frame == 300);
    CHECK(!worker.collect(&frame, &packed));
    /* Eviction leaves independently restorable origin and complete entries. */
    for (uint32_t f : {600u, 900u, 1200u}) {
        CHECK(submit_retry(worker, f, Bytes{static_cast<unsigned char>(f / 300)}));
        CHECK(gate.await(f / 300));
        gate.release(f / 300);
        CHECK(eventually([&] { return worker.collect(&frame, &packed); }));
        store.add(frame, std::move(packed));
    }
    CHECK(store.size() == 3);
    CHECK(store.at_or_before(800)->frame == 0);
    CHECK(store.at_or_before(1000)->frame == 900);
    CHECK(store.at_or_before(1200)->state == (Bytes{4, 0xa5}));
}

static void generation_changes()
{
    Gate gate;
    Worker worker([&](const Bytes& raw) { return gate.pack(raw); });
    CHECK(submit_retry(worker, 300, Bytes{1}));
    CHECK(gate.await(1));
    worker.clear();
    CHECK(worker.busy());
    CHECK(!worker.submit(0, Bytes{2}));
    uint32_t frame = 42;
    Bytes packed{42};
    CHECK(!worker.collect(&frame, &packed));
    gate.release(1);
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(!worker.collect(&frame, &packed));
    CHECK(frame == 42 && packed == Bytes{42});
    CHECK(submit_retry(worker, 0, Bytes{2}));
    CHECK(gate.await(2));
    gate.release(2);
    CHECK(eventually([&] { return worker.collect(&frame, &packed); }));
    CHECK(frame == 0 && packed == (Bytes{2, 0xa5}));
    /* Clearing a completed result drops it too, and repeated resets are safe. */
    CHECK(submit_retry(worker, 300, Bytes{3}));
    CHECK(gate.await(3));
    gate.release(3);
    worker.clear();
    worker.clear();
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(!worker.collect(&frame, &packed));
}

static void shutdown_joins()
{
    Gate gate;
    auto worker = std::make_unique<Worker>([&](const Bytes& raw) { return gate.pack(raw); });
    CHECK(submit_retry(*worker, 10, Bytes{10}));
    CHECK(gate.await(1));
    std::atomic<bool> destroying{false}, destroyed{false};
    std::thread destroy([&] {
        destroying.store(true);
        worker.reset();
        destroyed.store(true);
    });
    CHECK(eventually([&] { return destroying.load(); }));
    CHECK(!destroyed.load());
    gate.release(1);
    destroy.join();
    CHECK(destroyed.load());
}

static void preparation_and_failure()
{
    Gate gate;
    std::atomic<bool> init{false};
    Worker worker([](const Bytes&) -> Bytes { throw std::runtime_error("synthetic pack failure"); },
                  [&] { init.store(true); }, [&] { return gate.pack(Bytes(1024, 7)); });
    CHECK(gate.await(1));
    CHECK(init.load() && worker.busy());
    CHECK(!worker.submit(10, Bytes{10}));
    Bytes prepared{99};
    CHECK(!worker.take_buffer(nullptr));
    CHECK(!worker.take_buffer(&prepared) && prepared == Bytes{99});
    gate.release(1);
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(take_retry(worker, &prepared));
    CHECK(prepared.size() == 1025 && prepared.front() == 7 && prepared.back() == 0xa5);
    CHECK(!worker.take_buffer(&prepared));
    CHECK(submit_retry(worker, 10, Bytes{10}));
    uint32_t frame = 0;
    Bytes packed{42}, raw;
    CHECK(!worker.collect(nullptr, &packed));
    CHECK(!worker.collect(&frame, nullptr));
    CHECK(eventually([&] { return worker.collect(&frame, &packed, &raw); }));
    CHECK(frame == 10 && packed.empty() && raw == Bytes{10});
    CHECK(eventually([&] { return !worker.busy(); }));
    /* Callback failure never strands busy or kills the worker process. */
    CHECK(submit_retry(worker, 20, Bytes{20}));
    CHECK(eventually([&] { return worker.collect(&frame, &packed, &raw); }));
    CHECK(frame == 20 && raw == Bytes{20});
}

static void repeated_preparation()
{
    Gate gate;
    unsigned prepared = 0; // Accessed only by the worker's factory.
    Worker worker([&](const Bytes& raw) { return gate.pack(raw); }, {},
                  [&] { return gate.pack(Bytes{static_cast<unsigned char>(++prepared)}); });
    CHECK(gate.await(1));
    CHECK(worker.busy() && !worker.request_buffer());
    gate.release(1);
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(!worker.request_buffer()); // The first spare has not been consumed.
    Bytes raw;
    CHECK(take_retry(worker, &raw) && raw == (Bytes{1, 0xa5}));
    CHECK(eventually([&] { return worker.request_buffer(); }));
    CHECK(gate.await(2));
    CHECK(worker.busy() && !worker.request_buffer());
    CHECK(!worker.take_buffer(&raw));
    gate.release(2);
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(take_retry(worker, &raw) && raw == (Bytes{2, 0xa5}));
    CHECK(submit_retry(worker, 300, std::move(raw)));
    CHECK(gate.await(3));
    CHECK(!worker.request_buffer());
    gate.release(3);
    uint32_t frame;
    Bytes packed;
    CHECK(eventually([&] { return worker.collect(&frame, &packed, &raw); }));
    CHECK(frame == 300 && packed == (Bytes{2, 0xa5, 0xa5}));
}

struct Destructions {
    std::mutex mutex;
    std::vector<std::pair<int, std::thread::id>> items;
    void record(int value) {
        std::lock_guard<std::mutex> lock(mutex);
        items.emplace_back(value, std::this_thread::get_id());
    }
    size_t count() {
        std::lock_guard<std::mutex> lock(mutex);
        return items.size();
    }
};

struct Tracked {
    std::shared_ptr<Destructions> log;
    int id = -1;
    Tracked() = default;
    Tracked(std::shared_ptr<Destructions> l, int value) : log(std::move(l)), id(value) {}
    Tracked(Tracked&& other) noexcept : log(std::move(other.log)), id(other.id) { other.id = -1; }
    Tracked& operator=(Tracked&& other) noexcept {
        if (id >= 0) log->record(id);
        log = std::move(other.log); id = other.id; other.id = -1;
        return *this;
    }
    Tracked(const Tracked&) = delete;
    ~Tracked() { if (id >= 0) log->record(id); }
};

static void bounded_reclamation()
{
    Gate gate;
    auto log = std::make_shared<Destructions>();
    std::thread::id worker_id;
    {
        rv::CheckpointWorker<Bytes, Tracked> worker([&](const Bytes& raw) {
            gate.pack(raw);
            return Tracked(log, 100);
        }, [&] { worker_id = std::this_thread::get_id(); });
        CHECK(submit_retry(worker, 300, Bytes{3}));
        CHECK(gate.await(1));
        for (int id = 0; id < 9; ++id) CHECK(worker.retire(Tracked(log, id)));
        Tracked overflow(log, 99);
        CHECK(!worker.retire(std::move(overflow)) && overflow.id == 99);
        CHECK(worker.busy() && log->count() == 0);
        CHECK(!worker.submit(600, Bytes{6}));
        gate.release(1);
        CHECK(eventually([&] { return log->count() == 9; }));
        {
            std::lock_guard<std::mutex> lock(log->mutex);
            for (const auto& item : log->items) CHECK(item.first < 9 && item.second == worker_id);
        }
        /* The completed checkpoint is deliberately left uncollected: normal
         * shutdown must release it on the same worker as retired snapshots. */
    }
    CHECK(log->count() == 11); // 9 retired, rejected local overflow, completed checkpoint.
    std::lock_guard<std::mutex> lock(log->mutex);
    bool completed_on_worker = false;
    for (const auto& item : log->items)
        if (item.first == 100) completed_on_worker = item.second == worker_id;
    CHECK(completed_on_worker);
}

static void cooperative_cancellation()
{
    std::atomic<bool> entered{false}, observed{false};
    Worker* current = nullptr;
    unsigned calls = 0; // Accessed on the worker only.
    Worker worker([&](const Bytes& raw) {
        if (++calls == 1) {
            entered.store(true);
            while (!current->cancelled()) std::this_thread::yield();
            observed.store(true);
        }
        return raw;
    });
    current = &worker;
    CHECK(submit_retry(worker, 300, Bytes{3}));
    CHECK(eventually([&] { return entered.load(); }));
    worker.clear();
    CHECK(eventually([&] { return observed.load() && !worker.busy(); }));
    uint32_t frame = 42;
    Bytes packed{42};
    CHECK(!worker.collect(&frame, &packed));
    CHECK(frame == 42 && packed == Bytes{42});
    CHECK(submit_retry(worker, 0, Bytes{4}));
    CHECK(eventually([&] { return worker.collect(&frame, &packed); }));
    CHECK(frame == 0 && packed == Bytes{4});

    entered.store(false); observed.store(false);
    Worker* closing_pointer = nullptr;
    auto closing = std::make_unique<Worker>([&](const Bytes& raw) {
        entered.store(true);
        while (!closing_pointer->cancelled()) std::this_thread::yield();
        observed.store(true);
        return raw;
    });
    closing_pointer = closing.get();
    CHECK(submit_retry(*closing, 100, Bytes{1}));
    CHECK(eventually([&] { return entered.load(); }));
    closing.reset(); // Destructor requests cancellation before waiting for the callback.
    CHECK(observed.load());
}

struct MoveLatch {
    std::mutex mutex;
    std::condition_variable cv;
    std::thread::id worker;
    std::atomic<bool> initialized{false}, entered{false};
    bool released = false;
    void move() {
        if (std::this_thread::get_id() != worker || entered.exchange(true)) return;
        std::unique_lock<std::mutex> lock(mutex);
        cv.notify_all();
        cv.wait(lock, [&] { return released; });
    }
    void release() {
        std::lock_guard<std::mutex> lock(mutex);
        released = true; cv.notify_all();
    }
};
struct BlockingPacked {
    std::shared_ptr<MoveLatch> latch;
    int value = -1;
    BlockingPacked() = default;
    BlockingPacked(std::shared_ptr<MoveLatch> l, int v) : latch(std::move(l)), value(v) {}
    BlockingPacked(BlockingPacked&& other) noexcept : latch(std::move(other.latch)), value(other.value) {
        other.value = -1; if (latch) latch->move();
    }
    BlockingPacked& operator=(BlockingPacked&& other) noexcept {
        latch = std::move(other.latch); value = other.value; other.value = -1;
        if (latch) latch->move();
        return *this;
    }
    BlockingPacked(const BlockingPacked&) = delete;
};

static void mailbox_contention_never_waits()
{
    auto latch = std::make_shared<MoveLatch>();
    using BusyWorker = rv::CheckpointWorker<Bytes, BlockingPacked>;
    BusyWorker* current = nullptr;
    std::atomic<bool> callback_was_cancelled{true};
    BusyWorker worker([&](Bytes& raw) {
        callback_was_cancelled.store(current->cancelled());
        return BlockingPacked({}, raw.front());
    }, [&] { latch->worker = std::this_thread::get_id(); latch->initialized.store(true); });
    current = &worker;
    CHECK(eventually([&] { return latch->initialized.load(); }));
    BlockingPacked first(latch, 1);
    CHECK(eventually([&] { return worker.retire(std::move(first)); }));
    CHECK(eventually([&] { return latch->entered.load(); }));
    // The worker is now blocked in Packed's move while it owns the mailbox mutex.
    Bytes input{7}, output{8}, recycle{9};
    BlockingPacked packed({}, 42), retire_input({}, 77);
    uint32_t frame = 123;
    bool busy = false, submit = true, collect = true, take = true, retire = true, request = true;
    std::atomic<bool> done{false};
    std::thread consumer([&] {
        busy = worker.busy();
        collect = worker.collect(&frame, &packed, &recycle);
        take = worker.take_buffer(&output);
        submit = worker.submit(600, std::move(input));
        retire = worker.retire(std::move(retire_input));
        request = worker.request_buffer();
        worker.clear();
        done.store(true);
    });
    CHECK(eventually([&] { return done.load(); })); // Must finish BEFORE releasing the worker.
    consumer.join();
    CHECK(busy && !submit && !collect && !take && !retire && !request);
    CHECK(frame == 123 && input == Bytes{7} && output == Bytes{8} && recycle == Bytes{9});
    CHECK(packed.value == 42 && retire_input.value == 77);
    latch->release();
    CHECK(eventually([&] { return !worker.busy(); }));
    CHECK(submit_retry(worker, 900, Bytes{12}));
    CHECK(eventually([&] { return worker.collect(&frame, &packed); }));
    CHECK(frame == 900 && packed.value == 12 && !callback_was_cancelled.load());
}

static void mailbox_metadata_is_reused()
{
    Worker worker([](Bytes& raw) { return raw; }, {}, [] { return Bytes(4096, 0x71); });
    Bytes input;
    bool ok;
    {
        MailboxAllocations track;
        ok = take_retry(worker, &input);
    }
    CHECK(ok && mailbox_allocations == 0 && mailbox_frees == 0);
    for (uint32_t frame = 0; frame < 4; ++frame) {
        {
            MailboxAllocations track;
            ok = eventually([&] { return worker.submit(frame, std::move(input)); });
        }
        CHECK(ok && mailbox_allocations == 0 && mailbox_frees == 0);
        Bytes packed, recycle;
        uint32_t collected = 99;
        {
            MailboxAllocations track;
            ok = eventually([&] { return worker.collect(&collected, &packed, &recycle); });
        }
        CHECK(ok && mailbox_allocations == 0 && mailbox_frees == 0);
        CHECK(collected == frame && packed.size() == 4096 && recycle.size() == 4096);
        input.swap(recycle);
    }
}

int main()
{
    publication_and_seek();
    generation_changes();
    shutdown_joins();
    preparation_and_failure();
    repeated_preparation();
    bounded_reclamation();
    cooperative_cancellation();
    mailbox_contention_never_waits();
    mailbox_metadata_is_reused();
    std::printf("PASS %u checks\n", checks);
}
