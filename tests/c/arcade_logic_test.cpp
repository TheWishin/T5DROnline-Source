/* Standalone tests of the authored offline Arcade stage policy. No game data. */
#include <stdio.h>
#include <initializer_list>
#include <string.h>
#include "../../src/directfight/arcade_logic.h"

static int checks = 0, failures = 0;
#define CHECK(expr) do { ++checks; if (!(expr)) { ++failures; \
    printf("FAIL line %d: %s\n", __LINE__, #expr); } } while (0)

static bool original_stage(int id) { return (id >= 0 && id <= 13) || id == 15; }

int main()
{
    CHECK(!arcade::allowed(false, false));
    CHECK(!arcade::allowed(false, true));
    CHECK(arcade::allowed(true, false));
    CHECK(!arcade::allowed(true, true));
    CHECK(!arcade::blocked([](const char*) -> const char* { return nullptr; }));
    CHECK(!arcade::blocked([](const char*) -> const char* { return ""; }));
    for (const char* name : {"T5_NET_MODE", "T5_CTL_DIR", "T5_FIGHT", "T5_FIGHT_FILE",
                            "T5_REPLAY_FILE", "T5_REPLAY_LIVE"}) {
        CHECK(!arcade::blocked([&](const char* key) -> const char* {
            return strcmp(key, name) == 0 ? "" : nullptr;
        }));
        for (const char* value : {"host", "replay", "local", "0", "1", "path", " "}) {
            const bool blocked = arcade::blocked([&](const char* key) -> const char* {
                return strcmp(key, name) == 0 ? value : nullptr;
            });
            CHECK(blocked);
            CHECK(!arcade::allowed(true, blocked));
        }
        // A persistent process can enter an online/replay session after boot;
        // the decision is queried again rather than cached from the first call.
        const char* session = "";
        const auto lookup = [&](const char* key) -> const char* {
            return strcmp(key, name) == 0 ? session : nullptr;
        };
        CHECK(arcade::allowed(true, arcade::blocked(lookup)));
        session = "active";
        CHECK(!arcade::allowed(true, arcade::blocked(lookup)));
    }
    for (const char* name : {"T5_DF_PROBE", "T5_UNLOCK_ONLINE"}) {
        CHECK(arcade::allowed(true, arcade::blocked([&](const char* key) -> const char* {
            return strcmp(key, name) == 0 ? "save" : nullptr;
        })));
    }
    puts("offline gate ok");

    for (unsigned humans : {0u, 1u, 2u, 3u})
        CHECK(arcade::single_human(humans) == (humans == 1));
    puts("single-human gate ok");

    // Every regular opponent and every normal DR stage produces an original
    // stage. Varying the prior stage exercises collisions in shared homes.
    for (int opponent = 0; opponent < 35; ++opponent) {
        for (int picked = 17; picked <= 34; ++picked) {
            for (int previous = -1; previous <= 34; ++previous) {
                const int stage = arcade::stage_for(opponent, picked, previous);
                CHECK(original_stage(stage));
                CHECK(stage != previous);
                CHECK(stage == arcade::stage_for(opponent, picked, previous));
            }
        }
    }
    puts("table bounds and no repeat ok");

    // Final Stage is id 15; id 13 is Poolside. The final boss must never
    // accidentally use Poolside because of the public stage-name numbering.
    for (int picked = 0; picked <= 34; ++picked)
        for (int previous = -1; previous <= 13; ++previous)
            CHECK(arcade::stage_for(35, picked, previous) == 15);
    puts("final boss ok");

    // Unknown ids must stay bounded and deterministic, including sentinels.
    for (int opponent : {-1, 36, 255, 0x7FFFFFFF})
        for (int picked : {-1, 0, 13, 14, 15, 16, 34, 255}) {
            const int stage = arcade::stage_for(opponent, picked, -1);
            CHECK(original_stage(stage));
            CHECK(stage == arcade::stage_for(opponent, picked, -1));
        }
    puts("unknown opponents ok");

    if (failures) { printf("FAIL %d / %d checks\n", failures, checks); return 1; }
    printf("PASS %d checks\n", checks);
    return 0;
}
