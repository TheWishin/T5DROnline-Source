/* Replay snapshot output is large and is not consumed until the worker runs.
 * Keep full destination cache lines out of the game's working set. */
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

#if defined(_WIN32)
#if !defined(_M_ARM64EC) && (defined(_M_X64) || defined(__x86_64__) || \
    (defined(__i386__) && defined(__SSE2__)) || \
    (defined(_M_IX86_FP) && _M_IX86_FP >= 2))
#define RV_CHECKPOINT_COPY_SSE2 1
#include <emmintrin.h>
#endif
#endif

namespace rv {
/* dst/src must be non-overlapping, as for memcpy. Each call uses cached stores
 * only in the first/last partial 64-byte destination lines, and streaming stores
 * only in complete interior lines. Thus page headers and adjacent calls never
 * mix cached and streaming writes in the same line. Fence after the complete
 * batch before reading the copied bytes or publishing them to another thread. */
inline void checkpoint_copy(void* destination, const void* source, size_t bytes)
{
#if defined(RV_CHECKPOINT_COPY_SSE2)
#if defined(_WIN32)
    auto* dst = static_cast<unsigned char*>(destination);
    const auto* src = static_cast<const unsigned char*>(source);
    size_t prefix = (64u - (reinterpret_cast<uintptr_t>(dst) & 63u)) & 63u;
    if (prefix > bytes) prefix = bytes;
    if (prefix) {
        std::memcpy(dst, src, prefix);
        dst += prefix; src += prefix; bytes -= prefix;
    }
    while (bytes >= 64) {
        const __m128i a = _mm_loadu_si128(reinterpret_cast<const __m128i*>(src));
        const __m128i b = _mm_loadu_si128(reinterpret_cast<const __m128i*>(src + 16));
        const __m128i c = _mm_loadu_si128(reinterpret_cast<const __m128i*>(src + 32));
        const __m128i d = _mm_loadu_si128(reinterpret_cast<const __m128i*>(src + 48));
        _mm_stream_si128(reinterpret_cast<__m128i*>(dst), a);
        _mm_stream_si128(reinterpret_cast<__m128i*>(dst + 16), b);
        _mm_stream_si128(reinterpret_cast<__m128i*>(dst + 32), c);
        _mm_stream_si128(reinterpret_cast<__m128i*>(dst + 48), d);
        dst += 64; src += 64; bytes -= 64;
    }
    if (bytes) std::memcpy(dst, src, bytes);
#endif
#else
    if (bytes) std::memcpy(destination, source, bytes);
#endif
}

inline void checkpoint_copy_fence()
{
#if defined(RV_CHECKPOINT_COPY_SSE2)
#if defined(_WIN32)
    _mm_sfence();
#endif
#endif
}
} // namespace rv

#undef RV_CHECKPOINT_COPY_SSE2
