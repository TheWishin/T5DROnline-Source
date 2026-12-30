/* When a re-simulated frame's sound is one that plays already (rb_sound.cpp; tests/test_rb_sound_key.py). */
#pragma once
#include <stdint.h>

namespace rb {

struct SoundKey { int32_t grp, ch, id; uint32_t flags; bool pos; };

/* The same sound: every argument of the play call, the id included. Until
 * 1.2.8 a sound on a channel (a fighter's voice, a hit) was matched without its
 * id, because the draw that picks a voice came from a generator a side thread
 * used too. A cry of pain of the corrected timeline was then taken for the
 * attack shout of the mispredicted one and never started. */
inline bool same_sound(const SoundKey& a, const SoundKey& b)
{
    return a.grp == b.grp && a.ch == b.ch && a.id == b.id && a.flags == b.flags && a.pos == b.pos;
}

} // namespace rb
