/* Worker-owned full replay images reconstructed from dirty-page captures.
 * Every published compressed checkpoint remains a complete, independent T5S2
 * packet. Deltas and their dependency on this image never reach the store. */
#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <new>
#include <stdexcept>
#include <vector>

namespace rv {

class CheckpointImage {
public:
    static constexpr size_t limit = 160u << 20;

    /* The host prefix ends at memory_length_at, followed by a little-endian
     * memory length, the T5S2/T5D2 memory block and arbitrary host metadata.
     * A full packet transfers ownership by swapping, returning the old image
     * in raw. A delta leaves raw available for recycling by the caller.
     *
     * Call only on the compression worker. Reserve before mutation preserves
     * the old image on allocation failure; metadata growth may reallocate on
     * that worker. Normal capture buffers retain at least 1 MiB of headroom. */
    bool update(std::vector<uint8_t>& raw, size_t memory_length_at)
    {
        if (&raw == &full_) return false;
        try { return update_validated(raw, memory_length_at); }
        catch (const std::bad_alloc&) { return false; }
        catch (const std::length_error&) { return false; }
    }

    const std::vector<uint8_t>& bytes() const noexcept { return full_; }

private:
    static constexpr size_t page_bytes = 4096, record_bytes = page_bytes + 4;
    struct Packet {
        size_t memory_at = 0, records_at = 0, suffix_at = 0;
        uint32_t memory_size = 0, exclusions = 0;
        bool delta = false;
        std::vector<uint32_t> pages;
    };
    std::vector<uint8_t> full_;
    std::vector<uint32_t> pages_; // Sorted EA index; offsets follow from ordinal.
    size_t length_at_ = 0, memory_at_ = 0, records_at_ = 0, suffix_at_ = 0;
    uint32_t exclusions_ = 0;

    static uint32_t u32(const uint8_t* p)
    {
        return uint32_t(p[0]) | uint32_t(p[1]) << 8 |
               uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
    }

    static bool parse(const std::vector<uint8_t>& raw, size_t at, Packet& p)
    {
        if (raw.size() > limit || at > raw.size() || raw.size() - at < 4) return false;
        p.memory_at = at + 4;
        p.memory_size = u32(raw.data() + at);
        if (p.memory_size < 12 || p.memory_size > raw.size() - p.memory_at) return false;
        const uint8_t* memory = raw.data() + p.memory_at;
        p.delta = std::memcmp(memory, "T5D2", 4) == 0;
        if (!p.delta && std::memcmp(memory, "T5S2", 4)) return false;
        const uint32_t count = u32(memory + 4);
        p.exclusions = u32(memory + 8);
        if (p.exclusions > 4096) return false;
        const uint64_t header = 12ull + uint64_t(p.exclusions) * 8;
        if (header + uint64_t(count) * record_bytes != p.memory_size) return false;
        for (uint32_t i = 0; i < p.exclusions; ++i) {
            const uint32_t ea = u32(memory + 12 + size_t(i) * 8);
            const uint32_t size = u32(memory + 16 + size_t(i) * 8);
            if ((ea & 4095u) || !size || (size & 4095u) ||
                uint64_t(ea) + size > UINT32_MAX) return false;
        }
        p.records_at = p.memory_at + static_cast<size_t>(header);
        p.suffix_at = p.memory_at + p.memory_size;
        p.pages.reserve(count);
        for (uint32_t i = 0; i < count; ++i) {
            const uint32_t ea = u32(raw.data() + p.records_at + size_t(i) * record_bytes);
            if ((ea & 4095u) || (!p.pages.empty() && ea <= p.pages.back())) return false;
            p.pages.push_back(ea);
        }
        return true;
    }

    bool update_validated(std::vector<uint8_t>& raw, size_t length_at)
    {
        Packet p;
        if (!parse(raw, length_at, p)) return false;
        if (!p.delta) {
            // Parsing and index allocation completed before replacing anything.
            full_.swap(raw);
            pages_.swap(p.pages);
            length_at_ = length_at; memory_at_ = p.memory_at;
            records_at_ = p.records_at; suffix_at_ = p.suffix_at;
            exclusions_ = p.exclusions;
            return true;
        }
        if (full_.empty() || length_at != length_at_ || p.exclusions != exclusions_ ||
            p.pages.size() > pages_.size()) return false;
        if (std::memcmp(raw.data() + p.memory_at + 12,
                        full_.data() + memory_at_ + 12, size_t(exclusions_) * 8)) return false;
        const size_t suffix_size = raw.size() - p.suffix_at;
        if (suffix_size > limit - suffix_at_) return false;
        std::vector<uint32_t> targets;
        targets.reserve(p.pages.size());
        for (const uint32_t ea : p.pages) {
            const auto found = std::lower_bound(pages_.begin(), pages_.end(), ea);
            if (found == pages_.end() || *found != ea) return false;
            targets.push_back(static_cast<uint32_t>(found - pages_.begin()));
        }
        // No bytes change until the entire delta, its membership and resulting
        // packet size have been checked and any growing allocation succeeded.
        const size_t size = suffix_at_ + suffix_size;
        if (size > full_.capacity()) full_.reserve(size);
        full_.resize(size);
        if (length_at) std::memcpy(full_.data(), raw.data(), length_at);
        for (size_t i = 0; i < targets.size(); ++i) {
            std::memcpy(full_.data() + records_at_ + size_t(targets[i]) * record_bytes + 4,
                        raw.data() + p.records_at + i * record_bytes + 4, page_bytes);
        }
        if (suffix_size) std::memcpy(full_.data() + suffix_at_, raw.data() + p.suffix_at, suffix_size);
        return true;
    }
};

} // namespace rv
