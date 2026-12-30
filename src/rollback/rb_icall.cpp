/*
 * Indirect-call interposer (ps3recomp patch 0016: ps3_icall_hook) used two ways:
 *
 *   - the DRAW CUT: while a frame is re-simulated, the engine's draw-packet
 *     submission functions (reached through vtables only, see docs/ROLLBACK.md
 *     section 6) are routed to a stub that returns 0, so a re-simulated frame
 *     runs the fight logic without building a picture nobody will see;
 *   - per-target inclusive/exclusive timing of every vtable call on the main
 *     thread (T5_RB_ICALL_TIMING=1, over the sampled windows), which is how
 *     the cut set was found: the time a target costs minus what its own
 *     indirect callees cost.
 *
 * The hook is consulted on every indirect call of every thread, so it bails
 * on the thread id first (one compare); everything else happens only on the
 * main thread and only while a window or the cut is on.
 */
#define WIN32_LEAN_AND_MEAN
#include "../platform/t5_win.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <atomic>
#include <vector>
#include <algorithm>
#include <array>
#include <string>
#include <utility>

#include "ppu_recomp.h"
#include "rb.h"
#include "rb_detour.h"
#include "../platform/t5_addr.h"   /* T5A(): this program's address of a US address (EU Online) */

extern "C" uint8_t* vm_base;

extern "C" {
typedef int (*ps3_icall_hook_fn)(ppu_context* ctx, uint32_t target);
extern ps3_icall_hook_fn ps3_icall_hook;
void ps3_indirect_call_direct(ppu_context* ctx, uint32_t target);
}

namespace rb {

namespace {

/* ---- the cut set ------------------------------------------------------------- */
/* The built-in cut (NPUB30009 v01.00), found with the profiler and the
 * write-fault tracer and verified by the gameplay-hash test (docs/ROLLBACK.md
 * section 6): the two model-draw entry points (each fighter's draw traversal:
 * matrices, materials, the skinning job kick) and the NU::Draw packet
 * writers they and the stage/effect draws call. All return 0 to their
 * callers when live, so the stub returns 0 too. */
const t5game::Addr kDrawCut[] = {
    T5K(0x00387324), T5K(0x003872A8),                                         /* model draw (vtable +0x34 of the model object) */
    T5K(0x00355C70), T5K(0x00355B34), T5K(0x003559E4), T5K(0x00357F88),                 /* 16-byte packet moves / packet header */
    T5K(0x00389788), T5K(0x00389820), T5K(0x003898D0), T5K(0x00389A88), T5K(0x00389A0C),     /* packet builders */
    T5K(0x00389AA0), T5K(0x0038988C), T5K(0x00397AF8), T5K(0x00354160), T5K(0x00353E68),     /* packet builders, draw-list append */
    T5K(0x00158D6C),                                                    /* stage / effect draw pass (vtable target; gameplay hash unchanged without it) */
    /* Not 0x001EC6FC (1.2.8; in the list up to 1.2.7): the draw call of an effect animation (0x002B81E0 -> 0x002ADAB8)
     * that also moves the animation on by one frame (its clock: the float 0x10432D94 in a fight). Skipped, every
     * rollback of n frames set that clock n frames back -- found by T5_RB_NET_SELFCHECK, section 36. */
    /* Not 0x0009DC04 and 0x00264220 (1.2.8; they were in the list up to 1.2.7): both call the stage's effect
     * emitter 0x000A25A8, which draws random numbers (kNeverCut below, docs/ROLLBACK.md section 36). */
    /* Not 0x001357A0 (1.1.9): it also advances the HUD's health bars -- the orange part that drains after a hit.
     * Cut, a rollback put that animation back to the restored frame and the re-simulated frames did not move it
     * on, so with an unsteady ping the drain stalled and stepped back (HP bars flickering). Running it costs
     * ~0.02 ms per re-simulated frame (rollback pair RTT 120 +-20 ms: game 1.10 vs 1.09 ms) and the bars match a
     * pair without rollbacks frame for frame (docs/ROLLBACK.md "HUD health bars"; tools/hp_bar_check.py). */
};
/* The safety rule of the skips (docs/ROLLBACK.md section 36): a function that can advance one of the game's random
 * number generators is never skipped in a re-simulated frame -- skipped, the re-simulated frame would leave that
 * generator (and whatever the function makes of the numbers: stage effects, particles) in another state than the
 * frame it repeats. These three can: 0x000A25A8 is the stage's effect emitter (its body 0x000A2614 -> 0x000A1740
 * -> 0x000A1768 draws from the title's TLS generator 0x003AFC3C: 970,238 of 2,066,414 calls in the audit over all
 * 33 stages), 0x0009DC04 and 0x00264220 are vtable entries that call it (0x0009DC04: 653,116 of 691,134 calls
 * drew; 0x00264220: none in 316,769 calls, but the same path is there). No other target of the three lists, of the
 * sound hooks or of the sound heap reached a generator, by the call graph of the lifted code or in the audit
 * (T5_RB_CUT_AUDIT=1, rb_cutaudit.cpp). A built-in list or a T5_RB_CUT / T5_RB_CUT2 / T5_RB_DCUT list that names
 * one of them is refused for that entry and says so; T5_RB_CUT_UNSAFE=1 lets a developer measure with it.
 * The second half of the rule: nor is a function that moves something on by a frame while it draws -- its clock would
 * stand still in re-simulated frames. 0x001EC6FC is an effect animation (the health bars' 0x001357A0, section 35,
 * was the first of this kind; it is in no list, and not here because the EU table has no address for it).
 * T5_RB_NET_SELFCHECK=3:4 (rb_net.cpp) compares the whole saved state after rollbacks with and without the skips;
 * no other target left a word behind that anything reads. */
const t5game::Addr kNeverCut[] = { T5K(0x000A25A8), T5K(0x0009DC04), T5K(0x00264220), T5K(0x001EC6FC) };
bool cut_unsafe_ok() { static int v = -1; if (v < 0) { const char* e = getenv("T5_RB_CUT_UNSAFE"); v = e && *e == '1'; } return v != 0; }
bool never_cut(uint32_t a)
{
    if (cut_unsafe_ok()) return false;
    for (uint32_t n : kNeverCut) if (n == a) return true;
    return false;
}
/* The draw thread's side of it (NU::Draw request manager, the thread that
 * turns the lists into GCM commands): its per-packet handlers, cut on every
 * thread but the main one while re-simulating. The lists a re-simulated
 * frame still produces (packets pushed by direct calls) are then skipped
 * instead of processed, and the main thread's two waits on the draw thread
 * (sys_cond_wait in 0x357714, sys_event_queue_receive in 0x380A10) collapse
 * from 1.5 + 0.7-8 ms to ~0.3 ms (run d2, docs/ROLLBACK.md section 10).
 * T5_RB_CUT2=addr,... overrides, T5_RB_CUT2=none disables. */
const t5game::Addr kDrawCut2[] = {
    T5K(0x00392498), T5K(0x00392334), T5K(0x003552E0), T5K(0x00397B54), T5K(0x00385DBC), T5K(0x0032659C), T5K(0x00359A08), T5K(0x0035E998), T5K(0x0035933C),
    T5K(0x00389914), T5K(0x00389B28), T5K(0x00355B78), T5K(0x00385814), T5K(0x0039229C), T5K(0x00364CDC), T5K(0x0036432C), T5K(0x00362FDC), T5K(0x0035ACEC),
};
/* Open-addressed set of guest targets; read on the hot path, written at setup. */
constexpr uint32_t kSetN = 1024;
uint32_t g_cut_key[kSetN];
uint32_t g_cut2_key[kSetN];                  /* T5_RB_CUT2: targets cut on the OTHER threads (the draw thread's packet handlers) */
std::atomic<bool> g_cut_on{ false };
std::atomic<uint32_t> g_cut_only{ 0 };       /* T5_RB_NET_SELFCHECK=4 (tests): only this target is skipped */
inline bool only_ok(uint32_t t) { const uint32_t o = g_cut_only.load(std::memory_order_relaxed); return !o || o == t; }
std::atomic<uint64_t> g_cut_hits{ 0 }, g_cut2_hits{ 0 };
uint32_t g_cut_count = 0, g_cut2_count = 0;
/* What each list should hold and holds (skips_check): 1.2.1 .. 1.2.6 printed "draw cut: 0 built-in targets" and
 * went on -- both vtable lists were read before their initialisers had run (docs/ROLLBACK.md section 36). */
struct ListState { unsigned want = 0, have = 0, zero = 0, refused = 0; const char* from = "built-in"; bool off = false; };
ListState g_ls_cut, g_ls_cut2, g_ls_dcut;
bool g_audit = false;
uint64_t g_tm_tid = 0;                       /* T5_RB_ICALL_TID: time this guest thread instead of the main thread */

/* The rand() shield. The draw passes call the C library's rand()/random()
 * (0x369228, state 0x1074F218 + the lagged generators behind it, 0x10C bytes
 * -- the range the gameplay hash covers) on some stages (18, 24: every
 * frame), so a re-simulated frame without the draw left the generator in a
 * different state from the original frame and the fight's own rand() users
 * diverged. On live frames every cut target now runs with the generator
 * swapped to a private copy (the draw keeps its own random stream) and the
 * fight's state is put back afterwards: the draw can no longer touch it, on
 * either peer, so re-simulating without the draw reproduces it. Nested cut
 * targets share the outermost swap. T5_RB_RANDSHIELD=0 disables it. */
const t5game::Addr kRandState = T5K(0x1074F218u); constexpr uint32_t kRandLen = 0x10Cu;
bool g_shield = false, g_shield_init = false;   /* T5_RB_RANDSHIELD=1: swap the rand() state around the cut targets on live frames (not needed: the draw does not call rand(), see rb_state.cpp kGameSkip) */
uint8_t g_shield_priv[kRandLen];
int g_shield_depth = 0;
std::atomic<uint64_t> g_shield_calls{ 0 };

inline uint32_t slot_of(uint32_t t) { return (t * 2654435761u) & (kSetN - 1); }
bool set_has(const uint32_t* keys, uint32_t t)
{
    for (uint32_t i = slot_of(t), n = 0; n < kSetN; n++, i = (i + 1) & (kSetN - 1)) {
        if (keys[i] == t) return true;
        if (!keys[i]) return false;
    }
    return false;
}
void set_add(uint32_t* keys, uint32_t* count, uint32_t t)
{
    if (!t || set_has(keys, t)) return;
    for (uint32_t i = slot_of(t), n = 0; n < kSetN; n++, i = (i + 1) & (kSetN - 1))
        if (!keys[i]) { keys[i] = t; (*count)++; return; }
}
inline bool cut_has(uint32_t t) { return set_has(g_cut_key, t); }
inline void cut_add(uint32_t t) { set_add(g_cut_key, &g_cut_count, t); }

/* ---- timing ------------------------------------------------------------------- */
struct Tm { uint32_t key; uint32_t calls; uint64_t incl, excl; uint32_t ret0; };
constexpr uint32_t kTmN = 8192;
Tm g_tm[kTmN];
std::atomic<bool> g_tm_on{ false };
bool g_tm_enabled = false;
struct Frame { uint32_t target; uint64_t t0, children; };
Frame g_stk[1024];
int g_sp = 0;
uint64_t g_tsc_hz = 0;

Tm& tm_slot(uint32_t t)
{
    for (uint32_t i = (t * 2654435761u) & (kTmN - 1);; i = (i + 1) & (kTmN - 1)) {
        if (g_tm[i].key == t || g_tm[i].key == 0) { g_tm[i].key = t; return g_tm[i]; }
    }
}

/* ---- the hook ----------------------------------------------------------------- */
int hook(ppu_context* ctx, uint32_t target)
{
    if (ktrace_icall(ctx, target)) return 1;   /* T5_RB_KTRACE: the file manager's requests, the sound library's heap calls */
    if (ctx->thread_id != main_tid()) {
        if (g_cut2_count && g_cut_on.load(std::memory_order_relaxed) && set_has(g_cut2_key, target) && only_ok(target)) {
            ctx->gpr[3] = 0;
            g_cut2_hits.fetch_add(1, std::memory_order_relaxed);
            return 1;
        }
        if (g_audit && g_cut2_count && set_has(g_cut2_key, target)) {
            cut_audit_enter(target, 1, ctx);
            ps3_indirect_call_direct(ctx, target);
            cut_audit_leave();
            return 1;
        }
        if (!g_tm_tid || ctx->thread_id != g_tm_tid) return 0;
    } else {
        if (cut_has(target)) {
            if (g_cut_on.load(std::memory_order_relaxed) && only_ok(target)) {
                ctx->gpr[3] = 0;
                g_cut_hits.fetch_add(1, std::memory_order_relaxed);
                return 1;
            }
            if (g_audit && !g_tm_on.load(std::memory_order_relaxed)) {
                cut_audit_enter(target, 0, ctx);
                ps3_indirect_call_direct(ctx, target);
                cut_audit_leave();
                return 1;
            }
            if (g_shield && !g_tm_on.load(std::memory_order_relaxed)) {
                if (g_shield_depth++ == 0) {
                    uint8_t live[kRandLen];
                    if (!g_shield_init) { g_shield_init = true; memcpy(g_shield_priv, vm_base + kRandState, kRandLen); }
                    memcpy(live, vm_base + kRandState, kRandLen);
                    memcpy(vm_base + kRandState, g_shield_priv, kRandLen);
                    ps3_indirect_call_direct(ctx, target);
                    memcpy(g_shield_priv, vm_base + kRandState, kRandLen);
                    memcpy(vm_base + kRandState, live, kRandLen);
                    g_shield_calls.fetch_add(1, std::memory_order_relaxed);
                } else {
                    ps3_indirect_call_direct(ctx, target);
                }
                g_shield_depth--;
                return 1;
            }
        }
        if (g_tm_tid) return 0;
    }
    if (!g_tm_on.load(std::memory_order_relaxed) || g_sp >= 1024) return 0;
    Frame& f = g_stk[g_sp++];
    f.target = target; f.children = 0; f.t0 = t5p_cycles();
    ps3_indirect_call_direct(ctx, target);
    const uint64_t dt = t5p_cycles() - f.t0;
    g_sp--;
    Tm& t = tm_slot(target);
    t.calls++; t.incl += dt; t.excl += dt - f.children; t.ret0 += (uint32_t)ctx->gpr[3] == 0;
    if (g_sp > 0) g_stk[g_sp - 1].children += dt;
    return 1;
}

uint64_t tsc_hz()
{
    if (g_tsc_hz) return g_tsc_hz;
    LARGE_INTEGER f, a, b; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&a);
    const uint64_t t0 = t5p_cycles();
    do { QueryPerformanceCounter(&b); } while ((b.QuadPart - a.QuadPart) * 50 < f.QuadPart);
    const uint64_t t1 = t5p_cycles();
    g_tsc_hz = (t1 - t0) * (uint64_t)f.QuadPart / (uint64_t)(b.QuadPart - a.QuadPart);
    return g_tsc_hz;
}

} // namespace

void icall_install()
{
    static bool done = false;
    if (done) return;
    done = true;
    if (const char* e = getenv("T5_RB_ICALL_TIMING")) g_tm_enabled = *e == '1';
    if (const char* e = getenv("T5_RB_RANDSHIELD")) g_shield = *e != '0';
    if (g_shield) note("rand() shield around the draw passes: on");
    if (const char* e = getenv("T5_RB_ICALL_TID")) g_tm_tid = (uint64_t)atoi(e);
    if (const char* e = getenv("T5_RB_CUT_AUDIT")) g_audit = *e == '1';
    /* A list that does not go in whole is a fault and is said as one: a zero or repeated address is counted, never
     * dropped in silence (set_add ignores it). The addresses are checked against the lifted code by skips_check(). */
    auto take = [](ListState& ls, const char* name, uint32_t* keys, uint32_t* count, const uint32_t* list, unsigned n, const char* from) {
        ls.want = n; ls.from = from;
        for (unsigned i = 0; i < n; i++) {
            if (!list[i]) ls.zero++;
            if (list[i] && never_cut(list[i])) {   /* the safety rule */
                ls.refused++; ls.want--;
                note("%s: %06X refused -- it draws random numbers or moves an animation on, so it runs in re-simulated frames too (T5_RB_CUT_UNSAFE=1: a developer's measurement)", name, list[i]);
                continue;
            }
            set_add(keys, count, list[i]);
        }
        ls.have = *count;
        if (ls.have == ls.want) note("%s: %u %s targets", name, ls.have, from);
        else note("%s: FAULT -- %u of %u %s targets taken (%u of them zero, the others repeated): the missing ones are NOT skipped in re-simulated frames",
                  name, ls.have, ls.want, from, ls.zero);
    };
    auto parse = [](const char* p, uint32_t* out, unsigned cap) {
        unsigned n = 0;
        while (*p && n < cap) { char* z; uint32_t a = (uint32_t)strtoul(p, &z, 16); if (z == p) break; out[n++] = a; p = z; while (*p == ',' || *p == ' ') p++; }
        return n;
    };
    static uint32_t tmp[kSetN / 2];
    const char* spec2 = getenv("T5_RB_CUT2");
    if (spec2 && !strcmp(spec2, "none")) { g_ls_cut2.off = true; note("draw-thread cut: disabled (T5_RB_CUT2=none)"); }
    else if (spec2 && *spec2) take(g_ls_cut2, "draw-thread cut", g_cut2_key, &g_cut2_count, tmp, parse(spec2, tmp, kSetN / 2), "T5_RB_CUT2");
    else {
        unsigned n = 0;
        for (uint32_t t : kDrawCut2) tmp[n++] = t;
        take(g_ls_cut2, "draw-thread cut", g_cut2_key, &g_cut2_count, tmp, n, "built-in");
    }
    /* T5_RB_CUT: "addr,addr,..." (hex) replaces the built-in cut set; "none"
     * disables the cut (the resim then costs a full frame, as in phase 1). */
    const char* spec = getenv("T5_RB_CUT");
    if (spec && !strcmp(spec, "none")) { g_ls_cut.off = true; note("draw cut: disabled (T5_RB_CUT=none)"); }
    else if (spec && *spec) take(g_ls_cut, "draw cut", g_cut_key, &g_cut_count, tmp, parse(spec, tmp, kSetN / 2), "T5_RB_CUT");
    else {
        unsigned n = 0;
        for (uint32_t t : kDrawCut) tmp[n++] = t;
        take(g_ls_cut, "draw cut", g_cut_key, &g_cut_count, tmp, n, "built-in");
    }
    ps3_icall_hook = hook;
}

/* The loop is about to start and the lifted code is loaded: is everything the re-simulation counts on there?
 * A target that is no lifted function of this program can never be called, so a list with one in it is a list for
 * another program (or one read as zeros): it is taken out and named. */
bool skips_check()
{
    static int result = -1;
    if (result >= 0) return result != 0;
    if (!detour_ready()) { note("SKIPS NOT COMPLETE: the lifted code is not loaded -- nothing could be checked"); return false; }
    std::string bad;
    char t[160];
    auto verify = [&](ListState& ls, const char* name, uint32_t* keys, uint32_t* count) {
        if (ls.off) return;
        unsigned gone = 0;
        std::string names;
        for (uint32_t i = 0; i < kSetN; i++) {
            const uint32_t a = keys[i];
            if (!a || host_of_guest(a)) continue;
            gone++;
            if (names.size() < 80) { snprintf(t, sizeof t, " %06X", a); names += t; }
        }
        if (gone) {   /* rebuild the set without them (open addressing: no holes) */
            static uint32_t keep[kSetN];
            unsigned n = 0;
            for (uint32_t i = 0; i < kSetN; i++) if (keys[i] && host_of_guest(keys[i])) keep[n++] = keys[i];
            memset(keys, 0, sizeof(uint32_t) * kSetN); *count = 0;
            for (unsigned i = 0; i < n; i++) set_add(keys, count, keep[i]);
            ls.have = *count;
        }
        if (gone || ls.have != ls.want) {
            snprintf(t, sizeof t, "%s%s %u of %u (%u zero, %u no function of this program:%s)", bad.empty() ? "" : "; ", name, ls.have, ls.want, ls.zero, gone, names.c_str());
            bad += t;
        }
    };
    verify(g_ls_cut, "draw cut", g_cut_key, &g_cut_count);
    verify(g_ls_cut2, "draw-thread cut", g_cut2_key, &g_cut2_count);
    if (!g_ls_dcut.off && g_ls_dcut.have != g_ls_dcut.want) {
        snprintf(t, sizeof t, "%sdirect-call cut %u of %u", bad.empty() ? "" : "; ", g_ls_dcut.have, g_ls_dcut.want);
        bad += t;
    }
    const char* what = nullptr;
    if (!sound_hooks_ok(&what)) { bad += bad.empty() ? "" : "; "; bad += what; }
    if (!sndheap_ok(&what)) { bad += bad.empty() ? "" : "; "; bad += what; }
    if (!rand_ok(&what)) { bad += bad.empty() ? "" : "; "; bad += what; }
    auto said = [](const ListState& ls, char* o, size_t cap) { if (ls.off) snprintf(o, cap, "off"); else snprintf(o, cap, "%u/%u", ls.have, ls.want); };
    char a[24], b[24], c[24];
    said(g_ls_cut, a, sizeof a); said(g_ls_cut2, b, sizeof b); said(g_ls_dcut, c, sizeof c);
    if (bad.empty()) note("skips: all in -- draw cut %s, draw-thread cut %s, direct-call cut %s, sound hooks, sound heap, random generators", a, b, c);
    else note("SKIPS NOT COMPLETE: %s -- what is missing runs in re-simulated frames as in a normal frame (slower, never wrong)", bad.c_str());
    result = bad.empty() ? 1 : 0;
    return result != 0;
}

/* ---- the direct-call cut (latency branch) ---------------------------------------
 * The vtable cut above cannot reach work the scene update calls directly. The
 * stack profile of re-simulated frames in the netplay loop (T5_RB_NET_SAMPLE,
 * docs/ROLLBACK.md section 26) still had ~30 % of their time in render-side
 * functions reached that way; those go through entry detours (rb_detour.cpp)
 * to a stub that returns at once while the cut is on (re-simulated frames,
 * main thread only), and run normally otherwise. Each entry was checked with
 * the gameplay hash of re-simulated frames (test mode, 0 mismatches) and in
 * netplay pairs. T5_RB_DCUT=addr,... replaces the list, T5_RB_DCUT=none
 * disables it. */
namespace {
const t5game::Addr kDetourCut[] = {
    /* 0x31F778 begins a render pass on the graphics object ([r2-0x5A8]: lwmutex,
     * 0x383FC8(obj+0x80, obj+0x24)) and sets the byte at [r2-0x1044]; its
     * partner 0x31F7A8 ends the pass only when that byte is set, then clears
     * it. Only the begin is cut: a pass begun by a frame that ran normally is
     * still ended normally, whatever frame the end falls in (cutting both broke
     * that pairing when the cut switched on or off between the two calls). The
     * pair was ~14 % of a re-simulated frame. */
    T5K(0x0031F778),
    /* 0x2AAD50: the effects' draw (called by 0x2ABC04 / 0x2AB498, which ignore
     * its r3): NU packet calls, the render pass above, 0x15AD9C / 0x15B01C.
     * A whole function (stdu -0x190 ... addi r1,400; blr), unlike the tails
     * below. ~13 % of a re-simulated frame; test run d5: 0 gameplay-hash
     * mismatches in 1 404 re-simulated boundaries; pairs RC1/RC2 at RTT 150
     * in sync, displayed-frame p99 24 vs 26 ms without it. */
    T5K(0x002AAD50),
    /* Frame-time branch (docs/ROLLBACK.md section 33). The stack profile of
     * cut re-simulated frames (test mode, 6-frame rollbacks, T5_RB_CUT_TAIL=0,
     * run p1 against prof6b) still had a fifth of the game's time in model
     * rendering reached by direct calls. 0x1549FC and 0x1548C0 (tried as
     * "tails" before, see below) are the bodies of two whole functions that
     * start 0x28 bytes earlier: 0x1549D4 / 0x154898 load a global render list
     * (TOC -0x4070 / -0x4078), push the frame (stdu -0xC0) and draw every node
     * of it (0x155FF8 / 0x155F78 -> 0x155178 -> 0x35375C, the node's virtual
     * draw): ~10 % of a re-simulated frame. 0x0A25A8 (whole: stdu -0x140) sets
     * a render context up (0x154A3C .. 0x154E14 setters, matrices) and draws a
     * list through 0x1549D4: ~8 %, called from the fighter node and 0x26651C.
     * 0x35D894 (whole: stdu -0x70) hands a camera/projection record to the NU
     * renderer (0x35E388: matrix setup, 0x358538 / 0x35874C): ~5 %. Test mode
     * v1/v2 (3-frame rollbacks every 12 frames through a whole match with KOs,
     * with and without the drawn tail frame): 0 gameplay-hash mismatches in
     * 1 947 and 996 re-simulated boundaries; p1 (6-frame rollbacks): 0 in 1 668.
     * Tried and left out: 0x1118E0 (particles), 0x158CBC, 0x2AB46C (effects):
     * together they changed gameplay words 0x100996B4.. after a round change
     * and one run aborted (c2, c5). */
    T5K(0x001549D4), T5K(0x00154898), T5K(0x0035D894),
    /* Not 0x000A25A8 (1.2.8; in the list from 1.1.x to 1.2.7): the stage's effect emitter draws random numbers
     * (kNeverCut above). What it draws through 0x001549D4 is still skipped; what is left of it in a re-simulated
     * frame is the render context's set-up and the emitter itself. */
};
/* Tried and left out: 0x1549FC / 0x1548C0 (model render calls) and, on their
 * own, 0x15AD9C / 0x15B01C: they are function TAILS the function finder split
 * off (no stdu: they restore v28-v31 and pop a 0xC0-byte frame a predecessor
 * pushed). Returning from one at once leaves the guest stack pointer off by
 * that frame: two pairs at RTT 150 (abA1, abA2) called through a garbage
 * pointer within a minute. A cut target must be a whole function. */
constexpr int kDcutN = 32;
GuestFn g_dcut_orig[kDcutN];
uint32_t g_dcut_addr[kDcutN];
std::atomic<uint64_t> g_dcut_hits{ 0 };
int g_dcut_n = 0;
/* Only while a match is being fought (phase word 17, the match not decided:
 * 0x1008EBD5 == 0). After the deciding KO the render pass also leads the
 * result-screen records at 0x1008E690..0x1008E6C0 (in the gameplay hash;
 * test runs d1/d2: 2 mismatching re-simulated frames ~860 frames after the
 * KO, 0 in ~1400 fighting frames), so those frames re-simulate with it. */
const t5game::Addr kPhaseWord = T5K(0x1008F070u), kMatchOver = T5K(0x1008EBD5u);
inline bool fighting() { uint32_t v; memcpy(&v, vm_base + kPhaseWord, 4); return _byteswap_ulong(v) == 17 && vm_base[kMatchOver] == 0; }
template <int I> void dcut_hook(ppu_context* ctx)
{
    if (g_cut_on.load(std::memory_order_relaxed) && ctx->thread_id == main_tid() && fighting() && only_ok(g_dcut_addr[I])) {
        ctx->gpr[3] = 0;
        g_dcut_hits.fetch_add(1, std::memory_order_relaxed);
        return;
    }
    if (g_audit && ctx->thread_id == main_tid() && fighting()) {
        cut_audit_enter(g_dcut_addr[I], 2, ctx);
        g_dcut_orig[I](ctx);
        cut_audit_drain(ctx);
        cut_audit_leave();
        return;
    }
    g_dcut_orig[I](ctx);
}
template <int... I> constexpr std::array<GuestFn, sizeof...(I)> dcut_table(std::integer_sequence<int, I...>) { return { { &dcut_hook<I>... } }; }
const std::array<GuestFn, kDcutN> kDcutHooks = dcut_table(std::make_integer_sequence<int, kDcutN>{});
} // namespace

void dcut_install()
{
    static bool done = false;
    if (done || !detour_ready()) return;
    done = true;
    std::vector<uint32_t> list(std::begin(kDetourCut), std::end(kDetourCut));
    const char* spec = getenv("T5_RB_DCUT");
    cut_audit_install();
    if (spec && !strcmp(spec, "none")) { list.clear(); g_ls_dcut.off = true; }
    else if (spec && *spec) {
        list.clear();
        for (const char* p = spec; *p;) { char* z; uint32_t a = (uint32_t)strtoul(p, &z, 16); if (z == p) break; list.push_back(a); p = z; while (*p == ',' || *p == ' ') p++; }
    }
    std::string ok, bad;
    unsigned refused = 0;
    for (uint32_t a : list) {
        if (g_dcut_n >= kDcutN) break;
        if (a && never_cut(a)) {   /* the safety rule */
            refused++;
            note("direct-call cut: %06X refused -- it draws random numbers or moves an animation on, so it runs in re-simulated frames too (T5_RB_CUT_UNSAFE=1: a developer's measurement)", a);
            continue;
        }
        if (detour(a, kDcutHooks[g_dcut_n], &g_dcut_orig[g_dcut_n])) { g_dcut_addr[g_dcut_n++] = a; char t[16]; snprintf(t, sizeof t, " %06X", a); ok += t; }
        else { char t[16]; snprintf(t, sizeof t, " %06X", a); bad += t; }
    }
    g_ls_dcut.want = (unsigned)list.size() - refused; g_ls_dcut.have = (unsigned)g_dcut_n; g_ls_dcut.refused = refused;
    if (g_ls_dcut.off) note("direct-call cut in re-simulated frames: disabled (T5_RB_DCUT=none)");
    else if (bad.empty()) note("direct-call cut in re-simulated frames: %d function(s)%s", g_dcut_n, ok.c_str());
    else note("direct-call cut in re-simulated frames: FAULT -- %d of %u function(s)%s; NOT installed (zero, no function of this program or no detour):%s",
              g_dcut_n, g_ls_dcut.want, ok.c_str(), bad.c_str());
}
uint64_t dcut_hits() { return g_dcut_hits.load(); }

void cut_set(bool on) { g_cut_on = on; }
void cut_only(uint32_t target) { g_cut_only = target; }
uint32_t cut_target(uint32_t i)
{
    for (uint32_t k = 0; k < kSetN; k++) if (g_cut_key[k] && i-- == 0) return g_cut_key[k];
    for (uint32_t k = 0; k < kSetN; k++) if (g_cut2_key[k] && i-- == 0) return g_cut2_key[k];
    for (int k = 0; k < g_dcut_n; k++) if (i-- == 0) return g_dcut_addr[k];
    return 0;
}
uint64_t cut_hits() { return g_cut_hits.load() + g_cut2_hits.load(); }

void icall_timing_start()
{
    if (!g_tm_enabled) return;
    g_sp = 0;
    g_tm_on = true;
}

void icall_timing_stop(const char* tag)
{
    if (!g_tm_enabled || !g_tm_on) return;
    g_tm_on = false;
    const double ms = 1000.0 / (double)tsc_hz();
    std::vector<const Tm*> v;
    uint64_t total_excl = 0;
    for (const Tm& t : g_tm) if (t.key) { v.push_back(&t); total_excl += t.excl; }
    std::sort(v.begin(), v.end(), [](const Tm* a, const Tm* b) { return a->excl > b->excl; });
    logline("I --- %s: %zu targets, %.2f ms exclusive in total, sorted by exclusive time ---", tag, v.size(), total_excl * ms);
    for (size_t i = 0; i < v.size() && i < 80; i++)
        logline("I %08X calls %u ret0 %u incl %.3f ms excl %.3f ms", v[i]->key, v[i]->calls, v[i]->ret0, v[i]->incl * ms, v[i]->excl * ms);
    std::sort(v.begin(), v.end(), [](const Tm* a, const Tm* b) { return a->incl > b->incl; });
    logline("I --- %s: sorted by inclusive time ---", tag);
    for (size_t i = 0; i < v.size() && i < 60; i++)
        logline("I %08X calls %u ret0 %u incl %.3f ms excl %.3f ms", v[i]->key, v[i]->calls, v[i]->ret0, v[i]->incl * ms, v[i]->excl * ms);
    memset(g_tm, 0, sizeof g_tm);
}

} // namespace rb
