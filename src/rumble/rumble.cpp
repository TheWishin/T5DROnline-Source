/* US NPUB30009 has no actuator calls. Observe the completed live frame, just
 * like src/training; forward short host effects to Xbox ports only. EU Online
 * keeps the program's own cellPadSetActDirect calls instead. */
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../platform/t5_win.h"
#include "../platform/t5_game.h"
#include "../platform/t5_addr.h"
#include "../netplay/netplay.h"
#include "rumble_logic.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern "C" uint8_t* vm_base;
extern "C" void ps3_input_rumble(uint32_t port, uint8_t small, uint8_t big, uint32_t duration_ms);
extern "C" void ps3_input_rumble_stop_all(void);
extern "C" void ps3_input_rumble_shutdown(void);
extern "C" int t5_df_boot_cover(void);
extern "C" int t5_df_offline_practice(void);

namespace {
rumble::Observer observer;
bool was_round = false, was_allowed = false;
uint64_t live_tick = 0;

uint32_t rd32(uint32_t a) { uint32_t v; memcpy(&v, vm_base + a, 4); return _byteswap_ulong(v); }
uint16_t rd16(uint32_t a) { uint16_t v; memcpy(&v, vm_base + a, 2); return _byteswap_ushort(v); }

training::Sample read_fighter(uint32_t b)
{
    training::Sample s;
    const uint32_t w220 = rd32(b + 0x220), w21c = rd32(b + 0x21C);
    s.can_act = (w220 & 0xFF) == 1 && ((w220 & 0x01000000u) || (w21c & 1));
    s.end_window = (w220 & 0xFF) == 1 && (w220 & 0x01000000u);
    s.new_move = (rd32(b + 0x20C) & 0x01000000u) != 0;
    s.active = (rd32(b + 0x214) & 0x30000u) != 0;
    s.cls = rd32(b + 0x15C);
    s.hp = (int16_t)rd16(b + 0x6BC);
    s.stand = (rd32(b + 0x168) >> 16) == 0x8001;
    const uint32_t y = rd32(b + 0x734);
    memcpy(&s.y, &y, 4);
    if (!(s.y > 0 && s.y < 100000.0f)) s.y = 0;
    return s;
}

bool enabled()
{
    static const bool on = [] {
        const char* e = getenv("PS3_CONTROLLER_VIBRATION");
        if (!e || !*e || !_stricmp(e, "auto")) return t5game::game() == t5game::Game::EU_ONLINE;
        return e && (!_stricmp(e, "weak") || !_stricmp(e, "normal") || !strcmp(e, "1") || !strcmp(e, "2"));
    }();
    return on;
}

FILE* event_log()
{
    static FILE* f = [] {
        const char* p = getenv("T5_RUMBLE_LOG");
        return p && *p ? fopen(p, "w") : nullptr;
    }();
    return f;
}
}

#if defined(_WIN32)
extern "C" void t5_rumble_shutdown_if_used(void)
{
    if (!rumble::requested.load(std::memory_order_relaxed) || !enabled()) return;
    /* Patch 0130 waits up to 1000 ms for the driver worker. Its final log
     * can still block on another thread's stdout lock. Bound the entire stop
     * before TerminateProcess, including that flush. */
    HANDLE stop = CreateThread(nullptr, 0, [](LPVOID) -> DWORD {
        ps3_input_rumble_shutdown();
        return 0;
    }, nullptr, 0, nullptr);
    if (stop) {
        WaitForSingleObject(stop, 1100);
        CloseHandle(stop);
    }
}
#endif

/* Called only by the main thread's !rb::net::bypass() branch. This function
 * has no hooks, guest stores, pad sampling, network sends or guest calls. */
extern "C" void t5_rumble_frame(void)
{
    if (!enabled()) return;
    static const bool us = t5game::game() == t5game::Game::US || t5game::game() == t5game::Game::Unread;
    if (!us) {
        /* The EU program supplies its own effects. Only their host lifetime
         * is observed here, so pausing stops a motor at the next boundary. */
        if (t5game::game() == t5game::Game::EU_ONLINE && vm_base) {
            const uint32_t round = rd32(T5A(0x1009322Cu));
            const bool native_allowed = !t5_df_boot_cover() && !np::replaying() &&
                rd32(T5A(0x1008F070u)) == 17 && rd32(T5A(0x10092EA0u)) == 0 &&
                (round == 5 || round == 6 || round == 8);
            if (was_allowed && !native_allowed) ps3_input_rumble_stop_all();
            was_allowed = native_allowed;
        }
        return;
    }
    ++live_tick;
    const bool in_fight = !t5_df_boot_cover() && !np::replaying() && rd32(T5_US(0x1008F070u)) == 17;
    const uint32_t game_type = in_fight ? rd32(T5_US(0x1008EBACu)) : 2;
    const bool allowed = in_fight && game_type != 2 && rd32(T5_US(0x10092EA0u)) == 0;
    if (!allowed) {
        observer.reset(); was_round = false;
        if (was_allowed) ps3_input_rumble_stop_all();
        was_allowed = false;
        return;
    }
    was_allowed = true;
    const uint32_t round = rd32(T5_US(0x1009322Cu));
    /* 5 = fighting, 6 = KO boundary. 8/9 are slow motion / built-in KO
     * replay: do not reinterpret that recorded action as another impact. */
    if (round != 5 && !(was_round && round == 6)) {
        observer.reset(); was_round = false;
        return;   // a timed KO effect can finish naturally
    }
    was_round = round == 5;
    const bool online = !t5_df_offline_practice() && (np::mode() == np::Mode::Host || np::mode() == np::Mode::Join);
    const int slot = online ? np::local_slot() : -1;
    const int local_port = online ? np::local_player_port() : -1;
    training::Sample s[2] = {read_fighter(T5_US(0x10090030u)), read_fighter(T5_US(0x10090900u))};
    rumble::Effect out[2];
    observer.frame(s, out);
    for (int p = 0; p < 2; ++p) {
        if (out[p].kind == rumble::Kind::None) continue;
        if (p == 1 && !online && game_type != 4) continue;  // only Versus has a second human
        const int port = rumble::port_for(p, online, slot, local_port);
        if (port < 0) continue;
        const auto& e = out[p];
        rumble::requested.store(true, std::memory_order_relaxed);
        ps3_input_rumble((uint32_t)port, e.small, e.big, e.ms);
        if (FILE* f = event_log()) {
            fprintf(f, "%llu frame=%llu player=%d port=%d kind=%s small=%u big=%u ms=%u\n",
                    (unsigned long long)GetTickCount64(), (unsigned long long)live_tick,
                    p, port, rumble::name(e.kind), (unsigned)e.small, (unsigned)e.big, e.ms);
            fflush(f);
        }
    }
}
