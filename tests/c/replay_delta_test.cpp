/* Synthetic checkpoint materialization: every stored image is independent. */
#include "../../src/replay/delta.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <utility>
#include <vector>

using Bytes = std::vector<uint8_t>;
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)
static void put(Bytes& out, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i) out.push_back(uint8_t(value >> (8 * i)));
}
static void set(Bytes& out, size_t offset, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i) out[offset + i] = uint8_t(value >> (8 * i));
}
static constexpr size_t length_at = 8, memory_at = 12, pages_at = memory_at + 20;
static Bytes blob(bool delta, uint8_t prefix, std::vector<std::pair<uint32_t, uint8_t>> pages,
                  const std::string& suffix = "tail") {
    Bytes memory;
    for (char c : std::string(delta ? "T5D2" : "T5S2")) memory.push_back(uint8_t(c));
    put(memory, uint32_t(pages.size())); put(memory, 1);
    put(memory, 0x9000); put(memory, 0x1000); // Synthetic excluded interval.
    for (const auto& page : pages) {
        put(memory, page.first);
        for (unsigned i = 0; i < 4096; ++i) memory.push_back(uint8_t(page.second + i * 13));
    }
    Bytes out(length_at, prefix);
    put(out, uint32_t(memory.size()));
    out.insert(out.end(), memory.begin(), memory.end());
    out.insert(out.end(), suffix.begin(), suffix.end());
    return out;
}

static void valid_images()
{
    rv::CheckpointImage image;
    CHECK(image.bytes().empty());
    Bytes full = blob(false, 1, {{0x1000, 1}, {0x2000, 2}, {0x3000, 3}});
    const Bytes expected = full;
    CHECK(image.update(full, length_at));
    CHECK(image.bytes() == expected && full.empty()); // Initial full image ownership moves.
    Bytes delta = blob(true, 4, {{0x1000, 9}, {0x3000, 7}}, "new longer suffix");
    CHECK(image.update(delta, length_at));
    CHECK(image.bytes() == blob(false, 4, {{0x1000, 9}, {0x2000, 2}, {0x3000, 7}}, "new longer suffix"));
    delta = blob(true, 5, {}, "x");
    CHECK(image.update(delta, length_at));
    CHECK(image.bytes() == blob(false, 5, {{0x1000, 9}, {0x2000, 2}, {0x3000, 7}}, "x"));
    Bytes replacement = blob(false, 6, {{0x4000, 11}});
    const Bytes previous = image.bytes();
    const Bytes replacement_expected = replacement;
    CHECK(image.update(replacement, length_at));
    CHECK(image.bytes() == replacement_expected && replacement == previous);
}

static void invalid_images_are_atomic()
{
    rv::CheckpointImage image;
    Bytes full = blob(false, 1, {{0x1000, 1}, {0x2000, 2}, {0x3000, 3}});
    CHECK(image.update(full, length_at));
    const Bytes baseline = image.bytes();
    auto reject = [&](Bytes input, size_t at = length_at) {
        CHECK(!image.update(input, at));
        CHECK(image.bytes() == baseline);
    };
    reject({}, 0);
    reject(blob(true, 9, {{0x1000, 8}}), (std::numeric_limits<size_t>::max)());
    reject(blob(true, 9, {{0x1000, 8}, {0x4000, 4}})); // No partial first-page mutation.
    reject(blob(true, 9, {{0x1000, 8}, {0x1000, 4}}));
    reject(blob(true, 9, {{0x3000, 8}, {0x1000, 4}}));
    reject(blob(true, 9, {{0x1001, 8}}));
    reject(blob(false, 9, {{0x2000, 8}, {0x1000, 4}}));
    reject(blob(false, 9, {{0x1000, 8}, {0x1000, 4}}));
    Bytes bad = blob(true, 9, {{0x1000, 8}});
    set(bad, memory_at + 12, 0xa000); reject(bad); // Delta exclusion map changed.
    bad = blob(false, 9, {{0x1000, 8}});
    set(bad, memory_at + 12, 0x9001); reject(bad);
    bad = blob(true, 9, {{0x1000, 8}});
    set(bad, length_at, 0xffffffffu); reject(bad);
    bad = blob(false, 9, {{0x1000, 8}});
    set(bad, memory_at + 4, 0xffffffffu); reject(bad);
    bad = blob(false, 9, {{0x1000, 8}});
    set(bad, memory_at + 8, 4097); reject(bad);
    bad = blob(true, 9, {{0x1000, 8}});
    bad[memory_at] = 'X'; reject(bad);
    const Bytes complete_delta = blob(true, 9, {{0x1000, 8}}, "");
    for (size_t length = 0; length < complete_delta.size(); ++length)
        reject(Bytes(complete_delta.begin(), complete_delta.begin() + length));
    rv::CheckpointImage empty;
    bad = blob(true, 9, {{0x1000, 8}});
    CHECK(!empty.update(bad, length_at) && empty.bytes().empty());
}

int main()
{
    valid_images();
    invalid_images_are_atomic();
    std::printf("PASS %u checks\n", checks);
}
