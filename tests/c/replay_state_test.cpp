/* Synthetic guest memory only: full replay checkpoint validation and live-byte preservation. */
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <map>
#include "../../src/rollback/rb_state.h"
extern "C" { unsigned char* vm_base = nullptr;
static bool fail_pump = false;
int cellGcm_pump_hold(int, unsigned) { return fail_pump ? 0 : 1; }
void cellGcm_set_sema_acquire_geq(int) {}
void spurs_job_put_track(int) {}
static uint64_t fake_job_line = ~0ull;
const uint64_t* spurs_job_put_lines(uint32_t* base, uint32_t* pages) {
    *base = 0x43D00000u; *pages = 1; return &fake_job_line;
}
void spurs_job_put_reset() {}
}
namespace rb { void note(const char*, ...) {} void logline(const char*, ...) {} }
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static uint32_t little_u32(const uint8_t* p) {
    return uint32_t(p[0]) | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
}
static bool has_page(const std::vector<uint8_t>& blob, uint32_t ea) {
    const size_t start = 12 + size_t(little_u32(blob.data() + 8)) * 8;
    for (size_t pos = start; pos + 0x1004 <= blob.size(); pos += 0x1004)
        if (little_u32(blob.data() + pos) == ea) return true;
    return false;
}
static bool watch_has(uint32_t ea) {
    void* pages[16]; ULONG_PTR count = 16; DWORD granularity = 0;
    return GetWriteWatch(0, vm_base + ea, 0x1000, pages, &count, &granularity) == 0 && count == 1 &&
           pages[0] == vm_base + ea && granularity == 0x1000;
}
/* Independent decoder: replace listed payloads in a complete legacy snapshot. */
static bool apply_delta(std::vector<uint8_t>& full, const std::vector<uint8_t>& delta) {
    if (full.size() < 12 || delta.size() < 12 || std::memcmp(full.data(), "T5S2", 4) ||
        std::memcmp(delta.data(), "T5D2", 4)) return false;
    const uint32_t excludes = little_u32(full.data() + 8);
    if (little_u32(delta.data() + 8) != excludes) return false;
    const size_t pages_at = 12 + size_t(excludes) * 8;
    if (pages_at > delta.size() || std::memcmp(full.data() + 12, delta.data() + 12, size_t(excludes) * 8)) return false;
    std::map<uint32_t, size_t> index;
    for (size_t pos = pages_at; pos + 0x1004 <= full.size(); pos += 0x1004)
        index.emplace(little_u32(full.data() + pos), pos + 4);
    if (delta.size() != pages_at + size_t(little_u32(delta.data() + 4)) * 0x1004) return false;
    for (size_t pos = pages_at; pos < delta.size(); pos += 0x1004) {
        auto entry = index.find(little_u32(delta.data() + pos));
        if (entry == index.end()) return false;
        std::memcpy(full.data() + entry->second, delta.data() + pos + 4, 0x1000);
    }
    return true;
}
static int dirty_checkpoints() {
    // Real MEM_WRITE_WATCH allocation, not a mocked dirty-page API.
    vm_base[0x1008F070] = 0; vm_base[0x1008F071] = 0;
    vm_base[0x1008F072] = 0; vm_base[0x1008F073] = 17;
    vm_base[0x1008EBD5] = 0;
    rb::state_set_page_hashing(false);
    rb::state_init();
    rb::state_commit(0, nullptr, nullptr);
    CHECK(rb::excluded_page(0x43D00000u)); // Synthetic SPURS output omitted from rollback.
    rb::state_checkpoint_begin(true);
    std::vector<uint8_t> base;
    CHECK(rb::state_checkpoint_capture_at(&base, 0));
    CHECK(!std::memcmp(base.data(), "T5S2", 4) && has_page(base, 0x43D00000u));
    vm_base[0x10002000] = 0x21;
    vm_base[0x43D00000] = 0x31;
    CHECK(rb::state_commit(1, nullptr, nullptr) == 1);
    CHECK(!watch_has(0x10002000u) && !watch_has(0x43D00000u));
    vm_base[0x10003000] = 0x41;
    CHECK(rb::state_commit(2, nullptr, nullptr) == 1);
    vm_base[0x10004000] = 0x51; // Current frame not committed yet.
    CHECK(watch_has(0x10004000u));
    std::vector<uint8_t> delta;
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5D2", 4));
    CHECK(has_page(delta, 0x10002000u) && has_page(delta, 0x10003000u) &&
          has_page(delta, 0x10004000u) && has_page(delta, 0x43D00000u));
    CHECK(watch_has(0x10004000u)); // Capture must preserve rollback's current watch.
    CHECK(apply_delta(base, delta));
    {
        std::vector<uint8_t> full;
        CHECK(rb::state_capture(&full)); CHECK(base == full);
    }
    rb::state_commit(3, nullptr, nullptr);
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(apply_delta(base, delta));
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5D2", 4) && little_u32(delta.data() + 4) == 0);
    rb::state_checkpoint_begin(false); // Lockstep owns the write-watch reset.
    CHECK(rb::state_checkpoint_capture_at(&base, 0));
    CHECK(!std::memcmp(base.data(), "T5S2", 4));
    vm_base[0x10005000] = 0x61;
    vm_base[0x43D00000] = 0x71;
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5D2", 4) && has_page(delta, 0x10005000u) && has_page(delta, 0x43D00000u));
    CHECK(!watch_has(0x10005000u) && !watch_has(0x43D00000u));
    CHECK(apply_delta(base, delta));
    {
        std::vector<uint8_t> full;
        CHECK(rb::state_capture(&full)); CHECK(base == full);
    }
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(little_u32(delta.data() + 4) == 0);
    vm_base[0x10005000] = 0x81;
    CHECK(rb::state_restore(base)); // A seek invalidates the delta chain.
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4));
    CHECK(rb::state_add_exclude(0x10006000u, 0x1000));
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4) && !has_page(delta, 0x10006000u));
    {
        std::vector<uint8_t> full;
        CHECK(rb::state_capture(&full)); CHECK(delta == full);
    }
    vm_base[0x10002000] = 0x91;
    fail_pump = true;
    CHECK(!rb::state_checkpoint_capture_at(&delta, 0));
    fail_pump = false;
    CHECK(watch_has(0x10002000u)); // Failed own-watch capture may not reset dirt.
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4));
    {
        std::vector<uint8_t> full;
        CHECK(rb::state_capture(&full)); CHECK(delta == full);
    }
    rb::state_checkpoint_begin(true);
    CHECK(rb::state_checkpoint_capture_at(&base, 0));
    vm_base[0x10002000] = 0xa1;
    CHECK(rb::state_commit(1, nullptr, nullptr) == 1);
    uint32_t restored_pages = 0;
    CHECK(rb::state_rollback(0, &restored_pages, nullptr) && restored_pages == 1);
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4));
    rb::state_reset();
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4));
    // Fill the undo log with repeated commits at a single boundary.
    // The last chunk is reset in full but iteration stops at overflow.
    for (unsigned pass = 0; pass < 24; ++pass) {
        for (unsigned i = 0; i < 1024; ++i)
            vm_base[0x10200000u + 4096 * i] = static_cast<uint8_t>(pass + 1);
        rb::state_commit(1, nullptr, nullptr);
    }
    CHECK(rb::state_checkpoint_capture_at(&delta, 0));
    CHECK(!std::memcmp(delta.data(), "T5S2", 4));
    CHECK(rb::state_capture(&base) && base == delta);
    return 0;
}

int main() {
    vm_base = (unsigned char*)VirtualAlloc(nullptr, 0x50000000ull, MEM_RESERVE | MEM_WRITE_WATCH, PAGE_READWRITE);
    CHECK(vm_base);
    for (size_t i = 0; i < rb::kSaveN; ++i)
        CHECK(VirtualAlloc(vm_base + rb::kSave[i].base, rb::kSave[i].len, MEM_COMMIT, PAGE_READWRITE));
    {
    // Mixed hashing compares a relocated root's identity AND its scalar state.
    auto be = [](unsigned char* p, uint32_t x) { p[0] = (unsigned char)(x >> 24); p[1] = (unsigned char)(x >> 16); p[2] = (unsigned char)(x >> 8); p[3] = (unsigned char)x; };
    be(vm_base + 0x1008EB90, 0x003C7100);  // supported US image boundary
    unsigned char hash_bytes[0x6000];
    CHECK(rb::state_game_bytes(hash_bytes, sizeof hash_bytes) == 22156);
    rb::state_set_cross_program_hash(true);
    CHECK(rb::state_game_bytes(hash_bytes, sizeof hash_bytes) == 19572);
    be(vm_base + 0x1008EBA0, 0x40001000);
    be(vm_base + 0x40001018, 7);
    be(vm_base + 0x4000101C, 8);
    be(vm_base + 0x40001020, 9);
    be(vm_base + 0x40001024, 10);
    const uint64_t original_hash = rb::state_game_hash();
    CHECK(!rb::state_cross_program_unresolved());
    memcpy(vm_base + 0x40002000, vm_base + 0x40001000, 0x28);
    be(vm_base + 0x1008EBA0, 0x40002000);
    CHECK(rb::state_game_hash() == original_hash);
    for (uint32_t offset : { 0x18u, 0x1Cu, 0x20u, 0x24u }) {
        vm_base[0x40002000 + offset + 3] ^= 1;
        CHECK(rb::state_game_hash() != original_hash);
        vm_base[0x40002000 + offset + 3] ^= 1;
    }
    vm_base[0x100900D0] ^= 1;  // health/scalar cannot disappear in canonicalization
    CHECK(rb::state_game_hash() != original_hash);
    vm_base[0x100900D0] ^= 1;
    const uint32_t serialized = rb::state_game_bytes(hash_bytes, sizeof hash_bytes);
    CHECK(serialized == 19572);
    std::printf("LAYOUT %s", rb::state_game_layout(serialized, rb::state_game_hash()).c_str());
    CHECK(rb::state_game_bytes(hash_bytes, 64) <= 64);
    CHECK(rb::state_cross_program_unresolved() != 0); // a partial static prefix cannot be accepted
    rb::state_set_cross_program_hash(false);
    CHECK(rb::state_game_bytes(hash_bytes, sizeof hash_bytes) == 22156);
    be(vm_base + 0x1008EBA0, 0);
    vm_base[0x10000000] = 0x11;
    vm_base[0x106CECD0] = 0x22;  // music thread's live object
    std::vector<uint8_t> snapshot;
    CHECK(rb::state_capture(&snapshot));
    CHECK(snapshot.size() == rb::state_capture_size());
    const std::vector<uint8_t> prefix{0x31, 0x73, 0x88, 0x00, 0xff};
    std::vector<uint8_t> appended = prefix;
    CHECK(rb::state_capture_append(&appended));
    CHECK(appended.size() == prefix.size() + snapshot.size());
    CHECK(std::equal(prefix.begin(), prefix.end(), appended.begin()));
    CHECK(std::equal(snapshot.begin(), snapshot.end(), appended.begin() + prefix.size()));
    CHECK(!rb::state_capture_append(nullptr));
    std::vector<uint8_t> placed = prefix;
    placed.resize(prefix.size() + snapshot.size() + 8192, 0xcc);
    CHECK(rb::state_capture_at(&placed, prefix.size()));
    CHECK(placed.size() == prefix.size() + rb::state_capture_size());
    CHECK(std::equal(prefix.begin(), prefix.end(), placed.begin()));
    CHECK(std::equal(snapshot.begin(), snapshot.end(), placed.begin() + prefix.size()));
    CHECK(!rb::state_capture_at(nullptr, 0));
    const size_t placed_size = placed.size();
    CHECK(!rb::state_capture_at(&placed, placed.size() + 1));
    CHECK(placed.size() == placed_size && std::equal(prefix.begin(), prefix.end(), placed.begin()));
    vm_base[0x10000000] = 0x33;
    vm_base[0x106CECD0] = 0x44;
    vm_base[0x0F800008] = 0x55;  // current GCM FIFO write pointer
    rb::state_add_exclude(0x10001000, 0x1000);  // newly discovered live streaming page
    vm_base[0x10001000] = 0x66;
    CHECK(rb::state_restore(snapshot));
    CHECK(vm_base[0x10000000] == 0x11);
    CHECK(vm_base[0x106CECD0] == 0x44);
    CHECK(vm_base[0x0F800008] == 0x55);
    CHECK(vm_base[0x10001000] == 0x66);
    vm_base[0x10000000] = 0xaa;
    const std::vector<uint8_t> appended_state(appended.begin() + prefix.size(), appended.end());
    CHECK(rb::state_restore(appended_state));
    CHECK(vm_base[0x10000000] == 0x11);
    CHECK(vm_base[0x10001000] == 0x66);
    vm_base[0x10000000] = 0x77;
    snapshot[12] ^= 1;  // unaligned first guest page address
    CHECK(!rb::state_restore(snapshot));
    CHECK(vm_base[0x10000000] == 0x77);  // validation is atomic, no partial writes
    snapshot.clear();
    CHECK(rb::state_capture(&snapshot));  // carries the newly discovered exclusion
    CHECK(snapshot.size() == rb::state_capture_size());
    vm_base[0x10000000] = 0x88;
    vm_base[0x10001000] = 0x99;
    CHECK(rb::state_restore(snapshot));
    CHECK(vm_base[0x10000000] == 0x77);
    CHECK(vm_base[0x10001000] == 0x99);
    snapshot.pop_back();
    CHECK(!rb::state_restore(snapshot));
    } // Release earlier full-size buffers before dirty-watch tests.
    CHECK(dirty_checkpoints() == 0);
    VirtualFree(vm_base, 0, MEM_RELEASE);
    std::puts("PASS replay state checkpoint");
    return 0;
}
