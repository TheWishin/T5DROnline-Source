/*
 * The training overlay without the game (tests/test_training.py builds and runs it):
 *   - src/training/training_logic.h: Tekken notation, the input history, the
 *     frame-data tracker fed frame sequences shaped like the fights traced in
 *     docs/TRAINING.md (jab on block +3 and on hit +9, a whiff, a string, a
 *     defender pressing during block stun, a knockdown, a counter hit, P2
 *     attacking, a trade-free walk);
 *   - ps3recomp patch 0045 libs/video/rsx_overlay.c built with
 *     RSX_OVERLAY_NO_D3D: the font (every character the overlay writes has its
 *     own glyph, no two letters or digits alike) and the layout (whole window
 *     pixels, a whole number of them per font pixel, the letterbox, alignment,
 *     shadows, UTF-8).
 * Prints "PASS <n> checks" and exits 0, or the failed checks and exits 1.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <vector>

#include "rsx_overlay.h"
#include "training_logic.h"

using namespace training;

static int g_checks = 0, g_fail = 0;
#define CHECK(c) do { g_checks++; if (!(c)) { g_fail++; printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)
#define CHECK_EQ(a, b) do { g_checks++; long long _a = (long long)(a), _b = (long long)(b); \
    if (_a != _b) { g_fail++; printf("FAIL %s:%d: %s == %s (%lld vs %lld)\n", __FILE__, __LINE__, #a, #b, _a, _b); } } while (0)

/* ---- notation and history ----------------------------------------------------- */
static void test_notation()
{
    CHECK_EQ(notation(0, false).dir, 5);
    CHECK_EQ(notation(kRight, false).dir, 6);
    CHECK_EQ(notation(kLeft, false).dir, 4);
    CHECK_EQ(notation(kDown | kRight, false).dir, 3);
    CHECK_EQ(notation(kDown | kLeft, false).dir, 1);
    CHECK_EQ(notation(kUp | kLeft, false).dir, 7);
    CHECK_EQ(notation(kUp | kRight, false).dir, 9);
    CHECK_EQ(notation(kUp, false).dir, 8);
    CHECK_EQ(notation(kDown, false).dir, 2);
    /* the fighter on the right: toward the opponent is LEFT */
    CHECK_EQ(notation(kLeft, true).dir, 6);
    CHECK_EQ(notation(kRight, true).dir, 4);
    CHECK_EQ(notation(kDown | kLeft, true).dir, 3);
    CHECK_EQ(notation(kUp | kRight, true).dir, 7);
    /* left and right together: neither; up and down together: neither */
    CHECK_EQ(notation(kLeft | kRight, false).dir, 5);
    CHECK_EQ(notation(kLeft | kRight | kDown, false).dir, 2);
    CHECK_EQ(notation(kUp | kDown | kRight, false).dir, 6);
    /* buttons: 1 = SQUARE, 2 = TRIANGLE, 3 = CROSS, 4 = CIRCLE */
    CHECK_EQ(notation(kSquare, false).buttons, 1);
    CHECK_EQ(notation(kTriangle, false).buttons, 2);
    CHECK_EQ(notation(kCross, false).buttons, 4);
    CHECK_EQ(notation(kCircle, false).buttons, 8);
    char b[16];
    buttons_text(notation(kSquare | kTriangle, false).buttons, b, sizeof b);
    CHECK(!strcmp(b, "1+2"));
    buttons_text(notation(kSquare | kTriangle | kCross | kCircle, true).buttons, b, sizeof b);
    CHECK(!strcmp(b, "1+2+3+4"));
    buttons_text(notation(kCross | kCircle | kDown, false).buttons, b, sizeof b);
    CHECK(!strcmp(b, "3+4"));
    buttons_text(0, b, sizeof b);
    CHECK(!strcmp(b, ""));
}

static void test_history()
{
    History<4> h;
    CHECK_EQ(h.count, 0);
    h.push(notation(0, false));
    h.push(notation(0, false));
    h.push(notation(0, false));
    CHECK_EQ(h.count, 1);
    CHECK_EQ(h.rows[0].frames, 3);
    h.push(notation(kSquare, false));
    CHECK_EQ(h.count, 2);
    CHECK_EQ(h.rows[0].n.buttons, 1);
    CHECK_EQ(h.rows[0].frames, 1);
    CHECK_EQ(h.rows[1].frames, 3);
    for (int i = 0; i < 10; i++) h.push(notation(i % 2 ? kRight : kLeft, false));
    CHECK_EQ(h.count, 4);                       /* the oldest rows fall off */
    CHECK_EQ(h.rows[0].n.dir, 6);
    CHECK_EQ(h.rows[1].n.dir, 4);
    h.clear();
    CHECK_EQ(h.count, 0);
}

/* ---- frame data ---------------------------------------------------------------- */
/* One fighter's timeline: a list of per-frame states built by the helpers. */
struct Timeline {
    std::vector<Sample> f;
    explicit Timeline(int n) : f((size_t)n) { for (auto& s : f) { s.hp = 170; s.can_act = true; } }
    /* a move starting at `start`: new move, not able to act until `act` */
    void move(int start, uint32_t cls, int act)
    {
        f[(size_t)start].new_move = true;
        for (int t = start; t < act && t < (int)f.size(); t++) { f[(size_t)t].can_act = false; f[(size_t)t].cls = cls; }
        if (act < (int)f.size()) { f[(size_t)act].cls = cls; f[(size_t)act].end_window = true; }
    }
    void active(int from, int to) { for (int t = from; t <= to; t++) f[(size_t)t].active = true; }
    void damage(int at, int d) { for (int t = at; t < (int)f.size(); t++) f[(size_t)t].hp -= d; }
    void input(int from, int to, uint16_t m) { for (int t = from; t <= to && t < (int)f.size(); t++) f[(size_t)t].input = m; }
    void act_from(int t) { for (int i = t; i < (int)f.size(); i++) f[(size_t)i].can_act = true; }
    /* standing idle (+0x168 0x8001) with the hips at y until frame `to` */
    void stand_until(int to, float y) { for (int t = 0; t < to; t++) { f[(size_t)t].stand = true; f[(size_t)t].y = y; } }
    void height(int from, int to, float y) { for (int t = from; t <= to && t < (int)f.size(); t++) f[(size_t)t].y = y; }
};

struct Run {
    std::vector<Result> results;
    std::vector<int> at;
};
static Run run(const Timeline& p1, const Timeline& p2)
{
    Tracker tr;
    Run r;
    for (size_t t = 0; t < p1.f.size(); t++) {
        Sample s[2] = { p1.f[t], p2.f[t] };
        const int n = tr.frame(s);
        for (int i = 0; i < n; i++) { r.results.push_back(tr.result(i)); r.at.push_back((int)t); }
        if (n) CHECK(tr.last().startup == tr.result(n - 1).startup && tr.last().kind == tr.result(n - 1).kind);
    }
    return r;
}

static void test_jab_block_and_hit()
{
    /* Jin's jab on block (traced): starts at 10, active at 19 (i10), can act
     * from 35; the guard reaction starts at 20, can act from 38 -> +3 */
    {
        Timeline a(80), d(80);
        a.move(10, 7, 35); a.active(19, 19);
        d.move(20, 0, 38);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) {
            CHECK_EQ(r.results[0].attacker, 0);
            CHECK_EQ(r.results[0].startup, 10);
            CHECK(r.results[0].kind == Kind::Block);
            CHECK_EQ(r.results[0].adv, 3);
            CHECK_EQ(r.at[0], 38);
        }
    }
    /* on hit: 7 damage at the active frame, a hit reaction (class 0x10000) that
     * can act from 44 -> +9 */
    {
        Timeline a(80), d(80);
        a.move(10, 7, 35); a.active(19, 19);
        d.damage(19, 7); d.move(20, 0x10000, 44);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) {
            CHECK(r.results[0].kind == Kind::Hit);
            CHECK_EQ(r.results[0].startup, 10);
            CHECK_EQ(r.results[0].adv, 9);
        }
    }
    /* the same exchange with P2 attacking P1 */
    {
        Timeline a(80), d(80);
        a.move(10, 7, 35); a.active(19, 19);
        d.move(20, 0, 38);
        const Run r = run(d, a);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) { CHECK_EQ(r.results[0].attacker, 1); CHECK_EQ(r.results[0].adv, 3); }
    }
    /* a slow low on block: startup 16, the attacker can act 15 frames after the defender */
    {
        Timeline a(120), d(120);
        a.move(10, 0xF, 59); a.active(25, 27);
        d.move(26, 0, 44);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) { CHECK_EQ(r.results[0].startup, 16); CHECK_EQ(r.results[0].adv, -15); }
    }
}

static void test_defender_presses()
{
    /* The defender presses 1 during block stun: the game opens its can-act
     * window early (33 instead of 38) to keep the press, and the jab comes out
     * at 39 -- the frame after the one it could act in. Still +3. */
    Timeline a(90), d(90);
    a.move(10, 7, 35); a.active(19, 19);
    d.move(20, 0, 39);
    d.act_from(33);                       /* the early window ... */
    for (int t = 33; t < 39; t++) d.f[(size_t)t].can_act = true;
    for (int t = 25; t < 39; t += 2) d.input(t, t, kSquare);
    d.move(39, 7, 64);                    /* ... and its jab */
    const Run r = run(a, d);
    CHECK(r.results.size() >= 1);
    if (!r.results.empty()) { CHECK_EQ(r.results[0].adv, 3); CHECK(r.results[0].kind == Kind::Block); }

    /* a press that starts nothing: after kPressWait frames the early window counts */
    Timeline a2(120), d2(120);
    a2.move(10, 7, 35); a2.active(19, 19);
    d2.move(20, 0, 33);
    d2.input(22, 22, kSquare);
    const Run r2 = run(a2, d2);
    CHECK_EQ(r2.results.size(), 1);
    if (r2.results.size() == 1) CHECK_EQ(r2.results[0].adv, -2);
}

static void test_whiff_and_walk()
{
    Timeline a(80), d(80);
    a.move(10, 7, 35); a.active(19, 19);
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 1);
    if (r.results.size() == 1) {
        CHECK(r.results[0].kind == Kind::Whiff);
        CHECK_EQ(r.results[0].startup, 10);
        CHECK_EQ(r.results[0].total, 25);
    }
    /* walking and crouching are new moves the fighter can act in: nothing */
    Timeline w(80), i(80);
    for (int t = 10; t < 40; t += 5) w.f[(size_t)t].new_move = true;
    w.input(10, 40, kRight);
    CHECK_EQ(run(w, i).results.size(), 0);
    /* a backdash: a move without active frames: nothing */
    Timeline bd(80), i2(80);
    bd.move(10, 0, 30);
    CHECK_EQ(run(bd, i2).results.size(), 0);
}

static void test_string()
{
    /* 1,2 on block: the second hit (2 pressed at 15) cancels the first before the attacker
     * could act. Each hit is a line with its own startup (1.1.9; before, one line with the
     * first hit's startup for the whole string): the 1 i10 without a number of its own (the
     * string went on), the 2 i10 from its own animation (20, active 29) with the advantage */
    Timeline a(120), d(120);
    a.move(10, 7, 20); a.active(19, 19);
    a.input(15, 15, kTriangle);
    a.move(20, 0xC, 60); a.active(29, 29);
    d.move(20, 0, 30);
    d.move(30, 0, 48);
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 2);
    if (r.results.size() == 2) {
        CHECK_EQ(r.results[0].startup, 10);
        CHECK(r.results[0].kind == Kind::Block);
        CHECK(r.results[0].no_adv);
        CHECK_EQ(r.at[0], 30);
        CHECK_EQ(r.results[1].startup, 10);
        CHECK(r.results[1].kind == Kind::Block);
        CHECK(!r.results[1].no_adv);
        CHECK_EQ(r.results[1].adv, -12);
    }
    /* the attacker mashing the same jab after it could act: two exchanges, +3 each */
    Timeline m(140), g(140);
    m.move(10, 7, 35); m.active(19, 19);
    m.move(36, 7, 61); m.active(45, 45);
    g.move(20, 0, 38);
    g.move(46, 0, 64);
    const Run r2 = run(m, g);
    CHECK_EQ(r2.results.size(), 2);
    if (r2.results.size() == 2) { CHECK_EQ(r2.results[0].adv, 3); CHECK_EQ(r2.results[1].adv, 3); }
}

static void test_down_and_counter()
{
    /* a knockdown: the defender cannot act for a long time */
    Timeline a(300), d(300);
    a.move(10, 0x9, 50); a.active(24, 25);
    d.damage(24, 30); d.move(25, 0x10000, 290);
    const Run r = run(a, d);
    CHECK(!r.results.empty());
    if (!r.results.empty()) {
        CHECK(r.results[0].kind == Kind::Down);
        CHECK_EQ(r.results[0].startup, 15);
        CHECK_EQ(r.at[0], 50 + (int)Tracker::kDownAfter + 1);
    }
    /* a sweep or a throw: the defender lies on the ground (+0x168 0x8004..) and can
     * act again soon after, still lying: a knockdown, no number -- shown as soon as it lies
     * (40), not when it is up again */
    Timeline k(150), l(150);
    k.move(10, 0x7, 50); k.active(25, 26);
    l.damage(25, 30); l.move(26, 0x10000, 40);
    for (int t = 40; t < 70; t++) l.f[(size_t)t].down = true;
    l.move(40, 0, 55);
    const Run r3 = run(k, l);
    CHECK_EQ(r3.results.size(), 1);
    if (r3.results.size() == 1) { CHECK(r3.results[0].kind == Kind::Down); CHECK_EQ(r3.results[0].startup, 16); CHECK_EQ(r3.results[0].active_end, 17); CHECK_EQ(r3.at[0], 40); }
    /* a counter hit: the defender was in its own attack when hit */
    Timeline c(100), e(100);
    c.move(10, 7, 35); c.active(19, 19);
    e.move(15, 0x5, 40);
    e.damage(19, 8); e.move(20, 0x10000, 46);
    const Run r2 = run(c, e);
    CHECK(!r2.results.empty());
    if (!r2.results.empty()) { CHECK(r2.results[0].kind == Kind::Counter); CHECK_EQ(r2.results[0].adv, 11); }
}

/* Moves whose hit reaction sets the idle flag early (traced: Bryan d+4 vs Jin,
 * local lockstep, docs/TRAINING.md): the defender's reaction 0x0307 reads
 * "can act" (+0x21C bit 0) 9 frames in, but its cancellable end (+0x220 bit
 * 24) comes at 29 and a jab pressed from then on starts at 30. The game's own
 * answer is +3 on hit; the overlay used to say -17. */
static void test_special_hit_reaction()
{
    /* d+4 starts at 10, active at 24 (i15), Bryan can act from 51 */
    auto attacker = [](Timeline& a) { a.move(10, 9, 51); a.active(24, 24); };
    /* the reaction: 9 damage, class 0x10000 from 25, the idle flag from 34, the end at 54, standing at 55 */
    auto reaction = [](Timeline& d) {
        d.damage(24, 9);
        d.move(25, 0x10000, 54);
        for (int t = 34; t < 54; t++) d.f[(size_t)t].can_act = true;
        for (int t = 54; t < 56; t++) d.f[(size_t)t].cls = 0x10000;
        d.f[55].new_move = true;
        d.f[55].cls = 0;
    };
    {
        Timeline a(160), d(160);
        attacker(a);
        reaction(d);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) {
            CHECK(r.results[0].kind == Kind::Hit);
            CHECK_EQ(r.results[0].startup, 15);
            CHECK_EQ(r.results[0].adv, 3);
        }
    }
    /* the defender mashing a jab from the hit on: the game opens its window early
     * (bit 24 without the low byte at 50, both at 55) and the jab starts at 56 */
    {
        Timeline a(160), d(160);
        attacker(a);
        d.damage(24, 9);
        d.move(25, 0x10000, 55);
        for (int t = 34; t < 55; t++) d.f[(size_t)t].can_act = true;
        for (int t = 26; t < 56; t += 2) d.input(t, t, kSquare);
        d.move(56, 7, 80);
        const Run r = run(a, d);
        CHECK(!r.results.empty());
        if (!r.results.empty()) { CHECK(r.results[0].kind == Kind::Hit); CHECK_EQ(r.results[0].adv, 4); }
    }
    /* the same move on block: a guard reaction (class 0) that can act from 37 -> -14 */
    {
        Timeline a(160), d(160);
        attacker(a);
        d.move(25, 0, 37);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) { CHECK(r.results[0].kind == Kind::Block); CHECK_EQ(r.results[0].adv, -14); }
    }
    /* a hit reaction whose idle flag comes with its end (every other reaction traced) is unchanged */
    {
        Timeline a(80), d(80);
        a.move(10, 7, 35); a.active(19, 19);
        d.damage(19, 7); d.move(20, 0x10000, 44);
        d.f[44].end_window = false;            /* idle flag only, after the reaction: class 0 there */
        d.f[44].cls = 0;
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) CHECK_EQ(r.results[0].adv, 9);
    }
}

/* A move of two animations (traced: Bryan's f+1+2 vs Jin, local lockstep): a wind-up
 * without active frames from 10, the attack animation from 28, active at 31 -> i22, not i4.
 * A second move started with a new button press still starts anew (SS into an attack). */
static void test_two_animation_move()
{
    {
        Timeline a(140), d(140);
        a.move(10, 0, 28);
        a.input(10, 10, kRight | kSquare | kTriangle);
        a.move(28, 0x16, 53); a.active(31, 33);
        d.move(32, 0, 56);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) { CHECK_EQ(r.results[0].startup, 22); CHECK(r.results[0].kind == Kind::Block); CHECK_EQ(r.results[0].adv, 3); }
    }
    {
        Timeline a(140), d(140);
        a.move(10, 0, 30);                      /* a sidestep ... */
        a.input(10, 11, kUp);
        a.input(19, 19, kTriangle);             /* ... and 2 pressed during it */
        a.move(20, 7, 45); a.active(29, 29);
        d.move(30, 0, 48);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 1);
        if (r.results.size() == 1) CHECK_EQ(r.results[0].startup, 10);
    }
}

/* Bryan's taunt 1+3+4 (traced in local lockstep, Bryan vs Jin): an animation in which
 * Bryan can act from its first frame (it is cancellable; a jab pressed in its last
 * active frame starts in the next one), active 28 frames in; Jin's reaction is a stun
 * (class 0x10000, no damage) whether he guards or walks into it, able to act again 15
 * frames after it began -- a jab mashed by Jin starts one frame later. So i28, hit,
 * +14 (the jab race: Bryan's jab starts 14 frames before Jin's). A jab Bryan whiffed
 * before must not lend the taunt its startup. */
static void test_cancellable_taunt()
{
    auto taunt = [](Timeline& a) {
        a.move(5, 6, 30); a.active(12, 12);     /* a jab into the air first: i8 */
        a.f[40].new_move = true;                /* the taunt: able to act all along ... */
        a.active(67, 69);                       /* ... active from its 28th frame */
        a.f[71].can_act = false;                /* one frame between it and its end pose */
        a.f[72].new_move = true;
    };
    {
        Timeline a(160), d(160);
        taunt(a);
        d.move(68, 0x10000, 83);                /* the stun: no damage */
        d.f[108].new_move = true;               /* standing again */
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 2);
        if (r.results.size() == 2) {
            CHECK(r.results[0].kind == Kind::Whiff);
            CHECK_EQ(r.results[0].startup, 8);
            CHECK(r.results[1].kind == Kind::Hit);
            CHECK_EQ(r.results[1].startup, 28);
            CHECK_EQ(r.results[1].adv, 14);
        }
    }
    /* Jin mashing a jab from the stun on: the window opens early (bit 24 alone at 79),
     * both at 83, his jab starts at 84 -> the same +14 */
    {
        Timeline a(160), d(160);
        taunt(a);
        d.move(68, 0x10000, 83);
        for (int t = 79; t < 83; t++) d.f[(size_t)t].cls = 0x10000;
        for (int t = 69; t <= 83; t += 2) d.input(t, t, kSquare);
        d.move(84, 7, 110); d.active(93, 93);
        const Run r = run(a, d);
        CHECK(r.results.size() >= 2);
        if (r.results.size() >= 2) {
            CHECK(r.results[1].kind == Kind::Hit);
            CHECK_EQ(r.results[1].startup, 28);
            CHECK_EQ(r.results[1].adv, 14);
        }
    }
    /* a guard reaction (class 0) without damage stays a block */
    {
        Timeline a(160), d(160);
        taunt(a);
        d.move(68, 0, 83);
        const Run r = run(a, d);
        CHECK_EQ(r.results.size(), 2);
        if (r.results.size() == 2) { CHECK(r.results[1].kind == Kind::Block); CHECK_EQ(r.results[1].adv, 14); }
    }
}

/* ---- 1.1.9: knockdowns, string hits, active windows (players' reports 2026-10-28) ----------------
 * Shaped like local-lockstep traces (Nina vs Jin, Devil Jin vs Jin, Jin vs Jin, NPUB30009 v01.00):
 * +0x734 is the hips' height, ~1,030 for Jin standing. */

/* Nina's d/f+2 launches Jin (traced: active 743-744 = i15~16, Jin airborne from 744, his hips at 2,375
 * at the top, back on the ground at 792). Mashing all four buttons he tech-rolls: new animations of
 * his reaction (class 0x20000 / 0x30000, never "lying" in +0x168) and able to act 81 frames after the
 * hit. The overlay said "HIT +24" (the tech roll's first animation counted as a move he started) or,
 * after the tech roll, a big number; it is a knockdown, shown at once. */
static void test_launch_and_tech_roll()
{
    Timeline a(200), d(200);
    a.input(9, 9, kDown | kRight | kTriangle);
    a.move(10, 0xC, 50); a.active(24, 25);          /* i15~16, Nina can act from 50 */
    d.stand_until(25, 1030.0f);
    d.damage(24, 12);
    d.move(25, 0x10000, 106);                       /* the air reaction */
    for (int t = 26; t < 60; t++) d.height(t, t, 1030.0f + (float)(t - 25) * 40.0f);   /* up ... */
    d.height(60, 73, 1500.0f); d.height(74, 75, 185.0f);                                /* ... down */
    for (int t = 69; t < 106; t += 2) d.input(t, t, kSquare | kTriangle | kCross | kCircle);
    d.f[75].new_move = true; for (int t = 75; t < 106; t++) d.f[(size_t)t].cls = 0x20000;   /* the tech roll */
    d.height(76, 93, 400.0f);
    d.f[94].new_move = true; for (int t = 94; t < 106; t++) d.f[(size_t)t].cls = 0x30000;
    d.height(94, 199, 900.0f);
    for (int t = 94; t < 106; t++) d.f[(size_t)t].can_act = true;   /* the idle bit, not the end */
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 1);
    if (r.results.size() == 1) {
        CHECK(r.results[0].kind == Kind::Down);
        CHECK_EQ(r.results[0].startup, 15);
        CHECK_EQ(r.results[0].active_end, 16);
        CHECK(r.at[0] < 40);                        /* in the air, not after the roll */
    }
    /* the same without heights (none read): a tech roll's animations are still no move of the
     * defender's: the advantage is from the reaction's real end (106), not from the roll's first
     * animation -- and that is a knockdown nobody saw, so the number stays (the old fallback) */
    Timeline d2 = d;
    for (auto& s : d2.f) { s.y = 0; s.stand = false; }
    const Run r2 = run(a, d2);
    CHECK_EQ(r2.results.size(), 1);
    if (r2.results.size() == 1) { CHECK(r2.results[0].kind == Kind::Hit); CHECK_EQ(r2.results[0].adv, 106 - 50); }
}

/* Crouching is +0x168 0x8002 (traced), not lying: a low blocked crouching is a block with its number.
 * training.cpp reads "down" only from 0x8004 on; the hips at ~840 of 1,030 are no knockdown either. */
static void test_crouch_block()
{
    Timeline a(120), d(120);
    a.move(10, 0xF, 59); a.active(25, 27);
    d.stand_until(10, 1030.0f);
    d.height(10, 119, 840.0f);
    d.move(26, 0, 44);
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 1);
    if (r.results.size() == 1) { CHECK(r.results[0].kind == Kind::Block); CHECK_EQ(r.results[0].adv, -15); CHECK_EQ(r.results[0].active_end, 18); }
}

/* Devil Jin's 1,2,3 on hit (traced, frames - 720): the 1 from 10, its active frame 19 opens an animation
 * of its own, the 2 from 20 (active 29), the 3 from 30 (active 54-60, it hits in its 5th active frame,
 * 58: Jin had been able to act at 56-57), Devil Jin can act from 84, Jin's hips below half his height
 * from 91. Each hit its own startup: i10, i10, i25~31 KND (the overlay said i10 for all of them). */
static void test_dj_string()
{
    Timeline a(160), d(160);
    a.input(9, 9, kSquare); a.input(15, 15, kTriangle); a.input(21, 21, kCross);
    a.move(10, 5, 84);
    a.f[19].new_move = true; a.active(19, 19);
    a.f[20].new_move = true; a.active(29, 29);
    a.f[30].new_move = true; a.active(54, 60);
    d.stand_until(19, 1030.0f); d.height(19, 159, 1000.0f);
    d.damage(19, 6); d.move(20, 0x10000, 56);
    d.damage(29, 8); d.f[30].new_move = true; for (int t = 30; t < 59; t++) d.f[(size_t)t].cls = 0x20000;
    d.f[56].end_window = true; d.f[57].end_window = true; d.f[56].can_act = true; d.f[57].can_act = true;
    d.damage(58, 25); d.f[59].new_move = true;
    for (int t = 58; t < 160; t++) { d.f[(size_t)t].can_act = false; d.f[(size_t)t].cls = 0x30000; }
    d.height(91, 159, 390.0f);
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 3);
    if (r.results.size() == 3) {
        CHECK_EQ(r.results[0].startup, 10); CHECK(r.results[0].kind == Kind::Hit); CHECK(r.results[0].no_adv);
        CHECK_EQ(r.results[1].startup, 10); CHECK(r.results[1].kind == Kind::Hit); CHECK(r.results[1].no_adv);
        CHECK_EQ(r.results[2].startup, 25); CHECK_EQ(r.results[2].active_end, 31);
        CHECK(r.results[2].kind == Kind::Down); CHECK_EQ(r.at[2], 91);
    }
    /* 1,2 alone on hit: i10 (no number), then i10 with the advantage of the 2 */
    Timeline a2(120), d2(120);
    a2.input(9, 9, kSquare); a2.input(15, 15, kTriangle);
    a2.move(10, 5, 52);
    a2.f[19].new_move = true; a2.active(19, 19);
    a2.f[20].new_move = true; a2.active(29, 29);
    d2.damage(19, 6); d2.move(20, 0x10000, 30);
    d2.damage(29, 8); d2.move(30, 0x20000, 60);
    const Run r2 = run(a2, d2);
    CHECK_EQ(r2.results.size(), 2);
    if (r2.results.size() == 2) {
        CHECK(r2.results[0].no_adv); CHECK_EQ(r2.results[0].startup, 10);
        CHECK(!r2.results[1].no_adv); CHECK_EQ(r2.results[1].startup, 10); CHECK_EQ(r2.results[1].adv, 8);
        CHECK(r2.results[1].kind == Kind::Hit);
    }
    /* a string's first hit into the air, the second blocked: WHIFF (no total), then the block */
    Timeline a3(120), d3(120);
    a3.input(9, 9, kSquare); a3.input(15, 15, kTriangle);
    a3.move(10, 5, 55);
    a3.f[19].new_move = true; a3.active(19, 19);
    a3.f[20].new_move = true; a3.active(29, 29);
    d3.move(30, 0, 50);
    const Run r3 = run(a3, d3);
    CHECK_EQ(r3.results.size(), 2);
    if (r3.results.size() == 2) {
        CHECK(r3.results[0].kind == Kind::Whiff); CHECK(r3.results[0].no_adv); CHECK_EQ(r3.at[0], 20);
        CHECK(r3.results[1].kind == Kind::Block); CHECK_EQ(r3.results[1].adv, -5);
    }
}

/* Jin's d/f+1 (traced: active in its 13th and 14th frame): Jin walking into it is hit in the 14th.
 * The startup is the first active frame and the window is shown: i13~14 (the overlay showed one
 * number). A single active frame stays i10. */
static void test_active_window()
{
    Timeline a(100), d(100);
    a.move(10, 0x9, 50); a.active(22, 23);
    d.damage(23, 10); d.move(24, 0x10000, 49);
    const Run r = run(a, d);
    CHECK_EQ(r.results.size(), 1);
    if (r.results.size() == 1) { CHECK_EQ(r.results[0].startup, 13); CHECK_EQ(r.results[0].active_end, 14); CHECK_EQ(r.results[0].adv, -1); }
    Timeline w(100), i(100);
    w.move(10, 0x9, 50); w.active(22, 23);
    const Run rw = run(w, i);
    CHECK_EQ(rw.results.size(), 1);
    if (rw.results.size() == 1) { CHECK(rw.results[0].kind == Kind::Whiff); CHECK_EQ(rw.results[0].startup, 13); CHECK_EQ(rw.results[0].active_end, 14); }
    char lead[64], tail[16];
    Tone tone;
    Result x; x.startup = 13; x.active_end = 14; x.kind = Kind::Block; x.adv = -1;
    format_result(x, false, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P1  i13~14  BLOCK")); CHECK(!strcmp(tail, "-1")); CHECK(tone == Tone::Red);
    x.active_end = 13; x.kind = Kind::Hit; x.adv = 9; x.attacker = 1;
    format_result(x, false, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  i13  HIT")); CHECK(!strcmp(tail, "+9")); CHECK(tone == Tone::Green);
    x.kind = Kind::Down; x.counter = true; x.startup = 15; x.active_end = 16;
    format_result(x, false, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  i15~16  COUNTER HIT")); CHECK(!strcmp(tail, "KND"));
    format_result(x, true, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  i15~16  KONTER")); CHECK(!strcmp(tail, "KND"));
    x.kind = Kind::Hit; x.counter = false; x.no_adv = true;
    format_result(x, true, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  i15~16  TREFFER")); CHECK(!strcmp(tail, ""));
    x.kind = Kind::Whiff; x.no_adv = false; x.total = 25; x.startup = 10; x.active_end = 10;
    format_result(x, false, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  i10  WHIFF")); CHECK(!strcmp(tail, "25F")); CHECK(tone == Tone::Grey);
    x.startup = 0;
    format_result(x, false, lead, sizeof lead, tail, sizeof tail, &tone);
    CHECK(!strcmp(lead, "P2  WHIFF"));
}

/* Synthetic coverage for the 1.2.0 request, not new measured fighter data:
 * different startups in the same string must stay different, for either
 * attacker. Contact on the last active frame must retain the whole window. */
static void test_string_unequal_startups()
{
    for (int attacker = 0; attacker < 2; attacker++) {
        Timeline a(110), d(110);
        a.move(10, 7, 70); a.active(19, 20);       /* i10~11 */
        a.input(25, 25, kTriangle);
        a.f[30].new_move = true; a.active(42, 43); /* i13~14, not i10 or i33 */
        d.move(21, 0, 78);                       /* contact at the first window's end */
        d.f[44].new_move = true;
        const Run r = attacker ? run(d, a) : run(a, d);
        CHECK_EQ(r.results.size(), 2);
        if (r.results.size() == 2) {
            const Result& first = r.results[0];
            const Result& last = r.results[1];
            CHECK_EQ(first.attacker, attacker); CHECK_EQ(last.attacker, attacker);
            CHECK_EQ(first.startup, 10); CHECK_EQ(first.active_end, 11); CHECK(first.no_adv);
            CHECK_EQ(last.startup, 13); CHECK_EQ(last.active_end, 14); CHECK(!last.no_adv);
            CHECK_EQ(last.adv, 8);
            char lead[64], tail[16]; Tone tone;
            format_result(last, false, lead, sizeof lead, tail, sizeof tail, &tone);
            CHECK(strstr(lead, "i13~14  BLOCK") != nullptr);
        }
        /* The first part whiffs instead: it keeps its own active window,
         * while the second part still starts counting at its own animation. */
        Timeline guard(110);
        guard.move(44, 0, 78);
        const Run w = attacker ? run(guard, a) : run(a, guard);
        CHECK_EQ(w.results.size(), 2);
        if (w.results.size() == 2) {
            CHECK(w.results[0].kind == Kind::Whiff); CHECK(w.results[0].no_adv);
            CHECK_EQ(w.results[0].startup, 10); CHECK_EQ(w.results[0].active_end, 11);
            CHECK(w.results[1].kind == Kind::Block);
            CHECK_EQ(w.results[1].startup, 13); CHECK_EQ(w.results[1].active_end, 14);
        }
    }
}

/* T5_TRAINING_POS: top as before; bottom inside the 720-unit canvas, nothing overlapping */
static void test_overlay_layout()
{
    const float rh = 18.0f;
    const Layout top = overlay_layout(false, 14, 3, rh);
    CHECK_EQ(top.hist_y, 190); CHECK_EQ(top.results_y, 176); CHECK_EQ(top.status_y, 176 + 54 + 14);
    for (int rows = 4; rows <= 24; rows++)
        for (int n = 1; n <= 3; n++) {
            const Layout b = overlay_layout(true, rows, n, rh);
            CHECK(b.hist_y + rh * rows + 4 <= 720 - 16);                        /* above the edge */
            CHECK(b.hist_y - 4 >= 0);
            CHECK_EQ(b.results_y + rh * n, b.hist_y + rh * rows);              /* both end on one line */
            CHECK(b.status_y + rh + 4 <= b.results_y - 4 - rh * (3 - n));       /* above three lines */
            CHECK(b.status_y > 360);
        }
}

/* ---- practice tools ----------------------------------------------------------------- */
struct ComboRun { std::vector<PAction> acts; std::vector<bool> hidden; };
static ComboRun combo(const std::vector<uint16_t>& frames, bool facing_left = false)
{
    Combo c;
    ComboRun r;
    for (uint16_t m : frames) {
        bool hide = false;
        const PAction a = c.frame(m, facing_left, &hide);
        if (a != PAction::None) r.acts.push_back(a);
        r.hidden.push_back(hide);
    }
    return r;
}

static void test_combos()
{
    /* SELECT, then 3 with the direction held at the press */
    const struct { uint16_t dir; PAction want; } cases[] = {
        { 0, PAction::ResetRound }, { kRight, PAction::DummyWallFront }, { kLeft, PAction::DummyWallBack },
        { kDown | kRight, PAction::PlayerWallFront }, { kDown | kLeft, PAction::PlayerWallBack },
    };
    for (const auto& c : cases) {
        const uint16_t d = c.dir;
        const ComboRun r = combo({ 0, kSelect, (uint16_t)(kSelect | d), (uint16_t)(kSelect | d | kCross),
                                   (uint16_t)(kSelect | d | kCross), (uint16_t)(kSelect | d), kSelect, 0, 0 });
        CHECK_EQ(r.acts.size(), 1);
        if (r.acts.size() == 1) CHECK(r.acts[0] == c.want);
        CHECK(!r.hidden[0]);
        for (int i = 1; i < 7; i++) CHECK(r.hidden[(size_t)i]);
        CHECK(!r.hidden[7]);
    }
    /* (1.2.4) d+3 / u+3: the dummy's wake-up, the next / the one before; the same on either side */
    for (bool facing_left : { false, true }) {
        const ComboRun r = combo({ kSelect, kSelect | kDown, kSelect | kDown | kCross, kSelect | kDown, kSelect,
                                   kSelect | kUp, kSelect | kUp | kCross, kSelect, 0 }, facing_left);
        CHECK_EQ(r.acts.size(), 2);
        if (r.acts.size() == 2) { CHECK(r.acts[0] == PAction::WakeNext); CHECK(r.acts[1] == PAction::WakePrev); }
    }
    /* on the right side forward is LEFT */
    {
        const ComboRun r = combo({ kSelect, kSelect | kLeft, kSelect | kLeft | kCross, 0 }, true);
        CHECK(r.acts.size() == 1 && r.acts[0] == PAction::DummyWallFront);
        const ComboRun r2 = combo({ kSelect, kSelect | kDown | kRight, kSelect | kDown | kRight | kCross, 0 }, true);
        CHECK(r2.acts.size() == 1 && r2.acts[0] == PAction::PlayerWallBack);
    }
    /* 1, 2, 4: record, play, loop; the direction does not matter */
    {
        const ComboRun r = combo({ kSelect, kSelect | kSquare, kSelect, kSelect | kTriangle, kSelect | kRight,
                                   kSelect | kRight | kCircle, 0 });
        CHECK_EQ(r.acts.size(), 3);
        if (r.acts.size() == 3) { CHECK(r.acts[0] == PAction::Record); CHECK(r.acts[1] == PAction::Play); CHECK(r.acts[2] == PAction::Loop); }
    }
    /* direction taps act on release; a tap with a button in between does not */
    {
        const ComboRun r = combo({ kSelect, kSelect | kUp, kSelect | kUp, kSelect, kSelect | kDown, kSelect,
                                   kSelect | kRight, kSelect, kSelect | kLeft, kSelect, 0 });
        CHECK_EQ(r.acts.size(), 4);
        if (r.acts.size() == 4) {
            CHECK(r.acts[0] == PAction::SlotNext); CHECK(r.acts[1] == PAction::SlotPrev);
            CHECK(r.acts[2] == PAction::DummyNext); CHECK(r.acts[3] == PAction::DummyPrev);
        }
        const ComboRun r2 = combo({ kSelect, kSelect | kRight, kSelect | kRight | kCross, kSelect | kRight, kSelect, 0 });
        CHECK(r2.acts.size() == 1 && r2.acts[0] == PAction::DummyWallFront);
        /* d, then df, then 3: one action, no slot change */
        const ComboRun r3 = combo({ kSelect, kSelect | kDown, kSelect | kDown | kRight, kSelect | kDown | kRight | kCross,
                                    kSelect | kDown, kSelect, 0 });
        CHECK(r3.acts.size() == 1 && r3.acts[0] == PAction::PlayerWallFront);
    }
    /* SELECT let go first: P1 stays hidden until the pad is neutral; without SELECT nothing happens */
    {
        const ComboRun r = combo({ kSelect, kSelect | kCross, kCross, kCross, 0, kCross, 0 });
        CHECK_EQ(r.acts.size(), 1);
        CHECK(r.hidden[2] && r.hidden[3]);
        CHECK(!r.hidden[4] && !r.hidden[5]);
        const ComboRun r2 = combo({ kCross, kRight | kCross, kSquare, kUp, 0 });
        CHECK_EQ(r2.acts.size(), 0);
        for (bool h : r2.hidden) CHECK(!h);
    }
    CHECK_EQ(flip_lr(kLeft | kSquare), kRight | kSquare);
    CHECK_EQ(to_rel(kLeft | kDown, true), kRight | kDown);
    CHECK_EQ(from_rel(kRight, true), kLeft);
    CHECK_EQ(from_rel(kRight, false), kRight);
    CHECK_EQ(flip_lr(kLeft | kRight), kLeft | kRight);
}

static void test_dummy()
{
    Sample d;
    d.hp = 170; d.right = true;
    Dummy dm;
    /* Game: nothing injected */
    CHECK_EQ(dm.frame(DummyMode::Game, d, 170), 0);
    /* Crouch: down */
    CHECK_EQ(dm.frame(DummyMode::Crouch, d, 170), kDown);
    /* BlockAfterHit: no pad (the game guards); guarding from the hit until idle 30 frames */
    CHECK_EQ(dm.frame(DummyMode::BlockAfterHit, d, 170), 0);
    CHECK(!dm.guarding());
    Sample h = d;
    h.hp = 160; h.new_move = true; h.cls = 0x10000; h.can_act = false;
    CHECK_EQ(dm.frame(DummyMode::BlockAfterHit, h, 170), 0);
    CHECK(dm.guarding());
    h.new_move = false;
    for (int i = 0; i < 20; i++) { dm.frame(DummyMode::BlockAfterHit, h, 160); CHECK(dm.guarding()); }
    Sample idle = d;
    idle.hp = 160;
    int guarded = 0;
    for (int i = 0; i < 40; i++) { dm.frame(DummyMode::BlockAfterHit, idle, 160); if (dm.guarding()) guarded++; }
    CHECK_EQ(guarded, Dummy::kGuardIdle - 1);
    CHECK(!dm.guarding());
    /* a block stun in between keeps it guarding */
    dm.frame(DummyMode::BlockAfterHit, h, 170);
    for (int i = 0; i < 10; i++) dm.frame(DummyMode::BlockAfterHit, idle, 160);
    Sample blk = idle; blk.can_act = false;
    for (int i = 0; i < 15; i++) { dm.frame(DummyMode::BlockAfterHit, blk, 160); CHECK(dm.guarding()); }
    for (int i = 0; i < 25; i++) { dm.frame(DummyMode::BlockAfterHit, idle, 160); CHECK(dm.guarding()); }
    /* the game's own TRAINING DUMMY setting: guard against all after the hit, stand before; crouch; stand to walk */
    {
        Dummy g;
        CHECK_EQ(g.setting(DummyMode::Game), -1);
        CHECK_EQ(g.setting(DummyMode::Crouch), Dummy::kSetController);
        CHECK_EQ(g.setting(DummyMode::Walk), Dummy::kSetController);
        CHECK_EQ(g.setting(DummyMode::Step), Dummy::kSetController);
        g.frame(DummyMode::BlockAfterHit, d, 170);
        CHECK_EQ(g.setting(DummyMode::BlockAfterHit), Dummy::kSetStand);
        g.frame(DummyMode::BlockAfterHit, h, 170);
        CHECK_EQ(g.setting(DummyMode::BlockAfterHit), Dummy::kSetGuardAll);
        for (int i = 0; i < Dummy::kGuardIdle; i++) g.frame(DummyMode::BlockAfterHit, idle, 160);
        CHECK_EQ(g.setting(DummyMode::BlockAfterHit), Dummy::kSetStand);
    }
    /* Walk: forward (toward P1 = LEFT on the right side) first, then back */
    Dummy w;
    CHECK_EQ(w.frame(DummyMode::Walk, d, 170), kLeft);
    for (int i = 1; i < Dummy::kWalkFrames; i++) w.frame(DummyMode::Walk, d, 170);
    CHECK_EQ(w.frame(DummyMode::Walk, d, 170), kRight);
    /* Step: a short tap of up, nothing, later a tap of down */
    Dummy s;
    std::vector<uint16_t> m;
    for (int i = 0; i < 2 * Dummy::kStepEvery; i++) m.push_back(s.frame(DummyMode::Step, d, 170));
    CHECK_EQ(m[0], kUp); CHECK_EQ(m[1], kUp); CHECK_EQ(m[2], 0);
    CHECK_EQ(m[(size_t)Dummy::kStepEvery], kDown); CHECK_EQ(m[(size_t)Dummy::kStepEvery + 2], 0);
}

static void test_recorder()
{
    static Recorder r;     /* 12 KB: not on the stack */
    r.clear_all();
    CHECK(r.state() == Recorder::State::Idle);
    r.toggle_play(false);                                   /* empty slot: nothing */
    CHECK(r.state() == Recorder::State::Idle);
    r.toggle_record();
    for (int i = 0; i < 5; i++) r.record((uint16_t)(i == 2 ? (kRight | kSquare | kSelect) : kDown));
    r.toggle_record();
    CHECK(r.state() == Recorder::State::Idle);
    CHECK_EQ(r.length(0), 5);
    uint16_t m = 0;
    r.toggle_play(false);
    int n = 0;
    while (r.next(&m)) { if (n == 2) CHECK_EQ(m, kRight | kSquare); else CHECK_EQ(m, kDown); n++; }
    CHECK_EQ(n, 5);
    CHECK(r.state() == Recorder::State::Idle);
    /* loop */
    r.toggle_play(true);
    for (int i = 0; i < 12; i++) CHECK(r.next(&m));
    CHECK(r.state() == Recorder::State::Looping);
    r.toggle_play(true);
    CHECK(r.state() == Recorder::State::Idle);
    /* slots: 8 (1.2.1; 5 before), wrapping both ways; changing the slot stops a playback */
    CHECK_EQ(Recorder::kSlots, 8);
    r.toggle_play(true);
    r.select(1);
    CHECK(r.state() == Recorder::State::Idle);
    CHECK_EQ(r.slot(), 1);
    r.select(-2);
    CHECK_EQ(r.slot(), Recorder::kSlots - 1);
    r.select(1);
    CHECK_EQ(r.slot(), 0);
    CHECK_EQ(r.length(1), 0);
    /* a full slot stops the recording */
    r.select(3);
    r.toggle_record();
    for (int i = 0; i < Recorder::kMaxFrames + 10; i++) r.record(kUp);
    CHECK(r.state() == Recorder::State::Idle);
    CHECK_EQ(r.length(3), Recorder::kMaxFrames);
    CHECK_EQ(r.length(0), 5);
    /* recording anew replaces the slot */
    r.select(-3);
    r.toggle_record();
    r.record(kLeft);
    r.toggle_record();
    CHECK_EQ(r.length(0), 1);
    /* the neutral frames before the first input go, the ones after it stay */
    r.toggle_record();
    for (uint16_t x : { 0, 0, 0, (int)kUp, 0, 0 }) r.record(x);
    r.toggle_record();
    CHECK_EQ(r.length(0), 3);
    r.toggle_play(false);
    CHECK(r.next(&m) && m == kUp);
    r.stop();
    /* nothing but neutral: an empty slot */
    r.toggle_record();
    for (int i = 0; i < 30; i++) r.record(0);
    r.toggle_record();
    CHECK_EQ(r.length(0), 0);
    r.toggle_play(true);
    CHECK(r.state() == Recorder::State::Idle);
}

/* Issue #30: the live pad is for the dummy, not the stationary P1 fighter.
 * PracticeGateTest checks that practice.cpp uses this same dummy-side conversion;
 * these checks cover the slot contents and per-frame playback without the game. */
static void test_recording_directions()
{
    static Recorder r;
    const struct { bool right; uint16_t raw, rel; } frames[] = {
        { true,  kLeft,                         kRight },                  /* forward on the right */
        { true,  kDown | kLeft | kSquare,        kDown | kRight | kSquare }, /* d/f+1 */
        { false, kRight | kTriangle,             kRight | kTriangle },      /* cross-up: f+2 */
        { false, kLeft,                         kLeft },                   /* back on the left */
        { true,  kRight,                        kLeft },                   /* cross back: back */
        { true,  kUp | kRight | kCircle,         kUp | kLeft | kCircle },    /* u/b+4 */
        { false, kLeft | kRight | kDown | kCross, kLeft | kRight | kDown | kCross },
        { false, 0,                             0 },
    };
    for (bool other_start_side : { false, true }) {
        r.clear_all();
        r.toggle_record();
        for (const auto& f : frames) {
            const bool dummy_right = f.right != other_start_side;
            const uint16_t raw = other_start_side ? flip_lr(f.raw) : f.raw;
            const uint16_t rel = to_rel(raw, dummy_right);
            CHECK_EQ(rel, f.rel);
            CHECK_EQ(from_rel(rel, dummy_right), raw);  /* live input must never be reversed */
            r.record(rel);
        }
        r.toggle_record();
        CHECK_EQ(r.length(0), sizeof frames / sizeof frames[0]);
        /* Start playback on either side, then cross up during the same playback. */
        for (bool start_right : { false, true }) {
            r.toggle_play(true);
            for (int lap = 0; lap < 2; lap++) {
                int i = 0;
                for (const auto& f : frames) {
                    const bool dummy_right = (i++ % 2) ? !start_right : start_right;
                    uint16_t rel = 0;
                    CHECK(r.next(&rel));
                    CHECK_EQ(rel, f.rel);
                    const uint16_t raw = from_rel(rel, dummy_right);
                    const uint16_t expected = dummy_right ? flip_lr(f.rel) : f.rel;
                    CHECK_EQ(raw, expected);
                    CHECK_EQ(notation(raw, dummy_right).dir, notation(f.rel, false).dir);
                    CHECK_EQ(notation(raw, dummy_right).buttons, notation(f.rel, false).buttons);
                }
            }
            r.stop();
        }
    }
    /* Every directional/button combination round-trips on either side, including
     * left+right, up+down, diagonals and all four attack buttons together. */
    for (bool dummy_right : { false, true }) {
        for (unsigned directions = 0; directions < 16; directions++) {
            for (unsigned buttons = 0; buttons < 16; buttons++) {
                const uint16_t raw = (uint16_t)((directions << 12) | (buttons << 4));
                CHECK_EQ(from_rel(to_rel(raw, dummy_right), dummy_right), raw);
            }
        }
    }
}

static bool near(float a, float b, float eps = 0.01f) { return fabsf(a - b) < eps; }

/* A stand-in for the game's walls: a square stage |x|, |z| <= w. A place
 * outside is not kept -- the fighter is put somewhere else (the game, traced:
 * a place inside the stage, not on the line) -- and with `nowall` nothing is
 * ever moved. */
struct Arena {
    float w = 4000;
    bool nowall = false;
    Place frame(Place p) const
    {
        if (nowall || (fabsf(p.x) <= w && fabsf(p.z) <= w)) return p;
        Place q = p;
        q.x = -0.7f * w;          /* "elsewhere": far from the line's end */
        q.z = 0.6f * w;
        return q;
    }
};

/* runs a wall reset against an arena: the result, and how many frames it took */
static Placer::Cmd place(PAction a, const Place& p1, const Place& dm, const Arena& ar, int* frames)
{
    Placer pl;
    int mover = -1;
    Place set;
    Placer::Cmd c;
    *frames = 0;
    if (!pl.start(a, p1, dm, &mover, &set)) return c;
    for (int i = 0; i < 400; i++) {
        (*frames)++;
        c = pl.next(ar.frame(set));
        if (c.done) return c;
        set = c.mover;
        /* the two slide together, kGap apart */
        const float gap = hypotf(c.mover.x - c.other.x, c.mover.z - c.other.z);
        if (fabsf(gap - Placer::kGap) > 0.5f) { g_fail++; printf("FAIL slide gap %.1f\n", gap); }
        g_checks++;
    }
    return c;
}

static void test_reset_gate()
{
    /* a reset waits until both fighters stand and can act, at most kMaxWait frames */
    Sample stand; stand.can_act = true; stand.stand = true;
    Sample air = stand; air.can_act = false; air.stand = false;          /* launched */
    Sample lying = stand; lying.can_act = false; lying.stand = false; lying.down = true;
    Sample moving = stand; moving.stand = false;                          /* in a move, cancellable or not */
    ResetGate g;
    CHECK(g.request(PAction::ResetRound, stand, stand) == PAction::ResetRound);   /* both standing: at once */
    CHECK(!g.waiting());
    CHECK(g.frame(stand, stand) == PAction::None);
    CHECK(g.request(PAction::ResetRound, stand, air) == PAction::None);           /* dummy in the air: waits */
    CHECK(g.waiting());
    bool late = true;
    for (int i = 0; i < 30; i++) CHECK(g.frame(stand, air, &late) == PAction::None);
    for (int i = 0; i < 60; i++) CHECK(g.frame(stand, lying) == PAction::None);
    CHECK(g.frame(moving, stand) == PAction::None);                                /* P1 still in a move */
    CHECK(g.frame(stand, stand, &late) == PAction::ResetRound && !late);           /* both stand: now, once */
    CHECK(!g.waiting() && g.frame(stand, stand) == PAction::None);
    /* a newer request replaces the waiting one; a wall reset waits the same way */
    CHECK(g.request(PAction::ResetRound, air, stand) == PAction::None);
    CHECK(g.request(PAction::DummyWallFront, air, stand) == PAction::None);
    CHECK(g.frame(stand, stand) == PAction::DummyWallFront);
    /* never standing: after kMaxWait frames anyway, marked late */
    CHECK(g.request(PAction::PlayerWallBack, stand, lying) == PAction::None);
    uint32_t n = 0;
    PAction a = PAction::None;
    while ((a = g.frame(stand, lying, &late)) == PAction::None && n < 1000) n++;
    CHECK(a == PAction::PlayerWallBack && late && n + 1 == ResetGate::kMaxWait);
    /* cancel drops it */
    CHECK(g.request(PAction::ResetRound, stand, air) == PAction::None);
    g.cancel();
    CHECK(!g.waiting() && g.frame(stand, stand) == PAction::None);
}

static void test_placer()
{
    const float pi2 = 1.5707963f;
    Place p1, dm;
    p1.x = 1000; p1.z = 0; p1.angle = -pi2;
    dm.x = -1000; dm.z = 0; dm.angle = pi2;
    CHECK(near(face_toward(p1.x, p1.z, dm.x, dm.z), -pi2));
    CHECK(near(face_toward(dm.x, dm.z, p1.x, p1.z), pi2));
    /* the slide starts kGap past the other fighter, on the far side */
    {
        Placer pl;
        int mover = -1;
        Place first;
        CHECK(pl.start(PAction::DummyWallFront, p1, dm, &mover, &first));
        CHECK_EQ(mover, 1);
        CHECK(near(first.x, 1000 - Placer::kGap) && near(first.z, 0));
        CHECK(pl.pending());
        CHECK(pl.start(PAction::PlayerWallBack, p1, dm, &mover, &first));
        CHECK_EQ(mover, 0);
        CHECK(near(first.x, -1000 + Placer::kGap));
        CHECK(pl.start(PAction::DummyWallBack, p1, dm, &mover, &first));
        CHECK(near(first.x, 1000 + Placer::kGap));
        CHECK(pl.start(PAction::PlayerWallFront, p1, dm, &mover, &first));
        CHECK(near(first.x, -1000 - Placer::kGap));
        CHECK(!pl.start(PAction::ResetRound, p1, dm, &mover, &first));
        CHECK(!pl.start(PAction::Record, p1, dm, &mover, &first));
    }
    /* every wall reset finds the wall within kStep / 16, inside it */
    {
        Arena ar;
        const struct { PAction a; int mover; float sign; } cases[] = {
            { PAction::DummyWallFront, 1, -1 },
            { PAction::DummyWallBack, 1, 1 },
            { PAction::PlayerWallFront, 0, -1 },
            { PAction::PlayerWallBack, 0, 1 },
        };
        for (const auto& k : cases) {
            int frames = 0;
            const Placer::Cmd c = place(k.a, p1, dm, ar, &frames);
            CHECK(c.done && c.wall);
            const float wx = c.out[k.mover].x * k.sign;
            CHECK(wx <= ar.w && wx > ar.w - Placer::kStep / 16 - 0.1f);
            CHECK(near(c.out[k.mover].z, 0));
            CHECK(near(c.out[1 - k.mover].x, c.out[k.mover].x - k.sign * Placer::kGap, 0.1f));
            /* both face each other */
            CHECK(near(c.out[k.mover].angle, -k.sign * pi2, 0.001f) && near(c.out[1 - k.mover].angle, k.sign * pi2, 0.001f));
            CHECK(frames < 25);
        }
    }
    /* no wall: the places from before, after the slide gave up */
    {
        Arena ar;
        ar.nowall = true;
        int frames = 0;
        const Placer::Cmd c = place(PAction::DummyWallFront, p1, dm, ar, &frames);
        CHECK(c.done && !c.wall);
        CHECK(near(c.out[0].x, 1000) && near(c.out[1].x, -1000));
        CHECK_EQ(frames, Placer::kMaxSteps + 1);
    }
    /* a diagonal line (after sidesteps): the gap is along the line */
    {
        Place a, b;
        a.x = 0; a.z = 0; b.x = -600; b.z = -800;
        Arena ar;
        ar.w = 3000;
        int frames = 0;
        const Placer::Cmd c = place(PAction::DummyWallFront, a, b, ar, &frames);
        CHECK(c.done && c.wall);
        CHECK(c.out[1].z >= -3000 && c.out[1].z < -3000 + 20);
        CHECK(near(c.out[0].x, c.out[1].x + 0.6f * Placer::kGap, 0.1f) && near(c.out[0].z, c.out[1].z + 0.8f * Placer::kGap, 0.1f));
    }
    /* on top of each other: the line is where P1 looks */
    {
        Placer pl;
        int mover;
        Place first;
        CHECK(pl.start(PAction::DummyWallFront, p1, p1, &mover, &first));
        CHECK(near(first.x, 1000 - Placer::kGap, 1) && near(first.z, 0, 1));
    }
    /* turning: the facing direction (sin a, cos a) turned by d is the one of a + d; the fighters'
     * matrices (rows (cos a, -sin a) and (sin a, cos a) in x/z) turn the same way */
    for (float a0 : { -1.5707963f, 0.3f, 2.5f })
        for (float d : { 3.1415927f, -0.7f, 1.2f }) {
            float x = sinf(a0), z = cosf(a0);
            turn(x, z, d);
            CHECK(near(x, sinf(a0 + d), 1e-4f) && near(z, cosf(a0 + d), 1e-4f));
            float rx = cosf(a0), rz = -sinf(a0);
            turn(rx, rz, d);
            CHECK(near(rx, cosf(a0 + d), 1e-4f) && near(rz, -sinf(a0 + d), 1e-4f));
        }
}

/* ---- font and layout ------------------------------------------------------------ */
static void test_font()
{
    uint8_t rows[7], other[7];
    const char* must = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-()%:./[]!?'";
    for (const char* p = must; *p; p++) {
        CHECK(rsx_overlay_glyph_rows((unsigned char)*p, rows));
        int on = 0;
        for (int r = 0; r < 7; r++) on += rows[r] != 0;
        CHECK(on > 0);
    }
    for (unsigned c = 1; c <= 9; c++) CHECK(rsx_overlay_glyph_rows(c, rows));
    for (unsigned c : { 0x0Bu, 0x0Cu, 0x0Eu, 0x0Fu, 0x10u, 0x11u, 0x12u }) CHECK(rsx_overlay_glyph_rows(c, rows));
    CHECK(rsx_overlay_glyph_rows(' ', rows));
    for (int r = 0; r < 7; r++) CHECK_EQ(rows[r], 0);
    /* no two letters, digits or directions look the same */
    std::vector<unsigned> distinct;
    for (const char* p = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"; *p; p++) distinct.push_back((unsigned char)*p);
    for (unsigned c = 1; c <= 9; c++) distinct.push_back(c);
    for (size_t i = 0; i < distinct.size(); i++)
        for (size_t j = i + 1; j < distinct.size(); j++) {
            rsx_overlay_glyph_rows(distinct[i], rows);
            rsx_overlay_glyph_rows(distinct[j], other);
            if (!memcmp(rows, other, 7)) { g_fail++; printf("FAIL glyphs 0x%02X and 0x%02X are the same\n", distinct[i], distinct[j]); }
            g_checks++;
        }
    CHECK(!rsx_overlay_glyph_rows(0x7F, rows));
    CHECK(!rsx_overlay_glyph_rows(200, rows));
}

static bool whole(float v) { return floorf(v) == v; }

static void test_layout()
{
    static rsx_overlay_quad q[256];
    const uint32_t white = RSX_OVL_RGBA(255, 255, 255, 255);
    rsx_overlay_begin();
    rsx_overlay_text(100, 200, 2, white, 0, "i10");
    rsx_overlay_end();
    int n = rsx_overlay_layout(1280, 720, 1280, 720, q, 256);
    CHECK_EQ(n, 3);
    if (n == 3) {
        CHECK_EQ(q[0].x0, 100); CHECK_EQ(q[0].y0, 200); CHECK_EQ(q[0].x1, 110); CHECK_EQ(q[0].y1, 214);
        CHECK_EQ(q[1].x0, 112); CHECK_EQ(q[2].x0, 124);
        CHECK_EQ(q[0].glyph, 'i'); CHECK_EQ(q[1].glyph, '1'); CHECK_EQ(q[2].glyph, '0');
        CHECK_EQ(q[0].rgba, white);
    }
    /* 1080p window: 3 window pixels per font pixel */
    n = rsx_overlay_layout(1920, 1080, 1280, 720, q, 256);
    CHECK_EQ(n, 3);
    if (n == 3) { CHECK_EQ(q[0].x0, 150); CHECK_EQ(q[0].y0, 300); CHECK_EQ(q[0].x1 - q[0].x0, 15); CHECK_EQ(q[0].y1 - q[0].y0, 21); CHECK_EQ(q[1].x0, 168); }
    /* a 16:10 window: bars above and below, the canvas inside the picture */
    n = rsx_overlay_layout(1920, 1200, 1280, 720, q, 256);
    CHECK_EQ(n, 3);
    if (n == 3) { CHECK_EQ(q[0].x0, 150); CHECK_EQ(q[0].y0, 360); }
    /* a 4:3 picture in a 1280x720 window (Arcade 4:3 in the default window): 1.5 window pixels per font pixel. Two
     * would draw the letters a third too large: lines 18 units apart ran into each other, so did the parts of a line */
    n = rsx_overlay_layout(1280, 720, 960, 720, q, 256);
    CHECK_EQ(n, 3);
    if (n == 3) {
        CHECK_EQ(q[0].x1 - q[0].x0, 7.5f); CHECK_EQ(q[0].y1 - q[0].y0, 10.5f); CHECK_EQ(q[1].x0 - q[0].x0, 9);
        CHECK(q[0].y1 - q[0].y0 < 18.0f * 0.75f);                  /* a row of the training display */
        CHECK(q[2].x1 - q[0].x0 <= rsx_overlay_text_width("i10", 2) * 0.75f);
    }
    /* odd sizes: everything on whole pixels, glyphs a whole number of pixels per font pixel */
    const uint32_t sizes[][2] = { { 1366, 768 }, { 1600, 900 }, { 2560, 1440 }, { 3440, 1440 }, { 3840, 2160 }, { 800, 600 } };
    for (auto& sz : sizes) {
        n = rsx_overlay_layout(sz[0], sz[1], 1280, 720, q, 256);
        CHECK_EQ(n, 3);
        for (int i = 0; i < n; i++) {
            CHECK(whole(q[i].x0) && whole(q[i].y0) && whole(q[i].x1) && whole(q[i].y1));
            const float w = q[i].x1 - q[i].x0, h = q[i].y1 - q[i].y0;
            CHECK(fmodf(w, 5.0f) == 0.0f && fmodf(h, 7.0f) == 0.0f && w / 5.0f == h / 7.0f && w >= 5.0f);
        }
    }
    /* right / centre alignment, shadow, boxes, spaces, UTF-8 */
    rsx_overlay_begin();
    rsx_overlay_text(1000, 10, 2, white, RSX_OVL_RIGHT, "+3");
    rsx_overlay_text(640, 40, 1, white, RSX_OVL_CENTER | RSX_OVL_SHADOW, "a b");
    rsx_overlay_rect(10.4f, 20.6f, 100.0f, 30.0f, RSX_OVL_RGBA(0, 0, 0, 150));
    rsx_overlay_text(0, 100, 1, white, 0, "\xC3\x84\xC3\x96\xC3\x9C\xC3\xA4\xC3\xB6\xC3\xBC\xC3\x9F?\x01\x09");
    rsx_overlay_end();
    n = rsx_overlay_layout(1280, 720, 1280, 720, q, 256);
    CHECK_EQ(n, 2 + 4 + 1 + 10);
    if (n == 17) {
        CHECK_EQ(q[1].x1, 1000);                                   /* right edge of "+3" */
        CHECK_EQ(q[0].x0, 1000 - (2 * 6 - 1) * 2);
        CHECK_EQ(q[2].rgba & 0xFFFFFF00u, 0);                      /* shadows first, black */
        CHECK_EQ(q[2].x0 - q[4].x0, 1);                            /* one font pixel down-right */
        CHECK_EQ(q[2].y0 - q[4].y0, 1);
        CHECK_EQ(q[4].x0, 640 - floorf((3 * 6 - 1) * 0.5f + 0.5f));
        CHECK_EQ(q[5].x0 - q[4].x0, 12);                           /* the space is skipped, not drawn */
        CHECK_EQ(q[6].glyph, -1);
        CHECK_EQ(q[6].x0, 10); CHECK_EQ(q[6].y0, 21); CHECK_EQ(q[6].x1, 110); CHECK_EQ(q[6].y1, 51);
        const int want[] = { 0x0B, 0x0C, 0x0E, 0x10, 0x11, 0x12, 0x0F, '?', 1, 9 };
        for (int i = 0; i < 10; i++) CHECK_EQ(q[7 + i].glyph, want[i]);
    }
    CHECK_EQ(rsx_overlay_text_width("+3", 2), 22);
    CHECK_EQ(rsx_overlay_text_width("", 2), 0);
    CHECK_EQ(rsx_overlay_text_width("\xC3\x84x", 1), 11);
    /* a list without end() is not shown; clear() empties it */
    rsx_overlay_begin();
    rsx_overlay_text(0, 0, 1, white, 0, "unpublished");
    CHECK_EQ(rsx_overlay_layout(1280, 720, 1280, 720, q, 256), 17);
    rsx_overlay_end();
    CHECK_EQ(rsx_overlay_layout(1280, 720, 1280, 720, q, 256), 11);
    rsx_overlay_clear();
    CHECK_EQ(rsx_overlay_layout(1280, 720, 1280, 720, q, 256), 0);
    /* A string needing an unprepared native glyph is omitted in full. Live
     * draw/width calls must not allocate a font or substitute question marks. */
    const char* unprepared = "a\xE2\x82\xAC";
    CHECK(!rsx_overlay_text_supported(unprepared));
    CHECK_EQ(rsx_overlay_text_width(unprepared, 1), 0);
    rsx_overlay_begin();
    rsx_overlay_text(0, 0, 1, white, 0, unprepared);
    rsx_overlay_end();
    CHECK_EQ(rsx_overlay_layout(1280, 720, 1280, 720, q, 256), 0);
    /* the quad budget is respected */
    CHECK_EQ(rsx_overlay_layout(1280, 720, 1280, 720, q, 0), 0);
}

int main()
{
    test_notation();
    test_history();
    test_jab_block_and_hit();
    test_defender_presses();
    test_whiff_and_walk();
    test_string();
    test_down_and_counter();
    test_special_hit_reaction();
    test_two_animation_move();
    test_cancellable_taunt();
    test_launch_and_tech_roll();
    test_crouch_block();
    test_dj_string();
    test_active_window();
    test_string_unequal_startups();
    test_overlay_layout();
    test_combos();
    test_dummy();
    test_recorder();
    test_recording_directions();
    test_placer();
    test_reset_gate();
    test_font();
    test_layout();
    if (g_fail) {
        printf("FAILED %d of %d checks\n", g_fail, g_checks);
        return 1;
    }
    printf("PASS %d checks\n", g_checks);
    return 0;
}
