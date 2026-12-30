/*
 * T5DR training overlay (docs/TRAINING.md): input display and frame data,
 * drawn over the finished picture by the runtime's overlay layer (ps3recomp
 * patch 0045, libs/video/rsx_overlay.c).
 *
 * It only READS guest memory -- the fight blocks of the two fighters, once per
 * live frame, at the netplay hooks' frame boundary (t5_hooks.cpp
 * on_frame_start, never in a frame a rollback re-simulates) -- and never
 * writes it, calls into the game or changes its input. Online play is
 * therefore unaffected: the game state is the same with the overlay on or off
 * (checked with rollback and lockstep pairs, docs/TRAINING.md).
 *
 * Environment (the launcher sets the first three and _POS from Settings -> Training):
 *   T5_TRAINING          off (default) | inputs | frames (inputs and frame data)
 *   T5_TRAINING_ALL=1    also outside Practice (every offline fight)
 *   T5_TRAINING_ONLINE=1 also in online matches: this PC's own inputs only, no
 *                        frame data
 *   T5_VS_OVERLAY=1      the input display in offline Versus too (never online, never in
 *                        a replay): inputs only; F2 switches it off and on there
 *   T5_TRAINING_LANG     de | en (default: the Windows display language)
 *   T5_TRAINING_ROWS     input rows per player (4..24, default 14)
 *   T5_TRAINING_POS      top (default) | bottom: where the lists sit on the screen
 *   T5_TRAINING_LOG      file: one line per frame-data result and per new input
 *                        row (tests)
 *   T5_TRAINING_DIAG     file: per-frame move/contact/recovery diagnostics during
 *                        tracked moves (offline only; unset by default)
 *   T5_TRAINING_ADV_COMPARE=1  experimental offline Practice comparison, frames
 *                        mode and a working LOG required (default off). The
 *                        supplied MovePtr conflicts with position X: new
 *                        values remain unavailable until that map is corrected.
 *   T5_TRAINING_STATS=1  every 600 fight frames: the main thread's time in this
 *                        hook (mean / max microseconds)
 *   T5_TRAINING_AB=<n>   cost measurement: in every other block of n fight frames
 *                        the hook does nothing and nothing is drawn; each switch
 *                        is logged with its QPC time (match it with PS3_FRAMELOG)
 *   T5_TRAINING_TRACE    file: the fight block (0x1008E000, 16 KB) and the input
 *                        ring of every live frame (research)
 *   T5_TRAINING_TRACE_RANGES  "addr:len[:every],..." (hex; every in frames): more
 *                        guest ranges for that trace, page by page (research)
 * F2 (while the game window has the focus) cycles off / inputs / inputs and
 * frame data for this session.
 *
 * The buttons are listed under the player's own names when controls.ini has a
 * [names] / [names1] / [names2] section (button_names.h), offline only. The
 * eight buttons that are no attack button (L1..R3, START, SELECT) are read from
 * the game's input ring -- guest memory, read only -- and listed once named.
 */
#define WIN32_LEAN_AND_MEAN
#include "../platform/t5_win.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ppu_recomp.h"     /* ppu_context, vm_base */
#include "rsx_overlay.h"    /* ps3recomp patch 0045 */
#include "training_logic.h"
#include "button_names.h"
#include "advantage_shadow_reader.h"
#include "../platform/t5_addr.h"   /* T5A(): this program's address of a US address (EU Online) */

extern "C" void rsx_live_draw_sync(void);       /* patch 0067: drain a handed-off present before uncovering */
extern "C" int t5_netplay_enabled(void);       /* src/netplay/t5_hooks.cpp */
extern "C" int t5_netplay_local_slot(void);
extern "C" int t5_df_boot_cover(void);         /* host-only presentation state; no guest access */
extern "C" int t5_df_offline_practice(void);   /* persistent game's local Practice, before any online reset */
extern "C" int t5_practice_on(void);                                   /* practice.cpp: the practice tools */
extern "C" int t5_practice_status(char* out, unsigned n, int de);      /* ... their status line ("" = none) */
extern "C" int t5_practice_menu_open(void);                            /* ... the practice menu is open (1.2.1) */
extern "C" void t5_practice_menu_draw(void);                           /* ... drawn into this list, on top */

namespace {

using namespace training;

/* ---- guest memory, read only (NPUB30009 v01.00) -------------------------- */
const t5game::Addr kPhase    = T5K(0x1008F070);   /* fight phase: 17 = the fight runs (round intros included) */
const t5game::Addr kGameType = T5K(0x1008EBAC);   /* battle config +0: 0 arcade, 1 ghost, 2 demo, 4 VS, 9 survival, 10 practice */
const t5game::Addr kFighter[2] = { T5K(0x10090030), T5K(0x10090900) };
constexpr uint32_t kGtPractice = 10, kGtDemo = 2, kGtVersus = 4;
/* the game's input ring (t5_hooks.cpp): u16 P1[16], u16 P2[16] pad masks, then the write index. Read only here. */
const t5game::Addr kRing = T5K(0x104CCDFC), kRingWriteIdx = T5K(0x104CCE3C);

inline uint32_t rd32(uint32_t a) { uint32_t v; memcpy(&v, vm_base + a, 4); return _byteswap_ulong(v); }
inline uint16_t rd16(uint32_t a) { uint16_t v; memcpy(&v, vm_base + a, 2); return _byteswap_ushort(v); }
inline uint8_t  rd8(uint32_t a)  { return vm_base[a]; }

struct FighterDiagnostic { uint32_t move, w20c, w214, w21c, w220; };

Sample read_fighter(uint32_t b, FighterDiagnostic* diagnostic = nullptr)
{
    Sample s;
    const uint32_t w220 = rd32(b + 0x220), w21c = rd32(b + 0x21C);
    s.input    = rd16(b + 0x6D6);
    s.right    = rd8(b + 0x1D2) != 0;
    s.can_act  = (w220 & 0xFF) == 1 && ((w220 & 0x01000000u) || (w21c & 1));
    s.end_window = (w220 & 0xFF) == 1 && (w220 & 0x01000000u);
    const uint32_t w20c = rd32(b + 0x20C), w214 = rd32(b + 0x214);
    s.new_move = (w20c >> 24) & 1;
    s.active   = (w214 & 0x30000u) != 0;
    s.cls      = rd32(b + 0x15C);
    s.hp       = (int16_t)rd16(b + 0x6BC);
    const uint32_t move = rd32(b + 0x168), mv = move >> 16;
    s.down     = (mv & 0xFF00) == 0x8000 && mv >= 0x8004;    /* lying; 0x8002 is crouching */
    s.stand    = mv == 0x8001;
    const uint32_t yu = rd32(b + 0x734);
    memcpy(&s.y, &yu, 4);
    if (!(s.y > 0 && s.y < 100000.0f)) s.y = 0;               /* not a height (NaN, garbage): not used */
    if (diagnostic) *diagnostic = { move, w20c, w214, w21c, w220 };
    return s;
}

/* ---- settings ---------------------------------------------------------------- */
enum Mode { kOff = 0, kInputs = 1, kFrames = 2 };
struct Config {
    int  mode = kOff;
    bool all = false, online = false, de = false;
    bool vs = false;            /* T5_VS_OVERLAY=1: the input display in offline Versus */
    bool replay = false;        /* a replay or a spectated match: no Versus of this PC's players, no overlay button */
    int  rows = 14;
    bool bottom = false;        /* T5_TRAINING_POS=bottom */
    bool stats = false;
    bool adv_compare = false;   /* observation only; never changes overlay results */
    bool adv_offline = false;   /* no netplay, control-directory or replay launch */
    int  ab = 0;                /* T5_TRAINING_AB=<frames>: cost measurement, on and off in turns */
    bool online_game = false;   /* started for online play (T5_NET_MODE / T5_CTL_DIR): online rules all the time */
    bool local_net = false;     /* T5_NET_MODE=local: both players on this PC (tests): offline rules */
    FILE* log = nullptr;
    FILE* diagnostic = nullptr;
    FILE* trace = nullptr;
} g_cfg;
bool g_init = false;

int parse_mode(const char* e)
{
    if (!e || !*e) return kOff;
    if (!_stricmp(e, "frames") || !_stricmp(e, "framedata") || !_stricmp(e, "all") || !strcmp(e, "2")) return kFrames;
    if (!_stricmp(e, "inputs") || !_stricmp(e, "input") || !strcmp(e, "1") || !_stricmp(e, "on")) return kInputs;
    return kOff;
}

void parse_trace_ranges(const char* p);   /* T5_TRAINING_TRACE_RANGES, below */
void load_names();                        /* the players' own button names, below */

void init()
{
    g_init = true;
    g_cfg.mode = parse_mode(getenv("T5_TRAINING"));
    const char* a = getenv("T5_TRAINING_ALL");
    const char* o = getenv("T5_TRAINING_ONLINE");
    g_cfg.all = a && *a == '1';
    { const char* v = getenv("T5_VS_OVERLAY");
      g_cfg.vs = v && (*v == '1' || !_stricmp(v, "on") || !_stricmp(v, "inputs")); }
    g_cfg.online = o && *o == '1';
    const char* l = getenv("T5_TRAINING_LANG");
    if (l && *l) g_cfg.de = !_strnicmp(l, "de", 2);
#if defined(_WIN32)
    else g_cfg.de = PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_GERMAN;
#else
    else { const char* lg = getenv("LANG"); g_cfg.de = lg && !strncmp(lg, "de", 2); }   /* de_DE.UTF-8 */
#endif
    if (const char* r = getenv("T5_TRAINING_ROWS")) {
        const int n = atoi(r);
        if (n >= 4 && n <= 24) g_cfg.rows = n;
    }
    if (const char* ps = getenv("T5_TRAINING_POS")) g_cfg.bottom = !_stricmp(ps, "bottom");
    if (const char* f = getenv("T5_TRAINING_LOG"); f && *f) g_cfg.log = fopen(f, "w");
    { const char* ac = getenv("T5_TRAINING_ADV_COMPARE"); g_cfg.adv_compare = ac && !strcmp(ac, "1"); }
    if (g_cfg.adv_compare && !g_cfg.log)
        fprintf(stderr, "[training] advantage comparison requires a working T5_TRAINING_LOG file\n");
    if (const char* f = getenv("T5_TRAINING_DIAG"); f && *f) {
        g_cfg.diagnostic = fopen(f, "w");
        if (g_cfg.diagnostic) {
            fprintf(g_cfg.diagnostic, "# training diagnostics: offline live frames only; tick is the tracker frame\n"
                    "# timestamps 0 = not recorded; contact flags indexed by attacker; state is after frame\n");
            fflush(g_cfg.diagnostic);
        } else fprintf(stderr, "[training] cannot open T5_TRAINING_DIAG file\n");
    }
    { const char* st = getenv("T5_TRAINING_STATS"); g_cfg.stats = st && *st == '1'; }
    if (const char* ab = getenv("T5_TRAINING_AB")) g_cfg.ab = atoi(ab) > 0 ? atoi(ab) : 0;
    { const char* nm = getenv("T5_NET_MODE"); const char* ctl = getenv("T5_CTL_DIR");
      g_cfg.local_net = nm && !_stricmp(nm, "local");
      g_cfg.online_game = (nm && *nm && !g_cfg.local_net) || (ctl && *ctl);
      const char* replay = getenv("T5_REPLAY_FILE");
      g_cfg.adv_offline = !(nm && *nm) && !(ctl && *ctl) && !(replay && *replay); }
    /* a replay or a spectated match is no Versus of this PC's players */
    { const char* nm = getenv("T5_NET_MODE"); const char* replay = getenv("T5_REPLAY_FILE");
      if ((replay && *replay) || (nm && !_stricmp(nm, "replay"))) { g_cfg.vs = false; g_cfg.replay = true; } }
    if (const char* f = getenv("T5_TRAINING_TRACE"); f && *f && t5game::us_only("training trace (T5_TRAINING_TRACE)")) {
        g_cfg.trace = fopen(f, "wb");
        parse_trace_ranges(getenv("T5_TRAINING_TRACE_RANGES"));
    }
    load_names();
    if (g_cfg.mode != kOff || g_cfg.vs || t5_practice_on()) rsx_overlay_prepare();
    if (g_cfg.vs) fprintf(stderr, "[training] input display in offline Versus (T5_VS_OVERLAY; F2 switches it)\n");
    if (g_cfg.mode != kOff) {
        fprintf(stderr, "[training] overlay: %s, %s%s %s of the screen (F2 switches it)\n",
                g_cfg.mode == kFrames ? "inputs and frame data" : "inputs",
                g_cfg.all ? "every offline fight" : "Practice",
                g_cfg.online ? ", online: own inputs," : ",", g_cfg.bottom ? "bottom" : "top");
    }
}

/* ---- the players' own button names (button_names.h) ---------------------------- */
ButtonNames g_names;
uint16_t g_toggle = kOverlayToggleDefault;   /* the pad's overlay button ([overlay] toggle; pad mask, 0 = none) */

/* The controls.ini the runtime reads (pad_host_win32.c load_config): PS3_CONTROLS, else controls.ini next
 * to the exe, else in the working directory. Read once, like the runtime does. */
bool read_controls_ini(char* buf, size_t cap, size_t* len)
{
    auto slurp = [&](const char* path) {
        FILE* f = fopen(path, "rb");
        if (!f) return false;
        *len = fread(buf, 1, cap, f);
        fclose(f);
        return true;
    };
    *len = 0;
    const char* env = getenv("PS3_CONTROLS");
    if (env && *env) return slurp(env);
#if defined(_WIN32)
    char exe[MAX_PATH * 2];
    const DWORD n = GetModuleFileNameA(nullptr, exe, (DWORD)sizeof exe);
    if (n && n + 16 < sizeof exe) {
        if (char* slash = strrchr(exe, '\\')) {
            strcpy(slash + 1, "controls.ini");
            if (slurp(exe)) return true;
        }
    }
#endif
    return slurp("controls.ini");
}

void load_names()
{
    static char text[64 * 1024];
    size_t len = 0;
    if (!read_controls_ini(text, sizeof text, &len)) return;
    parse_button_names(text, len, g_names);
    bool ok = true;
    g_toggle = parse_overlay_toggle(text, len, &ok);
    if (!ok) fprintf(stderr, "[training] controls.ini [overlay] toggle: unknown button name, no pad button switches the overlay\n");
    else if (g_toggle != kOverlayToggleDefault)
        fprintf(stderr, "[training] overlay button (controls.ini [overlay] toggle): pad mask 0x%04X%s\n", g_toggle, g_toggle ? "" : " (off)");
    for (int p = 0; p < 2; p++) {
        if (!g_names.any_custom(p)) continue;
        char line[kBtnCount * (kNameBytes + 8)];
        size_t k = 0;
        for (int b = 0; b < kBtnCount; b++)
            if (g_names.custom[p][b])
                k += (size_t)snprintf(line + k, sizeof line - k, " %s=%s", button_default_name(b), g_names.name[p][b]);
        fprintf(stderr, "[training] player %d's button names (controls.ini):%s\n", p + 1, line);
        if (g_cfg.log) { fprintf(g_cfg.log, "0 names P%d%s\n", p + 1, line); fflush(g_cfg.log); }
    }
}

/* ---- state ------------------------------------------------------------------- */
History<24> g_hist[2];
Tracker g_track;
Result g_results[3];
int g_nresults = 0;
uint64_t g_live = 0;            /* live frames in the current fight */
bool g_shown = false;           /* a list is published */
bool g_boot_cover_shown = false; /* the plain online loading screen owns the overlay list */
bool g_in_fight = false;
int g_f2_mode = -1;             /* F2's choice for this session (-1: the setting) */
int g_f2_vs = -1;               /* F2's choice in Versus on its own setting (-1: on) */
bool g_named = false;           /* this frame's lists use the players' own names (offline) */
bool g_f2_down = false;
bool g_pad_down = false;        /* the pad's overlay button was held in the last fight frame */

/* This path can only observe the existing live-frame hook. It has no guest
 * stores, game calls, input changes, overlay publication or network activity. */
shadow::Tracker g_adv_compare;
shadow::Sample g_adv_sample[2];
shadow::ReadDetails g_adv_details[2];
bool g_adv_active = false;
uint64_t g_adv_since = 0;
uint64_t g_old_tick = 1;       /* same domain as Tracker::t_: zero is unknown */
constexpr size_t kOldPollHistory = 1024;
struct OldPoll { uint64_t tick = 0, live = 0; bool known = false; };
OldPoll g_old_poll[kOldPollHistory];

/* Check every region of a complete span before copying any guest bytes. This
 * validates host readability, not the meaning or ownership of guest pointers. */
bool shadow_read_memory(void*, uint32_t guest, void* out, size_t bytes)
{
    if (!out || !bytes || guest < 0x10000u ||
        (uint64_t)guest + bytes > 0x100000000ull) return false;
    const uintptr_t base = (uintptr_t)vm_base;
    if (base > UINTPTR_MAX - guest) return false;
    const uintptr_t start = base + guest;
    if (bytes > UINTPTR_MAX - start) return false;
    const uintptr_t end = start + bytes;
    for (uintptr_t p = start; p < end;) {
        MEMORY_BASIC_INFORMATION mi = {};
        if (!VirtualQuery((const void*)p, &mi, sizeof mi) || mi.State != MEM_COMMIT ||
            (mi.Protect & (PAGE_GUARD | PAGE_NOACCESS))) return false;
        const DWORD protection = mi.Protect & 0xFF;
        if (protection != PAGE_READONLY && protection != PAGE_READWRITE &&
            protection != PAGE_WRITECOPY && protection != PAGE_EXECUTE_READ &&
            protection != PAGE_EXECUTE_READWRITE && protection != PAGE_EXECUTE_WRITECOPY) return false;
        const uintptr_t region = (uintptr_t)mi.BaseAddress;
        if (mi.RegionSize > UINTPTR_MAX - region) return false;
        const uintptr_t next = region + mi.RegionSize;
        if (next <= p) return false;
        p = next < end ? next : end;
    }
    memcpy(out, (const void*)start, bytes);
    return true;
}

bool shadow_allowed(int mode, uint32_t phase, uint32_t gt, bool netplay)
{
    return g_cfg.adv_compare && g_cfg.log && mode == kFrames && phase == 17 &&
           gt == kGtPractice && g_cfg.adv_offline && !netplay && !g_cfg.online_game && !g_cfg.local_net;
}

void shadow_reset(const char* why)
{
    if (!g_adv_active) return;
    if (g_cfg.log) {
        fprintf(g_cfg.log, "%llu adv_compare reset reason=%s\n", (unsigned long long)g_live, why);
        fflush(g_cfg.log);
    }
    g_adv_compare.reset();
    g_adv_active = false;
}

void shadow_frame()
{
    const shadow::MemoryAccess memory = { nullptr, shadow_read_memory, nullptr };
    for (unsigned p = 0; p < 2; ++p)
        shadow::read_sample(memory, kFighter[p], p, g_adv_sample[p], &g_adv_details[p]);
    if (!g_adv_active) {
        g_adv_since = g_live;
        /* The scalar claims are diagnostic only. In particular raw_move_word
         * is position-X bits in this build and is NEVER followed as a pointer. */
        for (int p = 0; p < 2; ++p) {
            const shadow::Sample& s = g_adv_sample[p];
            const shadow::ReadDetails& d = g_adv_details[p];
            fprintf(g_cfg.log, "%llu adv_compare mapping P%d status=%s raw_move_word=%08X anim=%u length=%u hitbox=%u char=%u indirect=%08X\n",
                    (unsigned long long)g_live, p + 1, d.status, d.raw_move_word,
                    s.anim_frame, (unsigned)s.anim_length, s.hitbox_active ? 1u : 0u,
                    (unsigned)s.char_id, d.move_base_indirect);
        }
        fflush(g_cfg.log);
    }
    g_adv_active = true;
    const int count = g_adv_compare.frame(g_adv_sample, g_live);
    for (int i = 0; i < count; ++i) {
        const shadow::Result& r = g_adv_compare.result(i);
        /* INFERRED pairing policy: claimed-hitbox edges and the established
         * active window are distinct claims. Never pair by most recent result. */
        fprintf(g_cfg.log, "%llu adv_compare shadow P%d id=%llu edge_poll=%llu end_poll=%llu move=%08X char=%u name=%s new=%s value=%+d flags=%u status=%s old=unmatched\n",
                (unsigned long long)g_live, r.attacker + 1, (unsigned long long)r.id,
                (unsigned long long)r.start_poll, (unsigned long long)r.end_poll,
                r.move_ptr, (unsigned)r.char_id, r.name, r.available ? "candidate" : "unavailable",
                r.advantage, r.flags, r.status);
        fflush(g_cfg.log);
    }
}

void shadow_log_old(const Result& r)
{
    if (!g_adv_active) return;
    const OldPoll& anchor = g_old_poll[r.active_frame % kOldPollHistory];
    const bool known = r.active_frame != 0 && anchor.known && anchor.tick == r.active_frame &&
                       anchor.live >= g_adv_since;
    const char* old_status = r.no_adv ? "no-advantage" : r.kind == Kind::Whiff ? "whiff" :
                             r.kind == Kind::Down ? "down" : "available";
    const shadow::Sample& s = g_adv_sample[r.attacker];
    const shadow::ReadDetails& d = g_adv_details[r.attacker];
    fprintf(g_cfg.log, "%llu adv_compare move P%d active_poll=%llu anchor=%s old=%+d old_status=%s new=unavailable new_status=%s sample_poll=%llu raw_move_word=%08X anim=%u length=%u hitbox=%u char=%u\n",
            (unsigned long long)g_live, r.attacker + 1,
            (unsigned long long)(known ? anchor.live : 0), known ? "old-active-window" : "unknown",
            r.adv, old_status, d.status, (unsigned long long)g_live, d.raw_move_word, s.anim_frame,
            (unsigned)s.anim_length, s.hitbox_active ? 1u : 0u, (unsigned)s.char_id);
    fflush(g_cfg.log);
}

#if defined(_WIN32)
bool window_focused()
{
    HWND fg = GetForegroundWindow();
    DWORD pid = 0;
    if (fg) GetWindowThreadProcessId(fg, &pid);
    return pid == GetCurrentProcessId();
}

/* F2, or the pad's overlay button (pad: its press this frame; offline fights only, hotkeys() below) */
void poll_hotkey(bool versus_own, bool pad)
{
    const bool down = (GetAsyncKeyState(VK_F2) & 0x8000) != 0 && window_focused();
    const bool pressed = (down && !g_f2_down) || pad;
    const char* by = pad ? "overlay button" : "F2";
    if (pressed && versus_own) {
        g_f2_vs = versus_switch_pressed(g_cfg.vs, g_f2_vs);
        if (g_f2_vs) rsx_overlay_prepare();
        fprintf(stderr, "[training] %s: input display in Versus %s\n", by, g_f2_vs ? "on" : "off");
    } else if (pressed) {
        const int cur = g_f2_mode >= 0 ? g_f2_mode : g_cfg.mode;
        g_f2_mode = (cur + 1) % 3;
        if (g_f2_mode != kOff) rsx_overlay_prepare();
        fprintf(stderr, "[training] %s: %s\n", by, g_f2_mode == kOff ? "off" : g_f2_mode == kInputs ? "inputs" : "inputs and frame data");
    }
    g_f2_down = down;
}
#else
/* F2 needs the key state of the game's window: the Metal backend's keyboard is the
 * runtime's, so on a Mac the overlay follows T5_TRAINING alone. */
void poll_hotkey(bool, bool) {}
#endif

/* ---- drawing ----------------------------------------------------------------- */
constexpr float kPx = 2.0f;                 /* font pixel: 12 x 16 canvas units per character */
constexpr float kRowH = 18.0f;
constexpr uint32_t kWhite = RSX_OVL_RGBA(240, 240, 240, 255), kGrey = RSX_OVL_RGBA(150, 150, 150, 255),
                   kYellow = RSX_OVL_RGBA(255, 214, 72, 255), kGreen = RSX_OVL_RGBA(96, 232, 96, 255),
                   kRed = RSX_OVL_RGBA(255, 96, 96, 255), kPanel = RSX_OVL_RGBA(0, 0, 0, 150);

/* the buttons of a row as drawn: under the player's own names offline, else 1 2 3 4 */
constexpr size_t kRowText = kBtnCount * (kNameBytes + 1);
void row_text(int p, uint16_t buttons, char* out, size_t n)
{
    if (g_named) buttons_named(buttons, g_names, p, out, n);
    else buttons_text((uint16_t)(buttons & 15u), out, n);
}

/* right: x is the panel's right edge (P2), else its left edge */
void draw_history(int p, float x, float y, bool right)
{
    const History<24>& h = g_hist[p];
    const int rows = h.count < g_cfg.rows ? h.count : g_cfg.rows;
    float widest = 0;               /* the widest row's text, counted from the direction's column */
    if (g_named)
        for (int i = 0; i < rows; i++) {
            char btn[kRowText];
            row_text(p, h.rows[i].n.buttons, btn, sizeof btn);
            const float tw = rsx_overlay_text_width(btn, kPx) - (h.rows[i].n.dir == 5 ? 18.0f : 0.0f);
            if (tw > widest) widest = tw;
        }
    const float w = history_width(widest);
    if (right) x -= w;
    const uint32_t accent = p == 0 ? RSX_OVL_RGBA(230, 60, 60, 255) : RSX_OVL_RGBA(70, 130, 255, 255);
    rsx_overlay_rect(x, y - 4, w, kRowH * (float)g_cfg.rows + 8, kPanel);
    rsx_overlay_rect(p == 0 ? x : x + w - 3, y - 4, 3, kRowH * (float)g_cfg.rows + 8, accent);
    for (int i = 0; i < rows; i++) {
        const HistoryRow& r = h.rows[i];
        const float ry = y + kRowH * (float)i;
        char num[8], btn[kRowText], dir[2] = { (char)r.n.dir, 0 };
        if (r.frames > 999) snprintf(num, sizeof num, "999");
        else snprintf(num, sizeof num, "%u", r.frames);
        row_text(p, r.n.buttons, btn, sizeof btn);
        const uint32_t a = i == 0 ? 255u : (uint32_t)(255 - i * 8);
        const uint32_t fade = 0xFFFFFF00u;
        rsx_overlay_text(x + 48, ry, kPx, (kGrey & fade) | a, RSX_OVL_RIGHT | RSX_OVL_SHADOW, num);
        if (r.n.dir != 5 || !r.n.buttons)
            rsx_overlay_text(x + 60, ry, kPx, ((r.n.dir == 5 ? kGrey : kYellow) & fade) | a, RSX_OVL_SHADOW, dir);
        if (r.n.buttons)
            rsx_overlay_text(x + (r.n.dir == 5 ? 60 : 78), ry, kPx, (kWhite & fade) | a, RSX_OVL_SHADOW, btn);
    }
}

uint32_t tone_rgba(Tone t)
{
    switch (t) {
    case Tone::Grey: return kGrey;
    case Tone::Green: return kGreen;
    case Tone::Red: return kRed;
    case Tone::Yellow: return kYellow;
    default: return kWhite;
    }
}

/* the frame-data panel: y_top of its first line; at the bottom it grows upward from y_bottom */
void draw_results(float cx, float y)
{
    if (!g_nresults) return;
    const float w = 460.0f;
    rsx_overlay_rect(cx - w / 2, y - 4, w, kRowH * (float)g_nresults + 8, kPanel);
    for (int i = 0; i < g_nresults; i++) {
        char lead[64], tail[16];
        Tone tone;
        format_result(g_results[i], g_cfg.de, lead, sizeof lead, tail, sizeof tail, &tone);
        const uint32_t a = i == 0 ? 255u : 150u;
        const float lw = rsx_overlay_text_width(lead, kPx), tw = rsx_overlay_text_width(tail, kPx);
        const float x0 = cx - (lw + (tail[0] ? 12.0f + tw : 0.0f)) / 2;
        const float ry = y + kRowH * (float)i;
        rsx_overlay_text(x0, ry, kPx, (kWhite & 0xFFFFFF00u) | a, RSX_OVL_SHADOW, lead);
        if (tail[0]) rsx_overlay_text(x0 + lw + 12.0f, ry, kPx, (tone_rgba(tone) & 0xFFFFFF00u) | a, RSX_OVL_SHADOW, tail);
    }
}

void draw_status(const char* st, float y)
{
    const float w = rsx_overlay_text_width(st, kPx) + 24.0f;
    rsx_overlay_rect(640.0f - w / 2, y - 4, w, kRowH + 8, kPanel);
    rsx_overlay_text(640.0f, y, kPx, kYellow, RSX_OVL_CENTER | RSX_OVL_SHADOW, st);
}

/* mode kOff: only the practice status line */
void publish(int mode, bool show_p1, bool show_p2, bool frames, const char* status = "")
{
    if (!g_shown && g_cfg.log) {
        fprintf(g_cfg.log, "%llu show game type %u%s%s%s%s\n", (unsigned long long)g_live, rd32(kGameType),
                show_p1 ? " P1" : "", show_p2 ? " P2" : "", frames && mode == kFrames ? " frames" : "",
                g_cfg.bottom ? " bottom" : "");
        fflush(g_cfg.log);
    }
    const Layout lay = overlay_layout(g_cfg.bottom, g_cfg.rows, g_nresults, kRowH);
    rsx_overlay_begin();
    if (mode != kOff) {
        if (show_p1) draw_history(0, 16.0f, lay.hist_y, false);
        if (show_p2) draw_history(1, 1280.0f - 16.0f, lay.hist_y, true);
        if (frames && mode == kFrames) draw_results(640.0f, lay.results_y);
    }
    if (status[0]) draw_status(status, lay.status_y);
    t5_practice_menu_draw();     /* offline Practice: the practice menu while it is open (host state only) */
    rsx_overlay_end();
    g_shown = true;
}

void hide()
{
    if (g_shown) {
        rsx_overlay_clear();
        if (g_cfg.log) { fprintf(g_cfg.log, "%llu hide phase %u\n", (unsigned long long)g_live, rd32(kPhase)); fflush(g_cfg.log); }
    }
    g_shown = false;
}

void log_result(const Result& r)
{
    if (!g_cfg.log) return;
    static const char* kinds[] = { "block", "hit", "counter", "whiff", "down" };
    char lead[64], tail[16];
    Tone tone;
    format_result(r, g_cfg.de, lead, sizeof lead, tail, sizeof tail, &tone);
    fprintf(g_cfg.log, "%llu result P%d startup %d %s adv %+d total %d active %d-%d%s%s | %s %s\n",
            (unsigned long long)g_live, r.attacker + 1, r.startup, kinds[(int)r.kind], r.adv, r.total, r.startup,
            r.active_end, r.no_adv ? " noadv" : "", r.counter ? " counter" : "", lead, tail);
    fflush(g_cfg.log);
}

void log_diagnostic(const Sample s[2], const FighterDiagnostic raw[2], const Diagnostic& d, int n)
{
    if (!d.tracked) return;
    FILE* f = g_cfg.diagnostic;
    fprintf(f, "%llu tick %llu frame P1.move=%08X P2.move=%08X\n",
            (unsigned long long)g_live, (unsigned long long)d.frame, raw[0].move, raw[1].move);
    for (int p = 0; p < 2; p++) {
        fprintf(f, "  P%d cls=%08X hp=%d input=%04X new=%d active=%d can_act=%d end_window=%d acts=%d"
                " down=%d y=%.1f 20c=%08X 214=%08X 21c=%08X 220=%08X"
                " live=%d start=%llu window=%llu-%llu\n",
                p + 1, s[p].cls, s[p].hp, (unsigned)s[p].input, s[p].new_move, s[p].active,
                s[p].can_act, s[p].end_window, acts(s[p]), s[p].down, s[p].y,
                raw[p].w20c, raw[p].w214, raw[p].w21c, raw[p].w220, d.live[p],
                (unsigned long long)d.move[p], (unsigned long long)d.win_start[p], (unsigned long long)d.win_end[p]);
        if (d.reaction[p] || d.damage[p])
            fprintf(f, "  contact P%d->P%d reaction=%d damage=%d\n",
                    p + 1, 2 - p, d.reaction[p], d.damage[p]);
    }
    fprintf(f, "  exchange open=%d settled=%d attacker=P%d contact=%llu att_act=%llu def_act=%llu def_flag=%llu\n",
            d.open, d.settled, d.attacker + 1, (unsigned long long)d.contact,
            (unsigned long long)d.att_act, (unsigned long long)d.def_act, (unsigned long long)d.def_flag);
    static const char* kinds[] = { "block", "hit", "counter", "whiff", "down" };
    for (int i = 0; i < n; i++) {
        const Result& r = g_track.result(i);
        const bool advantage = !r.no_adv && (r.kind == Kind::Block || r.kind == Kind::Hit || r.kind == Kind::Counter);
        fprintf(f, "  result P%d kind=%s startup=%d active_end=%d adv=%+d adv_valid=%d noadv=%d total=%d\n",
                r.attacker + 1, kinds[(int)r.kind], r.startup, r.active_end, r.adv, advantage, r.no_adv, r.total);
    }
    fflush(f);
}

/* T5_TRAINING_TRACE_RANGES="addr:len[:every],..." (hex addresses and lengths,
 * every in frames, default 1): more guest ranges for the research trace, each
 * appended to the frames it is due in (n % every == 0), in the order given */
struct TraceRange { uint32_t base, len, every; };
TraceRange g_trace_extra[8];
int g_trace_nextra = 0;

void parse_trace_ranges(const char* p)
{
    while (p && *p && g_trace_nextra < 8) {
        char* e;
        const uint32_t a = (uint32_t)strtoul(p, &e, 16);
        if (e == p || *e != ':') break;
        p = e + 1;
        const uint32_t l = (uint32_t)strtoul(p, &e, 16);
        if (e == p) break;
        p = e;
        uint32_t every = 1;
        if (*p == ':') { every = (uint32_t)strtoul(p + 1, &e, 10); p = e; if (!every) every = 1; }
        if (a >= 0x10000u && l && l <= 0x01000000u && (uint64_t)a + l <= 0xF0000000ull) g_trace_extra[g_trace_nextra++] = { a, l, every };
        while (*p == ',' || *p == ' ') p++;
    }
}

/* a range page by page: pages the game has not committed (yet) go in as zeros */
void trace_range(uint32_t base, uint32_t len)
{
    static const uint8_t zero[4096] = {};
    for (uint32_t off = 0; off < len;) {
        const uint32_t a = base + off, n = (len - off) < (4096 - (a & 4095)) ? (len - off) : (4096 - (a & 4095));
        MEMORY_BASIC_INFORMATION mi;
        const bool ok = VirtualQuery(vm_base + a, &mi, sizeof mi) && mi.State == MEM_COMMIT &&
                        !(mi.Protect & (PAGE_NOACCESS | PAGE_GUARD));
        fwrite(ok ? (const void*)(vm_base + a) : (const void*)zero, 1, n, g_cfg.trace);
        off += n;
    }
}

void trace_frame()
{
    static uint32_t n = 0;
    const uint32_t k = n;
    struct { uint32_t magic, n; } h = { 0x54524331u, n++ };
    fwrite(&h, sizeof h, 1, g_cfg.trace);
    /* (a developer tool of the US program: us_only above) */
    fwrite(vm_base + T5_US(0x1008E000u), 1, 0x4000, g_cfg.trace);
    fwrite(vm_base + T5_US(0x104CCDF0u), 1, 0x60, g_cfg.trace);
    fwrite(vm_base + T5_US(0x10099F00u), 1, 0x200, g_cfg.trace);
    fwrite(vm_base + T5_US(0x106D4D88u), 1, 8, g_cfg.trace);
    for (int i = 0; i < g_trace_nextra; i++) {
        const TraceRange& r = g_trace_extra[i];
        if (k % r.every == 0) trace_range(r.base, r.len);
    }
    fflush(g_cfg.trace);
}

} // namespace

/* rb_test owns the offline scripted frame boundary, bypassing the usual
 * training callback. Expose its read-only RAM trace without overlay tracking,
 * practice helpers, input handling or guest writes. The record layout stays
 * identical to the normal live-frame trace. */
extern "C" void t5_training_trace_frame(void)
{
    const char* path = getenv("T5_TRAINING_TRACE");
    if (!path || !*path) return;
    if (!g_init) init();
    if (g_cfg.trace) trace_frame();
}

/* The direct-fight driver calls this during its boot initialisation, before
 * the first picture can be presented, and whenever its readiness changes.
 * Keep this independent of training init and guest memory: the very first
 * loading screen must work with the training overlay switched off. The
 * runtime keeps the published list until replaced, including slow loads and
 * a network barrier that holds the main thread. Only the main thread is a
 * producer, just as for the training lists below. */
extern "C" void t5_boot_cover_publish(void)
{
    if (t5_df_boot_cover()) {
        if (!g_boot_cover_shown) {
            rsx_overlay_prepare();
            rsx_overlay_begin();
            rsx_overlay_rect(0.0f, 0.0f, RSX_OVERLAY_CANVAS_W, RSX_OVERLAY_CANVAS_H,
                             RSX_OVL_RGBA(0, 0, 0, 255));
            rsx_overlay_text(640.0f, 352.0f, 2.0f, RSX_OVL_RGBA(240, 240, 240, 255),
                             RSX_OVL_CENTER, "Connecting...");
            rsx_overlay_end();
            g_boot_cover_shown = true;
            g_shown = false;
            /* Covered selects still separate matches. Do not carry the old
             * training history into an automatic next match (no visible Pick).
             * At cold boot the driver calls us during static registration:
             * leave the other translation unit's dynamic objects untouched. */
            if (g_in_fight) {
                shadow_reset("boot-cover");
                g_track.reset();
                g_old_tick = 1;
                if (g_cfg.adv_compare) memset(g_old_poll, 0, sizeof g_old_poll);
                g_hist[0].clear(); g_hist[1].clear();
                g_nresults = 0;
                g_in_fight = false;
            }
        }
    } else if (g_boot_cover_shown) {
        /* The driver has seen one complete ready frame. Drain the single
         * handed-off present with the cover still published: it may belong
         * to the last hidden frame (patch 0067's asynchronous presentation). */
        rsx_live_draw_sync();
        rsx_overlay_clear();
        g_boot_cover_shown = false;
    }
}

/* One live frame boundary on the main thread (t5_hooks.cpp on_frame_start, not
 * called in re-simulated frames): the frame that just ran is complete. */
static bool frame_body();
struct Where { uint32_t phase, gt; bool netplay, online, versus_own; };
static Where hotkeys();

extern "C" void t5_training_frame(ppu_context* ctx)
{
    (void)ctx;
    t5_boot_cover_publish();
    if (g_boot_cover_shown) return;   /* cover also works with T5_TRAINING=off */
    if (!g_init) init();
    if (g_cfg.trace) trace_frame();
    if (g_cfg.mode == kOff && g_f2_mode < 0 && g_f2_vs < 0 && !g_cfg.vs && !g_cfg.trace && !g_cfg.diagnostic && !t5_practice_on()) {
        /* every display is off: only the switches are watched, until one of them turns a display on */
        hotkeys();
        if (g_f2_mode < 0 && g_f2_vs < 0) return;
    }
    /* T5_TRAINING_STATS: wall time and this thread's own CPU time (cycles, so a
     * busy PC preempting the thread does not count) */
    LARGE_INTEGER t0, t1;
    uint64_t c0 = 0, c1 = 0;
    if (g_cfg.stats) { QueryPerformanceCounter(&t0); c0 = t5p_thread_cycles(); }
    const bool in_fight = frame_body();
    if (g_cfg.stats && in_fight) {
        static LARGE_INTEGER fq;
        static double sum = 0, mx = 0, csum = 0, cmx = 0, cyc_per_us = 0;
        static unsigned n = 0;
        c1 = t5p_thread_cycles();
        QueryPerformanceCounter(&t1);
        if (!fq.QuadPart) {
            QueryPerformanceFrequency(&fq);
            LARGE_INTEGER a, b;   /* the cycle counter's rate, once */
            QueryPerformanceCounter(&a);
            const unsigned long long r0 = t5p_cycles();
            do QueryPerformanceCounter(&b); while (b.QuadPart - a.QuadPart < fq.QuadPart / 50);
            cyc_per_us = (double)(t5p_cycles() - r0) / (1e6 * (double)(b.QuadPart - a.QuadPart) / (double)fq.QuadPart);
        }
        const double us = 1e6 * (double)(t1.QuadPart - t0.QuadPart) / (double)fq.QuadPart;
        const double cus = cyc_per_us > 0 ? (double)(c1 - c0) / cyc_per_us : 0;
        sum += us; if (us > mx) mx = us;
        csum += cus; if (cus > cmx) cmx = cus;
        if (++n == 600) {
            fprintf(stderr, "[training] 600 fight frames: hook CPU %.1f us mean, %.1f us max (wall %.1f / %.1f us)\n",
                    csum / 600.0, cmx, sum / 600.0, mx);
            n = 0; sum = 0; mx = 0; csum = 0; cmx = 0;
        }
    }
}

/* Where the frame is, and the overlay's switches: F2 and the pad's overlay button. Runs every live frame,
 * also while every display is off (t5_training_frame), so that a switch can turn one on. */
static Where hotkeys()
{
    Where w;
    w.phase = rd32(kPhase); w.gt = rd32(kGameType);
    /* Preserve the existing query's short circuit: np::enabled() can initialise
     * the netplay subsystem. Shadow-eligible launches always take this query;
     * launches which skip it are independently excluded by shadow_allowed. */
    w.netplay = !g_cfg.local_net && !g_cfg.online_game && t5_netplay_enabled() != 0;
    w.online = !g_cfg.local_net && !t5_df_offline_practice() && (g_cfg.online_game || w.netplay);
    /* Versus on its own switch (it starts as T5_VS_OVERLAY says), offline only: F2 switches that one there.
     * An online match, a replay and a spectated match are never "Versus on this PC". */
    w.versus_own = !w.online && !g_cfg.replay && w.phase == 17 &&
                   versus_own_display(w.gt == kGtVersus, g_cfg.vs, g_cfg.all, g_cfg.mode);
    /* the pad's overlay button: the newest pad masks of the game's input ring (read only), in an offline
     * fight only -- online the ring also holds the other player's buttons */
    bool held = false;
    if (g_toggle && !w.online && !g_cfg.replay && w.phase == 17 && w.gt != kGtDemo) {
        const uint32_t slot = ((rd32(kRingWriteIdx) - 1u) & 15u) * 2u;
        held = overlay_toggle_held(g_toggle, rd16(kRing + slot), rd16(kRing + 0x20 + slot));
    }
    poll_hotkey(w.versus_own, held && !g_pad_down);
    g_pad_down = held;
    return w;
}

/* true in a fight */
static bool frame_body()
{
    const Where w = hotkeys();
    const uint32_t phase = w.phase, gt = w.gt;
    const bool netplay = w.netplay, online = w.online, versus_own = w.versus_own;
    const int mode = g_f2_mode >= 0 ? g_f2_mode : g_cfg.mode;
    const bool fight = phase == 17 && gt != kGtDemo;
    if (!fight) {
        shadow_reset("outside-fight");
        if (g_in_fight) {
            g_track.reset();
            g_old_tick = 1;
            if (g_cfg.adv_compare) memset(g_old_poll, 0, sizeof g_old_poll);
            g_hist[0].clear(); g_hist[1].clear();
            g_nresults = 0;
            g_in_fight = false;
        }
        hide();
        return false;
    }
    if (!g_in_fight) { g_in_fight = true; g_live = 0; }
    g_live++;
    if (g_cfg.ab) {
        /* cost measurement (docs/TRAINING.md "Cost"): the whole hook and the drawing are off in every
         * other block of ab fight frames; the switches go to stderr with the QPC time, to be matched
         * with the frame log (PS3_FRAMELOG) */
        const bool off = ((g_live - 1) / (uint64_t)g_cfg.ab) & 1;
        if ((g_live - 1) % (uint64_t)g_cfg.ab == 0) {
            LARGE_INTEGER q;
            QueryPerformanceCounter(&q);
            fprintf(stderr, "[training] ab %s qpc %lld\n", off ? "off" : "on", (long long)q.QuadPart);
        }
        if (off) { shadow_reset("ab-gap"); hide(); return true; }
    }

    if (shadow_allowed(mode, phase, gt, netplay)) shadow_frame();
    else shadow_reset("disabled-or-ineligible");

    const bool diagnose = g_cfg.diagnostic && !online;
    FighterDiagnostic raw[2];
    Sample s[2] = { read_fighter(kFighter[0], diagnose ? &raw[0] : nullptr),
                    read_fighter(kFighter[1], diagnose ? &raw[1] : nullptr) };
    /* the history and the tracker always run in a fight, so F2 shows a full list;
     * online only this PC's own player is followed at all */
    const int me = online ? t5_netplay_local_slot() : -1;
    /* the players' own button names: offline only (online the list stays 1 2 3 4, as before) */
    g_named = !online && (g_names.any_custom(0) || g_names.any_custom(1));
    /* the pad masks of the frame that just ran, from the game's input ring (read only): the buttons
     * that are no attack button, for the players who named them */
    uint16_t pad[2] = { 0, 0 };
    if (g_named && (g_names.extras(0) | g_names.extras(1))) {
        const uint32_t slot = ((rd32(kRingWriteIdx) - 1u) & 15u) * 2u;
        pad[0] = rd16(kRing + slot);
        pad[1] = rd16(kRing + 0x20 + slot);
    }
    for (int p = 0; p < 2; p++) {
        if (online && p != me) continue;
        Notation n = notation(s[p].input, s[p].right);
        if (g_named) n.buttons = (uint16_t)(n.buttons | (pad_extras(pad[p]) & g_names.extras(p)));
        g_hist[p].push(n);
        if (g_cfg.log && g_hist[p].rows[0].frames == 1) {   /* a new row */
            char b[12];
            buttons_text(n.buttons, b, sizeof b);
            fprintf(g_cfg.log, "%llu input P%d %d%s%s\n", (unsigned long long)g_live, p + 1, n.dir, b[0] ? "+" : "", b);
            if (g_named && n.buttons) {                     /* ... and as it is drawn */
                char t[kRowText];
                row_text(p, n.buttons, t, sizeof t);
                fprintf(g_cfg.log, "%llu drawn P%d %d %s\n", (unsigned long long)g_live, p + 1, n.dir, t);
            }
        }
    }
    if (!online) {
        if (g_adv_active) {
            OldPoll& poll = g_old_poll[g_old_tick % kOldPollHistory];
            poll.tick = g_old_tick; poll.live = g_live; poll.known = true;
        }
        ++g_old_tick;
        int n;
        if (diagnose) {
            Diagnostic diagnostic;
            n = g_track.frame(s, &diagnostic);
            log_diagnostic(s, raw, diagnostic, n);
        } else n = g_track.frame(s);
        for (int i = 0; i < n; i++) {        /* oldest first: the newest ends on top */
            const Result& r = g_track.result(i);
            memmove(&g_results[1], &g_results[0], sizeof(Result) * 2);
            g_results[0] = r;
            if (g_nresults < 3) g_nresults++;
            log_result(r);
            shadow_log_old(r);
        }
    }

    bool show = mode != kOff;
    bool p1 = true, p2 = true, frames = true;
    int shown_mode = mode;
    if (online) {
        show = show && g_cfg.online;
        p1 = me == 0;
        p2 = me == 1;
        frames = false;
    } else {
        shown_mode = offline_show(gt == kGtPractice, g_cfg.all, g_cfg.mode, mode, gt == kGtVersus, g_cfg.vs, g_f2_vs);
        show = shown_mode != kOff;
        if (versus_own) frames = false;      /* Versus on its own setting: the inputs, never frame data */
    }
    /* the practice tools' status line (practice.cpp; offline Practice only) */
    char status[96] = "";
    if (!online && gt == kGtPractice) t5_practice_status(status, sizeof status, g_cfg.de ? 1 : 0);
    const bool menu = !online && gt == kGtPractice && t5_practice_menu_open();
    if (show || status[0] || menu) publish(show ? shown_mode : kOff, p1, p2, frames, status);
    else hide();
    return true;
}

/* practice.cpp's menu, TRAINING DISPLAY: this session's mode (as F2; host state only) */
extern "C" int t5_training_display_get(void)
{
    if (!g_init) init();
    return g_f2_mode >= 0 ? g_f2_mode : g_cfg.mode;
}
extern "C" void t5_training_display_set(int mode)
{
    if (!g_init) init();
    if (mode < kOff || mode > kFrames) return;
    g_f2_mode = mode;
    if (mode != kOff) rsx_overlay_prepare();
    fprintf(stderr, "[training] practice menu: %s\n", mode == kOff ? "off" : mode == kInputs ? "inputs" : "inputs and frame data");
}
