/*
 * zlib streams for the replay files (src/netplay/replay.cpp): stb_image_write's
 * deflate and stb_image's inflate (public domain / MIT, ps3recomp libs/codec),
 * compiled here as static copies so nothing depends on which runtime object
 * happens to be linked. Python's zlib reads and writes the same streams
 * (launcher/replays.py).
 */
#include <stdlib.h>
#include <string.h>

#if defined(__clang__)
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wunused-function"
#pragma clang diagnostic ignored "-Wunused-but-set-variable"
#pragma clang diagnostic ignored "-Wsign-compare"
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
#endif
#define STB_IMAGE_WRITE_STATIC
#define STB_IMAGE_WRITE_IMPLEMENTATION
#define STBIW_ASSERT(x)
#define STBI_WRITE_NO_STDIO
#include "stb_image_write.h"

#define STB_IMAGE_STATIC
#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#define STBI_NO_LINEAR
#define STBI_NO_HDR
#define STBI_ASSERT(x)
// A valid recorder session can contain 192 MiB of input columns plus
// hashes and match metadata. Bound stb's output before each growing allocation.
#ifndef T5_REPLAY_INFLATE_LIMIT
#define T5_REPLAY_INFLATE_LIMIT (512u << 20)
#endif
#define STBI_MALLOC(n) malloc(n)
#define STBI_FREE(p) free(p)
#define STBI_REALLOC_SIZED(p, old_size, n) ((size_t)(n) <= T5_REPLAY_INFLATE_LIMIT ? realloc(p, n) : nullptr)
#include "stb_image.h"
#if defined(__clang__)
#pragma clang diagnostic pop
#endif

/* deflate with a zlib header; the caller frees the result with free() */
unsigned char* rp_zlib_compress(const unsigned char* data, int len, int* out_len)
{
    return stbi_zlib_compress((unsigned char*)data, len, out_len, 8);
}

/* Checkpoint-only cooperative cancellation. Adapted from stb_image_write's
 * stbi_zlib_compress under its public-domain alternative (Sean Barrett).
 * The quality-8 wrapper below preserves the original stream when uncancelled;
 * the viewer uses quality 5. Recording/capsules keep the original entry above. */
static unsigned char* checkpoint_compress(const unsigned char* input, int data_len, int* out_len,
                                          int quality, bool (*cancel)())
{
    if (!out_len) return nullptr;
    *out_len = 0;
    if (data_len < 0 || (!input && data_len) || (cancel && cancel())) return nullptr;
    if (quality < 5) quality = 5;
    static const unsigned short lengthc[] = {3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258,259};
    static const unsigned char lengtheb[] = {0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0};
    static const unsigned short distc[] = {1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577,32768};
    static const unsigned char disteb[] = {0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13};
    unsigned char* data = const_cast<unsigned char*>(input);
    unsigned int bitbuf = 0;
    int i, j, bitcount = 0, next_check = 16384;
    unsigned char* out = nullptr;
    auto** hash_table = static_cast<unsigned char***>(STBIW_MALLOC(stbiw__ZHASH * sizeof(unsigned char**)));
    if (!hash_table) return nullptr;
    for (i = 0; i < stbiw__ZHASH; ++i) hash_table[i] = nullptr;
    stbiw__sbpush(out, 0x78);
    stbiw__sbpush(out, 0x5e);
    stbiw__zlib_add(1, 1);
    stbiw__zlib_add(1, 2);
    i = 0;
    while (i < data_len - 3) {
        if (i >= next_check) {
            if (cancel && cancel()) goto cancelled;
            next_check = i + 16384;
        }
        int h = stbiw__zhash(data + i) & (stbiw__ZHASH - 1), best = 3;
        unsigned char* bestloc = nullptr;
        unsigned char** hlist = hash_table[h];
        int n = stbiw__sbcount(hlist);
        for (j = 0; j < n; ++j) {
            if (hlist[j] - data > i - 32768) {
                const int d = stbiw__zlib_countm(hlist[j], data + i, data_len - i);
                if (d >= best) { best = d; bestloc = hlist[j]; }
            }
        }
        if (hash_table[h] && stbiw__sbn(hash_table[h]) == 2 * quality) {
            STBIW_MEMMOVE(hash_table[h], hash_table[h] + quality, sizeof(hash_table[h][0]) * quality);
            stbiw__sbn(hash_table[h]) = quality;
        }
        stbiw__sbpush(hash_table[h], data + i);
        if (bestloc) {
            h = stbiw__zhash(data + i + 1) & (stbiw__ZHASH - 1);
            hlist = hash_table[h]; n = stbiw__sbcount(hlist);
            for (j = 0; j < n; ++j) {
                if (hlist[j] - data > i - 32767 &&
                    stbiw__zlib_countm(hlist[j], data + i + 1, data_len - i - 1) > best) {
                    bestloc = nullptr; break;
                }
            }
        }
        if (bestloc) {
            const int d = static_cast<int>(data + i - bestloc);
            for (j = 0; best > lengthc[j + 1] - 1; ++j) {}
            stbiw__zlib_huff(j + 257);
            if (lengtheb[j]) stbiw__zlib_add(best - lengthc[j], lengtheb[j]);
            for (j = 0; d > distc[j + 1] - 1; ++j) {}
            stbiw__zlib_add(stbiw__zlib_bitrev(j, 5), 5);
            if (disteb[j]) stbiw__zlib_add(d - distc[j], disteb[j]);
            i += best;
        } else {
            stbiw__zlib_huffb(data[i]); ++i;
        }
    }
    for (; i < data_len; ++i) stbiw__zlib_huffb(data[i]);
    stbiw__zlib_huff(256);
    while (bitcount) stbiw__zlib_add(0, 1);
    for (i = 0; i < stbiw__ZHASH; ++i) (void)stbiw__sbfree(hash_table[i]);
    STBIW_FREE(hash_table); hash_table = nullptr;
    if (cancel && cancel()) goto cancelled;
    if (stbiw__sbn(out) > data_len + 2 + ((data_len + 32766) / 32767) * 5) {
        stbiw__sbn(out) = 2;
        for (j = 0; j < data_len;) {
            int blocklen = data_len - j;
            if (blocklen > 32767) blocklen = 32767;
            stbiw__sbpush(out, data_len - j == blocklen);
            stbiw__sbpush(out, STBIW_UCHAR(blocklen));
            stbiw__sbpush(out, STBIW_UCHAR(blocklen >> 8));
            stbiw__sbpush(out, STBIW_UCHAR(~blocklen));
            stbiw__sbpush(out, STBIW_UCHAR(~blocklen >> 8));
            for (int copied = 0; copied < blocklen;) {
                if (cancel && cancel()) goto cancelled;
                int bytes = blocklen - copied;
                if (bytes > 16384) bytes = 16384;
                memcpy(out + stbiw__sbn(out), data + j + copied, bytes);
                stbiw__sbn(out) += bytes; copied += bytes;
            }
            j += blocklen;
        }
    }
    {
        unsigned int s1 = 1, s2 = 0;
        int blocklen = data_len % 5552;
        j = 0;
        while (j < data_len) {
            if (cancel && cancel()) goto cancelled;
            for (i = 0; i < blocklen; ++i) { s1 += data[j + i]; s2 += s1; }
            s1 %= 65521; s2 %= 65521; j += blocklen; blocklen = 5552;
        }
        stbiw__sbpush(out, STBIW_UCHAR(s2 >> 8));
        stbiw__sbpush(out, STBIW_UCHAR(s2));
        stbiw__sbpush(out, STBIW_UCHAR(s1 >> 8));
        stbiw__sbpush(out, STBIW_UCHAR(s1));
    }
    {
        const int length = stbiw__sbn(out);
        auto* result = reinterpret_cast<unsigned char*>(stbiw__sbraw(out));
        for (int copied = 0; copied < length;) {
            if (cancel && cancel()) goto cancelled;
            int bytes = length - copied;
            if (bytes > 16384) bytes = 16384;
            STBIW_MEMMOVE(result + copied, out + copied, bytes);
            copied += bytes;
        }
        *out_len = length;
        return result;
    }
cancelled:
    if (hash_table) {
        for (i = 0; i < stbiw__ZHASH; ++i) (void)stbiw__sbfree(hash_table[i]);
        STBIW_FREE(hash_table);
    }
    (void)stbiw__sbfree(out);
    return nullptr;
}

unsigned char* rp_zlib_compress_checkpoint(const unsigned char* data, int len, int* out_len,
                                         bool (*cancel)())
{
    return checkpoint_compress(data, len, out_len, 8, cancel);
}

unsigned char* rp_zlib_compress_checkpoint_fast(const unsigned char* data, int len, int* out_len,
                                              bool (*cancel)())
{
    return checkpoint_compress(data, len, out_len, 5, cancel);
}

/* inflate a zlib stream; nullptr on a broken stream; free() the result */
unsigned char* rp_zlib_decompress(const unsigned char* data, int len, int* out_len)
{
    return (unsigned char*)stbi_zlib_decode_malloc_guesssize((const char*)data, len, 256 * 1024, out_len);
}

/* Checkpoint files announce a bounded decoded size; do not let an untrusted
 * sidecar make the growable inflate helper allocate without a ceiling. */
bool rp_zlib_decompress_into(const unsigned char* data, int len, unsigned char* out, int out_len)
{
    return stbi_zlib_decode_buffer((char*)out, out_len, (const char*)data, len) == out_len;
}
