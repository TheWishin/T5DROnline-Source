/* Offline Arcade stage choice; the native ladder, loading, continue and save
 * paths remain in charge. Evidence: docs/DIRECTFIGHT.md "Classic Arcade stages". */
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../platform/t5_win.h"
#include "../platform/t5_addr.h"
#include "sys_ppu_thread.h"
#include "../rollback/rb_detour.h"
#include "df.h"
#include "arcade_logic.h"
#include <stdlib.h>
#include <string.h>
#include <atomic>

extern "C" int t5_netplay_enabled(void);
extern "C" int t5_replay_unlocks_open(void);

namespace {
bool g_enabled = false, g_trace = false;
std::atomic<bool> g_blocked{false};
rb::GuestFn o_setup = nullptr, o_start = nullptr, o_music = nullptr, o_stream = nullptr;
uint32_t g_run = 0, g_position = ~0u, g_model = ~0u, g_serial = 0;
int g_previous = -1, g_stage = -1;

bool blocked()
{
    // A process used for a session never applies the offline option afterwards.
    if (g_blocked.load()) return true;
    if (arcade::blocked([](const char* n) { return getenv(n); }) ||
        df::fight_configured() || t5_netplay_enabled() || t5_replay_unlocks_open() >= 0)
        g_blocked.store(true);
    return g_blocked.load();
}

void reset()
{
    g_run = 0; g_position = g_model = ~0u;
    g_previous = g_stage = -1;
}

void h_start(ppu_context* ctx)
{
    reset();
    o_start(ctx);
}

void h_setup(ppu_context* ctx)
{
    const uint32_t run = (uint32_t)ctx->gpr[4];
    o_setup(ctx);
    if (!run || !vm_base || (uint32_t)ctx->gpr[3] != 1 ||
        df::rd32(T5A(0x1008EBAC)) != 0 || df::rd32(T5A(0x1008F074)) != 3) return;
    // Both programs retain the human-count byte at +0x24. A challenger keeps
    // game type 0, but has no CPU opponent; leave the interrupted ladder's
    // stage/retry memory intact until its one-human fight resumes.
    const uint32_t humans = df::rd8(run + 0x24);
    if (!arcade::single_human(humans)) {
        if (g_trace || g_enabled)
            df::note("arcade-t5: ignored setup run 0x%08X humans %u (requires exactly one human); stage and retry state unchanged",
                     run, humans);
        return;
    }
    if (blocked()) return;
    const uint32_t cpu = df::rd8(run + 0x27);
    if (cpu > 1) return;
    // The fixed live fighter blocks are populated later by loading. Use the
    // selected-model array read by the native 0x5AB2C at this boundary.
    const uint32_t model = df::rd32(T5A(0x10093F50) + cpu * 4);
    const int opponent = model >= 0x51 && model <= 0x53 ? 35 : df::model_char((int)model);
    const uint32_t position = df::rd32(run + 0x30);
    const uint32_t picked = df::rd32(T5A(0x1008F088));
    const bool retry = run == g_run && position == g_position && model == g_model;
    const int previous = g_previous;
    int stage = (int)picked;
    if (arcade::allowed(g_enabled, g_blocked.load())) {
        stage = retry ? g_stage : arcade::stage_for(opponent, (int)picked, g_previous);
        // The dispatcher returns before the stage resource and music readers.
        df::wr32(T5A(0x1008F088), (uint32_t)stage);
    }
    if (!retry) { g_previous = stage; ++g_serial; }
    g_run = run; g_position = position; g_model = model; g_stage = stage;
    if (g_trace || g_enabled)
        df::note("arcade-t5: selection %u run 0x%08X position %u opponent %d model %u picked %u -> stage %u previous %d retry %d enabled %d",
                 g_serial, run, position, opponent, model, picked, stage, previous, retry, g_enabled);
}

void h_music(ppu_context* ctx)
{
    const uint32_t stage = (uint32_t)ctx->gpr[3], caller = (uint32_t)ctx->lr;
    o_music(ctx);
    if (!blocked() && df::rd32(T5A(0x1008EBAC)) == 0)
        df::note("arcade-t5: music stage %u -> id %u caller 0x%06X", stage, (uint32_t)ctx->gpr[3], caller);
}

void h_stream(ppu_context* ctx)
{
    const uint32_t channel = (uint32_t)ctx->gpr[3], music = (uint32_t)ctx->gpr[4];
    if (channel == 2 && !blocked() && df::rd32(T5A(0x1008EBAC)) == 0) {
        const uint32_t stage = df::rd32(T5A(0x1008F088));
        // Read the player's descriptor in place, never a copied music table.
        // This also proves the actual stream selection when the tiny getter's
        // optimized host prologue cannot be detoured on this compiler.
        if (stage < 38) {
            const uint32_t expected = df::rd32(T5A(0x004410BC) + stage * 16 + 12);
            df::note("arcade-t5: music stream channel %u id %u stage %u expected %u match %d",
                     channel, music, stage, expected, music == expected);
            if (music == expected)
                df::note("arcade-t5: music stage %u -> id %u (native stream confirmed)", stage, music);
        }
    }
    o_stream(ctx);
}
} // namespace

extern "C" void t5_arcade_install(void)
{
    static bool done = false;
    if (done || !rb::detour_ready()) return;
    done = true;
    const char* e = getenv("T5_ARCADE_T5_STAGES");
    g_enabled = e && !strcmp(e, "1");
    e = getenv("T5_ARCADE_T5_TRACE");
    g_trace = e && !strcmp(e, "1");
    if (!g_enabled && !g_trace) return;
    // Installation can run during static initialization in a monolithic
    // build. Only consult the environment here; netplay's host objects may
    // not exist yet. Every callback also checks the active session state.
    if (arcade::blocked([](const char* n) { return getenv(n); })) {
        g_blocked.store(true);
        df::note("arcade-t5: ignored -- online, replay or direct-fight process");
        return;
    }
    // Both Online programs have code-proven spans and the same run fields.
    if (!t5game::hooks_ok("Arcade Tekken 5 stages")) return;
    if (!rb::detour(T5A(0x0004E9DC), h_start, &o_start) ||
        !rb::detour(T5A(0x00053C88), h_setup, &o_setup)) {
        df::note("arcade-t5: off -- setup entry is not detourable");
        return;
    }
    if (g_trace) {
        const bool music = rb::detour(T5A(0x0006146C), h_music, &o_music);
        const bool stream = rb::detour(T5A(0x000AAFEC), h_stream, &o_stream);
        df::note("arcade-t5: music tracing getter %d stream %d", music, stream);
    }
    df::note("arcade-t5: %s; setup 0x%06X before stage loading; save unchanged by the switch",
             g_enabled ? "on (offline Arcade only)" : "trace only (native stages)", T5A(0x00053C88));
}

namespace {
struct AutoInstall { AutoInstall() { t5_arcade_install(); } } g_auto;
}
