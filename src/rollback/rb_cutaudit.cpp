/*
 * T5_RB_CUT_AUDIT=1: what the functions the re-simulation skips do to the game's random generators
 * (docs/ROLLBACK.md section 36, "The safety rule").
 *
 * On LIVE frames every call of a skip target -- the vtable cut, the draw thread's cut, the direct-call cut and the
 * sound entries -- runs between cut_audit_enter() and cut_audit_leave(). While a target is on the calling thread's
 * stack
 *   - every entry of a generator FUNCTION is counted for it and for the targets around it (entry detours; the TLS
 *     generator through rb_rand.cpp's own hook, which also says whether the draw came from the scene's stream or
 *     from a private one), and
 *   - on the main thread the generator STATES are digested before and after the call: the Mersenne Twister, the C
 *     library's rand() with the lagged tables behind it, the main thread's TLS generator, the scene's LCG word and
 *     the fight generator. On other threads a change of shared memory can be the main thread's, so there only the
 *     function counts hold.
 * rb_cut_audit.log gets one line per target, rewritten every few seconds. The audit only watches: nothing is
 * skipped differently with it, and it is off unless the switch is set. US program only (t5game::us_only).
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <atomic>
#include <mutex>
#include <string>
#include <utility>

#include "ppu_recomp.h"
#include "rb.h"
#include "rb_detour.h"
#include "../platform/t5_addr.h"
#include "../platform/t5_game.h"   /* us_only: the audit knows the US program's generators only */

extern "C" uint8_t* vm_base;
/* The lifted code's pending tail jump (ppu_lifter's g_trampoline_fn: a function that ends in a jump to another one
 * stores it and returns; its CALLER then runs it, DRAIN_TRAMPOLINE). In the game-DLL build the DLL owns it. */
#ifdef PS3_GAME_DLL
extern "C" void (**(*ppu_game_tramp_slot)(void))(void*);
#define T5_TRAMPOLINE (*ppu_game_tramp_slot())
#else
extern "C" PPU_THREAD_LOCAL void (*g_trampoline_fn)(void*);
#define T5_TRAMPOLINE g_trampoline_fn
#endif

namespace rb {

namespace {

/* Every generator function the lifted code has. Found by the multipliers and tempering masks of the usual
 * generators over all 23,059 functions (0x6C078965, 0x9D2C5680 / 0xEFC60000, 0x19660D / 0x3C6EF35F, 0x41C64E6D,
 * 0xDEECE66D, 0x343FD, 69069, 0x9E3779B9, 0x5851F42D: the other hits were TOC offsets and compare constants). The
 * scene's LCG (x -> 5x + 3 at 0x1008F0C4) has no function of its own: the fight logic steps it inline, so it is
 * only in the state digests. */
struct GenFn { uint32_t addr; const char* name; };
constexpr GenFn kGenFn[] = {
    { T5_US(0x00066784u), "mt-seed" },     /* Mersenne Twister: seed (state 0x10095168) */
    { T5_US(0x000667E4u), "mt-array" },    /*   seed by array */
    { T5_US(0x00066950u), "mt" },          /*   draw */
    { T5_US(0x00369228u), "rand" },        /* the C library's rand() (state 0x1074F218) */
    { T5_US(0x003692A0u), "lag-a" },       /*   the lagged tables behind it, filled by x * 0x41C64E6D + 12345 */
    { T5_US(0x00369330u), "lag-b" },
    { T5_US(0x001621D0u), "lcg2" },        /* a second x * 0x6C078965 generator (state through TOC -0x3E10) */
    { T5_US(0x000E859Cu), "fight" },       /* the fight's 48-bit generator (state 0x1008F0D0) */
};
constexpr int kGenFnN = (int)(sizeof kGenFn / sizeof kGenFn[0]);
constexpr int kGenTlsScene = kGenFnN, kGenTlsPriv = kGenFnN + 1, kGenN = kGenFnN + 2;
const char* gen_name(int g) { return g < kGenFnN ? kGenFn[g].name : g == kGenTlsScene ? "tls-scene" : "tls-private"; }

/* the states, main thread */
constexpr uint32_t kMt = T5_US(0x10095168u), kCRand = T5_US(0x1074F218u), kSceneLcg = T5_US(0x1008F0C4u), kFightGen = T5_US(0x1008F0D0u);
constexpr uint32_t kMtLen = 0x9C0, kCRandLen = 0x10C, kFightLen = 0x10;
constexpr uint32_t kTlsTail = 0x10094u, kTlsTailLen = 0x88u;
enum { kDgMt, kDgCRand, kDgTls, kDgScene, kDgFight, kDgN };
const char* const kDgName[kDgN] = { "mt", "rand", "tls", "scene-lcg", "fight" };

bool g_on = false;
uint32_t g_main_tls = 0;
GuestFn o_gen[kGenFnN];
bool g_gen_on[kGenFnN];

constexpr int kLrN = 6;
struct Row {
    uint32_t target; int list;
    std::atomic<uint64_t> calls{ 0 }, with_gen{ 0 }, gen[kGenN], dg[kDgN], dg_calls{ 0 };
    std::atomic<uint64_t> own{ 0 };              /* generator entries with this target the innermost one on the stack */
    std::atomic<uint32_t> lr[kLrN];              /* the first few distinct callers of a generator under this target */
    char chain[400];                             /* the guest call chain of the first of them (under g_mu) */
};
constexpr int kRows = 160;
Row g_rows[kRows];
std::atomic<int> g_rows_n{ 0 };
std::atomic<uint64_t> g_total[kGenN];        /* every entry of a generator, inside a skip target or not: the watch works */
std::mutex g_mu;
const char* const kListName[] = { "cut", "cut2", "dcut", "sound" };

struct Level { Row* row; uint64_t dg[kDgN]; bool digested, used; };
thread_local Level t_lv[24];
thread_local int t_n = 0;

Row* row_of(uint32_t target, int list)
{
    const int n = g_rows_n.load(std::memory_order_acquire);
    for (int i = 0; i < n; i++) if (g_rows[i].target == target && g_rows[i].list == list) return &g_rows[i];
    std::lock_guard<std::mutex> lk(g_mu);
    const int m = g_rows_n.load(std::memory_order_relaxed);
    for (int i = n; i < m; i++) if (g_rows[i].target == target && g_rows[i].list == list) return &g_rows[i];
    if (m >= kRows) return nullptr;
    g_rows[m].target = target; g_rows[m].list = list;
    g_rows_n.store(m + 1, std::memory_order_release);
    return &g_rows[m];
}

uint64_t digest(uint32_t ea, uint32_t len)
{
    uint64_t h = 0x9E3779B97F4A7C15ull;
    const uint8_t* p = vm_base + ea;
    uint32_t i = 0;
    for (; i + 8 <= len; i += 8) { uint64_t w; memcpy(&w, p + i, 8); h = (h ^ w) * 0x100000001B3ull; h ^= h >> 29; }
    for (; i < len; i++) h = (h ^ p[i]) * 0x100000001B3ull;
    return h;
}
void digests(uint64_t* out)
{
    out[kDgMt] = digest(kMt, kMtLen);
    out[kDgCRand] = digest(kCRand, kCRandLen);
    out[kDgTls] = g_main_tls ? digest(g_main_tls, 4) ^ digest(g_main_tls + kTlsTail, kTlsTailLen) : 0;
    out[kDgScene] = digest(kSceneLcg, 4);
    out[kDgFight] = digest(kFightGen, kFightLen);
}

template <int I> void h_gen(ppu_context* ctx)
{
    cut_audit_gen(I, ctx);
    o_gen[I](ctx);
}
template <int... I> void install_gens(std::integer_sequence<int, I...>)
{
    ((g_gen_on[I] = detour(kGenFn[I].addr, h_gen<I>, &o_gen[I])), ...);
}

time_t g_last_dump = 0;
} // namespace

bool cut_audit_on() { return g_on; }

void cut_audit_install()
{
    static bool done = false;
    if (done || !detour_ready()) return;
    done = true;
    const char* e = getenv("T5_RB_CUT_AUDIT");
    if (!e || *e != '1') return;
    if (!t5game::us_only("cut audit (T5_RB_CUT_AUDIT)")) return;
    install_gens(std::make_integer_sequence<int, kGenFnN>{});
    std::string off;
    int watched = 0;
    for (int i = 0; i < kGenFnN; i++) {
        if (g_gen_on[i]) watched++;
        else { off += ' '; off += kGenFn[i].name; }
    }
    g_on = true;
    g_last_dump = time(nullptr);
    note("cut audit: on (T5_RB_CUT_AUDIT=1; rb_cut_audit.log) -- %d generator functions watched%s%s", watched,
         off.empty() ? "" : "; NOT watched (no detour):", off.c_str());
}

void cut_audit_enter(uint32_t target, int list, ppu_context* ctx)
{
    if (t_n >= 24) { t_n++; return; }
    Level& l = t_lv[t_n++];
    l.row = row_of(target, list);
    l.used = false;
    l.digested = false;
    if (!l.row) return;
    l.row->calls.fetch_add(1, std::memory_order_relaxed);
    if (ctx->thread_id == main_tid()) {
        if (!g_main_tls && ctx->gpr[13] >= 0x7000) g_main_tls = (uint32_t)ctx->gpr[13] - 0x7000u;
        digests(l.dg);
        l.digested = true;
    }
}

/* Three of the six direct-call targets (0xA25A8, 0x154898, 0x1549D4) are a prologue and a jump: their body is the
 * function they jump to, which the caller would run after the hook has returned -- outside the audit. Run it here
 * instead (the caller then finds nothing pending; the order of execution is the same). The first audit runs did
 * not, and counted no generator call for 0xA25A8, whose body draws twice per call on every stage. */
void cut_audit_drain(ppu_context* ctx)
{
    while (T5_TRAMPOLINE) {
        void (*tf)(void*) = T5_TRAMPOLINE;
        T5_TRAMPOLINE = nullptr;
        tf((void*)ctx);
    }
}

void cut_audit_leave()
{
    if (--t_n >= 24 || t_n < 0) { if (t_n < 0) t_n = 0; return; }
    Level& l = t_lv[t_n];
    if (!l.row) return;
    if (l.used) l.row->with_gen.fetch_add(1, std::memory_order_relaxed);
    if (l.digested) {
        uint64_t now[kDgN];
        digests(now);
        bool any = false;
        for (int i = 0; i < kDgN; i++) if (now[i] != l.dg[i]) { l.row->dg[i].fetch_add(1, std::memory_order_relaxed); any = true; }
        if (any) l.row->dg_calls.fetch_add(1, std::memory_order_relaxed);
    }
}

void cut_audit_gen(int gen, ppu_context* ctx)
{
    g_total[gen].fetch_add(1, std::memory_order_relaxed);
    const int n = t_n < 24 ? t_n : 24;
    const uint32_t lr = (uint32_t)ctx->lr;
    for (int i = 0; i < n; i++) {
        Level& l = t_lv[i];
        if (!l.row) continue;
        l.row->gen[gen].fetch_add(1, std::memory_order_relaxed);
        l.used = true;
        if (i == n - 1) l.row->own.fetch_add(1, std::memory_order_relaxed);
        for (int k = 0; k < kLrN; k++) {
            uint32_t have = l.row->lr[k].load(std::memory_order_relaxed);
            if (have == lr) break;
            if (have == 0) {
                if (!l.row->lr[k].compare_exchange_strong(have, lr, std::memory_order_relaxed) && have != lr) continue;
                if (k == 0) {
                    std::lock_guard<std::mutex> lk(g_mu);
                    snprintf(l.row->chain, sizeof l.row->chain, "%s", guest_backtrace(14).c_str());
                }
                break;
            }
        }
    }
}
void cut_audit_tls(bool priv, ppu_context* ctx) { if (g_on) cut_audit_gen(priv ? kGenTlsPriv : kGenTlsScene, ctx); }

void cut_audit_dump(bool force)
{
    if (!g_on) return;
    const time_t now = time(nullptr);
    if (!force && now - g_last_dump < 5) return;
    g_last_dump = now;
    FILE* o = fopen("rb_cut_audit.tmp", "w");
    if (!o) return;
    fprintf(o, "# list target calls calls_with_a_generator_call | generator function entries | main-thread calls that changed a generator state | entries with the target innermost, their callers, the first call chain\n");
    fprintf(o, "all 000000 calls 0 with_gen 0 |");
    for (int g = 0; g < kGenN; g++) fprintf(o, " %s %llu", gen_name(g), (unsigned long long)g_total[g].load());
    fprintf(o, " | changed 0:\n");
    const int n = g_rows_n.load(std::memory_order_acquire);
    for (int i = 0; i < n; i++) {
        Row& r = g_rows[i];
        fprintf(o, "%s %06X calls %llu with_gen %llu |", kListName[r.list], r.target, (unsigned long long)r.calls.load(), (unsigned long long)r.with_gen.load());
        for (int g = 0; g < kGenN; g++) if (r.gen[g].load()) fprintf(o, " %s %llu", gen_name(g), (unsigned long long)r.gen[g].load());
        fprintf(o, " | changed %llu:", (unsigned long long)r.dg_calls.load());
        for (int d = 0; d < kDgN; d++) if (r.dg[d].load()) fprintf(o, " %s %llu", kDgName[d], (unsigned long long)r.dg[d].load());
        if (r.lr[0].load()) {
            fprintf(o, " | own %llu callers", (unsigned long long)r.own.load());
            for (int k = 0; k < kLrN; k++) if (r.lr[k].load()) fprintf(o, " %08X", r.lr[k].load());
            std::lock_guard<std::mutex> lk(g_mu);
            fprintf(o, " | first chain: %s", r.chain);
        }
        fprintf(o, "\n");
    }
    fclose(o);
    remove("rb_cut_audit.log");
    rename("rb_cut_audit.tmp", "rb_cut_audit.log");
}

} // namespace rb
