/* "Arcade 4:3", the 3D view: the pure part (src/netplay/arcade43_logic.h). Built and run by tests/test_arcade43.py.
 * No game, no game data: every number here is made up or follows from the geometry. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

#include "../../src/netplay/arcade43_logic.h"

static int g_checks = 0, g_fail = 0;
#define CHECK(c) do { g_checks++; if (!(c)) { g_fail++; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, e) (fabs((double)(a) - (double)(b)) <= (e))

static uint32_t g_rng = 12345u;
static double rnd() { g_rng = g_rng * 1664525u + 1013904223u; return (double)(g_rng >> 8) / 16777216.0; }

struct V4 { double v[4]; };
static V4 xform(const V4& a, const a43::M4& m)
{
    V4 r;
    for (int j = 0; j < 4; j++) { double s = 0; for (int i = 0; i < 4; i++) s += a.v[i] * m.m[i * 4 + j]; r.v[j] = s; }
    return r;
}
static V4 xform_f(const V4& a, const float* m)
{
    V4 r;
    for (int j = 0; j < 4; j++) { double s = 0; for (int i = 0; i < 4; i++) s += a.v[i] * (double)m[i * 4 + j]; r.v[j] = s; }
    return r;
}

/* a camera at `eye` looking at `at` (y up), as a view matrix for row vectors in the draw side's convention
 * (x right, y up, the camera looks along -z) */
static a43::M4 look_at(const double* eye, const double* at)
{
    double f[3] = { at[0] - eye[0], at[1] - eye[1], at[2] - eye[2] };
    const double fl = sqrt(f[0] * f[0] + f[1] * f[1] + f[2] * f[2]);
    for (double& x : f) x /= fl;
    const double up[3] = { 0, 1, 0 };
    double s[3] = { f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0] };
    const double sl = sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2]);
    for (double& x : s) x /= sl;
    const double u[3] = { s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0] };
    a43::M4 m = a43::identity();
    for (int i = 0; i < 3; i++) { m.m[i * 4 + 0] = s[i]; m.m[i * 4 + 1] = u[i]; m.m[i * 4 + 2] = -f[i]; }
    m.m[12] = -(eye[0] * s[0] + eye[1] * s[1] + eye[2] * s[2]);
    m.m[13] = -(eye[0] * u[0] + eye[1] * u[1] + eye[2] * u[2]);
    m.m[14] = (eye[0] * f[0] + eye[1] * f[1] + eye[2] * f[2]);
    return m;
}
/* the same view as the camera object holds it (y and z columns negated), big-endian floats */
static void to_guest(const a43::M4& gl, uint8_t* be)
{
    for (int i = 0; i < 16; i++) {
        const int c = i & 3;
        const float f = (float)((c == 1 || c == 2) ? -gl.m[i] : gl.m[i]);
        uint32_t u; memcpy(&u, &f, 4);
        be[i * 4] = (uint8_t)(u >> 24); be[i * 4 + 1] = (uint8_t)(u >> 16); be[i * 4 + 2] = (uint8_t)(u >> 8); be[i * 4 + 3] = (uint8_t)u;
    }
}

int main()
{
    /* the switch */
    CHECK(a43::format_is_arcade("arcade"));
    CHECK(a43::format_is_arcade("Arcade"));
    CHECK(a43::format_is_arcade("ARCADE43"));
    CHECK(a43::format_is_arcade("arcade4:3"));
    CHECK(!a43::format_is_arcade(nullptr));
    CHECK(!a43::format_is_arcade(""));
    CHECK(!a43::format_is_arcade("4:3"));
    CHECK(!a43::format_is_arcade("fit"));
    CHECK(!a43::format_is_arcade("arcadeX"));
    CHECK(!a43::format_is_arcade("arcade arcade arcade arcade"));

    /* the scale: 4:3 has the 16:9 projection's horizontal field of view; on a 16:9 frame its picture is 3/4 as
     * wide and, in clip units of the 16:9 projection, 3/4 as tall; times the enlargement */
    CHECK(NEAR(a43::kScale, 0.813, 1e-12));
    CHECK(NEAR(a43::kScale, a43::kZoom * (4.0 / 3.0) / (16.0 / 9.0), 1e-12));

    /* inverse */
    for (int n = 0; n < 200; n++) {
        a43::M4 a;
        for (double& x : a.m) x = rnd() * 4.0 - 2.0;
        a43::M4 inv;
        if (!a43::inverse(a, &inv)) continue;
        const a43::M4 p = a43::mul(a, inv);
        for (int i = 0; i < 16; i++) CHECK(NEAR(p.m[i], (i % 5 == 0) ? 1.0 : 0.0, 1e-6));
    }
    { a43::M4 z; memset(&z, 0, sizeof z); a43::M4 o; CHECK(!a43::inverse(z, &o)); }
    { a43::M4 z = a43::identity(); z.m[5] = NAN; a43::M4 o; CHECK(!a43::inverse(z, &o)); }

    /* the projection: horizontal field of view fixed, w = -z, near and far planes to -1 and +1 */
    {
        /* the angle: degrees times the title's factor, as a rounded 16-bit angle, never under 100 */
        CHECK(a43::fov_angle16(50.0f, 1.0f) == 9102);                 /* 9102.2 */
        CHECK(a43::fov_angle16(46.728973f, 1.07f) == 9102);
        CHECK(a43::fov_angle16(45.0f, 1.0f) == 8192);
        CHECK(a43::fov_angle16(45.002f, 1.0f) == 8192 && a43::fov_angle16(45.003f, 1.0f) == 8193);   /* rounded, not cut */
        CHECK(a43::fov_angle16(0.1f, 1.0f) == 100 && a43::fov_angle16(-3.0f, 1.0f) == 100);
        CHECK(a43::fov_angle16(40.0f, 1.0714285f) > a43::fov_angle16(40.0f, 1.07f));               /* 4:3 draws a little wider */
        const int a50 = a43::fov_angle16(50.0f, 1.0f);
        const a43::M4 p = a43::projection(a50, 16.0 / 9.0, 100.0, 5000000.0);
        CHECK(NEAR(p.m[0], 2.14457, 2e-5));
        CHECK(NEAR(p.m[5], 3.81256, 4e-5));
        CHECK(NEAR(p.m[10], -1.00004, 1e-6));
        CHECK(NEAR(p.m[14], -200.004, 1e-3));
        CHECK(p.m[11] == -1.0 && p.m[15] == 0.0);
        const V4 n = xform({ { 0, 0, -100.0, 1 } }, p), f = xform({ { 0, 0, -5000000.0, 1 } }, p);
        CHECK(NEAR(n.v[2] / n.v[3], -1.0, 1e-9));
        CHECK(NEAR(f.v[2] / f.v[3], 1.0, 1e-9));
        const a43::M4 q = a43::projection(a50, 4.0 / 3.0, 100.0, 5000000.0);
        CHECK(q.m[0] == p.m[0]);                              /* the same horizontal view */
        CHECK(NEAR(q.m[5] / p.m[5], 0.75, 1e-12));
    }

    /* the matrix: a world point drawn by the 16:9 camera, moved by the matrix, lands where the 4:3 camera with the
     * 4:3 projection puts it, enlarged, in the middle 4:3 of the 16:9 frame */
    double worst = 0, worst_text = 0, worst_raw = 0;
    for (int n = 0; n < 2000; n++) {
        const double at[3] = { rnd() * 400 - 200, 900 + rnd() * 300, rnd() * 400 - 200 };
        const double ang = rnd() * 6.28318, el = rnd() * 0.5 - 0.1;
        const double d16 = 5000 + rnd() * 3000, d43 = d16 - 800 * rnd();
        const double dir[3] = { cos(ang) * cos(el), sin(el), sin(ang) * cos(el) };
        const double e16[3] = { at[0] + dir[0] * d16, at[1] + dir[1] * d16, at[2] + dir[2] * d16 };
        /* the private camera: nearer, and a little to the side and up */
        const double e43[3] = { at[0] + dir[0] * d43 + rnd() * 60 - 30, at[1] + dir[1] * d43 + rnd() * 60 - 30, at[2] + dir[2] * d43 + rnd() * 60 - 30 };
        const double at43[3] = { at[0] + rnd() * 40 - 20, at[1] + rnd() * 40 - 20, at[2] + rnd() * 40 - 20 };
        const a43::M4 v16 = look_at(e16, at), v43 = look_at(e43, at43);
        /* each camera its own angle, factor and planes (the 4:3 game's factor is 1.0714, the 16:9 game's 1.07) */
        const float fov16 = (float)(30 + rnd() * 40), fov43 = (n & 1) ? fov16 : (float)(fov16 + rnd() * 4 - 2);
        const a43::M4 p16 = a43::projection(a43::fov_angle16(fov16, 1.07f), 16.0 / 9.0, 100.0, 5000000.0);
        const a43::M4 p43 = a43::projection(a43::fov_angle16(fov43, 1.0714285f), 4.0 / 3.0, (n & 2) ? 100.0 : 50.0, (n & 2) ? 5000000.0 : 3000000.0);
        uint8_t g16[64], g43[64];
        to_guest(v16, g16); to_guest(v43, g43);
        const a43::M4 r16 = a43::view_from_guest(g16), r43 = a43::view_from_guest(g43);
        for (int i = 0; i < 16; i++) CHECK(NEAR(r16.m[i], v16.m[i], fabs(v16.m[i]) * 1e-6 + 1e-6));
        float c[16];
        CHECK(a43::clip_matrix(r16, p16, r43, p43, a43::kZoom, c));
        for (int k = 0; k < 8; k++) {
            const V4 w = { { at[0] + rnd() * 3000 - 1500, at[1] + rnd() * 2000 - 1000, at[2] + rnd() * 3000 - 1500, 1.0 } };
            const V4 clip16 = xform(xform(w, r16), p16);
            const V4 got = xform_f(clip16, c);
            const V4 want = xform(xform(w, r43), p43);
            if (want.v[3] < 200.0 || clip16.v[3] < 200.0) continue;     /* in front of both cameras */
            /* pixels on the 1280 x 720 frame: the 4:3 picture is 960 wide in the middle, enlarged by kZoom */
            const double gx = 640.0 + 640.0 * got.v[0] / got.v[3], gy = 360.0 - 360.0 * got.v[1] / got.v[3];
            const double wx = 640.0 + 480.0 * a43::kZoom * want.v[0] / want.v[3], wy = 360.0 - 360.0 * a43::kZoom * want.v[1] / want.v[3];
            const double e = fmax(fabs(gx - wx), fabs(gy - wy));
            if (e > worst) worst = e;
            CHECK(e < 0.05);                                            /* float matrix, positions of thousands */
            CHECK(NEAR(got.v[3], want.v[3], fabs(want.v[3]) * 2e-4 + 0.05));   /* the depth the 4:3 camera sees */
            CHECK(NEAR(got.v[2] / got.v[3], want.v[2] / want.v[3], 2e-4));
            /* a text at a hit there (patch 0136): the game draws it 1000 in front of its camera on the same ray. Moved
             * along the ray to the fighters' depth it lands on the hit; taken as it is it lands far away */
            float row[4];
            const double mid[3] = { w.v[0], w.v[1], w.v[2] };
            a43::text_row(r16, p16, mid, row);
            if (clip16.v[3] <= a43::kTextDepth) { CHECK(row[0] == 0.0f && row[1] == 0.0f); continue; }
            CHECK(NEAR(row[0], clip16.v[3], 0.05) && NEAR(row[2], clip16.v[2], 0.05) && row[3] == 0.0f);
            const double k1 = a43::kTextDepth / clip16.v[3];
            V4 text = { { clip16.v[0] * k1, clip16.v[1] * k1, -p16.m[10] * a43::kTextDepth + p16.m[14], a43::kTextDepth } };
            const V4 moved = { { text.v[0] * row[1], text.v[1] * row[1], row[2], row[0] } };
            const V4 put = xform_f(moved, c), raw = xform_f(text, c);
            const double et = fmax(fabs(640.0 + 640.0 * put.v[0] / put.v[3] - wx), fabs(360.0 - 360.0 * put.v[1] / put.v[3] - wy));
            const double er = fmax(fabs(640.0 + 640.0 * raw.v[0] / raw.v[3] - wx), fabs(360.0 - 360.0 * raw.v[1] / raw.v[3] - wy));
            if (et > worst_text) worst_text = et;
            if (er > worst_raw) worst_raw = er;
        }
    }
    printf("worst pixel error of the matrix: %.4f, of a text at a hit %.4f (without the row %.0f)\n", worst, worst_text, worst_raw);
    CHECK(worst_text < 0.1);
    CHECK(worst_raw > 50.0);

    /* both cameras the same: a plain scale */
    {
        const double e[3] = { 100, 1200, 5200 }, at[3] = { 0, 1000, 0 };
        const a43::M4 v = look_at(e, at);
        const int a50v = a43::fov_angle16(50.0f, 1.0f);
        float c[16], s[16];
        CHECK(a43::clip_matrix(v, a43::projection(a50v, 16.0 / 9.0, 100.0, 5000000.0), v, a43::projection(a50v, 4.0 / 3.0, 100.0, 5000000.0), a43::kZoom, c));
        a43::scale_matrix(a43::kScale, s);
        for (int i = 0; i < 16; i++) CHECK(NEAR(c[i], s[i], 2e-4 * (i == 14 ? 400.0 : 1.0)));
        CHECK(s[0] == (float)a43::kScale && s[5] == (float)a43::kScale && s[10] == 1.0f && s[15] == 1.0f && s[1] == 0.0f);
    }
    /* an unusable matrix: the plain scale, and it says so */
    {
        a43::M4 z; memset(&z, 0, sizeof z);
        float c[16], s[16];
        CHECK(!a43::clip_matrix(z, a43::projection(9102, 16.0 / 9.0, 100.0, 5000000.0), a43::identity(), a43::projection(9102, 4.0 / 3.0, 100.0, 5000000.0), a43::kZoom, c));
        a43::scale_matrix(a43::kScale, s);
        CHECK(memcmp(c, s, sizeof c) == 0);
    }

    /* the private camera's memory before a pass */
    {
        const uint8_t priv[12] = { 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3 };
        const uint8_t last[12] = { 9, 9, 9, 9, 8, 8, 8, 8, 7, 7, 7, 7 };
        const uint8_t pre[12]  = { 9, 9, 9, 9, 8, 8, 8, 5, 7, 7, 7, 7 };   /* the fight wrote the second word */
        uint8_t out[12];
        a43::merge_words(priv, last, pre, out, 12);
        CHECK(memcmp(out, priv, 4) == 0);            /* untouched since the game's last pass: the private value */
        CHECK(memcmp(out + 4, pre + 4, 4) == 0);     /* written by something else: the game's value, whole word */
        CHECK(memcmp(out + 8, priv + 8, 4) == 0);
        /* nothing private yet (priv == last == pre): the game's memory */
        a43::merge_words(pre, pre, pre, out, 12);
        CHECK(memcmp(out, pre, 12) == 0);
        /* random: every word is one of the two, by the rule */
        for (int n = 0; n < 2000; n++) {
            uint8_t a[16], b[16], c[16], o[16];
            for (int i = 0; i < 16; i++) { a[i] = (uint8_t)(rnd() * 3); b[i] = (uint8_t)(rnd() * 2); c[i] = (uint8_t)(rnd() * 2); }
            a43::merge_words(a, b, c, o, 16);
            for (int w = 0; w < 16; w += 4) CHECK(memcmp(o + w, memcmp(b + w, c + w, 4) == 0 ? a + w : c + w, 4) == 0);
        }
    }

    /* which frame's private camera a frame continues from */
    {
        using a43::Prev; using a43::predecessor;
        CHECK(predecessor(100, false, 0, false) == Prev::Kept);         /* nothing yet */
        CHECK(predecessor(100, true, 99, false) == Prev::Newest);       /* the frame before */
        CHECK(predecessor(100, true, 99, true) == Prev::Newest);        /* ... in a re-simulation too */
        CHECK(predecessor(100, true, 100, false) == Prev::Newest);      /* a counter that stands still */
        CHECK(predecessor(100, true, 100, true) == Prev::Kept);         /* a 1-frame rollback runs frame 100 again */
        CHECK(predecessor(97, true, 100, true) == Prev::Kept);          /* a rollback to frame 97: from frame 96's */
        CHECK(predecessor(101, true, 99, false) == Prev::Kept);         /* a frame without a camera in between */
        CHECK(predecessor(0x10000, true, 5000, false) == Prev::Kept);   /* the counters were set (a sync point) */
        CHECK(predecessor(0, true, 0xFFFFFFFFu, false) == Prev::Newest);
        /* a model of the keeping: frames run 0..N with rollbacks; the private state of a frame must be a
         * function of the frames before it only (here: a checksum of the frame ids on its path) */
        struct K { bool valid; uint32_t id; uint64_t state; } kept[64];
        memset(kept, 0, sizeof kept);
        bool cur_valid = false; uint32_t cur = 0; uint64_t state = 0;
        auto run = [&](uint32_t f, bool resim) {
            if (predecessor(f, cur_valid, cur, resim) == Prev::Kept) {
                const K& k = kept[(f - 1u) % 64];
                if (k.valid && k.id == f - 1u) { state = k.state; cur_valid = true; } else cur_valid = false;
            }
            if (!cur_valid) state = 0;                                  /* starts again from the game's camera */
            state = state * 1000003u + f + 1;
            cur_valid = true; cur = f;
            kept[f % 64] = { true, f, state };
            return state;
        };
        uint64_t want[400]; uint64_t s = 0;
        for (uint32_t f = 10; f < 400; f++) { s = s * 1000003u + f + 1; want[f] = s; }
        uint32_t f = 10;
        while (f < 400) {
            CHECK(run(f, false) == want[f]);
            f++;
            if (f > 30 && rnd() < 0.3) {                                /* a rollback of 1..9 frames */
                const uint32_t depth = 1 + (uint32_t)(rnd() * 9), from = f - depth;
                for (uint32_t g = from; g < f; g++) CHECK(run(g, true) == want[g]);
            }
        }
    }

    if (g_fail) { printf("FAILED %d of %d checks\n", g_fail, g_checks); return 1; }
    printf("PASS %d checks\n", g_checks);
    return 0;
}
