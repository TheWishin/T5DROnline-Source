/* Host-only feedback from the fight's visible health and reactions. No guest
 * state, input, random generators or rollback state are changed. */
#pragma once
#include <atomic>
#include "../training/training_logic.h"

namespace rumble {

/* A window close can race a live effect. Arm the exit stop before forwarding. */
inline std::atomic<bool> requested{false};

enum class Kind { None, Block, Hit, Counter, Launch, Heavy, KO };
struct Effect {
    Kind kind = Kind::None;
    uint8_t small = 0, big = 0;
    uint32_t ms = 0;
};
inline const char* name(Kind k)
{
    switch (k) {
    case Kind::Block: return "block";
    case Kind::Hit: return "hit";
    case Kind::Counter: return "counter";
    case Kind::Launch: return "launch";
    case Kind::Heavy: return "heavy";
    case Kind::KO: return "ko";
    default: return "none";
    }
}

/* Original rounded US effects. Their timescale follows the observed EU
 * native feedback: short taps, impacts of a few tenths of a second, longer
 * heavy/KO responses. This does not reproduce its per-frame envelopes.
 * The runtime applies the user's Weak/Normal gain after this mapping. */
inline Effect effect(Kind k)
{
    switch (k) {
    case Kind::Block: return {k, 0, 24, 40};
    case Kind::Hit: return {k, 0, 96, 200};
    case Kind::Counter: return {k, 1, 160, 300};
    case Kind::Launch: return {k, 1, 192, 350};
    case Kind::Heavy: return {k, 1, 224, 450};
    case Kind::KO: return {k, 1, 224, 750};
    default: return {};
    }
}

inline int port_for(int player, bool online, int local_slot, int local_port)
{
    if (player < 0 || player > 1) return -1;
    if (!online) return player;
    return player == local_slot && local_port >= 0 && local_port < 7 ? local_port : -1;
}

inline int native_port_for(int player, bool resimulating, bool replay, uint32_t phase,
                           uint32_t round, bool online, int local_slot, int local_port)
{
    if (resimulating || replay || phase != 17 || (round != 5 && round != 6 && round != 8)) return -1;
    return port_for(player, online, local_slot, local_port);
}

/* All callers must be live boundaries; resimulation must not advance or reset
 * this observer. Invalid scenes and built-in KO replay reset its baseline. */
class Observer {
public:
    void reset() { *this = Observer(); }
    void frame(const training::Sample (&s)[2], Effect (&out)[2])
    {
        out[0] = {}; out[1] = {};
        ++tick_;
        for (int p = 0; p < 2; ++p)
            if (s[p].stand && s[p].y > 0 && training::acts(s[p])) standing_[p] = s[p].y;
        if (!have_) { copy(s); return; }
        for (int p = 0; p < 2; ++p) {
            const int a = 1 - p;
            /* A health refill/scene reset is not contact, nor is a rollback
             * correction that restores health. It becomes the new baseline. */
            if (s[p].hp > prev_[p].hp || prev_[p].hp <= 0) {
                last_hit_[p] = last_damage_[p] = 0; last_kind_[p] = Kind::None;
                upgraded_[p] = false; continue;
            }
            const int damage = prev_[p].hp - s[p].hp;
            /* A new-move flag can stay held through hit stop. Only a real
             * reaction transition may identify a damage-free contact. */
            const bool reaction_edge = s[p].new_move &&
                (!prev_[p].new_move || s[p].cls != prev_[p].cls || training::acts(prev_[p]));
            const bool reaction = prev_[a].active && reaction_edge && !training::acts(s[p]) &&
                                  (s[p].cls == 0 || s[p].cls >= 0x10000);
            const bool damaged = damage > 0;
            const bool stun = reaction && s[p].cls >= 0x10000;
            /* Health can fall one live boundary before the animation/reaction
             * flags arrive. Treat that delayed flag as the same contact, not
             * a second weaker pulse. Fresh damage always remains observable. */
            const bool recent_damage = last_damage_[p] && tick_ - last_damage_[p] <= 3;
            Kind kind = Kind::None;
            if (damaged || (stun && !recent_damage)) {
                if (s[p].hp <= 0) kind = Kind::KO;
                else if (damage >= 20) kind = Kind::Heavy;
                else if (!training::acts(prev_[p]) && prev_[p].cls > 0 && prev_[p].cls < 0x10000)
                    kind = Kind::Counter;
                else kind = Kind::Hit;
                last_hit_[p] = tick_; upgraded_[p] = false;
                last_kind_[p] = kind;
                if (damaged) last_damage_[p] = tick_;
            } else if (reaction && !stun && !recent_damage) kind = Kind::Block;
            /* A launcher becomes visible several live frames after impact.
             * Upgrade that same contact once, rather than vibrating every
             * frame of the airborne reaction or misclassifying a jump. */
            if (last_kind_[p] != Kind::KO && last_kind_[p] != Kind::Heavy && last_hit_[p] &&
                tick_ - last_hit_[p] <= 12 && !upgraded_[p] && standing_[p] > 0 &&
                s[p].y > standing_[p] + 250 && s[p].cls >= 0x10000) {
                kind = Kind::Launch; last_kind_[p] = kind; upgraded_[p] = true;
            }
            out[p] = effect(kind);
        }
        copy(s);
    }
private:
    void copy(const training::Sample (&s)[2]) { prev_[0] = s[0]; prev_[1] = s[1]; have_ = true; }
    training::Sample prev_[2] = {};
    float standing_[2] = {};
    uint64_t tick_ = 0, last_hit_[2] = {}, last_damage_[2] = {};
    Kind last_kind_[2] = {};
    bool have_ = false, upgraded_[2] = {};
};

} // namespace rumble
