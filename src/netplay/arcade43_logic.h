/*
 * "Arcade 4:3" picture format, the 3D view (1.2.8; docs/PICTURE_FORMAT.md "Arcade 4:3: the 3D view").
 * The pure part (no runtime calls): tests/c/arcade43_test.cpp checks it. arcade43.cpp has the hooks.
 *
 * The picture: what the game's own 4:3 camera shows, enlarged by 1.084 around the middle, in the middle 4:3 of
 * the 16:9 frame. The game itself stays in 16:9 -- same simulation on every PC -- and a second, private 4:3
 * camera is advanced with the title's own camera code. The renderer (ps3recomp patch 0133) then moves every
 * position of the 3D picture from the 16:9 camera to the private one with one matrix per frame:
 *
 *     clip' = clip * C,   C = P^-1 * (V16^-1 * V43) * P * diag(k, k, 1, 1)          (row vectors)
 *
 * V16 / V43 the two cameras' view matrices, P the frame's 16:9 projection, k = 0.75 * 1.084 = 0.813: the game's
 * 4:3 projection has the same horizontal field of view as its 16:9 one, so on a 16:9 frame its picture is the
 * 16:9 projection with x scaled by 3/4 (the middle 960 of 1280 pixels) and y by (4/3)/(16/9) = 3/4 as well;
 * times the enlargement.
 */
#pragma once
#include <math.h>
#include <cmath>
#include <stdint.h>
#include <string.h>

namespace a43 {

constexpr double kZoom = 1.084;                 /* measured from the reference (build/ref/REFERENCE.md) */
constexpr double kScale = 0.75 * kZoom;         /* 0.813: clip x and y of the 16:9 projection -> the Arcade picture */
constexpr float  kAspect43 = 4.0f / 3.0f;       /* camera +0x1E4 in the game's 4:3 mode */
constexpr float  kMinDist43 = 4200.0f;          /* 0x100537F8 in the game's 4:3 mode (16:9: 5000, big fighters 5400) */

/* PS3_PICTURE=arcade (also "arcade43", "arcade4:3", "arcade_43", "arcade-43"; case ignored) */
inline bool format_is_arcade(const char* v)
{
    if (!v) return false;
    char b[16]; size_t n = 0;
    for (; v[n] && n < sizeof b - 1; n++) b[n] = (char)((v[n] >= 'A' && v[n] <= 'Z') ? v[n] + 32 : v[n]);
    if (v[n]) return false;
    b[n] = 0;
    return !strcmp(b, "arcade") || !strcmp(b, "arcade43") || !strcmp(b, "arcade4:3") || !strcmp(b, "arcade_43") ||
           !strcmp(b, "arcade-43");
}

/* 4x4, row-major, for row vectors: v' = v * M. */
struct M4 { double m[16]; };

inline M4 identity()
{
    M4 r; for (int i = 0; i < 16; i++) r.m[i] = (i % 5 == 0) ? 1.0 : 0.0;
    return r;
}
inline M4 mul(const M4& a, const M4& b)
{
    M4 r;
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++) {
            double s = 0;
            for (int k = 0; k < 4; k++) s += a.m[i * 4 + k] * b.m[k * 4 + j];
            r.m[i * 4 + j] = s;
        }
    return r;
}
/* Gauss-Jordan with partial pivoting; false = singular (or not finite). */
inline bool inverse(const M4& a, M4* out)
{
    double w[4][8];
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++) {
            if (!std::isfinite(a.m[i * 4 + j])) return false;
            w[i][j] = a.m[i * 4 + j]; w[i][j + 4] = (i == j) ? 1.0 : 0.0;
        }
    for (int c = 0; c < 4; c++) {
        int p = c;
        for (int r = c + 1; r < 4; r++) if (fabs(w[r][c]) > fabs(w[p][c])) p = r;
        if (fabs(w[p][c]) < 1e-12) return false;
        if (p != c) for (int j = 0; j < 8; j++) { const double t = w[c][j]; w[c][j] = w[p][j]; w[p][j] = t; }
        const double d = 1.0 / w[c][c];
        for (int j = 0; j < 8; j++) w[c][j] *= d;
        for (int r = 0; r < 4; r++) {
            if (r == c) continue;
            const double f = w[r][c];
            if (f == 0.0) continue;
            for (int j = 0; j < 8; j++) w[r][j] -= f * w[c][j];
        }
    }
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) out->m[i * 4 + j] = w[i][j + 4];
    return true;
}

/* The camera object's view matrix (+0x00: y down, z forward) as the draw side uses it (NU draw context +0x20:
 * the same with the y and z columns negated). `be` = 16 big-endian floats as they sit in guest memory. */
inline M4 view_from_guest(const uint8_t* be)
{
    M4 r;
    for (int i = 0; i < 16; i++) {
        const uint32_t u = ((uint32_t)be[i * 4] << 24) | ((uint32_t)be[i * 4 + 1] << 16) | ((uint32_t)be[i * 4 + 2] << 8) | be[i * 4 + 3];
        float f; memcpy(&f, &u, 4);
        const int c = i & 3;
        r.m[i] = (c == 1 || c == 2) ? -(double)f : (double)f;
    }
    return r;
}

/* The field of view the title draws with, as its 16-bit angle (0x81420): the camera's angle in degrees times
 * the title's factor (0x100537D0: 1.07 in 16:9 and 1.0714 in 4:3, 1.284 / 1.2857 in the round's opening), rounded,
 * never under 100. Single precision like the title's own arithmetic. */
inline int fov_angle16(float fov_deg, float factor)
{
    const float a = fov_deg * factor;
    const float b = (a * 65536.0f) / 360.0f;
    const int r = (int)(b + (a < 0.0f ? -0.5f : 0.5f));
    return r < 100 ? 100 : r;
}

/* The title's projection (0x35D4C8: the 16-bit angle is the horizontal field of view; m00 = 1/tan(fov/2),
 * m11 = aspect/tan, w = -z). */
inline M4 projection(int fov16, double aspect, double zn, double zf)
{
    const double t = tan((double)(fov16 & 0xFFFF) * (3.14159265358979323846 / 65536.0));   /* half the angle */
    M4 r; memset(&r, 0, sizeof r);
    r.m[0] = 1.0 / t;
    r.m[5] = aspect / t;
    r.m[10] = -(zf + zn) / (zf - zn);
    r.m[11] = -1.0;
    r.m[14] = -2.0 * zf * zn / (zf - zn);
    return r;
}

/* Where the 4:3 picture sits in the 16:9 frame: its middle 4:3, enlarged by `zoom` around the middle. */
inline M4 placement(double zoom)
{
    M4 s = identity(); s.m[0] = 0.75 * zoom; s.m[5] = zoom;
    return s;
}

/* The matrix for the renderer (16 floats, row i = out[i*4 .. i*4+3]): a position the 16:9 camera (view v16,
 * projection p16) put into clip space goes to where the 4:3 camera (v43, p43) puts the same point, placed in the
 * frame's middle. With both views equal and the same angle a plain scale. false (and the plain scale in out) when
 * a matrix is not usable. */
inline bool clip_matrix(const M4& v16, const M4& p16, const M4& v43, const M4& p43, double zoom, float* out)
{
    M4 c = identity(); c.m[0] = 0.75 * zoom; c.m[5] = 0.75 * zoom;
    bool ok = false;
    M4 vi, pi;
    if (inverse(v16, &vi) && inverse(p16, &pi)) {
        const M4 r = mul(mul(mul(pi, mul(vi, v43)), p43), placement(zoom));
        ok = true;
        for (int i = 0; i < 16; i++) if (!std::isfinite(r.m[i]) || fabs(r.m[i]) > 1e12) ok = false;
        if (ok) c = r;
    }
    for (int i = 0; i < 16; i++) out[i] = (float)c.m[i];
    return ok;
}
/* The fifth row for the renderer (patch 0136): how deep the fighters stand in the 16:9 camera's picture (w, the
 * distance along the view), that over kTextDepth, and z there. The game puts the texts at a hit (Practice's HIGH / MID /
 * LOW) kTextDepth in front of its camera on the ray through the hit; the renderer moves them along that ray to the
 * fighters' depth before the matrix. All 0: not known (or no private camera: the plain scale does not need it). */
constexpr double kTextDepth = 1000.0;
inline void text_row(const M4& v16, const M4& p16, const double mid[3], float* out)
{
    const double w = -(mid[0] * v16.m[2] + mid[1] * v16.m[6] + mid[2] * v16.m[10] + v16.m[14]);
    const bool ok = std::isfinite(w) && w > kTextDepth && w < 100000.0;
    out[0] = ok ? (float)w : 0.0f;
    out[1] = ok ? (float)(w / kTextDepth) : 0.0f;
    out[2] = ok ? (float)(-p16.m[10] * w + p16.m[14]) : 0.0f;
    out[3] = 0.0f;
}
inline void scale_matrix(double k, float* out)
{
    for (int i = 0; i < 16; i++) out[i] = 0.0f;
    out[0] = out[5] = (float)k; out[10] = out[15] = 1.0f;
}

/* The private camera's memory before its pass, word by word (4 bytes): a word nobody but the camera code has
 * written since the game's own last pass (`pre` == `last_post`) keeps the private camera's value (`priv`);
 * a word something else wrote (the fight setting a new camera, a new scene) takes the game's value. */
inline void merge_words(const uint8_t* priv, const uint8_t* last_post, const uint8_t* pre, uint8_t* out, size_t bytes)
{
    for (size_t i = 0; i + 4 <= bytes; i += 4) {
        const bool same = memcmp(pre + i, last_post + i, 4) == 0;
        memcpy(out + i, same ? priv + i : pre + i, 4);
    }
}

/* Which private state a frame continues from. Frames are named by the game's frame counter at the frame's first
 * camera pass: `f` this frame, `cur` the frame the newest private state belongs to (cur_valid), `resim` = a
 * rollback is re-simulating. 0 = the newest state, 1 = look for frame f - 1 among the kept ones, (not found:
 * start again from the game's camera). */
enum class Prev { Newest, Kept };
inline Prev predecessor(uint32_t f, bool cur_valid, uint32_t cur, bool resim)
{
    if (!cur_valid) return Prev::Kept;
    if (cur + 1u == f) return Prev::Newest;
    if (!resim && cur == f) return Prev::Newest;     /* a frame counter that stands still (a pause) */
    return Prev::Kept;
}

} // namespace a43
