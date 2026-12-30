/* The guest addresses src/ uses, for each program it knows (docs/EU.md "EU Online").
 *
 * src/ is written against the US program, NPUB30009 v01.00: every address in
 * it is a US address. The European "Online" edition (NPEA00019 v02.00 and
 * v02.01: the same program but for three bytes) is another build of the same
 * game -- the fight's code and the fighters' data the same, everything moved
 * by small per-unit shifts. For it, every US address src/ uses goes through
 * T5A() (one address) or T5R() (a range), which looks it up in the table
 * below:
 *
 *   { us, len, eu }   the US bytes [us, us + len) are the EU bytes [eu, eu + len)
 *
 * Code spans are whole functions whose instructions are the same in both
 * programs (the immediates -- addresses, offsets -- masked: tools/addr_map.py's
 * function match and the whole-text alignment of the two instruction streams),
 * so an address inside one is the same instruction in the other. Data spans
 * are proven by the programs' own code: the same instruction of a matched
 * function computes the US address in one and the EU address in the other
 * (lis/addi/ori, a load or store displacement, a TOC slot); a span is only as
 * long as such pairs with one and the same shift bracket it (a structure that
 * changed size in between would show as another shift). Nothing is guessed
 * and no neighbour's shift is borrowed: an address with no span is missing,
 * and asking for it stops the game with a line on stderr (it never falls back
 * to the US address, which in the EU program is some other variable). The
 * table holds facts about the two programs' layouts only -- no code, no game
 * data.
 *
 * For the US program (and a test harness without an ELF, t5_game.h Unread)
 * T5A(x) is x: one predictable branch, the US build behaves as before.
 *
 * How to write an address is at the end of this file ("addresses as constants"): T5A() in a function body,
 * `const t5game::Addr k = T5K(...)` for a constant. */
#pragma once

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "t5_game.h"

namespace t5game {

struct Span { uint32_t us, len, eu; };
struct Region { uint32_t us, uslen, eu, eulen; };
struct Range32 { uint32_t addr, len; };

/* NPEA00019 v02.00 / v02.01 ("Online", EU PSN), decrypted EBOOT.elf SHA-1 a26bc6e0... / ff07efe0... (both in
 * tools/build_game.py EU_ONLINE_PROGRAMS). Sorted by `us`, no overlaps (tests/test_eu_online_addr.py). */
#include "t5_addr_eu_online.inc"

inline const Span* eu_online_find(uint32_t us)
{
    size_t lo = 0, hi = sizeof(kEuOnline) / sizeof(kEuOnline[0]);
    while (lo < hi) {   /* the last span starting at or below `us` */
        const size_t mid = (lo + hi) / 2;
        if (kEuOnline[mid].us <= us) lo = mid + 1; else hi = mid;
    }
    return lo ? &kEuOnline[lo - 1] : nullptr;
}

[[noreturn]] inline void addr_missing(uint32_t us, uint32_t len)
{
    fprintf(stderr, "[t5] FATAL: no %s address for the US address 0x%08X (+0x%X): src/platform/t5_addr_eu_online.inc "
                    "does not have it; stopping rather than touching another variable (docs/EU.md)\n",
            game_name(), us, len);
    fflush(stderr);
    abort();
}

/* The EU Online address of the US bytes [us, us + len). */
inline uint32_t addr_eu_online(uint32_t us, uint32_t len)
{
    const Span* s = eu_online_find(us);
    if (!s || len == 0 || (uint64_t)us + len > (uint64_t)s->us + s->len) addr_missing(us, len);
    return s->eu + (us - s->us);
}

/* Only EU Online translates addresses and regions. For EU v01.00 and unknown programs an address stays the
 * US one: hooks_ok() / us_only() keep those modules off, so the values are never used. */
inline bool addr_identity()
{
    static const bool id = game() != Game::EU_ONLINE;
    return id;
}

/* This program's address of the US bytes [us, us + len) (the US program: us itself). */
inline uint32_t addr(uint32_t us, uint32_t len = 1)
{
    if (addr_identity()) return us;
    return addr_eu_online(us, len);
}

/* This program's counterpart of the US range [us, us + len) as "these objects": its own length where a structure in
 * it changed size (kEuOnlineRegions; hash masks and state lists only), else T5R(us, len) with the same length. */
inline Range32 region(uint32_t us, uint32_t len)
{
    if (addr_identity()) return { us, len };
    for (const Region& r : kEuOnlineRegions)
        if (r.us == us && r.uslen == len) return { r.eu, r.eulen };
    return { addr(us, len), len };
}

/* ---- addresses as constants ---------------------------------------------------------------------------------
 *
 * A constant that holds a game address is a t5game::Addr: it is constant-initialised with the US address (the
 * compiler puts it into the image; no code runs for it before main) and translated to this program's address the
 * first time it is read -- one load and one predictable branch after that, for the US program and EU Online alike.
 *
 * Why not `const uint32_t kX = T5A(0x...)` at namespace scope, as 1.2.1 .. 1.2.7 had it: T5A() was a function
 * call, so such a constant was filled in by a static constructor, in link order -- and the constructors that
 * install hooks (rb_hooks.cpp's Register, linked before rb_icall.cpp) read lists that were still all zero. The
 * two draw skip lists of the rollback were empty in every release from 1.2.1 to 1.2.7 because of it
 * (docs/ROLLBACK.md "The skip lists that were empty"). An Addr cannot be read too early: there is nothing to
 * wait for.
 *
 *   in a function body        T5A(0x...) / T5R(0x..., n)         an expression (uint32_t)
 *   at namespace scope        const t5game::Addr kX = T5K(0x...);          (T5KR(0x..., n) for a range)
 *                             const t5game::Addr kList[] = { T5K(0x...), T5K(0x...) };
 *   a range list              inside a function, as a function-local static: { T5REG(0x..., n) }
 *
 * The compiler keeps it that way: T5A / T5R / T5REG are statement expressions, which are an error at file scope
 * ("statement expression not allowed at file scope"); T5K's constructor is consteval and an Addr that is not a
 * named constant does not convert to a number, so `const uint32_t k = T5K(...)` does not compile either.
 * tests/test_addr_const.py checks the rest (no plain number at namespace scope gets its value at run time). */
#if defined(__cplusplus) && __cplusplus >= 202002L
#define T5_CONSTEVAL consteval
#else
#define T5_CONSTEVAL constexpr   /* the unit tests that build single headers as C++17 */
#endif
#if defined(__clang__)
#define T5_CONSTINIT [[clang::require_constant_initialization]]
#elif defined(__cplusplus) && __cplusplus >= 202002L
#define T5_CONSTINIT constinit
#else
#define T5_CONSTINIT
#endif

class Addr {
public:
    /* the US address of one variable or function, or of the US bytes [us, us + len) */
    explicit T5_CONSTEVAL Addr(uint32_t us, uint32_t len = 1) : us_(us), len_(len), here_(0) {}
    Addr(const Addr&) = delete;
    Addr& operator=(const Addr&) = delete;

    /* this program's address */
    operator uint32_t() const &
    {
        const uint32_t h = __atomic_load_n(&here_, __ATOMIC_RELAXED);
        return h ? h : resolve();
    }
    operator uint32_t() const && = delete;   /* only a named constant is read: `uint32_t k = T5K(...)` is an error */

    constexpr uint32_t us() const { return us_; }   /* the US address it was written with (logs, tests) */

private:
#if defined(__clang__) || defined(__GNUC__)
    __attribute__((noinline))
#endif
    uint32_t resolve() const
    {
        const uint32_t h = addr(us_, len_);   /* stops the game when EU Online has no such address (addr_missing) */
        __atomic_store_n(&here_, h, __ATOMIC_RELAXED);   /* every thread stores the same value */
        return h;
    }
    uint32_t us_, len_;
    mutable uint32_t here_;   /* 0 = not asked for yet */
};

} // namespace t5game

/* One US address / the US range [x, x + n) in this program, in a function body (t5_addr.h "addresses as constants"). */
#define T5A(x) (({ T5_CONSTINIT static const ::t5game::Addr t5a_{ (uint32_t)(x) }; (uint32_t)t5a_; }))
#define T5R(x, n) (({ T5_CONSTINIT static const ::t5game::Addr t5a_{ (uint32_t)(x), (uint32_t)(n) }; (uint32_t)t5a_; }))
/* The same as the initializer of a constant: `const t5game::Addr kX = T5K(0x...);`, at namespace scope too. */
#define T5K(x) ::t5game::Addr{ (uint32_t)(x) }
#define T5KR(x, n) ::t5game::Addr{ (uint32_t)(x), (uint32_t)(n) }
/* A US address in a path that runs for the US program only (behind t5game::us_only(): developer tools). */
#define T5_US(x) ((uint32_t)(x))
/* For an initializer { addr, len } of a range list: this program's counterpart of the US range (t5game::region).
 * In a function body only -- a range list is a function-local static, built the first time it is asked for. */
#define T5REG(x, n) (({ ::t5game::region((uint32_t)(x), (uint32_t)(n)).addr; })), \
                    (({ ::t5game::region((uint32_t)(x), (uint32_t)(n)).len; }))
