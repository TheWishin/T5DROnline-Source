/* Compile the actual actuator hook with a synthetic guest and local devices. */
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "../../src/rumble/rumble_logic.h"
struct ppu_context { uint64_t gpr[32] = {}; };
static uint8_t guest[16];
static bool resim, replay, practice, paused, online;
static int slot, selected, forwards, stops;
static uint32_t phase = 17, round_state = 5, forwarded_port;
static int32_t device_result;
namespace rb { namespace net { bool bypass() { return resim; } } }
namespace np {
enum class Mode { Off, Host, Join };
bool replaying() { return replay; }
Mode mode() { return online ? Mode::Host : Mode::Off; }
int local_slot() { return slot; }
int local_player_port() { return selected; }
}
static bool t5_df_offline_practice() { return practice; }
#define T5A(a) (a)
static uint32_t rd32(uint32_t a) {
    if (a == 0x10092EA0u) return paused;
    if (a == 0x1008F070u) return phase;
    if (a == 0x1009322Cu) return round_state;
    abort();
}
static uint8_t rd8(uint32_t a) { return guest[a]; }
static void ps3_input_rumble_stop_all() { ++stops; }
static int32_t cellPadSetActDirect(uint32_t p, void* param) {
    ++forwards; forwarded_port = p;
    const auto a = (uint32_t)(uintptr_t)param;
    if (a) { volatile uint8_t v = guest[a] | guest[a + 1]; (void)v; }
    return device_result;
}
#include "rumble_hook_under_test.h"
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); return 1; } } while (0)
int main() {
    for (int scenario = 0; scenario < 9; ++scenario)
    for (int player = 0; player < 8; ++player)
    for (int failed = 0; failed < 2; ++failed) {
        resim = scenario == 1; replay = scenario == 2;
        paused = scenario == 3; online = scenario >= 4;
        practice = scenario == 5; selected = scenario == 6 ? -1 : 3;
        slot = 1; phase = scenario == 7 ? 0 : 17;
        round_state = scenario == 8 ? 9 : 5;
        device_result = failed ? (int32_t)0x80121107u : 0;
        for (int zero = 0; zero < 3; ++zero) {
            memset(guest,0xa5,sizeof guest);
            guest[4] = zero ? 0 : 1; guest[5] = zero ? 0 : 128;
            uint8_t before[sizeof guest]; memcpy(before,guest,sizeof guest);
            forwards = stops = 0;
            const uint32_t param = zero == 2 ? 0 : 4;
            ppu_context ctx; ctx.gpr[3] = player; ctx.gpr[4] = param;
            rumble::requested = false;
            h_cellPadSetActDirect(&ctx);
            CHECK(rumble::requested == (forwards && !zero));
            CHECK(ctx.gpr[3] == 0);
            CHECK(ctx.gpr[4] == param && !memcmp(before,guest,sizeof guest));
            if (resim || replay || paused || (online && !practice && (player != slot || selected < 0)))
                CHECK(forwards == 0);
            if (forwards) CHECK(forwarded_port == (unsigned)(online && !practice ? selected : player));
            if (paused && !resim && !replay) CHECK(stops == 1);
        }
    }
    printf("PASS %u checks\n",checks);
}
