/* The state set, its hash and the undo-log snapshots -- see rb_state.h. */
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../platform/t5_win.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <vector>
#include <string>
#include <algorithm>

#include "rb.h"
#include "rb_state.h"
#include "../replay/copy.h"
#include "../netplay/cross_hash.h"
#include "../netplay/first_block_hash.h"
#include "../platform/t5_addr.h"   /* T5A(): this program's address of a US address (EU Online) */

extern "C" uint8_t* vm_base;
extern "C" int cellGcm_pump_hold(int on, unsigned timeout_ms);   /* ps3recomp patch 0029 */
extern "C" void cellGcm_set_sema_acquire_geq(int on);              /* ps3recomp patch 0085 */

namespace rb {

/* The guest vblank handler runs on the runtime's ticker thread and walks the
 * vblank callback list (0x106D4BE0) and its lock while the main thread sits at
 * the frame boundary. A snapshot or restore that overlaps it can save a torn
 * list / a lock word the ticker holds, or let the handler read a list half
 * rewritten -- run r150a's host called garbage from 0x34CA64 after ~700
 * rollbacks. So the GCM pump is held (handlers deferred, not lost) while the
 * state is copied either way. */
namespace {
struct PumpHold {
    int held;
    PumpHold() : held(cellGcm_pump_hold(1, 100)) { static int warned; if (!held && warned++ < 5) note("state: a GCM handler did not return within 100 ms -- copying without holding it"); }
    ~PumpHold() { if (held) cellGcm_pump_hold(0, 0); }
};
}

/* ---- state regions (NPUB30009 v01.00, this runtime's memory map) ------------
 * Each list is a function-local static (rb_state.h ListOf): built the first time it is asked for. */
Ranges state_save_ranges()
{
    static const Range kSave[] = {
        { 0x0E000000u, 0x00020000u },   /* main thread TLS: libc rand seed, a per-frame random word */
        { 0x0F800000u, 0x00010000u },   /* CellGcmContextData */
        { 0x0FEF0000u, 0x00010000u },   /* main thread stack */
        { 0x10000000u, 0x00770000u },   /* ELF data + bss */
        { 0x10F00000u, 0x000F0000u },   /* TLS blocks of created threads (main thread's scene pointer lives here) */
        { 0x40000000u, 0x05F00000u },   /* the game's heap (sys_memory_allocate) */
    };
    return { kSave, sizeof kSave / sizeof kSave[0] };
}
Ranges state_exclude_ranges()
{
    static const Range kExclude[] = {
        /* The GCM command ring (cellGcmInit: begin 0x40100000, end 0x40500000) is
         * the GPU's, not the fight's: a restore used to put earlier frames'
         * commands back between the FIFO walker's get and the title's next flush,
         * and the walker then translated them again -- old flips included: in a
         * pair at RTT 150 it walked 7 128 flips for 5 601 the title asked for and
         * presented ~1 400 stale frames during re-simulations (latency branch,
         * docs/ROLLBACK.md section 26). Neither saved nor restored now; the write
         * pointer in CellGcmContextData is kept across restores (kKeepWords). */
        { 0x40100000u, 0x00400000u },
        { T5REG(0x10114000u, 0x00058000u) },   /* sound core mix/output area (bnusCore) */
        { 0x40000000u, 0x00100000u },   /* first heap chunk: sound system voice slots, requests, shared areas (sound threads) */
        { 0x45F00000u, 0x00100000u },   /* decoder / streaming */
        /* The NU::File request manager: its file device (0x10750488) with the
         * file objects (0x107507D0, 16 x 0x58: host fd at +0x18), the manager
         * (0x10751A00: lwmutex +8, semaphore +0x40, request ids +0x48, 16 request
         * slots of 0x40 from +0x4C, the request list +0x44C, the slot free list
         * +0x540) and its node pool (to 0x10752034). Its thread serves the async
         * reader (ZsAread, drained at every boundary) and the music stream thread
         * (CnuSound2Thread: open/seek/read/close of the track, at any time); the
         * main thread never calls it (rb_ktrace, write-fault trace w1: only the
         * three of them write these pages). Restored, they went back to a past
         * that the manager's thread, its clients, the kernel semaphores and the
         * host's open files had left: request slots were lost or handed out twice
         * (two requests in one slot -> the manager called a destroyed request ->
         * pure virtual -> abort), file handles were never closed (fds 4, 5, 6),
         * reads and closes failed for want of a slot (docs/ROLLBACK.md section 32).
         * Not saved, not restored: the file system is not the match. */
        { T5REG(0x10750000u, 0x00002000u) },
    };
    return { kExclude, sizeof kExclude / sizeof kExclude[0] };
}
/* Bytes inside pages that otherwise stay in the state which a restore leaves
 * alone (byte-exact kExclude): they belong to a thread that runs beside the
 * frame, so they are never copied back -- not even for an instant, which a
 * save-and-rewrite (kKeepWords) would do while that thread may be using them.
 * They are masked out of the page hash. Sorted by address. */
static Ranges keep_live_ranges()
{
    static const Range kKeepLive[] = {
        /* The sound library's music stream object (TOC global 0x106CECD0, the
         * argument of the "CnuSound2Thread" that streams the track; fields up to
         * +0x5B4): its thread keeps the open file's handle at +0x13C and its read
         * positions here, at any time; the main thread writes it only through the
         * library's music calls 0x334628 / 0x3349B0, which the sound hooks never
         * repeat in a re-simulated frame (rb_sound.cpp); bnusCoreUpdateThread
         * writes +0x42C/+0x480/+0x494. A restore gave the thread back a handle it
         * had closed and lost the one it held (write-fault trace w1). The rest of
         * the two pages stays in the state. */
        { T5REG(0x106CECD0u, 0x000005B8u) },
        /* The graphics object's frame counter (0x106D4A00 + 0x28C): the present (0x34B9D8) stores it into label 0xFD
         * and puts a semaphore ACQUIRE of counter + 1 into the GCM ring, which the FIFO walker waits for since ps3recomp
         * patch 0085. The ring is not in the state and keeps every frame's acquire; a restored counter made the
         * re-simulated frames put acquires of values the label had already passed, and the walker waited for each
         * (GCM_SEMA_ACQUIRE_MS, 200 ms). Kept live it only ever counts up, live or re-simulated, as the ring does.
         * The main thread is its only writer; not in either hash. */
        { T5REG(0x106D4C8Cu, 0x00000004u) },
        { T5REG(0x10752000u, 0x00000040u) },   /* the file manager's node pool, its last 0x34 bytes (the page's other words are the main thread's lwmutexes and draw handshake) */
    };
    return { kKeepLive, sizeof kKeepLive / sizeof kKeepLive[0] };
}
/* ...and the walker takes that label as a count (patch 0085, cellGcm_set_sema_acquire_geq): an ACQUIRE of v is
 * satisfied by any count at or past v. A re-simulated frame runs its present without waiting for a flip, so the
 * label steps over values the walker has not reached yet; waiting for each exact value cost 200 ms apiece (e2e
 * net_rollback at RTT 80: 9 fps, FIFO recycle stalls). Set once, before the game's first present. */
struct SemaCount { SemaCount() { cellGcm_set_sema_acquire_geq(1); } } g_sema_count;
Ranges state_hash_exclude_ranges()
{
    static const Range kHashExclude[] = {
        { 0x0FEF0000u, 0x00010000u },   /* main thread stack: only the present chain's locals live there at the boundary */
        { T5REG(0x10532000u, 0x00001000u) },   /* engine bookkeeping: request counters, vblank copies (follow the draw phase) */
        { T5REG(0x10750000u, 0x00003000u) },   /* NU::File::RequestManager object and request list (requests issued by the draw) */
        { 0x400CA000u, 0x00011000u },   /* per-frame handoff ring written by the main thread (slot state follows the consumer) */
        { 0x40100000u, 0x00400000u },   /* GCM command buffer ring (cellGcmInit: begin 0x40100000, end 0x40500000) */
        { 0x43D00000u, 0x00340000u },   /* draw lists, buffers A (0x43D00000) and B (0x43EA0000), with their link pages */
        { 0x444F9000u, 0x0006E000u },   /* per-frame render scratch, written every frame */
    };
    return { kHashExclude, sizeof kHashExclude / sizeof kHashExclude[0] };
}
static std::vector<Range> g_hash_exclude_dyn, g_exclude_dyn;
static bool g_checkpoint_on = false, g_checkpoint_full = true, g_checkpoint_shared = true;
static void checkpoint_invalidate() { if (g_checkpoint_on) g_checkpoint_full = true; }

/* Pages the title's SPURS jobs fill completely (the vertex skinning's output
 * buffers: render data only the RSX reads) are not game state: left out of
 * snapshots and restores (frame-time branch, ps3recomp patch 0039 records
 * them; T5_RB_JOB_PAGES=keep keeps them in). The record is forgotten at every
 * barrier (state_drop_logs: a load may give the heap another use), after the
 * shadow has been brought up to the guest for those pages. */
extern "C" {
void spurs_job_put_track(int on);
const uint64_t* spurs_job_put_lines(uint32_t* base, uint32_t* pages);
void spurs_job_put_reset(void);
}
static const uint64_t* g_job_lines = nullptr;
static uint32_t g_job_base = 0, g_job_pages = 0;
static bool g_job_active = false;   /* only while a match is fought (job_gate) */
static bool g_job_spent = false;    /* the match was decided: not again before the next barrier (state_drop_logs / state_reset) */
static inline bool job_page(uint32_t ea)
{
    const uint32_t i = (ea - g_job_base) >> 12;
    return g_job_active && g_job_lines && ea >= g_job_base && i < g_job_pages && g_job_lines[i] == ~0ull;
}
/* An experiment, OFF by default (T5_RB_RENDER_STATE=drop): the main thread's
 * render output while a match is fought -- the NU draw lists (0x43D00000, both
 * buffers) and the per-frame render scratch, hash-excluded since phase 1 --
 * left out of the state like the job pages. It is not safe: the lists are
 * double-buffered, the draw manager's thread (NU::Draw::RequestManager,
 * 0x1074BE80, in the state) consumes in frame n what frame n-1 built, through
 * pointers a restore puts back while the lists keep a later frame's nodes. At
 * RTT 150 with the joiner stuttering the host's draw thread called a garbage
 * vtable (0x43B94000) and wrote 0x00100B80 over guest memory within one or two
 * matches (runs C1, C2, C4; C3 with them kept: no crash). Test mode and the
 * local-lag equivalence test never hit it. Also: after the deciding KO the
 * result screen's transition read them back (test run h3). */
static bool g_render_drop = false;
static const Range kRenderOnly[] = { { 0x43D00000u, 0x00340000u }, { 0x444F9000u, 0x0006E000u } };
static inline bool render_page(uint32_t ea)
{
    if (!g_job_active || !g_render_drop) return false;
    for (const Range& r : kRenderOnly) if (ea - r.base < r.len) return true;
    return false;
}
static void job_pages_forget();
uint32_t state_job_pages()
{
    uint32_t n = 0;
    for (uint32_t i = 0; g_job_lines && i < g_job_pages; i++) n += g_job_lines[i] == ~0ull;
    return n;
}
bool excluded_page(uint32_t ea)
{
    if (job_page(ea) || render_page(ea)) return true;
    for (const Range& r : state_exclude_ranges()) if (ea >= r.base && ea < r.base + r.len) return true;
    for (const Range& r : g_exclude_dyn) if (ea >= r.base && ea < r.base + r.len) return true;
    return false;
}
bool state_add_exclude(uint32_t ea, uint32_t len)
{
    const uint32_t a = ea & ~0xFFFu, e = (ea + len + 0xFFFu) & ~0xFFFu;
    for (const Range& r : g_exclude_dyn) if (r.base == a && r.len == e - a) return false;
    g_exclude_dyn.push_back({ a, e - a });
    checkpoint_invalidate();
    return true;
}
bool hash_excluded_page(uint32_t ea)
{
    for (const Range& r : state_hash_exclude_ranges()) if (ea >= r.base && ea < r.base + r.len) return true;
    for (const Range& r : g_hash_exclude_dyn) if (ea >= r.base && ea < r.base + r.len) return true;
    return false;
}
void state_add_hash_exclude(uint32_t ea, uint32_t len) { g_hash_exclude_dyn.push_back({ ea, len }); }

/* Words inside the state that follow the wall clock, not the inputs: masked
 * out of the hash (still restored with their page). */
struct Mask { uint32_t ea, len; };
using Masks = ListOf<Mask>;
static Masks mask_ranges()
{
    static const Mask kMask[] = {
        { T5REG(0x106D4D90u, 0x18) },   /* vblank counter (vblank handler) + the copies present takes */
        { T5REG(0x106D4520u, 0xF0) },   /* render duration / GCM timestamp statistics */
        { T5REG(0x105320C4u, 0x04) },   /* vblank counter copies kept by side threads */
        { T5REG(0x10624720u, 0x30) },   /* frame duration statistics (microseconds, vblank counts) */
        { T5REG(0x1074F9F8u, 0x08) },   /* a timebase (mftb) stamp taken every frame */
        { 0x0F800008u, 0x04 },   /* CellGcmContextData.current: the FIFO write pointer */
        { T5REG(0x106D4A44u, 0x04) },   /* graphics object: flip/present pending flag (render handshake) */
        { T5REG(0x106D4BE0u, 0x10) },   /* vblank callback list lock: owner is the ticker thread at times */
        { T5REG(0x106CF0F8u, 0x10) },   /* the music stream object's +0x428..+0x437 (bnusCoreUpdateThread advances them; kKeepLive now) */
        { T5REG(0x1062E454u, 0x08) },   /* engine statistics (two floats following the frame time) */
        { T5REG(0x10053800u, 0x100) },  /* 15 objects' double-buffer index (1/2): follows the flip, not the sim */
        { 0x40049210u, 0x04 },   /* double-buffer selector (0x10/0x20): follows the flip */
    };
    return { kMask, sizeof kMask / sizeof kMask[0] };
}
static std::vector<Mask> g_mask_dyn;
void state_add_mask(uint32_t ea, uint32_t len) { g_mask_dyn.push_back({ ea, len }); }

/* ---- hash -------------------------------------------------------------------- */
static constexpr uint32_t kPages = 1u << 20;
static uint64_t* g_page_hash = nullptr;
static uint64_t  g_hash = 0;
static std::vector<void*> g_ww;
/* A second observer of the rollback watch. Save returned pages before any
 * reset/rollback exclusion discards them, including render and SPURS output. */
static uint64_t g_checkpoint_dirty[kPages / 64] = {};
static std::vector<void*> g_checkpoint_ww;
static void checkpoint_mark(uint32_t ea)
{
    if (g_checkpoint_on) g_checkpoint_dirty[ea >> 18] |= 1ull << ((ea >> 12) & 63);
}
static bool checkpoint_dirty(uint32_t ea)
{
    return (g_checkpoint_dirty[ea >> 18] & (1ull << ((ea >> 12) & 63))) != 0;
}

static inline uint64_t mix(uint64_t x) { x ^= x >> 31; x *= 0x9E3779B97F4A7C15ull; x ^= x >> 29; return x; }
static inline uint64_t weight(uint32_t pg) { return mix((uint64_t)pg * 0xD6E8FEB86659FD93ull + 1); }
uint64_t hash_page(uint32_t ea)
{
    const uint64_t* p = (const uint64_t*)(vm_base + ea);
    alignas(16) uint64_t tmp[512];
    for (const Mask& m : mask_ranges()) {
        if (m.ea >= ea && m.ea < ea + 0x1000) {
            if (p != tmp) { memcpy(tmp, p, 0x1000); p = tmp; }
            memset((uint8_t*)tmp + (m.ea - ea), 0, m.len);
        }
    }
    for (const Mask& m : g_mask_dyn) {
        if (m.ea >= ea && m.ea < ea + 0x1000) {
            if (p != tmp) { memcpy(tmp, p, 0x1000); p = tmp; }
            memset((uint8_t*)tmp + (m.ea - ea), 0, m.len);
        }
    }
    for (const Range& k : keep_live_ranges()) {   /* never restored: not part of the page's state */
        if (k.base >= ea + 0x1000u || k.base + k.len <= ea) continue;
        if (p != tmp) { memcpy(tmp, p, 0x1000); p = tmp; }
        const uint32_t a = std::max(k.base, ea) - ea, e = std::min(k.base + k.len, ea + 0x1000u) - ea;
        memset((uint8_t*)tmp + a, 0, e - a);
    }
    uint64_t h = 0x243F6A8885A308D3ull;
    for (int i = 0; i < 512; i++) { h ^= p[i]; h *= 0x9E3779B97F4A7C15ull; h ^= h >> 32; }
    return h;
}
uint64_t state_hash() { return g_hash; }

/* Canonical region identities parallel kGame. The variable-layout CRT prefix
 * is validated and serialized separately, with its mutable counter and math roles. */
static constexpr uint32_t kGameUS[] = {
    0x10099F24, 0x104CCDFC, 0x106D4D88, 0x10095168, 0x10053578,
    0x10076920, 0x1074F218, 0x1008E000, 0x1008EB80, 0x1008F0D0,
    0x10099600, 0x100A0900, 0x100A3B00
};
/* the netplay desync check's regions and skips (t5_hooks.cpp), kept in sync by hand */
static Ranges game_ranges()
{
    static const Range kGame[] = {
        { T5REG(0x10099F24u, 0x70) }, { T5REG(0x104CCDFCu, 0x40) }, { T5REG(0x106D4D88u, 0x8) }, { T5REG(0x10095168u, 0x9C0) }, { T5REG(0x10053578u, 0x4) },
        { T5REG(0x10076920u, 0x4) }, { T5REG(0x1074F218u, 0x10C) }, { T5REG(0x1008E000u, 0xB80) }, { T5REG(0x1008EB80u, 0x550) }, { T5REG(0x1008F0D0u, 0x2F30) }, { T5REG(0x10099600u, 0x600) }, { T5REG(0x100A0900u, 0x200) },
        { T5REG(0x100A3B00u, 0x300) },
    };
    static_assert(sizeof kGame / sizeof kGame[0] == sizeof kGameUS / sizeof kGameUS[0], "hash region identities");
    return { kGame, sizeof kGame / sizeof kGame[0] };
}
static Ranges game_skip_ranges()
{
    static const Range kGameSkip[] = {
        /* the C library rand() word (0x369228's state, from the TOC): consumed by a
         * side thread (0x1230AC -> 0x12CF34 -> 0x12C558, 8 call sites, ~7 calls per
         * frame on stage 24, a few on stage 18) at its own pace, so it can never
         * be part of the deterministic fight -- the netplay runs stayed in sync
         * while it diverged, and it was the only word behind every stage-specific
         * mismatch of the draw-cut test (docs/ROLLBACK.md section 12) */
        { T5REG(0x1074F218u, 4) },
        /* the stage id word, re-rolled from that rand() at the second round's
         * intro (frame 5726 of every l0/k150 run: 0x13 on one peer, 0x1A on the
         * other, nothing else differing for the rest of the match) */
        { T5REG(0x1008F088u, 4) },
        /* set at a match intro, different per peer, the fight unchanged (runs
         * m50c, m0c): +0x830 of each fighter block (a pointer into 0x10670000)
         * and a unit vector at 0x100A0A10 */
        { T5REG(0x10090030u, 4) }, { T5REG(0x10090900u, 4) }, { T5REG(0x100A0A00u, 0x80) },
        /* the same pointer in the third and fourth 0x8D0 block, and twenty heap
         * pointers at 0x10091AB8: pool addresses the animation update takes at a
         * match intro; they differ in plain lockstep too (rollback10 e1lock) */
        { T5REG(0x100911D0u, 4) }, { T5REG(0x10091AA0u, 4) }, { T5REG(0x10091AB8u, 0x50) },
        /* (0x1008F0C4, the scene's LCG, is hashed since desync hunt 2 -- t5_hooks.cpp) */
        { T5REG(0x1008F0D0u, 4) }, { T5REG(0x1008FF00u, 0xC) }, { T5REG(0x1008FFB0u, 0xC) }, { T5REG(0x1008FFF0u, 0xC) },
        { T5REG(0x100901B4u, 4) }, { T5REG(0x100901E0u, 4) }, { T5REG(0x10090314u, 4) }, { T5REG(0x10090870u, 8) },
        { T5REG(0x10090A84u, 4) }, { T5REG(0x10090AB0u, 4) }, { T5REG(0x10090BE4u, 4) }, { T5REG(0x10091140u, 8) },
        /* camera state, different between two PCs for 100 frames about 20 s into a
         * match (fight-polish) and for 21 frames from a KO camera (cross-cpu; in
         * lockstep too, more often under rollback); the fight unchanged
         * (t5_hooks.cpp kDefaultHashSkip) */
        { T5REG(0x10099730u, 0x1F0) }, { T5REG(0x10099920u, 0x1F0) }, { T5REG(0x10090708u, 8) }, { T5REG(0x10090FD8u, 8) },
        /* the renderer's current projection record (type, near, far, aspect,
         * off-centre frustum): written only by the projection setters in render
         * passes -- in a fight last by the stage-27 shadow pass -- and read by no
         * game code (access trace; t5_hooks.cpp kDefaultHashSkip) */
        { T5REG(0x100996B4u, 0x24) },
        /* (the fighters' side flags 0x10090202/03 and 0x10090AD2/D3, decided from
         * the camera words above, stay in: they are gameplay -- t5_hooks.cpp) */
    };
    return { kGameSkip, sizeof kGameSkip / sizeof kGameSkip[0] };
}
/* T5_RB_HASH_FULL=1 (tests, desync hunt): the gameplay hash and the desync
 * dumps take the regions whole, without kGameSkip -- the words left out as
 * cosmetic show up too, so a run can tell when they part (they may feed back
 * into the fight: docs/NETPLAY.md "Desync hunt"). Both peers must agree on it. */
static bool hash_full()
{
    static int f = -1;
    if (f < 0) { const char* e = getenv("T5_RB_HASH_FULL"); f = e && *e == '1'; }
    return f != 0;
}
static bool g_cross_program_hash = false;
static uint32_t g_cross_unresolved = 0;
uint32_t state_cross_program_unresolved() { return g_cross_unresolved; }
void state_set_cross_program_hash(bool on) { g_cross_program_hash = on; }
uint32_t state_game_bytes(uint8_t* out, uint32_t cap)
{
    g_cross_unresolved = 0;
    uint32_t n = 0;
    for (size_t i = 0; i < game_ranges().size(); ++i) {
        if (g_cross_program_hash && kGameUS[i] == T5_US(0x1008E000)) continue;
        const Range& r = game_ranges()[i];
        if (r.len > cap - n) { if (g_cross_program_hash) ++g_cross_unresolved; break; }
        memcpy(out + n, vm_base + r.base, r.len);
        if (!hash_full()) for (const Range& k : game_skip_ranges()) {
            const uint32_t a = std::max(k.base, r.base), e = std::min(k.base + k.len, r.base + r.len);
            for (uint32_t x = a; x < e; x++) out[n + (x - r.base)] = 0;
        }
        if (g_cross_program_hash) g_cross_unresolved += np::cross_hash::canonicalize(kGameUS[i], r.base, out + n, r.len);
        n += r.len;
    }
    if (g_cross_program_hash) {
        const uint32_t root = np::cross_hash::read_be(vm_base + T5A(0x1008EBA0));
        if (root && !np::cross_hash::valid_control_pointer(root)) {
            ++g_cross_unresolved;
        } else if (cap - n >= 16) {
            np::cross_hash::append_control_state(root ? vm_base + root : nullptr, out + n);
            n += 16;
        } else {
            ++g_cross_unresolved;  /* never accept a truncated canonical payload */
        }
    }
    if (g_cross_program_hash) {
        const auto first = np::cross_hash::first_block::append(vm_base, out + n, cap - n);
        g_cross_unresolved += first.unresolved;
        n += first.bytes;
    }
    return n;
}
uint64_t state_game_hash()
{
    uint64_t h = 1469598103934665603ull;
    static uint8_t buf[0x6000];
    const uint32_t n = state_game_bytes(buf, sizeof buf);
    for (uint32_t i = 0; i < n; ++i) { h ^= buf[i]; h *= 1099511628211ull; }
    return h;
}
std::string state_game_layout(uint32_t bytes, uint64_t hash)
{
    char text[384];
    snprintf(text, sizeof text, "{\"schema\":1,\"program\":%u,\"mixed\":%s,\"unresolved_state_items\":%u,\"hash\":\"%016llx\",\"ranges\":[",
             (unsigned)t5game::game(), g_cross_program_hash ? "true" : "false", g_cross_unresolved, (unsigned long long)hash);
    std::string out = text;
    uint32_t off = 0;
    auto range = [&](uint32_t actual, uint32_t us, uint32_t length, const char* extra = "") {
        snprintf(text, sizeof text, "%s{\"offset\":%u,\"address\":%u,\"length\":%u,\"us_address\":%u,\"us_length\":%u%s}",
                 off ? "," : "", off, actual, length, us, length, extra);
        out += text; off += length;
    };
    for (size_t i = 0; i < game_ranges().size(); ++i) {
        if (g_cross_program_hash && kGameUS[i] == T5_US(0x1008E000)) continue;
        range(game_ranges()[i].base, kGameUS[i], game_ranges()[i].len);
    }
    if (g_cross_program_hash) {
        const uint32_t root = np::cross_hash::read_be(vm_base + T5A(0x1008EBA0));
        range(root ? root + 0x18u : 0, T5_US(0x1008EBA0), 16, ",\"dynamic\":true,\"root_us\":269020064,\"object_offset\":24");
        using namespace np::cross_hash::first_block;
        if (bytes == off + kBytes) {
            const bool eu = t5game::game() == t5game::Game::EU_ONLINE;
            char extra[96];
            snprintf(extra, sizeof extra, ",\"semantic\":\"validated-crt\",\"guard_length\":%u", eu ? kEULength : kUSLength);
            range(eu ? kEUBase : kUSBase, kUSBase, 4, extra);
            range(eu ? kEUBase + 0x1A8u : kUSBase + 0x1B0u, kUSBase + 0x1B0u, 4);
            for (const auto& math : kMathRanges) range(eu ? math.eu : math.us, math.us, math.len);
        }
    }
    out += "],\"skips\":[";
    if (!hash_full()) for (size_t i = 0; i < game_skip_ranges().size(); ++i) {
        snprintf(text, sizeof text, "%s{\"address\":%u,\"length\":%u}", i ? "," : "", game_skip_ranges()[i].base, game_skip_ranges()[i].len);
        out += text;
    }
    snprintf(text, sizeof text, "],\"bytes\":%u}\n", bytes); out += text;
    return out;
}
uint64_t state_page_hash(uint32_t ea) { return g_page_hash ? g_page_hash[ea >> 12] : 0; }

void state_pages(std::vector<uint64_t>& rec)
{
    rec.clear();
    for (const Range& r : state_save_ranges())
        for (uint32_t ea = r.base; ea < r.base + r.len; ea += 0x1000) {
            rec.push_back((uint64_t)ea | (excluded_page(ea) ? 1u : 0u));
            rec.push_back(hash_page(ea));
        }
}

uint32_t state_pages_write(void* file)
{
    std::vector<uint64_t> rec;
    state_pages(rec);
    fwrite(rec.data(), sizeof(uint64_t), rec.size(), (FILE*)file);
    return (uint32_t)(rec.size() / 2);
}

void state_hash_full()
{
    g_hash = 0;
    for (const Range& r : state_save_ranges())
        for (uint32_t ea = r.base; ea < r.base + r.len; ea += 0x1000) {
            uint32_t pg = ea >> 12;
            if (excluded_page(ea) || hash_excluded_page(ea)) { g_page_hash[pg] = 0; continue; }
            g_page_hash[pg] = hash_page(ea);
            g_hash += g_page_hash[pg] * weight(pg);
        }
}

/* ---- shadow + undo ring --------------------------------------------------------- */
static uint8_t* g_shadow = nullptr;
static size_t   g_shadow_size = 0;
const uint8_t* state_shadow(uint32_t ea)
{
    if (!g_shadow) return nullptr;
    size_t off = 0;
    for (const Range& r : state_save_ranges()) {
        if (ea >= r.base && ea < r.base + r.len) return g_shadow + off + (ea - r.base);
        off += r.len;
    }
    return nullptr;
}
static inline uint8_t* shadow_rw(uint32_t ea) { return (uint8_t*)state_shadow(ea); }

/* Ring of page pre-images. An undo entry is (ea, the page's hash before the
 * frame, the pre-image); frame f's entries are contiguous in the ring. */
struct Entry { uint32_t ea; uint64_t hash; };
static constexpr uint32_t kRingPages = 24576;        /* 96 MB: ~30 fight frames of 700 dirty pages */
static constexpr uint32_t kLogFrames = 64;
static Entry*   g_ent = nullptr;                     /* kRingPages entries */
static uint8_t* g_pages = nullptr;                   /* kRingPages * 4 KB */
static uint32_t g_ring_pos = 0;                      /* next free ring slot */
struct Log { uint32_t tag; uint32_t start, count; }; /* tag = frame + 1 */
static Log g_log[kLogFrames];
static uint32_t g_newest = 0;                         /* frame + 1 of the newest log */
static bool g_ready = false;

/* The ring is written sequentially, so the slot about to be reused can only
 * belong to the oldest log still alive: drop logs from the oldest end until
 * the slot is free. O(1) amortised. */
static uint32_t g_oldest = 0;                         /* frame + 1 of the oldest log that may still be alive, 0 = none */
static void ring_reclaim(uint32_t slot)
{
    while (g_oldest && g_oldest < g_newest) {
        Log& l = g_log[(g_oldest - 1) % kLogFrames];
        if (l.tag != g_oldest) { g_oldest++; continue; }   /* already dropped */
        const uint32_t d = (slot + kRingPages - l.start) % kRingPages;
        if (d >= l.count) break;                             /* the slot is outside the oldest log: free */
        l.tag = 0; g_oldest++;
    }
}

void state_init()
{
    if (g_ready) return;
    checkpoint_invalidate();
    /* T5_RB_EXCLUDE=addr:len,... (hex): more regions left out of the rollback state */
    if (const char* e = getenv("T5_RB_EXCLUDE")) {
        const char* q = e;
        while (*q) {
            char* z; uint32_t a = (uint32_t)strtoul(q, &z, 16); if (z == q || *z != ':') break; q = z + 1;
            uint32_t l = (uint32_t)strtoul(q, &z, 16); if (z == q) break; q = z;
            if (state_add_exclude(a, l)) fprintf(stderr, "[rb] state: T5_RB_EXCLUDE %08X+%X left out of the rollback state\n", a, l);
            while (*q == ',') q++;
        }
    }
    {   const char* e = getenv("T5_RB_JOB_PAGES");
        const char* r = getenv("T5_RB_RENDER_STATE");
        g_render_drop = r && !strcmp(r, "drop");
        if (!(e && !strcmp(e, "keep"))) {
            g_job_lines = spurs_job_put_lines(&g_job_base, &g_job_pages);
            spurs_job_put_reset();
            spurs_job_put_track(1);
        }
        note("state: while a match is fought, render output is left out of the rollback state: %s%s%s "
             "(T5_RB_JOB_PAGES=keep keeps them in; T5_RB_RENDER_STATE=drop also drops the draw lists: unsafe, tests only)",
             g_job_lines ? "the pages the SPURS jobs fill (vertex skinning)" : "",
             g_job_lines && g_render_drop ? ", " : "", g_render_drop ? "the draw lists and the render scratch" : "");
    }
    g_page_hash = (uint64_t*)calloc(kPages, sizeof(uint64_t));
    g_ww.resize(1u << 16);
    g_shadow_size = 0;
    for (const Range& r : state_save_ranges()) g_shadow_size += r.len;
    g_shadow = (uint8_t*)VirtualAlloc(nullptr, g_shadow_size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    g_ent = (Entry*)calloc(kRingPages, sizeof(Entry));
    g_pages = (uint8_t*)VirtualAlloc(nullptr, (size_t)kRingPages * 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    LARGE_INTEGER f, a, b; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&a);
    size_t off = 0;
    PumpHold hold;
    for (const Range& r : state_save_ranges()) { memcpy(g_shadow + off, vm_base + r.base, r.len); off += r.len; }
    /* the pages dirtied before now are of no interest: reset the watch */
    for (const Range& r : state_save_ranges()) t5p_write_watch_reset(vm_base + r.base, r.len);
    state_hash_full();
    QueryPerformanceCounter(&b);
    memset(g_log, 0, sizeof g_log);
    g_ring_pos = 0; g_newest = 0; g_oldest = 0;
    g_ready = true;
    note("state: %zu MB shadow + %u-page undo ring (%u MB) ready in %.1f ms, hash %016llX", g_shadow_size >> 20,
         kRingPages, kRingPages >> 8, 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)f.QuadPart,
         (unsigned long long)g_hash);
}
bool state_ready() { return g_ready; }

/* Patch-0034 era (latency branch): the per-page hash of the whole state set is
 * only read by the test mode ("restore faithful", per-page diffs); the netplay
 * loop compares the gameplay hash. state_set_page_hashing(false) skips it
 * (a third of a commit). */
static bool g_page_hashing = true;
void state_set_page_hashing(bool on) { g_page_hashing = on; }
/* where the commit time goes (state_commit_stats, the loop's report) */
static double g_cs_ww_ms = 0, g_cs_copy_ms = 0, g_cs_total_ms = 0;
static uint64_t g_cs_commits = 0, g_cs_pages = 0, g_cs_range_pages[8] = {}, g_cs_heap[3] = {};
void state_commit_stats(char* out, size_t cap, bool reset)
{
    const double n = g_cs_commits ? (double)g_cs_commits : 1.0;
    int k = snprintf(out, cap, "%llu commits: %.2f ms each (write watch %.2f, page copies %.2f), %.0f pages each (",
                     (unsigned long long)g_cs_commits, g_cs_total_ms / n, g_cs_ww_ms / n, g_cs_copy_ms / n, (double)g_cs_pages / n);
    for (size_t i = 0; i < state_save_ranges().size() && k > 0 && (size_t)k < cap; i++)
        k += snprintf(out + k, cap - (size_t)k, "%s%08X %.0f", i ? ", " : "", state_save_ranges()[i].base, (double)g_cs_range_pages[i] / n);
    if (k > 0 && (size_t)k < cap)
        snprintf(out + k, cap - (size_t)k, "; of the heap: GCM FIFO %.0f, draw lists %.0f, render scratch %.0f)",
                 (double)g_cs_heap[0] / n, (double)g_cs_heap[1] / n, (double)g_cs_heap[2] / n);
    if (reset) { g_cs_ww_ms = g_cs_copy_ms = g_cs_total_ms = 0; g_cs_commits = g_cs_pages = 0; memset(g_cs_range_pages, 0, sizeof g_cs_range_pages); memset(g_cs_heap, 0, sizeof g_cs_heap); }
}

static void job_gate();
uint32_t state_commit(uint32_t f, void (*on_page)(uint32_t, uint64_t), double* ms)
{
    job_gate();
    PumpHold hold;
    LARGE_INTEGER q, a, b; QueryPerformanceFrequency(&q); QueryPerformanceCounter(&a);
    uint32_t n = 0;
    LONGLONG ww_ticks = 0;
    Log* lg = nullptr;
    if (f > 0) {
        lg = &g_log[(f - 1) % kLogFrames];
        /* a second commit at the same boundary (the netplay loop commits early,
         * in the time the frame waits for its vblank, and again at the
         * boundary for what was written since) adds to the same log; a restore
         * takes each page's first entry, so the earlier pre-image wins */
        const bool append = lg->tag == f && (lg->start + lg->count) % kRingPages == g_ring_pos;
        if (!append) {
            if (lg->tag) { /* the slot in the frame table is reused: that log is gone */ lg->tag = 0; }
            lg->tag = f; lg->start = g_ring_pos; lg->count = 0;
        }
        g_newest = f;
        if (!g_oldest) g_oldest = f;
        if (g_oldest + kLogFrames <= g_newest) g_oldest = g_newest - kLogFrames + 1;
    }
    for (size_t ri = 0; ri < state_save_ranges().size(); ri++) {
        const Range& r = state_save_ranges()[ri];
        for (uint64_t off = 0; off < r.len; off += (64ull << 20)) {
            uint64_t len = std::min<uint64_t>(64ull << 20, r.len - off);
            uintptr_t count = g_ww.size();
            uint32_t gran = 0;
            LARGE_INTEGER w0, w1; QueryPerformanceCounter(&w0);
            if (t5p_write_watch(1, vm_base + r.base + off, (size_t)len, g_ww.data(), &count, &gran) != 0) {
                checkpoint_invalidate();
                note("GetWriteWatch failed (%lu) -- PS3_VM_WRITE_WATCH=1 missing?", (unsigned long)GetLastError());
                return 0;
            }
            QueryPerformanceCounter(&w1); ww_ticks += w1.QuadPart - w0.QuadPart;
            g_cs_range_pages[ri] += count;
            for (ULONG_PTR i = 0; i < count; i++) {
                const uint32_t ea = (uint32_t)((uint8_t*)g_ww[i] - vm_base);
                checkpoint_mark(ea);
                if (ea - 0x40100000u < 0x400000u) g_cs_heap[0]++;          /* stats: render-only parts of the heap */
                else if (ea - 0x43D00000u < 0x340000u) g_cs_heap[1]++;
                else if (ea - 0x444F9000u < 0x6E000u) g_cs_heap[2]++;
                if (excluded_page(ea)) continue;
                const uint32_t pg = ea >> 12;
                const bool hashed = !hash_excluded_page(ea);
                uint8_t* sh = shadow_rw(ea);
                if (lg) {
                    /* pre-image + old hash into the ring; the slot's previous owner is gone */
                    const uint32_t slot = g_ring_pos;
                    ring_reclaim(slot);
                    g_ent[slot] = { ea, g_page_hash[pg] };
                    memcpy(g_pages + (size_t)slot * 0x1000, sh, 0x1000);
                    g_ring_pos = (g_ring_pos + 1) % kRingPages;
                    lg->count++;
                    if (lg->count >= kRingPages - 1) {
                        // The watch was reset for the whole chunk. Pages after
                        // this entry won't reach checkpoint_mark().
                        checkpoint_invalidate();
                        note("undo ring full in one frame"); break;
                    }
                }
                memcpy(sh, vm_base + ea, 0x1000);
                if (hashed && g_page_hashing) {
                    const uint64_t h = hash_page(ea);
                    g_hash += (h - g_page_hash[pg]) * weight(pg);
                    g_page_hash[pg] = h;
                    if (on_page) on_page(ea, h);
                }
                n++;
            }
        }
    }
    QueryPerformanceCounter(&b);
    if (ms) *ms = 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)q.QuadPart;
    g_cs_commits++; g_cs_pages += n;
    g_cs_total_ms += 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)q.QuadPart;
    g_cs_ww_ms += 1000.0 * (double)ww_ticks / (double)q.QuadPart;
    g_cs_copy_ms += 1000.0 * (double)(b.QuadPart - a.QuadPart - ww_ticks) / (double)q.QuadPart;
    return n;
}

bool state_reachable(uint32_t to)
{
    if (!g_newest || to >= g_newest) return false;
    for (uint32_t f = g_newest - 1; ; f--) {
        if (g_log[f % kLogFrames].tag != f + 1) return false;
        if (f == to) return true;
    }
}
uint32_t state_oldest_frame()
{
    uint32_t oldest = g_newest;   /* frame + 1 */
    for (const Log& l : g_log) if (l.tag && l.tag < oldest) oldest = l.tag;
    /* the boundary of frame (tag - 1) is reachable through that log */
    return oldest ? oldest - 1 : 0;
}
/* A persistent game's next session counts its frames from 0 again: the undo
 * logs of the last one go, and the shadow takes in what changed since its last
 * commit (state_commit(0) records no log). */
void state_reset()
{
    checkpoint_invalidate();
    if (!g_ready) return;
    job_pages_forget();
    g_job_active = false; g_job_spent = false;
    memset(g_log, 0, sizeof g_log);
    g_ring_pos = 0; g_newest = 0; g_oldest = 0;
    state_commit(0, nullptr, nullptr);
}

/* Forget the job-filled pages: the shadow takes their current content first
 * (they were not committed while left out), then they count as state again
 * until the jobs fill them anew. */
static void job_pages_forget()
{
    if (!g_shadow) return;
    if (!g_job_active) { if (g_job_lines) spurs_job_put_reset(); return; }
    PumpHold hold;
    uint32_t n = 0;
    for (uint32_t i = 0; g_job_lines && i < g_job_pages; i++) {
        if (g_job_lines[i] != ~0ull) continue;
        const uint32_t ea = g_job_base + (i << 12);
        if (uint8_t* sh = shadow_rw(ea)) { memcpy(sh, vm_base + ea, 0x1000); n++; }
    }
    if (g_render_drop)
        for (const Range& r : kRenderOnly)
            if (uint8_t* sh = shadow_rw(r.base)) memcpy(sh, vm_base + r.base, r.len);
    if (g_job_lines) spurs_job_put_reset();
    (void)n;
}
/* Only while a match is fought (game phase 17, the match not decided): what
 * the heap holds around a fight -- the intro's loads, the result screen, the
 * win pose -- may take the skinning buffers' place (test run g1: the result
 * screen's records at 0x1008E690 came out different after a restore once
 * pages were left out past the deciding KO). Leaving the fight forgets the
 * pages (the shadow takes them in again); entering it starts a new record. */
static void job_gate()
{
    if (!g_job_lines && !g_render_drop) return;
    uint32_t ph; memcpy(&ph, vm_base + T5A(0x1008F070u), 4);
    const bool fight = _byteswap_ulong(ph) == 17 && vm_base[T5A(0x1008EBD5u)] == 0 && !g_job_spent;
    if (fight == g_job_active) return;
    if (fight) { if (g_job_lines) spurs_job_put_reset(); g_job_active = true; }
    else {
        const uint32_t n = state_job_pages();
        job_pages_forget(); g_job_active = false;
        if (vm_base[T5A(0x1008EBD5u)] != 0) g_job_spent = true;   /* decided (a round end only pauses it) */
        static int notes = 0;
        if (notes++ < 8) note("state: the fight is over (phase %u, decided %u): the %u job-filled pages are state again until the next barrier",
                              _byteswap_ulong(ph), vm_base[T5A(0x1008EBD5u)], n);
    }
}
void state_drop_logs()
{
    for (Log& l : g_log) l.tag = 0;
    g_oldest = g_newest;
    job_pages_forget();
    g_job_active = false; g_job_spent = false;   /* a barrier: the next fight starts a new record */
}
uint32_t state_log_pages(uint32_t f)
{
    const Log& l = g_log[f % kLogFrames];
    return l.tag == f + 1 ? l.count : 0;
}

/* Words whose live value survives a restore: the title's CellGcmContextData
 * (begin, end, current, callback). With the command ring out of the state the
 * write position must keep going forward, or a re-simulated frame would write
 * its commands into ring space the walker has consumed and the live frame
 * after it would flush a put behind the walker's get. */
static const Range kKeepWords[] = { { 0x0F800000u, 0x10u } };

/* A page's content at the restore point, written back around its kKeepLive bytes. */
static void restore_page(uint32_t ea, const uint8_t* src)
{
    uint32_t pos = 0;
    for (const Range& k : keep_live_ranges()) {
        if (k.base >= ea + 0x1000u || k.base + k.len <= ea) continue;
        const uint32_t a = std::max(k.base, ea) - ea, e = std::min(k.base + k.len, ea + 0x1000u) - ea;
        if (a > pos) memcpy(vm_base + ea + pos, src + pos, a - pos);
        pos = std::max(pos, e);
    }
    if (pos < 0x1000u) memcpy(vm_base + ea + pos, src + pos, 0x1000u - pos);
}

/* what the restores copied (state_restore_stats, the loop's report) */
static uint64_t g_rs_pages[3] = {}, g_rs_count = 0;
void state_restore_stats(char* out, size_t cap, bool reset)
{
    const double n = g_rs_count ? (double)g_rs_count : 1.0;
    snprintf(out, cap, "%llu restores: %.0f pages each (draw lists %.0f, render scratch %.0f, the rest %.0f)",
             (unsigned long long)g_rs_count, (double)(g_rs_pages[0] + g_rs_pages[1] + g_rs_pages[2]) / n,
             (double)g_rs_pages[1] / n, (double)g_rs_pages[2] / n, (double)g_rs_pages[0] / n);
    if (reset) { memset(g_rs_pages, 0, sizeof g_rs_pages); g_rs_count = 0; }
}
static bool state_rollback_(uint32_t to, uint32_t* pages, double* ms, bool lazy);
bool state_rollback(uint32_t to, uint32_t* pages, double* ms) { return state_rollback_(to, pages, ms, false); }
bool state_rollback_lazy(uint32_t to, uint32_t* pages, double* ms) { return state_rollback_(to, pages, ms, !g_page_hashing); }
void state_refresh(double* ms) { state_commit(0, nullptr, ms); }
static bool state_rollback_(uint32_t to, uint32_t* pages, double* ms, bool lazy)
{
    PumpHold hold;
    uint8_t keep[sizeof kKeepWords / sizeof kKeepWords[0]][0x10];
    for (size_t i = 0; i < sizeof kKeepWords / sizeof kKeepWords[0]; i++) memcpy(keep[i], vm_base + kKeepWords[i].base, kKeepWords[i].len);
    LARGE_INTEGER q, a, b; QueryPerformanceFrequency(&q); QueryPerformanceCounter(&a);
    if (!g_newest || to >= g_newest) return false;
    /* every log from the newest (frame g_newest-1) down to frame `to` must be present */
    for (uint32_t f = g_newest - 1; ; f--) {
        if (g_log[f % kLogFrames].tag != f + 1) return false;
        if (f == to) break;
    }
    checkpoint_invalidate();
    /* Oldest log first, each page once: a page's content at boundary `to` is
     * the pre-image in the oldest log (from `to` on) that has it -- the same
     * result as applying every log newest-first, without copying the pages
     * written in several of the frames again for each (the hot set of a fight
     * frame is most of a frame's ~600 pages: a 3-frame rollback restored
     * ~1 800 copies, now ~700). */
    static uint64_t* seen = (uint64_t*)calloc(kPages / 64, sizeof(uint64_t));
    static std::vector<uint32_t> touched;
    touched.clear();
    uint32_t n = 0;
    for (uint32_t f = to; f < g_newest; f++) {
        const Log& l = g_log[f % kLogFrames];
        for (uint32_t i = 0; i < l.count; i++) {
            const uint32_t slot = (l.start + i) % kRingPages;
            const Entry& e = g_ent[slot];
            const uint32_t pg = e.ea >> 12;
            uint64_t& w = seen[pg >> 6];
            const uint64_t bit = 1ull << (pg & 63);
            if (w & bit) continue;
            w |= bit;
            touched.push_back(pg);
            if (job_page(e.ea) || render_page(e.ea)) continue;   /* render output left out of the state since it was logged */
            const uint8_t* src = g_pages + (size_t)slot * 0x1000;
            if (e.ea - 0x43D00000u < 0x340000u) g_rs_pages[1]++;        /* stats: render-only parts of the heap */
            else if (e.ea - 0x444F9000u < 0x6E000u) g_rs_pages[2]++;
            else g_rs_pages[0]++;
            restore_page(e.ea, src);
            if (!lazy) memcpy(shadow_rw(e.ea), src, 0x1000);   /* lazy: the page stays dirty, the refresh copies it */
            if (g_page_hashing && !hash_excluded_page(e.ea)) { g_hash += (e.hash - g_page_hash[pg]) * weight(pg); g_page_hash[pg] = e.hash; }
            n++;
        }
    }
    /* T5_RB_RESTORE_DUMP=N: the pages of the first N restores, by 64 KB block (diagnostics) */
    static int dump_left = -1;
    if (dump_left < 0) { const char* e = getenv("T5_RB_RESTORE_DUMP"); dump_left = e ? atoi(e) : 0; }
    if (dump_left > 0) {
        dump_left--;
        std::vector<uint32_t> v(touched.begin(), touched.end());
        std::sort(v.begin(), v.end());
        std::string line; char t[32];
        for (size_t i = 0; i < v.size();) {
            size_t j = i; while (j < v.size() && (v[j] >> 4) == (v[i] >> 4)) j++;
            snprintf(t, sizeof t, " %08X:%u", (v[i] >> 4) << 16, (unsigned)(j - i)); line += t; i = j;
        }
        logline("D restore to %u: %zu pages by 64 KB block:%s", to, v.size(), line.c_str());
    }
    for (uint32_t pg : touched) seen[pg >> 6] = 0;
    g_rs_count++;
    /* the logs above `to` describe frames that will be re-simulated: drop them
     * and hand their ring slots back (the ring position returns to the start
     * of frame `to`'s log) */
    g_ring_pos = g_log[to % kLogFrames].start;
    for (uint32_t f = to; f < g_newest; f++) g_log[f % kLogFrames].tag = 0;
    g_newest = to;   /* the next commit (at the boundary of to+1) records frame `to` */
    if (g_oldest > to) g_oldest = to;
    for (size_t i = 0; i < sizeof kKeepWords / sizeof kKeepWords[0]; i++) {
        memcpy(vm_base + kKeepWords[i].base, keep[i], kKeepWords[i].len);
        if (uint8_t* sh = shadow_rw(kKeepWords[i].base); sh && !lazy) memcpy(sh, keep[i], kKeepWords[i].len);
    }
    /* our own writes must not count as the next frame's dirt -- unless lazy:
     * then they must, so the refresh brings the shadow to them */
    if (!lazy) for (const Range& r : state_save_ranges()) t5p_write_watch_reset(vm_base + r.base, r.len);
    QueryPerformanceCounter(&b);
    if (pages) *pages = n;
    if (ms) *ms = 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)q.QuadPart;
    return true;
}

/* The portable checkpoint deliberately stores addresses, never host pointers.
 * A sorted complete page table validates both the state map and exclusions
 * before any byte is restored. Job output is included even while the undo
 * logger omits it: its meaning can change across a loading barrier. */
static bool checkpoint_excluded(uint32_t ea)
{
    for (const Range& r : state_exclude_ranges()) if (ea >= r.base && ea - r.base < r.len) return true;
    for (const Range& r : g_exclude_dyn) if (ea >= r.base && ea - r.base < r.len) return true;
    return false;
}
static void checkpoint_u32(std::vector<uint8_t>& b, uint32_t v)
{
    for (int i = 0; i < 4; ++i) b.push_back((uint8_t)(v >> (8 * i)));
}
static uint32_t checkpoint_get(const uint8_t* p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
size_t state_capture_size()
{
    size_t n = 12 + g_exclude_dyn.size() * 8;
    for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000)
        if (!checkpoint_excluded(r.base + off)) n += 0x1004;
    return n;
}
bool state_capture_append(std::vector<uint8_t>* out)
{
    if (!out) return false;
    PumpHold hold;
    if (!hold.held) return false;
    auto& b = *out;
    const size_t begin = b.size();
    /* The enclosing replay writer normally supplied a prepared allocation.
     * Avoid another full page-map scan when its spare capacity already covers
     * the upper bound; cold callers reserve the exact size instead. */
    size_t upper = 12 + g_exclude_dyn.size() * 8;
    for (const Range& r : state_save_ranges()) upper += (size_t)(r.len >> 12) * 0x1004;
    if (b.capacity() - b.size() < upper) b.reserve(begin + state_capture_size());
    b.insert(b.end(), { 'T', '5', 'S', '2' });
    checkpoint_u32(b, 0);
    checkpoint_u32(b, (uint32_t)g_exclude_dyn.size());
    for (const Range& r : g_exclude_dyn) { checkpoint_u32(b, r.base); checkpoint_u32(b, r.len); }
    uint32_t count = 0;
    for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
        const uint32_t ea = r.base + off;
        if (checkpoint_excluded(ea)) continue;
        checkpoint_u32(b, ea);
        b.insert(b.end(), vm_base + ea, vm_base + ea + 0x1000);
        ++count;
    }
    for (int i = 0; i < 4; ++i) b[begin + 4 + i] = (uint8_t)(count >> (8 * i));
    return true;
}
bool state_capture(std::vector<uint8_t>* out)
{
    if (!out) return false;
    out->clear();
    return state_capture_append(out);
}
bool state_capture_at(std::vector<uint8_t>* out, size_t offset)
{
    if (!out || offset > out->size()) return false;
    const size_t bytes = state_capture_size();
    if (bytes > out->max_size() - offset) return false;
    const size_t end = offset + bytes;
    if (out->size() < end) out->resize(end);
    PumpHold hold;
    if (!hold.held) return false;
    uint8_t* p = out->data() + offset;
    auto put = [&p](uint32_t v) {
        p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8);
        p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); p += 4;
    };
    memcpy(p, "T5S2", 4); p += 4;
    put(0); put((uint32_t)g_exclude_dyn.size());
    for (const Range& r : g_exclude_dyn) { put(r.base); put(r.len); }
    uint32_t count = 0;
    for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
        const uint32_t ea = r.base + off;
        if (checkpoint_excluded(ea)) continue;
        put(ea); rv::checkpoint_copy(p, vm_base + ea, 0x1000); p += 0x1000; ++count;
    }
    rv::checkpoint_copy_fence();
    p = out->data() + offset + 4; put(count);
    out->resize(end);
    return true;
}

void state_checkpoint_begin(bool shared_rollback_watch)
{
    g_checkpoint_on = true;
    g_checkpoint_shared = shared_rollback_watch;
    g_checkpoint_full = true;
    memset(g_checkpoint_dirty, 0, sizeof g_checkpoint_dirty);
    g_checkpoint_ww.resize(1u << 16);
}

static bool checkpoint_watch_now()
{
    for (const Range& r : state_save_ranges()) for (uint64_t off = 0; off < r.len; off += (64ull << 20)) {
        const size_t len = (size_t)std::min<uint64_t>(64ull << 20, r.len - off);
        uintptr_t count = g_checkpoint_ww.size();
        uint32_t gran = 0;
        if (t5p_write_watch(g_checkpoint_shared ? 0 : 1, vm_base + r.base + off, len, g_checkpoint_ww.data(), &count, &gran) != 0 ||
            gran != 0x1000 || count > g_checkpoint_ww.size()) return false;
        for (uintptr_t i = 0; i < count; ++i)
            checkpoint_mark((uint32_t)((uint8_t*)g_checkpoint_ww[i] - vm_base));
    }
    return true;
}

bool state_checkpoint_capture_at(std::vector<uint8_t>* out, size_t offset)
{
    if (!g_checkpoint_on) return state_capture_at(out, offset);
    if (!out || offset > out->size()) { checkpoint_invalidate(); return false; }
    PumpHold hold;
    if (!hold.held) { checkpoint_invalidate(); return false; }
    /* Never reset the rollback logger's shared watch. Lockstep owns its
     * watch: collect and reset together BEFORE copying, even for a full
     * image, so writes during the copy remain visible next time. */
    const bool watched = (g_checkpoint_shared && g_checkpoint_full) || checkpoint_watch_now();
    const bool full = g_checkpoint_full || !watched;
    g_checkpoint_full = true; // Any failure after consuming the watch needs a new base.
    uint32_t count = 0;
    for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
        const uint32_t ea = r.base + off;
        if ((full || checkpoint_dirty(ea)) && !checkpoint_excluded(ea)) ++count;
    }
    const size_t bytes = 12 + g_exclude_dyn.size() * 8 + (size_t)count * 0x1004;
    if (bytes > out->max_size() - offset) { checkpoint_invalidate(); return false; }
    const size_t end = offset + bytes;
    const bool initialized = out->size() >= end;
    if (initialized) {
        uint8_t* p = out->data() + offset;
        auto put = [&p](uint32_t v) {
            p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8);
            p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); p += 4;
        };
        memcpy(p, full ? "T5S2" : "T5D2", 4); p += 4;
        put(count); put((uint32_t)g_exclude_dyn.size());
        for (const Range& r : g_exclude_dyn) { put(r.base); put(r.len); }
        for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
            const uint32_t ea = r.base + off;
            if ((!full && !checkpoint_dirty(ea)) || checkpoint_excluded(ea)) continue;
            put(ea);
            if (full) rv::checkpoint_copy(p, vm_base + ea, 0x1000);
            else memcpy(p, vm_base + ea, 0x1000);
            p += 0x1000;
        }
        if (full) rv::checkpoint_copy_fence();
        out->resize(end);
    } else {
        /* A larger delta or a forced full state may follow a short delta.
         * Append into existing capacity instead of zero-filling it first. */
        out->resize(offset);
        out->reserve(end);
        if (full) out->insert(out->end(), {'T', '5', 'S', '2'});
        else out->insert(out->end(), {'T', '5', 'D', '2'});
        checkpoint_u32(*out, count); checkpoint_u32(*out, (uint32_t)g_exclude_dyn.size());
        for (const Range& r : g_exclude_dyn) { checkpoint_u32(*out, r.base); checkpoint_u32(*out, r.len); }
        for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
            const uint32_t ea = r.base + off;
            if ((!full && !checkpoint_dirty(ea)) || checkpoint_excluded(ea)) continue;
            checkpoint_u32(*out, ea);
            out->insert(out->end(), vm_base + ea, vm_base + ea + 0x1000);
        }
    }
    memset(g_checkpoint_dirty, 0, sizeof g_checkpoint_dirty);
    g_checkpoint_full = false;
    return true;
}
bool state_restore(const std::vector<uint8_t>& b)
{
    if (b.size() < 12 || memcmp(b.data(), "T5S2", 4)) return false;
    const uint32_t count = checkpoint_get(b.data() + 4), nd = checkpoint_get(b.data() + 8);
    if (nd > 4096 || b.size() != 12ull + (uint64_t)nd * 8 + (uint64_t)count * 0x1004) return false;
    std::vector<Range> saved_excludes;
    for (uint32_t i = 0; i < nd; ++i) {
        const uint32_t ea = checkpoint_get(b.data() + 12 + i * 8), len = checkpoint_get(b.data() + 16 + i * 8);
        if ((ea & 0xFFF) || !len || (len & 0xFFF) || (uint64_t)ea + len > UINT32_MAX) return false;
        saved_excludes.push_back({ ea, len });
    }
    const size_t pages_at = 12 + (size_t)nd * 8;
    size_t pos = pages_at;
    for (const Range& r : state_save_ranges()) for (uint32_t off = 0; off < r.len; off += 0x1000) {
        const uint32_t ea = r.base + off;
        bool excluded = false;
        for (const Range& x : state_exclude_ranges()) if (ea >= x.base && ea - x.base < x.len) excluded = true;
        for (const Range& x : saved_excludes) if (ea >= x.base && ea - x.base < x.len) excluded = true;
        if (excluded) continue;
        if (pos + 0x1004 > b.size() || checkpoint_get(b.data() + pos) != ea) return false;
        pos += 0x1004;
    }
    if (pos != b.size()) return false;
    PumpHold hold;
    if (!hold.held) return false;
    checkpoint_invalidate();
    uint8_t keep[sizeof kKeepWords / sizeof kKeepWords[0]][0x10];
    for (size_t i = 0; i < sizeof kKeepWords / sizeof kKeepWords[0]; ++i)
        memcpy(keep[i], vm_base + kKeepWords[i].base, kKeepWords[i].len);
    for (pos = pages_at; pos < b.size(); pos += 0x1004) {
        const uint32_t ea = checkpoint_get(b.data() + pos);
        /* Streaming can discover more live buffers after this checkpoint (or
         * in another process). Preserve the union of saved and current live
         * exclusions instead of restoring an active decoder's ring. */
        if (!checkpoint_excluded(ea)) restore_page(ea, b.data() + pos + 4);
    }
    for (size_t i = 0; i < sizeof kKeepWords / sizeof kKeepWords[0]; ++i)
        memcpy(vm_base + kKeepWords[i].base, keep[i], kKeepWords[i].len);
    /* Drop old undo logs and rebuild the shadow from the restored state. The
     * PumpHold is released before state_reset takes its own hold. */
    if (g_ready) {
        memset(g_log, 0, sizeof g_log);
        g_ring_pos = 0; g_newest = 0; g_oldest = 0;
        g_job_active = false; g_job_spent = false;
        if (g_job_lines) spurs_job_put_reset();
        size_t off = 0;
        for (const Range& r : state_save_ranges()) {
            memcpy(g_shadow + off, vm_base + r.base, r.len); off += r.len;
            t5p_write_watch_reset(vm_base + r.base, r.len);
        }
        if (g_page_hashing) state_hash_full();
    }
    return true;
}

} // namespace rb
