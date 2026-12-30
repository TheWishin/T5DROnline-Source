/* Rollback netplay loop -- see rb_net.h. */
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../platform/t5_win.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <algorithm>
#include <atomic>

#include "rb.h"
#include "rb_state.h"
#include "rb_net.h"
#include "rb_detour.h"   /* shadowtrace_boundary (diagnostics) */
#include "rb_cost_hist.h"   /* trimmed means of the rollback cost samples (1.2.3) */
#include "../netplay/replay.h"   /* a replay plays back with the loop it was recorded with */
#include "../netplay/replay_paths.h"
#include "../platform/t5_addr.h"   /* T5A(): this program's address of a US address (EU Online) */

extern "C" uint8_t* vm_base;
extern "C" void lat_log_(char kind, const char* fmt, ...);   /* ps3recomp patch 0034: PS3_LATENCY_LOG */
extern "C" volatile int g_lat_log_on;
#define LATLOG(...) do { if (g_lat_log_on) lat_log_(__VA_ARGS__); } while (0)
extern "C" int cellAtrac_rb_live_rings(uint32_t* ea, uint32_t* size, int cap);   /* patch 0024 */
extern "C" void cellAtrac_rb_rolled_back(void);   /* patch 0024/0025: the title's stream reader was rewound with it */
extern "C" int t5_df_game_mode(void);             /* src/directfight/df_fight.cpp: the game's mode manager is in the game mode (4) */
extern "C" int32_t t5_sem_count(uint32_t id);          /* src/netplay/t5_hooks.cpp: a kernel semaphore's count */
extern "C" long cellSpurs_jobs_run(void);              /* ps3recomp patch 0039: SPURS jobs run so far */
extern "C" int t5_sem_set_count(uint32_t id, int32_t v);
extern "C" void cellGcm_skip_ticks(int n);             /* ps3recomp patch 0080: give up exactly n frames (time sync) */
extern "C" void cellGcm_display_margin_min_ms(double ms);   /* ps3recomp patch 0080: the display lock's margin, at least */

namespace rb { namespace net {

namespace {
const t5game::Addr kMinVblanks = T5K(0x106D4D98);  /* present pacing: min vblanks per frame (u64) */
bool g_enabled = false, g_active = false, g_verbose = false, g_skipsound = true;   /* T5_RB_NET_SKIPSOUND=0 keeps the sound update in re-simulated frames */
bool g_offered = false, g_timesync = true;
uint32_t g_start = 0, g_maxpred = 8;
/* Lockstep windows (every input confirmed before a frame runs, so nothing is
 * predicted and no rollback can later reach into them):
 *   T5_RB_NET_WARMUP      frames after the loop starts and after every next
 *                         match's sync point. 420 in phases 4-9, when a rollback
 *                         into the stage still streaming in broke the game (test
 *                         f1) and one across the intro phases left the peers a
 *                         phase apart (e150). With direct fight the intro rule
 *                         below covers both, so the default is 0 then.
 *   T5_RB_NET_LOAD_LOCK   frames after a load completed outside the intro (60).
 *   T5_RB_NET_PHASE_LOCK  frames after a fight phase change seen at a live
 *                         boundary. 600 in phases 6-9, because transitions
 *                         re-simulated with the sound update skipped came out a
 *                         phase apart (e50/g50, the round end). With the sound
 *                         side run in re-simulated frames (rb_sound.cpp) the KO,
 *                         round end and match end re-simulate like any frame;
 *                         the windows made the game crawl at high latency (input
 *                         delay 1, RTT 150: one-way latency per frame), so the
 *                         default is 0 (docs/ROLLBACK.md section 20). */
uint32_t g_warmup = 420;
uint32_t g_saved_minvb[2] = { 0, 1 };   /* the present's min vblanks (u64) before start() zeroed it */
uint32_t g_started_at = 0;
const t5game::Addr kPhaseWord = T5K(0x1008F070u);
uint32_t g_phase_lock = 0, g_lock_until = 0, g_last_phase = 0xFFFFFFFFu, g_phase_changes = 0;
/* Direct fight: the first frames after the intro (phase <= 12 -> 17, "Fight!") run in lockstep. The title starts the
 * stage's music in the last intro frame or the first fight frame, whichever the stream thread's timing gives; started
 * in the first fight frame and then re-simulated by a rollback (with input delay 0 nearly always: the peer's input of
 * that frame comes 2-3 frames late), the title's music manager never again faded, stopped or started a track -- that
 * stage's music for the rest of the session (t5-flash-121, 1.2.2; the sound hooks keep the library calls from being
 * made twice, but what the stream side wrote back into the restored frame is lost). With an input delay of 2 or more
 * the inputs of these frames are already there: no wait. T5_RB_NET_FIGHT_LOCK=0 = 1.2.1. */
uint32_t g_fight_lock = 3;
uint32_t g_load_lock = 60;       /* T5_RB_NET_LOAD_LOCK: lockstep frames after a load completed (loader drain waited) */
uint32_t g_loads = 0;
/* The fight intro takes no input. From the match-start barrier to "Fight!"
 * the phase word is 7..12 (7: the game mode starts, 8-12: stage and character
 * intros, 17: fighting; select screens use 1-5). With direct fight, a frame
 * whose input is decided at a boundary in those phases gets neutral input on
 * both PCs -- this side sends neutral, and predicts neutral for the peer's
 * frames decided in the same phases (the intro runs on timers and loads, not
 * on input, so both PCs see the same phases at the same boundaries). The
 * intro then has no mispredictions, no rollback ever reaches into it, and the
 * loads that happen there (stage, characters, voice banks) need no lockstep:
 * the intro runs at full speed at any latency. T5_RB_NET_INTRO=0 turns it off. */
/* The game mode's first frames come before phase 7: the select mode hands
 * over with the phase word at 5, the game mode sets 0, then 2, then 7 (probe
 * of an offline fight: FIGHT START at phase 2, 7 one frame later). The first
 * boundary of a session (lockstep frame 0) is one of them: a press sampled
 * there went out (release dry run 0.1.6: the harness pressed at frame 2), the
 * peer had predicted neutral, rolled back 9 frames into the fight's first
 * loading frames, and its loading never finished -- the other PC waited at
 * the loading's end until it gave the match up. So in the game mode
 * (t5_df_game_mode(): mode 4) every phase up to 12 is intro; at a select
 * screen (mode 6, phases 0-5) the driver's presses must go through. */
bool g_intro_rule = false;
uint8_t  g_phase_at[4096]; uint32_t g_phase_tag[4096];   /* phase word at the boundary of frame f (before f ran) */
bool     g_intro_flag[4096];                             /* ... and whether that boundary was in the intro */
bool intro_phase(uint32_t p, bool game_mode) { return p <= 12 && (p >= 7 || game_mode); }
bool intro_at(uint32_t b) { return g_intro_rule && g_phase_tag[b % 4096] == b + 1 && g_intro_flag[b % 4096]; }
/* The post-match rule (rematch-fix). From the boundary at which the game shows
 * the match decided (game mode, fight phase 17, the decided byte 0x1008EBD5 set)
 * until the game leaves for the select screen, both players' input is a
 * function of the game state at the boundary that decides it, the same on
 * both PCs: neutral, and a START press of 3 frames every 20 frames from 40
 * frames after the decision until the game asks for the select mode -- what
 * the direct-fight driver did by hand (hold + skip the replay and win pose,
 * docs/DIRECTFIGHT.md "After the match"). This side sends it and predicts it
 * for the peer, so the post-match frames have no mispredictions and no
 * rollback re-simulates them. Before, the driver's START presses (and the
 * last mashed input before the hold) were predicted as "the last input
 * repeats": rollbacks all through the KO, the replay skip and the result
 * screen, where the game loads (win pose, result, the select screen) on its
 * file and draw request threads -- whose requests a restore rewound under
 * them: the abort in NU::File::RequestManager at a match end under a choppy
 * opponent (docs/ROLLBACK.md section 30, "what is left"), 2 in 6 match ends
 * with fight_flow_test --stutter 60 --mash. T5_RB_NET_POSTMATCH=0: off. */
const t5game::Addr kDecidedByte = T5K(0x1008EBD5u);
constexpr uint16_t kStartBit = 0x0008u;          /* START in PadInput::buttons (DIGITAL1 low byte) */
bool g_post_rule = true;
uint32_t g_post_tag[4096], g_post_start[4096];   /* boundary f: post-match since g_post_start (0 = not) */
np::PadInput g_post_in[4096];                     /* ... and the input the rule decides there */
uint32_t g_post_frames = 0;
extern "C" uint32_t t5_df_mode_next(void);
extern "C" uint32_t t5_df_mode_cur(void);
/* The select screen of a rematch runs in lockstep (rematch-fix): every frame
 * there waits for the peer's input instead of predicting it. Both drivers
 * press their own player's cursor there, the game loads the portraits and
 * models those presses ask for on its request threads, and a rollback
 * re-simulating such a press rewound requests under those threads (an fd
 * left open per crossing -- archive opens at fd 6 and 7 -- then the same
 * NU::File::RequestManager abort, at the next fight's loading). The select
 * screen takes a few seconds at most; in lockstep it runs at the speed the
 * round trip allows (full speed up to ~2 x the input delay in frames).
 * T5_RB_NET_SELECT_LOCK=0: off. */
bool g_select_lock = true;
uint32_t g_select_lock_frames = 0;
bool g_fighting[4096];                             /* boundary f: fighting, match not decided */
void post_record(uint32_t f)
{
    const bool fight = g_intro_rule && g_post_rule && t5_df_game_mode() && rd32(kPhaseWord) == 17;
    const bool decided = fight && vm_base[kDecidedByte] != 0;
    /* it begins where the decided byte comes up during the fight -- not where a
     * new fight starts with the last match's byte still set (a rematch: the
     * byte is cleared some frames into it) */
    const uint32_t p = f - 1;
    const bool prev_ok = f > 0 && g_post_tag[p % 4096] == p + 1;
    uint32_t start = 0;
    if (decided && prev_ok) {
        if (g_post_start[p % 4096]) start = g_post_start[p % 4096];
        else if (g_fighting[p % 4096]) start = f;
    }
    np::PadInput in = np::kNeutral;
    if (start) {
        const uint32_t s = f - start;
        if (s >= 40 && (s - 40) % 20 < 3 && t5_df_mode_next() != 6) in.buttons = kStartBit;
    }
    g_post_start[f % 4096] = start;
    g_fighting[f % 4096] = fight && !decided;
    g_post_in[f % 4096] = in;
    g_post_tag[f % 4096] = f + 1;
}
bool post_at(uint32_t b, np::PadInput* in)
{
    if (g_post_tag[b % 4096] != b + 1 || !g_post_start[b % 4096]) return false;
    *in = g_post_in[b % 4096];
    return true;
}
uint32_t g_intro_frames = 0;
double g_wait_acc_ms = 0;   /* time the next live frame waited for the peer (speed accounting) */
/* time sync */
constexpr int kLeadWinMax = 60;
int g_lead_win = 20, g_ts_interval = 10, g_ts_max = 2;
bool g_ts_flip = false;          /* T5_RB_NET_TS_FLIP=1: take the sleep in the flip wait (delays the whole pipeline; stalled run n9, off) */
LARGE_INTEGER g_t_frame0; uint32_t g_frames_timed = 0; double g_frame_ms = 1000.0 / 60.0;   /* measured frame time (last 60 live frames) */   /* T5_RB_NET_TS=win,interval,max: averaging window, frames between sleeps, max frames per sleep */
int g_lead_mine[kLeadWinMax], g_lead_theirs[kLeadWinMax]; int g_lead_n = 0;
uint32_t g_last_sleep_frame = 0;
/* rollback-smooth-115: a correction skips whole vblank ticks (cellGcm_skip_ticks) instead of
 * sleeping at the boundary; T5_RB_NET_TS_MODE=sleep is the old way (ts_correct) */
bool g_ts_drop_mode = true;
int g_ts_drop_max = 1;                  /* ticks per correction (T5_RB_NET_TS's max in sleep mode) */
double g_ts_min = 1.0;                 /* T5_RB_NET_TS_MIN: the advantage (frames) that calls for a correction */
uint32_t g_ts_hold = 0;                 /* no lead samples before this frame: a correction's effect is on its way */
/* rollback-smooth-115: the display lock (ps3recomp patch 0034) puts the vblank tick the 99th
 * percentile of what frames cost (tick -> present) + 1.5 ms before the display's vblank; a frame
 * that re-simulates costs more, and at 180 ms ~26 pictures per side and match were shown twice
 * because a frame (with a rollback or without) came too late for its refresh. While the loop runs
 * against a peer the margin is at least T5_RB_NET_DISPLAY_MARGIN ms (3.5; ~2 ms more from the pad
 * to the screen): ~12 (docs/ROLLBACK.md section 34). */
double g_display_margin = 3.5;
int g_delay = 0;

/* per-frame history, by frame number */
constexpr uint32_t kHist = 4096;
uint64_t     g_hash[kHist];      uint32_t g_hash_tag[kHist];      /* H[f] at the boundary of f */
np::PadInput g_used[kHist];      uint32_t g_used_tag[kHist];      /* the remote input frame f was simulated with */
bool         g_pred[kHist];                                       /* ... and whether it was a prediction */

uint32_t g_checked = 0;          /* mispredictions resolved for frames < this */
/* frame-time branch (T5_RB_NET_LAZY, default on): during a re-simulation the
 * boundaries before g_commit_from record no undo log, g_commit_from's only
 * refreshes the shadow (0: off / done) */
bool     g_lazy = true;
uint32_t g_commit_from = 0;
uint32_t g_force_every = 0, g_force_depth = 4, g_forced = 0, g_force_last = UINT32_MAX;
uint32_t g_pagelog_every = 0, g_pagelog_phase[3] = { ~0u, ~0u, ~0u }, g_pagelog_n = 0;   /* T5_RB_PAGELOG */

/* T5_RB_NET_SELFCHECK=1|2|3[:n]|4[:n] (tests, with T5_RB_NET_FORCE; docs/ROLLBACK.md section 36): what a
 * re-simulation leaves different, in one process. The hash of every page of the saved ranges is taken at a forced
 * rollback's boundary -- the state the live frames made -- and again when the re-simulation of the same frames with
 * the same inputs is back at that boundary. Nothing but the restore and the re-simulation is between the two, so a
 * page that differs is one the re-simulation did not bring back to what the live frames had made of it (or one another
 * thread wrote in those milliseconds).
 *   1  every forced rollback as the game does it (the skips on)
 *   2  every second one re-simulates with the skips off: the same process, heap and moment of the match, so pages
 *      that differ with the skips on and not with them off are what the skips leave behind
 *   3  as 2, and the last n (1) re-simulated frames of a "skips on" rollback run whole: what still differs then is
 *      what n full frames did not make good -- state the skipped frames should have moved on, not a frame's scratch
 *      (the renderer's buffers alternate, so scratch needs two frames)
 *   4  as 3, one skip target at a time: the forced rollbacks go round "skips off" and each target of the three
 *      lists alone -- which function leaves what behind
 * rb_selfcheck.log: per configuration (0 = skips off, 1 = all on, else the one target) the differing pages of every
 * check, and per page the number of checks it differed in (addresses and counts only). */
int g_selfchk = 0;
uint32_t g_chk_whole = 1;
uint32_t g_chk_f = UINT32_MAX, g_chk_key = 1;
bool g_chk_off = false;
std::vector<uint64_t> g_chk_a, g_chk_b;
struct ChkCfg { std::vector<uint16_t> in, out, cnt; };
std::vector<std::pair<uint32_t, ChkCfg>> g_chk_cfg;   /* by key, in the order first used */
uint32_t g_chk_total = 0;
/* T5_RB_NET_SELFCHECK_PAGES=addr,... (hex, up to 32 pages): also the words of those pages that differ, with both
 * values: rb_selfcheck_words.log, "check cfg address live re-simulated". It holds game memory: never for the repo. */
std::vector<uint32_t> g_chk_pg;
std::vector<uint8_t> g_chk_pg_a;

void selfcheck_before(uint32_t f)
{
    state_pages(g_chk_a);
    g_chk_pg_a.resize(g_chk_pg.size() * 0x1000);
    for (size_t i = 0; i < g_chk_pg.size(); i++) memcpy(&g_chk_pg_a[i * 0x1000], vm_base + g_chk_pg[i], 0x1000);
    g_chk_f = f;
    g_chk_key = 1; g_chk_off = false;
    if (g_selfchk == 2 || g_selfchk == 3) { g_chk_off = g_forced & 1; g_chk_key = g_chk_off ? 0 : 1; }
    if (g_selfchk == 4) {
        uint32_t n = 0;
        while (cut_target(n)) n++;
        const uint32_t i = g_forced % (n + 1);
        g_chk_off = i == 0;
        g_chk_key = i ? cut_target(i - 1) : 0;
    }
}

void selfcheck_after(uint32_t f)
{
    cut_only(0);
    if (g_chk_f != f || g_chk_a.empty()) return;
    g_chk_f = UINT32_MAX;
    state_pages(g_chk_b);
    if (g_chk_b.size() != g_chk_a.size()) return;
    if (!g_chk_pg.empty())
        if (FILE* fw = fopen("rb_selfcheck_words.log", g_chk_total ? "a" : "w")) {
            for (size_t i = 0; i < g_chk_pg.size(); i++)
                for (uint32_t o = 0; o < 0x1000; o += 4) {
                    uint32_t was, now;
                    memcpy(&was, &g_chk_pg_a[i * 0x1000 + o], 4); memcpy(&now, vm_base + g_chk_pg[i] + o, 4);
                    if (was != now) fprintf(fw, "%u %06X %08X %08X %08X\n", g_chk_total, g_chk_key, g_chk_pg[i] + o, _byteswap_ulong(was), _byteswap_ulong(now));
                }
            fclose(fw);
        }
    const size_t pages = g_chk_a.size() / 2;
    ChkCfg* c = nullptr;
    for (auto& kv : g_chk_cfg) if (kv.first == g_chk_key) c = &kv.second;
    if (!c) { g_chk_cfg.emplace_back(g_chk_key, ChkCfg{}); c = &g_chk_cfg.back().second; c->cnt.assign(pages, 0); }
    uint32_t in = 0, out = 0;
    for (size_t i = 0; i < pages; i++)
        if (g_chk_a[2 * i + 1] != g_chk_b[2 * i + 1]) {
            if (c->cnt[i] < 65535) c->cnt[i]++;
            if ((g_chk_a[2 * i] | g_chk_b[2 * i]) & 1) out++; else in++;
        }
    c->in.push_back((uint16_t)std::min(in, 65535u));
    c->out.push_back((uint16_t)std::min(out, 65535u));
    if (++g_chk_total % 20 && g_chk_total != 1) return;
    FILE* fp = fopen("rb_selfcheck.log", "w");
    if (!fp) return;
    fprintf(fp, "# T5_RB_NET_SELFCHECK=%d: pages of the saved state (%zu) whose hash differs between the live arrival at a forced\n"
                "# rollback's boundary and the arrival after the re-simulation (%u frames, the last %u whole in modes 3 and 4)\n",
            g_selfchk, pages, g_force_depth, g_selfchk >= 3 ? g_chk_whole : 0);
    for (auto& kv : g_chk_cfg) {
        fprintf(fp, "cfg %06X in", kv.first);
        for (uint16_t v : kv.second.in) fprintf(fp, " %u", v);
        fprintf(fp, "\ncfg %06X out", kv.first);
        for (uint16_t v : kv.second.out) fprintf(fp, " %u", v);
        fprintf(fp, "\n");
    }
    for (size_t i = 0; i < pages; i++) {
        bool any = false;
        for (auto& kv : g_chk_cfg) if (kv.second.cnt[i]) any = true;
        if (!any) continue;
        fprintf(fp, "page %08X %s", (uint32_t)(g_chk_b[2 * i] & ~1ull), (g_chk_b[2 * i] & 1) ? "out" : "in");
        for (auto& kv : g_chk_cfg) if (kv.second.cnt[i]) fprintf(fp, " %06X:%u", kv.first, kv.second.cnt[i]);
        fprintf(fp, "\n");
    }
    fclose(fp);
}
uint32_t g_wft_from = 0, g_wft_frames = 0;   /* T5_RB_WFT_NET=from:frames (tests): the write-fault tracer (T5_RB_WFT) over those live frames */   /* T5_RB_NET_FORCE=every[:depth] (tests) */
/* T5_NET_DESYNC_DUMP=1: the gameplay bytes of the last 64 boundaries, written
 * to rb_desync_f<frame>.bin when the peer's hash for that frame differs (both
 * sides do; tools/netplay_memdiff.py diffs the two files) */
constexpr uint32_t kDumpFrames = 64, kDumpBytes = 0x6000;
bool g_dump = false; uint32_t g_dumps = 0;
uint32_t g_dump_from = 1, g_dump_to = 0;   /* T5_RB_DUMP_AT=from:to: rb_frame_f<frame>.bin, the final bytes (tools/rb_equiv_test.py) */
std::string g_dump_layout[kDumpFrames];
uint8_t* g_dump_ring = nullptr; uint32_t g_dump_tag[kDumpFrames], g_dump_len[kDumpFrames];
uint32_t g_hash_sent = 0;        /* final hashes handed over for frames < this */
uint32_t g_floor = 0;            /* no rollback before this frame (start / scene barrier) */
np::PadInput g_last_remote = np::kNeutral;

/* early rollback (T5_RB_NET_EARLY, default on): see early_check() */
bool     g_early_on = true;
uint32_t g_next_f = 0;                   /* the frame of the next live boundary */
uint32_t g_early_f = UINT32_MAX;         /* that boundary began before its tick */
uint32_t g_early_committed = 0;          /* the next boundary's snapshot was taken early (early_commit) */
bool     g_tick_waited = false;
std::atomic<bool> g_early_tick_seen{ false };
LARGE_INTEGER g_early_last_check = {};
void (*g_tick_waiter)(bool came) = nullptr;
/* T5_RB_NET_SAMPLE=N: stack samples of the main thread over the first N
 * rollbacks' re-simulations ("S" lines in T5_RB_LOG, rb_sample.cpp) */
uint32_t g_sample_left = 0;
bool     g_sampling = false;
/* resim in progress */
bool     g_resim = false;
uint32_t g_resim_target = 0;     /* the live frame the resim returns to */
uint32_t g_resim_from = 0;
LARGE_INTEGER g_qpf, g_resim_t0;

/* statistics (reported every 300 frames) */
struct Stats {
    uint32_t frames = 0, rollbacks = 0, resim_frames = 0, max_depth = 0, stalls = 0, predicted = 0, sleeps = 0;
    uint32_t sound_zero = 0;
    double rollback_ms = 0, rollback_ms_max = 0, stall_ms = 0, commit_ms = 0, sleep_ms = 0, lead_sum = 0, restore_ms = 0;
    double stall_ms_lock = 0;   /* of stall_ms: waits in the lockstep windows (match start, loads, phase changes) */
    uint32_t early_rollbacks = 0;   /* rollbacks done before the frame's tick (early) */
    double early_commit_ms = 0;     /* snapshot time taken before the tick (early_commit) */
    double early_wait_ms = 0;       /* time an early boundary waited for its tick */
    uint32_t depth_hist[17] = {};
    uint32_t reader_tokens = 0;     /* restores that gave the reader's completion token back (reader_sem_restore) */
    /* where a re-simulation's time goes (frame-time branch): per re-simulated
     * frame the boundary's snapshot (commit), the rest of the boundary, and the
     * game's own frame (keyread tick, the sim with the cuts, the bypassed
     * present); over the whole rollback the main thread's CPU time against the
     * wall time (the difference: waits on other threads, or preempted) */
    double rs_commit_ms = 0, rs_bnd_ms = 0, rs_game_ms = 0, rs_cpu_ms = 0, rs_wall_ms = 0;
    uint32_t rs_frames_timed = 0;
    double depth_ms[17] = {}, depth_ms_max[17] = {};   /* restore + re-simulation, by depth */
    uint32_t late = 0; double late_ms = 0, late_ms_max = 0;   /* early rollbacks that ended after their tick: how late */
    uint32_t commits_skipped = 0, refreshes = 0;             /* re-simulated boundaries without an undo log (T5_RB_NET_LAZY) */
    long rs_jobs = 0;                                        /* SPURS jobs (skinning) run during re-simulations */
} g_st, g_tot;
LARGE_INTEGER g_t_window;

/* This PC's rollback cost (docs/NETPLAY.md "Online feel and rollback capacity"), measured in fights only: the main
 * thread's CPU time per live frame without the rollbacks in it, the restore, the re-simulated frames' wall time.
 * Handed to the netplay core (np::rb_cost_note) once 30 rollbacks and 600 live frames are in. Host-side numbers
 * only; nothing here changes what the game simulates. */
struct CostAcc {
    uint64_t prev_cyc = 0; bool prev_ok = false;
    uint64_t rb_cyc = 0;                 /* rollback CPU since the last live boundary */
    double live_ms = 0; uint32_t live_n = 0;
    double restore_ms = 0, resim_ms = 0; uint32_t rb_n = 0, resim_n = 0;
    double last_rms = 0;                 /* the current rollback's restore */
    /* The live frame's busy part as wall time: from the boundary that handed the game its frame to the moment the
     * frame is translated and waits for its tick (early_commit's first call). The CPU measure above counts the
     * flip wait's poll as busy (rollback mode polls it), so it is only the fallback without early rollbacks. */
    bool out_live = false;
    double wall_ms = 0; uint32_t wall_n = 0;
    /* 1.2.3: every sample also in a histogram; the netplay core gets their trimmed means (rb_cost_hist.h) */
    rb::CostHist live_h, wall_h, restore_h, resim_h;
    void reset()
    {
        prev_cyc = 0; prev_ok = false; rb_cyc = 0; live_ms = 0; live_n = 0; restore_ms = 0; resim_ms = 0;
        rb_n = 0; resim_n = 0; last_rms = 0; out_live = false; wall_ms = 0; wall_n = 0;
        live_h.reset(); wall_h.reset(); restore_h.reset(); resim_h.reset();
    }
} g_cost;
/* the connection line (line_stats) */
uint32_t g_line_rollbacks = 0, g_line_deepest = 0;

double ms_since(LARGE_INTEGER t0) { LARGE_INTEGER t; QueryPerformanceCounter(&t); return 1000.0 * (double)(t.QuadPart - t0.QuadPart) / (double)g_qpf.QuadPart; }

np::PadInput remote_for(uint32_t g, bool* predicted)
{
    np::PadInput in;
    if (np::rb_remote(g, &in)) { *predicted = false; g_last_remote = in; return in; }
    *predicted = true;
    if (g >= (uint32_t)g_delay && intro_at(g - (uint32_t)g_delay)) return np::kNeutral;   /* the peer sends neutral for it */
    { np::PadInput pm; if (g >= (uint32_t)g_delay && post_at(g - (uint32_t)g_delay, &pm)) return pm; }   /* ... or the post-match rule's input */
    return g_last_remote;   /* prediction: the last confirmed input repeats */
}

void inputs_for(uint32_t g, np::PadInput out[2])
{
    const int slot = np::local_slot();
    bool pred = false;
    np::PadInput rem = remote_for(g, &pred);
    g_used[g % kHist] = rem; g_used_tag[g % kHist] = g + 1; g_pred[g % kHist] = pred;
    if (pred) g_st.predicted++;
    out[slot] = np::rb_local(g);
    out[1 - slot] = rem;
}

/* Host live-boundary times, including rollback resimulation. These are useful
 * CPU diagnostics, but are not display timestamps: use DXGI statistics in
 * PS3_FRAMELOG / PS3_LATENCY_LOG for scanout pacing and repeated refreshes. */
constexpr int kFtBins = 400;     /* 0.5 ms bins up to 200 ms */
uint32_t g_ft_win[kFtBins], g_ft_all[kFtBins], g_ft_fight[kFtBins];
LARGE_INTEGER g_t_live; bool g_t_live_ok = false;
void ft_add(double ms, bool fight)
{
    int b = (int)(ms * 2.0); if (b < 0) b = 0; if (b >= kFtBins) b = kFtBins - 1;
    g_ft_win[b]++; g_ft_all[b]++;
    if (fight) g_ft_fight[b]++;   /* the match being fought (phase 17, not decided): no loads, no intro */
}
/* the match is being fought: direct fight's game mode, phase 17, not decided */
const t5game::Addr kPhaseWordF = T5K(0x1008F070u), kDecidedByteF = T5K(0x1008EBD5u);
bool fighting_now() { return rd32(kPhaseWordF) == 17 && vm_base[kDecidedByteF] == 0 && (!g_intro_rule || t5_df_game_mode()); }
/* re-simulation timing (Stats::rs_*) */
LARGE_INTEGER g_t_bnd_out;   /* when the last boundary handed the game its frame */
bool g_t_bnd_out_ok = false;
uint64_t g_rs_cyc0 = 0;      /* main thread cycles at the rollback's start */
long g_rs_jobs0 = 0;         /* SPURS jobs run at the rollback's start */
double g_rs_restore_ms = 0;
LARGE_INTEGER g_t_tick_seen; /* the swallowed tick of an early boundary */
double g_cyc_per_ms = 0;
double cyc_per_ms()
{
    if (g_cyc_per_ms > 0) return g_cyc_per_ms;
    /* QueryThreadCycleTime counts TSC ticks: measure the TSC against QPC once */
    LARGE_INTEGER f, a, b; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&a);
    const uint64_t t0 = t5p_cycles();
    do { QueryPerformanceCounter(&b); } while ((b.QuadPart - a.QuadPart) * 100 < f.QuadPart);
    const uint64_t t1 = t5p_cycles();
    g_cyc_per_ms = (double)(t1 - t0) * (double)f.QuadPart / (double)(b.QuadPart - a.QuadPart) / 1000.0;
    return g_cyc_per_ms;
}
uint64_t thread_cycles() { return t5p_thread_cycles(); }
double ft_pct(const uint32_t* h, double q)
{
    uint64_t n = 0; for (int i = 0; i < kFtBins; i++) n += h[i];
    if (!n) return 0;
    uint64_t want = (uint64_t)(q * (double)n), acc = 0;
    for (int i = 0; i < kFtBins; i++) { acc += h[i]; if (acc > want) return (i + 1) * 0.5; }
    return kFtBins * 0.5;
}

/* Enough measured (or the session ends with at least a little): this PC's rollback cost to the netplay core. */
void cost_flush(bool session_end)
{
    const uint32_t need_rb = session_end ? 10 : 30, need_live = session_end ? 300 : 600;
    const bool wall = g_cost.wall_n >= need_live;
    if (g_cost.rb_n >= need_rb && (wall || g_cost.live_n >= need_live) && g_cost.resim_n) {
        /* trimmed means (1.2.3): a stall in a few of the window's frames or rollbacks no longer sets the number */
        const double live = wall ? g_cost.wall_h.trimmed() : g_cost.live_h.trimmed();
        const double restore = g_cost.restore_h.trimmed(), resim = g_cost.resim_h.trimmed();
        if (g_verbose || resim < 0.8 * g_cost.resim_h.mean() || live < 0.8 * (wall ? g_cost.wall_h.mean() : g_cost.live_h.mean()))
            note("rbnet: rollback cost window: live %.2f ms (mean %.2f), restore %.2f (%.2f), re-simulated frame %.2f (%.2f): "
                 "the trimmed numbers count", live, wall ? g_cost.wall_h.mean() : g_cost.live_h.mean(), restore,
                 g_cost.restore_h.mean(), resim, g_cost.resim_h.mean());
        np::rb_cost_note(live, restore, resim);
    } else if (!session_end)
        return;   /* keep collecting */
    g_cost.reset();
}

void report()
{
    const double win_ms = ms_since(g_t_window);
    QueryPerformanceCounter(&g_t_window);
    char hist[160]; int n = 0;
    for (int d = 1; d <= 16; d++) if (g_st.depth_hist[d]) n += snprintf(hist + n, sizeof hist - n, " %d:%u", d, g_st.depth_hist[d]);
    const SoundStats ss = sound_stats(true);
    note("rbnet: %u frames in %.1f s (%.1f fps), %u rollbacks (%u frames re-simulated, max depth %u, depth histogram%s), %.2f ms per rollback (max %.2f; "
         "restore %.2f ms of it), %u stalls (%.1f ms, %.1f ms of them in lockstep windows), %u frames ran on predicted input, %u time-sync sleeps (%.0f ms), avg advantage %.2f frames, commit avg %.2f ms, peer ack %u, desync mismatches %u, phase changes %u, "
         "sounds: %u started live, %u kept from a first run, %u new in re-simulated frames, %u from mispredicted frames played on, "
         "stops in re-simulated frames: %u repeats skipped, %u new not applied; %u status answers replayed; music/bank events: %u repeats skipped, %u new; back-to-back rollback passes %u",
         g_st.frames, win_ms / 1000.0, g_st.frames * 1000.0 / (win_ms > 0 ? win_ms : 1), g_st.rollbacks, g_st.resim_frames, g_st.max_depth, n ? hist : " -",
         g_st.rollbacks ? g_st.rollback_ms / g_st.rollbacks : 0.0, g_st.rollback_ms_max,
         g_st.rollbacks ? g_st.restore_ms / g_st.rollbacks : 0.0, g_st.stalls, g_st.stall_ms, g_st.stall_ms_lock, g_st.predicted,
         g_st.sleeps, g_st.sleep_ms, g_st.frames ? g_st.lead_sum / g_st.frames : 0.0,
         g_st.frames ? g_st.commit_ms / g_st.frames : 0.0, np::rb_peer_ack(), np::rb_mismatches(), g_phase_changes,
         ss.started_live, ss.deduped, ss.started_resim, ss.orphaned, ss.stops_kept, ss.stops_suppressed, ss.queries_replayed, ss.events_kept, ss.events_new, ss.passes_back_to_back);
    note("rbnet: frame times (host live boundaries) this window p50 %.1f ms p99 %.1f ms max %.1f ms; whole run p50 %.1f p99 %.1f; intro frames with neutral input %u, post-match frames by rule %u, select screen frames in lockstep %u, loads %u, forced rollbacks %u",
         ft_pct(g_ft_win, 0.5), ft_pct(g_ft_win, 0.99), ft_pct(g_ft_win, 0.99999), ft_pct(g_ft_all, 0.5), ft_pct(g_ft_all, 0.99), g_intro_frames, g_post_frames, g_select_lock_frames, g_loads, g_forced);
    {   /* frame-time branch: p95 too, and the frames of the fight alone (no loads, intro or result screens) */
        uint64_t nf = 0; for (int i = 0; i < kFtBins; i++) nf += g_ft_fight[i];
        note("rbnet: frame times, whole run p50 %.1f p95 %.1f p99 %.1f ms; while fighting (%llu frames) p50 %.1f p95 %.1f p99 %.1f ms",
             ft_pct(g_ft_all, 0.5), ft_pct(g_ft_all, 0.95), ft_pct(g_ft_all, 0.99), (unsigned long long)nf,
             ft_pct(g_ft_fight, 0.5), ft_pct(g_ft_fight, 0.95), ft_pct(g_ft_fight, 0.99));
        char dh[400]; int k = 0;
        for (int d = 1; d <= 16; d++)
            if (g_st.depth_hist[d]) k += snprintf(dh + k, sizeof dh - k, " %d:%.1f/%.1f", d, g_st.depth_ms[d] / g_st.depth_hist[d], g_st.depth_ms_max[d]);
        const double n = g_st.rs_frames_timed ? (double)g_st.rs_frames_timed : 1.0;
        note("rbnet: re-simulated frames %u: per frame commit %.2f ms, rest of the boundary %.2f ms, game frame %.2f ms; "
             "rollbacks: main thread CPU %.1f of %.1f ms wall (%.1f ms not running: waits, preemption); "
             "restore+resim ms by depth (avg/max)%s; early rollbacks that ended after their tick %u (%.2f ms late on average, max %.2f); "
             "boundaries without an undo log %u, shadow refreshes %u; SPURS jobs run during re-simulations %ld",
             g_st.rs_frames_timed, g_st.rs_commit_ms / n, g_st.rs_bnd_ms / n, g_st.rs_game_ms / n,
             g_st.rs_cpu_ms, g_st.rs_wall_ms, g_st.rs_wall_ms - g_st.rs_cpu_ms, k ? dh : " -",
             g_st.late, g_st.late ? g_st.late_ms / g_st.late : 0.0, g_st.late_ms_max, g_st.commits_skipped, g_st.refreshes, g_st.rs_jobs);
    }
    cut_audit_dump(true);
    { char cs[512]; state_commit_stats(cs, sizeof cs, true); note("rbnet: snapshots: %s", cs); }
    { char rs[256]; state_restore_stats(rs, sizeof rs, true); note("rbnet: restores: %s; heap pages the SPURS jobs fill, left out of the state: %u", rs, state_job_pages()); }
    note("rbnet: early rollbacks (before the frame's tick, in the time it waited for it) %u of %u, %.1f ms waited for the tick after them; "
         "snapshots taken early %.2f ms per frame; direct-call cut hits %llu",
         g_st.early_rollbacks, g_st.rollbacks, g_st.early_wait_ms, g_st.frames ? g_st.early_commit_ms / g_st.frames : 0.0,
         (unsigned long long)dcut_hits());
    memset(g_ft_win, 0, sizeof g_ft_win);
    cost_flush(false);
    g_tot.frames += g_st.frames; g_tot.rollbacks += g_st.rollbacks; g_tot.resim_frames += g_st.resim_frames;
    g_tot.max_depth = std::max(g_tot.max_depth, g_st.max_depth); g_tot.stalls += g_st.stalls; g_tot.predicted += g_st.predicted;
    g_tot.rollback_ms += g_st.rollback_ms; g_tot.rollback_ms_max = std::max(g_tot.rollback_ms_max, g_st.rollback_ms_max);
    g_tot.stall_ms += g_st.stall_ms; g_tot.commit_ms += g_st.commit_ms; g_tot.sleeps += g_st.sleeps; g_tot.sleep_ms += g_st.sleep_ms;
    for (int d = 0; d < 17; d++) g_tot.depth_hist[d] += g_st.depth_hist[d];
    g_tot.reader_tokens += g_st.reader_tokens;
    g_st = Stats();
}
} // namespace

/* rollback is on offer when T5_RB_MODE is unset or "net" (and netplay is on) */
bool offered_by_env()
{
    const char* m = getenv("T5_RB_MODE");
    const char* nm = getenv("T5_NET_MODE");
    const char* ctl = getenv("T5_CTL_DIR");
    /* a replay being watched (docs/REPLAYS.md): the loop the recorded session ran */
    if (nm && !_stricmp(nm, "replay")) {
        if (np::replaying()) return rp::play_rollback();
        /* (rb_hooks.cpp asks during static initialisation, before the netplay core has read the
         * file: then its header line says it) */
        const std::string replay_file = replay_paths::env("T5_REPLAY_FILE");
        return rp::peek_rollback(replay_file.c_str());
    }
    if (ctl && *ctl) return !m || !*m || !strcmp(m, "net");   /* a persistent game: every session is a direct fight */
    if (!nm || !*nm) return false;
    /* The default online mode (rollback10, docs/ROLLBACK.md section 20: two
     * matches plus a rematch in one process at RTT 0/50/150 with 3 % loss, in
     * sync, sound started once). T5_RB_MODE=off (or lockstep) keeps the
     * delay-based lockstep; a peer that does not offer rollback (an older
     * build, or one with T5_RB_MODE=off) gets the lockstep on both sides. The
     * test modes (test, measure) are not netplay. The default covers the
     * online flow (the lobby starts the match with direct fight:
     * T5_NET_START=external); menu-driven sessions from boot keep the
     * lockstep, which re-aligns the menus' scene changes -- T5_RB_MODE=net
     * offers rollback there too. */
    if (!m || !*m) {
        const char* st = getenv("T5_NET_START");
        return st && !strcmp(st, "external");
    }
    return !strcmp(m, "net");
}

void offer()
{
    ktrace_install();   /* T5_RB_KTRACE: diagnostics only */
    if (g_offered) return;
    g_offered = true;
    if (!offered_by_env()) return;
    {   /* the rollback state needs the write watch on the guest memory: without it, no offer (lockstep) */
        if (!t5p_write_watch_available(vm_base + 0x10000000u)) {
            note("rbnet: guest memory has no write watch (PS3_VM_WRITE_WATCH) -- rollback not offered, the match runs in lockstep");
            return;
        }
    }
#if defined(__APPLE__)
    {   /* macOS: the write watch is page protection there (t5_plat_posix.c), not yet run against a PC, and
         * the first Mac-vs-PC test is the lockstep one (docs/MACOS_ONLINE_TEST.md): a Mac offers rollback
         * only when asked to; the peer then runs the lockstep too */
        const char* r = getenv("T5_MACOS_ROLLBACK");
        if (!(r && *r == '1')) {
            note("rbnet: macOS: rollback not offered (T5_MACOS_ROLLBACK=1 tests it) -- the match runs in lockstep");
            return;
        }
    }
#endif
    np::rb_offer(true);
    note("rbnet: rollback offered to the peer (T5_RB_MODE=off keeps the delay-based lockstep)");
}

bool enabled()
{
    static int e = -1;
    if (e < 0) {
        e = offered_by_env() ? 1 : 0;
        if (e) {
            if (const char* s = getenv("T5_RB_NET_START")) { if (!strncmp(s, "frame:", 6)) g_start = (uint32_t)atoi(s + 6); else g_start = (uint32_t)atoi(s); }
            if (const char* s = getenv("T5_RB_NET_MAXPRED")) g_maxpred = (uint32_t)std::max(1, std::min(16, atoi(s)));
            if (const char* s = getenv("T5_RB_NET_PHASE_LOCK")) g_phase_lock = (uint32_t)atoi(s);
            if (const char* s = getenv("T5_RB_NET_FIGHT_LOCK")) g_fight_lock = (uint32_t)std::max(0, std::min(60, atoi(s)));
            if (const char* s = getenv("T5_RB_NET_LOAD_LOCK")) g_load_lock = (uint32_t)atoi(s);
            g_intro_rule = (getenv("T5_FIGHT") && *getenv("T5_FIGHT")) || (getenv("T5_FIGHT_FILE") && *getenv("T5_FIGHT_FILE")) ||
                           (getenv("T5_CTL_DIR") && *getenv("T5_CTL_DIR")) || np::replaying();   /* (a replay is a direct fight) */
            if (const char* s = getenv("T5_RB_NET_INTRO")) g_intro_rule = g_intro_rule && *s != '0';
            if (const char* s = getenv("T5_RB_NET_POSTMATCH")) g_post_rule = *s != '0';
            if (const char* s = getenv("T5_RB_NET_SELECT_LOCK")) g_select_lock = *s != '0';
            if (g_intro_rule) g_warmup = 0;   /* the intro takes no input: nothing there to wait for */
            if (const char* s = getenv("T5_RB_NET_WARMUP")) g_warmup = (uint32_t)atoi(s);
            if (const char* s = getenv("T5_NET_DESYNC_DUMP")) { g_dump = *s == '1'; if (g_dump) g_dump_ring = (uint8_t*)calloc(kDumpFrames, kDumpBytes); }
            if (const char* s = getenv("T5_RB_DUMP_AT")) {   /* tests: from:to -- the final gameplay bytes of those frames */
                unsigned a = 0, b = 0;
                if (sscanf(s, "%u:%u", &a, &b) == 2 && b >= a) {
                    g_dump_from = a; g_dump_to = b;
                    if (!g_dump_ring) g_dump_ring = (uint8_t*)calloc(kDumpFrames, kDumpBytes);
                }
            }
            if (const char* s = getenv("T5_RB_NET_LOG")) g_verbose = *s == '1';
            if (const char* s = getenv("T5_RB_NET_SAMPLE")) g_sample_left = (uint32_t)atoi(s);
            if (const char* s = getenv("T5_RB_NET_EARLY")) g_early_on = *s != '0';
            if (const char* s = getenv("T5_RB_NET_LAZY")) g_lazy = *s != '0';
            if (const char* s = getenv("T5_RB_WFT_NET")) { unsigned a = 0, n = 1; sscanf(s, "%u:%u", &a, &n); g_wft_from = a; g_wft_frames = n; wft_install(); }
            if (const char* s = getenv("T5_RB_NET_FORCE")) {
                unsigned e = 0, d = 4;
                sscanf(s, "%u:%u", &e, &d);
                g_force_every = e; g_force_depth = std::max(1u, std::min(d, 8u));
                if (g_force_every && g_force_every <= g_force_depth) g_force_every = g_force_depth + 1;
                if (g_force_every) note("rbnet: TEST: a %u-frame rollback every %u fight frames (T5_RB_NET_FORCE)", g_force_depth, g_force_every);
            }
            if (const char* s = getenv("T5_RB_PAGELOG")) {   /* tests: every:phase[:phase2[:phase3]] -- state_pages_write at those live fight boundaries */
                unsigned e = 0, p[3] = { ~0u, ~0u, ~0u };
                sscanf(s, "%u:%u:%u:%u", &e, &p[0], &p[1], &p[2]);
                g_pagelog_every = e;
                for (int i = 0; i < 3; i++) g_pagelog_phase[i] = p[i];
                if (e) note("rbnet: TEST: page hashes of the whole state at live fight boundaries, every %u frames (T5_RB_PAGELOG)", e);
            }
            if (const char* s = getenv("T5_RB_NET_SELFCHECK")) {
                g_selfchk = atoi(s);
                if (const char* c = strchr(s, ':')) g_chk_whole = (uint32_t)std::max(1, atoi(c + 1));
                if (const char* q = getenv("T5_RB_NET_SELFCHECK_PAGES"))
                    for (char* z; *q && g_chk_pg.size() < 32; q = *z ? z + 1 : z) { const uint32_t a = (uint32_t)strtoul(q, &z, 16); if (z == q) break; if (a) g_chk_pg.push_back(a & ~0xFFFu); }
                if (g_selfchk) note("rbnet: TEST: every forced rollback is checked -- the state after the re-simulation against the live frames' (T5_RB_NET_SELFCHECK=%d%s; rb_selfcheck.log)",
                                    g_selfchk, g_selfchk == 2 ? ", every second one with the skips off"
                                             : g_selfchk == 3 ? ", every second one with the skips off, the others with whole last frames"
                                             : g_selfchk == 4 ? ", one skip target at a time" : "");
            }
            if (const char* s = getenv("T5_RB_NET_SKIPSOUND")) g_skipsound = *s != '0';
            if (const char* s = getenv("T5_RB_NET_TIMESYNC")) g_timesync = *s != '0';
            if (const char* s = getenv("T5_RB_NET_TS_FLIP")) g_ts_flip = *s == '1';
            if (const char* s = getenv("T5_RB_NET_TS")) {
                int w = 0, i = 0, m = 0;
                if (sscanf(s, "%d,%d,%d", &w, &i, &m) == 3) { g_lead_win = std::max(5, std::min(kLeadWinMax, w)); g_ts_interval = std::max(1, i); g_ts_max = std::max(1, std::min(8, m)); g_ts_drop_max = g_ts_max; }
            }
            if (const char* s = getenv("T5_RB_NET_TS_MODE")) g_ts_drop_mode = _stricmp(s, "sleep") != 0;
            if (const char* s = getenv("T5_RB_NET_TS_MIN")) g_ts_min = std::max(0.5, std::min(8.0, atof(s)));
            if (const char* s = getenv("T5_RB_NET_DISPLAY_MARGIN")) g_display_margin = atof(s);   /* negative: the runtime's own */
            QueryPerformanceFrequency(&g_qpf);
        }
        g_enabled = e == 1;
    }
    /* agreed in the HELLO (both sides offer it); until the handshake is done this is false */
    return g_enabled && (g_active || np::rb_negotiated());
}
bool active() { return g_active; }
bool bypass() { return bypass_on(); }
uint32_t start_frame() { return g_start; }

void start(uint32_t f)
{
    if (g_active) return;
    sound_install();   /* no-op when static init could install it; the game-DLL build gets it here */
    dcut_install();
    skips_check();     /* one line: everything the re-simulation counts on is in, or what is missing */
    g_delay = np::rb_apply_delay();
    rp::rec_rollback_delay(g_delay);   /* (the replay notes it; a playback needs no delay) */
    np::rb_begin(f);
    if (g_skipsound && sound_word()) state_add_mask(sound_word(), 4);
    {   /* the full-state page hash is the test mode's; the peers compare the gameplay hash */
        const char* ph = getenv("T5_RB_NET_PAGEHASH");
        state_set_page_hashing(ph && *ph == '1');
    }
    state_init();
    g_saved_minvb[0] = rd32(kMinVblanks); g_saved_minvb[1] = rd32(kMinVblanks + 4);
    wr32(kMinVblanks, 0); wr32(kMinVblanks + 4, 0);   /* no vblank pacing in the present: re-simulated frames must not wait for one */
    if (np::mode() == np::Mode::Host || np::mode() == np::Mode::Join) cellGcm_display_margin_min_ms(g_display_margin);
    g_active = true;
    g_started_at = f;
    g_next_f = f; g_early_f = UINT32_MAX; g_tick_waited = false; g_early_tick_seen = false;
    g_last_phase = rd32(kPhaseWord);
    g_checked = g_hash_sent = g_floor = f;
    g_last_remote = np::kNeutral;
    np::PadInput r;
    for (uint32_t g = f; g > 0 && g + 64 > f; g--) if (np::rb_remote(g - 1, &r)) { g_last_remote = r; break; }
    QueryPerformanceCounter(&g_t_window);
    ktrace_note("session: the rollback loop starts at frame %u", f);
    if (ktrace_on()) {   /* the sound library's allocator callbacks (diagnostics) */
        const uint32_t tbl[] = { T5A(0x10088F0Cu), T5A(0x10088F10u), T5A(0x10088F88u), T5A(0x10088F8Cu) };
        for (uint32_t a : tbl) { const uint32_t opd = rd32(a); ktrace_note("sound allocator slot %08X -> OPD %08X -> code %08X", a, opd, opd ? rd32(opd) : 0); }
    }
    note("rbnet: rollback loop takes over at frame %u (delay %d, max prediction %u frames, peer inputs known for < %u)",
         f, g_delay, g_maxpred, np::rb_remote_contig());
}

void session_reset()
{
    if (!g_active) return;
    if (g_resim) { set_bypass(false); sound_skip(false); cut_set(false); g_resim = false; }
    g_commit_from = 0;   /* state_reset() below brings the shadow up to date */
    /* The game goes on without the loop (back to a select screen for the
     * next opponent): what start() changed in it goes back -- the present's
     * vblank pacing -- and the sound hooks forget the session's frames (a
     * session that ended inside a re-simulation left them "re-simulating":
     * every later play call matched against stale entries, every library
     * tick skipped, every stop dropped). */
    wr32(kMinVblanks, g_saved_minvb[0]); wr32(kMinVblanks + 4, g_saved_minvb[1]);
    cellGcm_display_margin_min_ms(-1.0);   /* ... and the display lock's own margin */
    sound_reset();
    report();
    cost_flush(true);
    g_line_rollbacks = g_line_deepest = 0;
    note("rbnet: session over: the loop stops (whole session: %u frames, %u rollbacks, %u stalls; reader tokens given back %u)",
         g_tot.frames, g_tot.rollbacks, g_tot.stalls, g_tot.reader_tokens);
    { char hs[256]; sndheap_stats(hs, sizeof hs); note("rbnet: sound heap: %s", hs); }
    g_active = false;
    ktrace_note("session over");
    memset(g_hash_tag, 0, sizeof g_hash_tag);
    memset(g_used_tag, 0, sizeof g_used_tag);
    memset(g_phase_tag, 0, sizeof g_phase_tag);
    g_checked = g_hash_sent = g_floor = g_started_at = g_lock_until = 0;
    g_last_phase = 0xFFFFFFFFu;
    g_lead_n = 0; g_last_sleep_frame = 0; g_frames_timed = 0; g_t_live_ok = false;
    g_ts_hold = 0;
    g_wait_acc_ms = 0; g_delay = 0;
    g_next_f = 0; g_early_f = UINT32_MAX; g_tick_waited = false; g_early_tick_seen = false; g_early_committed = 0;
    g_last_remote = np::kNeutral;
    g_st = Stats(); g_tot = Stats();
    g_dumps = 0;   /* T5_NET_DESYNC_DUMP: 20 per session (a deliberately desynced session used to take them all) */
    state_reset();
}

bool line_stats(uint32_t* rollbacks, uint32_t* deepest)
{
    if (!g_active) return false;
    if (rollbacks) *rollbacks = g_line_rollbacks;
    if (deepest) *deepest = g_line_deepest;
    g_line_deepest = 0;
    return true;
}

bool final_hash(uint32_t f, uint64_t* h)
{
    if (!g_active || g_hash_tag[f % kHist] != f + 1 || f >= g_hash_sent) return false;
    *h = g_hash[f % kHist];
    return true;
}

void load_seen(uint32_t f, double ms)
{
    if (!g_active) return;
    g_loads++;
    if (intro_at(f)) { if (g_verbose) note("rbnet: frame %u: a load in the intro (%.1f ms waited): no lockstep needed", f, ms); return; }
    if (f + g_load_lock > g_lock_until) g_lock_until = f + g_load_lock;
    if (g_verbose) note("rbnet: frame %u: the loaders were busy (%.1f ms waited): lockstep until %u", f, ms, g_lock_until);
}

void scene_change(uint32_t nf)
{
    /* the next match: its fight loads (stage, characters) in the first few
     * hundred frames, so the warm-up applies again */
    if (nf + g_warmup > g_lock_until) g_lock_until = nf + g_warmup;
    g_floor = nf;
    g_checked = std::max(g_checked, nf);
    /* nf itself is not compared either: a side that did not jump hashed its
     * boundary before the barrier's RNG reseed, one that jumped after it */
    g_hash_sent = std::max(g_hash_sent, nf + 1);
    state_drop_logs();
    if (g_verbose) note("rbnet: scene barrier at %u: rollback floor raised", nf);
}

void replay_rewind(uint32_t f)
{
    if (!np::replaying() || rp::play_live()) return;
    g_resim = false; g_commit_from = 0;
    memset(g_hash_tag, 0, sizeof g_hash_tag);
    memset(g_used_tag, 0, sizeof g_used_tag);
    memset(g_phase_tag, 0, sizeof g_phase_tag);
    memset(g_post_tag, 0, sizeof g_post_tag);
    g_checked = g_hash_sent = g_floor = f;
    g_next_f = f; g_early_f = UINT32_MAX; g_early_committed = 0;
    g_tick_waited = false; g_early_tick_seen = false;
    g_last_phase = rd32(kPhaseWord); g_last_remote = np::kNeutral;
    g_t_live_ok = false; g_t_bnd_out_ok = false; g_cost.prev_ok = false;
}

static uint32_t boundary(uint32_t f, bool scene_flag, np::PadInput out[2]);

/* At the frame's tick: frame timing, the time-sync lead, and this PC's input
 * for frame f + delay (sent at once; neutral in the intro). */
static void live_tick_part(uint32_t f)
{
    { LARGE_INTEGER t; QueryPerformanceCounter(&t);
      if (g_t_live_ok) ft_add(1000.0 * (double)(t.QuadPart - g_t_live.QuadPart) / (double)g_qpf.QuadPart, fighting_now());
      g_t_live = t; g_t_live_ok = true; }
    /* the frame time this machine actually runs at (sleeps are in frames) */
    if (g_frames_timed == 0) QueryPerformanceCounter(&g_t_frame0);
    if (++g_frames_timed == 60) { g_frame_ms = std::max(5.0, std::min(100.0, ms_since(g_t_frame0) / 60.0)); g_frames_timed = 0; }
    /* time sync: my lead = my frame minus the peer's frame as implied by its
     * latest input (sampled delay frames ahead of its boundary) */
    {
        const uint32_t rc0 = np::rb_remote_contig();
        const int peer_frame = (int)rc0 - 1 - g_delay;
        const int mine = (int)f - peer_frame;
        np::rb_set_lead(mine);
        if (!g_ts_drop_mode || f >= g_ts_hold) {   /* (drop mode: only samples taken after the last correction took effect) */
            g_lead_mine[g_lead_n % g_lead_win] = mine;
            g_lead_theirs[g_lead_n % g_lead_win] = np::rb_peer_lead();
            g_lead_n++;
        }
    }
    const bool intro = intro_at(f);
    if (intro) g_intro_frames++;
    np::PadInput pm;
    const bool post = !intro && post_at(f, &pm);
    if (post) g_post_frames++;
    np::rb_sample_local(f, intro, post ? &pm : nullptr);
}

/* The early boundary waits here for the frame's vblank tick (the frame
 * semaphore's post), unless the tick came while it re-simulated. */
static void tick_wait()
{
    LATLOG('W', "%d", g_early_tick_seen ? 1 : 0);   /* PS3_LATENCY_LOG: the early boundary waits for its tick (1: it came already) */
    if (g_tick_waiter) {
        LARGE_INTEGER t0; QueryPerformanceCounter(&t0);
        g_tick_waiter(g_early_tick_seen);   /* came: no wait, only the frame hooks that follow one */
        g_st.early_wait_ms += ms_since(t0);
    }
    g_tick_waited = true;
}

/* Every frame before upto that ran on a predicted remote input has had that
 * input confirmed as predicted: the state the game shows now is final -- no
 * rollback can take it back any more (the direct-fight driver acts on a match
 * end only once this holds for the frames up to it, t5_netplay_match_end_final).
 * Predictions are never older than the prediction window, so the last 64
 * frames before upto are enough. */
bool state_final(uint32_t upto)
{
    if (!g_active) return true;
    for (uint32_t g = upto > 64 ? upto - 64 : 0; g < upto; g++) {
        if (g_used_tag[g % kHist] != g + 1 || !g_pred[g % kHist]) continue;
        np::PadInput real;
        if (!np::rb_remote(g, &real) || !(real == g_used[g % kHist])) return false;
    }
    return true;
}

/* The first frame g < min(rc, f) whose confirmed remote input differs from
 * the prediction it was simulated with (UINT32_MAX: none). */
static uint32_t scan_mispredictions(uint32_t f, uint32_t rc)
{
    const uint32_t upto = std::min(rc, f);
    uint32_t first_wrong = UINT32_MAX;
    for (uint32_t g = g_checked; g < upto; g++) {
        if (g_used_tag[g % kHist] != g + 1 || !g_pred[g % kHist]) continue;
        np::PadInput real;
        if (!np::rb_remote(g, &real)) break;
        if (!(real == g_used[g % kHist])) { first_wrong = g; break; }
    }
    g_checked = std::max(g_checked, upto);
    return first_wrong;
}

/* Restore the boundary of first_wrong and set up its re-simulation up to f;
 * false if the logs do not reach back that far. */
/* The game's async reader (ZsAread) and its kernel semaphores. The main
 * thread's reader service (0x9A784, once per frame) starts a request by
 * posting the reader's request semaphore (service object 0x1009FE28 +0) and
 * marks itself busy (+8 = 1); the reader thread reads and posts the
 * completion semaphore (+4); a later frame's service takes that token with a
 * trywait (0x9A884, the game's only one) and completes the request (0x9A4F4:
 * its status word from 1 to the result). A semaphore's count is not guest
 * memory, so a restore did not give back a token the first run of a
 * re-simulated frame had taken: the service, put back to "busy", found the
 * semaphore empty from then on, the request stayed at status 1, the loader
 * task waiting on it (state 3, 0x27279C) never finished -- and the game mode
 * cannot end while a task of its scene is busy: the game stayed in the fight
 * after the KO (docs/ROLLBACK.md section 30). The count is saved with every
 * boundary -- after the loaders were drained (t5_hooks.cpp), so the reader
 * has posted whatever it will post -- and put back with the memory. */
const t5game::Addr kReaderDoneSemId = T5K(0x1009FE2Cu);   /* u32: the completion semaphore's id */
int32_t  g_rsem_val[kHist];
uint32_t g_rsem_id[kHist], g_rsem_tag[kHist];
void reader_sem_save(uint32_t f)
{
    const uint32_t id = rd32(kReaderDoneSemId);
    const int32_t v = t5_sem_count(id);
    if (v < 0) { g_rsem_tag[f % kHist] = 0; return; }
    g_rsem_val[f % kHist] = v; g_rsem_id[f % kHist] = id; g_rsem_tag[f % kHist] = f + 1;
}
void reader_sem_restore(uint32_t g)
{
    if (g_rsem_tag[g % kHist] != g + 1) return;
    const uint32_t id = g_rsem_id[g % kHist];
    if (id != rd32(kReaderDoneSemId)) return;   /* not the same reader (never seen) */
    const int32_t was = t5_sem_count(id), v = g_rsem_val[g % kHist];
    if (was == v) return;
    if (t5_sem_set_count(id, v)) {
        if (v > was) g_st.reader_tokens++;
        if (g_verbose) note("rbnet: reader completion semaphore %u: %d -> %d (as at boundary %u)", id, was, v, g);
    } else note("rbnet: reader completion semaphore %u: could not be set back to %d (now %d)", id, v, was);
}

LARGE_INTEGER g_rb_t0;   /* the rollback's start, before the restore */
static bool start_rollback(uint32_t f, uint32_t first_wrong, np::PadInput out[2])
{
    const uint32_t depth = f - first_wrong;
    uint32_t pages = 0; double rms = 0;
    QueryPerformanceCounter(&g_rb_t0);
    g_rs_cyc0 = thread_cycles();
    g_rs_jobs0 = cellSpurs_jobs_run();
    /* Frame-time branch: the boundaries before g_checked (every input before
     * them confirmed) are never rolled back to again, so the re-simulation
     * keeps no undo log for them: the restore leaves the shadow to the first
     * commit (lazy), the boundaries up to g_checked - 1 commit nothing, and
     * g_checked's boundary only brings the shadow up to date (state_refresh).
     * scan_mispredictions() has just set g_checked > first_wrong; the inputs
     * known now do not change during the re-simulation (no poll in it). */
    const bool lazy = g_lazy && g_checked > first_wrong && g_checked <= f;
    bool ok = first_wrong >= g_floor && (lazy ? state_rollback_lazy(first_wrong, &pages, &rms)
                                              : state_rollback(first_wrong, &pages, &rms));
    g_commit_from = ok && lazy ? g_checked : 0;
    if (!ok) {
        note("rbnet: frame %u: misprediction at %u (%u frames back) cannot be rolled back (oldest reachable %u, floor %u) -- DESYNC likely",
             f, first_wrong, depth, state_oldest_frame(), g_floor);
        return false;
    }
    cellAtrac_rb_rolled_back();   /* the music stream reader is rewound with the title: the library sorts its feeds out */
    reader_sem_restore(first_wrong);   /* the reader's completion token, as at that boundary */
    rand_streams_restore(first_wrong); /* the private random streams of the effect and stage draws, as at that boundary */
    ktrace_note("rollback at %u to %u (%u frames)", f, first_wrong, depth);
    LATLOG('M', "%u %u %.2f", f, first_wrong, rms);   /* PS3_LATENCY_LOG: rollback from f to first_wrong (restore ms) */
    g_st.rollbacks++; g_st.depth_hist[std::min<uint32_t>(depth, 16)]++; g_st.restore_ms += rms;
    if (depth > g_st.max_depth) g_st.max_depth = depth;
    g_line_rollbacks++; if (depth > g_line_deepest) g_line_deepest = depth;
    g_cost.last_rms = rms;
    QueryPerformanceCounter(&g_resim_t0);
    if (g_sample_left) { g_sample_left--; sample_start(); g_sampling = true; }   /* T5_RB_NET_SAMPLE */
    g_resim = true; g_resim_from = first_wrong; g_resim_target = f;
    set_bypass(true);
    if (g_skipsound && sound_word() && rd32(sound_word()) == 0) {   /* a frame committed while re-simulated: sound_skip(false) puts the live value back */
        g_st.sound_zero++;
        if (g_st.sound_zero <= 3) note("rbnet: frame %u: the restore of %u brought the sound update's enable word back as zero (committed during a re-simulation); the live value is put back after this one", f, first_wrong);
    }
    if (g_skipsound) sound_skip(true);
    cut_set(true);
    if (g_verbose) note("rbnet: frame %u: rollback to %u (%u frames), %u pages restored in %.2f ms", f, first_wrong, depth, pages, rms);
    inputs_for(first_wrong, out);
    return true;
}

double g_bnd_cms = 0;          /* this boundary's commit (boundary() sets it) */
uint32_t on_boundary(uint32_t f, bool scene_flag, np::PadInput out[2])
{
    LARGE_INTEGER t_in; QueryPerformanceCounter(&t_in);
    const bool was_resim = g_resim;
    if (was_resim && g_t_bnd_out_ok) {   /* a re-simulated frame has just run: the game's part of it */
        g_st.rs_game_ms += 1000.0 * (double)(t_in.QuadPart - g_t_bnd_out.QuadPart) / (double)g_qpf.QuadPart;
        g_st.rs_frames_timed++;
    }
    g_bnd_cms = 0;
    const uint32_t run = boundary(f, scene_flag, out);
    set_sim_frame(run);   /* the sound side keys its per-frame start log on it (rb_sound.cpp) */
    QueryPerformanceCounter(&g_t_bnd_out); g_t_bnd_out_ok = true;
    g_cost.out_live = !g_resim;   /* the game now runs a live frame (rollback cost: early_commit measures it) */
    if (was_resim) {
        g_st.rs_commit_ms += g_bnd_cms;
        /* the rest of a boundary inside the re-simulation (the last one also
         * runs the live part: its tick wait is not re-simulation, not counted) */
        if (g_resim) g_st.rs_bnd_ms += 1000.0 * (double)(g_t_bnd_out.QuadPart - t_in.QuadPart) / (double)g_qpf.QuadPart - g_bnd_cms;
    }
    return run;
}
/* the end of a rollback's re-simulation (boundary(), back at the live frame) */
static void rollback_done(uint32_t f)
{
    LARGE_INTEGER t; QueryPerformanceCounter(&t);
    const double wall = 1000.0 * (double)(t.QuadPart - g_rb_t0.QuadPart) / (double)g_qpf.QuadPart;
    const double cpu = (double)(thread_cycles() - g_rs_cyc0) / cyc_per_ms();
    g_st.rs_wall_ms += wall; g_st.rs_cpu_ms += cpu;
    g_st.rs_jobs += cellSpurs_jobs_run() - g_rs_jobs0;
    const uint32_t d = std::min<uint32_t>(g_resim_target - g_resim_from, 16);
    g_st.depth_ms[d] += wall; if (wall > g_st.depth_ms_max[d]) g_st.depth_ms_max[d] = wall;
    g_cost.rb_cyc += thread_cycles() - g_rs_cyc0;
    if (fighting_now() && g_resim_target > g_resim_from && wall > g_cost.last_rms) {
        g_cost.restore_ms += g_cost.last_rms; g_cost.rb_n++;
        g_cost.resim_ms += wall - g_cost.last_rms; g_cost.resim_n += g_resim_target - g_resim_from;
        g_cost.restore_h.add(g_cost.last_rms);
        g_cost.resim_h.add((wall - g_cost.last_rms) / (double)(g_resim_target - g_resim_from), g_resim_target - g_resim_from);
    }
    if (g_early_f == f && !g_tick_waited && g_early_tick_seen) {   /* an early rollback that the tick overtook */
        const double late = 1000.0 * (double)(t.QuadPart - g_t_tick_seen.QuadPart) / (double)g_qpf.QuadPart;
        g_st.late++; g_st.late_ms += late; if (late > g_st.late_ms_max) g_st.late_ms_max = late;
    }
    LATLOG('Q', "%u %u %.2f %.2f", f, g_resim_from, wall, cpu);   /* PS3_LATENCY_LOG: the rollback to g_resim_from is done (wall / CPU ms) */
}

/* Time sync (GGPO's): the side ahead gives frames up so both predict and roll
 * back about equally. The advantage is a trimmed mean (the middle 60 %) of
 * (mine - theirs) / 2 over the window: a lost or late packet makes one side's
 * estimate jump by a frame or two for a few frames, and the plain mean then
 * called for corrections the next window had to undo; a median of these whole
 * frames rounded half-frame advantages up (latency branch, docs/ROLLBACK.md
 * section 28).
 *
 * rollback-smooth-115 (docs/ROLLBACK.md section 34): a correction used to
 * sleep at the boundary for its frames' time, measured with GetTickCount64 --
 * a 15.6 ms clock, so a "1 frame" sleep lasted anything from ~0 to ~31 ms --
 * and a frame started late made the runtime hold the next tick for it
 * (PS3_LATE_FLIP, patch 0059): a correction cost 0 to 4 refreshes, and one
 * that cost nothing was repeated 10 frames later. Now the runtime skips exactly
 * that many vblank ticks (cellGcm_skip_ticks, patch 0080): the picture on the
 * screen stays one refresh longer and the next frame starts one tick later --
 * the least a 60 Hz display allows. The window starts again once the
 * correction has reached both estimates (this side's at once, the peer's
 * report of it a round trip later), so it is not repeated before its effect
 * could be seen; one tick per correction (T5_RB_NET_TS's third value), up to
 * four at once from 2.5 frames of advantage, from T5_RB_NET_TS_MIN frames of
 * advantage (default 1).
 * T5_RB_NET_TS_MODE=sleep: the old way. */
static void ts_correct(uint32_t f)
{
    int d[kLeadWinMax];
    for (int i = 0; i < g_lead_win; i++) d[i] = g_lead_mine[i] - g_lead_theirs[i];
    std::sort(d, d + g_lead_win);
    const int cut = g_lead_win / 5;
    double sum = 0;
    for (int i = cut; i < g_lead_win - cut; i++) sum += d[i];
    const double adv = sum / (2.0 * (g_lead_win - 2 * cut));   /* frames this side is ahead of the peer */
    g_st.lead_sum += adv;
    if (!(adv >= (g_ts_drop_mode ? g_ts_min : 1.0) && f - g_last_sleep_frame >= (uint32_t)g_ts_interval)) return;
    if (g_ts_drop_mode) {
        /* one tick at a time; a side far ahead (a peer that loaded later) gives
         * the frames up at once, not one per window with stalls at the
         * prediction window in between */
        const int frames = adv >= 2.5 ? std::min(4, (int)(adv + 0.5)) : std::min(g_ts_drop_max, (int)adv);
        const double ms = frames * g_frame_ms;
        cellGcm_skip_ticks(frames);
        LATLOG('S', "%u %d %.2f", f, frames, ms);   /* PS3_LATENCY_LOG: a correction at boundary f (ticks, ms); the runtime logs Y when it skips */
        const int rtt = np::rb_rtt_ms();
        const uint32_t rttf = rtt > 0 ? (uint32_t)((double)rtt / g_frame_ms + 0.999) : 0;
        g_ts_hold = f + (uint32_t)frames + rttf + 2;
        g_lead_n = 0;
        g_last_sleep_frame = f;
        g_st.sleeps++; g_st.sleep_ms += ms;
        g_wait_acc_ms += ms;
        if (g_verbose) note("rbnet: frame %u: %.1f frames ahead of the peer, %d tick(s) dropped, next estimate from frame %u", f, adv, frames, g_ts_hold + (uint32_t)g_lead_win);
        return;
    }
    const int frames = std::min(g_ts_max, (int)adv);
    const double ms = frames * g_frame_ms;
    if (g_ts_flip) ts_sleep_request(ms);   /* taken in this frame's flip wait (rb_hooks.cpp) */
    else np::rb_wait_remote(UINT32_MAX - 1, (uint32_t)ms);   /* at the boundary, socket pumped */
    g_last_sleep_frame = f;
    g_st.sleeps++; g_st.sleep_ms += ms;
    LATLOG('S', "%u %d %.2f", f, frames, ms);   /* PS3_LATENCY_LOG: a time-sync sleep at boundary f (frames, ms) */
    g_wait_acc_ms += ms;
    if (g_verbose) note("rbnet: frame %u: %.1f frames ahead of the peer, slept %d frame(s)", f, adv, frames);
}

static uint32_t boundary(uint32_t f, bool scene_flag, np::PadInput out[2])
{
    LATLOG('N', "%u %d %d %d", f, g_resim ? 1 : 0, g_early_f == f ? 1 : 0, fighting_now() ? 1 : 0);   /* PS3_LATENCY_LOG: boundary f (resim, early, fighting) */
    if (f) ktrace_boundary(f - 1, g_resim);
    g_phase_at[f % 4096] = (uint8_t)rd32(kPhaseWord); g_phase_tag[f % 4096] = f + 1;
    g_intro_flag[f % 4096] = intro_phase(rd32(kPhaseWord), t5_df_game_mode() != 0);
    post_record(f);
    double cms = 0;
    /* a boundary of a re-simulated frame no rollback can reach back to: no
     * undo log (start_rollback); the last such one brings the shadow up to date */
    if (g_resim && g_commit_from && f < g_commit_from) g_st.commits_skipped++;
    else if (g_resim && g_commit_from && f == g_commit_from) { state_refresh(&cms); g_commit_from = 0; g_st.refreshes++; }
    else state_commit(f, nullptr, &cms);
    g_bnd_cms = cms;
    reader_sem_save(f);
    rand_streams_save(f);
    /* the gameplay hash (the netplay desync check's regions): what the peers
     * compare once every input before f is confirmed; a rollback re-simulates
     * the boundary and overwrites it before it is handed over */
    state_set_cross_program_hash(np::cross_program());
    g_hash[f % kHist] = state_game_hash(); g_hash_tag[f % kHist] = f + 1;
    if (state_cross_program_unresolved() && !(g_intro_rule && rd32(kPhaseWord) <= 12)) {
        if (g_dump) {
            uint8_t bytes[kDumpBytes];
            const uint32_t n = state_game_bytes(bytes, sizeof bytes);
            uint64_t raw = 1469598103934665603ull;
            for (uint32_t i = 0; i < n; ++i) { raw ^= bytes[i]; raw *= 1099511628211ull; }
            char path[80]; snprintf(path, sizeof path, "rb_invalid_f%06u.bin", f);
            if (FILE* fp = fopen(path, "wb")) { fwrite(bytes, 1, n, fp); fclose(fp); }
            snprintf(path, sizeof path, "rb_invalid_f%06u.regions.json", f);
            if (FILE* fp = fopen(path, "wb")) { fputs(state_game_layout(n, raw).c_str(), fp); fclose(fp); }
        }
        note("FATAL: mixed-program hash has %u unresolved canonical state items at frame %u", state_cross_program_unresolved(), f);
        abort();
    }
    /* direct fight: the game mode's start, loading and intros (phase 0..12) are
     * not compared -- their state follows the loading, whose progress differs
     * between a game that has played and a fresh one (t5_hooks.cpp kIntroHash) */
    if (g_intro_rule && rd32(kPhaseWord) <= 12) g_hash[f % kHist] = 0x4F52544E49ull;
    shadowtrace_boundary(f, g_resim);   /* T5_RB_SHADOW_TRACE=1 (diagnostics, rb_shadowtrace.cpp) */
    if (g_dump_ring) {
        const uint32_t slot = f % kDumpFrames;
        uint8_t* bytes = g_dump_ring + (size_t)slot * kDumpBytes;
        g_dump_tag[slot] = f + 1;
        g_dump_len[slot] = state_game_bytes(bytes, kDumpBytes);
        uint64_t raw_hash = 1469598103934665603ull;
        for (uint32_t i = 0; i < g_dump_len[slot]; ++i) { raw_hash ^= bytes[i]; raw_hash *= 1099511628211ull; }
        g_dump_layout[slot] = state_game_layout(g_dump_len[slot], raw_hash);
    }
    for (uint32_t mf; g_dump && np::take_mismatch(&mf);) {
        if (g_dump_tag[mf % kDumpFrames] != mf + 1 || g_dumps >= 20) continue;
        char path[64]; snprintf(path, sizeof path, "rb_desync_f%06u.bin", mf);
        if (FILE* fp = fopen(path, "wb")) {
            fwrite(g_dump_ring + (size_t)(mf % kDumpFrames) * kDumpBytes, 1, g_dump_len[mf % kDumpFrames], fp); fclose(fp); g_dumps++;
            snprintf(path, sizeof path, "rb_desync_f%06u.regions.json", mf);
            if (FILE* meta = fopen(path, "wb")) { fputs(g_dump_layout[mf % kDumpFrames].c_str(), meta); fclose(meta); }
        }
    }

    if (g_resim) {
        /* boundary inside a re-simulation: frame f-1 was re-run */
        g_st.resim_frames++;
        if (f < g_resim_target) {
            /* T5_RB_NET_SELFCHECK=3[:n]: the last n re-simulated frames run whole, like live frames */
            if (g_selfchk >= 3 && g_chk_f == g_resim_target && f + g_chk_whole >= g_resim_target) cut_set(false);
            inputs_for(f, out);
            return f;
        }
        /* back at the live frame: the waits and the draw are back on */
        g_resim = false;
        set_bypass(false);
        sound_skip(false);
        cut_set(false);
        const double ms = ms_since(g_resim_t0);
        g_st.rollback_ms += ms; if (ms > g_st.rollback_ms_max) g_st.rollback_ms_max = ms;
        rollback_done(f);
        if (g_selfchk) selfcheck_after(f);   /* T5_RB_NET_SELFCHECK: the state the re-simulation arrived with */
        if (g_sampling) { sample_stop("netresim"); g_sampling = false; }
        if (g_verbose) note("rbnet: rollback %u -> %u done in %.2f ms (%u frames re-simulated)", g_resim_target, g_resim_from, ms, g_resim_target - g_resim_from);
    } else {
        g_st.commit_ms += cms;
        g_st.frames++;
        {   /* rollback cost: the main thread's CPU since the last live boundary, the rollbacks in it left out */
            const uint64_t c = thread_cycles();
            if (g_cost.prev_ok && fighting_now()) {
                const double ms = ((double)(c - g_cost.prev_cyc) - (double)g_cost.rb_cyc) / cyc_per_ms();
                if (ms > 0 && ms < 100) { g_cost.live_ms += ms; g_cost.live_n++; g_cost.live_h.add(ms); }
            }
            g_cost.prev_cyc = c; g_cost.prev_ok = true; g_cost.rb_cyc = 0;
        }
        if (g_pagelog_every && fighting_now() && g_pagelog_n < 4000) {
            const uint32_t ph = f % g_pagelog_every;
            if (ph == g_pagelog_phase[0] || ph == g_pagelog_phase[1] || ph == g_pagelog_phase[2]) {
                char path[64]; snprintf(path, sizeof path, "rb_pages_f%06u.bin", f);
                if (FILE* fp = fopen(path, "wb")) { state_pages_write(fp); fclose(fp); g_pagelog_n++; }
            }
        }
        /* the title's ATRAC streaming rings are the feeder thread's: never rewound */
        if ((f % 30) == 0) {
            uint32_t ea[16], sz[16];
            const int n = cellAtrac_rb_live_rings(ea, sz, 16);
            for (int i = 0; i < n; i++)
                if (state_add_exclude(ea[i], sz[i])) note("rbnet: ATRAC streaming ring %08X+%X excluded from the rollback state", ea[i], sz[i]);
        }
        /* a phase transition since the last live boundary: barrier + lockstep window */
        const uint32_t phase = rd32(kPhaseWord);
        if (g_last_phase != 0xFFFFFFFFu && phase != g_last_phase) {
            g_phase_changes++;
            /* no floor: a misprediction just before the transition must still
             * be corrected (with a floor it became an uncorrectable desync:
             * runs h0/h150, "cannot be rolled back ... floor 210"); the
             * lockstep window keeps every frame after the transition
             * confirmed, so only the few frames right before it can ever be
             * re-simulated across it */
            const uint32_t lock = g_intro_rule && g_last_phase <= 12 && phase == 17 ? std::max(g_phase_lock, g_fight_lock) : g_phase_lock;
            if (f + lock > g_lock_until) g_lock_until = f + lock;   /* never shortens a warm-up or load window */
            if (g_verbose) note("rbnet: frame %u: fight phase %u -> %u: lockstep for %u frames", f, g_last_phase, phase, lock);
        }
        g_last_phase = phase;
        if (g_wft_frames && wft_enabled()) {
            if (f == g_wft_from) { wft_arm(); note("rbnet: write-fault trace armed at frame %u for %u frame(s)", f, g_wft_frames); }
            if (f == g_wft_from + g_wft_frames) wft_disarm("net");
        }
        {   /* T5_RB_RFT=addr:len + T5_RB_RFT_NET=from:frames (diagnostics, rb_rft.cpp): who reads those bytes */
            static uint32_t r_from = 0, r_frames = 0; static bool r_init = false;
            if (!r_init) { r_init = true; if (const char* s = getenv("T5_RB_RFT_NET")) { unsigned a = 0, n = 1; sscanf(s, "%u:%u", &a, &n); if (rft_install()) { r_from = a; r_frames = n; } } }
            if (r_frames && f == r_from) { rft_arm(); note("rbnet: access trace armed at frame %u for %u frame(s)", f, r_frames); }
            if (r_frames && f == r_from + r_frames) rft_disarm("net");
        }
        if (!(g_early_f == f && !g_tick_waited)) live_tick_part(f);
    }
    /* Early rollback (T5_RB_NET_EARLY, docs/ROLLBACK.md section 26): this
     * boundary began when the previous frame was translated, before its
     * vblank tick, because a misprediction was already known (early_check).
     * Every rollback known now runs in that idle time; then the boundary
     * waits for the tick and does the live part (the local input is read at
     * the tick, as without it). */
    if (g_early_f == f && !g_tick_waited) {
        np::rb_poll();
        const uint32_t g = scan_mispredictions(f, np::rb_remote_contig());
        if (g != UINT32_MAX && start_rollback(f, g, out)) { g_st.early_rollbacks++; return g; }
        tick_wait();
        live_tick_part(f);
    }
    np::rb_poll();

    if (g_timesync && !g_resim && g_lead_n >= g_lead_win && np::mode() != np::Mode::Local && !np::rb_peer_lost()) ts_correct(f);

    uint32_t rc = np::rb_remote_contig();
    /* a scene change (or a prediction window exhausted) waits for the peer */
    const bool warm = f < g_started_at + g_warmup || f < g_lock_until;   /* lockstep until the fight has settled / past a phase change */
    const bool select = g_intro_rule && g_select_lock && t5_df_mode_cur() == 6;   /* a rematch's select screen */
    if (select) g_select_lock_frames++;
    /* lockstep means the frame about to run (f, inputs_for(f) below) has the
     * peer's input in hand, not just the frames before it: waiting for f - 1
     * only still ran f on a prediction, and the 1-frame rollbacks that
     * followed inside the round-end window re-issued the title's music
     * switch and its stream reader gave up (j50c, docs/ROLLBACK.md 18) */
    const uint32_t need = (scene_flag || warm || select) ? f + 1 : (f > g_maxpred ? f - g_maxpred : 0);
    if (rc < need && !np::rb_peer_lost()) {
        LARGE_INTEGER t0; QueryPerformanceCounter(&t0);
        /* until the input is here or the session is lost -- never a prediction
         * past the window or inside a lockstep window because the peer was slow
         * (it was: 2 s, then on; a PC holding its frames for slow loads made the
         * other run frames the windows keep clear of rollbacks; docs/NETPLAY.md
         * "Slow loading") */
        rc = np::rb_wait_input(need - 1);
        const double ms = ms_since(t0);
        g_st.stalls++; g_st.stall_ms += ms; if (warm || select) g_st.stall_ms_lock += ms;
        LATLOG('T', "%u %.2f", f, ms);   /* PS3_LATENCY_LOG: boundary f waited for the peer's input (ms) */
        g_wait_acc_ms += ms;
        if (g_verbose || ms > 100) note("rbnet: frame %u waited %.1f ms for the peer's input up to frame %u (%s)", f, ms, need - 1,
                                        scene_flag ? "scene change" : warm ? "warm-up" : select ? "select screen" : "prediction window");
    }

    /* mispredictions among the frames now confirmed */
    const uint32_t upto = std::min(rc, f);
    const uint32_t first_wrong = scan_mispredictions(f, rc);
    if (first_wrong != UINT32_MAX && start_rollback(f, first_wrong, out)) return first_wrong;
    /* T5_RB_NET_FORCE (tests): a rollback of g_force_depth frames every
     * g_force_every live fight frames, re-simulated with the same inputs -- what
     * a misprediction does, without needing one. A match played that way must
     * give the same hash on every frame as the same match without it
     * (tools/rb_equiv_test.py); anything the restore or the re-simulation's cuts
     * leave different shows up there, on one PC, every run. */
    if (g_force_every && f >= g_force_depth && (f % g_force_every) == 0 && f - g_force_depth >= g_floor && f != g_force_last) {
        g_force_last = f;   /* once per frame: the boundary comes back here after the re-simulation */
        bool ok = true;
        for (uint32_t g = f - g_force_depth; g <= f && ok; g++)
            ok = g_post_tag[g % 4096] == g + 1 && g_fighting[g % 4096] && (g == f || g_used_tag[g % kHist] == g + 1);
        /* a lazy re-simulation (T5_RB_NET_LAZY) kept no undo log for the confirmed
         * frames it re-ran: those boundaries are out of reach, as they are for any
         * real misprediction */
        if (ok && state_reachable(f - g_force_depth)) {
            if (g_selfchk) selfcheck_before(f);   /* the live frames' state */
            if (start_rollback(f, f - g_force_depth, out)) {
                if (g_selfchk && g_chk_off) cut_set(false);   /* this one re-simulates with the skips off */
                else if (g_selfchk == 4) cut_only(g_chk_key); /* ... and this one with one target skipped */
                g_forced++;
                return f - g_force_depth;
            }
            g_chk_f = UINT32_MAX;
        }
    }

    /* final hashes: every input before g is confirmed and no rollback is pending */
    for (uint32_t g = std::max(g_hash_sent, g_floor); g <= upto && g <= f; g++) {
        /* the boundary of a scene barrier is not compared: the side that got
         * there first skips frames, the other runs them (a fight's loading
         * ends frames apart on a game that has played and a fresh one) */
        if (scene_flag && g == f) break;
        if (g_hash_tag[g % kHist] == g + 1) np::rb_push_hash(g, g_hash[g % kHist]);
        if (g >= g_dump_from && g <= g_dump_to && g_dump_tag[g % kDumpFrames] == g + 1) {
            char path[64]; snprintf(path, sizeof path, "rb_frame_f%06u.bin", g);
            if (FILE* fp = fopen(path, "wb")) {
                fwrite(g_dump_ring + (size_t)(g % kDumpFrames) * kDumpBytes, 1, g_dump_len[g % kDumpFrames], fp); fclose(fp);
                snprintf(path, sizeof path, "rb_frame_f%06u.regions.json", g);
                if (FILE* meta = fopen(path, "wb")) { fputs(g_dump_layout[g % kDumpFrames].c_str(), meta); fclose(meta); }
            }
        }
        g_hash_sent = g + 1;
    }

    if (g_st.frames && (g_st.frames % 300) == 0) report();
    np::rb_account_frame((uint64_t)(g_wait_acc_ms * 1000.0));
    g_wait_acc_ms = 0;
    inputs_for(f, out);
    np::rb_log_frame(f, out, g_hash[f % kHist], g_pred[f % kHist], f < upto);
    g_next_f = f + 1;
    g_early_f = UINT32_MAX; g_tick_waited = false; g_early_tick_seen = false;
    return f;
}

/* The flip-status poll of the main thread (rb_hooks.cpp), while its frame waits
 * for the vblank tick: once the frame is translated and presented (the GPU
 * side reads no guest memory any more), a rollback already known can start
 * now instead of after the tick. True = report the flip done, so the title
 * goes on to its frame semaphore, where the boundary runs at once
 * (t5_hooks.cpp early_pending) and waits for the tick itself. */
bool early_check()
{
    if (!g_active || !g_early_on || g_resim || bypass_on()) return false;
    const uint32_t f = g_next_f;
    if (g_early_f == f) return true;
    if (!f || f < g_lock_until || f < g_started_at + g_warmup) return false;
    if (g_intro_rule && g_select_lock && t5_df_mode_cur() == 6) return false;   /* lockstep at the select screen */
    LARGE_INTEGER t; QueryPerformanceCounter(&t);
    if (g_early_last_check.QuadPart && t.QuadPart - g_early_last_check.QuadPart < g_qpf.QuadPart / 5000) return false;   /* every 0.2 ms (was 0.5) */
    g_early_last_check = t;
    np::rb_poll();
    const uint32_t upto = std::min(np::rb_remote_contig(), f);
    bool wrong = false;
    for (uint32_t g = g_checked; g < upto && !wrong; g++) {
        if (g_used_tag[g % kHist] != g + 1 || !g_pred[g % kHist]) continue;
        np::PadInput real;
        if (!np::rb_remote(g, &real)) break;
        wrong = !(real == g_used[g % kHist]);
    }
    if (!wrong) return false;
    g_early_f = f; g_tick_waited = false; g_early_tick_seen = false;
    return true;
}
bool early_pending() { return g_early_f != UINT32_MAX && !g_tick_waited; }
/* The snapshot of the next boundary taken as soon as the frame is translated,
 * in the time it waits for its tick (the boundary then only adds what was
 * written since: the vblank handler's few pages). */
void early_commit()
{
    if (!g_active || !g_early_on || g_resim || bypass_on()) return;
    const uint32_t f = g_next_f;
    if (!f || g_early_committed == f) return;
    g_early_committed = f;
    if (g_cost.out_live && g_t_bnd_out_ok) {   /* rollback cost: the live frame's busy part, wall time */
        g_cost.out_live = false;
        const double ms = ms_since(g_t_bnd_out);
        if (ms > 0 && ms < 100 && fighting_now()) { g_cost.wall_ms += ms; g_cost.wall_n++; g_cost.wall_h.add(ms); }
    }
    double cms = 0;
    state_commit(f, nullptr, &cms);
    g_st.early_commit_ms += cms;
}
/* the vblank's post of the frame semaphore while an early boundary re-simulates
 * (swallowed like every post during a re-simulation): it was this frame's tick */
void early_tick_posted()
{
    if (g_early_f != UINT32_MAX && !g_tick_waited) {
        if (!g_early_tick_seen) QueryPerformanceCounter(&g_t_tick_seen);
        g_early_tick_seen = true;
    }
}
void set_tick_waiter(void (*fn)(bool came)) { g_tick_waiter = fn; }

} } // namespace rb::net
