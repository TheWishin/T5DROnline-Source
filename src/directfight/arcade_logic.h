/* Offline Arcade stage policy. These are authored associations with the stage
 * names in docs/DIRECTFIGHT.md, not a table copied from the game or a claim
 * that Tekken 5 assigned every character an exclusive home stage. */
#pragma once
#include <initializer_list>

namespace arcade {

constexpr bool allowed(bool enabled, bool blocked) { return enabled && !blocked; }

// Arcade's type also covers a local challenger match. Only one human means
// the selected opponent belongs to the CPU ladder and retry state may change.
constexpr bool single_human(unsigned humans) { return humans == 1; }

/* A themed home for each regular character in the public character-id order.
 * DR newcomers use the same themed fallback. Jinpachi is handled separately. */
constexpr int kHome[] = {
    3, 0, 4, 6, 7,    // Paul, Law, Lei, King, Yoshimitsu
    8, 11, 13, 13, 5, // Nina, Hwoarang, Xiaoyu, Christie, Jin
    2, 10, 10, 9, 1,  // Julia, Kuma, Panda, Bryan, Heihachi
    11, 8, 3, 6, 7,   // Kazuya, Lee, Steve, Marduk, Mokujin
    13, 12, 2, 8, 0,  // Eddy, Jack-5, Roger Jr., Anna, Wang
    2, 4, 3, 4, 8,    // Ganryu, Asuka, Bruce, Baek, Devil Jin
    7, 1, 11, 8, 10   // Raven, Feng, Armor King, Lili, Dragunov
};

constexpr int stage_for(int opponent, int picked, int previous)
{
    if (opponent == 35) return 15;  // Jinpachi: Final Stage, including a retry.
    int stage = opponent >= 0 && opponent < 35 ? kHome[opponent]
              : picked >= 17 && picked <= 30 ? picked - 17
              : picked >= 0 && picked <= 13 ? picked : 0;
    // Shared homes still give successive ladder fights different scenery.
    if (stage == previous) stage = (stage + 1) % 14;
    return stage;
}

/* A nonempty session setting blocks the feature, even "0": session variables
 * describe a process's purpose, not whether an individual option is enabled. */
template<class Lookup>
bool blocked(Lookup env)
{
    for (const char* name : { "T5_NET_MODE", "T5_CTL_DIR", "T5_FIGHT", "T5_FIGHT_FILE",
                             "T5_REPLAY_FILE", "T5_REPLAY_LIVE" }) {
        const char* value = env(name);
        if (value && *value) return true;
    }
    return false;
}

} // namespace arcade
