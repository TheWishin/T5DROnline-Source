/*
 * "Arcade 4:3" picture format, the 3D view (1.2.8; docs/PICTURE_FORMAT.md "Arcade 4:3: the 3D view";
 * arcade43_logic.h has the rule and the matrix).
 *
 *   PS3_PICTURE=arcade   (the launcher; process environment; PS3_PICTURE_FORMAT=arcade means the same) the 3D
 *                        picture of the game's own 4:3 camera, enlarged by 1.084, in the middle 4:3 of the frame.
 *                        Offline and online alike. The renderer reads the same variable for the 2D side.
 *
 * The game runs in 16:9 as always: its camera, its simulation and every byte of its memory are those of a 16:9
 * game, on every PC, whatever picture format the PC shows. What this file adds is a second, PRIVATE camera:
 *
 *   - The fight's camera is two guest functions: the camera logic 0x81D34 (where the camera wants to be: the
 *     fighters, the camera moves of throws, KOs and intros, the smoothing) and the apply 0x821E8 / 0x8220C (the set-up
 *     the picture is drawn with: view matrix, screen matrix, the copies other code reads). Neither calls
 *     through a pointer or into the system; both only read and write guest memory.
 *   - After each of them has run for the game, the hook runs it a second time for the private camera: it puts
 *     the private camera's memory in place (kRanges: every byte the two functions write), with the things
 *     the game's 4:3 mode has differently (minimum camera distance 4200, aspect 4/3, the screen's shape factor
 *     0x10546F3C times 0.75 -- the hit shake and the screen matrix are made with it --, the projection set-up
 *     marked changed), and the random generator's state as it was before the game's own pass, so the private
 *     camera draws the same numbers. It runs the same function with the same registers, keeps what it wrote as
 *     the private camera's memory, and puts back, byte for byte, what the game's own pass had left: kRanges,
 *     the stack below the caller and the registers. After the hook the game is exactly where it would be
 *     without it.
 *   - What the private camera continues from (merge_words): a word only the camera code has written since the
 *     game's last pass keeps the private camera's value; a word the fight wrote (a camera cut, a new scene, a
 *     mode change) takes the game's value -- so a cut is a cut for the private camera too, and its first
 *     frame has no old smoothing.
 *   - Rollback: the private camera's memory is kept per frame (the game's frame counter, which a rollback
 *     takes back with the rest of the state). A re-simulated frame continues from the private memory of the
 *     frame before it -- never from a frame that was thrown away -- and runs its private pass like any frame,
 *     so the private camera neither jumps nor leaks into the game. Re-simulated frames give the renderer nothing.
 *   - The renderer (ps3recomp patch 0133) gets one matrix per displayed frame (clip_matrix: from the two
 *     cameras' view matrices and their projections, each with the angle factor 0x100537D0 its own apply left);
 *     a frame in which the fight's camera did not run (menus, select screen, movies) gets the plain 4:3 scale.
 *   - What it cannot give: things the game places with the camera outside these two functions follow the
 *     16:9 game (the far background ring of the open stages, effect sprites); the game's own 4:3 mode runs a
 *     different simulation there. docs/PICTURE_FORMAT.md lists them.
 *
 * Developer switches (all off by default):
 *   T5_ARCADE43_CHECK=1    after every private pass compare the main thread's TLS, its stack, the program's data
 *                          and bss with what the game's own pass left: any byte that differs is logged (and put
 *                          back); also logs the bytes the game's own pass writes that kRanges does not hold.
 *                          =2 (offline only: it uses the write watch, which rollback owns online): also every
 *                          page of the heap written during the private pass.
 *   T5_ARCADE43_TRACE=1    a line per 600 frames (passes, time), =2 a line per pass, =3 which words each pass
 *                          wrote (T5_ARCADE43_TRACE_AT=lo-hi: for these frame counters, every word: "T3W" lines)
 *   T5_ARCADE43_CAMLOG=f   per frame: the game's view matrix and the private one (text; tools compare runs)
 *   T5_ARCADE43_HASHLOG=f  per frame boundary: a hash of every 4 KB of TLS, stack, data and bss
 *                          (T5_ARCADE43_HASHLOG_HEAP=1: and of every 64 KB of the heap), to compare two runs
 *                          frame by frame
 *   T5_ARCADE43_SX_REC=f / T5_ARCADE43_SX_PLAY=f   (test harness for the reference pictures) record the
 *                          fighters' screen positions (+0x6C8, which decide the side flags) per frame / put the
 *                          recorded ones back, so a replay plays the same fight in the game's own 4:3 mode
 *   T5_ARCADE43_RANGES=addr:len[:g],...   more ranges (hex; :g = kGame), to find missing ones
 *   T5_ARCADE43_CAMERA=0   Arcade 4:3 without the private camera: the 16:9 camera's picture, scaled
 */
#include "../platform/t5_win.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "ppu_recomp.h"     /* ppu_context, vm_base */
#include "netplay.h"
#include "arcade43_logic.h"
#include "../platform/t5_game.h"
#include "../platform/t5_addr.h"
#include "../platform/t5_plat.h"
#include "../rollback/rb_detour.h"
#include "../rollback/rb_net.h"

extern "C" void rsx_live_draw_set_arcade43(int on, const float* m);   /* ps3recomp patch 0133 (libs/video/rsx_live_draw.c) */

namespace {

/* US addresses (NPUB30009 v01.00); the private camera is for that program only (t5game::us_only). */
const uint32_t kFnLogic = T5_US(0x00081D34u);        /* camera logic(P1 fighter, P2 fighter) */
const uint32_t kFnApply = T5_US(0x0008220Cu);        /* camera apply: the body of 0x821E8. The lifter splits that function after its
                                                      * nine prologue instructions, and the lifted head hands the body to its CALLER
                                                      * (a tail call runs from the caller's trampoline, after the head returned) -- a
                                                      * hook on 0x821E8 would see the head only. The body is entered with the frame
                                                      * already made (r1 lowered by 0x190) and pops it. */
const uint32_t kFnScreenPos = T5_US(0x0028AB40u);    /* writes a fighter's screen position (+0x6C8 / +0x6CC) */
const uint32_t kCam = T5_US(0x10099730u);            /* the camera object: +0x00 view, +0x124 fov, +0x12C near, +0x130 far, +0x1E4 aspect */
const uint32_t kMinDist = T5_US(0x100537F8u);        /* minimum camera distance (16:9: 5000 / 5400, 4:3: 4200) */
const uint32_t kProjDirty = T5_US(0x10099720u);      /* 0x100996E0 + 0x40: the projection set-up must be made again */
const uint32_t kFrameCounter = T5_US(0x1008EB9Cu);
const uint32_t kFighter[2] = { T5_US(0x10090030u), T5_US(0x10090900u) };     /* P1 / P2: +0x10 / +0x14 / +0x18 the place (x, y, z) */
const uint32_t kScreenPos[2] = { T5_US(0x10090708u), T5_US(0x10090FD8u) };   /* P1 / P2: +0x6C8 (x), +0x6CC (y) */

enum : uint8_t { kMerge = 0, kGame = 1 };
struct Range { uint32_t addr, len; uint8_t kind; };

/* Every byte the two camera functions write outside their own stack frames (found with T5_ARCADE43_CHECK over
 * fights on every stage, intros, throws, KOs, replays, win poses, practice and the attract fights; the check
 * finds none outside these).
 *   kMerge: the camera's own memory -- the private camera keeps its own (merge_words).
 *   kGame:  memory the private pass must find as the game's own pass found it and that holds no camera of its
 *           own: the random generator the camera draws from (the main thread's TLS: state, flag, last draw,
 *           shuffle table), the math library's scratch matrix, the fighters' side bytes. */
const Range kRanges[] = {
    { 0x0E000000u, 0x00000004u, kGame },    /* the scene's random generator: state */
    { 0x0E000040u, 0x00000040u, kGame },    /* math library scratch (a 3x4 matrix) */
    { 0x0E010094u, 0x00000088u, kGame },    /* the scene's random generator: flag, last draw, shuffle table */
    { 0x10053590u, 0x00000090u, kMerge },   /* written by the apply: two blocks of 0x40 and more (screen set-up) */
    { 0x100537D0u, 0x00000004u, kMerge },   /* written by the apply from the aspect */
    { 0x100537F8u, 0x00000004u, kMerge },   /* minimum camera distance */
    { 0x10090200u, 0x00000004u, kGame },    /* P1 fighter +0x1C0..+0x1C3 (the side bytes) */
    { 0x10090AD0u, 0x00000004u, kGame },    /* P2 fighter +0x1C0..+0x1C3 */
    { 0x100996E0u, 0x00000860u, kMerge },   /* the camera module's memory: projection set-up (0x100996E0, +0x40: to be made
                                             * again), the camera object (0x10099730), its copy for the draw side
                                             * (0x10099920), the camera moves and their work areas (0x10099B10..0x10099EF0) */
    { 0x1009A018u, 0x00000010u, kMerge },   /* written by the apply (0x8FA2C) */
    { 0x100A0990u, 0x000000A0u, kMerge },   /* the projection the apply sets (0xA0BDC / 0xA0B40) */
    { 0x100A3B10u, 0x000000C0u, kMerge },   /* ... and its second copy */
    { 0x100B06C0u, 0x0000000Cu, kMerge },   /* three floats from the camera (0xA87D8) */
    { 0x104235CCu, 0x00000008u, kMerge },
    { 0x10546F3Cu, 0x00000004u, kGame },    /* the screen's shape factor (display info +0x2C): 0.75 of it for the private pass */
    { 0x1074F330u, 0x00000040u, kMerge },   /* a matrix of the draw library, set by the apply */
};

const uint32_t kStackBelow = 0x4000u, kStackAbove = 0x400u;   /* the stack saved around a private pass: [sp - below, sp + above) */

inline uint32_t rd32(uint32_t a) { uint32_t v; memcpy(&v, vm_base + a, 4); return _byteswap_ulong(v); }
inline void wr32(uint32_t a, uint32_t v) { v = _byteswap_ulong(v); memcpy(vm_base + a, &v, 4); }
inline float rdf(const uint8_t* p) { uint32_t v; memcpy(&v, p, 4); v = _byteswap_ulong(v); float f; memcpy(&f, &v, 4); return f; }
inline void wrf_buf(uint8_t* p, float f) { uint32_t v; memcpy(&v, &f, 4); v = _byteswap_ulong(v); memcpy(p, &v, 4); }

void note(const char* fmt, ...)
{
    char b[1024];
    va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
    fprintf(stderr, "[arcade43] %s\n", b);
    fflush(stderr);
}

bool g_format = false;        /* PS3_PICTURE_FORMAT=arcade */
bool g_camera = false;        /* ... with the private camera (the hooks are in) */
bool g_hooks = false;         /* the camera hooks are in (also for a camera log alone) */
int  g_check = 0, g_trace = 0;
uint32_t g_trace_lo = 0, g_trace_hi = 0;   /* T5_ARCADE43_TRACE_AT=lo-hi (frame counter): trace level 3 for these frames, with the words */
uint64_t g_tid = ~0ull;       /* the main thread (from the frame boundary) */
rb::GuestFn o_logic = nullptr, o_apply = nullptr, o_screenpos = nullptr;

std::vector<Range> g_ranges;
uint32_t g_bytes = 0;                       /* of all ranges */
std::vector<uint32_t> g_off;                /* each range's offset in the buffers */
struct Buf { std::vector<uint8_t> b; };
std::vector<uint8_t> g_pre, g_post, g_priv, g_lastpost, g_work, g_stack;
int g_over_a = -1, g_over_aspect = -1, g_over_dirty = -1, g_over_shape = -1;   /* buffer offsets of the overrides */
int g_over_factor = -1;   /* ... and of the title's angle factor (0x100537D0) */
int g_off_view = -1, g_off_cam = -1;

/* the private camera per frame */
constexpr int kKeep = 64;
struct Kept { bool valid = false; uint32_t id = 0; std::vector<uint8_t> priv, lastpost; };
Kept g_kept[kKeep];
bool g_cur_valid = false;
uint32_t g_cur_id = 0;
uint32_t g_frame_id = 0;      /* this frame's name (the frame counter at its first camera pass) */
uint32_t g_step = 0;          /* camera passes so far in this frame */
bool g_fresh = false;         /* this frame's private camera started again from the game's */
bool g_resim = false;

/* the matrix for the renderer, and the row for the texts at a hit (a43::text_row) */
float g_matrix[20];
bool g_matrix_set = false;    /* a camera pass of this frame has made one */

/* statistics */
struct Stats {
    uint64_t frames = 0, passes = 0, fresh = 0, kept_used = 0, resim_passes = 0, bad_matrix = 0;
    uint64_t ticks = 0, checked_passes = 0, checked_bytes = 0, leaks = 0, leak_bytes = 0, heap_pages = 0;
    uint64_t counter_jumps = 0;
} g_st;
double g_tick_us = 0;
inline uint64_t ticks() { LARGE_INTEGER t; QueryPerformanceCounter(&t); return (uint64_t)t.QuadPart; }

FILE* g_camlog = nullptr;
FILE* g_hashlog = nullptr;
bool g_hash_heap = false;
FILE* g_sx_rec = nullptr;
std::map<uint32_t, std::vector<uint32_t>> g_sx_play;   /* frame id -> x1 y1 x2 y2 */
bool g_sx_playing = false;
uint64_t g_sx_applied = 0, g_sx_missing = 0, g_sx_changed = 0;

/* ---- T5_ARCADE43_CHECK ---------------------------------------------------------------------------------- */
struct Region { uint32_t addr, len; };
const Region kCheckRegions[] = {
    { 0x0E000000u, 0x00020000u },   /* libc's per-thread area */
    { 0x0FEF0000u, 0x00010000u },   /* the main thread's stack */
    { 0x10000000u, 0x00770000u },   /* data + bss */
    { 0x10F00000u, 0x00011000u },   /* the main thread's TLS block (the random generator the scene draws from) */
};
const Region kWatchRegions[] = {
    { 0x40000000u, 0x05F00000u },   /* the heap */
    { 0x10F11000u, 0x000DF000u },   /* TLS blocks of created threads */
};
/* Words other threads write while the main thread is in the camera code (the sound core, the file thread, the
 * vblank handler's counters and statistics: src/rollback/rb_state.cpp keeps the same list for rollback): not
 * compared. */
const Region kCheckSkip[] = {
    { 0x10114000u, 0x00058000u }, { 0x10750000u, 0x00003000u }, { 0x106CECD0u, 0x000005B8u }, { 0x106D4C8Cu, 0x00000004u },
    { 0x106D4D90u, 0x00000018u }, { 0x106D4520u, 0x000000F0u }, { 0x105320C4u, 0x00000004u }, { 0x10624720u, 0x00000030u },
    { 0x1074F9F8u, 0x00000008u }, { 0x106D4A44u, 0x00000004u }, { 0x106D4BE0u, 0x00000010u }, { 0x1062E454u, 0x00000008u },
    { 0x1074FA80u, 0x00000020u },   /* a C library lock (owner, count): another thread let go of it during a pass, once */
    { 0x10531E00u, 0x00000040u },   /* a counter (+0x10) of the module 0x13E580..0x13EB4C, which no camera function calls:
                                     * advanced by one during a pass, once in 33,187 passes */
};
inline bool check_skip(uint32_t a)
{
    for (const Region& r : kCheckSkip) if (a - r.addr < r.len) return true;
    return false;
}
std::vector<uint8_t> g_s0, g_s1;    /* before the game's pass / after it */
std::map<uint32_t, uint32_t> g_learn_real, g_learn_leak;   /* word ranges seen (addr -> end) */
std::map<uint32_t, uint32_t> g_heap_seen;
bool g_watch_ok = false;

size_t check_total()
{
    size_t n = 0;
    for (const Region& r : kCheckRegions) n += r.len;
    return n;
}
void snap(std::vector<uint8_t>& s)
{
    if (s.empty()) s.resize(check_total());
    size_t o = 0;
    for (const Region& r : kCheckRegions) { memcpy(s.data() + o, vm_base + r.addr, r.len); o += r.len; }
}
bool in_ranges(uint32_t a)
{
    for (const Range& r : g_ranges) if (a >= r.addr && a < r.addr + r.len) return true;
    return false;
}
/* add [a, a+4) to a set of word ranges; true = new */
bool learn(std::map<uint32_t, uint32_t>& m, uint32_t a)
{
    auto it = m.upper_bound(a);
    if (it != m.begin()) {
        auto p = std::prev(it);
        if (a < p->second) return false;
        if (a == p->second) {
            p->second = a + 4;
            if (it != m.end() && it->first == a + 4) { p->second = it->second; m.erase(it); }
            return true;
        }
    }
    if (it != m.end() && it->first == a + 4) { const uint32_t e = it->second; m.erase(it); m[a] = e; return true; }
    m[a] = a + 4;
    return true;
}
void learn_dump(const char* what, const std::map<uint32_t, uint32_t>& m)
{
    std::string s;
    char b[40];
    int n = 0;
    for (auto& kv : m) { snprintf(b, sizeof b, " %08X+%X", kv.first, kv.second - kv.first); s += b; if (++n >= 200) { s += " ..."; break; } }
    note("check: %s (%zu ranges):%s", what, m.size(), s.empty() ? " none" : s.c_str());
}

/* s (a snapshot) against memory now: every differing word outside [skip_lo, skip_hi) (the stack a pass may use
 * and which is put back separately) -> out. */
template <typename F> void diff_now(const std::vector<uint8_t>& s, F&& f)
{
    size_t o = 0;
    for (const Region& r : kCheckRegions) {
        const uint8_t* now = vm_base + r.addr;
        const uint8_t* old = s.data() + o;
        for (uint32_t p = 0; p < r.len; p += 0x1000) {
            if (memcmp(now + p, old + p, 0x1000) == 0) continue;
            for (uint32_t w = 0; w < 0x1000; w += 4)
                if (memcmp(now + p + w, old + p + w, 4) != 0 && !check_skip(r.addr + p + w)) f(r.addr + p + w, old + p + w);
        }
        o += r.len;
    }
}

/* ---- the ranges --------------------------------------------------------------------------------------- */
void copy_out(std::vector<uint8_t>& b)
{
    for (size_t i = 0; i < g_ranges.size(); i++) memcpy(b.data() + g_off[i], vm_base + g_ranges[i].addr, g_ranges[i].len);
}
void copy_in(const std::vector<uint8_t>& b)
{
    for (size_t i = 0; i < g_ranges.size(); i++) memcpy(vm_base + g_ranges[i].addr, b.data() + g_off[i], g_ranges[i].len);
}
int buf_offset(uint32_t addr, uint32_t len)
{
    for (size_t i = 0; i < g_ranges.size(); i++)
        if (addr >= g_ranges[i].addr && addr + len <= g_ranges[i].addr + g_ranges[i].len) return (int)(g_off[i] + (addr - g_ranges[i].addr));
    return -1;
}
bool build_ranges()
{
    g_ranges.assign(kRanges, kRanges + sizeof kRanges / sizeof kRanges[0]);
    if (const char* e = getenv("T5_ARCADE43_RANGES")) {   /* developer: addr:len[:g],... */
        for (const char* p = e; *p;) {
            char* q;
            const uint32_t a = (uint32_t)strtoul(p, &q, 16);
            if (*q != ':') break;
            const uint32_t n = (uint32_t)strtoul(q + 1, &q, 16);
            uint8_t kind = kMerge;
            if (q[0] == ':' && q[1] == 'g') { kind = kGame; q += 2; }
            if (n && !(a & 3) && !(n & 3)) g_ranges.push_back({ a, n, kind });
            p = (*q == ',') ? q + 1 : q;
            if (*q && *q != ',') break;
        }
        note("developer: T5_ARCADE43_RANGES adds %zu ranges", g_ranges.size() - sizeof kRanges / sizeof kRanges[0]);
    }
    std::sort(g_ranges.begin(), g_ranges.end(), [](const Range& a, const Range& b) { return a.addr < b.addr; });
    g_off.clear(); g_bytes = 0;
    for (size_t i = 0; i < g_ranges.size(); i++) {
        const Range& r = g_ranges[i];
        if ((r.addr & 3) || (r.len & 3) || !r.len) { note("range %08X+%X is not whole words", r.addr, r.len); return false; }
        if (i && g_ranges[i - 1].addr + g_ranges[i - 1].len > r.addr) { note("ranges overlap at %08X", r.addr); return false; }
        g_off.push_back(g_bytes); g_bytes += r.len;
    }
    for (auto* b : { &g_pre, &g_post, &g_priv, &g_lastpost, &g_work }) b->assign(g_bytes, 0);
    g_stack.assign(kStackBelow + kStackAbove, 0);
    g_over_a = buf_offset(kMinDist, 4);
    g_over_aspect = buf_offset(kCam + 0x1E4u, 4);
    g_over_dirty = buf_offset(kProjDirty, 4);
    g_over_shape = buf_offset(0x10546F3Cu, 4);
    g_over_factor = buf_offset(0x100537D0u, 4);
    g_off_view = buf_offset(kCam, 0x40);
    g_off_cam = buf_offset(kCam, 0x1F0);
    if (g_over_a < 0 || g_over_aspect < 0 || g_over_dirty < 0 || g_over_shape < 0 || g_over_factor < 0 || g_off_view < 0 || g_off_cam < 0) { note("the ranges do not hold the camera"); return false; }
    return true;
}

/* ---- the camera log ------------------------------------------------------------------------------------- */
void camlog_line(uint32_t id, const uint8_t* cam16, const uint8_t* cam43, const float* m)
{
    if (!g_camlog) return;
    fprintf(g_camlog, "%u %d", id, g_resim ? 1 : 0);
    for (int i = 0; i < 16; i++) fprintf(g_camlog, " %08X", _byteswap_ulong(*(const uint32_t*)(cam16 + i * 4)));
    fprintf(g_camlog, " |");
    if (cam43) for (int i = 0; i < 16; i++) fprintf(g_camlog, " %08X", _byteswap_ulong(*(const uint32_t*)(cam43 + i * 4)));
    fprintf(g_camlog, " | %.6g %.6g %.6g %.6g |", rdf(cam16 + 0x124), rdf(cam16 + 0x12C), rdf(cam16 + 0x130), rdf(cam16 + 0x1E4));
    if (m) for (int i = 0; i < 16; i++) fprintf(g_camlog, " %.9g", m[i]);
    fputc('\n', g_camlog);
}

/* ---- one camera pass -------------------------------------------------------------------------------------- */
/* T5_ARCADE43_TRACE_AT: every word of the ranges before and after a pass, one line each ("T3W G|P frame logic|apply
 * addr before after"): G the game's pass, P the private camera's. Two runs are compared with a script. */
void dump_words(const char* who, uint32_t frame, int apply, const std::vector<uint8_t>& before, const std::vector<uint8_t>& after)
{
    for (size_t i = 0; i < g_ranges.size(); i++)
        for (uint32_t w = 0; w < g_ranges[i].len; w += 4) {
            uint32_t x, y; memcpy(&x, before.data() + g_off[i] + w, 4); memcpy(&y, after.data() + g_off[i] + w, 4);
            fprintf(stderr, "T3W %s %u %s %08X %08X %08X\n", who, frame, apply ? "apply" : "logic", g_ranges[i].addr + w, _byteswap_ulong(x), _byteswap_ulong(y));
        }
}

/* no private camera: the plain scale */
void plain_matrix()
{
    a43::scale_matrix(a43::kScale, g_matrix);
    memset(g_matrix + 16, 0, 4 * sizeof(float));
}

/* cam16 / cam43: the camera object after the game's and after the private camera's apply; f16 / f43: the
 * title's angle factor (0x100537D0) each of them left. */
void make_matrix(const uint8_t* cam16, const uint8_t* cam43, float f16, float f43)
{
    const a43::M4 v16 = a43::view_from_guest(cam16), v43 = a43::view_from_guest(cam43);
    auto usable = [](const uint8_t* cam, float factor) {
        const double fov = rdf(cam + 0x124), zn = rdf(cam + 0x12C), zf = rdf(cam + 0x130), asp = rdf(cam + 0x1E4);
        return fov > 1.0 && fov < 170.0 && zn > 0.0 && zf > zn && asp > 0.1 && asp < 10.0 && factor > 0.1f && factor < 10.0f;
    };
    bool ok = usable(cam16, f16) && usable(cam43, f43);
    if (ok) {
        const a43::M4 p16 = a43::projection(a43::fov_angle16(rdf(cam16 + 0x124), f16), rdf(cam16 + 0x1E4), rdf(cam16 + 0x12C), rdf(cam16 + 0x130));
        const a43::M4 p43 = a43::projection(a43::fov_angle16(rdf(cam43 + 0x124), f43), rdf(cam43 + 0x1E4), rdf(cam43 + 0x12C), rdf(cam43 + 0x130));
        ok = a43::clip_matrix(v16, p16, v43, p43, a43::kZoom, g_matrix);
        double mid[3];
        for (int i = 0; i < 3; i++)
            mid[i] = 0.5 * ((double)rdf(vm_base + kFighter[0] + 0x10u + i * 4u) + (double)rdf(vm_base + kFighter[1] + 0x10u + i * 4u));
        a43::text_row(v16, p16, mid, g_matrix + 16);
    }
    if (!ok) { plain_matrix(); g_st.bad_matrix++; }
    g_matrix_set = true;
}

void step(ppu_context* ctx, rb::GuestFn orig, int apply)
{
    if (ctx->thread_id != g_tid) { orig(ctx); return; }
    if (!g_camera) {   /* a camera log alone: the game's camera, as it is */
        const uint32_t fid = rd32(kFrameCounter);
        const bool words = g_trace >= 3 && (g_trace_lo || g_trace_hi) && fid >= g_trace_lo && fid <= g_trace_hi;
        if (words) copy_out(g_pre);
        orig(ctx);
        if (words) { copy_out(g_post); dump_words("G", fid, apply, g_pre, g_post); }
        if (apply && g_camlog && !rb::net::bypass()) camlog_line(rd32(kFrameCounter), vm_base + kCam, nullptr, nullptr);
        return;
    }
    const uint64_t t0 = ticks();
    const uint32_t counter = rd32(kFrameCounter);
    const bool resim = rb::net::bypass();
    if (g_step == 0) {
        g_frame_id = counter; g_resim = resim; g_fresh = false;
        const a43::Prev pv = a43::predecessor(counter, g_cur_valid, g_cur_id, resim);
        if (pv == a43::Prev::Kept) {
            const Kept& k = g_kept[(counter - 1u) % kKeep];
            if (k.valid && k.id == counter - 1u) { g_priv = k.priv; g_lastpost = k.lastpost; g_cur_valid = true; g_st.kept_used++; }
            else { if (g_cur_valid) g_st.counter_jumps++; g_cur_valid = false; }
        }
    }
    g_step++;
    const uint32_t sp = (uint32_t)ctx->gpr[1];
    const bool check = g_check != 0;
    if (check) snap(g_s0);

    copy_out(g_pre);
    const ppu_context in = *ctx;
    orig(ctx);                                    /* the game's own pass */
    const ppu_context out = *ctx;
    copy_out(g_post);
    const uint64_t t1 = ticks();

    if (check) {
        snap(g_s1);
        /* what the game's pass wrote, outside the stack it may use: kRanges must hold it */
        size_t o = 0;
        for (const Region& r : kCheckRegions) {
            for (uint32_t p = 0; p < r.len; p += 0x1000) {
                if (memcmp(g_s0.data() + o + p, g_s1.data() + o + p, 0x1000) == 0) continue;
                for (uint32_t w = 0; w < 0x1000; w += 4) {
                    const uint32_t a = r.addr + p + w;
                    if (memcmp(g_s0.data() + o + p + w, g_s1.data() + o + p + w, 4) == 0) continue;
                    if (a >= sp - kStackBelow && a < sp + kStackAbove) continue;
                    if (in_ranges(a) || check_skip(a)) continue;
                    if (learn(g_learn_real, a) && g_learn_real.size() < 400)
                        note("check: the game's %s pass writes %08X (%08X -> %08X), not in the ranges (frame %u)", apply ? "apply" : "logic", a,
                             _byteswap_ulong(*(uint32_t*)(g_s0.data() + o + p + w)), _byteswap_ulong(*(uint32_t*)(g_s1.data() + o + p + w)), counter);
                }
            }
            o += r.len;
        }
        if (g_check >= 2 && g_watch_ok)
            for (const Region& r : kWatchRegions) t5p_write_watch_reset(vm_base + r.addr, r.len);
    }

    /* the private camera's memory before its pass */
    if (!g_cur_valid) {
        g_priv = g_pre; g_lastpost = g_pre;
        g_fresh = true; g_st.fresh++;
    }
    a43::merge_words(g_priv.data(), g_lastpost.data(), g_pre.data(), g_work.data(), g_bytes);
    for (size_t i = 0; i < g_ranges.size(); i++)
        if (g_ranges[i].kind == kGame) memcpy(g_work.data() + g_off[i], g_pre.data() + g_off[i], g_ranges[i].len);
    wrf_buf(g_work.data() + g_over_a, a43::kMinDist43);
    wrf_buf(g_work.data() + g_over_aspect, a43::kAspect43);
    wrf_buf(g_work.data() + g_over_shape, rdf(g_pre.data() + g_over_shape) * 0.75f);   /* the screen's shape factor as the 4:3 game has it */
    if (g_fresh) { const uint32_t one = _byteswap_ulong(1u); memcpy(g_work.data() + g_over_dirty, &one, 4); }
    memcpy(g_stack.data(), vm_base + sp - kStackBelow, kStackBelow + kStackAbove);
    copy_in(g_work);

    *ctx = in;
    orig(ctx);                                    /* the private camera's pass */
    copy_out(g_priv);

    /* ... and everything back as the game's own pass left it */
    copy_in(g_post);
    memcpy(vm_base + sp - kStackBelow, g_stack.data(), kStackBelow + kStackAbove);
    *ctx = out;
    g_lastpost = g_post;
    g_cur_valid = true; g_cur_id = g_frame_id;
    Kept& k = g_kept[g_frame_id % kKeep];
    k.valid = true; k.id = g_frame_id; k.priv = g_priv; k.lastpost = g_lastpost;

    if (check) {
        g_st.checked_passes++; g_st.checked_bytes += check_total();
        diff_now(g_s1, [&](uint32_t a, const uint8_t* old) {
            g_st.leak_bytes += 4;
            const bool fresh = learn(g_learn_leak, a);
            if (fresh && g_learn_leak.size() < 400)
                note("check: LEAK: after the private %s pass %08X is %08X, the game's pass left %08X (frame %u) -- put back", apply ? "apply" : "logic",
                     a, rd32(a), _byteswap_ulong(*(const uint32_t*)old), counter);
            memcpy(vm_base + a, old, 4);
            if (fresh) g_st.leaks++;
        });
        if (g_check >= 2 && g_watch_ok) {
            static void* pages[4096];
            for (const Region& r : kWatchRegions) {
                uintptr_t n = 4096; uint32_t gran = 0;
                if (t5p_write_watch(0, vm_base + r.addr, r.len, pages, &n, &gran) != 0) continue;
                for (uintptr_t i = 0; i < n; i++) {
                    const uint32_t a = (uint32_t)((uint8_t*)pages[i] - vm_base);
                    g_st.heap_pages++;
                    if (g_heap_seen[a]++ == 0 && g_heap_seen.size() < 200)
                        note("check: page %08X was written while the private %s pass ran (frame %u; another thread, or the pass)", a, apply ? "apply" : "logic", counter);
                }
            }
        }
    }

    if (apply) {
        make_matrix(g_post.data() + g_off_cam, g_priv.data() + g_off_cam, rdf(g_post.data() + g_over_factor), rdf(g_priv.data() + g_over_factor));
#if defined(_WIN32)
        if (!resim) rsx_live_draw_set_arcade43(1, g_matrix);   /* this frame's draws are translated after its flush */
#endif
        if (g_camlog) camlog_line(counter, g_post.data() + g_off_cam, g_priv.data() + g_off_cam, g_matrix);
    }
    if (g_trace >= 3 && ((g_trace_lo || g_trace_hi) ? (g_frame_id >= g_trace_lo && g_frame_id <= g_trace_hi) : (g_st.frames % 300) < 2)) {   /* where the private camera's memory differs from the game's, and what each pass wrote */
        auto ranges_of = [&](const std::vector<uint8_t>& x, const std::vector<uint8_t>& y) {
            std::string out; char t[48]; int n = 0;
            for (size_t i = 0; i < g_ranges.size(); i++) {
                uint32_t start = ~0u;
                for (uint32_t w = 0; w <= g_ranges[i].len; w += 4) {
                    const bool d = w < g_ranges[i].len && memcmp(x.data() + g_off[i] + w, y.data() + g_off[i] + w, 4) != 0;
                    if (d && start == ~0u) start = w;
                    if (!d && start != ~0u) { snprintf(t, sizeof t, " %08X+%X", g_ranges[i].addr + start, w - start); if (n++ < 60) out += t; start = ~0u; }
                }
            }
            return out.empty() ? std::string(" none") : out;
        };
        note("trace3: frame %u %s: the game's pass wrote%s", g_frame_id, apply ? "apply" : "logic", ranges_of(g_pre, g_post).c_str());
        note("trace3: frame %u %s: the private pass wrote%s", g_frame_id, apply ? "apply" : "logic", ranges_of(g_work, g_priv).c_str());
        note("trace3: frame %u %s: private differs from the game's at%s", g_frame_id, apply ? "apply" : "logic", ranges_of(g_post, g_priv).c_str());
        note("trace3: frame %u %s: before the private pass it differed from the game's before-state at%s", g_frame_id, apply ? "apply" : "logic", ranges_of(g_pre, g_work).c_str());
        if (g_trace_lo || g_trace_hi) { dump_words("G", g_frame_id, apply, g_pre, g_post); dump_words("P", g_frame_id, apply, g_work, g_priv); }
        if (g_trace >= 5 && (g_trace_lo || g_trace_hi)) {   /* the words themselves: before / after the game's pass, before / after the private pass */
            for (size_t i = 0; i < g_ranges.size(); i++)
                for (uint32_t w = 0; w < g_ranges[i].len; w += 4) {
                    const uint32_t o = g_off[i] + w;
                    uint32_t v[4]; const std::vector<uint8_t>* b[4] = { &g_pre, &g_post, &g_work, &g_priv };
                    for (int k = 0; k < 4; k++) { memcpy(&v[k], b[k]->data() + o, 4); v[k] = _byteswap_ulong(v[k]); }
                    if (v[0] == v[1] && v[1] == v[2] && v[2] == v[3]) continue;
                    note("trace3:   %08X  game %08X -> %08X (%.6g -> %.6g)   private %08X -> %08X (%.6g -> %.6g)", g_ranges[i].addr + w, v[0], v[1],
                         rdf(g_pre.data() + o), rdf(g_post.data() + o), v[2], v[3], rdf(g_work.data() + o), rdf(g_priv.data() + o));
                }
        }
    }
    if (g_trace >= 4 && apply && (g_st.frames % 240) == 0) {   /* the apply's outputs as floats: the game's and the private camera's */
        static const Region blocks[] = { { 0x100996E0u, 0x50u }, { 0x10099770u, 0x40u }, { 0x100A0990u, 0xA0u }, { 0x100A3B10u, 0xC0u }, { 0x10053590u, 0x90u }, { 0x1074F330u, 0x40u }, { 0x100537D0u, 0x4u } };
        for (const Region& r : blocks) {
            const int o = buf_offset(r.addr, r.len);
            if (o < 0) continue;
            for (int which = 0; which < 2; which++) {
                std::string line; char t[32];
                const uint8_t* src = (which ? g_priv : g_post).data() + o;
                for (uint32_t w = 0; w < r.len; w += 4) { snprintf(t, sizeof t, " %.6g", rdf(src + w)); line += t; if ((w & 0xF) == 0xC) line += " /"; }
                note("trace4: frame %u %08X %s:%s", g_frame_id, r.addr, which ? "private" : "game   ", line.c_str());
            }
        }
        std::string line; char t[32];
        for (uint32_t w = 0; w < 0x90; w += 4) { snprintf(t, sizeof t, " %.6g", rdf(vm_base + 0x10749A20u + w)); line += t; if ((w & 0xF) == 0xC) line += " /"; }
        note("trace4: frame %u draw context +0x20 (view) .. +0xB0 now:%s", g_frame_id, line.c_str());
    }
    if (g_trace >= 2)
        note("trace: frame %u pass %u %s%s%s sp %08X: game %.1f us, private %.1f us", g_frame_id, g_step, apply ? "apply" : "logic", resim ? " (re-simulated)" : "",
             g_fresh ? " (started from the game's camera)" : "", sp, (double)(t1 - t0) * g_tick_us, (double)(ticks() - t1) * g_tick_us);
    g_st.passes++; if (resim) g_st.resim_passes++;
    g_st.ticks += ticks() - t1;
}

void h_logic(ppu_context* ctx) { step(ctx, o_logic, 0); }
void h_apply(ppu_context* ctx) { step(ctx, o_apply, 1); }

/* ---- test harness: the fighters' screen positions ----------------------------------------------------------- */
void h_screenpos(ppu_context* ctx)
{
    o_screenpos(ctx);
    if (ctx->thread_id != g_tid) return;
    const uint32_t id = rd32(kFrameCounter);
    if (g_sx_rec) {
        fprintf(g_sx_rec, "%u %d %08X %08X %08X %08X\n", id, rb::net::bypass() ? 1 : 0, rd32(kScreenPos[0]), rd32(kScreenPos[0] + 4), rd32(kScreenPos[1]), rd32(kScreenPos[1] + 4));
    }
    if (g_sx_playing) {
        auto it = g_sx_play.find(id);
        if (it == g_sx_play.end()) { g_sx_missing++; return; }
        const std::vector<uint32_t>& v = it->second;
        bool ch = false;
        for (int i = 0; i < 4; i++) {
            const uint32_t a = kScreenPos[i / 2] + (uint32_t)(i & 1) * 4u;
            if (rd32(a) != v[i]) { ch = true; wr32(a, v[i]); }
        }
        g_sx_applied++; if (ch) g_sx_changed++;
    }
}

uint64_t hash_block(const uint8_t* p, size_t n)
{
    uint64_t h = 0x9E3779B97F4A7C15ull;
    for (size_t i = 0; i + 8 <= n; i += 8) {
        uint64_t w; memcpy(&w, p + i, 8);
        h = (h ^ w) * 0xFF51AFD7ED558CCDull;
        h ^= h >> 29;
    }
    return h;
}
void hashlog_frame()
{
    static const Region base[] = { { 0x0E000000u, 0x00020000u }, { 0x0FEF0000u, 0x00010000u }, { 0x10000000u, 0x00770000u }, { 0x10F00000u, 0x00020000u } };
    static const Region heap = { 0x40000000u, 0x05F00000u };
    static std::vector<uint64_t> rec;
    rec.clear();
    rec.push_back(0x3334414853414821ull);
    rec.push_back(rd32(kFrameCounter));
    auto add = [&](const Region& r, uint32_t step) { for (uint32_t o = 0; o < r.len; o += step) rec.push_back(hash_block(vm_base + r.addr + o, std::min<uint32_t>(step, r.len - o))); };
    for (const Region& r : base) add(r, 0x1000u);          /* TLS, stack, data and bss: every 4 KB */
    if (g_hash_heap) add(heap, 0x10000u);                  /* the heap: every 64 KB */
    fwrite(rec.data(), 8, rec.size(), g_hashlog);
}

void install()
{
    static bool done = false;
    if (done || !rb::detour_ready()) return;
    done = true;
    LARGE_INTEGER fq; QueryPerformanceFrequency(&fq); g_tick_us = 1e6 / (double)fq.QuadPart;
    g_format = a43::format_is_arcade(getenv("PS3_PICTURE")) || a43::format_is_arcade(getenv("PS3_PICTURE_FORMAT"));
    const char* e;
    g_check = (e = getenv("T5_ARCADE43_CHECK")) ? atoi(e) : 0;
    g_trace = (e = getenv("T5_ARCADE43_TRACE")) ? atoi(e) : 0;
    if ((e = getenv("T5_ARCADE43_TRACE_AT")) != nullptr) { char* q; g_trace_lo = (uint32_t)strtoul(e, &q, 10); g_trace_hi = (*q == '-') ? (uint32_t)strtoul(q + 1, nullptr, 10) : g_trace_lo; }
    const char* camlog = getenv("T5_ARCADE43_CAMLOG");
    const char* hashlog = getenv("T5_ARCADE43_HASHLOG");
    const char* sx_rec = getenv("T5_ARCADE43_SX_REC");
    const char* sx_play = getenv("T5_ARCADE43_SX_PLAY");
    const bool want = g_format || (camlog && *camlog) || (hashlog && *hashlog) || (sx_rec && *sx_rec) || (sx_play && *sx_play);
    if (!want) return;
    if (g_format) {   /* until a frame says otherwise: the plain scale */
        plain_matrix();
#if defined(_WIN32)
        rsx_live_draw_set_arcade43(1, g_matrix);
#endif
    }
    const bool us = t5game::us_only("arcade 4:3 camera");
    const char* cam = getenv("T5_ARCADE43_CAMERA");
    const bool cam_off = cam && cam[0] == '0';
    if (us && (g_format || (camlog && *camlog)) && build_ranges()) {
        const bool l = rb::detour(kFnLogic, h_logic, &o_logic);
        const bool a = l && rb::detour(kFnApply, h_apply, &o_apply);
        g_hooks = l && a;
        if (l && !a) note("0x8220C not detourable: the camera logic's hook stays in and only passes through");
        g_camera = g_hooks && g_format && !cam_off;
        if (camlog && *camlog && g_hooks) g_camlog = fopen(camlog, "w");
    }
    if (us && hashlog && *hashlog) { g_hashlog = fopen(hashlog, "wb"); e = getenv("T5_ARCADE43_HASHLOG_HEAP"); g_hash_heap = e && *e == '1'; }
    if (us && ((sx_rec && *sx_rec) || (sx_play && *sx_play))) {
        if (rb::detour(kFnScreenPos, h_screenpos, &o_screenpos)) {
            if (sx_rec && *sx_rec) g_sx_rec = fopen(sx_rec, "w");
            if (sx_play && *sx_play) {
                if (FILE* f = fopen(sx_play, "r")) {
                    unsigned id, rs, a, b, c, d;
                    while (fscanf(f, "%u %u %x %x %x %x", &id, &rs, &a, &b, &c, &d) == 6) g_sx_play[id] = { a, b, c, d };   /* a frame's last line wins */
                    fclose(f);
                    g_sx_playing = true;
                }
                note("test harness: T5_ARCADE43_SX_PLAY: %zu frames of recorded screen positions%s", g_sx_play.size(), g_sx_playing ? "" : " (file not readable)");
            }
        } else note("test harness: 0x28AB40 not detourable");
    }
    if (g_check >= 2) {
        if (getenv("T5_NET_MODE") || getenv("T5_CTL_DIR")) { g_check = 1; note("check: the write watch belongs to rollback in a game started for online play: T5_ARCADE43_CHECK=1"); }
        else {
            g_watch_ok = t5p_write_watch_available(vm_base + kWatchRegions[0].addr) != 0;
            if (!g_watch_ok) note("check: no write watch on guest memory (PS3_VM_WRITE_WATCH=1): heap pages are not looked at");
        }
    }
    if (g_format)
        note("PS3_PICTURE=arcade: the 3D picture of the game's 4:3 camera, enlarged by %.3f, in the middle 4:3 of the frame -- %s", a43::kZoom,
             g_camera ? "private 4:3 camera on (the game itself stays in 16:9)"
                      : !us ? "this program's camera addresses are not known: the 16:9 camera's picture, scaled"
                      : cam_off ? "T5_ARCADE43_CAMERA=0: the 16:9 camera's picture, scaled"
                                : "the camera functions are not detourable: the 16:9 camera's picture, scaled");
    if (g_hooks && !g_format) note("camera log without Arcade 4:3: the hooks only read");
    if (g_check) note("check: on (level %d): %u bytes of ranges, %zu bytes compared per pass", g_check, g_bytes, check_total());
}

} // namespace

extern "C" {

int t5_arcade43_enabled(void) { return g_format ? 1 : 0; }

/* The top of every frame boundary (t5_hooks.cpp on_frame_start), re-simulated frames included. `main_thread`:
 * the boundary is the main thread's. */
void t5_arcade43_boundary(ppu_context* ctx, int main_thread)
{
    install();
    if (!main_thread) return;
    g_tid = ctx->thread_id;
    const bool resim = rb::net::bypass();
    if (g_hashlog && !resim) hashlog_frame();
    if (!g_format) { g_step = 0; return; }
    /* the frame that just ran: its matrix was handed over when its camera ran; a frame without a camera pass
     * gets the plain scale. Sent at the boundary for the frame about to run, replaced by that frame's camera. */
    g_st.frames++;
    g_step = 0;
    g_matrix_set = false;
    if (!resim) {
        plain_matrix();
#if defined(_WIN32)
        rsx_live_draw_set_arcade43(1, g_matrix);
#endif
    }
    if (g_trace && g_st.frames % 600 == 0) {
        note("trace: %llu frames, %llu camera passes (%llu re-simulated), %.1f us per pass for the private camera; started from the game's camera %llu times, "
             "continued from a kept frame %llu times (%llu not found), unusable matrices %llu%s",
             (unsigned long long)g_st.frames, (unsigned long long)g_st.passes, (unsigned long long)g_st.resim_passes,
             g_st.passes ? (double)g_st.ticks * g_tick_us / (double)g_st.passes : 0.0, (unsigned long long)g_st.fresh, (unsigned long long)g_st.kept_used,
             (unsigned long long)g_st.counter_jumps, (unsigned long long)g_st.bad_matrix, g_check ? "" : "");
        g_st.ticks = 0; g_st.passes = 0; g_st.resim_passes = 0;
    }
    if (g_check && g_st.frames % 600 == 0) {
        note("check: %llu private passes checked, %.1f MB compared in all, %llu leaked word ranges (%llu bytes), %llu heap pages written during passes; "
             "ranges the game's passes write that are not held: %zu",
             (unsigned long long)g_st.checked_passes, (double)g_st.checked_bytes / 1048576.0, (unsigned long long)g_st.leaks, (unsigned long long)g_st.leak_bytes,
             (unsigned long long)g_st.heap_pages, g_learn_real.size());
        if (!g_learn_real.empty()) learn_dump("the game's passes write, not held", g_learn_real);
        if (!g_learn_leak.empty()) learn_dump("LEAKED by private passes", g_learn_leak);
    }
    if (g_sx_playing && g_st.frames % 600 == 0)
        note("test harness: screen positions put back in %llu calls (%llu changed a value), %llu calls without a recorded frame",
             (unsigned long long)g_sx_applied, (unsigned long long)g_sx_changed, (unsigned long long)g_sx_missing);
    if (g_camlog && g_st.frames % 120 == 0) fflush(g_camlog);
    if (g_sx_rec && g_st.frames % 120 == 0) fflush(g_sx_rec);
    if (g_hashlog && g_st.frames % 120 == 0) fflush(g_hashlog);
}

} // extern "C"
