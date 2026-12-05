"""Play by IP window (docs/ONLINE.md "Play by IP"): one friend hosts, the other types the host's address.

No account and no lobby server; casual only and nothing is reported anywhere. The window is a thin view over one
controller (`direct_play.DirectPlay`, DESIGN_P1 3.2): the controller owns the sockets, the router ports, the session
and the MatchDriver; the window turns its state, status and reason keys into sentences and its buttons into calls.

    w = open_window(tab)      # the one window of the Online tab (tab.direct); opened again = brought forward

Rules kept here:
- Tk only on the Tk thread: one `after` timer calls `play.tick()` every POLL_MS and repaints when something
  changed; the timer is cancelled in close().
- Core code gives keys and parameters; every sentence below is a literal t() call. Nothing the other PC sent is
  shown except its name, checked again with proto.valid_name. Numbers are checked to be plain numbers.
- The other PC's address is shown only in this window, never through tab.status().
- The controller comes from tab.direct_play_factory (tests, the layout walk, screenshots) or, when that is None,
  from direct_play.DirectPlay, imported inside make_play() only.
"""
import ipaddress
import math
import os
import re
import tkinter as tk
from tkinter import ttk

from . import proto
from .i18n import t
from .theme import C

POLL_MS = 100
DEFAULT_TCP = 7810                     # the host's setup port when nothing overrides it (PROTOCOL 2)
DEFAULT_UDP = 7811
ADDR_RE = re.compile(r"^[0-9.:]{7,21}$")          # what may come back from online.json "direct_last"
BUSY_STATES = ("hosting", "connecting", "opening", "starting", "playing", "result")
CANCEL_STATES = ("hosting", "connecting", "opening", "starting")    # Stop hosting / Cancel
MATCH_STATES = ("starting", "playing", "result")  # closing the window there asks first (Escape, the X button)
AGAIN_KEYS = ("result_won", "result_lost", "result_draw", "again_offer")   # a confirmed result: Play again offered
# status / reason keys shown in the error colour
ERROR_KEYS = frozenset((
    "host_timeout", "left", "closed", "lost", "timeout", "restart", "unreachable", "no_answer", "version", "build",
    "busy", "later", "udp", "udp_host", "bad_setup", "protocol", "bad_address", "ipv6", "port_tcp_busy",
    "port_udp_busy", "game_failed", "result_void", "result_void_conn"))


def _log(text):
    try:
        from .tk_tab import _launcher_log   # (late: tk_tab imports this module through tk_views)
        _launcher_log(text)
    except Exception:   # noqa: BLE001 -- logging must never break the window
        pass


# ---------------------------------------------------------------------------- values from the controller
def _num(v, top=100000):
    """A plain non-negative number as an int, else None (never a bool, NaN, a string, ...)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if v < 0 or v > top:
        return None
    return int(round(v))


def _port(v):
    n = _num(v, 65535)
    return n if n else None


def _ipv4(v):
    """A dotted IPv4 address as text, else None."""
    if not isinstance(v, str) or len(v) > 15:
        return None
    try:
        return str(ipaddress.IPv4Address(v))
    except ValueError:
        return None


def address_text(ip, port, default_port=DEFAULT_TCP):
    """What a friend types: `ip`, or `ip:port` when the port is not the default one. None when `ip` is not an
    IPv4 address."""
    ip = _ipv4(ip)
    if ip is None:
        return None
    port = _port(port)
    return ip if port in (None, default_port) else f"{ip}:{port}"


def remembered(value):
    """online.json "direct_last" when it looks like an address a player typed, else "" (a damaged value)."""
    return value if isinstance(value, str) and ADDR_RE.fullmatch(value) else ""


class _P:
    """The parameters of a status key, each checked: name (validated, else the fallback), ms, delay, mine,
    theirs, port."""

    def __init__(self, params, fallback_name):
        params = params if isinstance(params, dict) else {}
        name = params.get("name")
        self.name = name if proto.valid_name(name) else fallback_name
        self.ms = _num(params.get("ms", params.get("rtt_ms")))
        self.delay = _num(params.get("delay"), 100)
        self.mine = _num(params.get("mine"), 99)
        self.theirs = _num(params.get("theirs"), 99)
        self.port = _port(params.get("port"))


def _score(p):
    return p.mine is not None and p.theirs is not None


# One literal sentence per key (DESIGN_P1 7, PROTOCOL 6). A key the window does not know shows UNKNOWN.
STATUS = {
    "idle": lambda p: t("Host a match, or type your friend's address and press Join."),
    "host_wait": lambda p: t("Waiting for your friend. Tell them your address."),
    "host_candidate": lambda p: t("{name} is connecting...", name=p.name),
    "join_connecting": lambda p: t("Connecting to the host..."),
    "opening": lambda p: t("Connected to {name}. Opening the game connection...", name=p.name),
    "measuring": lambda p: t("Measuring the connection to {name}...", name=p.name),
    "starting": lambda p: (
        t("Starting the match against {name}: ping {ms} ms, input delay {delay} frames.", name=p.name, ms=p.ms,
          delay=p.delay) if p.ms is not None and p.delay is not None
        else t("Starting the match against {name}...", name=p.name)),
    "playing": lambda p: t("Playing against {name}.", name=p.name),
    "playing_nolink": lambda p: t("Playing against {name}. The launchers lost their connection: the match goes on, "
                                  "but Play again will not be offered.", name=p.name),
    "result_wait": lambda p: t("Match over. Waiting for the result..."),
    "result_won": lambda p: (t("You won {mine}-{theirs} against {name}.", mine=p.mine, theirs=p.theirs, name=p.name)
                             if _score(p) else t("You won against {name}.", name=p.name)),
    "result_lost": lambda p: (t("You lost {mine}-{theirs} against {name}.", mine=p.mine, theirs=p.theirs,
                                name=p.name) if _score(p) else t("You lost against {name}.", name=p.name)),
    "result_draw": lambda p: t("Draw against {name}.", name=p.name),
    "result_void": lambda p: t("The match against {name} did not count: the two games did not agree.", name=p.name),
    "result_void_conn": lambda p: t("The match against {name} did not count: the connection between the games "
                                    "failed.", name=p.name),
    "result_quit_them": lambda p: t("{name} left the match.", name=p.name),
    "result_quit_me": lambda p: t("You left the match."),
    "again_wait": lambda p: t("Waiting for {name} to play again...", name=p.name),
    "again_offer": lambda p: t("{name} wants to play again.", name=p.name),
    "ended": lambda p: t("The session is over."),
    # reasons (the session or the attempt ended)
    "stopped": lambda p: t("Hosting stopped."),
    "host_timeout": lambda p: t("Nobody joined for 30 minutes. Hosting stopped and the ports are closed again."),
    "left_me": lambda p: t("You left. The session is over."),
    "left": lambda p: t("{name} left. The session is over.", name=p.name),
    "closed": lambda p: t("{name} closed the game. The session is over.", name=p.name),
    "lost": lambda p: t("The connection to the other PC was lost."),
    "timeout": lambda p: t("Nobody pressed Play again. To play on, press Host and Join again."),
    "restart": lambda p: t("The game cannot continue this session. To play on, press Host and Join again."),
    "unreachable": lambda p: t("Could not reach the host. Check the address, and that the host pressed Host and "
                               "opened TCP port {port}.", port=p.port or DEFAULT_TCP),
    "no_answer": lambda p: t("The other PC answered, but not like a T5DR Online host."),
    "version": lambda p: t("The other launcher is a different version. Both players need the same version of "
                           "T5DR Online."),
    "build": lambda p: t("The two game builds differ. Both players need the same version of T5DR Online and the "
                         "same game."),
    "busy": lambda p: t("The host is busy with another player. Try again in a moment."),
    "later": lambda p: t("The host could not connect to this PC twice. Wait a minute, then try again."),
    "udp": lambda p: t("The host answered, but its UDP port {port} is not open. The host must open UDP {port} too.",
                       port=p.port or DEFAULT_UDP),
    "udp_host": lambda p: t("{name} reached you, but UDP port {port} did not get through. Check that UDP {port} is "
                            "forwarded to this PC.", name=p.name, port=p.port or DEFAULT_UDP),
    "bad_setup": lambda p: t("The other PC sent something this version does not understand. Both players need the "
                             "same version."),
    "protocol": lambda p: t("The other PC sent something this version does not understand. Both players need the "
                            "same version."),
    "bad_address": lambda p: t("Type the host's address in numbers, like 203.0.113.5 or 203.0.113.5:7810."),
    "ipv6": lambda p: t("IPv6 addresses do not work here. Ask the host for an IPv4 address."),
    "port_tcp_busy": lambda p: t("TCP port {port} is in use on this PC. Close the other program and press Host "
                                 "again.", port=p.port or DEFAULT_TCP),
    "port_udp_busy": lambda p: t("UDP port {port} is in use on this PC. Close the other program and try again.",
                                 port=p.port or DEFAULT_UDP),
    "game_failed": lambda p: t("The game did not start."),
}
UNKNOWN = lambda p: t("Play by IP stopped. Press Host or Join again.")   # noqa: E731


def status_text(key, params=None, fallback_name="?"):
    """The sentence for a status or reason key with its checked parameters."""
    fn = STATUS.get(key) if isinstance(key, str) else None
    return (fn or UNKNOWN)(_P(params, fallback_name))


def ports_text(info):
    """The host's port line from the controller's info (ports key, tcp, udp, lan_ip, public_ip), or ""."""
    info = info if isinstance(info, dict) else {}
    key = info.get("ports")
    tcp = _port(info.get("tcp")) or DEFAULT_TCP
    udp = _port(info.get("udp")) or DEFAULT_UDP
    lan = _ipv4(info.get("lan_ip"))
    if key == "working":
        return t("Asking your router to open the ports...")
    if key == "open":
        addr = address_text(info.get("public_ip"), info.get("tcp_ext", tcp))
        if addr:
            return t("Your router opened the ports. Your friend types: {address}", address=addr)
        return t("Your router opened the ports. Read your public address from the router's status page.")
    if key == "open_noaddr":
        return t("Your router opened the ports. Read your public address from the router's status page.")
    if key in ("partial", "none"):
        if lan:
            return t("Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in the "
                     "router.", tcp=tcp, udp=udp, lan=lan)
        return t("Your router did not open the ports. Forward TCP {tcp} and UDP {udp} to this PC in the router.",
                 tcp=tcp, udp=udp)
    if key == "off":
        if lan:
            return t("Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC ({lan}) in "
                     "the router.", tcp=tcp, udp=udp, lan=lan)
        return t("Router ports are turned off in Settings. Forward TCP {tcp} and UDP {udp} to this PC in the "
                 "router.", tcp=tcp, udp=udp)
    if key == "shared":
        return t("Your internet provider gives you no public IPv4 address of your own (DS-Lite or CGNAT). Friends "
                 "outside your home probably cannot connect to this PC. Let your friend host.")
    return ""


def lan_text(info):
    """The home network line: what a friend in the same home types, or ""."""
    info = info if isinstance(info, dict) else {}
    addr = address_text(info.get("lan_ip"), info.get("tcp"))
    return t("In the same home network your friend types: {lan}", lan=addr) if addr else ""


def firewall_text(tab):
    """The firewall line while Windows Firewall blocks the game or the launcher, or would ask about them."""
    st = getattr(tab, "fw_status", None)
    state = getattr(st, "state", None)
    if state not in ("blocked", "ask"):
        return ""
    if state == "blocked":
        who = list(getattr(st, "blocked", None) or ())
    else:
        progs = getattr(st, "programs", None) or {}
        who = [k for k in ("game", "launcher") if isinstance(progs, dict) and progs.get(k) == "ask"]
    names = []
    for w in who:
        if w == "game":
            try:
                path = tab._game_exe()
            except Exception:   # noqa: BLE001
                path = ""
            names.append(os.path.basename(path or "") or "t5dr.exe")
        elif w == "launcher":
            path = (getattr(st, "paths", None) or {}).get("launcher") or ""
            names.append(os.path.basename(path) or "T5DR Online.exe")
    if not names:
        return ""
    program = ", ".join(names)
    if state == "blocked":
        return t("Windows Firewall blocks {program}. Your friend cannot connect until you allow it for this network.",
                 program=program)
    return t("Windows Firewall will ask about {program}. Choose Allow, or your friend cannot connect.",
             program=program)


# ---------------------------------------------------------------------------- the controller
def make_play(tab, **kw):
    """The controller: tab.direct_play_factory(**kw) when set, else direct_play.DirectPlay(**kw)."""
    factory = getattr(tab, "direct_play_factory", None)
    if factory is not None:
        return factory(**kw)
    from . import direct_play         # (here, not at the top: the window works without it in tests)
    return direct_play.DirectPlay(**kw)


def open_window(tab):
    """The Play by IP window of the Online tab `tab` (tab.direct); a second call brings it forward."""
    w = getattr(tab, "direct", None)
    if w is not None and w.alive():
        try:
            if w.window.state() == "iconic":
                w.window.deiconify()
            w.window.lift()
            w.addr_entry.focus_set()
        except tk.TclError:
            pass
        return w
    tab.direct = DirectWindow(tab)
    return tab.direct


# ---------------------------------------------------------------------------- the window
class DirectWindow:
    def __init__(self, tab):
        self.tab = tab
        self.play = None                 # the controller, made at the first Host / Join that passes the guards
        self.role = None                 # "host" / "join": the last action of this window
        self._closed = False
        self._after = None
        self._note = None                # (text, error): a guard's answer, shown until the controller changes
        self._sig = None                 # what the last repaint showed
        self._voted = False              # Play again pressed for the result on screen
        view = tab.view
        px = self.px = view.px
        w = self.window = tab.new_window(tab.parent)
        w.title(t("Play by IP"))
        w.protocol("WM_DELETE_WINDOW", self.request_close)
        try:
            w.configure(bg=C["bg"])
        except tk.TclError:
            pass
        w.bind("<Escape>", lambda _e: self.request_close())
        w.bind("<Destroy>", self._destroyed)
        card = view.card(w, pad=18)
        card.pack(fill="both", expand=True, padx=px(10), pady=px(10))
        card.columnconfigure(0, weight=1)
        wrap = px(440)
        ttk.Label(card, text=t("Play by IP"), style="Card.H2.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(card, style="Card.Muted.TLabel", wraplength=wrap, justify="left", text=t(
            "Play a friend directly, with no account and no lobby server. Casual matches only; nothing is reported "
            "anywhere. One of you hosts, the other types the host's address.")).grid(
            row=1, column=0, sticky="w", pady=(px(4), px(12)))

        # host
        ttk.Label(card, text=t("Host").upper(), style="Card.Caps.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Label(card, style="Card.Muted.TLabel", wraplength=wrap, justify="left", text=t(
            "Only the host needs open ports: TCP {tcp} and UDP {udp}. The launcher asks your router to open them "
            "when Settings allow it.", tcp=DEFAULT_TCP, udp=DEFAULT_UDP)).grid(
            row=3, column=0, sticky="w", pady=(px(2), px(6)))
        hrow = view.body(card)
        hrow.grid(row=4, column=0, sticky="w")
        self.host_button = ttk.Button(hrow, text=t("Host"), style="Card.TButton", command=self.do_host)
        self.host_button.pack(side="left")
        self.stop_button = ttk.Button(hrow, text=t("Stop hosting"), style="Card.TButton", command=self.do_stop)
        self.stop_button.pack(side="left", padx=(px(8), 0))
        self.own_addr_var = tk.StringVar(w, value="")
        self.ports_var = tk.StringVar(w, value="")
        self.fw_var = tk.StringVar(w, value="")
        self.strangers_var = tk.StringVar(w, value="")
        ttk.Label(card, textvariable=self.own_addr_var, style="Card.Accent.TLabel", wraplength=wrap,
                  justify="left").grid(row=5, column=0, sticky="w", pady=(px(6), 0))
        ttk.Label(card, textvariable=self.ports_var, style="Card.TLabel", wraplength=wrap, justify="left").grid(
            row=6, column=0, sticky="w")
        ttk.Label(card, textvariable=self.fw_var, style="Card.warn.TLabel", wraplength=wrap, justify="left").grid(
            row=7, column=0, sticky="w")
        ttk.Label(card, textvariable=self.strangers_var, style="Card.Faint.TLabel", wraplength=wrap,
                  justify="left").grid(row=8, column=0, sticky="w")

        # join
        ttk.Label(card, text=t("Join").upper(), style="Card.Caps.TLabel").grid(row=9, column=0, sticky="w",
                                                                              pady=(px(14), 0))
        jrow = view.body(card)
        jrow.grid(row=10, column=0, sticky="we", pady=(px(4), 0))
        jrow.columnconfigure(1, weight=1)
        ttk.Label(jrow, text=t("Host's address:"), style="Card.Muted.TLabel").grid(row=0, column=0, sticky="w",
                                                                                  padx=(0, px(8)))
        self.addr_var = tk.StringVar(w, value=remembered(tab.cfg.get("direct_last")))
        self.addr_entry = ttk.Entry(jrow, textvariable=self.addr_var, style="Card.TEntry", width=24)
        self.addr_entry.grid(row=0, column=1, sticky="we")
        self.addr_entry.bind("<Return>", lambda _e: (self.do_join(), "break")[1])
        self.join_button = ttk.Button(jrow, text=t("Join"), style="Card.Accent.TButton", command=self.do_join)
        self.join_button.grid(row=0, column=2, padx=(px(8), 0))

        # status
        self.role_var = tk.StringVar(w, value="")
        self.status_var = tk.StringVar(w, value="")
        self.detail_var = tk.StringVar(w, value="")
        ttk.Label(card, textvariable=self.role_var, style="Card.Faint.TLabel").grid(row=11, column=0, sticky="w",
                                                                                   pady=(px(14), 0))
        self.status_label = ttk.Label(card, textvariable=self.status_var, style="Card.TLabel", wraplength=wrap,
                                      justify="left")
        self.status_label.grid(row=12, column=0, sticky="w")
        ttk.Label(card, textvariable=self.detail_var, style="Card.Muted.TLabel", wraplength=wrap,
                  justify="left").grid(row=13, column=0, sticky="w")

        bar = view.body(card)
        bar.grid(row=14, column=0, sticky="we", pady=(px(14), 0))
        self.close_button = ttk.Button(bar, text=t("Close"), style="Card.TButton", command=self.request_close)
        self.close_button.pack(side="right")
        self.leave_button = ttk.Button(bar, text=t("Leave"), style="Card.TButton", command=self.do_leave)
        self.leave_button.pack(side="right", padx=(0, px(8)))
        self.again_button = ttk.Button(bar, text=t("Play again"), style="Card.Accent.TButton",
                                       command=self.do_again)
        self.again_button.pack(side="right", padx=(0, px(8)))

        self.repaint()
        try:
            self.addr_entry.focus_set()
        except tk.TclError:
            pass
        self._after = w.after(POLL_MS, self._tick)

    # ------------------------------------------------------------------ state
    def alive(self):
        if self._closed:
            return False
        try:
            return bool(self.window.winfo_exists())
        except tk.TclError:
            return False

    @property
    def busy(self):
        play = self.play
        try:
            return bool(play is not None and play.busy)
        except Exception:   # noqa: BLE001
            return False

    def _state(self):
        play = self.play
        return getattr(play, "state", "idle") if play is not None else "idle"

    def _peer_fallback(self, info=None):
        """The other player's name for a sentence whose parameters have none (left, closed): the checked name the
        controller keeps for this session, else Player 2 / Player 1."""
        name = info.get("name") if isinstance(info, dict) else None
        if isinstance(name, str) and proto.valid_name(name):
            return name
        return t("Player 2") if self.role == "host" else t("Player 1")

    # ------------------------------------------------------------------ guards and the controller
    def _guard(self):
        """None when Host / Join may run, else the sentence that says why not."""
        tab = self.tab
        if tab.client is not None or getattr(tab, "_login_busy", False):
            # (a login still on its way counts: its driver would share the launcher's game with this one)
            return t("Log out of the lobby first. Play by IP works without a server.")
        build, err = tab._build_info()
        if build is None:
            return err or t("The game is not built.")
        if self._game_running():
            return t("A game is already running. Close it first.")
        return None

    def _game_running(self):
        g = getattr(self.tab.app, "game", None)
        if g is None:
            return False
        try:
            return bool(g.running())
        except Exception:   # noqa: BLE001 -- a status check must never stop the window
            return False

    def _launch(self, env):
        """Start the game for the controller's MatchDriver (a copy of OnlineTab._launch, without Tk calls: the
        driver may call it from its worker)."""
        import time
        app = self.tab.app
        g = getattr(app, "game", None)
        play = self.play
        own = getattr(getattr(play, "driver", None), "game", None) if play is not None else None
        if g is not None and g.running() and g is not own:
            g.stop()                        # an offline game is open: the match needs its own
            t_end = time.monotonic() + 5
            while g.running() and time.monotonic() < t_end:
                time.sleep(0.1)
            if g.running():
                return None
        return app.start_game(env)

    def _controller_kw(self, build):
        tab = self.tab
        from .match_driver import game_files
        settings = getattr(tab.app, "settings", None)
        if settings is None:
            settings = {}
        out = getattr(settings, "out_dir", None) or os.getcwd()
        name = tab.name_var.get().strip()
        caps = []
        if tab._game_can_pick():
            caps.append("pick")
        if tab._game_has_auto_skip_intro():
            caps.append("skip_intro")
        ingame = tab._game_has_ingame_ui()
        if ingame:
            caps.append("ingame_ui")
        return dict(build=build, name=name if proto.valid_name(name) else "", char=tab._char_key(),
                    table=tab.table, launch=self._launch, workdir=os.path.join(out, "logs", "direct"),
                    settings=settings, game_files=game_files(out), caps=tuple(caps),
                    mode=tab.cfg.get("game_mode", "auto"), ingame_rematch=ingame,
                    ingame_labels=tab._ingame_labels(),
                    always_left=lambda: bool((getattr(tab.app, "settings", None) or {}).get("always_left")),
                    screen_side=lambda: (getattr(tab.app, "settings", None) or {}).get("screen_side", "dealt"),
                    driver_hook=getattr(tab, "direct_driver_hook", None),
                    test_inbound=getattr(tab, "direct_test_inbound", None))

    def _fresh_play(self):
        """A new controller for this Host / Join (the old one, idle or ended, is closed first). None + a note when
        the guards say no or the controller cannot be made."""
        msg = self._guard()
        if msg is not None:
            self._say(msg, error=True)
            return None
        build, _err = self.tab._build_info()
        old, self.play = self.play, None
        if old is not None:
            try:
                old.close(wait=0.5)
            except Exception as e:   # noqa: BLE001
                _log(f"play by IP: closing the old controller: {e!r}")
        try:
            self.play = make_play(self.tab, **self._controller_kw(build))
        except Exception as e:   # noqa: BLE001 -- e.g. a launcher without direct_play
            _log(f"play by IP: no controller: {e!r}")
            self._say(t("Play by IP is not available in this launcher."), error=True)
            return None
        return self.play

    # ------------------------------------------------------------------ buttons
    def do_host(self):
        if not self.alive() or self.busy:
            return
        play = self._fresh_play()
        if play is None:
            return
        self.role = "host"
        self._note = None
        self._voted = False
        self.tab.check_firewall(force=True)
        try:
            play.host()
        except Exception as e:   # noqa: BLE001
            _log(f"play by IP: host() failed: {e!r}")
            self._say(UNKNOWN(None), error=True)
        self.repaint(force=True)

    def do_join(self):
        if not self.alive() or self.busy:
            return
        text = self.addr_var.get().strip()
        if not text:
            self._say(status_text("bad_address"), error=True)
            return
        play = self._fresh_play()
        if play is None:
            return
        self.role = "join"
        self._note = None
        self._voted = False
        try:
            play.join(text)
        except Exception as e:   # noqa: BLE001
            _log(f"play by IP: join() failed: {e!r}")
            self._say(UNKNOWN(None), error=True)
        self.repaint(force=True)

    def do_stop(self):
        if self.play is not None and self._state() in CANCEL_STATES:
            self._call("stop")

    def do_leave(self):
        if self.play is not None and self._state() in ("playing", "result"):
            self._call("stop")

    def do_again(self):
        if self.play is None or self._voted or not self._again_offered():
            return
        self._voted = True
        self._call("play_again")

    def _call(self, what):
        try:
            getattr(self.play, what)()
        except Exception as e:   # noqa: BLE001
            _log(f"play by IP: {what}() failed: {e!r}")
        self.repaint(force=True)

    def _again_offered(self):
        play = self.play
        if play is None or self._state() != "result":
            return False
        key = (getattr(play, "status", None) or ("", {}))[0]
        info = getattr(play, "info", None) or {}
        return key in AGAIN_KEYS and info.get("again", True) is not False

    # ------------------------------------------------------------------ the timer and the picture
    def _say(self, text, error=False):
        self._note = (text, error)
        self.repaint(force=True)

    def _tick(self):
        if self._after is not None:          # (called directly: never two timers)
            try:
                self.window.after_cancel(self._after)
            except (tk.TclError, ValueError):
                pass
            self._after = None
        if not self.alive():
            return
        changed = False
        if self.play is not None:
            try:
                changed = bool(self.play.tick())
            except Exception as e:   # noqa: BLE001 -- one bad tick must not stop the timer
                _log(f"play by IP: tick failed: {e!r}")
                changed = True
        if changed:
            self._note = None
        self._remember()
        self.repaint(force=changed)
        if self.alive():
            try:
                self._after = self.window.after(POLL_MS, self._tick)
            except tk.TclError:
                self._after = None

    def _remember(self):
        """The address of a join that reached the host goes into online.json "direct_last"."""
        play = self.play
        if play is None or self.role != "join":
            return
        addr = (getattr(play, "info", None) or {}).get("address")
        if remembered(addr) and self.tab.cfg.get("direct_last") != addr:
            self.tab.cfg["direct_last"] = addr
            self.tab._save_cfg()

    def repaint(self, force=False):
        if not self.alive():
            return
        play = self.play
        state = self._state()
        status = getattr(play, "status", None) if play is not None else None
        if not isinstance(status, tuple) or len(status) != 2:
            status = ("idle", {})
        info = getattr(play, "info", None) if play is not None else None
        info = info if isinstance(info, dict) else {}
        fw = firewall_text(self.tab) if self.role == "host" and state in BUSY_STATES else ""
        if state != "result":
            self._voted = False             # (a vote belongs to the result on screen)
        sig = (state, repr(status), repr(sorted(info.items(), key=lambda kv: str(kv[0]))), fw, self._note,
               self._voted, self.role)
        if sig == self._sig and not force:
            return
        self._sig = sig
        try:
            self._paint(state, status, info, fw)
        except tk.TclError:
            pass

    def _paint(self, state, status, info, fw):
        busy = state in BUSY_STATES
        hosting = self.role == "host" and state == "hosting"
        if self._note is not None:
            text, error = self._note
        else:
            key, params = status
            text, error = status_text(key, params, self._peer_fallback(info)), key in ERROR_KEYS
        self.status_var.set(text)
        self.status_label.configure(style="Card.error.TLabel" if error else "Card.TLabel")
        detail = info.get("detail")
        self.detail_var.set(detail if isinstance(detail, str) and len(detail) <= 400 else "")
        if busy and self.role == "host":
            self.role_var.set(t("You are the host (player 1)."))
        elif busy and self.role == "join":
            self.role_var.set(t("You are joining (player 2)."))
        else:
            self.role_var.set("")
        self.own_addr_var.set(lan_text(info) if hosting else "")
        self.ports_var.set(ports_text(info) if hosting else "")
        self.fw_var.set(fw)
        n = _num(info.get("strangers"), 10 ** 6)
        self.strangers_var.set(t("Other connections turned away: {count}", count=n) if hosting and n else "")
        on, off = ["!disabled"], ["disabled"]
        self.host_button.state(off if busy else on)
        self.join_button.state(off if busy else on)
        self.addr_entry.state(off if busy else on)
        self.stop_button.configure(text=t("Stop hosting") if state == "hosting" else t("Cancel"))
        self.stop_button.state(on if state in CANCEL_STATES else off)
        self.leave_button.state(on if state in ("playing", "result") else off)
        self.again_button.state(on if self._again_offered() and not self._voted else off)

    # ------------------------------------------------------------------ closing
    def request_close(self):
        """Escape and the window's X: closes; in a match it asks first (the game closes for both)."""
        if not self.alive():
            return
        if self.busy and self._state() in MATCH_STATES:
            if not self.tab.ask_yes_no(t("Play by IP"), t("Leave the match? Your game closes and the session ends "
                                                          "for both of you."), parent=self.window):
                return
        self.close()

    def _destroyed(self, e):
        if e.widget is self.window and not self._closed:
            self.close(destroy=False)

    def close(self, destroy=True):
        """Stops everything this window owns (the controller: hosting, the session, its game, the router ports)
        and destroys the window. Safe in every state and twice."""
        if self._closed:
            return
        self._closed = True
        if self._after is not None:
            try:
                self.window.after_cancel(self._after)
            except (tk.TclError, ValueError):
                pass
            self._after = None
        play, self.play = self.play, None
        if play is not None:
            try:
                play.close()
            except Exception as e:   # noqa: BLE001 -- closing must always finish
                _log(f"play by IP: close failed: {e!r}")
        if getattr(self.tab, "direct", None) is self:
            self.tab.direct = None
        if destroy:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
