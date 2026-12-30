/*
 * The title's thread-local random generator, made a function of the match
 * (desync hunt, docs/NETPLAY.md "Desync hunt").
 *
 * 0x3AFC3C is the generator most of the game draws from: a shuffled LCG
 * (x * 0x19660D + 0x3C6EF35F, a 32-word Bays-Durham table) kept in the
 * calling thread's TLS -- TLS+0 the state, +0x10094 a "seeded" byte, +0x10098
 * the last draw, +0x1009C the table; every draw is made by the main thread, so
 * it is the main thread's TLS block (0x0E000000). Netplay reseeded the
 * Mersenne Twister and the C rand() at its sync points, never this one, and
 * two kinds of callers share it:
 *
 *   - the scene (menus, the game mode, the fight: the scene task 0x10BD8 ->
 *     0x25D708 -> 0x54A34 -> 0x5160C -> 0x15498): the fighters, their move
 *     effects, the camera (0x878CC: the angle and distance of a camera move,
 *     drawn here) and the game mode's set-up at FIGHT START;
 *   - the effect and stage tasks beside it (0x108C0 -> 0xB8370 / 0x9DD90 /
 *     0x1FBE08, and 0x268418's stage emitter 0xA1768, ~10 draws a frame):
 *     particles, and bursts of 9-11 draws when an effect first plays -- on
 *     the frame its data has come in from the file thread, which no loader
 *     drain waits for, so a frame or a few apart on two PCs (runs t4_a/t4_b:
 *     the burst at frame 470 in one run, 477 in the other).
 *
 * So the camera of the fight drew numbers that depended on (a) the whole
 * history of the process -- a game that had played other opponents and one
 * just started began FIGHT START with different states (the owner's 1.0.0
 * logs: every frame different from the first compared one, after an opponent
 * switch) -- and (b) when effect data finished loading. The camera itself is
 * left out of the netplay hashes as cosmetic, but it is not: the camera-
 * projected screen x of the fighters (+0x6C8 of a fighter block, 0x10090708 /
 * 0x10090FD8, also left out) decides at 0x808D8 which of them stands on the
 * left (+0x1C2/+0x1C3), and with it which way an up or down tap sidesteps. Two
 * PCs with different camera draws turned the same sidestep different ways and
 * the fight came apart (runs r1/r2/s1: two runs of one scripted match, no
 * network, no rollback, the camera and then the fighters' input apart from
 * frame 1546).
 *
 * The fix (tls_rand_install, tls_rand_reseed):
 *   - the scene draws from the TLS generator as before; every other draw on
 *     the main thread (outside the scene task) comes from private generators
 *     in host memory, one per call site (priv_draw, desync hunt 2: stage 27's
 *     crowd), so effects and stage emitters cannot move the scene's sequence,
 *     whenever they run (and a rollback's draw cut, which skips some of them
 *     in re-simulated frames, cannot either);
 *   - netplay reseeds the TLS generator (and the private streams) at every
 *     sync point (frame 0 of a session, every scene barrier) from the match
 *     seed, like the Twister and rand(), so the history of the process no
 *     longer reaches the match.
 * T5_TLS_RAND=0 turns both off (the old behaviour, for comparisons).
 *
 * Diagnostics: T5_RAND_TRACE=1 counts rand() (0x369228) and TLS-generator calls
 * per thread and caller (rb_rand.log, every 10 s), =2 logs each distinct
 * caller chain of the TLS generator once, =3 per frame how many draws came
 * from inside the fight update (0x15498) and from elsewhere, and the state,
 * =4 every draw of the fight's generator 0xE859C and of the TLS generator
 * with frame, state, actors and caller chain (rb_lcg.log; docs/NETPLAY.md
 * "Desync hunt 2").
 */
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../platform/t5_win.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <atomic>
#include <map>
#include <mutex>
#include <string>
#include <tuple>
#include <utility>

#include "ppu_recomp.h"
#include "rb.h"
#include "rb_detour.h"
#include "../replay/blob.h"
#include "../platform/t5_addr.h"   /* T5A(): this program's address of a US address (EU Online) */
#include "../netplay/netplay.h"
#include "rb_rand_sites.h"

extern "C" uint32_t t5_df_mode_cur(void);    /* src/directfight/df_fight.cpp: the mode manager's current / next mode */
extern "C" uint32_t t5_df_mode_next(void);

namespace rb {

namespace {
const t5game::Addr kRand = T5K(0x369228u);        /* C library rand(): traced only */
const t5game::Addr kTlsRand = T5K(0x3AFC3Cu);     /* the TLS generator */
const t5game::Addr kSceneTask = T5K(0x10BD8u);    /* the scene task's update: menus, game mode, fight */
constexpr uint32_t kTlsSeeded = 0x10094u, kTlsLast = 0x10098u, kTlsTable = 0x1009Cu;
constexpr uint32_t kA = 0x19660Du, kC = 0x3C6EF35Fu;

GuestFn o_rand = nullptr, o_tls_rand = nullptr, o_scene = nullptr;
bool g_on = true, g_isolating = false;
int g_trace = 0;
thread_local int t_scene = 0;                /* main thread: inside the scene task */
std::atomic<uint64_t> g_private_draws{ 0 };

/* The private generators: the same algorithm, in host memory (main thread
 * only), one per call site (the guest return address of the draw). Not all of
 * these draws are cosmetic: stage 27's set-up (0xCB9A0, from the stage task
 * 0x271ABC during the loading) gives each of its 21 crowd controllers a timer of
 * rand() % 2000 + 1000, and when a timer runs out a crowd fighter starts a move
 * in the fight's own actor loop (0x17768 -> 0xF1A74), which draws from the
 * fight's generator 0x1008F0D0 -- the one the two fighters' moves draw from
 * too. With one private stream the timers depended on how many emitter and
 * effect draws came before them (thousands at frame 0, as many as the PC's
 * frames before the session took), so two PCs (or two runs of one scripted
 * match) gave the crowd different timers, a crowd fighter started a move on
 * one and not the other ~800 frames in, and every later move of the fighters
 * drew different numbers (+0x176 of a fighter block): the stage 27 Steve vs
 * Hwoarang desyncs of the e2e runs, in lockstep and rollback alike. A stream
 * per call site, restarted from the match seed at every sync point, makes
 * each site's numbers depend on its own calls only: the stage set-up's are
 * the same on every PC, and the emitters' and effects' (their count follows
 * the PC's timing) stay among themselves. */
struct Shuffle { uint32_t s = 0x6E5D3C2Bu, last = 0, tab[32] = {}; bool init = false; };
uint32_t shuffle_draw(Shuffle& p)
{
    if (!p.init) {
        for (int i = 0; i < 8; i++) p.s = p.s * kA + kC;
        for (int i = 0; i < 32; i++) { p.s = p.s * kA + kC; p.tab[i] = p.s; }
        p.last = p.tab[31];
        p.init = true;
    }
    p.s = p.s * kA + kC;
    const uint32_t i = p.last & 31;
    p.last = p.tab[i];
    p.tab[i] = p.s;
    return p.last & 0x3FFFFFFFu;
}
constexpr int kSites = 256;                  /* open addressing; ~40 sites seen in a match */
struct Site { uint32_t lr; Shuffle g; } g_sites[kSites];
uint32_t g_site_seed = 0x6E5D3C2Bu;
uint32_t g_sites_used = 0;
Shuffle g_overflow;                          /* more sites than slots: one shared stream (never seen) */
std::atomic<uint64_t> g_site_reseed{ 0 };    /* bit 32: a sync point's seed (low word) waits for the main thread */
uint32_t priv_draw(uint32_t lr)
{
    if (const uint64_t r = g_site_reseed.exchange(0, std::memory_order_acquire)) {
        for (Site& s : g_sites) s.lr = 0;
        g_site_seed = (uint32_t)r ^ 0x6E5D3C2Bu;
        g_sites_used = 0;
        g_overflow = Shuffle{};
    }
    uint32_t h = (lr * 0x9E3779B1u) >> 24;
    for (int n = 0; n < kSites; n++, h = (h + 1) & (kSites - 1)) {
        Site& s = g_sites[h];
        if (s.lr == lr) return shuffle_draw(s.g);
        if (s.lr == 0) {
            s.lr = lr;
            s.g = Shuffle{};
            uint32_t seed_site = lr;
            if (np::cross_program() && t5game::game() == t5game::Game::EU_ONLINE && !rand_site_us(lr, &seed_site)) {
                fprintf(stderr, "[rollback] FATAL: mixed-program private RNG caller 0x%08X has no proven US identity\n", lr);
                fflush(stderr);
                abort();
            }
            s.g.s = rand_site_seed(g_site_seed, seed_site);
            g_sites_used++;
            return shuffle_draw(s.g);
        }
    }
    return shuffle_draw(g_overflow);
}

/* ---- diagnostics (T5_RAND_TRACE) ---- */
std::mutex g_mu;
std::map<std::pair<uint64_t, uint32_t>, uint64_t> g_calls;                    /* rand(): (thread, caller) */
std::map<std::tuple<uint64_t, uint32_t, uint32_t>, uint64_t> g_tls_calls;     /* TLS generator: (thread, r13, caller) */
ULONGLONG g_last_dump = 0;
FILE* g_log = nullptr;
FILE* trace_log() { if (!g_log) g_log = fopen("rb_rand.log", "w"); return g_log; }

void trace_dump_locked()
{
    const ULONGLONG now = GetTickCount64();
    if (now - g_last_dump < 10000) return;
    g_last_dump = now;
    FILE* f = trace_log();
    if (!f) return;
    fprintf(f, "--- calls by guest thread and caller (last 10 s), main thread %llu, private draws %llu\n",
            (unsigned long long)main_tid(), (unsigned long long)g_private_draws.load());
    for (auto& kv : g_calls) fprintf(f, "rand(): tid %llu lr %08X calls %llu\n", (unsigned long long)kv.first.first, kv.first.second,
                                     (unsigned long long)kv.second);
    for (auto& kv : g_tls_calls) fprintf(f, "TLS rng: tid %llu r13 %08X lr %08X calls %llu\n", (unsigned long long)std::get<0>(kv.first),
                                         std::get<1>(kv.first), std::get<2>(kv.first), (unsigned long long)kv.second);
    fflush(f);
    g_calls.clear(); g_tls_calls.clear();
}

void trace_tls(ppu_context* ctx, bool priv)
{
    std::lock_guard<std::mutex> lk(g_mu);
    g_tls_calls[{ ctx->thread_id, priv ? 0u : (uint32_t)ctx->gpr[13], (uint32_t)ctx->lr }]++;
    if (g_trace == 3) {
        static uint32_t cur = UINT32_MAX, nf = 0, no = 0, np = 0;
        const uint32_t f = sim_frame();
        if (f != cur) {
            if (cur != UINT32_MAX && trace_log())
                fprintf(g_log, "F %u fight %u other %u private %u state %08X\n", cur, nf, no, np,
                        _byteswap_ulong(*(const uint32_t*)(vm_base + (uint32_t)ctx->gpr[13] - 0x7000u)));
            cur = f; nf = no = np = 0;
        }
        if (priv) np++;
        else if (guest_backtrace(16).find("func_00015498") != std::string::npos) nf++;
        else no++;
    }
    if (g_trace == 2) {
        static std::map<std::string, int> chains;
        std::string c = guest_backtrace(24);
        if (chains[c]++ == 0 && trace_log())
            fprintf(g_log, "TLS rng chain (frame %u, mode %u->%u, phase %u%s): %s\n", sim_frame(), t5_df_mode_cur(), t5_df_mode_next(),
                    _byteswap_ulong(*(const uint32_t*)(vm_base + T5A(0x1008F070u))), priv ? ", private" : "", c.c_str());
    }
    trace_dump_locked();
}

void h_scene(ppu_context* ctx)
{
    t_scene++;
    o_scene(ctx);
    t_scene--;
}

/* The scene's small LCG at 0x1008F0C4 (x -> 5x + 3; +0x64 of the battle
 * object 0x1008F060): the fight logic steps it (0x15A40, the moves' events:
 * which camera, which effect variant) and so did the ambient sound task
 * 0xA9140 -> 0xA8DB8 beside the scene, which picks a random delay for its next
 * sound from it -- but only when its last sound has stopped playing (0xAC814),
 * which follows the audio clock and how long the PC's frames take. Two PCs then
 * stepped the scene's LCG a different number of times, a later camera pick
 * differed, and the camera's projected fighter positions decide the sidestep
 * side (rb_rand.cpp header): the Steve vs Hwoarang desyncs of the e2e runs
 * fin_b_rb and f1 (camera matrix 0x100996E0..0x1009971F and its copies at
 * 0x100A0990 / 0x100A3B10 / 0x100A3B90 apart from ~1,000-2,000 frames into the
 * fight, no rollback near). The task now steps a private copy: the scene's
 * word is swapped out while it runs. */
const t5game::Addr kSoundTask = T5K(0xA9140u), kSceneLcg = T5K(0x1008F0C4u);
GuestFn o_sound_task = nullptr;
uint32_t g_sound_lcg = 0;
bool g_sound_lcg_init = false;
std::atomic<uint64_t> g_sound_task_runs{ 0 };
inline uint32_t gr32(uint32_t a) { uint32_t v; memcpy(&v, vm_base + a, 4); return _byteswap_ulong(v); }
inline void gw32(uint32_t a, uint32_t v) { v = _byteswap_ulong(v); memcpy(vm_base + a, &v, 4); }
void h_sound_task(ppu_context* ctx)
{
    if (!g_isolating || t_scene || ctx->thread_id != main_tid()) { o_sound_task(ctx); return; }
    const uint32_t scene = gr32(kSceneLcg);
    if (!g_sound_lcg_init) { g_sound_lcg = scene ^ 0x5A5A5A5Au; g_sound_lcg_init = true; }
    gw32(kSceneLcg, g_sound_lcg);
    o_sound_task(ctx);
    g_sound_lcg = gr32(kSceneLcg);
    gw32(kSceneLcg, scene);
    g_sound_task_runs.fetch_add(1, std::memory_order_relaxed);
}

FILE* g_lcg_log = nullptr;   /* T5_RAND_TRACE=4 (below) */
void h_tls_rand(ppu_context* ctx)
{
    const bool priv = g_isolating && t_scene == 0 && ctx->thread_id == main_tid();
    if (g_trace) trace_tls(ctx, priv);
    cut_audit_tls(priv, ctx);   /* T5_RB_CUT_AUDIT=1: a skipped function drew (rb_cutaudit.cpp); nothing otherwise */
    if (g_lcg_log)
        fprintf(g_lcg_log, "%u TLS %c t%llu s%d lr %08X %s\n", sim_frame(), priv ? 'P' : 'S', (unsigned long long)ctx->thread_id, t_scene,
                (uint32_t)ctx->lr, guest_backtrace(10).c_str());
    if (priv) {
        ctx->gpr[3] = (uint64_t)priv_draw((uint32_t)ctx->lr);
        g_private_draws.fetch_add(1, std::memory_order_relaxed);
        return;
    }
    o_tls_rand(ctx);
}

/* T5_RAND_TRACE=4: every draw of the 48-bit-style LCG 0xE859C (state * 0xDEECE66D
 * + 0xB; the scene's generator at 0x1008F0D0 and any other state word), with
 * the frame, the state before and the caller chain (rb_lcg.log) */
const t5game::Addr kLcg3 = T5K(0xE859Cu);
GuestFn o_lcg3 = nullptr;
/* the actor each enclosing fight function was called for (r3), logged with a draw */
const t5game::Addr kCtxFns[] = { T5K(0x15A40u), T5K(0x1958Cu), T5K(0x19944u), T5K(0xFD094u), T5K(0xEF688u), T5K(0x14618u), T5K(0xF4690u), T5K(0xF1A74u),
                                 T5K(0xE9284u), T5K(0xDB2A4u), T5K(0xEF7BCu), T5K(0xF0594u), T5K(0x39964u), T5K(0x17768u) };
constexpr int kCtxN = (int)(sizeof kCtxFns / sizeof kCtxFns[0]);
GuestFn o_ctx[kCtxN];
struct CtxE { uint32_t fn, r3; };
thread_local CtxE t_ctx[32];
thread_local int t_nctx = 0;
template <int I> void h_ctx(ppu_context* ctx)
{
    if (t_nctx < 32) t_ctx[t_nctx] = { kCtxFns[I], (uint32_t)ctx->gpr[3] };
    t_nctx++;
    o_ctx[I](ctx);
    t_nctx--;
}
template <int... I> void install_ctx(std::integer_sequence<int, I...>)
{
    int ok = 0;
    ((ok += detour(kCtxFns[I], h_ctx<I>, &o_ctx[I]) ? 1 : 0), ...);
    note("  draw context: %d of %d fight functions", ok, kCtxN);
}
void h_lcg3(ppu_context* ctx)
{
    const uint32_t st = (uint32_t)ctx->gpr[3];
    const uint32_t before = gr32(st);
    if (!g_lcg_log) g_lcg_log = fopen("rb_lcg.log", "w");
    if (g_lcg_log) {
        std::string c;
        for (int i = 0; i < t_nctx && i < 32; i++) { char b[24]; snprintf(b, sizeof b, " %X:%08X", t_ctx[i].fn, t_ctx[i].r3); c += b; }
        fprintf(g_lcg_log, "%u t%llu s%d %08X %08X [%s ] %s\n", sim_frame(), (unsigned long long)ctx->thread_id, t_scene, st, before,
                c.c_str(), guest_backtrace(14).c_str());
    }
    o_lcg3(ctx);
}
/* (=4) also: the fight's hit resolution 0x17744 (its flag and counter words) and
 * the reaction start 0xF1A28 (r3, r4) */
GuestFn o_res = nullptr, o_react = nullptr;
void h_res(ppu_context* ctx)
{
    if (g_lcg_log) {
        const uint32_t pf = gr32(T5A(0x4686ECu)), pc = gr32(T5A(0x4686E4u)), pl = gr32(T5A(0x4686E8u)), pm = gr32(T5A(0x4686F0u));
        fprintf(g_lcg_log, "%u RES flag %08X ctr %08X p1 %08X p2 %08X mode %08X\n", sim_frame(), pf ? gr32(pf) : 0, pc ? gr32(pc) : 0,
                pl ? gr32(pl) : 0, pl ? gr32(pl + 4) : 0, pm ? gr32(pm + 0x28) : 0);
    }
    o_res(ctx);
}
void h_react(ppu_context* ctx)
{
    if (g_lcg_log) fprintf(g_lcg_log, "%u REACT %08X %08X %s\n", sim_frame(), (uint32_t)ctx->gpr[3], (uint32_t)ctx->gpr[4], guest_backtrace(3).c_str());
    o_react(ctx);
}

void h_rand(ppu_context* ctx)
{
    { std::lock_guard<std::mutex> lk(g_mu); g_calls[{ ctx->thread_id, (uint32_t)ctx->lr }]++; trace_dump_locked(); }
    o_rand(ctx);
}
} // namespace

/* Main thread, before the scene runs (static init in the exe build; the
 * game-DLL build: the first frame boundary, once the lifted table is out). */
void rand_install()
{
    static bool done = false;
    if (done || !detour_ready()) return;
    done = true;
    { const char* e = getenv("T5_TLS_RAND"); g_on = !(e && *e == '0'); }
    { const char* e = getenv("T5_RAND_TRACE"); g_trace = (e && *e >= '1' && *e <= '4') ? *e - '0' : 0; }
    if (g_trace == 4) { note("LCG 0x%06X: draws traced (rb_lcg.log): %s", (uint32_t)kLcg3, detour(kLcg3, h_lcg3, &o_lcg3) ? "yes" : "not detourable");
                      g_lcg_log = fopen("rb_lcg.log", "w");
                      note("  0x17744 %d, 0xF1A28 %d", detour(T5A(0x17744u), h_res, &o_res), detour(T5A(0xF1A28u), h_react, &o_react));
                      install_ctx(std::make_integer_sequence<int, kCtxN>{}); g_trace = 0; }
    if (g_trace) note("rand(): calls traced (T5_RAND_TRACE=%d): %s", g_trace, detour(kRand, h_rand, &o_rand) ? "yes" : "not detourable");
    if (!g_on && !g_trace) return;
    const bool scene = g_on && detour(kSceneTask, h_scene, &o_scene);
    const bool tls = detour(kTlsRand, h_tls_rand, &o_tls_rand);
    g_isolating = g_on && scene && tls;
    const bool sound = g_isolating && detour(kSoundTask, h_sound_task, &o_sound_task);
    note("TLS random generator: %s; the scene's LCG 0x%08X: %s", g_isolating ? "the scene's own stream; effect and stage draws from private ones, one per call site (T5_TLS_RAND=0: shared)"
                                     : !g_on ? "shared (T5_TLS_RAND=0)" : "the detours could not be installed -- one shared stream (desyncs possible)",
         (uint32_t)kSceneLcg, sound ? "the ambient sound task steps its own copy" : "shared with the ambient sound task");
}

/* Netplay's sync points (frame 0 of a session, every scene barrier): the TLS
 * generator of the main thread (its TLS block at tls_base) starts over from the
 * seed -- its state word, and the "seeded" byte cleared, so the next draw fills
 * the table from it as the game's first draw ever did. */
void tls_rand_reseed(uint32_t tls_base, uint32_t seed, bool streams)
{
    if (!g_on || !tls_base || !vm_base) return;
    const uint32_t be = _byteswap_ulong(seed);
    memcpy(vm_base + tls_base, &be, 4);
    vm_base[tls_base + kTlsSeeded] = 0;
    memset(vm_base + tls_base + kTlsLast, 0, 4 + 32 * 4);
    (void)kTlsTable;
    if (streams) g_site_reseed.store((1ull << 32) | seed, std::memory_order_release);   /* the private streams (main thread, next draw) */
}

uint64_t rand_private_draws() { return g_private_draws.load(); }

/* ---- the private streams under a rollback ---- */
namespace {
struct StreamSnap {
    uint32_t tag = 0;                        /* frame + 1 */
    uint32_t seed = 0, used = 0, sound_lcg = 0;
    bool sound_init = false;
    uint64_t pending = 0;
    Shuffle overflow;
    Site sites[kSites];
};
constexpr uint32_t kStreamHist = 32;         /* boundaries kept: the rollback window is 8 frames, the early one a few more */
StreamSnap* g_stream_hist = nullptr;
int g_streams_on = -1;
std::atomic<uint64_t> g_streams_restored{ 0 }, g_streams_missed{ 0 };
bool streams_on()
{
    if (g_streams_on < 0) {
        const char* e = getenv("T5_RB_RAND_STREAMS");
        g_streams_on = !(e && *e == '0');
        if (g_streams_on) g_stream_hist = new StreamSnap[kStreamHist];
        note("private random streams: %s", g_streams_on ? "saved at every frame boundary and put back by a rollback"
                                                       : "not rolled back (T5_RB_RAND_STREAMS=0)");
    }
    return g_streams_on != 0;
}
} // namespace

void rand_streams_save(uint32_t f)
{
    if (!g_isolating || !streams_on()) return;
    StreamSnap& s = g_stream_hist[f % kStreamHist];
    s.tag = f + 1;
    s.seed = g_site_seed; s.used = g_sites_used; s.sound_lcg = g_sound_lcg; s.sound_init = g_sound_lcg_init;
    s.pending = g_site_reseed.load(std::memory_order_relaxed);
    s.overflow = g_overflow;
    memcpy(s.sites, g_sites, sizeof g_sites);
}

void rand_streams_restore(uint32_t f)
{
    if (!g_isolating || !streams_on()) return;
    const StreamSnap& s = g_stream_hist[f % kStreamHist];
    if (s.tag != f + 1) {                    /* older than the history: the streams run on, as before 1.2.8 */
        if (g_streams_missed.fetch_add(1, std::memory_order_relaxed) < 3) note("private random streams: no copy of boundary %u -- not put back", f);
        return;
    }
    if (g_site_reseed.load(std::memory_order_relaxed)) return;   /* a sync point's seed waits: the next draw starts every stream over anyway */
    g_site_seed = s.seed; g_sites_used = s.used; g_sound_lcg = s.sound_lcg; g_sound_lcg_init = s.sound_init;
    g_site_reseed.store(s.pending, std::memory_order_relaxed);
    g_overflow = s.overflow;
    memcpy(g_sites, s.sites, sizeof g_sites);
    g_streams_restored.fetch_add(1, std::memory_order_relaxed);
}

bool rand_ok(const char** what)
{
    if (!g_on || g_isolating) return true;   /* T5_TLS_RAND=0 is a choice, not a fault */
    *what = "random generators (the scene task / TLS generator detours are not installed: one shared stream)";
    return false;
}

bool rand_capture(std::vector<uint8_t>* out)
{
    if (!out || t_scene) return false;    /* main thread at a completed frame boundary */
    rv::Writer w;
    w.pod(uint32_t{1});
    w.pod(uint32_t{(g_on ? 1u : 0u) | (g_isolating ? 2u : 0u)});
    w.pod(g_site_seed); w.pod(g_sites_used);
    w.pod(g_site_reseed.load(std::memory_order_relaxed));
    w.pod(g_private_draws.load(std::memory_order_relaxed));
    auto save_shuffle = [&w](const Shuffle& s) {
        w.pod(s.s); w.pod(s.last); w.pod(s.tab); w.pod(uint32_t{s.init ? 1u : 0u});
    };
    for (const Site& s : g_sites) { w.pod(s.lr); save_shuffle(s.g); }
    save_shuffle(g_overflow);
    w.pod(g_sound_lcg); w.pod(uint32_t{g_sound_lcg_init ? 1u : 0u});
    *out = std::move(w.bytes);
    return true;
}

bool rand_restore(const std::vector<uint8_t>& data, bool apply)
{
    rv::Reader r{data};
    uint32_t version, flags, seed, used, sound_lcg, sound_init;
    uint64_t pending, draws;
    Site sites[kSites];
    Shuffle overflow;
    if (!r.pod(&version) || version != 1 || !r.pod(&flags) ||
        flags != ((g_on ? 1u : 0u) | (g_isolating ? 2u : 0u)) || !r.pod(&seed) || !r.pod(&used) ||
        used > kSites || !r.pod(&pending) || (pending && (pending >> 32) != 1u) || !r.pod(&draws)) return false;
    auto read_shuffle = [&r](Shuffle* s) {
        uint32_t init;
        if (!r.pod(&s->s) || !r.pod(&s->last) || !r.pod(&s->tab) || !r.pod(&init) || init > 1u) return false;
        s->init = init != 0;
        return true;
    };
    uint32_t count = 0;
    for (int i = 0; i < kSites; i++) {
        if (!r.pod(&sites[i].lr) || !read_shuffle(&sites[i].g)) return false;
        if (sites[i].lr) {
            count++;
            for (int j = 0; j < i; j++) if (sites[j].lr == sites[i].lr) return false;
        }
    }
    if (count != used || !read_shuffle(&overflow) || !r.pod(&sound_lcg) || !r.pod(&sound_init) ||
        sound_init > 1u || !r.done()) return false;
    if (!apply) return true;
    memcpy(g_sites, sites, sizeof g_sites);
    g_site_seed = seed; g_sites_used = used; g_overflow = overflow;
    g_site_reseed.store(pending, std::memory_order_release);
    g_private_draws.store(draws, std::memory_order_relaxed);
    g_sound_lcg = sound_lcg; g_sound_lcg_init = sound_init != 0;
    return true;
}

namespace {
struct AutoInstall { AutoInstall() { rand_install(); } } g_auto;   /* the exe build: the table is there at static init */
}

} // namespace rb
