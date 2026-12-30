/*
 * Unit test of the "Arcade 4:3" layout (ps3recomp patch 0134, libs/video/rsx_hud43.h;
 * docs/PICTURE_FORMAT.md "Arcade 4:3"): where the renderer puts the game's 2D quads when the middle 4:3 of
 * the 16:9 picture is shown.
 *
 *   - the fight's top HUD lands on the arcade screen's places (boxes of a 960 x 720 picture, +-4 px), the
 *     right side the mirror of the left
 *   - quads over the screen's whole width are left alone
 *   - everything else is scaled about the middle by the screen's fit; the fit falls only as far as the 2D
 *     needs and only when it needs it for a while, never rises while a screen lasts
 *   - a fight is known by its life bars, the character select by its grid, with or without the game's hint
 *   - the clip-space form and the scissor say the same as the pixel form
 *
 *   hud43_test    prints "PASS <n> checks" (exit 0) or the failures (exit 1)
 *
 * Built by tests/test_arcade_43.py with clang-cl or cl. The quads are the ones the game draws (canvas
 * pixels of its 1280 x 720 screen, read from the renderer's trace).
 */
#include "rsx_hud43.h"
#ifdef HUD43_WITH_RECT          /* built against a runtime tree with patch 0134: the present's rectangle too */
#include "rsx_picture_rect.h"
#endif

#include <stdio.h>
#include <stdlib.h>

static int g_checks, g_fails;
#define CHECK(cond, ...)                                                        \
    do {                                                                        \
        g_checks++;                                                             \
        if (!(cond)) {                                                          \
            g_fails++;                                                          \
            printf("FAIL line %d: ", __LINE__); printf(__VA_ARGS__); printf("\n"); \
        }                                                                       \
    } while (0)

static int near(float a, float b, float tol) { return fabsf(a - b) <= tol; }

/* the place of point x (canvas) under a, in the shown 960-wide picture */
static float px(const h43_aff* a, float x) { return a->sx * x + a->tx - 160.0f; }
static float py(const h43_aff* a, float y) { return a->sy * y + a->ty; }

static h43_quad Q(float x0, float y0, float x1, float y1, uint32_t tw, uint32_t th)
{
    h43_quad q = { x0, y0, x1, y1, tw, th };
    return q;
}

static void fight_hud(void)
{
    h43_state s;
    h43_aff a, b;
    h43_reset(&s, H43_SCENE_FIGHT);
    CHECK(near(s.fit, 8.0f / 9.0f, 1e-6f), "fight fit %f", s.fit);

    /* the copy of the 3D picture and any full-width quad: untouched */
    h43_quad q = Q(0, 0, 1280, 720, 2048, 1440);
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE, "3D copy placed");
    q = Q(-60.5f, 305.9f, 1358.9f, 414.1f, 160, 112);
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE, "full-width band placed");

    /* timer: two digits; the art 588..692 x 42..90 -> 423..535 x 26..78 */
    q = Q(564.7f, 39.3f, 666.0f, 98.0f, 152, 88);
    CHECK(h43_place(&s, &q, &a) == H43_TIMER, "timer rule");
    CHECK(near(px(&a, 588), 423, 4) && near(px(&a, 692), 535, 4), "timer x %.1f..%.1f", px(&a, 588), px(&a, 692));
    CHECK(near(py(&a, 42), 26, 4) && near(py(&a, 90), 78, 4), "timer y %.1f..%.1f", py(&a, 42), py(&a, 90));
    q = Q(618.0f, 39.3f, 719.3f, 98.0f, 152, 88);
    CHECK(h43_place(&s, &q, &b) == H43_TIMER && b.sx == a.sx && b.tx == a.tx, "second digit, same place");
    /* the sign for no time limit: one quad there with another texture */
    q = Q(590.0f, 44.0f, 690.0f, 94.0f, 200, 100);
    CHECK(h43_place(&s, &q, &b) == H43_TIMER, "no-limit sign");

    /* life bar P1: frame quad 41.3..588 x 42.7..85.3, its art 55..580 x 47..82 -> 11..414 x 34..75 */
    q = Q(41.3f, 42.7f, 588.0f, 85.3f, 820, 64);
    CHECK(h43_place(&s, &q, &a) == H43_BAR && s.bars, "bar rule");
    CHECK(near(px(&a, 55), 11, 4) && near(px(&a, 580), 414, 4), "bar x %.1f..%.1f", px(&a, 55), px(&a, 580));
    CHECK(near(py(&a, 47), 34, 4) && near(py(&a, 82), 75, 4), "bar y %.1f..%.1f", py(&a, 47), py(&a, 82));
    CHECK(px(&a, 41.3f) > -1.0f, "the bar's quad starts in the picture: %.1f", px(&a, 41.3f));
    /* its fills use the same place: the drain edge and the dark lost part stay on the bar */
    q = Q(62.0f, 42.7f, 569.3f, 85.3f, 820, 64);
    CHECK(h43_place(&s, &q, &b) == H43_BAR && b.sx == a.sx && b.tx == a.tx && b.sy == a.sy, "fill place");
    /* P2: the mirror */
    q = Q(693.3f, 42.7f, 1240.0f, 85.3f, 820, 64);
    CHECK(h43_place(&s, &q, &b) == H43_BAR, "bar P2 rule");
    CHECK(near(px(&b, 1280 - 55), 960 - 11, 4) && near(px(&b, 1280 - 580), 960 - 414, 4), "bar P2 x %.1f..%.1f",
          px(&b, 700), px(&b, 1225));
    CHECK(near(px(&b, 700) + px(&a, 580), 960, 0.01f), "mirror exact");
    /* something else drawn on a bar (a flash) goes with it */
    q = Q(100.0f, 45.0f, 400.0f, 83.0f, 256, 32);
    CHECK(h43_place(&s, &q, &b) == H43_BAR, "overlay on the bar");

    /* round marks: quad 396.7..575.3 x 68..121.3; the marks 489.4..570.3 -> 336..411 */
    q = Q(396.7f, 68.0f, 575.3f, 121.3f, 268, 80);
    CHECK(h43_place(&s, &q, &a) == H43_MARK, "mark rule");
    CHECK(near(px(&a, 489.4f), 336, 4) && near(px(&a, 570.3f), 411, 4), "marks x %.1f..%.1f", px(&a, 489.4f),
          px(&a, 570.3f));
    q = Q(706.7f, 68.0f, 885.3f, 121.3f, 268, 80);
    CHECK(h43_place(&s, &q, &b) == H43_MARK, "mark P2 rule");
    CHECK(near(px(&b, 1280 - 570.3f + 2.0f), 552, 4) && near(px(&b, 1280 - 489.4f + 2.0f), 626, 4),
          "marks P2 x %.1f..%.1f", px(&b, 711.7f), px(&b, 792.6f));

    /* name band: starts off the picture (the grey band reaches in from the edge); rank plate 14.9..128.8 */
    q = Q(53.3f, 81.3f, 477.3f, 121.3f, 636, 60);
    CHECK(h43_place(&s, &q, &a) == H43_NAMEPLATE && s.n_bands == 1, "name band rule");
    CHECK(px(&a, 53.3f) < 0.0f && px(&a, 477.3f) > 300.0f, "name band x %.1f..%.1f", px(&a, 53.3f), px(&a, 477.3f));
    q = Q(53.3f, 114.7f, 181.3f, 178.7f, 192, 96);
    CHECK(h43_place(&s, &q, &a) == H43_RANK, "rank rule");
    CHECK(near(px(&a, 53.3f), 14.9f, 1) && near(px(&a, 181.3f), 128.8f, 1), "rank x %.1f..%.1f", px(&a, 53.3f),
          px(&a, 181.3f));
    CHECK(near(py(&a, 114.7f), 105, 1) && near(py(&a, 178.7f), 169, 1), "rank y %.1f..%.1f", py(&a, 114.7f),
          py(&a, 178.7f));
    /* a letter on the band is the name: starts 20 px into the picture, 87..107 high (quads 23.3 px) */
    q = Q(57.3f, 89.3f, 80.7f, 112.7f, 512, 544);
    CHECK(h43_place(&s, &q, &a) == H43_NAMETEXT, "name letter rule");
    CHECK(near(px(&a, 57.3f), 15, 2) && near(py(&a, 89.3f), 87.7f, 1), "name letter %.1f, %.1f", px(&a, 57.3f),
          py(&a, 89.3f));
    /* a letter at the same height beside the band (the life left, in percent) is not a name */
    q = Q(520.0f, 95.0f, 540.0f, 115.0f, 512, 544);
    CHECK(h43_place(&s, &q, &a) == H43_FIT, "letter beside the band");
    /* texts above the bar keep their distance to it */
    q = Q(60.0f, 18.0f, 83.0f, 41.0f, 512, 544);
    CHECK(h43_place(&s, &q, &a) == H43_LABEL && near(py(&a, 41.0f), 41.0f - 11.9f, 0.01f), "label rule");

    /* PLAYER DATA: where the game's own 4:3 mode has it (-29.6..484.8), its text with it */
    q = Q(0.0f, 522.1f, 578.7f, 594.1f, 868, 108);
    CHECK(h43_place(&s, &q, &a) == H43_PANEL && s.panels, "panel rule");
    CHECK(near(px(&a, 0), -29.6f, 1) && near(px(&a, 578.7f), 484.8f, 1), "panel x %.1f..%.1f", px(&a, 0),
          px(&a, 578.7f));
    q = Q(195.3f, 557.3f, 218.7f, 580.7f, 512, 544);
    CHECK(h43_place(&s, &q, &b) == H43_PANELTEXT && b.tx == a.tx, "panel text rule");
    /* ... also in a frame where the panel has not been drawn yet (it fades in after its text) */
    h43_frame_end(&s); h43_frame_end(&s);
    for (int i = 0; i < 40; i++) h43_frame_end(&s);
    CHECK(!s.panels && !s.was_panels, "panel memory runs out");
    q = Q(1173.3f, 557.3f, 1196.7f, 580.7f, 512, 544);
    CHECK(h43_place(&s, &q, &b) == H43_PANELTEXT, "panel text without its panel");
    CHECK(px(&b, 1196.7f) < 960.0f, "its last letter is in the picture: %.1f", px(&b, 1196.7f));

    /* "WIN: n": as the game's own 4:3 (110..234 of 960), its number with it, the right side mirrored; a small
     * quad at that height without a WIN text is no number of it */
    q = Q(205.0f, 598.0f, 248.0f, 636.0f, 64, 60);
    CHECK(h43_place(&s, &q, &a) == H43_FIT, "a small quad without a WIN text");
    q = Q(98.0f, 596.0f, 231.3f, 636.0f, 200, 60);
    CHECK(h43_place(&s, &q, &a) == H43_WIN && near(px(&a, 98.0f), 107.0f, 5.0f), "WIN x %.1f", px(&a, 98.0f));
    q = Q(205.0f, 598.0f, 248.0f, 636.0f, 64, 60);
    CHECK(h43_place(&s, &q, &a) == H43_WIN && near(px(&a, 248.0f), 236.0f, 5.0f), "its number %.1f", px(&a, 248.0f));
    q = Q(1048.7f, 596.0f, 1182.0f, 636.0f, 200, 60);
    CHECK(h43_place(&s, &q, &a) == H43_WIN && near(px(&a, 1182.0f), 960.0f - 107.0f, 5.0f), "WIN on the right");
    h43_frame_end(&s); h43_frame_end(&s); h43_frame_end(&s);

    /* big texts in the middle: the width the game's own 4:3 mode gives them (8/9), the height kept */
    q = Q(437.4f, 246.8f, 704.0f, 305.4f, 400, 88);
    CHECK(h43_place(&s, &q, &a) == H43_FIT, "ROUND rule");
    CHECK(near(px(&a, 437.4f), 299.9f, 0.5f) && near(px(&a, 704.0f), 536.9f, 0.5f) && a.sy == 1.0f && a.ty == 0.0f,
          "ROUND x %.1f..%.1f", px(&a, 437.4f), px(&a, 704.0f));

    /* a help line of letters across the middle (patch 0138): one factor, also when the fit has fallen below the screen's own */
    {
        h43_state t = s;
        t.fit = 0.80f;
        float last = -1e9f;
        for (int i = 0; i < 24; i++) {
            q = Q(400.0f + 20.0f * i, 620.0f, 420.0f + 20.0f * i, 643.0f, 512, 544);
            CHECK(h43_place(&t, &q, &a) == H43_FIT && near(a.sx, 0.80f, 1e-6f), "letter %d of a line: factor %f", i, a.sx);
            CHECK(i == 0 || near(px(&a, q.x0), last, 0.01f), "letter %d starts at %.1f, the one before ends at %.1f", i,
                  px(&a, q.x0), last);
            last = px(&a, q.x1);
        }
        q = Q(437.4f, 246.8f, 704.0f, 305.4f, 400, 88);
        CHECK(h43_place(&t, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f), "ROUND keeps the screen's own factor");
    }

    /* sparks never change a fight's fit */
    q = Q(10.0f, 300.0f, 70.0f, 360.0f, 64, 64);
    h43_place(&s, &q, &a);
    CHECK(!h43_frame_end(&s) && near(s.fit, 8.0f / 9.0f, 1e-6f), "fight fit moved to %f", s.fit);

    /* the versus screen (same mode): name band and rank plate lower down move in x only, the name with them */
    h43_reset(&s, H43_SCENE_FIGHT);
    q = Q(53.3f, 436.0f, 477.3f, 476.0f, 636, 60);
    CHECK(h43_place(&s, &q, &a) == H43_NAMEPLATE && a.ty == 0.0f, "versus name band");
    q = Q(57.3f, 444.0f, 80.7f, 467.3f, 512, 544);
    CHECK(h43_place(&s, &q, &a) == H43_NAMETEXT && a.ty == 0.0f && near(px(&a, 57.3f), 15, 2), "versus name");
    q = Q(1098.7f, 470.0f, 1226.7f, 534.0f, 192, 96);                 /* the mirror of P1's 53.3..181.3 */
    CHECK(h43_place(&s, &q, &a) == H43_RANK && a.ty == 0.0f && near(px(&a, 1226.7f), 960 - 14.9f, 1),
          "versus rank P2 %.1f", px(&a, 1226.7f));
}

static void draw_frames(h43_state* s, h43_quad q, int n)
{
    h43_aff a;
    for (int i = 0; i < n; i++) { h43_place(s, &q, &a); h43_frame_end(s); }
}

static void fit_rules(void)
{
    h43_state s;
    h43_aff a;
    h43_reset(&s, -1);
    /* a screen that fits is not touched */
    h43_quad q = Q(448, 497, 832, 550, 576, 80);
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE, "fitting quad moved");
    CHECK(!h43_frame_end(&s) && s.fit == 1.0f, "fit %f", s.fit);
    h43_reset(&s, -1);
    /* a new screen whose 2D reaches 560 px from the middle and stands still: after H43_STILL frames at 0.84 */
    q = Q(1180, 27, 1200, 41, 512, 464);
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE, "first frame");
    CHECK(!h43_frame_end(&s) && s.fit == 1.0f, "fit after one frame %f", s.fit);
    draw_frames(&s, q, H43_STILL - 2);
    CHECK(s.fit == 1.0f, "fit before it stood still %f", s.fit);
    draw_frames(&s, q, 1);
    CHECK(near(s.fit, 0.84f, 1e-4f), "fit %f", s.fit);
    CHECK(h43_place(&s, &q, &a) == H43_FIT && px(&a, 1200) <= 960.0f - H43_MARGIN + 1.0f, "fitted %.1f", px(&a, 1200));
    /* it never rises while the screen lasts */
    draw_frames(&s, Q(448, 497, 832, 550, 576, 80), 100);
    CHECK(near(s.fit, 0.84f, 1e-4f), "fit rose to %f", s.fit);
    /* it falls when 2D stands still past it for H43_STILL frames ... */
    draw_frames(&s, Q(0, 300, 300, 340, 256, 64), H43_STILL - 1);
    CHECK(near(s.fit, 0.84f, 1e-4f), "fit fell early to %f", s.fit);
    draw_frames(&s, Q(448, 497, 832, 550, 576, 80), 1);                /* the run is broken */
    draw_frames(&s, Q(0, 300, 300, 340, 256, 64), H43_STILL - 1);
    CHECK(near(s.fit, 0.84f, 1e-4f), "fit fell after a broken run to %f", s.fit);
    draw_frames(&s, Q(0, 300, 300, 340, 256, 64), 1);
    CHECK(s.fit == H43_FIT_MIN, "fit %f", s.fit);
    /* ... or, when it moves, reaches past it for H43_OVER frames: then to the least any frame asked for */
    {
        h43_state m;
        h43_reset(&m, -1);
        for (int i = 0; i < H43_OVER - 1; i++) {
            q = Q(40.0f + 2.0f * (float)i, 300, 340.0f + 2.0f * (float)i, 340, 256, 64);
            h43_place(&m, &q, &a); h43_frame_end(&m);
        }
        CHECK(m.fit == 1.0f, "a moving quad lowered the fit after %d frames to %f", H43_OVER - 1, m.fit);
        q = Q(78.0f, 300, 378.0f, 340, 256, 64);
        h43_place(&m, &q, &a); h43_frame_end(&m);
        CHECK(near(m.fit, 0.84f, 1e-4f), "after a run of moving quads the fit is %f", m.fit);   /* 474 / 562 */
    }
    q = Q(0, 300, 300, 340, 256, 64);
    h43_place(&s, &q, &a);
    CHECK(near(px(&a, 0), 0.0f, 0.01f), "about the middle: %.2f", px(&a, 0));
    /* never below 3/4: a quad at the screen's edge is then exactly at the picture's edge */
    a = h43_fit_aff(H43_FIT_MIN);
    CHECK(near(px(&a, 0), 0, 0.01f) && near(px(&a, 1280), 960, 0.01f), "3/4 maps the screen onto the picture");
    /* a fade (two frames with nothing to fit) starts again */
    h43_frame_end(&s);                                                 /* the frame with the quad above */
    h43_frame_end(&s);
    CHECK(s.fit == H43_FIT_MIN, "one empty frame is no fade");
    h43_frame_end(&s);
    CHECK(s.fit == 1.0f && s.age == 0, "after a fade the fit is %f", s.fit);
    /* a text that slides in from the side does not squeeze the screen: mostly off the screen it does not
     * count, and on its way to its place it is past the fit for less than H43_OVER frames */
    for (int i = 0; i < 16; i++) {
        const float x = -900.0f + 67.5f * (float)i;                    /* 925 wide, ends at x 180..1105 */
        q = Q(x, 296, x + 925.0f, 424, 1388, 192);
        h43_place(&s, &q, &a); h43_frame_end(&s);
    }
    draw_frames(&s, Q(180, 296, 1105, 424, 1388, 192), 60);
    CHECK(s.fit == 1.0f, "a slide-in squeezed the screen to %f", s.fit);
    /* big art and menu sparks do not count */
    h43_reset(&s, -1);
    q = Q(-2.9f, 0, 669.1f, 720, 672, 720); h43_place(&s, &q, &a);
    q = Q(100, 100, 1180, 600, 1024, 512); h43_place(&s, &q, &a);
    q = Q(1.5f, 392.9f, 57.6f, 448.9f, 64, 64); h43_place(&s, &q, &a);
    CHECK(s.ext == 0.0f && !h43_frame_end(&s) && s.fit == 1.0f, "big art or sparks counted: %f", s.ext);
    CHECK(h43_fit_for(100) == 1.0f && h43_fit_for(474) == 1.0f && h43_fit_for(10000) == H43_FIT_MIN, "fit_for");
}

/* which screen is up: from the draws, with or without the game's hint */
static void screens(void)
{
    h43_state s;
    h43_aff a, b;
    const h43_quad bar = Q(41.3f, 42.7f, 588.0f, 85.3f, 820, 64), round = Q(437.4f, 246.8f, 704.0f, 305.4f, 400, 88);
    h43_quad q;

    /* no hint (plain offline play, any mode): a life bar says "fight" at once, within its frame */
    h43_reset(&s, -1);
    q = round;
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE && s.scene == H43_SCENE_OTHER, "before the bar");
    q = bar;
    CHECK(h43_place(&s, &q, &a) == H43_BAR && s.scene == H43_SCENE_FIGHT && near(s.fit, 8.0f / 9.0f, 1e-6f), "bar");
    q = round;
    CHECK(h43_place(&s, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f), "ROUND after the bar %f", a.sx);
    h43_frame_end(&s);
    /* the HUD goes away (a replay, a win pose): still a fight for H43_HOLD frames */
    draw_frames(&s, round, H43_HOLD - 1);
    CHECK(s.scene == H43_SCENE_FIGHT, "fight forgotten after %d frames", H43_HOLD - 1);
    /* ... then any other screen, but nothing jumps: the fit stays until a fade */
    draw_frames(&s, round, 2);
    q = round;
    CHECK(s.scene == H43_SCENE_OTHER && h43_place(&s, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f),
          "after the hold: screen %d, factor %f", s.scene, a.sx);
    h43_frame_end(&s); h43_frame_end(&s); h43_frame_end(&s);
    q = round;
    CHECK(h43_place(&s, &q, &a) == H43_LEAVE && s.fit == 1.0f, "after a fade %f", s.fit);
    /* a PLAYER DATA panel says "fight" too (the versus screen of the offline modes) */
    q = Q(0.0f, 522.1f, 578.7f, 594.1f, 868, 108);
    CHECK(h43_place(&s, &q, &a) == H43_PANEL && s.scene == H43_SCENE_FIGHT, "panel");

    /* the character grid says "select" */
    h43_reset(&s, -1);
    for (int i = 0; i < 36; i++) {
        q = Q(93.5f + 90.4f * (float)(i % 12), 394.5f + 87.3f * (float)(i / 12), 189.5f + 90.4f * (float)(i % 12),
              490.5f + 87.3f * (float)(i / 12), 144, 144);
        h43_place(&s, &q, &a);
    }
    CHECK(s.scene == H43_SCENE_SELECT && s.fit == H43_FIT_SELECT, "select within its first frame: screen %d fit %f",
          s.scene, s.fit);
    h43_frame_end(&s);
    CHECK(s.scene == H43_SCENE_SELECT && s.fit == H43_FIT_SELECT, "select: screen %d fit %f", s.scene, s.fit);
    {   /* the very first cell is already placed for the select: no frame with the grid cut at the edge */
        h43_state f;
        h43_reset(&f, -1);
        q = Q(93.5f, 394.5f, 189.5f, 490.5f, 144, 144);
        CHECK(h43_place(&f, &q, &a) == H43_FIT && px(&a, 93.5f) >= H43_MARGIN, "first cell at %.1f", px(&a, 93.5f));
        /* one picture of that size somewhere else is not the grid */
        h43_reset(&f, -1);
        q = Q(600.0f, 100.0f, 696.0f, 196.0f, 144, 144);
        CHECK(h43_place(&f, &q, &a) == H43_LEAVE && f.scene == H43_SCENE_OTHER, "a lone picture taken for the grid");
        h43_reset(&f, -1);
        q = Q(93.5f, 394.5f, 189.5f, 490.5f, 144, 144);
        h43_place(&f, &q, &a);
        for (int i = 0; i < 4; i++) h43_frame_end(&f);
        CHECK(f.scene == H43_SCENE_OTHER, "one cell kept the select");
    }
    q = Q(93.5f, 481.8f, 189.5f, 577.8f, 144, 144);                  /* the grid's first cell */
    CHECK(h43_place(&s, &q, &a) == H43_FIT && px(&a, 93.5f) >= H43_MARGIN, "cell at %.1f", px(&a, 93.5f));
    q = Q(81.5f, 469.8f, 201.5f, 589.8f, 180, 180);                  /* its cursor */
    CHECK(h43_place(&s, &q, &a) == H43_FIT && px(&a, 81.5f) >= H43_MARGIN, "cursor at %.1f", px(&a, 81.5f));
    /* its handicap bars show the life bar's texture, small and lower down: not a fight */
    q = Q(237.0f, 226.0f, 417.0f, 254.0f, 820, 64);
    CHECK(h43_place(&s, &q, &a) == H43_FIT && s.scene == H43_SCENE_SELECT, "handicap bar taken for a life bar");
    /* its name band and rank plate stay with the rest of the screen */
    q = Q(237.0f, 265.0f, 620.0f, 300.0f, 636, 60);
    CHECK(h43_place(&s, &q, &a) == H43_FIT, "select name band");
    draw_frames(&s, Q(448, 497, 832, 550, 576, 80), 40);
    CHECK(s.scene == H43_SCENE_OTHER, "select kept without its grid");

    /* with the game's hint: a fight before its HUD is up (the versus screen, the intros) */
    h43_reset(&s, H43_SCENE_FIGHT);
    q = round;
    CHECK(h43_place(&s, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f), "hinted fight");
    /* the hint says "other" but a fight is drawn (the attract demo): the bars win while they are there */
    h43_reset(&s, H43_SCENE_OTHER);
    q = bar; h43_place(&s, &q, &a); h43_frame_end(&s);
    CHECK(s.scene == H43_SCENE_FIGHT, "bars under another mode");
    draw_frames(&s, round, 2);
    CHECK(s.scene == H43_SCENE_OTHER, "the hint counts again once the bars are gone");
    /* hint select -> fight (the game changes mode): a new screen at once */
    h43_reset(&s, H43_SCENE_SELECT);
    s.hint = H43_SCENE_FIGHT;
    CHECK(h43_frame_end(&s) && s.scene == H43_SCENE_FIGHT && near(s.fit, 8.0f / 9.0f, 1e-6f), "mode change");

    /* in a fight, what stands on one side is fitted (a CPU fighter's name plate at the screen's edge, a
     * practice name tag); what lies across the middle keeps 8/9 */
    h43_reset(&s, -1);
    q = bar; h43_place(&s, &q, &a);
    q = Q(1100.0f, 85.0f, 1278.0f, 112.0f, 300, 48);
    CHECK(h43_place(&s, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f), "first frame");
    h43_frame_end(&s);
    for (int i = 0; i < H43_STILL; i++) {
        q = bar; h43_place(&s, &q, &b);
        q = Q(1100.0f, 85.0f, 1278.0f, 112.0f, 300, 48); h43_place(&s, &q, &a);
        h43_frame_end(&s);
    }
    q = bar; h43_place(&s, &q, &b);
    q = Q(1100.0f, 85.0f, 1278.0f, 112.0f, 300, 48);
    CHECK(h43_place(&s, &q, &a) == H43_FIT && px(&a, 1278.0f) <= 960.0f, "name plate ends at %.1f", px(&a, 1278.0f));
    q = round;
    CHECK(h43_place(&s, &q, &a) == H43_FIT && near(a.sx, 8.0f / 9.0f, 1e-6f), "ROUND squeezed to %f", a.sx);
    q = bar;
    CHECK(h43_place(&s, &q, &a) == H43_BAR && a.sx == b.sx && a.tx == b.tx, "the bar does not move");
}

static void forms(void)
{
    /* clip space says what the pixels say */
    const h43_aff a = { 0.7721f, 127.89f, 1.1836f, -19.70f };
    float k0 = 2.0f / 1280.0f, k4 = -1.0f, k1 = -2.0f / 720.0f, k5 = 1.0f;     /* pixels -> clip */
    h43_clip(&a, 1280.0f, 720.0f, &k0, &k4, &k1, &k5);
    for (int i = 0; i < 50; i++) {
        const float x = (float)(rand() % 1280), y = (float)(rand() % 720);
        const float cx = x * k0 + k4, cy = y * k1 + k5;
        CHECK(near((cx + 1.0f) * 640.0f, a.sx * x + a.tx, 0.01f) && near((1.0f - cy) * 360.0f, a.sy * y + a.ty, 0.01f),
              "clip form at %.0f,%.0f", x, y);
    }
    /* a scissor goes with its draw, rounded outwards, kept on the screen */
    long l = 100, t = 50, r = 400, b = 80;
    h43_scissor(&a, &l, &t, &r, &b);
    CHECK(l == 205 && r == 437 && t == 39 && b == 75, "scissor %ld,%ld..%ld,%ld", l, t, r, b);
    const h43_aff m = h43_mirror(a);
    l = 880; t = 50; r = 1180; b = 80;
    h43_scissor(&m, &l, &t, &r, &b);
    CHECK(l == 1280 - 437 && r == 1280 - 205, "mirrored scissor %ld..%ld", l, r);
    l = 0; t = 0; r = 1280; b = 720;
    const h43_aff big = { 2.0f, -100.0f, 2.0f, -100.0f };
    h43_scissor(&big, &l, &t, &r, &b);
    CHECK(l == 0 && t == 0 && r == 1280 && b == 720, "scissor clamp");
    /* the sides: the picture enlarged until it covers the window */
    float uv[4];
    h43_cover(1920, 1080, 1440, 1080, uv);
    CHECK(near(uv[0], 0, 1e-5f) && near(uv[2], 1, 1e-5f) && near(uv[1], 0.125f, 1e-5f) && near(uv[3], 0.875f, 1e-5f),
          "cover 16:9 %f %f %f %f", uv[0], uv[1], uv[2], uv[3]);
    h43_cover(1280, 1024, 1280, 960, uv);                              /* a 5:4 screen: bars above and below */
    CHECK(uv[1] == 0.0f && uv[3] == 1.0f && uv[0] > 0.0f && near(uv[0] + uv[2], 1.0f, 1e-5f), "cover 5:4");
    h43_cover(3440, 1440, 1920, 1440, uv);
    CHECK(near(uv[2] - uv[0], 1.0f, 1e-5f) && near((uv[3] - uv[1]) * 3440.0f / 1920.0f, 1.0f, 1e-4f), "cover 21:9");
}

#ifdef HUD43_WITH_RECT
static void rects(void)
{
    /* "arcade" shows what "4:3" shows: the middle 960 x 720 of the picture, as large as the window allows */
    static const unsigned shapes[][2] = { { 1280, 720 }, { 1920, 1080 }, { 1920, 1200 }, { 3440, 1440 },
                                          { 1024, 768 }, { 1280, 1024 }, { 2560, 1440 }, { 640, 480 },
                                          { 2256, 1504 }, { 800, 600 } };
    CHECK(rsx_picture_mode_parse("arcade") == RSX_PIC_ARCADE && rsx_picture_mode_parse("Arcade") == RSX_PIC_ARCADE,
          "parse");
    CHECK(!strcmp(rsx_picture_mode_name(RSX_PIC_ARCADE), "arcade"), "name");
    CHECK(rsx_picture_mode_parse("4:3") == RSX_PIC_43 && rsx_picture_mode_parse("junk") == RSX_PIC_FIT, "others");
    for (unsigned i = 0; i < sizeof shapes / sizeof shapes[0]; i++) {
        rsx_pic_rect a, b;
        rsx_picture_rect(RSX_PIC_ARCADE, shapes[i][0], shapes[i][1], 1280, 720, &a);
        rsx_picture_rect(RSX_PIC_43, shapes[i][0], shapes[i][1], 1280, 720, &b);
        CHECK(!memcmp(&a, &b, sizeof a), "arcade rectangle differs from 4:3 in %ux%u", shapes[i][0], shapes[i][1]);
        /* the shown part is 4:3 and inside the window */
        const long w = a.cr - a.cl, h = a.cb - a.ct;
        CHECK(a.cl >= 0 && a.ct >= 0 && a.cr <= (long)shapes[i][0] && a.cb <= (long)shapes[i][1], "outside");
        CHECK(labs(w * 3 - h * 4) <= 4, "shown part %ldx%ld is not 4:3 in %ux%u", w, h, shapes[i][0], shapes[i][1]);
    }
}
#endif

int main(void)
{
    fight_hud();
    fit_rules();
    screens();
    forms();
#ifdef HUD43_WITH_RECT
    rects();
#endif
    if (g_fails) { printf("FAILED %d of %d checks\n", g_fails, g_checks); return 1; }
    printf("PASS %d checks\n", g_checks);
    return 0;
}
