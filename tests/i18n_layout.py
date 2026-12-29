"""Cut-off check for the launcher in every language, at 100 %, 133 % and 150 % display scaling, with withdrawn
windows.

    python tests/i18n_layout.py [en es ko ...] [--scale 100|133|150]   # list what is cut off
    python tests/i18n_layout.py --without-font Bahnschrift --without-font "Segoe UI"   # as on Wine / old Windows

tests/test_i18n.py runs the same walk for every language. Nothing is put on the screen: Tk computes no geometry for
the children of a withdrawn window, so everything is judged from requested sizes and measured texts --

* a text wider than the widget that shows it: fixed-width labels and buttons, Treeview headings and cells,
  Combobox choices, canvas texts;
* the window: the natural width of the launcher's tabs (and of the Controls, report and update windows)
  against the window's width;
* the Settings tab, which is taller than the window from 133 % on and scrolls (VScroll): all of it inside the
  scrolled region, the area as wide as its content, every control in it with the wheel and focus handling, and
  its bottom reachable (the walk scrolls there).

English is checked as it is (nothing cut off at all); the other languages against English (nothing cut off
where English is not), which comes to the same now that English has nothing cut off. The data the Online tab is
filled with has the widest texts each column can get: a placement rank, a player and a room of another version,
friends that cannot be invited, the longest reasons a void game has.
"""
import gc
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time
import types
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("tools", "lobby", "launcher", "tests"):
    p = os.path.join(ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault("T5_PAD_NAV", "0")        # no controller thread in the Online tab
os.environ["T5_NOTIFY"] = "0"                   # no chime, no taskbar flash on this PC
os.environ.setdefault("T5_FW_CHECK", "0")       # the Online tab's firewall hint never reads this PC's firewall
os.environ["T5_PORTMAP"] = "0"                  # Play by IP never asks this PC's router to open ports

import tkinter as tk  # noqa: E402
import tkinter.font as tkfont  # noqa: E402
from tkinter import ttk  # noqa: E402

from t5lobby import i18n  # noqa: E402

LANGS = tuple(i18n.LANGUAGES)
SCALES = (100, 133, 150)
SCREEN_H = 1080                      # the launcher's size is checked as on a 1920 x 1080 screen


# ---------------------------------------------------------------------------- the checker
def _font(w, suffix="", cache=None):
    try:
        f = w.cget("font")
    except tk.TclError:
        f = ""
    if not f:
        try:
            st = ttk.Style(w)
            style = (w.cget("style") or w.winfo_class()) + suffix
            f = st.lookup(style, "font") or st.lookup(w.winfo_class() + suffix, "font") or "TkDefaultFont"
        except tk.TclError:
            f = "TkDefaultFont"
    # A screen contains many widgets that share a theme font. Keep wrappers
    # only while checking that screen: later screens may change named fonts,
    # and a wrapper must never survive its Tk interpreter.
    key = (type(f), str(f))
    if cache is not None and key in cache:
        return cache[key]
    try:
        font = tkfont.Font(root=w, font=f)
    except tk.TclError:
        font = tkfont.nametofont("TkDefaultFont", root=w)
    if cache is not None:
        cache[key] = font
    return font


def scroll_problems(area):
    """What keeps part of a VScroll area (launcher/t5dr_launcher.pyw) out of reach: a scrolled region shorter than
    the content, an area narrower than it, a control without the wheel / focus handling."""
    out = []
    area.refresh()
    inner, canvas = area.inner, area.canvas
    region = [float(v) for v in str(canvas.cget("scrollregion")).split()] or [0, 0, 0, 0]
    if region[3] - region[1] < inner.winfo_reqheight():
        out.append(("scroll", str(canvas), "height", inner.winfo_reqheight(), region[3] - region[1], ""))
    if int(canvas.cget("width")) < inner.winfo_reqwidth():
        out.append(("scroll", str(canvas), "width", inner.winfo_reqwidth(), int(canvas.cget("width")), ""))

    def walk(w):
        if w.winfo_class() in FOCUSABLE and area.tag not in w.bindtags():
            try:
                text = _text(w)
            except tk.TclError:              # (an entry, a table, a text box)
                text = w.winfo_class()
            out.append(("scroll", str(w), "wheel", 0, 0, text))
        for c in w.winfo_children():
            walk(c)
    walk(inner)
    return out


FOCUSABLE = ("TButton", "Button", "TCheckbutton", "TRadiobutton", "TEntry", "Entry", "Text", "Treeview",
             "TCombobox", "TScale", "TSpinbox")


def _text(w):
    text = str(w.cget("text"))
    try:
        var = str(w.cget("textvariable"))
        if var:
            text = str(w.getvar(var))
    except tk.TclError:
        pass
    return text


def problems(root, slack=2):
    """[(kind, widget path, column, needed px, available px, text)] for texts wider than their widget."""
    out = []
    fonts, widths = {}, {}

    def measure(font, text):
        key = (font.name, text)
        if key not in widths:
            widths[key] = font.measure(text)
        return widths[key]

    def walk(w):
        cls = w.winfo_class()
        managed = bool(w.winfo_manager())
        if managed and cls in ("TLabel", "Label", "TButton", "Button", "TCheckbutton", "Checkbutton",
                               "TRadiobutton", "Radiobutton"):
            try:
                text = _text(w)
                width = int(str(w.cget("width") or 0) or 0)
                wrap = str(w.cget("wraplength") or 0)
            except (tk.TclError, ValueError):
                text, width, wrap = "", 0, "0"
            if text and width > 0 and wrap in ("", "0"):     # a fixed width: the text must fit it
                font = _font(w, cache=fonts)
                need = max(measure(font, line) for line in text.split("\n"))
                if need > w.winfo_reqwidth() + slack:
                    out.append(("fixed", str(w), "", need, w.winfo_reqwidth(), text))
        elif managed and cls == "Treeview":
            head, body = _font(w, ".Heading", fonts), _font(w, cache=fonts)
            show = str(w.cget("show"))
            for c in ("#0",) + tuple(w["columns"]):
                if c == "#0" and "tree" not in show:
                    continue
                width = int(w.column(c, "width"))
                h = str(w.heading(c)["text"])
                heading_width = measure(head, h) + 12 if h else 0
                if h and heading_width > width + slack:
                    out.append(("heading", str(w), c, heading_width, width, h))
                for iid in w.get_children():
                    v = str(w.item(iid, "text") if c == "#0" else w.set(iid, c))
                    need = measure(body, v) + 8 + (20 if c == "#0" else 0)
                    if v and need > width + slack:
                        out.append(("cell", str(w), c, need, width, v))
        elif managed and cls == "TCombobox":
            f = _font(w, cache=fonts)
            values = [str(v) for v in w.cget("values")]
            if values:
                longest = max(values, key=lambda value: measure(f, value))
                need = measure(f, longest) + 26
                if need > w.winfo_reqwidth() + slack:
                    out.append(("combo", str(w), "", need, w.winfo_reqwidth(), longest))
        elif managed and cls == "Canvas" and not str(w.cget("xscrollcommand")):
            # (a canvas that scrolls -- the tournament bracket -- shows more than its width on purpose)
            try:
                cw, ch = int(float(w.cget("width"))), int(float(w.cget("height")))
            except (tk.TclError, ValueError):
                cw = ch = 0
            for item in w.find_all():
                if w.type(item) == "text" and w.itemcget(item, "text") and w.itemcget(item, "state") != "hidden":
                    bb = w.bbox(item)
                    if bb and cw and ch and (bb[0] < -slack or bb[2] > cw + slack):
                        out.append(("canvas", str(w), str(item), bb[2] - bb[0], cw, w.itemcget(item, "text")))
        overlaps(w)
        for c in w.winfo_children():
            if c.winfo_class() != "Toplevel":
                walk(c)

    def overlaps(master):
        """Two widgets in one grid row whose columns overlap -- one at the left, one at the right of the same cells,
        like 1.1.6's "Strict (ranked ...)" and the casual side / stage row: together they need more than the row
        has (the master's width; withdrawn, its requested width, which on screen it only ever exceeds)."""
        try:
            slaves = [s for s in master.grid_slaves() if s.winfo_manager() == "grid"]
        except tk.TclError:
            return
        if len(slaves) < 2:
            return
        cells = []
        for s in slaves:
            try:
                g = s.grid_info()
                pad = g.get("padx", 0)
                pad = sum(int(str(p)) for p in (pad if isinstance(pad, (tuple, list)) else str(pad).split()))
                cells.append((int(g["row"]), int(g["column"]), int(g["column"]) + int(g["columnspan"]) - 1,
                              str(g.get("sticky", "")), s.winfo_reqwidth() + pad, s))
            except (tk.TclError, ValueError, KeyError):
                pass
        have = max(master.winfo_width(), master.winfo_reqwidth())
        for i, (ra, a0, a1, sa, wa, a) in enumerate(cells):
            for rb, b0, b1, sb, wb, b in cells[i + 1:]:
                if ra != rb or a1 < b0 or b1 < a0:
                    continue
                if ("w" in sa and "e" in sa) or ("w" in sb and "e" in sb):
                    continue              # (one fills the cells: a background, not a neighbour)
                if wa + wb > have + slack:
                    out.append(("overlap", str(master), f"row {ra}", wa + wb, have,
                                f"{_text(a) if a.winfo_class().endswith(('Label', 'Button', 'Checkbutton')) else a.winfo_class()}"
                                f" + {_text(b) if b.winfo_class().endswith(('Label', 'Button', 'Checkbutton')) else b.winfo_class()}"))
    try:
        walk(root)
        return out
    finally:
        # The recursive walk closes over itself; do not leave its native Font
        # wrappers waiting for cyclic GC, potentially on another thread.
        fonts.clear()
        widths.clear()


# ---------------------------------------------------------------------------- the launcher, state by state
def load_launcher():
    loader = importlib.machinery.SourceFileLoader("t5dr_launcher_layout", os.path.join(ROOT, "launcher",
                                                                                      "t5dr_launcher.pyw"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def cancel_timers(root):
    try:
        for after_id in root.tk.splitlist(root.tk.call("after", "info")):
            try:
                root.tk.call("after", "cancel", after_id)
            except tk.TclError:
                pass
    except tk.TclError:
        pass


def all_texts(root):
    """Every text a widget shows: labels, buttons, headings, rows, tab names, combobox choices."""
    out = []

    def walk(w):
        try:
            v = w.cget("text")
            if v:
                out.append(str(v))
        except tk.TclError:
            pass
        try:
            var = w.cget("textvariable")
            if var:
                out.append(str(w.getvar(str(var))))
        except tk.TclError:
            pass
        cls = w.winfo_class()
        if cls == "Treeview":
            for c in ("#0",) + tuple(w["columns"]):
                out.append(str(w.heading(c)["text"]))
            for iid in w.get_children():
                out.append(str(w.item(iid, "text")))
                out.extend(str(v) for v in w.item(iid, "values"))
        elif cls == "TNotebook":
            out.extend(str(w.tab(i, "text")) for i in range(len(w.tabs())))
        elif cls == "TCombobox":
            out.extend(str(v) for v in w.cget("values"))
        for c in w.winfo_children():
            walk(c)
    walk(root)
    return [x.strip() for x in out if x and x.strip()]


class Client:
    """Enough of a lobby client for the Online tab to show every card, the leaderboard and a profile."""
    connected = True
    tls = False
    server_rtt = 20.0
    session = None

    class build:
        build_id = "b1"

    my_room = None
    room_code = None
    clock_offset = 0.0
    welcome = {"room_limits": {"max_size": 8, "next_seconds": 8}}

    def compatible(self, entry):
        from t5lobby.client import LobbyClient
        return LobbyClient.compatible(self, entry)

    def private_rooms_ok(self):
        return True

    def badges_ok(self):
        return True

    def mentions_ok(self):
        return True

    life = 100

    def training_ok(self):          # (training rooms, the health handicap: tk_rules.py)
        return True

    def handicap_ok(self):
        return True
    def casual_ok(self):
        return True

    def multi_challenge_ok(self):
        return True                  # (1.1.9: open challenges, the challenger's input delay: tk_challenges.py)

    split_board = True

    def casual_stages(self):
        """Every stage, the Tekken 5 ones too: the widest names the casual stage choice can get (tk_casual.py)."""
        from t5lobby import fighters
        return fighters.table().stage_pool(old_stages=True)

    def __init__(self):
        self.me = {"id": "p1", "name": "Me", "guest": False, "rating": 1500, "record": [3, 2, 0], "status": "idle",
                   "main": "jin", "tier": 31, "rank": "Lord of War", "provisional": False}
        self.players = [dict(player) for player in PLAYERS]
        self.events = __import__("queue").Queue()

    friend_list = {
        "max": 100,
        "friends": [
            {"name": "Rival_Long_Name", "status": "online", "activity": "queue", "rank": "Lord of War", "tier": 31},
            {"name": "Bob", "status": "in_match", "rank": "2nd Dan", "tier": 11, "invite": "update"},
            {"name": "Old", "status": "online", "activity": "idle", "invite": "version", "rank": "1st Dan", "tier": 10},
            {"name": "Zed", "status": "offline", "last_seen": 1792350300, "rank": "Beginner", "tier": 0},
            {"name": "Mika", "status": "online", "activity": "match", "rank": "Beginner", "tier": 0,
             "placement": [4, 5]},
            {"name": "Nina", "status": "online", "activity": "room", "rank": "Dragon Lord", "tier": 32,
             "provisional": True}],
        "incoming": [{"name": "NewFriend_123"}],
        "outgoing": [{"name": "Somebody_Else"}]}

    def active_notices(self):
        return []

    def has_friends(self):
        return True

    def close(self):
        pass

    def leaderboard(self, n):
        rows = [{"place": i + 1, "name": nm, "online": i % 2 == 0, "rank": rk, "provisional": i == 2,
                 "rating": 1500 + 37 * i, "wins": 12 + i, "losses": 7, "main": "jin", "tier": tier}
                for i, (nm, rk, tier) in enumerate((("Rival_Long_Name", "Lord of War", 31), ("Bob", "2nd Dan", 11),
                                                    ("Ccc", "Beginner", 0)))]
        if self.split_board:            # (a 1.1.9 server: ranked and casual in their own columns)
            for i, r in enumerate(rows):
                r.update(ranked_wins=12345 + i, ranked_losses=9999, casual_wins=123456, casual_losses=99999)
        return rows

    def tour_list(self):
        return {"rows": [TOUR], "can_create": True, "rated": False}

    def tour_get(self, tid):
        return TOUR

    def profile(self, name, n):
        return {"name": "Me", "account": True, "rank": "Lord of War", "tier": 31, "rating": 1612, "rd": 61,
                "provisional": False, "place": 3, "record": [30, 12, 1], "ranked_games": 43,
                "peak_rank": "Lord of War", "chars": [{"char": "jin", "wins": 20, "games": 30}],
                "voids_24h": 1, "self": True, "recovery_codes_left": 7,
                "history": [{"time": 1792350300, "result": r, "opponent": "Rival_Long_Name", "you_char": "devil_jin",
                             "opp_char": "lee", "score": [2, 1], "delta": 12.0, "ranked": True, "status": st,
                             "reason": rs, "set": None}
                            for r, st, rs in (("won", "confirmed", None), ("lost", "forfeit", "quit"),
                                              ("draw", "void", "desync"), ("lost", "disputed", "disputed"),
                                              ("draw", "void", "connection"), ("lost", "forfeit", "crash_repeat"),
                                              ("lost", "onesided", "no_report_repeat"))]}


PLAYERS = [
    {"id": "p1", "name": "Me", "guest": False, "rating": 1500, "record": [3, 2, 0], "status": "idle", "build": "b1",
     "rtt": 10.0, "rank": "Lord of War", "tier": 31, "provisional": False, "main": "devil_jin"},
    {"id": "p2", "name": "Rival_Long_Name", "guest": True, "record": [10, 11, 0], "status": "playing", "build": "b1",
     "rtt": None},
    {"id": "p3", "name": "Bob", "guest": False, "rating": 1612, "record": [30, 12, 1], "status": "match",
     "build": "b1", "rtt": 140.0, "rank": "2nd Dan", "tier": 11, "provisional": True, "main": "lee"},
    {"id": "p4", "name": "Q", "guest": False, "rating": 1612, "record": [0, 0, 0], "status": "queue", "build": "b1",
     "rtt": 40.0, "rank": "Beginner", "tier": 0, "provisional": True, "main": "random", "placement": [4, 5]},
    {"id": "p6", "name": "Nina", "guest": False, "rating": 1500, "record": [1, 1, 0], "status": "room", "build": "b1",
     "rtt": 60.0, "rank": "Dragon Lord", "tier": 32, "provisional": True, "main": "lee"},
    {"id": "p5", "name": "Old", "guest": True, "record": [1, 0, 0], "status": "playing", "build": "other", "rtt": 80.0}]
ROOMS = [{"id": "r1", "name": "Room of Rival", "owner": {"name": "Rival_Long_Name"}, "status": "open", "build": "b1",
          "ranked": True},
         {"id": "r2", "name": "R2", "owner": {"name": "Bob"}, "status": "full", "build": "b1", "ranked": False},
         {"id": "r3", "name": "Old room", "owner": {"name": "Old"}, "status": "playing", "build": "other",
          "ranked": True},
         # a private community room (docs/ONLINE.md "Rooms"): "open 7/8 private"
         {"id": "r4", "name": "Friday Night Community", "owner": {"name": "Rival_Long_Name"}, "status": "open",
          "build": "b1", "ranked": False, "size": 8, "rotation": "queue", "private": True, "lock": "password",
          "members": ["p2", "p3", "p4", "p6", "x1", "x2", "x3"]}]
_LONG = ("Rival_Long_Name", "Somebody_Else16", "NewFriend_12345", "Another_Player_", "Fifth_Long_Name", "Sixth_Long_Name",
         "Seventh_Long_Nm")
# this player's room, as its members see it (tk_rooms.py): eight players, the longest line, a code, hidden
MY_ROOM = {"id": "r5", "name": "Friday Night Community", "size": 8, "rotation": "winner", "lock": "code",
           "hidden": True, "owner_id": "p1", "private": True, "status": "playing", "ranked": False, "build": "b1",
           "members": ["p1"] + [f"x{i}" for i in range(7)],
           "players": [{"id": "p1", "name": "Me", "state": "line"}] +
                      [{"id": f"x{i}", "name": n, "state": "away" if i == 6 else "playing" if i < 2 else "line"}
                       for i, n in enumerate(_LONG)],
           "line": ["x0", "x1", "p1", "x2", "x3", "x4", "x5"], "playing": ["x0", "x1"], "next": None, "watch": True}


class DirectPlay:
    """A Play by IP controller (DESIGN_P1 3.2) that only holds the state the window shows: the walk sets state, status
    and info itself (tab.direct_play_factory). Nothing listens, connects or asks a router."""

    def __init__(self, **kw):
        self.kw = kw
        self.state, self.status, self.info, self.driver = "idle", ("idle", {}), {}, None

    @property
    def busy(self):
        return self.state not in ("idle", "ended")

    def host(self):
        self.state, self.status = "hosting", ("host_wait", {})
        return True

    def join(self, address):
        self.state, self.status = "connecting", ("join_connecting", {})
        return True

    def stop(self):
        self.state, self.status = "ended", ("stopped", {})

    def play_again(self):
        self.status = ("again_wait", self.status[1])

    def tick(self):
        return False

    def close(self, wait=3.0):
        self.state = "ended"


def hidden_window(parent):
    w = tk.Toplevel(parent)
    w.withdraw()
    return w


def tournament():
    """A running double-elimination tournament of four as the server shows it (the real bracket engine): a set
    decided, one being played, one called, a disqualification -- every word the Tournaments page draws."""
    import time as _time
    from t5lobby.server import tournaments as T
    from t5lobby.server.bracket import Bracket
    mgr = T.TourManager.__new__(T.TourManager)
    mgr.live, mgr.view_cache = {}, {}
    t = T.Tournament(id="t1", name="Friday Night Cup", organizer_name="Organizer_Long", format="double", set_wins=2,
                     max_players=16, start_time=_time.time() - 900, checkin_minutes=15, seeding="rating",
                     state="running", started=_time.time() - 600, rated=True)
    for i, n in enumerate(("Me", "Rival_Long_Name", "Bob", "Old"), 1):
        t.entrants[i] = T.Entrant(i, n, 0.0, checked_in=1.0, seed=i, dq="no_show" if n == "Old" else None)
    b = t.bracket = Bracket.build("double", [1, 2, 3, 4])
    b.report("W1-1", 0, [2, 1])
    b.sets["W1-2"].data = {"live": "playing"}
    b.sets["L1-1"].data = {"live": "attention", "why": "disputed"}
    d = mgr.full(t)
    d["you"] = {"entrant": True, "checked_in": True, "seed": 1, "set": "W2-1", "build_ok": True}
    d["can_manage"] = True
    return d


TOUR = tournament()
TOUR_CALL = {"t": "tour_call", "tournament": {"id": "t1", "name": "Friday Night Cup"},
             "set": {"id": "L2-1", "bracket": "L", "round": 2, "index": 1, "format": "double", "rounds": 2,
                     "losers_rounds": 2},
             "best_of": 3, "wins_needed": 2, "side": 0, "score": [1, 0], "replay": True,
             "opponent": {"name": "Rival_Long_Name", "guest": False, "rating": 1520, "rank": "Lord of War",
                          "tier": 31}, "opponent_online": False, "deadline": 287.0, "noshow": 300.0,
             "accepted": [False, False]}
RIVAL = {"name": "Rival_Long_Name", "guest": False, "rating": 1520, "rank": "Lord of War", "provisional": False,
         "tier": 31}


def remove_when_free(path, seconds=10.0):
    """os.remove, waiting while another thread still has the file open: the check window's own check reads
    build.log in a worker thread, and on a slow PC (a 2-processor CI runner, 1.1.9) it is not done yet when the
    walk moves on -- Windows then refuses the removal (WinError 32)."""
    end = time.monotonic() + seconds
    while True:
        try:
            os.remove(path)
            return
        except PermissionError:
            if time.monotonic() > end:
                raise
            gc.collect()
            time.sleep(0.1)


class Walk:
    """The launcher built (withdrawn) in one language at one display scale, taken through its screens. For each
    screen: what is cut off (problems), the natural width against the window's, texts the catalog lacks and
    English texts left on screen."""

    def __init__(self, lang, scale, without_fonts=()):
        self.lang, self.scale = lang, scale
        self.without_fonts = tuple(without_fonts)     # font families hidden from Tk (names starting so)
        self.cut = {}            # (screen, kind, widget, column) -> (needed, available, text)
        self.english = {}        # screen -> [English texts on screen]
        self.screens = []
        self.missing = []
        self.shown = []          # windows that were on screen (must stay empty)

    def run(self):
        d = tempfile.mkdtemp(prefix="t5i18n-")
        env = mock.patch.dict(os.environ, {"T5_ONLINE_DIR": os.path.join(d, "user"), "T5_PAD_NAV": "0"})
        env.start()
        mod = load_launcher()
        import core
        log = mock.patch.object(core, "LAUNCHER_LOG", os.path.join(d, "launcher.log"))
        log.start()
        st = core.Settings(os.path.join(d, "launcher.json"))
        st["language"], st["out"] = self.lang, os.path.join(d, "native")
        style = mod.App._style

        def scaled_style(app):           # the display scaling, before the theme measures anything
            app.tk.call("tk", "scaling", 96.0 / 72.0 * self.scale / 100.0)
            style(app)
        hidden = self.without_fonts
        real_families = tkfont.families

        def families(root=None, displayof=None):       # a PC without these faces (Wine / Proton, old Windows 10)
            return tuple(f for f in real_families(root, displayof) if not f.startswith(hidden))
        patches = ([mock.patch.object(tkfont, "families", families)] if hidden else []) + [
            mock.patch.object(mod.App, "_style", scaled_style)] + [
            mock.patch.object(mod.App, n, lambda app: None)
            for n in ("refresh_prereqs", "refresh_inputs", "refresh_game_state")]
        for p in patches:
            p.start()
        app = None
        try:
            app = mod.App(offscreen=False, settings=st)
            app.withdraw()
            cancel_timers(app)
            self.app, self.px = app, app.theme.apply(app).px if app.theme else int
            app.geometry(f"{self.px(1080)}x{min(self.px(840), SCREEN_H - 80)}")
            i18n.clear_missing()
            self._launcher()
            self._online()
            self._windows(d)
            self.missing = i18n.missing()
        finally:
            for p in reversed(patches):
                p.stop()
            if app is not None:
                self._close(app)
                # Free the walk's Tk objects here, on the Tk thread: left to the garbage collector, they can be
                # freed later in a launcher worker thread (pictures, update check), which Tk refuses -- the
                # unittest process then dies at exit with "Tcl_AsyncDelete: async handler deleted by the wrong
                # thread" (1.1.7's release check, after the walk grew by two screens).
                # A cached walk's bound Theme.px method also owns the root,
                # pictures and fonts. Drop it before collecting on this thread.
                self.px = None
                app = self.app = None
                gc.collect()
            log.stop()
            env.stop()
            i18n.set_language("en")
        return self

    def _close(self, app):
        try:
            self.shown += [str(w) for w in [app] + list(app.winfo_children())
                           if w.winfo_class() in ("Tk", "Toplevel") and w.winfo_ismapped()]
            cancel_timers(app)
            app.online.client = None
            app.online.on_close()
            # Tcl retains Python variable-trace callbacks outside Python's GC
            # graph. Those callbacks can own the whole App after destroy, even
            # after a cached Walk drops its references. This interpreter is
            # closing; unregister its variable callbacks on the Tk thread.
            for variable in gc.get_objects():
                if isinstance(variable, tk.Variable) and getattr(variable, "_tk", None) is app.tk:
                    try:
                        for modes, callback in variable.trace_info():
                            variable.trace_remove(modes, callback)
                    except tk.TclError:
                        pass  # a stale variable must not prevent destroying the root
            app.destroy()
        except tk.TclError:
            pass

    def screen(self, name, top=None):
        app = self.app
        app.update()
        view = getattr(getattr(app, "online", None), "view", None)
        for lab, _cont, _margin in getattr(view, "_wraps", ()):
            try:                     # (on screen they follow their card's width; withdrawn, the card has none)
                lab.configure(wraplength=view.px(300))
            except tk.TclError:
                pass
        top = top or app
        top.update_idletasks()
        self.screens.append(name)
        area = getattr(app, "settings_scroll", None) if top is app else None
        for kind, w, col, need, have, text in problems(top) + (scroll_problems(area) if area else []):
            key = (name, kind, w, col)                 # the widest text of a column counts
            if key not in self.cut or need > self.cut[key][0]:
                self.cut[key] = (need, have, text)
        if top is app:
            self.cut[(name, "width", "", "")] = (app.nb.winfo_reqwidth(), app.winfo_width() - 24, "")
        cat = i18n.catalog(self.lang)
        self.english[name] = sorted({x for x in all_texts(top) if x in cat and cat[x] != x})

    def _launcher(self):
        app = self.app
        for key in app.tab_keys:
            app.nb.select(app.tabs[key])
            self.screen("tab " + key)
            if key == "settings":            # its bottom: Unlocks, the Controls table and its notes
                area = app.settings_scroll
                area.refresh()
                area.scroll_to(10 ** 6)       # (what the wheel does, as far down as it goes)
                if area.canvas.yview()[1] < 0.999:
                    self.cut[("tab settings (bottom)", "scroll", str(area.canvas), "bottom")] = (
                        1000, int(area.canvas.yview()[1] * 1000), "")
                self.screen("tab settings (bottom)")
                area.scroll_to(0)
        app._show_prereqs([
            {"id": "python", "name": "Python 3.10+", "ok": True, "detail": "3.12.10 at C:\\Py\\python.exe",
             "needed_for": "", "install": None},
            {"id": "msvc", "name": "C++ build tools (MSVC x64)", "ok": False, "detail": "not found",
             "needed_for": "", "install": "Microsoft.VisualStudio.2022.BuildTools"}])
        app.nb.select(app.tabs["build"])
        self.screen("build tools")
        import core                      # the translation step's quiet hint under the progress bar (two lines)
        detail = app.detail.get()
        app.step_state["lift"] = "running"
        app.cur_step, app.step_t0, app.sub = "lift", time.time() - 260, 0.5
        app.build = type("B", (), {"events": __import__("queue").Queue(),
                                   "quiet_hint": lambda _self: core.lift_quiet_hint("lift", 240),
                                   "compile_text": lambda _self: (None, None)})()
        app._drain_build()
        self.screen("build quiet hint")
        # 1.2.4: the compile step with files, time left and the low-memory line (three lines under the bar)
        prog = core.CompileProgress()
        prog.feed("jobs: 3 -- 12 processors, only 3.4 GB free memory: room for 2 compiler(s) of ~0.8 GB", now=0.0)
        prog.feed("compiling 24 files with clang-cl.exe (3 jobs)", now=0.0)
        prog.feed("[13/24] ppu_recomp_009: 48.0 s, 0.6 GB", now=200.0)
        app.step_state["lift"] = "pending"
        app.step_state["compile"] = "running"
        app.cur_step, app.step_t0, app.sub = "compile", time.time() - 205, 13 / 24
        app.build = type("B", (), {"events": __import__("queue").Queue(), "quiet_hint": lambda _self: None,
                                   "compile_text": lambda _self: (prog.text(now=200.0), prog.memory_note())})()
        app._drain_build()
        self.screen("build compile progress")
        app.step_state["compile"] = "pending"
        # the shader warm-up (the last step) with its Skip warm-up button next to the step line
        app.step_state["lift"] = "pending"
        app.step_state["shaders"] = "running"
        app.cur_step, app.step_t0, app.sub = "shaders", time.time() - 300, 0.44
        app.build = type("B", (), {"events": __import__("queue").Queue(), "quiet_hint": lambda _self: "",
                                   "compile_text": lambda _self: (None, None)})()
        app._show_skip_btn(True)
        app._drain_build()
        self.screen("build warm-up")
        app.skip_btn.configure(text=i18n.t("Skipping…"))
        self.screen("build warm-up skipping")
        app._show_skip_btn(False)
        app.build, app.cur_step = None, None
        app.step_state["shaders"] = "pending"
        app.detail.set(detail)

    def _online(self):
        app = self.app
        app.nb.select(app.tabs["online"])
        tab = app.online
        self.screen("online login")           # (with the Play by IP card in the side column)
        self._direct(tab)
        tab.client = Client()
        tab.call = lambda fn, *a, then=None, fail=None: then(fn(*a)) if then else fn(*a)
        tab._set_account_view(True)
        tab.on_event({"t": "lobby_state", "players": PLAYERS, "rooms": ROOMS, "queue": {"ranked": 3, "quick": 1}})
        self.screen("online lobby")
        # 1.1.9: five open challenges (the longest names, the delay), the input delay box with Auto's number for the
        # selected player, the players that cannot be played below their own line, sorted by each heading
        tab.chal.out = {f"c{i}": {"pid": "p4", "name": n, "delay": {"frames": 4, "auto": i % 2 == 0},
                                "deadline": time.monotonic() + 27}
                        for i, n in enumerate(_LONG[:5])}
        tab.chal._show_open()
        tab.tv_players.selection_set("p3")
        tab.chal._auto_for = 4
        tab.chal._fill_delay()
        tab.relist()
        self.screen("online lobby, open challenges")
        for key in ("name", "rank", "status", "ping"):
            tab.chal._sort_players(key)
            self.screen(f"online lobby, sorted by {key}")
        tab.chal.out.clear()
        tab.chal._show_open()
        tab.relist()
        tab.tv_players.selection_remove(*tab.tv_players.selection())
        # the character select grid over the tab (tk_charsel.py), the player's main starred
        if getattr(tab, "charsel", None) is not None:
            if isinstance(tab.client.me, dict):
                tab.client.me.setdefault("main", "devil_jin")
            tab.charsel.open()
            self.screen("online character select")
            tab.charsel.close()
            # 1.2.3: the ranked costume -- the longest fighter name with its number on the button ("Marshall Law ·
            # 1"), and the grid's costume row with four costumes (Xiaoyu; tk_costume.py)
            chosen = tab.char_var.get()
            tab.char_var.set(tab.table.fighter_name("law"))
            self.screen("online lobby, Marshall Law with a costume")
            tab.char_var.set(tab.table.fighter_name("xiaoyu"))
            tab.charsel.open()
            self.screen("online character select, four costumes")
            tab.charsel.close()
            tab.char_var.set(chosen)
            # with the fighters' pictures (fighter_art.py; stand-ins of one colour: the walk has no game)
            from t5lobby import fighter_art, rank_art
            faces = fighter_art.FACES
            saved = (faces.folder, set(faces.sizes), dict(faces.images), os.environ.get("T5_FIGHTER_ART"))
            pics = tempfile.mkdtemp(prefix="t5dr-walk-faces")
            for g in range(fighter_art.COUNT):
                with open(fighter_art.face_path(pics, g), "wb") as f:
                    f.write(rank_art.png_bytes(bytes((90, 100, 120, 255)) * fighter_art.SIZE ** 2, fighter_art.SIZE,
                                               fighter_art.SIZE))
            with open(os.path.join(pics, "fighters.json"), "w") as f:
                f.write('{"format": %d, "count": %d}' % (fighter_art.FORMAT, fighter_art.COUNT))
            os.environ["T5_FIGHTER_ART"] = pics
            faces.folder, faces.sizes, faces.images = pics, set(), {}
            faces.prepare_now([tab.charsel.pic_size])
            tab.charsel.open()
            self.screen("online character select, pictures")
            tab.charsel.close()
            faces.folder, faces.sizes, faces.images = saved[0], saved[1], saved[2]
            if saved[3] is None:
                os.environ.pop("T5_FIGHTER_ART", None)
            else:
                os.environ["T5_FIGHTER_ART"] = saved[3]
        from t5lobby import fwcheck
        tab.fw_status = fwcheck.Status("blocked", ["game", "launcher"],
                                       paths={"launcher": r"C:\T5DR Online\python\pythonw.exe"})
        tab._fw_update()
        self.screen("online firewall hint")
        tab.dismiss_fw_hint()
        tab.client.me["status"] = "queue"
        tab.cfg["last_search"] = "ranked"
        tab.strict_var.set(1)
        chosen = tab.char_var.get()
        with mock.patch.object(tab.client, "costume_ok", return_value=True, create=True):
            tab.char_var.set(tab.table.fighter_name("law"))
            tab.view.refresh()
            self.screen("online searching, launcher fighter")
            tab.char_var.set(i18n.t("Random"))
            tab.view.refresh()
            self.screen("online searching, random fighter")
        tab.char_var.set(chosen)
        tab.client.me["status"] = "idle"
        tab.on_event({"t": "match_found", "match": "m1", "ranked": True, "blind": True, "opponent": None,
                      "ping": {"known": True, "ms": 42.0}, "ready_timeout": 15, "ready_check": True})
        self.screen("online found")
        tab.on_event({"t": "match_reveal", "opponent": RIVAL})
        self.screen("online ready")
        # (the widest ping row a card gets: an estimate with the path, 1.1.7 -- the card shows it since then)
        tab.on_event({"t": "challenged", "challenge": "c1", "from": RIVAL,
                      "ping": {"ms": 321, "kind": "estimate", "known": True, "path": "relay"},
                      "wish": {"side": 1, "stage": "s33"}})          # (1.1.7: the wishes on the card)
        self.screen("online challenged")
        tab.hide_bar()
        tab.on_event({"t": "match_start", "ranked": True, "opponent": RIVAL, "rtt_ms": 41.6, "path": "relay",
                      "delay": 2, "fight": {"p1": "devil_jin", "p2": "random"}})
        tab.driver = type("D", (), {"ticket": object(), "game_running": lambda self: True, "session_ticket": None,
                                    "close": lambda self: None, "poll": lambda self: []})()
        tab.view.refresh()
        self.screen("online in match")
        tab.driver = None
        tab.on_event({"t": "match_result", "status": "confirmed", "winner": None, "score": [2, 1], "ranked": True,
                      "rating": {"after": {"r": 1612.3}, "delta": 12.0, "event": "promoted",
                                 "rank_after": {"rank": "Lord of War", "tier": 31}}})
        tab.on_event({"t": "lag_check", "ping_ms": 37.4, "expected_frames": 2, "observed_frames": 4.2,
                      "verdict": "more_lag", "cause": "network", "can_leave": True, "text": "x"})
        tab.view.refresh()
        self.screen("online result")
        tab.rematch_bar = (i18n.t("Result confirmed"), "Rival_Long_Name")
        tab._show_rematch_bar()
        self.screen("online rematch buttons")
        tab.on_driver({"kind": "ask_result", "opponent": "Rival_Long_Name"})
        self.screen("online how did it end")
        tab.hide_bar()
        tab.nb.select(1)
        tab.load_leaderboard()
        self.screen("online leaderboard")
        tab.client.split_board = False             # (an older server: the one Record column)
        tab.load_leaderboard()
        self.screen("online leaderboard, old server")
        tab.client.split_board = True
        tab.load_leaderboard()
        tab.show_profile("Me")
        self.screen("online profile")
        # the match history with replays on this PC (tk_history.py): the play mark, the count, one selected
        rp = getattr(self.app, "replays", None)
        if rp is not None and getattr(tab, "history", None) is not None:
            class _E:
                fighters = "Roger Jr. vs Armor King"
            had = rp.for_history
            rp.for_history = lambda h, ids: _E() if h["result"] in ("won", "lost") else None
            tab.show_profile("Me")
            self.screen("online profile, replays")
            first = tab.tv_hist.get_children()[:1]
            tab.tv_hist.selection_set(first)
            self.screen("online profile, a replay selected")
            tab.tv_hist.selection_set(tab.tv_hist.get_children()[2:3])
            self.screen("online profile, no replay of it")
            rp.for_history = had
        tab.nb.select(tab.friends_page)
        tab.on_event({"t": "friends"})
        self.screen("online friends")
        # after a no: the invite button counts the server's wait down (three digits: a server may hold longer) --
        # the match's, or in a room the room's
        tab.client.invite_wait = lambda name: 120 if name == "Rival_Long_Name" else 0
        tab.tv_friends.selection_set("f:Rival_Long_Name")
        tab._set_friend_actions()
        self.screen("online friends, invite held back")
        tab.client.me["status"] = "room"
        tab._set_friend_actions()
        self.screen("online friends, room invite held back")
        tab.client.me["status"] = "idle"
        tab.client.invite_wait = lambda name: 0
        tab.tv_friends.selection_remove(*tab.tv_friends.selection())
        tab._set_friend_actions()
        tab.on_event({"t": "invited", "invite": "i1", "kind": "room", "from": RIVAL, "room": {"name": "Room of Rival"}})
        self.screen("online friend's invite")
        tab.hide_bar()
        tab.on_event({"t": "invited", "invite": "i2", "kind": "room", "from": RIVAL,
                      "room": {"name": "Friday Night Community", "private": True}})
        self.screen("online friend's invite, private room")
        tab.hide_bar()
        tab.on_event({"t": "invited", "invite": "i3", "kind": "casual", "from": RIVAL,
                      "wish": {"side": 0, "stage": "s33"},
                      "ping": {"ms": 321, "kind": "estimate", "known": True, "path": "relay"}})
        self.screen("online friend's invite, casual with wishes")
        tab.hide_bar()
        # this player's room (tk_rooms.py): the row under the rooms list, the code in its field, the next match; the
        # Create room and Room settings windows (withdrawn)
        tab.nb.select(0)
        tab.client.me["status"] = "room"
        tab.client.my_room, tab.client.room_code = MY_ROOM, "ABCD-EFGH-JKMN"
        tab.on_event({"t": "room", "room": MY_ROOM})
        tab.rooms_ui.copy_code()
        self.screen("online my room")
        tab.client.my_room = dict(MY_ROOM, playing=[], next={"at": time.time() + 8, "players": ["x0", "x1"]})
        tab.on_event({"t": "room", "room": tab.client.my_room})
        self.screen("online my room, next match")
        # the host of a password room: the wrong passwords line (and, below, the Room settings window with Turn away
        # the guessers)
        tab.client.my_room = dict(MY_ROOM, lock="password", guesses={"wrong": 1999, "networks": 1999, "barred": 99,
                                                                     "busy": True})
        tab.on_event({"t": "room", "room": tab.client.my_room})
        self.screen("online my room, wrong passwords")
        saved = tab.new_window

        def hidden(parent):
            w = tk.Toplevel(parent)
            w.withdraw()
            return w
        tab.new_window = hidden
        tab.rooms_ui.create()
        self.screen("create room window", tab.rooms_ui.window)
        tab.rooms_ui.settings()
        self.screen("room settings window", tab.rooms_ui.window)
        tab.rooms_ui.close_window()
        tab.new_window = saved
        tab.client.me["status"] = "idle"
        tab.client.my_room = tab.client.room_code = None
        tab.rooms_ui.refresh()
        # tournaments (tk_tour.py): the list, a bracket, the call card -- with the Friends page emptied first, so that
        # its own (known, German) width does not hide what this page needs
        tab.client.friend_list = {"max": 100, "friends": [], "incoming": [], "outgoing": []}
        tab.on_event({"t": "friends"})
        tab.nb.select(tab.tours_page)
        tab.tours.rows, tab.tours.selected, tab.tours.detail = [TOUR], TOUR["id"], TOUR
        tab.tours.render_list()
        tab.tours.select_set("L1-1")
        self.screen("online tournaments")
        tab.tours.on_event(TOUR_CALL)
        self.screen("online tournament call")
        tab.tours.call = None
        tab.hide_bar()
        # a player who may not create tournaments: the launcher's own line where Create... would be
        tab.tours.can_create, tab.tours.listed, tab.tours.create_hint = False, True, ""
        tab.tours.render_list()
        self.screen("online tournaments, not a host")
        tab.tours.can_create = True
        tab.tours.render_list()
        # the Stats page (tk_stats.py): big totals, every fighter with the longest numbers a column gets
        tab.nb.select(tab.stats_page)
        self.app.update()                     # (showing the page asks the server: this fake one has no stats)
        keys = [f["key"] for f in tab.table.fighters]
        tab.stats.data = {"made": time.time(), "accounts": 1234567, "players": 1234567, "matches": 12345678,
                          "ranked": 12345678, "matches_24h": 123456, "players_24h": 123456,
                          "fighters": [{"char": k, "ranked": [123456, 99999, 9], "casual": [1234567, 999999, 9]}
                                       for k in keys]}
        for mode in ("all", "ranked", "casual"):
            tab.stats.mode_var.set(mode)
            tab.stats.fill()
            self.screen(f"online stats ({mode})")

    def _direct(self, tab):
        """The Play by IP window (tk_direct.py, withdrawn) through a fake controller: idle, the not-built guard,
        hosting with the longest address, port, firewall and turned-away lines, a joining error, every status and
        reason key, and a result with Play again and Leave."""
        from t5lobby import tk_direct
        saved = (tab.new_window, tab.direct_play_factory, tab._build_info, tab.fw_status)
        name = _LONG[0]
        launcher_exe = "C:\\Games\\T5DR Online\\T5DR Online.exe"
        tab.new_window = hidden_window
        tab.direct_play_factory = DirectPlay
        w = None
        try:
            w = tk_direct.open_window(tab)
            self.screen("play by IP window", w.window)
            w.do_host()                         # the game is not built in the walk's folder: the tab's own sentence
            self.screen("play by IP window, not built", w.window)
            tab._build_info = lambda: (types.SimpleNamespace(build_id="b1"), None)
            w.do_host()
            play = w.play
            # the host's lines with the longest values they can get: an address with a port, every port key, both
            # programs behind the firewall, a six-digit count of strangers turned away
            tab.fw_status = types.SimpleNamespace(state="blocked", blocked=("game", "launcher"), programs={},
                                                  paths={"launcher": launcher_exe})
            base = {"lan_ip": "192.168.100.200", "tcp": 65535, "udp": 65535, "strangers": 999999}
            for ports, extra in (("off", {}), ("none", {}), ("open", {"public_ip": "203.255.255.255",
                                                                       "tcp_ext": 65534}),
                                 ("open_noaddr", {}), ("working", {}), ("shared", {})):
                play.info = dict(base, ports=ports, **extra)
                w.repaint(force=True)
                self.screen(f"play by IP window, hosting (ports {ports})", w.window)
            tab.fw_status = types.SimpleNamespace(state="ask", blocked=(), programs={"game": "ask", "launcher": "ask"},
                                                  paths={"launcher": launcher_exe})
            play.status = ("host_candidate", {"name": name})
            w.repaint(force=True)
            self.screen("play by IP window, hosting (firewall asks, a friend connecting)", w.window)
            play.stop()
            tab.fw_status = None
            # joining: the remembered-address field with the longest address, then the host cannot be reached
            w.addr_var.set("255.255.255.255:65535")
            w.do_join()
            play = w.play
            self.screen("play by IP window, joining", w.window)
            play.state, play.status = "ended", ("unreachable", {"port": 65535})
            w.repaint(force=True)
            self.screen("play by IP window, joining error", w.window)
            # every status and reason key once, with the longest parameters
            params = {"name": name, "ms": 9999, "delay": 99, "mine": 99, "theirs": 99, "port": 65535}
            for key in tk_direct.STATUS:
                if key.startswith("result") or key.startswith("again"):
                    state = "result"
                elif key in ("starting", "measuring", "opening"):
                    state = "starting"
                elif key.startswith("playing"):
                    state = "playing"
                elif key in ("host_wait", "host_candidate"):
                    state = "hosting"
                elif key == "join_connecting":
                    state = "connecting"
                else:
                    state = "ended"
                w.role = "host" if key in ("host_wait", "host_candidate", "udp_host", "stopped", "host_timeout",
                                           "port_tcp_busy") else "join"
                play.state, play.status, play.info = state, (key, dict(params)), {}
                w.repaint(force=True)
                self.screen(f"play by IP window, {key}", w.window)
            # a result with both buttons (Play again and Leave) enabled
            w.role = "join"
            play.state, play.status, play.info = "result", ("result_won", dict(params)), {"again": True}
            w._voted = False
            w.repaint(force=True)
            if "disabled" in w.again_button.state() or "disabled" in w.leave_button.state():
                self.cut[("play by IP window, result", "buttons", str(w.again_button), "")] = (1, 0, "Play again")
            self.screen("play by IP window, result", w.window)
        finally:
            if w is not None:
                w.close()
            tab.new_window, tab.direct_play_factory, tab._build_info, tab.fw_status = saved

    def _windows(self, d):
        """The Controls window (fake controllers), the problem report and the update offer: windows of their own,
        never shown."""
        app = self.app
        import test_controls_ui as tc
        dlg = tc.cu.ControlsDialog(app, tc.FakeSettings(d), sources=[tc.FakePad()], foreground=lambda: True,
                                   clock=tc.Clock(), thread=False, ask=lambda *a: True, game_running=lambda: False)
        dlg.top.withdraw()
        self.screen("controls window", dlg.top)
        self.cut[("controls window", "width", "", "")] = (dlg.top.winfo_reqwidth(), self.px(1040), "")
        dlg.editor.saved_text = dlg.editor.doc.render()
        dlg.close()
        # the keyboard chosen, a key being asked for (its own texts: layouts, scope, prompt, hint)
        kb = tc.FakePad(kind="keys1", key="keys1", name=i18n.t("Keyboard"), vid=0, pid=0)
        dlg = tc.cu.ControlsDialog(app, tc.FakeSettings(d), sources=[tc.FakePad(), kb], foreground=lambda: True,
                                   clock=tc.Clock(), thread=False, ask=lambda *a: True, game_running=lambda: False)
        dlg.top.withdraw()
        dlg.poller.step(dlg.poller.clock())
        dlg.pump()
        dlg._choose("keys1")
        dlg.begin(["1+2"])
        self.screen("controls window, keyboard", dlg.top)
        self.cut[("controls window, keyboard", "width", "", "")] = (dlg.top.winfo_reqwidth(), self.px(1040), "")
        dlg.cap_stop()
        dlg.editor.saved_text = dlg.editor.doc.render()
        dlg.close()
        from test_problem_report import fake_context
        import problem_report_ui as report_ui
        ctx = fake_context(d, build_exit=0)
        rd = report_ui.ReportDialog(app, lambda: ctx, os.path.join(d, "Desktop"), reveal=lambda p: None,
                                    issues_url="https://example.org/issues", log=lambda m: None, visible=False)
        self.screen("report window", rd.top)
        self.cut[("report window", "width", "", "")] = (rd.top.winfo_reqwidth(), self.px(800), "")
        # Every new report hint and both send prompts need the same language/scale
        # walk as the ordinary form. Detection and Send themselves have unit tests.
        rd.close()
        sender = types.SimpleNamespace(probe=lambda: None)       # no connection, Send stays visible
        rd = report_ui.ReportDialog(app, lambda: ctx, os.path.join(d, "Desktop"), visible=False, sender=sender)
        rd.status_var.set(i18n.t("Please write one sentence about what happened, in any language. "
                                 "Press Send again to send it without."))
        self.screen("report window, empty note", rd.top)
        self.cut[("report window, empty note", "width", "", "")] = (rd.top.winfo_reqwidth(), self.px(800), "")
        rd.close()
        for kind, stop in report_ui.report.KNOWN_STOPS.items():
            with mock.patch.object(report_ui.report, "known_stop", return_value=stop):
                rd = report_ui.ReportDialog(app, lambda: ctx, os.path.join(d, "Desktop"), visible=False, sender=sender)
            if stop.needs_note:
                rd.status_var.set(i18n.t("Please describe what happened before sending this report."))
            name = "report window, " + kind
            self.screen(name, rd.top)
            self.cut[(name, "width", "", "")] = (rd.top.winfo_reqwidth(), self.px(800), "")
            rd.close()
        # 'Check my problem' with every finding it has (problem_check.py), and with none
        import problem_check as pcheck
        import problem_check_ui as check_ui
        os.makedirs(os.path.join(d, "logs"), exist_ok=True)
        with open(os.path.join(d, "build.log"), "w", encoding="utf-8") as f:
            f.write("PARAM.SFO: T / NPUB30009 / version 01.01\n# exit code 2\n")
        with open(os.path.join(d, "logs", "game-1.log"), "w", encoding="utf-8") as f:
            f.write("[DIALOG] The installed game data is corrupted.\n[gpu] adapter: NVIDIA GeForce GT 730 (vendor 10DE, "
                    "4096 MB, feature level 11_0, resource binding tier 1, dedicated)\n")
        blocked = lambda exe: types.SimpleNamespace(state="blocked", blocked=["game"])      # noqa: E731
        facts = {"cores": 2, "logical": 4, "wine": "Wine 9.0 (Proton)"}
        found = pcheck.check_build(d) + pcheck.check_game_log(d) + pcheck.check_firewall(d, blocked)
        found += pcheck.check_pc(facts)
        for name, items in (("check window", found), ("check window, nothing found", [])):
            cd = check_ui.CheckDialog(app, d, report=lambda: None, visible=False, facts=facts, fw=blocked)
            cd.findings, cd.error = items, None
            cd.show()
            self.screen(name, cd.top)
            cd.close()
        for p in (os.path.join(d, "build.log"), os.path.join(d, "logs", "game-1.log")):
            remove_when_free(p)
        import updater
        up = updater.Updater(app)
        cancel_timers(app)
        up.release = {"version": "9.9.9", "zip": {"size": 92_300_000}, "page": "https://github.com/x/y",
                      "notes": "- something", "published": "2026-10-20", "code_id": None}
        with mock.patch.object(updater, "busy_reason", return_value="The game is running. Close it first, then update."):
            up.offer()
        up.win.withdraw()
        self.screen("update window", up.win)
        up.win.destroy()


class Nothing:
    """A yardstick with nothing cut off: compare(walk, NOTHING) is everything `walk` has cut off."""
    cut = {}


NOTHING = Nothing()


def compare(walk, english=NOTHING):
    """What `walk` has cut off that the English walk at the same scale has not (or clearly less); without an
    English walk, everything it has cut off."""
    out = []
    for key, (need, have, text) in sorted(walk.cut.items()):
        screen, kind, w, col = key
        base = english.cut.get(key)
        if kind == "width":
            if need > max(have, base[0] if base else 0) + 4:
                out.append(f"{screen}: {need} px wide, the window has {have} (English {base[0] if base else '?'})")
        elif base is None or need > base[0] + 6:
            out.append(f"{screen}: {kind} {need} > {have} px {w[-40:]} {col} {text[:60]!r}")
    return sorted(set(out))


def main(argv):
    langs = [a for a in argv if a in LANGS] or list(LANGS)
    scales = [int(argv[argv.index("--scale") + 1])] if "--scale" in argv else SCALES
    hidden = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--without-font"]
    bad = 0
    for scale in scales:
        english = Walk("en", scale, hidden).run()
        for lang in langs:
            t0 = time.time()
            w = english if lang == "en" else Walk(lang, scale, hidden).run()
            lines = compare(w, NOTHING if lang == "en" else english) + [f"missing text: {m!r}" for m in w.missing] + [
                f"{s}: English left: {e}" for s, e in w.english.items() if e] + [f"on screen: {s}" for s in w.shown]
            print(f"{lang} {scale} %: {len(lines)} problems ({time.time() - t0:.1f} s)")
            for x in lines:
                print("   ", x)
            bad += len(lines)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
