"""The launcher's Online tab (tkinter): accounts, lobby, ranked play, leaderboard, profiles.

It implements the contract of launcher/online.py:

    OnlineTab(parent, app)   app.settings, app.game_state(), app.start_game(env) -> GameRun|None,
                             app.game, app.set_status(text) (optional)
    .on_show() / .on_close()

launcher/online.py imports it (see that file). Matches run through
t5lobby.match_driver.MatchDriver: the game starts by itself when a match is found,
its result is reported by itself, rematches continue in the running game.

Per-user settings (server, name, character, and the remembered login -- a token from
the server, never the password) live in %APPDATA%\\T5DROnline\\online.json (or
$T5_ONLINE_DIR), outside the program folder.

The Server box lists the servers from servers.json (lobby/servers.json from the release, plus
servers.json in that same per-user folder); anything else can be typed as host:port,
host:port#FINGERPRINT (self-signed TLS, pinned) or tls://host:port. "Host for friends" runs a
lobby server on this PC (t5lobby.server.host) and points the Server box at it; the router is only
asked to forward ports when "Open router ports" is ticked.

Tekken 6 style extras: a match found in the queue shows only the ping at first (accept or decline
within 15 s; the opponent's name comes after both accepted), "Strict" limits ranked matchmaking to
+-150 rating points, the result bar can block the opponent, a ranked set locks the character, the
lag check ("ping X ms should mean about Y frames behind, it was Z") appears after a match with a
way to leave without penalty, and a message from the server's admin shows in the status bar.

Friends (docs/ONLINE.md "Friends and invites", accounts on a server that has them): the Friends page lists them with who is
online / in a match / offline, sends and answers requests, removes, and invites a friend to a casual match or to
this player's room; an invite from a friend comes up like a challenge, Accept (A) starts it with one click.

Discord Rich Presence (optional, launcher Settings, off by default): t5lobby.discord_rpc shows "In lobby",
"Searching ranked" or "In match: Jin vs Kazuya (Ranked, Set 1-0)" with a timer in the player's Discord status,
through the Discord app on this PC; without Discord running it does nothing.

Chime and taskbar flash (notify.py, launcher Settings, on by default): when a match asks for Accept, someone challenges
the player (1.1.7), someone joins the player's room, a community room's turn comes, a friend invites, a tournament set
is ready or the opponent asks for a rematch -- and the player is elsewhere (another program in front, the launcher
minimized, another tab) -- a short chime plays and the launcher's taskbar button flashes until the window is in
front. Once per event. A found match and a tournament set default to the game's own "Get ready for the next battle!"
(announcer.py, Settings "notify_sound": announcer / beep / own WAV / off), read from the player's unpacked game.
Challenges and invites have a separate "notify_challenge_sound" choice: New challenger (default) / chime / own WAV /
off. Its announcer line is "A new challenger!", read from the player's own game; unavailable lines use the chime.

Firewall hint (docs/TROUBLESHOOTING.md "The firewall blocks the game"): a read-only look at Windows Firewall's rules
for the exact t5dr.exe the launcher starts and for the launcher itself (t5lobby.fwcheck, on a worker thread when the tab
is shown and after matches), and what matches showed (this PC's UDP never reached the lobby server, or a game on the
direct path heard nothing at all from its opponent), put one short line with "How to fix" (the TROUBLESHOOTING
section on the web) under the tab. Nothing is ever changed and no administrator rights are asked for.

Ranked sets (docs/RANKED.md "Ranked sets"): a ranked set is best of 3 and rated once at its end. One label
shows where it stands ("Set 1-0 -- game 2 of 3", t5lobby.sets.status_text); between two games the bar
counts down to the next game (it starts by itself) and offers "Leave set" (a loss); the set's result and
its one rating change come with set_end (t5lobby.sets.result_text).

Tournaments (docs/TOURNAMENTS.md, tk_tour.py): a Tournaments page (list, sign-up, check-in, the bracket, the
organizer's buttons) and the card "Your tournament set is ready" with Accept (A); the set itself plays like a set
above.

    python -m t5lobby.tk_tab --server 127.0.0.1:7781     # standalone window, stub game (testing)
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
import weakref
import tkinter as tk
from tkinter import filedialog, ttk

from . import chat, coexist, discord_rpc, fighters, fwcheck, lag, notify, padmap, padnav, proto, ranks, servers, sets
from .buildid import BuildInfo
from .client import LobbyClient
from .editions import edition_note
from .i18n import N_, stamp, t, translate_message
from .match_driver import MatchDriver, fps_from_logs, game_files, game_supports_pick, game_supports_rules, \
    game_supports_life150, game_supports_ingame_ui, game_supports_auto_skip, ingame_rematch_wanted, \
    game_supports_auto_skip_intro, game_supports_records
from .proto import DEFAULT_PORT, LobbyError
from . import theme, tk_casual, tk_challenges, tk_rooms, tk_rules, tk_spectate, tk_tour, tk_views, tklist, winfront
from . import tk_costume, tk_forget, tk_search
from .tk_private_chat import PrivateChat
from .ranks import record_label as _record


def _rate(wins, games):
    """Win rate in whole percent (0 for no games)."""
    return round(100 * wins / games) if games else 0


AVAILABLE = True
DEFAULT_SERVER = f"127.0.0.1:{DEFAULT_PORT}"
# What the server's codes mean, in English; shown through _word() (t() on the text, the code itself if unknown).
STATUS_TEXT = {"idle": N_("in lobby"), "room": N_("in a room"), "queue": N_("searching"), "match": N_("matching"),
               "playing": N_("playing")}
ROOM_STATE_TEXT = {"open": N_("open"), "full": N_("full"), "playing": N_("playing")}
RESULT_TEXT = {"confirmed": N_("Result confirmed"), "onesided": N_("Result recorded (your opponent did not report)"),
               "forfeit": N_("Match decided by forfeit"), "resolved": N_("Result decided by the games' state"),
               "disputed": N_("You and your opponent reported different results -- not counted"),
               "void": N_("No result"), "training": N_("Training fight over -- nothing is counted")}
RESULT_WORD = {"confirmed": N_("confirmed"), "onesided": N_("one-sided"), "forfeit": N_("forfeit"),
               "resolved": N_("resolved"), "disputed": N_("disputed"), "void": N_("void"), "training": N_("training")}
OUTCOME_WORD = {"win": N_("win"), "loss": N_("loss"), "draw": N_("draw")}
REASON_TEXT = {"desync": N_("the two games went out of sync"), "too_short": N_("too short to count"),
               "disputed": N_("the reports disagreed"), "crash": N_("a game crashed"),
               "early_quit": N_("left right away"),
               "quit": N_("a player left"), "disconnect": N_("a player lost the connection"),
               "connection": N_("the connection between the games failed"), "no_report": N_("a player did not report"),
               "both_left": N_("both players left"), "timeout": N_("no result in time"),
               "crash_repeat": N_("repeated crashes count as losses"), "early_quit_repeat": N_("repeated early quits"),
               "no_report_repeat": N_("repeated missing reports"), "score_mismatch": N_("scores differed"),
               "no_result": N_("the fight ended without a winner"),
               # 1.1.9: the next game of a ranked set, left before its fight began (a crash, a closed launcher)
               "set_restart": N_("played again: a player was away"),
               "no_return": N_("a player did not come back in time")}
CANCEL_TEXT = {"declined": N_("Match declined."), "ready_timeout": N_("Nobody accepted in time."),
               "opponent_left": N_("Your opponent left."),
               "udp_unreachable": N_("No UDP connection to the lobby server (firewall?)."),
               "no_connection": N_("Could not connect the two PCs, not even through the relay."),
               "relay_full": N_("The lobby server's relay is full; try again in a moment."),
               "organizer": N_("The organizer decided the set."),
               "set_restart": N_("A player was away; the set's game starts again.")}
CHALLENGE_TEXT = {"declined": N_("Challenge declined."), "cancelled": N_("Challenge cancelled."),
                  "expired": N_("Challenge expired."), "withdrawn": N_("Challenge withdrawn: a match started.")}
# A friend's state in the Friends list: the lobby status when online (STATUS_TEXT), else these.
FRIEND_STATE_TEXT = {"in_match": N_("in a match"), "offline": N_("offline")}
# ... and, when they cannot be invited for a reason of their side, that reason instead (the presence icon still
# says online or in a match).
FRIEND_INVITE_TEXT = {"update": N_("older launcher: no invites"), "version": N_("other version")}
PATH_TEXT = {"direct": N_("direct"), "lan": N_("local network"), "relay": N_("via the lobby server's relay")}
PAD_STALE_S = 1.0       # a controller press this old by the time the tab sees it (a dialog held the loop) is dropped
PAD_COOLDOWN_S = 0.6    # after a controller action the next one waits (A and B hit together do only one thing)
# A question's controller buttons (Accept (A) ...) take only presses made this long after it came up: a press meant
# for what was there before -- A for a search, a menu -- must not answer a challenge or an invite that popped up in
# the same moment (security review 2: a challenger or a friend could time one against a player using the pad).
BAR_ARM_S = 0.4
# The firewall hint's "How to fix": the TROUBLESHOOTING section in the public repository (tools/make_public_repo.py
# copies docs/TROUBLESHOOTING.md there; the release zip has the same file under docs\).
FW_HELP_URL = "https://github.com/TheWishin/T5DROnline/blob/main/TROUBLESHOOTING.md#the-firewall-blocks-the-game"
FW_CHECK_GAP_S = 30.0   # the firewall's rules are read again at most this often (tab shown, a match ended)
CHALLENGE_CHIME_S = 60.0  # the same challenger rings (chime + flash) at most this often (_notify_event)


def _word(table, key):
    """The text for a code the server sent: translated when it is in `table`, else the code itself."""
    return t(table[key]) if key in table else str(key)


def lobby_error_text(e):
    """What a player reads for a failed lobby request: the server's (or client's) English message in the
    player's language when it is a known one, else as it came."""
    message = translate_message(e.msg or e.code)
    until = (getattr(e, "extra", None) or {}).get("muted_until")
    if isinstance(until, (int, float)) and not isinstance(until, bool) and 0 < until < 32503680000:
        try:
            deadline = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(until))
            message = t("Chat is muted until {until}.", until=deadline)
        except (OverflowError, OSError, ValueError):
            pass
    return t("Lobby: {message}", message=message)


class _ErrText(str):
    """A failure's text (what the status line shows) that also carries the LobbyError code, so a failure callback
    can tell a lost answer (timeout, disconnected) from a refusal."""
    code = None


def _work(results, key, fn, args):
    """Worker thread body for OnlineTab.call (a module function: it must not reference the tab)."""
    try:
        results.put((key, True, fn(*args)))
    except LobbyError as e:
        text = _ErrText(lobby_error_text(e))
        text.code = e.code
        results.put((key, False, text))
    except Exception as e:   # noqa: BLE001 -- shown to the player, not swallowed
        results.put((key, False, t("Lobby error: {error}", error=e)))


def _fw_work(q, check, exe):
    """Worker thread body for OnlineTab.check_firewall (a module function: it must not reference the tab)."""
    try:
        st = check(exe)
    except Exception as e:      # noqa: BLE001 -- a hint must never break the tab
        st = fwcheck.Status("unknown", detail=f"{type(e).__name__}: {e}")
    q.put(st)


def online_dir():
    """Private to this install when started by RecompLauncher, otherwise per user."""
    if os.environ.get("RECOMPLAUNCHER_DATA"):
        return os.environ["RECOMPLAUNCHER_DATA"]
    d = os.environ.get("T5_ONLINE_DIR")
    if not d:
        base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
        d = os.path.join(base, "T5DROnline")
    return d


def rank_text(p, plates=False):
    """The RANK cell of a list. With the game's rank plates in the row (plates=True) only what the plate does
    not say: a placement, a provisional rank."""
    if p.get("guest"):
        return t("guest")
    if plates and ranks.display_name(p):
        if p.get("placement"):
            n, k = p["placement"]
            return t("placement {done}/{total}", done=n, total=k)
        return t("(provisional)") if p.get("provisional") else ""
    return ranks.label(p)


def _ping_cell(ms, measured=False):
    """The Ping column: "~85 ms" for an estimate, "85 ms" once measured in a match together, "" when unknown."""
    if ms is None:
        return ""
    return f"{ms:.0f} ms" if measured else f"~{ms:.0f} ms"


ping_text = tk_views.ping_text      # (the bar's line for a ping before a match: tk_views, which the cards share)


def _list_ping(client, p, me):
    """(ms, measured) of a lobby list entry: LobbyClient.ping_to; a stand-in client without it: the old sum of both
    round trips to the lobby server."""
    fn = getattr(client, "ping_to", None)
    if fn is not None:
        return fn(p)
    if p.get("rtt") is None or (me and p.get("id") == me.get("id")):
        return None, False
    return p["rtt"] + (getattr(client, "server_rtt", None) or 0.0), False


def _event_ping(client, ev, who="from"):
    """The ping of a challenge / invite / found match: LobbyClient.ping_info, else the server's own."""
    fn = getattr(client, "ping_info", None)
    return fn(ev, who) if fn is not None else (ev or {}).get("ping")


def _reselect(tv):
    """After an in-place update: tell the list's selection handlers again (the selected row may have changed)."""
    if tv.selection():
        tv.event_generate("<<TreeviewSelect>>")


def _controls_path_for(settings):
    """The controls.ini the game will read (docs/controls.ini), for the controller buttons. Takes the
    launcher's settings only, never the launcher itself: the pad thread calls this, and no Tk object
    may be reachable from it."""
    try:
        env = settings.env_overrides()
    except Exception:       # noqa: BLE001 -- a settings object without it: the process environment only
        env = {}
    return padmap.find_controls_ini(getattr(settings, "out_dir", None), env)


class OnlineTab:
    def __init__(self, parent, app, detector=None):
        self.app = app
        self.parent = parent
        self._closed = False
        self._after = None
        self.client = None
        self._chat_pending = None
        self.driver = None
        self.coexist = detector if detector is not None else coexist.Detector()
        self._outside_unqueue = None
        self.ui_q = queue.Queue()        # callables to run on the Tk thread
        self.results_q = queue.Queue()   # (key, ok, value) from worker threads (see call())
        self._callbacks = {}
        self._cb_seq = 0
        self.table = fighters.table()
        self.recomp_data = os.environ.get("RECOMPLAUNCHER_DATA")
        self.cfg_path = os.path.join(online_dir(), "online.json")
        self.cfg = self._load_cfg()
        self.user_dir = os.path.dirname(self.cfg_path)
        self.server_list, problems = servers.load(self.user_dir)
        self.host_proc = None            # "Host for friends": the lobby server process
        self.host_info = None
        self.host_args = []              # extra arguments for it (tests)
        self.match = None                # match_found event
        self.challenge = None            # pending incoming challenge (its id)
        self.challenge_ev = None         # ... and its `challenged` event (the card: who, the ping)
        self.last_result = None
        self.profile_name = None
        self._auto_tried = False
        self._relogin_at = None          # monotonic time of the next try of the saved login after a lost connection
        self._relogin_until = 0.0        # ... tried until then (a server restart takes seconds, an outage longer)
        self._relogin_n = 0
        self._login_busy = False         # a login is on its way (no automatic one beside it)
        self._kicked = False             # removed by the server (ban, kick): no automatic login after that
        self._pending_search = None      # "ranked" / "quick": the launcher's --search, started after the saved login
        self.ask_string = theme.ask_string           # dialogs (tests replace them)
        self.ask_yes_no = theme.ask_yes_no
        self.new_window = tk.Toplevel                # the tab's own windows (tests make hidden ones)
        self.bring_forward = winfront.raise_window    # the launcher's window to the front (tests replace it)
        self._fronted = None                          # what it last came forward for (once per match / question)
        self.bring_game_forward = winfront.raise_game_window   # the game's window to the front (tests replace it)
        self._game_fronted = None                     # the match the game's window last came forward for
        # chime + taskbar flash (notify.py; tests set fake hooks); and what is new in this player's room
        self.notifier = notify.Notifier(enabled=self._notify_enabled, away=self._notify_away,
                                        flash=self._notify_flash, log=_launcher_log, voice=self._notify_voice,
                                        challenge=self._notify_challenge)
        self.room_watch = notify.RoomWatch()
        self._challenge_rung = {}        # challenger's name (lower case) -> notifier clock of the last chime for them
        self.codes_window = None
        self.ready_deadline = None       # monotonic time the ready check ends (accepting is still possible)
        self.ready_sent = False          # we accepted: waiting for the opponent
        self.set_locked = False          # a ranked set is running: the character cannot change
        self.rematch_bar = None          # (text, opponent name) while the "Rematch?" bar is up
        self.lag = None                  # the last lag_check event
        self.set_bar = None              # (set info, my slot, monotonic end of the countdown) between two games of a set
        self.blocks_window = None        # the "Blocked players..." dialog
        self.blocks_list = None
        self.mutes_window = None
        self.pad = None                  # padnav.PadNav once the tab has been shown (controller buttons)
        self.pad_visible = self._tab_viewable      # tests replace it (their window is withdrawn)
        self.invite = None               # an invite from a friend waiting for this player's answer (the `invited` event)
        self.outgoing_invite = None      # this player's own invite waiting for the friend's answer
        self.friend_rows = {}            # Friends page row id -> friend / request
        self.presence = None             # discord_rpc.DiscordPresence while Rich Presence is on
        self.discord_paths = None        # where the Discord app listens (None: its usual pipes; tests: a fake one)
        self._presence_last = None
        self._presence_key = None
        self._presence_t0 = None
        self._match_info = None          # the running match for Rich Presence: ranked, slot, fighters, set
        self.bar_pad = {}                # controller button -> command of the bar button it presses
        self.bar_spec = []               # (button, text, controller button) of the bar's buttons
        self._pad_gen = -1
        self._pad_until = 0.0            # no controller action before this (pad clock)
        self.spec = tk_spectate.Spectating(self)   # watching live matches (docs/SPECTATE.md)
        self.rooms_ui = tk_rooms.RoomsUI(self)     # private and community rooms (docs/ONLINE.md "Rooms")
        self.casual = tk_casual.CasualUI(self)     # side and stage by choice (docs/ONLINE.md "Sides and stages by choice")
        self.chal = tk_challenges.ChallengesUI(self)   # open challenges, input delay, list order (docs/ONLINE.md)
        self._bar_t = -1e9               # when the question bar's buttons last changed (pad clock): BAR_ARM_S
        self.tours = tk_tour.TourController(self)    # tournaments: the page, the calls (docs/TOURNAMENTS.md)
        self.search = tk_search.SearchOptions(self)  # search options, area, language (docs/ONLINE.md)
        self.forget = tk_forget.ForgetUI(self)       # "Remove my data" (docs/ONLINE.md)
        # Play by IP (tk_direct.py, docs/ONLINE.md "Play by IP"): its window, and hooks for tests / e2e / the layout
        # walk (the controller factory, the MatchDriver hook, an inbound firewall stand-in for the UDP opening)
        self.direct = None
        self.direct_driver_hook = None
        self.direct_play_factory = None
        self.direct_test_inbound = None
        self._cfg_removed = False                     # online.json was removed there: not written again until a login
        self.fw_check = fwcheck.check    # the read-only firewall check (tests replace it)
        self.fw_status = None            # fwcheck.Status of the last check (None: not checked yet)
        self.fw_seen = None              # what a match showed: "udp" (no UDP to the server) / "no_peer" (nothing arrived)
        self.fw_dismissed = ""           # the hint text the player dismissed (a new text shows again)
        self.fw_q = queue.Queue()        # results of the worker thread
        self._fw_busy = False
        self._fw_checked = -1e9
        self._build_ui()
        self._after = self.parent.after(100, self._poll)

    # ------------------------------------------------------------------ settings
    def _load_cfg(self):
        paths = [self.cfg_path]
        if not os.environ.get("RECOMPLAUNCHER_DATA"):
            # Older launchers kept it next to launcher.json. A managed copy only imports by consent.
            paths.append(os.path.join(os.path.dirname(getattr(self.app.settings, "path", "") or os.getcwd()),
                                      "online.json"))
        for path in paths:
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    return d
            except (OSError, ValueError):
                continue
        return {}

    def _save_cfg(self):
        if getattr(self, "_cfg_removed", False):
            return                       # "Remove my data" took online.json away: nothing is written before a login
        self.cfg["server"] = self.server_var.get().strip()
        self.cfg["name"] = self.name_var.get().strip()
        self.cfg["char"] = self._char_key()
        self.cfg["life"] = tk_rules.parse_life(self.life_var.get())     # health handicap (casual), tk_rules.py
        self.cfg["remember"] = bool(self.remember_var.get())
        self.cfg["strict"] = bool(self.strict_var.get())
        self.cfg["pad"] = bool(self.pad_var.get())
        self.cfg["fingerprint"] = self.fp_var.get().strip()
        try:
            os.makedirs(os.path.dirname(self.cfg_path), exist_ok=True)
            tmp = self.cfg_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, indent=1)
            os.replace(tmp, self.cfg_path)
        except OSError:
            pass

    def _server_key(self):
        return self.server_var.get().strip().lower() or DEFAULT_SERVER

    def _saved_session(self):
        s = (self.cfg.get("sessions") or {}).get(self._server_key())
        return s if isinstance(s, dict) and s.get("token") else None

    def _remember_session(self, name, token, server_key=None):
        server_key = server_key or self._server_key()
        sessions = self.cfg.setdefault("sessions", {})
        if token:
            sessions[server_key] = {"name": name, "token": token, "saved": time.time()}
        else:
            sessions.pop(server_key, None)
        self._save_cfg()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        """The tab's state (Tk variables); the widgets come from tk_views.OnlineView (the look: theme.py)."""
        default = servers.default_entry(self.server_list)
        self.server_var = tk.StringVar(value=self.cfg.get("server") or (default.name if default else DEFAULT_SERVER))
        self.name_var = tk.StringVar(value=self.cfg.get("name") or self.app.settings.get("nickname") or "")
        self.pw_var = tk.StringVar()
        self.remember_var = tk.IntVar(value=1 if self.cfg.get("remember", True) else 0)
        self.fp_var = tk.StringVar(value=self.cfg.get("fingerprint", ""))
        self.map_var = tk.BooleanVar(value=False)
        self.me_var = tk.StringVar(value=t("Not connected. Ranked needs an account; guests play casual matches."))
        self.hint_var = tk.StringVar(value=t("Passwords are only sent to servers on this PC / your network, or "
                                             "over an encrypted (TLS) connection."))
        self.char_var = tk.StringVar(value=self.table.fighter_name(self.cfg.get("char") or fighters.RANDOM))
        self.life_var = tk_rules.life_var(self.cfg)
        self.strict_var = tk.IntVar(value=1 if self.cfg.get("strict") else 0)
        self.bar_text = tk.StringVar()
        self.match_var = tk.StringVar(value="")
        # A ranked set's score ("Set 1-0, game 2 of 3"): shown as a tag on the match cards when set
        # (empty: the cards say "game N" from the server's set info by themselves).
        self.set_var = tk.StringVar(value="")
        self.chat_var = tk.StringVar()
        self.prof_title = tk.StringVar(value=t("Select a player and choose Profile, or double-click a player in the "
                                              "leaderboard."))
        self.prof_text = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="")
        self.notice_var = tk.StringVar(value="")          # a message from the server's admin, until it ends
        self.coexist_var = tk.StringVar(value="")
        self.fw_hint_var = tk.StringVar(value="")         # the firewall hint (empty: hidden)
        # controller: A / Cross accepts, B / Circle declines (padnav.py, docs/ONLINE.md)
        self.pad_var = tk.IntVar(value=1 if self.cfg.get("pad", True) else 0)
        self.pad_info_var = tk.StringVar(value="")
        # friends (the Friends page of tk_views)
        self.friend_name_var = tk.StringVar(value="")
        self.friends_note_var = tk.StringVar(value="")
        self.friends_count_var = tk.StringVar(value="")
        self.requests_count_var = tk.StringVar(value="")
        self.private_chat = PrivateChat(self)
        self.view = tk_views.OnlineView(self)
        self._set_account_view(False)

    def _set_account_view(self, logged_in):
        self.view.set_logged_in(logged_in)

    launcher_log = staticmethod(lambda text: _launcher_log(text))

    def _set_actions(self):
        me = self.client.me if self.client and self.client.connected else None
        st = (me or {}).get("status")
        guest = (me or {}).get("guest", True)
        preparing = bool(getattr(self.driver, "_practice_wait", None))
        busy = self.match is not None or (self.driver is not None and self.driver.ticket is not None) or \
            self.set_bar is not None or preparing
        on = {
            "quick": me and st == "idle" and not busy,
            "ranked": me and st == "idle" and not busy and not guest,
            "cancel": me and (st == "queue" or preparing),
            "room": me and st == "idle" and not busy,
            "join": me and st == "idle" and not busy,
            "leave": me and st == "room" and not busy,
            "challenge": me and st in ("idle", "queue") and not busy,
        }
        on.update(self.rooms_ui.set_actions(me, st, busy))
        for k, b in self.actions.items():
            b.configure(state="normal" if on.get(k) else "disabled")
        self.spec.set_actions(busy)
        self.casual.refresh()
        self.chal.refresh()
        connected = self.client is not None
        for b in (self.b_guest, self.b_login, self.b_register, self.b_forgot):
            b.configure(state="disabled" if connected else "normal")
        self.b_logout.configure(state="normal" if connected else "disabled")
        for b in (self.b_passwd, self.b_codes):
            b.configure(state="normal" if me and not guest else "disabled")
        self.char_cb.configure(state="disabled" if self.set_locked else "readonly")
        tk_costume.sync(self)                        # (its ranked costume number on the button)
        self.strict_check.configure(state="normal" if me and not guest else "disabled")
        self._set_friend_actions()
        self.private_chat.refresh()
        self._pad_relabel()
        self.view.refresh()

    def _show_me(self):
        c = self.client
        if not c or not c.me:
            return
        me = c.me
        if me["guest"]:
            parts = [t("{name} (guest, casual matches only)", name=me["name"]),
                     t("{record} this session", record=_record(me["record"]))]
        else:
            parts = [me["name"], rank_text(me), t("rating {rating}", rating=me["rating"]), _record(me["record"])]
            if me.get("main"):
                parts.append(t("main {character}", character=self.table.fighter_name(me["main"])))
        parts.append(t("server ping {ms} ms", ms=f"{c.server_rtt or 0:.0f}"))
        if c.tls:
            parts.append(t("encrypted"))
        self.me_var.set(" -- ".join(parts))

    def status(self, text, error=False):
        """One line for the player; error=True also puts it on the red banner, with what to do."""
        text = proto.scrub_addresses(str(text))       # no IP address in anything the player reads
        self.status_var.set(text)
        self.view.status_changed(text, error)
        if hasattr(self.app, "set_status"):
            try:
                # the server's notice stays in the launcher's status bar whatever else is said
                self.app.set_status(text + ("   " + t("[Server: {notice}]", notice=self.notice_var.get())
                                            if self.notice_var.get() else ""))
            except Exception:
                pass

    def _show_notice(self):
        """The server admin's message(s), or nothing."""
        texts = self.client.active_notices() if self.client else []
        line = "  |  ".join(translate_message(text) for text in texts)
        if line != self.notice_var.get():
            self.notice_var.set(line)
            if line and hasattr(self.app, "set_status"):
                try:
                    self.app.set_status(t("Server notice: {notice}", notice=line))
                except Exception:
                    pass

    def show_bar(self, text, buttons):
        """buttons: (label, command) or (label, command, controller button): 'cross' / 'circle' is the
        controller button that presses it, and its name is added to the label while a pad is plugged in."""
        self.bar_text.set(text)
        for w in self.bar_buttons.winfo_children():
            w.destroy()
        self.bar_spec = []
        self.bar_pad = {}
        per_row = 3                 # (a rematch bar has up to five buttons with the opponent's name: two rows)
        for i, item in enumerate(buttons):
            label, cmd = item[0], item[1]
            pad = item[2] if len(item) > 2 else None
            b = ttk.Button(self.bar_buttons, text=self._pad_label(label, pad), command=cmd,
                           style=self.view.bar_button_style(label, pad))
            b.grid(row=i // per_row, column=i % per_row, sticky="w", padx=(0, self.view.px(8)),
                   pady=(self.view.px(6) if i >= per_row else 0, 0))
            self.bar_spec.append((b, label, pad))
            if pad:
                self.bar_pad[pad] = cmd
        if self.bar_pad:
            self._bar_t = (self.pad.clock if self.pad is not None else time.monotonic)()
        self.view.show_bar()
        self._pad_relabel()

    def hide_bar(self):
        self.bar_pad = {}
        self.bar_spec = []
        self.view.hide_bar()
        self._pad_relabel()

    def chat_line(self, text, sender=None, badge="", mentioned=False):
        """A line in the lobby chat. `sender`: the player who wrote it -- their name in bold in their own colour
        (yours in the accent colour) above their lines, again whenever another sender comes between; None: a line of
        the launcher or the server, muted (tk_views draws the tags)."""
        if sender is not None and self._is_muted(sender):
            return
        log = self.chat_log
        log.configure(state="normal")
        try:
            if sender is None:
                log.insert("end", text + "\n", ("chat_sys",))
                self._chat_last = None
            else:
                me = (getattr(self.client, "me", None) or {}).get("name") if self.client is not None else None
                content_tag = self._mute_content_tag(sender)
                header = (sender, badge == "dev")
                if header != getattr(self, "_chat_last", None):
                    mine = bool(me) and sender.casefold() == str(me).casefold()
                    tags = ("chat_head", self.view.chat_name_tag(sender, mine), content_tag)
                    log.insert("end", sender, tags)
                    if badge == "dev":
                        log.insert("end", "  \u25c6 " + t("DEV"), ("chat_head", "chat_dev", content_tag))
                    if not mine:
                        action_tag = "mute_action_" + sender.lower().encode("utf-8").hex()
                        log.tag_configure(action_tag, underline=True)
                        log.tag_bind(action_tag, "<Button-1>", lambda _e, name=sender: self.toggle_mute(name))
                        log.insert("end", "  [" + t("Mute") + "]", (action_tag, content_tag))
                    log.insert("end", "\n", tags)
                    self._chat_last = header
                tags = ("chat_msg", "chat_mention", content_tag) if mentioned else ("chat_msg", content_tag)
                log.insert("end", text + "\n", tags)
            log.see("end")
        finally:
            log.configure(state="disabled")

    def _char_key(self):
        name = self.char_var.get()
        for f in self.table.fighters:
            if f["name"] == name:
                return f["key"]
        return fighters.RANDOM

    # ------------------------------------------------------------------ background calls
    def call(self, fn, *args, then=None, fail=None):
        """Run a (blocking) client call on a worker thread; `then(result)` / `fail()` and errors (to
        the status line) are handled on the Tk thread. The worker never holds a reference to the tab
        or any Tk object: if it dropped the last one, Tcl would be torn down from the wrong thread."""
        self._cb_seq += 1
        key = self._cb_seq
        self._callbacks[key] = (then, fail)
        threading.Thread(target=_work, args=(self.results_q, key, fn, args), daemon=True).start()

    def _poll(self):
        if self._closed:
            return
        # A caller may request a poll before the scheduled one runs. Keep just
        # one timer, so on_close can cancel every pending poll before Tk teardown.
        if self._after is not None:
            try:
                self.parent.after_cancel(self._after)
            except (tk.TclError, ValueError):
                pass
            self._after = None
        try:
            alive = bool(self.parent.winfo_exists()) and bool(self.view.box.winfo_exists())
        except tk.TclError:
            alive = False
        if not alive:
            return                                  # the tab's widgets are gone (the launcher closed or rebuilt it)
        try:
            while True:
                self.ui_q.get_nowait()()
        except queue.Empty:
            pass
        def client_events():
            c = self.client
            if c is not None and not self._closed:
                try:
                    while self.client is c:         # ("disconnected" drops the client: its queue is done)
                        ev = c.events.get_nowait()
                        self.spec.before_event(ev)   # release spectator ownership before a match can launch
                        if self.driver is not None:
                            self.driver.on_event(ev)
                        self.on_event(ev)
                        self.casual.after_event(ev)
                except queue.Empty:
                    pass
                # A successful leave clears my_room locally. Creating and leaving
                # between broadcasts can produce no lobby delta at all.
                if self.client is c and c.my_room is None:
                    self.room_watch.reset()

        self._coexist_tick()
        client_events()
        # A completed watch request must see any ready check/challenge already in
        # the event queue before its callback is allowed to start a game.
        try:
            while True:
                key, ok, value = self.results_q.get_nowait()
                then, fail = self._callbacks.pop(key, (None, None))
                if ok:
                    if then:
                        then(value)
                else:
                    self._last_call_error = value     # a failure callback may ask which error it was
                    self.status(value, error=True)
                    if fail:
                        fail()
                self._set_actions()
        except queue.Empty:
            pass
        # Requests can complete while callbacks are being handled. Drain their
        # events before the UI exposes a completed create/join, and forget a leave
        # completed by a callback even if no lobby broadcast will follow it.
        client_events()
        if self.driver is not None:
            for n in self.driver.poll():
                self.on_driver(n)
        try:
            while True:
                self._fw_result(self.fw_q.get_nowait())
        except queue.Empty:
            pass
        self._tick_ready()
        self._tick_set()
        self.tours.tick()
        self._invite_wait_tick()
        self._relogin_tick()
        pic = getattr(self.view, "profile_pic", None)
        if pic is not None:
            pic.upkeep()                 # this player's own profile picture (tk_profile_pic.py; throttled)
        self._presence_tick()
        self._show_notice()
        self._pad_tick()
        self.spec.poll()
        self._records_tick()
        self.rooms_ui.tick()
        self.view.tick()
        if not self._closed:
            try:
                self._after = self.parent.after(100, self._poll)
            except tk.TclError:
                pass

    # ------------------------------------------------------------------ other launchers on this PC
    def _coexist_note(self, refresh=True):
        opened = self.coexist.openrecomp_open() if refresh else self.coexist.window_open
        text = t("OpenRecomp-FGC is open: you can be online in one launcher at a time.") if opened else ""
        if self.coexist_var.get() != text:
            self.coexist_var.set(text)
        return opened

    def _game_elsewhere(self):
        """A t5dr.exe runs that is not this launcher's own: its match driver keeps its game open between matches
        (persistent game) and a spectator game is ours too -- those never stop or refuse a search (integration 1.2.1)."""
        if not self.coexist.game_running:
            return False
        drv = getattr(self, "driver", None)
        try:
            if drv is not None and drv.game_running():
                return False
        except Exception:
            pass
        if getattr(getattr(self, "spec", None), "active", False):
            return False
        return True

    def _coexist_tick(self):
        self.coexist.poll()
        self._coexist_note(refresh=False)
        c = self.client
        if not c or not c.connected or not c.me or c.me.get("status") != "queue":
            self._outside_unqueue = None
            return
        if not self._game_elsewhere() or self._outside_unqueue is c:
            return
        self._outside_unqueue = c
        reason = t("Search stopped because the game is running in another launcher. You are still logged in.")
        self.status(reason)

        def done(_reply):
            if self.client is c:
                self.status(reason)

        def failed():
            if self._outside_unqueue is c:
                self._outside_unqueue = None

        self.call(c.cancel_queue, then=done, fail=failed)

    # ------------------------------------------------------------------ the firewall hint
    def _game_exe(self):
        """The exact t5dr.exe the launcher starts (the app's game_exe(), else the build folder's)."""
        fn = getattr(self.app, "game_exe", None)
        if callable(fn):
            try:
                return fn()
            except Exception:   # noqa: BLE001
                pass
        return game_files(getattr(self.app.settings, "out_dir", "") or os.getcwd())[0]

    def check_firewall(self, force=False):
        """Read Windows Firewall's rules again (worker thread; at most every FW_CHECK_GAP_S unless forced)."""
        now = time.monotonic()
        if self._fw_busy or (not force and now - self._fw_checked < FW_CHECK_GAP_S):
            return
        if os.environ.get("T5_FW_CHECK", "1") == "0" and self.fw_check is fwcheck.check:
            return                          # (tests: never this PC's real firewall)
        self._fw_busy = True
        self._fw_checked = now
        threading.Thread(target=_fw_work, args=(self.fw_q, self.fw_check, self._game_exe()), daemon=True,
                         name="fwcheck").start()

    def _fw_result(self, st):
        self._fw_busy = False
        if st is None:
            return
        old = self.fw_status
        self.fw_status = st
        if old is None or (old.state, old.blocked) != (st.state, st.blocked):
            _launcher_log(f"firewall check: {st.state}, blocked {st.blocked or 'nothing'}, programs {st.programs}, "
                          f"network profile {st.profiles or 'unknown'} ({st.detail})")
        self._fw_update()

    def _fw_saw(self, what):
        """A match showed a firewall's work: `what` = "udp" (this PC's UDP never reached the lobby server) or
        "no_peer" (the game on the direct path heard nothing at all from its opponent)."""
        if self.fw_seen != what:
            self.fw_seen = what
            _launcher_log(f"firewall hint: a match showed {what}")
        self.check_firewall(force=True)
        self._fw_update()

    def fw_hint_text(self):
        st = self.fw_status
        if st is not None and st.state == "blocked" and st.blocked:
            names = []
            for who in st.blocked:
                path = self._game_exe() if who == "game" else (st.paths or {}).get(who) or ""
                names.append(os.path.basename(path) or who)
            return t("Windows Firewall blocks {program} on this network. Matches still connect, but some only "
                     "through a relay, with more lag.", program=", ".join(names))
        if self.fw_seen:
            return t("A firewall seems to block T5DR Online's network traffic on this PC.")
        return ""

    def _fw_update(self):
        text = self.fw_hint_text()
        if text and text == self.fw_dismissed:
            text = ""
        if text != self.fw_hint_var.get():
            self.fw_hint_var.set(text)

    def dismiss_fw_hint(self):
        self.fw_dismissed = self.fw_hint_text()
        self._fw_update()

    def open_fw_help(self):
        import webbrowser
        try:
            webbrowser.open(FW_HELP_URL)
        except Exception:       # noqa: BLE001 -- no browser on this PC
            pass

    # ------------------------------------------------------------------ login / account
    def _build_info(self):
        st = self.app.game_state()
        if not st.get("ok"):
            return None, st.get("text") or t("The game is not built.")
        if not BuildInfo.has_online(self.app.settings.out_dir):
            title = BuildInfo.game_title(self.app.settings.out_dir)
            if title and title != "NPUB30009":
                # 1.1.9: the European release builds and plays offline; the online modules know only the US one
                return None, t("This game is the European version ({title_id}): it plays offline only. Online play "
                               "needs the US version (NPUB30009) or the European Online edition.", title_id=title)
            # a macOS build without the online modules (online on a Mac is a test build for now)
            return None, t("This Mac build has no online play. For a test match: tools/build_game.py --macos-online "
                           "(docs/MACOS_ONLINE_TEST.md).")
        try:
            rel = "dev"
            try:
                import core   # the launcher's module, when we run inside it
                rel = core.release_info().get("version", "dev")
            except Exception:
                pass
            return BuildInfo.from_out_dir(self.app.settings.out_dir, rel), None
        except (OSError, ValueError) as e:
            return None, t("Cannot read the build's identity: {error}", error=e)

    def _new_client(self, server, build):
        spec = server
        server_key = server.strip().lower() or DEFAULT_SERVER
        tls = False
        fp = self.fp_var.get().strip() or None
        try:      # a servers.json entry by name, or host:port#FINGERPRINT / tls://host:port
            entry = servers.resolve(server, self.server_list)
        except ValueError:
            entry = None
        if entry is not None:
            spec, tls = entry.address, entry.tls == "ca"
            if entry.tls == "pin":
                fp = entry.fingerprint      # the entry's own pin wins over the "Server certificate" box
        elif spec.lower().startswith("tls://"):
            spec, tls = spec[6:], True
        c = LobbyClient(spec, build, tls=tls, tls_fingerprint=fp,
                        guest_mutes=(self.cfg.get("guest_mutes") or {}).get(server_key, []),
                        game_port=int(self.cfg.get("game_port", 0) or 0),
                        plain_passwords=bool(self.cfg.get("plain_passwords")), blind_ready=True,
                        ingame_pick=self._game_can_pick(),
                        # (a game with the in-game select also starts a fight with buttons=: the ranked costume)
                        ranked_costume=self._game_can_pick(),
                        match_rules=self._game_has_rules(),     # training rooms, the health handicap
                        life150=self._game_has_life150(),       # the handicap above 100 % (1.1.7)
                        ingame_rematch=self._game_has_ingame_ui(),
                        auto_skip_after_round=self._game_has_auto_skip(),
                        auto_skip_intro=self._game_has_auto_skip_intro(),
                        hud_records=self._game_has_records(),
                        sets=bool(self.cfg.get("sets", True)),   # online.json "sets": false: no ranked sets
                        # launcher Settings -> "Open the game's port on my router" (docs/NETPLAY.md)
                        port_mapping=bool(getattr(self.app, "settings", {}).get("router_ports", True)),
                        tournaments=True,
                        **self.spec.client_kw())
        # The server selector can change while login runs on its worker thread.
        c._guest_mutes_server_key = server_key
        self.spec.new_client(c)
        self.casual.new_client(c)
        self._record_pref = self._records_wanted()
        if hasattr(c, "set_record_prefs"):
            c.set_record_prefs(self._record_pref)
        # this PC's game speed from its last online match (the lobby warns / keeps slow PCs out of ranked);
        # before the first one, from the newest game log (offline play)
        try:
            c.perf_fps = float(self.cfg["last_fps"]) if self.cfg.get("last_fps") else None
        except (TypeError, ValueError):
            c.perf_fps = None
        if c.perf_fps is None:
            out = getattr(self.app.settings, "out_dir", os.getcwd())
            c.perf_fps = fps_from_logs(os.path.join(out, "logs"))
        # Wi-Fi, area, language: sent after the login to a server with search options (tk_search.py)
        self.search.refresh_wifi()
        c.netinfo = self.search.client_netinfo()
        return c

    def _game_can_pick(self):
        """This PC's game picks the characters on its own select screen (in-game select)."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return game_supports_pick(game_files(out))

    def _game_has_rules(self):
        """This PC's game can play training rooms (endless health) and the health handicap."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return game_supports_rules([os.path.join(out, "build", "cmake", "t5dr.exe"),
                                    os.path.join(out, "build", "cmake", "t5dr_game.dll")])

    def _game_has_life150(self):
        """This PC's game can play a health handicap above 100 % (up to 150; 1.1.7)."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return game_supports_life150([os.path.join(out, "build", "cmake", "t5dr.exe"),
                                      os.path.join(out, "build", "cmake", "t5dr_game.dll")])

    def _game_has_ingame_ui(self):
        """The rematch question in the game (1.2.0; on unless T5_INGAME_REMATCH=0): this PC's game can show it."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return ingame_rematch_wanted() and game_supports_ingame_ui(game_files(out))

    def _game_has_auto_skip(self):
        """The agreed after-round skip rule: this PC's game can play it (T5_AUTO_SKIP=0: never offered). Whether it
        is used is the player's own box ("Auto-skip replays and round endings", off by default) and the opponent's."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return os.environ.get("T5_AUTO_SKIP", "1").strip() != "0" and game_supports_auto_skip(game_files(out))

    def _game_has_records(self):
        """1.2.3: this PC's game writes both players' win records into its PLAYER DATA bar (server/records.py)."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return game_supports_records(game_files(out))

    def _records_wanted(self):
        """Settings -> "Show win records in matches" (on by default)."""
        s = getattr(self.app, "settings", None) or {}
        try:
            return s.get("hud_records", True) is not False
        except AttributeError:
            return True

    def _records_tick(self):
        """The setting changed: tell the server (it hides the records of both players of this player's matches)."""
        c = self.client
        want = self._records_wanted()
        if c is not None and want != getattr(self, "_record_pref", None) and hasattr(c, "set_record_prefs"):
            self._record_pref = want
            self.call(c.set_record_prefs, want)

    def _game_has_auto_skip_intro(self):
        """1.2.0: this PC's game skips the fighters' intros by the fight line's rule (no setting)."""
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        return game_supports_auto_skip_intro(game_files(out))

    def do_login(self, mode, session=None):
        if self._login_busy or self.client is not None:
            return
        d = getattr(self, "direct", None)
        if d is not None and d.busy:
            # a Play by IP session drives its own game: two drivers must never share the launcher's game
            if mode != "session":
                self.status(t("Play by IP is running. Leave it first, then log in."), error=True)
            return
        if mode != "session":
            self._relogin_at = None                 # the player logs in by hand
        self._kicked = False
        name, pw = self.name_var.get().strip(), self.pw_var.get()
        server = self.server_var.get().strip() or DEFAULT_SERVER
        server_key = server.lower()
        build, err = self._build_info()
        if build is None:
            self.status(err, error=True)
            return
        if mode in ("account", "register") and not pw:
            self.status(t("Enter a password (6 characters or more), or play as a guest."), error=True)
            return
        if mode == "register" and not self._confirm_password(pw):
            return
        # A confirmation dialog runs Tk's event loop: another login may finish or start there.
        if self._login_busy or self.client is not None:
            return
        remember = bool(self.remember_var.get())
        self._save_cfg()
        self.status(t("Connecting to {server}...", server=server))
        client = self._new_client(server, build)
        refused = {}                     # (set by the worker: the server said the saved login is no good)

        def work():
            w = client.connect()
            if mode == "guest":
                me = client.login_guest(name)
            elif mode == "account":
                me = client.login(name, pw, remember=remember)
            elif mode == "session":
                try:
                    me = client.login_session(session)
                except LobbyError as e:
                    refused["auth"] = e.code == proto.E_AUTH
                    raise
            else:
                me = client.register(name, pw, remember=remember)
            return w, me

        def done(r):
            self._login_busy = False
            self._relogin_at = None
            d = getattr(self, "direct", None)
            if d is not None and d.busy:
                # Play by IP started while this login was on its way: its driver owns the launcher's game, so this
                # login is dropped (two drivers must never share it; the saved login stays for later)
                try:
                    client.close()
                except Exception:  # noqa: BLE001 -- dropping a login never fails the tab
                    pass
                self._pending_search = None
                self.status(t("Play by IP is running. Leave it first, then log in."), error=True)
                return
            w, me = r
            self.client = client
            self._chat_pending = None
            self._cfg_removed = False                # (a login after "Remove my data": online.json again)
            # Later account actions must still refer to the server that accepted this login.
            self.server_var.set(server)
            self.pw_var.set("")
            self.name_var.set(me["name"])
            if mode in ("account", "register"):
                self._remember_session(me["name"], client.session if remember else None, server_key=server_key)
            self._make_driver()
            self._set_account_view(True)
            self._show_me()
            hint = t("Pick a character, then Ranked match (accounts) or Quick match.")
            if client.ingame_pick and "ingame_pick" in (w.get("features") or []):
                hint = t("Ranked match (accounts) or Quick match; then pick your fighter in the game (Select = "
                         "random). The character here is used when you do not pick in time.")
                if tk_costume.client_takes_it(client):
                    hint = t("Ranked: your fighter and costume from here. Quick match and casual: pick your fighter "
                             "in the game (the confirm button is the costume, Select = random); the fighter here is "
                             "used when you do not pick in time.")
            if w.get("motd"):
                hint = w["motd"]
                self.chat_line(hint)           # still reachable when short displays hide the play hint
            self.hint_var.set((t("Encrypted connection (TLS).") + " " if client.tls else "") + hint)
            self.status(t("In the lobby.") + (" " + t("(logged in with your saved login)")
                                              if mode == "session" else ""))
            self._set_actions()
            self.on_char()
            self.on_life()
            if client.recovery_codes:
                self.show_codes(client.recovery_codes, first=True)
            self._run_pending_search()

        def failed():
            self._login_busy = False
            self._pending_search = None             # (--search: the player sees why in the status line)
            # Only the server's "no" ends the saved login. A server that cannot be reached (restarting for an
            # update, an outage, no internet) leaves it: it works again once the server is back.
            if mode == "session" and refused.get("auth"):
                self._relogin_at = None
                self._remember_session(None, None, server_key=server_key)
                self.status(t("Your saved login has expired; log in with your password."))

        def work_guarded():
            try:
                return work()
            except Exception:
                client.close()
                raise
        self._login_busy = True
        self.call(work_guarded, then=done, fail=failed)

    def _confirm_password(self, pw):
        again = self.view.repeat_password()           # the "password again" field, if the player filled it
        if again is None:
            again = self.ask_string(t("Create account"), t("Type the password again:"), show="*", parent=self.parent)
        if again is None:
            return False
        if again != pw:
            self.status(t("The two passwords differ."), error=True)
            return False
        return True

    # A lost connection that the client could not resume (the server restarted -- an update -- and forgot the
    # session, or it was away too long): with a saved login for this server the tab logs in again by itself, as
    # at the launcher's start, so a restart does not leave every account player at the login screen. First try
    # after RELOGIN_FIRST s, then every RELOGIN_EVERY s for RELOGIN_FOR s; never while a fight is on (the game
    # plays on without the lobby; logging in again restarts the match driver), never after a kick or a ban, and
    # it stops when the player logs in or out by hand or the server says the saved login is no good.
    RELOGIN_FIRST, RELOGIN_EVERY, RELOGIN_FOR = 3.0, 10.0, 600.0

    def _start_relogin(self):
        self._relogin_n = 0
        self._relogin_until = time.monotonic() + self.RELOGIN_FOR
        self._relogin_at = time.monotonic() + self.RELOGIN_FIRST

    def _relogin_tick(self):
        if self._relogin_at is None or time.monotonic() < self._relogin_at or self._login_busy:
            return
        if self._coexist_note():
            self._relogin_at = None
            return
        s = self._saved_session()
        if self.client is not None or s is None or self._kicked or time.monotonic() > self._relogin_until:
            self._relogin_at = None
            return
        drv = self.driver
        if drv is not None and drv.game_running() and drv.game_state not in (None, "over", "neutral"):
            self._relogin_at = time.monotonic() + 2.0          # a fight is on: after it
            return
        self._relogin_n += 1
        self._relogin_at = time.monotonic() + self.RELOGIN_EVERY
        self.name_var.set(s.get("name", self.name_var.get()))
        self.do_login("session", session=s["token"])

    def _offer_pc_login(self):
        """Offer just the saved session, never import a profile or modify the other launcher's file."""
        if (os.environ.get("RECOMPLAUNCHER") != "1" or self.cfg or self._cfg_removed
                or getattr(self.app, "readonly", False)):
            return
        base = os.environ.get("APPDATA")
        if not base:
            return
        try:
            with open(os.path.join(base, "T5DROnline", "online.json"), encoding="utf-8") as f:
                old = json.load(f)
            server = (old.get("server") or self.server_var.get()).strip()
            session = old["sessions"][server.lower()]
            name, token = session["name"], session["token"]
            if not all(isinstance(v, str) and v for v in (name, token, server)):
                return
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return
        if not self.ask_yes_no(t("Play online"), t(
                "Use the login saved on this PC for {name} on {server} in this copy?",
                name=name, server=server), parent=self.parent):
            return
        if self._closed or self.client is not None or self._login_busy or self.cfg:
            return
        self.server_var.set(server)
        self.name_var.set(name)
        self.fp_var.set(old.get("fingerprint") or "")
        self.remember_var.set(1)
        self._remember_session(name, token)

    def try_saved_login(self):
        """Log in with the remembered login for this server, once, when the tab is first shown."""
        if self._auto_tried or self.client is not None:
            return
        self._auto_tried = True
        if self._coexist_note():
            return
        if os.environ.get("RECOMPLAUNCHER") == "1":
            if getattr(self.app, "readonly", False):
                return
            self._offer_pc_login()
        s = self._saved_session()
        if s and self.app.game_state().get("ok"):
            self.name_var.set(s.get("name", self.name_var.get()))
            self.do_login("session", session=s["token"])

    # The launcher's command line --search ranked / --search casual (a desktop shortcut, Steam's launch options;
    # casual = the Quick match queue): the Online tab opens, logs in with the saved login and starts searching.
    SEARCH_MODES = {"ranked": "ranked", "casual": "quick", "quick": "quick"}

    def search_on_start(self, mode):
        """Remember a search to start once the saved login is in (try_saved_login logs in when the tab is shown).
        Without a saved login for this server, or a game that is not built, only a hint. -> True when the search
        will start by itself."""
        mode = self.SEARCH_MODES.get(str(mode or "").strip().lower())
        if not mode:
            return False
        if self.client is not None and self.client.me:
            self._pending_search = mode
            self._run_pending_search()
            return True
        if not self.app.game_state().get("ok"):
            self.status(t("Build the game first (Build tab); then the search starts by itself next time."),
                        error=True)
            return False
        if self._saved_session() is None:
            self.status(t("Log in to start the search. Tick \"Remember me\" when you log in with your account: next "
                          "time --search logs in and starts searching by itself."))
            return False
        self._pending_search = mode
        if self._auto_tried and not self._login_busy:     # (the tab was opened before the game state was known:
            self._auto_tried = False                      # it stays selected, so no on_show will log in)
            self.try_saved_login()
        return True

    def _run_pending_search(self):
        mode, self._pending_search = self._pending_search, None
        me = self.client.me if self.client is not None and self.client.connected else None
        if not mode or not me:
            return
        if mode == "ranked" and me.get("guest", True):
            self.status(t("Ranked matches need an account: log in with your name and password."), error=True)
            return
        if me.get("status") != "idle":
            return                                  # already searching, in a room or a match
        self.do_queue(mode)

    def _make_driver(self):
        if self.driver is not None:          # a game left from before a lost connection
            self.driver.close()
        out = getattr(self.app.settings, "out_dir", os.getcwd())
        self.driver = MatchDriver(self.client, self._launch, os.path.join(out, "logs", "online"),
                                  table=self.table, mode=self.cfg.get("game_mode", "auto"), game_files=game_files(out),
                                  async_calls=True,
                                  input_delay=(getattr(self.app, "settings", None) or {}).get("input_delay"),
                                  always_left=lambda: bool((getattr(self.app, "settings", None) or {}).get("always_left")),
                                  screen_side=lambda: (getattr(self.app, "settings", None) or {}).get("screen_side", "dealt"),
                                  ingame_rematch=self._game_has_ingame_ui())
        self.driver.ingame_labels(self._ingame_labels())

    def _launch(self, env):
        g = getattr(self.app, "game", None)
        if g is not None and g.running() and (self.driver is None or g is not self.driver.game):
            # An offline game is open: an online match needs its own.
            self.status(t("Closing the running game for the online match..."))
            g.stop()
            t_end = time.monotonic() + 5
            while g.running() and time.monotonic() < t_end:
                time.sleep(0.1)
            if g.running():
                return None                         # start_game would return the old process with the wrong mode
        return self.app.start_game(env)

    def do_logout(self):
        c = self.client
        server_key = self._server_key()
        self._relogin_at = None
        forget = False
        if c and c.session:
            # A disconnect during this modal loop must not start a new login.
            login_busy = self._login_busy
            self._login_busy = True
            try:
                forget = self.ask_yes_no(t("Log out"), t("Also forget the saved login on this PC?\n\n"
                                                          "(No = you are logged in automatically next time.)"),
                                         parent=self.parent)
            finally:
                self._login_busy = login_busy
        if self.client is not c:
            if self.client is None:
                self._relogin_at = None
                if forget:
                    self._remember_session(None, None, server_key=server_key)
            return
        self.spec.stop()
        self.client = None
        if forget:
            self._remember_session(None, None, server_key=server_key)
        if self.driver is not None:
            self.driver.close()
            self.driver = None
        if c:
            threading.Thread(target=lambda: c.logout(forget=forget), daemon=True).start()
        self._reset_lobby_view()
        self.me_var.set(t("Not connected."))
        self._set_account_view(False)
        self._set_actions()

    def _reset_lobby_view(self):
        self._chat_pending = None
        self.private_chat.reset()
        self._mention_completion = chat.Completion()
        self.view.mention_hint.configure(text="")
        self.match = None
        self.invite = None
        self.outgoing_invite = None
        self._match_info = None
        self.friend_rows = {}
        for tv in (self.tv_friends, self.tv_requests):
            tv.delete(*tv.get_children())
        self.friends_count_var.set("")
        self.requests_count_var.set("")
        self._friends_tab_label(0)
        self.ready_deadline = None
        self.ready_sent = False
        self.set_locked = False
        self.rematch_bar = None
        self.set_bar = None
        self.set_var.set("")
        self.lag = None
        self.notice_var.set("")
        self.tours.reset()
        self.view.reset()
        self.hide_bar()
        self.match_var.set("")
        self.tv_players.delete(*self.tv_players.get_children())
        self.tv_rooms.delete(*self.tv_rooms.get_children())
        self.chal.reset()
        self.rooms_ui.close_window()
        self.rooms_ui.refresh()

    def do_passwd(self):
        c = self.client
        if c is None:
            return
        server_key = self._server_key()
        title = t("Change password")
        old = self.ask_string(title, t("Current password:"), show="*", parent=self.parent)
        if not old:
            return
        new = self.ask_string(title, t("New password (6 characters or more):"), show="*", parent=self.parent)
        if not new:
            return
        if self.ask_string(title, t("New password again:"), show="*", parent=self.parent) != new:
            self.status(t("The two new passwords differ."))
            return
        if self.client is not c:
            return
        saved = (self.cfg.get("sessions") or {}).get(server_key)
        remember = isinstance(saved, dict) and bool(saved.get("token"))

        def done(_r):
            if self.client is not c:
                return
            self._remember_session(c.me["name"], c.session if remember else None, server_key=server_key)
            self.status(t("Password changed. Saved logins on other PCs have ended."))
        self.call(c.change_password, old, new, remember, then=done)

    def do_new_codes(self):
        c = self.client
        if c is None:
            return
        pw = self.ask_string(t("Recovery codes"), t("Your password (the old codes stop working):"), show="*",
                             parent=self.parent)
        if pw and self.client is c:
            def done(codes):
                if self.client is c:
                    self.show_codes(codes)
            self.call(c.new_recovery_codes, pw, then=done)

    def show_codes(self, codes, first=False):
        name = self.client.me["name"] if self.client else ""
        server = self.server_var.get()

        def save(w):
            data = getattr(self, "recomp_data", None)
            p = filedialog.asksaveasfilename(parent=w, title=t("Save recovery codes"), defaultextension=".txt",
                                             initialdir=data, initialfile="t5dr-recovery-codes.txt")
            if p and data:
                from pathlib import Path
                if not Path(p).resolve().is_relative_to(Path(data).resolve()):
                    self.status(t("outside the folder {folder}", folder=data), error=True)
                    return
            if p:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(t("T5DR Online recovery codes for {name} on {server}",
                              name=name, server=server)
                            + "\n" + "\n".join(codes) + "\n")
        self.codes_window = self.view.codes_window(codes, first, save)

    def do_forgot(self):
        build, err = self._build_info()
        if build is None:
            self.status(err)
            return
        server = self.server_var.get().strip() or DEFAULT_SERVER
        title = t("Forgot password")
        name = self.ask_string(title, t("Account name:"), initialvalue=self.name_var.get(), parent=self.parent)
        if not name:
            return
        code = self.ask_string(title, t("One of your recovery codes (XXXX-XXXX-XXXX):"), parent=self.parent)
        if not code:
            return
        new = self.ask_string(title, t("New password (6 characters or more):"), show="*", parent=self.parent)
        if not new:
            return
        client = self._new_client(server, build)

        def work():
            try:
                client.connect()
                return client.recover(name, code, new)
            finally:
                client.close()

        def done(r):
            self.name_var.set(r["name"])
            self.status(t("Password reset. {count} recovery code(s) left. Log in with the new password.",
                          count=r["codes_left"]))
        self.call(work, then=done)

    def do_fingerprint(self):
        fp = self.ask_string(
            t("Server certificate"),
            t("For a server with its own (self-signed) certificate: its SHA-256 fingerprint, from whoever runs "
              "it.\nEmpty = no pinning (use tls://host:port for a server with a normal certificate)."),
            initialvalue=self.fp_var.get(), parent=self.parent)
        if fp is not None:
            self.fp_var.set(fp.strip())
            self._save_cfg()

    # ------------------------------------------------------------------ lobby actions
    def on_char(self):
        self._save_cfg()
        if self.client and self.client.me:
            key = self._char_key()
            if tk_costume.client_takes_it(self.client):     # (the ranked costume goes with it: tk_costume.py)
                self.call(self.client.set_char, key, tk_costume.remembered(self.cfg, key))
            else:
                self.call(self.client.set_char, key)

    def on_life(self):
        """The health handicap picker (tk_rules.py): remembered, and sent when the server and the game have it."""
        self._save_cfg()
        c = self.client
        tk_rules.sync_picker(self)
        if c and c.me and c.handicap_ok():
            life = tk_rules.parse_life(self.life_var.get())
            if life != c.life:
                self.call(c.set_life, life)

    def do_queue(self, mode):
        c = self.client
        if self._game_elsewhere():
            self.status(t("Search stopped because the game is running in another launcher. You are still logged in."))
            return
        self._outside_unqueue = None
        self.cfg["last_search"] = mode           # the controller's A button searches the same way again
        self._save_cfg()
        strict = mode == "ranked" and bool(self.strict_var.get())
        args = (self._char_key(), True) if strict else (self._char_key(),)
        fn = c.ranked_match if mode == "ranked" else c.quick_match
        opts = tk_search.options(self.cfg) if c.has_feature("mm_filters") else None    # (search options)
        on = tk_search.summary(self.cfg) if opts else ""
        # the ranked costume (tk_costume.py), only to a server that takes it
        kw = {"costume": tk_costume.remembered(self.cfg, self._char_key())} if tk_costume.client_takes_it(c) else {}
        def search():
            if self.client is not c or self._closed:
                return
            self.call(lambda: fn(*args, options=opts, **kw),
                      then=lambda _r: self._queue_status(self._searching_text(mode, strict) +
                                                         (" " + t("Search options: {options}.", options=on) if on else "")))
        if self.driver is not None:
            self.driver.start_queueplay(self._char_key(), search)
        else:
            search()
        self._set_actions()

    def do_cancel_queue(self):
        if self.driver is not None:
            self.driver.cancel_queueplay_search()
        if self.client is not None:
            self.call(self.client.cancel_queue)
        self._set_actions()

    def do_search_options(self):
        self.search.open()

    def search_options_changed(self):
        """The line under the search buttons (tk_views) says which search options are on."""
        self.view.search_options_shown(tk_search.summary(self.cfg))

    def do_forget(self):
        self.forget.open()

    def account_removed(self):
        """The server removed this player's account ("Remove my data"): out of the lobby, the saved login gone."""
        c, server_key = self.client, self._server_key()
        self._relogin_at = None
        self.spec.stop()
        self.client = None
        self._remember_session(None, None, server_key=server_key)
        if self.driver is not None:
            self.driver.close()
            self.driver = None
        if c:
            threading.Thread(target=c.close, daemon=True).start()
        self.pw_var.set("")
        self._reset_lobby_view()
        self.me_var.set(t("Not connected. Your account was removed from the server."))
        self._set_account_view(False)
        self._set_actions()

    def _queue_status(self, base=None):
        c = self.client
        if not c or not c.me:
            return
        # The queue reply can arrive before the lobby broadcast changes idle to queue.
        if c.me.get("status") != "queue" and not (base and c.me.get("status") == "idle"):
            return
        if self._outside_unqueue is c:
            return
        ev = getattr(self, "_last_lobby", {})
        q = ev.get("queue", {})
        text = base or t("Searching... ({ranked} in the ranked queue, {quick} quick)",
                         ranked=q.get("ranked", 0), quick=q.get("quick", 0))
        count = sum(1 for p in ev.get("players", []) if p.get("id") != c.me.get("id")
                    and p.get("status") == "queue" and not c.compatible(p))
        if count:
            text += " " + t("{count} other player(s) are searching with a different build", count=count)
        self.status(text)

    @staticmethod
    def _searching_text(mode, strict):
        if mode != "ranked":
            return t("Searching for an opponent...")
        if strict:
            return t("Searching for an opponent (ranked: similar rank and a good connection, strict: within 150 "
                     "rating points -- this can take a while)...")
        return t("Searching for an opponent (ranked: similar rank and a good connection)...")

    def do_join(self):
        self.rooms_ui.join_selected()         # (a locked room asks for its password or code: tk_rooms.py)

    def do_challenge(self):
        if str(self.actions["challenge"].cget("state")) == "normal":
            self.chal.send()                  # same delay and guards for the button, double-click and Enter

    def on_player_activate(self, event):
        """Challenge the actual clicked row, or the keyboard selection, with the current delay."""
        tv = self.tv_players
        if getattr(event, "keysym", None) in ("Return", "KP_Enter"):
            selected = tv.selection()
            pid = selected[0] if selected else None
        else:
            if tv.identify_region(event.x, event.y) not in ("cell", "tree"):
                return "break"
            # Mute / Cancel has its own single-click action, even on a double-click.
            columns = tuple(tv["columns"])
            if tv.identify_column(event.x) == "#" + str(columns.index("mute") + 1):
                return "break"
            pid = tv.identify_row(event.y)
        c = self.client
        me = c.me if c else None
        player = next((p for p in c.players if p.get("id") == pid), None) if c else None
        if (not player or pid == tk_challenges.AWAY or pid == (me or {}).get("id")
                or not self.chal.playable(player, me, c.build.build_id, compatible_build=c.compatible(player))):
            return "break"
        tv.selection_set(pid)
        tv.focus(pid)
        self.chal.selection_changed()
        self.do_challenge()
        return "break"

    def relist(self):
        """The player list again from the last lobby state (a new order, a challenge sent or ended)."""
        if getattr(self, "_last_lobby", None) and self.client:
            self._fill_lists(self._last_lobby)
            self.view.refresh()

    def do_blocked(self):
        """The block list, with Unblock."""
        if not self.client:
            return
        self.call(self.client.blocks, then=self._blocks_window)

    @staticmethod
    def _mute_content_tag(name):
        return "mute_content_" + name.lower().encode("utf-8").hex()

    def _is_muted(self, name):
        c = self.client
        return bool(c and getattr(c, "is_muted", lambda _name: False)(name))

    def toggle_mute(self, name):
        """One click changes only this player's chat visibility, never matchmaking."""
        c = self.client
        if c is None or not c.me or not name or name.lower() == c.me.get("name", "").lower():
            return
        muted = not self._is_muted(name)

        def done(_reply):
            if self.client is not c:
                return
            self._mutes_changed()
            self.status(t("Muted {name}.", name=name) if muted else t("Unmuted {name}.", name=name))
        self.call(c.mute, name, muted, then=done)

    def on_player_mute_click(self, event):
        """The action cell mutes chat, or cancels this player's pending challenge."""
        tv = self.tv_players
        if tv.identify_region(event.x, event.y) != "cell":
            return
        columns = tuple(tv["columns"])
        if "mute" not in columns or tv.identify_column(event.x) != "#" + str(columns.index("mute") + 1):
            return
        player_id = tv.identify_row(event.y)
        pending = self.chal.for_player(player_id)
        if pending is not None:
            self.chal.cancel(pending[0])
            return "break"
        c = self.client
        player = next((p for p in c.players if p.get("id") == player_id), None) if c else None
        if player is not None:
            self.toggle_mute(player.get("name"))
        return "break"

    def _mutes_changed(self):
        c = self.client
        if c is None:
            return
        if (c.me or {}).get("guest"):
            server_key = getattr(c, "_guest_mutes_server_key", None) or self._server_key()
            self.cfg.setdefault("guest_mutes", {})[server_key] = [
                r["name"] for r in getattr(c, "mute_rows", []) if isinstance(r, dict) and r.get("name")]
            self._save_cfg()
        for tag in self.chat_log.tag_names():
            if tag.startswith("mute_content_"):
                try:
                    name = bytes.fromhex(tag[len("mute_content_"):]).decode("utf-8")
                except (ValueError, UnicodeError):
                    continue
                self.chat_log.tag_configure(tag, elide=self._is_muted(name))
        invite = getattr(self, "invite", None)
        if invite and self._is_muted((invite.get("from") or {}).get("name")):
            self.invite = None
            if self.challenge is None and self.match is None:
                self.hide_bar()
        self.relist()
        self.rooms_ui.refresh()
        self.private_chat.refresh()
        self.view._update_profile_mute()

    def _chat_moderation_notice(self, muted_until):
        if (isinstance(muted_until, (int, float)) and not isinstance(muted_until, bool)
                and time.time() < muted_until <= 32503680000):
            self.status(lobby_error_text(LobbyError(proto.E_NOT_ALLOWED, "Chat is muted for this account.",
                                                   muted_until=muted_until)))

    def do_muted(self):
        c = self.client
        if c is not None:
            def done(reply):
                if self.client is c:
                    self._muted_window(reply)
            self.call(c.mutes, then=done)

    def _muted_window(self, reply):
        client = self.client
        rows = reply.get("rows", []) if isinstance(reply, dict) else reply
        rows = rows if isinstance(rows, list) else []
        old = getattr(self, "mutes_window", None)
        if old is not None:
            try:
                old.destroy()
            except tk.TclError:
                pass
        px = self.view.px
        w = self.mutes_window = self.new_window(self.parent)
        w.title(t("Muted players"))
        bar = self.view.card(w, pad=16)
        bar.pack(fill="both", expand=True, padx=px(10), pady=px(10))
        bar.columnconfigure(1, weight=1)
        ttk.Label(bar, text=t("Muted players"), style="Card.H2.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(bar, wraplength=px(420), justify="left", style="Card.Muted.TLabel", text=t(
            "Mute hides their lobby, room and private chat, mentions and invites for you. You can still play together. "
            "Block also prevents matches and ends friendship. Accounts remember mutes on this server; guests remember "
            "them on this device.")).grid(row=1, column=0, columnspan=2, sticky="w", pady=(px(4), px(10)))
        names = [r["name"] for r in rows if isinstance(r, dict) and isinstance(r.get("name"), str)]
        lb = tk.Listbox(bar, height=max(4, min(12, len(names))), width=32, activestyle="none")
        for name in names:
            lb.insert("end", name)
        lb.grid(row=2, column=0, columnspan=2, sticky="we")

        def unmute():
            selected = lb.curselection()
            if not selected or self.client is None or self.client is not client:
                return
            index = selected[0]
            name = names[index]

            def done(_reply):
                if self.client is not client:
                    return
                if name in names:
                    index = names.index(name)
                    names.pop(index)
                    try:
                        lb.delete(index)
                    except tk.TclError:
                        pass
                self._mutes_changed()
                self.status(t("Unmuted {name}.", name=name))
            self.call(self.client.unmute, name, then=done)
        ttk.Button(bar, text=t("Unmute"), style="Card.TButton", command=unmute).grid(
            row=3, column=0, sticky="w", pady=(px(12), 0))
        ttk.Button(bar, text=t("Close"), style="Card.Accent.TButton", command=w.destroy).grid(
            row=3, column=1, sticky="e", pady=(px(12), 0))

    def _blocks_window(self, rows):
        px = self.view.px
        w = self.new_window(self.parent)
        w.title(t("Blocked players"))
        bar = self.view.card(w, pad=16)                  # (the buttons are children of this frame)
        bar.pack(fill="both", expand=True, padx=px(10), pady=px(10))
        bar.columnconfigure(1, weight=1)
        ttk.Label(bar, text=t("Blocked players"), style="Card.H2.TLabel").grid(row=0, column=0, columnspan=2,
                                                                              sticky="w")
        ttk.Label(bar, wraplength=px(380), justify="left", style="Card.Muted.TLabel", text=t(
            "You are never matched with these players (ranked, quick matches, rooms, challenges, rematches). "
            "They are not told. Accounts stay blocked; a guest is blocked until you log out.")).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(px(4), px(10)))
        lb = tk.Listbox(bar, height=max(4, min(12, len(rows))), width=32, activestyle="none")
        names = [r["name"] for r in rows]                 # (the list shows more than the name: index -> name)
        for r in rows:
            lb.insert("end", r["name"] + ("  (" + t("guest") + ")" if r.get("guest") else ""))
        lb.grid(row=2, column=0, columnspan=2, sticky="we")
        self.blocks_list = lb

        def unblock():
            sel = lb.curselection()
            if not sel:
                return
            name = names.pop(sel[0])
            lb.delete(sel[0])
            self.call(self.client.unblock, name, then=lambda _r: self.status(t("Unblocked {name}.", name=name)))
        ttk.Button(bar, text=t("Unblock"), style="Card.TButton", command=unblock).grid(row=3, column=0, sticky="w",
                                                                                      pady=(px(12), 0))
        ttk.Button(bar, text=t("Close"), style="Card.Accent.TButton", command=w.destroy).grid(
            row=3, column=1, sticky="e", pady=(px(12), 0))
        self.blocks_window = w

    def block_opponent(self, name):
        """After a game: never meet this player again. A running match would end like a quit (not offered here)."""
        if not self.ask_yes_no(t("Block player"),
                               t("Block {name}?\n\nYou will not be matched with them again. They are not told. You "
                                 "can unblock them under \"Blocked players...\".", name=name),
                               parent=self.parent):
            return
        self.hide_bar()
        self.rematch_bar = None

        def done(_r):
            self.status(t("Blocked {name}. You will not be matched again.", name=name))
        self.call(self.client.block, name, then=done)

    def do_chat(self):
        draft = self.chat_var.get()
        text = draft.strip()
        pending = getattr(self, "_chat_pending", None)
        if pending is not None and pending[0] is not self.client:
            pending = None
            self._chat_pending = None
        if text and self.client and pending is None:
            client = self.client
            pending = (client, draft)
            self._chat_pending = pending

            def finished():
                if self._chat_pending is pending:
                    self._chat_pending = None

            def sent(_reply):
                if self._chat_pending is not pending:
                    return
                finished()
                if self.client is client:
                    current = self.chat_var.get()
                    remaining = chat.draft_after_send(current, draft)
                    if remaining != current:
                        self.chat_var.set(remaining)

            def failed():
                # A lost answer (timeout, dropped connection) does not say whether the server took the line:
                # the draft stays, and a note says it may already be in the chat. A refusal says why on the
                # status line instead (chat filter, admin mute).
                err = getattr(self, "_last_call_error", None)
                finished()
                if getattr(err, "code", None) in ("timeout", "disconnected"):
                    self.chat_line(t("Not confirmed: the line may already be in the chat. Send it again only if it is missing."))

            # (a request: a line the server refuses -- chat filter, admin mute -- says why on the status line)
            try:
                self.call(client.chat_checked, text, then=sent, fail=failed)
            except Exception:
                finished()
                raise
        elif text and pending is not None and draft != pending[1]:
            self.chat_line(t("Still sending the last message..."))
        # A mouse click focuses Send. Restore the entry now, not on a delayed
        # reply, which could steal focus after the player has moved elsewhere.
        self.chat_entry.focus_set()
        return "break"

    def complete_mention(self, event):
        c = self.client
        if c is None or not c.me or not c.mentions_ok():
            return None                         # old server: Tab retains its usual focus action
        if not hasattr(self, "_mention_completion"):
            self._mention_completion = chat.Completion()
        result = self._mention_completion.complete(self.chat_var.get(), event.widget.index("insert"), c.players)
        if result is None:
            return None
        text, cursor = result
        self.chat_var.set(text)
        event.widget.icursor(cursor)
        return "break"

    def _chat_mentions_me(self, event):
        c = self.client
        return bool(c is not None and c.mentions_ok() and chat.mentions_me(event, c.me))

    def _player_badge(self, player):
        return "dev" if self.client is not None and self.client.badges_ok() and chat.dev_badge(player) else ""

    # ------------------------------------------------------------------ friends (docs/ONLINE.md "Friends and invites")
    def _friends_ok(self):
        """Logged in with an account on a server that keeps friends."""
        c = self.client
        has = getattr(c, "has_friends", None)
        return bool(c is not None and c.me and not c.me.get("guest") and callable(has) and has())

    def _friends_tab_label(self, waiting):
        try:
            self.nb.tab(self.friends_page, text=t("Friends ({count})", count=waiting) if waiting else t("Friends"))
        except tk.TclError:
            pass

    def _friend_state_text(self, f):
        st = f.get("status")
        text = _word(STATUS_TEXT, f.get("activity") or "idle") if st == "online" else _word(FRIEND_STATE_TEXT, st)
        if st == "offline" and f.get("last_seen"):
            text = t("offline, last seen {when}", when=stamp(f["last_seen"]))
        if f.get("invite") in FRIEND_INVITE_TEXT:
            text = _word(FRIEND_INVITE_TEXT, f["invite"])
        return text

    def _fill_friends(self):
        """The Friends page from the client's list: friends (online first), then the requests both ways."""
        c = self.client
        if not self._friends_ok():
            if c is not None and c.me and c.me.get("guest"):
                self.friends_note_var.set(t("Friends need an account. Log in with one to add friends and invite them."))
            elif c is not None and c.me:
                self.friends_note_var.set(t("This lobby server has no friends list (it needs version 1.1.2 or newer)."))
            self._set_friend_actions()
            return
        fl = getattr(c, "friend_list", None) or {}
        friends = fl.get("friends") or []
        incoming, outgoing = fl.get("incoming") or [], fl.get("outgoing") or []
        order = {"online": 0, "in_match": 1}
        self.friend_rows = {}
        rows = []
        plates = self.view.plates_on()
        for f in sorted(friends, key=lambda f: (order.get(f.get("status"), 2), f["name"].lower())):
            iid = "f:" + f["name"]
            self.friend_rows[iid] = f
            rows.append((iid, (f["name"], rank_text(f, plates), self._friend_state_text(f)),
                         self.view.friend_image(f.get("status"), f),
                         () if f.get("status") != "offline" else ("closed",)))
        tklist.sync(self.tv_friends, rows)
        rows = []
        for r in incoming:
            iid = "in:" + r["name"]
            self.friend_rows[iid] = r
            rows.append((iid, (r["name"], t("wants to be your friend")), None, ()))
        for r in outgoing:
            iid = "out:" + r["name"]
            self.friend_rows[iid] = r
            rows.append((iid, (r["name"], t("asked: waiting for an answer")), None, ("closed",)))
        tklist.sync(self.tv_requests, rows)
        for tv in (self.tv_friends, self.tv_requests):
            _reselect(tv)
        online = sum(1 for f in friends if f.get("status") != "offline")
        self.friends_count_var.set(t("{online} online · {count} of {max}", online=online, count=len(friends),
                                     max=fl.get("max") or 100) if friends else "")
        self.requests_count_var.set(str(len(incoming)) if incoming else "")
        self._friends_tab_label(len(incoming))
        if friends or incoming or outgoing:
            self.friends_note_var.set(t("Your friends see when you are online. Invite one who is online to play."))
        else:
            self.friends_note_var.set(t("No friends yet. Add one by account name: they become your friend when they "
                                        "accept."))
        self._set_friend_actions()
        fit_ranks = getattr(self.view, "fit_rank_columns", None)
        if fit_ranks is not None:
            fit_ranks()

    def _selected_friend(self):
        sel = self.tv_friends.selection() if hasattr(self, "tv_friends") else ()
        return self.friend_rows.get(sel[0]) if sel and sel[0].startswith("f:") else None

    def _selected_request(self):
        """('in' | 'out', name) of the selected request, or (None, None)."""
        sel = self.tv_requests.selection() if hasattr(self, "tv_requests") else ()
        if not sel:
            return None, None
        kind, _x, name = sel[0].partition(":")
        return kind, name

    def _set_friend_actions(self):
        acts = getattr(self, "friend_actions", None)
        if not acts:
            return
        ok = self._friends_ok()
        me = (self.client.me or {}) if self.client else {}
        busy = self.match is not None or (self.driver is not None and self.driver.ticket is not None) or             self.set_bar is not None
        f = self._selected_friend() if ok else None
        free = f is not None and f.get("invite") == "ok" and not busy
        my_room = next((r for r in getattr(self.client, "rooms", None) or [] if me.get("id") in (r.get("members") or [])),
                       None)
        pending = self.outgoing_invite is not None
        # after a no (or a take-back) the server holds the next invite to this friend back: both invite buttons
        # off, one counting down the seconds the server said (_invite_wait_tick redraws it every second)
        wait = 0 if pending else self._invite_wait(f)
        self._invite_wait_shown = (f.get("name") if f else None, wait)
        free = free and not wait
        kind, _name = self._selected_request() if ok else (None, None)
        on = {"add": ok, "remove": f is not None,
              "invite": ok and (pending or (free and me.get("status") in ("idle", "queue"))),
              "invite_room": free and not pending and me.get("status") == "room" and my_room is not None
              and len(my_room.get("members") or []) < 2,
              "accept": kind == "in", "decline": kind == "in", "cancel_request": kind == "out"}
        for key, b in acts.items():
            try:
                b.configure(state="normal" if on.get(key) else "disabled")
            except tk.TclError:
                pass
        self.spec.set_actions(busy)
        texts = {"invite": t("Cancel the invite") if pending else t("Invite to a match"),
                 "invite_room": t("Invite to my room")}
        if wait:
            # the seconds go on the button this player would use now: the room's while in a room, else the match's
            # (only one of the two can be on; the short text keeps the page as wide as before in every language)
            texts["invite_room" if me.get("status") == "room" else "invite"] = t("Invite in {seconds} s",
                                                                                 seconds=wait)
        for key, text in texts.items():
            try:
                if key in acts and str(acts[key].cget("text")) != text:
                    acts[key].configure(text=text)
            except tk.TclError:
                pass

    def _invite_wait(self, f):
        """Seconds until the server takes an invite to friend `f` again (0: now) -- the server's number, counted
        down by the client (LobbyClient.invite_wait); never a guess of ours."""
        c = self.client
        fn = getattr(c, "invite_wait", None) if c is not None else None
        if f is None or fn is None:
            return 0
        try:
            return int(fn(f.get("name")) or 0)
        except (TypeError, ValueError):
            return 0

    def _invite_wait_tick(self):
        """Every poll: redraw the invite buttons when the selected friend's wait shows another second (or ends)."""
        if not getattr(self, "friend_actions", None):
            return
        f = self._selected_friend() if self._friends_ok() else None
        wait = 0 if self.outgoing_invite is not None else self._invite_wait(f)
        if (f.get("name") if f else None, wait) != getattr(self, "_invite_wait_shown", None):
            self._set_friend_actions()

    def do_add_friend(self):
        name = self.friend_name_var.get().strip()
        if not name or not self._friends_ok():
            return

        def done(r):
            self.friend_name_var.set("")
            if r.get("state") == "friends":
                self.status(t("You and {name} are friends now.", name=r.get("name")))
            else:
                self.status(t("Friend request sent to {name}. They become your friend when they accept.",
                              name=r.get("name")))
        self.call(self.client.add_friend, name, then=done)

    def do_friend_answer(self, accept):
        kind, name = self._selected_request()
        if kind != "in":
            return
        self.call(self.client.answer_friend, name, bool(accept), then=lambda _r: self.status(
            t("You and {name} are friends now.", name=name) if accept else t("Request from {name} declined.",
                                                                            name=name)))

    def do_cancel_request(self):
        kind, name = self._selected_request()
        if kind == "out":
            self.call(self.client.cancel_friend_request, name,
                      then=lambda _r: self.status(t("Request to {name} taken back.", name=name)))

    def do_remove_friend(self):
        f = self._selected_friend()
        if f is None:
            return
        name = f["name"]
        if not self.ask_yes_no(t("Remove friend"), t("Remove {name} from your friends?\n\nYou can ask again later; "
                                                     "they have to accept again.", name=name), parent=self.parent):
            return
        self.call(self.client.remove_friend, name, then=lambda _r: self.status(t("{name} is no longer your friend.",
                                                                                 name=name)))

    def do_invite(self, kind):
        if self.outgoing_invite is not None:
            inv = self.outgoing_invite
            self.call(self.client.cancel_invite, inv["invite"])
            return
        f = self._selected_friend()
        if f is None:
            self.status(t("Select a friend in the list first."))
            return

        def done(r):
            self.outgoing_invite = r
            self.status(t("Invite sent to {name}; waiting for an answer ({seconds} s)...", name=r.get("name"),
                          seconds=f"{float(r.get('expires') or 60):.0f}"))
            self._set_friend_actions()
        self.call(self.client.invite, f["name"], kind, then=done)

    def _profile_of_friend(self):
        f = self._selected_friend()
        if f is not None:
            self.show_profile(f["name"])

    def _show_invite(self, ev):
        """A friend invites this player: the question in the bar, Accept (A) starts it with one click."""
        frm = ev.get("from") or {}
        self.invite = ev
        if ev.get("kind") == "room" and (ev.get("room") or {}).get("private"):
            text = t("{name} ({rank}) invites you to the private room “{room}”", name=frm.get("name"),
                     rank=rank_text(frm), room=(ev.get("room") or {}).get("name") or "?")
        elif ev.get("kind") == "room":
            text = t("{name} ({rank}) invites you to the room “{room}”", name=frm.get("name"), rank=rank_text(frm),
                     room=(ev.get("room") or {}).get("name") or "?")
        else:
            text = t("{name} ({rank}) invites you to a casual match", name=frm.get("name"), rank=rank_text(frm))
        self.status(text + ".")
        ping = _event_ping(self.client, ev)
        if ping and (ev.get("room") or {}).get("size", 2) <= 2:     # (1.1.5; a bigger room: others play there too)
            text += " -- " + ping_text(ping)
        self.show_bar(text, [(t("Accept"), lambda: self._answer_invite(True), "cross"),
                             (t("Decline"), lambda: self._answer_invite(False), "circle")])

    def _answer_invite(self, accept):
        inv, self.invite = self.invite, None
        self.hide_bar()
        if inv:
            self.call(self.client.answer_invite, inv["invite"], bool(accept))

    def _invite_ended(self, ev):
        name, state = ev.get("name"), ev.get("state")
        if self.invite is not None and ev.get("invite") == self.invite.get("invite"):
            self.invite = None
            if self.challenge is None and self.match is None:
                self.hide_bar()
            if state == "expired":
                self.status(t("The invite from {name} ran out.", name=name))
            elif state == "cancelled":
                self.status(t("The invite from {name} ended.", name=name))
        elif self.outgoing_invite is not None and ev.get("invite") == self.outgoing_invite.get("invite"):
            self.outgoing_invite = None
            if state == "declined":
                self.status(t("{name} declined your invite.", name=name))
            elif state == "expired":
                self.status(t("{name} did not answer your invite.", name=name))
            elif state == "cancelled":
                self.status(t("The invite to {name} ended.", name=name))
        self._set_friend_actions()

    # ------------------------------------------------------------------ Discord Rich Presence (discord_rpc.py)
    def _presence_wanted(self):
        """What Discord should show now (an activity dict) or None."""
        c = self.client
        if c is None or not c.connected or not c.me:
            return None
        drv = self.driver
        info = self._match_info
        if drv is not None and drv.ticket is not None and info is not None:
            key = ("match", info.get("match"))
            slot = info.get("slot") or 0
            fight = info.get("fight")
            fighters = None
            # Only fighters of our own table and whole-number scores: the status is public on the player's Discord
            # profile, and a lobby server (any server a player adds) sent the keys -- an unknown key used to go there
            # as it came, any text up to 128 characters (security review 2).
            if fight and len(fight) == 2 and all(isinstance(x, str) and self.table.fighter(x) for x in fight):
                names = [self.table.fighter_name(x) for x in fight]
                fighters = (names[0], names[1]) if slot == 0 else (names[1], names[0])
            st = info.get("set") if isinstance(info.get("set"), dict) else {}
            score = None
            w = st.get("wins")
            if (st.get("rated") or st.get("casual")) and isinstance(w, (list, tuple)) and len(w) == 2 and                     all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 100 for v in w):
                score = (w[0], w[1]) if slot == 0 else (w[1], w[0])
            spec = dict(kind="match", ranked=info.get("ranked"), fighters=fighters, set_score=score)
        elif c.me.get("status") == "queue":
            mode = self.cfg.get("last_search") or "quick"
            key, spec = ("search", mode), dict(kind="search", mode=mode)
        else:
            key, spec = ("lobby",), dict(kind="lobby")
        if key != self._presence_key:
            self._presence_key, self._presence_t0 = key, time.time()
        cfg = getattr(self, "_presence_cfg", None) or {}
        return discord_rpc.activity_for(start=self._presence_t0, large_image=cfg.get("large_image", ""),
                                        large_text=cfg.get("large_text", "T5DR Online"), **spec)

    def _presence_tick(self):
        """Every poll: start / stop Rich Presence with the setting, hand it what to show now."""
        settings = getattr(self.app, "settings", None) or {}
        try:
            on = bool(settings.get("discord_presence"))
        except AttributeError:
            on = False
        if not on:
            self._presence_noid = False
            if self.presence is not None:
                self._stop_presence()
            return
        if self.presence is None:
            if getattr(self, "_presence_noid", False):
                return                       # (no application id in this copy: Settings says so; looked once)
            self._presence_cfg = discord_rpc.load_config(settings)
            app_id = self._presence_cfg.get("application_id")
            if not app_id:
                self._presence_noid = True
                return
            self.presence = discord_rpc.DiscordPresence(app_id, paths=self.discord_paths, log=_launcher_log).start()
            self._presence_last = None
        want = self._presence_wanted()
        if want != self._presence_last:
            self._presence_last = want
            self.presence.update(want)

    def _stop_presence(self, wait=False):
        p, self.presence = self.presence, None
        self._presence_last = None
        if p is None:
            return
        if wait:
            p.close(1.5)
        else:
            threading.Thread(target=p.close, daemon=True).start()       # (it takes the activity down first)

    # ------------------------------------------------------------------ leaderboard / profile
    def _on_subtab(self):
        try:
            sel = self.nb.select()
        except tk.TclError:
            return                                         # (the tabs are being destroyed)
        # lobby, leaderboard, stats, profile, friends, tournaments (tk_views._build_lobby): compared by page
        page = next((name for name in ("board", "prof", "friends") if sel and sel == str(getattr(self, name + "_page",
                                                                                                ""))), None)
        if sel and sel == str(getattr(self, "tours_page", "")):
            self.tours.shown()
        else:
            self.tours.page_shown = False
        if sel and sel == str(getattr(self, "stats_page", "")) and getattr(self, "stats", None) is not None:
            self.stats.shown()                             # the Stats page (tk_stats.py)
        if page == "board":
            self.load_leaderboard()
        elif page == "prof" and self.client and self.profile_name is None:
            self.show_profile(None)
        elif page == "friends":
            self._fill_friends()

    def load_leaderboard(self):
        if not self.client:
            return
        self.call(self.client.leaderboard, 50, then=self._show_board)

    def _show_board(self, rows):
        self._last_board = rows
        plates = self.view.plates_on()
        # (1.1.9: ranked and casual wins and losses in their own columns when the server sends them; any order)
        shown, cols = self.chal.board_rows(rows)
        if tuple(self.tv_board["displaycolumns"]) != cols:
            self.tv_board.configure(displaycolumns=cols)
        tklist.sync(self.tv_board, [("lb:" + r["name"], (
            r["place"], r["name"] + ("  *" if r.get("online") else ""),
            (t("(provisional)") if r.get("provisional") else "") if plates else
            ranks.display_name(r) + ("?" if r.get("provisional") else ""), r["rating"],
            _record((r["wins"], r["losses"])), r.get("ranked_wins", ""), r.get("ranked_losses", ""),
            r.get("casual_wins", ""), r.get("casual_losses", ""),
            self.table.fighter_name(r["main"]) if r.get("main") else ""),
            self.view.rank_image(r), ()) for r in shown])
        self.view.show_empty(self.tv_board, not rows)

    def art_ready(self):
        """The game's rank plates became available (rank_art.py): show them in the lists."""
        if getattr(self, "_last_lobby", None) and self.client:
            self._fill_lists(self._last_lobby)
        if getattr(self, "_last_board", None) and self.client:
            self._show_board(self._last_board)
        if self.client:
            self._fill_friends()

    def _profile_of_selected(self):
        sel = self.tv_players.selection()
        if sel and sel[0] != tk_challenges.AWAY:
            for player in self.client.players if self.client is not None else ():
                if player["id"] == sel[0]:
                    self.show_profile(player["name"])
                    break

    @staticmethod
    def _you_suffix():
        return "  (" + t("you") + ")"

    def _profile_of(self, tv):
        sel = tv.selection()
        if sel and sel[0].startswith("lb:"):
            self.show_profile(sel[0][3:])

    def show_profile(self, name):
        if not self.client:
            return
        self.profile_name = name
        self.nb.select(self.prof_page)

        def done(p):
            self.profile_name = p["name"]
            self.view.profile_shown(p)
            self.prof_title.set(t("{name} -- {rank}", name=p["name"], rank=rank_text(p))
                                + ("" if p.get("account") else " (" + t("guest") + ")"))
            rating = t("Rating {rating} +/- {rd}", rating=p["rating"], rd=p["rd"])
            if p.get("provisional"):
                rating += " " + t("(provisional)")
            if p.get("place"):
                rating += ", " + t("#{place} on the leaderboard", place=p["place"])
            lines = [rating]
            # Account profiles on older servers omit region; the live lobby still has the game edition.
            edition_player = p if "region" in p else next(
                (player for player in self.client.players if player["name"].lower() == p["name"].lower()), {})
            edition = edition_note(edition_player, self.client.me)
            if edition:
                lines.append(edition)
            st = p.get("stats") if isinstance(p.get("stats"), dict) else None
            mode = {k: st.get(k) or {} for k in ("ranked", "casual")} if st else {}
            played = sum(m.get("games", 0) for m in mode.values())
            parts = []
            if played:         # a 1.1.5 server: matches played and win rate, all / ranked / casual
                won = sum(m.get("wins", 0) for m in mode.values())
                lines.append(t("Played {games}: {wins} won, {losses} lost, win rate {rate} %", games=played, wins=won,
                               losses=sum(m.get("losses", 0) for m in mode.values()), rate=_rate(won, played)))
                split = [t(text, games=m["games"], rate=_rate(m.get("wins", 0), m["games"]))
                         for text, m in ((N_("Ranked {games}, {rate} % won"), mode["ranked"]),
                                         (N_("Casual {games}, {rate} % won"), mode["casual"])) if m.get("games")]
                lines.append(", ".join(split))
            else:
                rec = p.get("record", [0, 0, 0])
                parts.append(t("Record {record}", record=_record(rec, draws=True)))
                if p.get("account"):
                    parts.append(t("ranked matches {count}", count=p["ranked_games"]))
            if p.get("peak_rank"):
                peak = ranks.display_name({"tier": p.get("peak"), "rank": p["peak_rank"]})
                parts.append(t("highest rank {rank}", rank=peak))
            if parts:
                lines.append(", ".join(parts))
            if p.get("chars"):
                lines.append(t("Characters: {list}", list=", ".join(
                    f"{self.table.fighter_name(c['char'])} {c['wins']}/{c['games']} ({_rate(c['wins'], c['games'])} %)"
                    for c in p["chars"])))
            if p.get("voids_24h"):
                lines.append(t("Matches without result caused in the last 24 h: {count}", count=p["voids_24h"]))
            if p.get("self") and p.get("recovery_codes_left") is not None:
                lines.append(t("Recovery codes left: {count}", count=p["recovery_codes_left"]))
            self.prof_text.set("\n".join(lines))
            self.tv_hist.delete(*self.tv_hist.get_children())
            for h in p.get("history", []):
                when = stamp(h["time"])
                chars = t("{you} vs {opponent}", you=self.table.fighter_name(h["you_char"]),
                          opponent=self.table.fighter_name(h["opp_char"]))
                score = f"{h['score'][0]}-{h['score'][1]}" if h.get("score") else ""
                delta = f"{h['delta']:+.0f}" if h.get("delta") is not None else ("" if h["ranked"] else t("casual"))
                st = _word(RESULT_WORD, h["status"]) + (" (" + _word(REASON_TEXT, h["reason"]) + ")"
                                                        if h.get("reason") else "")
                st += sets.history_text(h.get("set"))         # a game of a ranked set: which one, how the set went
                self.tv_hist.insert("", "end", values=(when, _word(OUTCOME_WORD, h["result"]), h["opponent"], chars,
                                                       score, delta, st),
                                    tags=(h["result"],) if h.get("result") in ("won", "lost") else ())
            if getattr(self, "history", None) is not None:
                self.history.shown(p)                      # results coloured, replays on this PC (tk_history.py)
            fit_history = getattr(self.view, "fit_history_columns", None)
            if fit_history is not None:
                fit_history()
        self.call(self.client.profile, name, 20, then=done)

    # ------------------------------------------------------------------ server events
    def _opponent_text(self, opp, ranked, rematch=False):
        """'Opponent: Name (rank, rating) -- RANKED -- rematch'."""
        rating = opp["rating"] if not opp["guest"] else t("guest")
        parts = [t("Opponent: {name} ({rank}, {rating})", name=opp["name"], rank=rank_text(opp), rating=rating)]
        if ranked:
            parts.append(t("RANKED"))
        if rematch:
            parts.append(t("rematch"))
        return " -- ".join(parts)

    def on_event(self, ev):
        self.spec.before_event(ev)                       # also covers callers dispatching directly (idempotent)
        kind = ev["t"]
        c = self.client
        if kind == "mutes":
            self._mutes_changed()
        self.private_chat.event(ev)
        self._offer_ingame_ui(ev)
        self._notify_event(ev)                             # (before anything brings the window forward)
        self.chal.on_event(ev)                             # open challenges and their chat lines (tk_challenges.py)
        if kind.startswith("tour_") or kind == "match_found":
            self.tours.on_event(ev)                        # tournaments (tk_tour.py)
        if self.spec.on_event(ev):
            return
        self.rooms_ui.on_event(ev)
        if kind == "lobby_state":
            self._fill_lists(ev)
            self._show_me()
        elif kind == "chat":
            self.chat_line(ev["text"], sender=ev["from"]["name"], badge=self._player_badge(ev["from"]),
                           mentioned=self._chat_mentions_me(ev))
        elif kind == "challenged":
            # (both before show_bar: it draws the card at once -- who and the ping, 1.1.7; the view's own
            # after_event comes later, too late for the card's first and only drawing)
            self.challenge, self.challenge_ev = ev["challenge"], ev
            ping = _event_ping(c, ev)    # (1.1.5: the ping and the likely path before an answer)
            delay = self.chal.card_line(ev)    # (1.1.9: the input delay of the match, before the answer)
            self.show_bar(t("{name} ({rank}) challenges you", name=ev["from"]["name"], rank=rank_text(ev["from"]))
                          + (" -- " + ping_text(ping) if ping else "") + (" -- " + delay if delay else ""),
                          [(t("Accept"), lambda: self._answer(True), "cross"),
                           (t("Decline"), lambda: self._answer(False), "circle")])
        elif kind == "challenge_update":
            if ev["state"] != "accepted":
                self.status(_word(CHALLENGE_TEXT, ev["state"]) if ev["state"] in CHALLENGE_TEXT
                            else t("Challenge {state}.", state=ev["state"]))
            if ev["challenge"] == self.challenge:
                self.challenge = None
                self.hide_bar()
        elif kind in ("friends", "friend_status"):
            self._fill_friends()
        elif kind == "friend_request":
            self.status(t("{name} wants to be your friend: see the Friends tab.", name=ev.get("name")))
        elif kind == "friend_update":
            if ev.get("state") == "accepted":
                self.status(t("{name} accepted your friend request.", name=ev.get("name")))
            elif ev.get("state") == "declined":
                self.status(t("{name} declined your friend request.", name=ev.get("name")))
        elif kind == "invited":
            self._show_invite(ev)
        elif kind == "invite_update":
            self._invite_ended(ev)
        elif kind == "match_found":
            self.match = ev
            self.invite = None
            self.outgoing_invite = None
            self.hide_bar()
            self.rematch_bar = None
            self.set_bar = None
            self.lag = None
            self.ready_sent = False
            if (ev.get("set") or {}).get("locked"):
                self.set_locked = True
            self.set_var.set(sets.status_text(ev.get("set"), ev.get("slot") or 0))
            if ev.get("blind"):
                # a match from the queue: the ping and the rules now, the name after both accepted
                self.ready_deadline = time.monotonic() + float(ev.get("ready_timeout") or 15)
                self.show_bar(self._ready_text(), [(t("Accept"), lambda: self._ready(True), "cross"),
                                                   (t("Decline"), lambda: self._ready(False), "circle")])
            else:
                text = " -- ".join([self._opponent_text(ev["opponent"], ev["ranked"], ev.get("origin") == "rematch")]
                                   + tk_rules.rules_parts(ev))
                if ev["ready_check"]:
                    ping = _event_ping(c, ev, "opponent")
                    if ping:
                        text += " -- " + ping_text(ping)
                    self.ready_deadline = time.monotonic() + float(ev.get("ready_timeout") or 15)
                    self.show_bar(text, [(t("Accept"), lambda: self._ready(True), "cross"),
                                         (t("Decline"), lambda: self._ready(False), "circle")])
                else:
                    self.show_bar(text + " -- " + t("connecting..."), [])
        elif kind == "match_reveal":
            self.ready_deadline = None
            self.ready_sent = False
            text = self._opponent_text(ev["opponent"], bool((self.match or {}).get("ranked")))
            self.show_bar(text + " -- " + t("connecting..."), [])
        elif kind == "opponent_ready":
            self.status(t("Your opponent accepted."))
        elif kind == "lag_check":
            self._show_lag(ev)
        elif kind == "set_end":
            self._set_ended(ev)
        elif kind == "server_notice":
            self._show_notice()
        elif kind in ("nat_status", "nat_upgrade"):
            self.status(ev["text"])
            if ev.get("udp_blocked"):
                self._fw_saw("udp")          # no answer from the lobby server over UDP: a firewall on this PC?
        elif kind == "match_cancel":
            self.match = None
            self.ready_deadline = None
            self.ready_sent = False
            self.hide_bar()
            self.status(_word(CANCEL_TEXT, ev["reason"]) if ev["reason"] in CANCEL_TEXT
                        else t("Match cancelled ({reason}).", reason=ev["reason"]))
            if ev.get("reason") == "udp_unreachable" and ev.get("you"):
                self._fw_saw("udp")          # this PC's UDP never reached the lobby server
        elif kind == "match_start":
            self.hide_bar()
            self.ready_deadline = None
            self.ready_sent = False
            self.rematch_bar = None
            self.set_bar = None
            self.lag = None
            self.set_var.set(sets.status_text(ev.get("set"), ev.get("slot") or 0))
            f = ev.get("fight") or {}
            delay = ev.get("delay") or 0
            if (ev.get("set") or {}).get("tournament"):
                self._match_head = t("Tournament set vs {name}", name=ev["opponent"]["name"])
            elif ev.get("ranked"):
                self._match_head = t("Ranked match vs {name}", name=ev["opponent"]["name"])
            elif f.get("training"):
                self._match_head = t("Training vs {name}", name=ev["opponent"]["name"])
            else:
                self._match_head = t("Casual match vs {name}", name=ev["opponent"]["name"])
            self._match_head += self.casual.head_suffix(ev)        # (P2 on Scrapyard): casual by choice
            regional = (ev.get("relay") or {}).get("name") if ev.get("path") == "relay" else None
            self._match_tail = t("ping {ms} ms ({how}), input delay {frames} frames ({delay_ms} ms)",
                                 ms=f"{ev.get('rtt_ms', 0):.0f}",
                                 how=(t("via the relay server {name}", name=regional) if regional
                                      else _word(PATH_TEXT, ev.get("path"))),
                                 frames=ev.get("delay"), delay_ms=f"{delay * 16.7:.0f}")
            self._match_tail = " -- ".join([self._match_tail] + tk_rules.rules_parts(ev, ev.get("slot")))
            if f.get("pick"):
                # in-game select: the fighters are picked on the game's own select screen
                fighters_text = t("pick your fighter in the game ({secs} s)", secs=f["pick"])
            else:
                fighters_text = t("{p1} vs {p2}", p1=self.table.fighter_name(f.get("p1")),
                                  p2=self.table.fighter_name(f.get("p2")))
                if (ev.get("set") or {}).get("locked") and (ev.get("set") or {}).get("game", 1) > 1:
                    fighters_text += " " + t("(locked for this ranked set)")
            self.match_var.set(" -- ".join((self._match_head, fighters_text, self._match_tail)))
            self._match_info = {"match": ev.get("match"), "ranked": bool(ev.get("ranked")), "slot": ev.get("slot") or 0,
                                "fight": None if f.get("pick") else (f.get("p1"), f.get("p2")), "set": ev.get("set")}
        elif kind == "match_result":
            self._show_result(ev)
            self.check_firewall()            # (Windows may have asked about the game during the match)
        elif kind == "rematch":
            if ev.get("state") == "declined":
                self.rematch_bar = None
                self.hide_bar()
        elif kind == "chat_moderation":
            self._chat_moderation_notice(ev.get("muted_until"))
        elif kind == "notice":
            self.status(translate_message(ev.get("msg", "")))
        elif kind == "reconnecting":
            self.status(t("Lost the lobby connection -- reconnecting (your match goes on)..."))
        elif kind == "reconnected":
            self.status(t("Reconnected to the lobby."))
        elif kind == "disconnected":
            self.status(t("Lost the lobby connection: {reason}", reason=translate_message(ev.get("reason"))))
            self.client = None
            if self.driver is not None:
                self.driver.ticket = None
            self._reset_lobby_view()
            self.me_var.set(t("Not connected."))
            self._set_account_view(False)
            if not self._kicked and self._saved_session():
                self._start_relogin()
        elif kind == "kicked":
            self._kicked = True
            self._relogin_at = None
            self.status(t("Removed from the lobby: {reason}", reason=translate_message(ev.get("reason"))))
        self.view.after_event(ev)
        if c is not None:
            self._set_actions()

    def on_driver(self, n):
        k = n["kind"]
        self._notify_driver(n)
        if self.driver is not None and self.driver.last_fps and self.driver.last_fps != self.cfg.get("last_fps"):
            self.cfg["last_fps"] = self.driver.last_fps
            self._save_cfg()
        if k == "status":
            # Driver notes are drained after lobby events. The generic return
            # notice must not replace the set score/rating just rendered there.
            result = getattr(getattr(self, "view", None), "result_info", None) or {}
            if not (n.get("return_notice") and result.get("set_end")):
                self.status(n["text"])
            self._set_actions()
        elif k == "challenger_vote":
            if self.match is not None and self.match.get("match") == n.get("match"):
                self.ready_sent = bool(n.get("accept"))
                self.show_bar(t("waiting for the opponent...") if self.ready_sent else self.bar_text.get(), [])
        elif k == "challenger_vote_rejected":
            if (self.match is not None and self.match.get("match") == n.get("match")
                    and self.ready_deadline is not None and time.monotonic() < self.ready_deadline):
                self.ready_sent = False
                self.show_bar(self._ready_text(), [(t("Accept"), lambda: self._ready(True), "cross"),
                                                   (t("Decline"), lambda: self._ready(False), "circle")])
        elif k == "firewall_suspect":
            self._fw_saw(n.get("reason") or "no_peer")    # the game heard nothing at all from its opponent
        elif k == "game_state":
            if n.get("state") in ("pick", "loading", "fight"):
                self._game_forward(n.get("match"))
            if n.get("own_pick"):
                tk_costume.remember_pick(self, n["own_pick"])     # (a casual pick in the game: that costume next time)
            # the fight started: show who fights (with the in-game select, what the players picked)
            if n.get("state") == "fight" and n.get("chars") and self._match_info is not None:
                self._match_info["fight"] = tuple(n["chars"])
            if n.get("state") == "fight" and n.get("chars") and getattr(self, "_match_head", None):
                p1, p2 = n["chars"]
                self.match_var.set(" -- ".join((self._match_head, t("{p1} vs {p2}", p1=self.table.fighter_name(p1),
                                                                    p2=self.table.fighter_name(p2)), self._match_tail)))
        elif k == "ask_result":
            self.show_bar(t("The game closed. How did the match against {opponent} end?", opponent=n["opponent"]), [
                (t("I won"), lambda: self._answer_result("won")),
                (t("I lost"), lambda: self._answer_result("lost")),
                (t("Draw"), lambda: self._answer_result("draw")),
                (t("I quit"), lambda: self._answer_result("quit")),
            ])
        elif k == "rematch_offer":
            swapped, more = self.casual.offer(n)          # "with the sides swapped" / Rematch: swap sides
            self.show_bar(t("{opponent} wants a rematch", opponent=n["opponent"]) + swapped,
                          [(t("Rematch"), lambda: self._rematch(True), "cross"),
                           (t("No thanks"), lambda: self._rematch(False), "circle")] + more)
        elif k == "ingame_ui_fallback":
            if not n.get("returning"):
                self._come_forward(("ingame_fallback", n.get("match")))
        elif k == "return_to_lobby":
            self._return_to_lobby(n.get("match"))
        elif k == "ingame_vote":
            # answered in the game: the launcher's own question is answered too
            self.view.rematch_sent(bool(n.get("accept")))
            self.hide_bar()
            if n.get("accept"):
                self.status(t("Rematch offered; waiting for your opponent..."))
        self.view.after_driver(n)
        if k == "rematch_offer":
            self._come_forward(("rematch", n.get("match")))     # a decision for the player
        elif k == "ask_result":
            self._come_forward(("ask", n.get("match")))

    # ------------------------------------------------------------------ chime and taskbar flash (notify.py)
    def _notify_enabled(self):
        return bool(self.app.settings.get("notify", True))

    def _notify_away(self):
        """Is the player probably not looking at this tab: another program in front (a launcher dialog counts), the
        launcher minimized, or another tab of it shown? A window that was never shown (tests) has no taskbar button."""
        try:
            if self.game_in_front():
                return False
            if self.parent.winfo_toplevel().state() == "withdrawn":
                return False
            return not (self.launcher_in_front() and self._tab_viewable())
        except tk.TclError:
            return False

    def _notify_voice(self):
        """The sound for a found match or tournament set, as chosen in Settings "Sound when a
        match is found" (notify.match_sound_choice): the game's announcer read from the player's unpacked game
        (announcer.py), the beep, the player's own WAV (copied next to launcher.json) or none. False -> the chime."""
        settings = self.app.settings
        choice = notify.match_sound_choice(settings)
        if choice == notify.BEEP:
            return False
        path = getattr(settings, "path", None)
        folder = os.path.dirname(os.path.abspath(path)) if path else None
        return notify.play_match_sound(choice, getattr(settings, "out_dir", None), folder, log=_launcher_log)

    def _notify_challenge(self):
        """Challenges and invites use their own sound setting; "A new challenger!" is the default."""
        settings = self.app.settings
        choice = notify.challenge_sound_choice(settings)
        if choice == notify.CHIME:
            return False
        path = getattr(settings, "path", None)
        folder = os.path.dirname(os.path.abspath(path)) if path else None
        return notify.play_match_sound(choice, getattr(settings, "out_dir", None), folder,
                                       log=_launcher_log, challenge=True)

    def _notify_flash(self):
        if self.game_in_front():
            return False
        return notify.flash_window(padnav.toplevel_hwnd(self.parent.winfo_toplevel()))

    def _notify_event(self, ev):
        """The lobby events that want the player (a match to accept, a challenge, a friend's invite, a tournament set,
        news in their room). Never an error for the tab."""
        try:
            kind, n = ev.get("t"), self.notifier
            if kind == "chat" and self._chat_mentions_me(ev):
                n.notify("mention", ((ev.get("from") or {}).get("id"), ev.get("time"), ev.get("text")))
            elif kind == "match_found":
                if ev.get("blind") or ev.get("ready_check"):         # (the Accept bar; not a match that starts itself)
                    n.notify(notify.MATCH, ev.get("match"))
            elif kind == "challenged":
                # (1.1.7, a player: "so I can have it minimized".) Anybody in the lobby can challenge, so one
                # challenger rings at most once a minute (the server: one pending challenge each, 30 s after a
                # decline; Block ends it); the taskbar button flashes on until the window is in front anyway.
                who = str((ev.get("from") or {}).get("name") or "").lower()
                last = self._challenge_rung.get(who)
                now = n.clock()
                if last is not None and 0 <= now - last < CHALLENGE_CHIME_S:
                    return
                if n.notify(notify.CHALLENGE, ev.get("challenge")):
                    if len(self._challenge_rung) > 256:
                        self._challenge_rung.clear()
                    self._challenge_rung[who] = now
            elif kind == "invited":
                n.notify(notify.INVITE, ev.get("invite"))
            elif kind == "tour_call":
                n.notify(notify.TOUR, ((ev.get("tournament") or {}).get("id"), (ev.get("set") or {}).get("id")))
            elif kind == "room":
                me = ((self.client.me or {}).get("id")) if self.client is not None else None
                for what, _name in self.room_watch.update(ev.get("room"), me):
                    n.notify(what)
            elif kind == "disconnected" or (kind == "lobby_state" and getattr(self.client, "my_room", 1) is None):
                self.room_watch.reset()                             # (not in a room any more)
        except Exception:                       # noqa: BLE001 -- a chime must never break the tab
            pass

    def _notify_driver(self, note):
        """The opponent's rematch question (the driver's note)."""
        try:
            if note.get("kind") == "rematch_offer" and not self.game_in_front():
                self.notifier.notify(notify.REMATCH, note.get("match"))
        except Exception:                       # noqa: BLE001 -- a chime must never break the tab
            pass

    def _come_forward(self, key):
        """Show a decision once, only after the game has closed.

        Driver notes are queued: an old rematch_offer/fallback can arrive after match_start has cleared
        the in-game prompt, while the last sampled game state still says over/neutral. Neither that
        state nor the prompt flags may authorize taking focus from a running online game.
        """
        if key == self._fronted or self.set_bar is not None:
            return
        if self.game_in_front() or any(game.running() for game in self._focus_games()):
            return
        drv = self.driver
        if bool(getattr(drv, "returning_to_lobby", False)):
            return
        if key[0] != "ask" and (bool(getattr(drv, "ingame_ui_active", False))
                                or bool(getattr(drv, "ingame_ui_pending", False))):
            # A game with a healthy handshake gets at most three seconds to acknowledge this prompt;
            # the driver emits fallback on expiry or unsupported glyphs and this key stays unconsumed.
            return
        if drv is not None and drv.ticket is not None and drv.game_state not in (None, "over", "neutral"):
            return                                  # a match is on (the fight, its loading): never then
        self._fronted = key
        try:
            nb = self.parent.master
            if isinstance(nb, ttk.Notebook) and nb.select() != str(self.parent):
                nb.select(self.parent)              # the launcher's Online tab, with the result card
        except tk.TclError:
            pass

        try:
            self.bring_forward(self.parent)
        except Exception:                           # noqa: BLE001 -- a window that cannot come forward is no error
            pass

    def _return_to_lobby(self, mid):
        """Hide the finished game; restore focus only if the player was looking at that game."""
        game = getattr(self.driver, "game", None)
        proc = getattr(game, "proc", None)
        was_foreground = bool(proc and winfront.game_in_front(proc.pid))
        if proc:
            if not winfront.hide_game_window(proc.pid) and game.running():
                # An unhideable window must not leave an audible orphan behind the lobby.
                self.driver.stop_game()
            elif self.driver.mode == "process":
                self.driver.stop_game()
        self.set_bar = None
        self._game_fronted = None
        self._fronted = ("return", mid)
        try:
            nb = self.parent.master
            if isinstance(nb, ttk.Notebook):
                nb.select(self.parent)
        except tk.TclError:
            pass
        if was_foreground:
            try:
                self.bring_forward(self.parent)
            except Exception:                       # noqa: BLE001 -- focus policy is best effort
                pass

    def _offer_ingame_ui(self, ev):
        """The rematch question in the game (docs/REMATCH_1.2.0.md): the driver hands the server-permitted question to
        the game itself; here only the language may have changed since the driver got its texts."""
        drv = self.driver
        if drv is None or ev.get("t") != "match_result" or not hasattr(drv, "ingame_labels"):
            return False
        drv.ingame_labels(self._ingame_labels())
        return bool(getattr(drv, "ingame_ui_active", False))

    def _ingame_labels(self):
        """Every text of the in-game rematch question, translated ({name} = the opponent, {seconds} the countdown),
        and the keyboard keys bound to Cross and Circle for its hints (the game draws the pad buttons itself)."""
        labels = {"title": t("Rematch?"),
                  "won": t("You won."), "lost": t("You lost."), "draw": t("Draw."),
                  "opp_deciding": t("{name} is deciding...", name="{name}"),
                  "opp_accept": t("{name} wants a rematch!", name="{name}"),
                  "opp_decline": t("{name} does not want a rematch.", name="{name}"),
                  "me_accept": t("You want a rematch. Waiting for {name}...", name="{name}"),
                  "starting": t("Rematch! Starting..."),
                  "me_declined": t("No rematch. Back to the lobby."),
                  "back_to_lobby": t("No rematch. Back to the lobby."),
                  "expired": t("Time is up. Back to the lobby."),
                  "auto": t("Rematch starts in {seconds} s unless you decline.", seconds="{seconds}"),
                  "confirm": t("Rematch"), "cancel": t("No thanks"), "take_back": t("Take it back")}
        for status, text in RESULT_TEXT.items():
            labels["result_" + status] = t(text)
        try:
            files = padmap.Controls.load(_controls_path_for(self.app.settings) or "")
            face = files.face_sources(padmap.KEYS1)
            if files.keyboard_port(padmap.KEYS1) >= 0:
                labels["key_confirm"] = (face.get("cross") or [""])[0][:16]
                labels["key_cancel"] = (face.get("circle") or [""])[0][:16]
        except Exception:                               # noqa: BLE001 -- no key hint is no error
            pass
        return labels

    def _game_forward(self, key):
        """A match starts in the game (its in-game select, else its loading): if the launcher's window is the
        foreground window -- the player just clicked Accept / Rematch / Next game here, the game behind it --
        the game's window goes to the front, as it does when the launcher starts the game. The game reads the
        keyboard only while its own window has the focus (pads work either way). A parked game is revealed without
        taking focus from another program. Once per match; never with Settings "start minimized" (tests)."""
        if key is None or key == self._game_fronted:
            return
        self._game_fronted = key
        try:
            if self.game_in_front() or self.app.settings.get("background"):
                return
            game = getattr(self.app, "game", None)
            proc = getattr(game, "proc", None)
            if proc is not None and game.running():
                winfront.show_game_window(proc.pid)
                if self.launcher_in_front():
                    self.bring_game_forward(proc.pid)
        except Exception:                           # noqa: BLE001 -- a window that cannot come forward is no error
            pass

    def _focus_games(self):
        """Game handles owned by the launcher/driver, including between two matches."""
        games = []
        for owner in (getattr(self, "app", None), getattr(self, "driver", None)):
            game = getattr(owner, "game", None)
            if game is not None and game not in games:
                games.append(game)
        return games

    def game_in_front(self):
        """Read the foreground process; never raise/restore a window to find it."""
        return any(winfront.process_in_front(getattr(getattr(game, "proc", None), "pid", None))
                   for game in self._focus_games())

    def launcher_in_front(self):
        """Is the launcher's window the foreground window? (Tk thread; tests replace it.)"""
        hwnd = padnav.toplevel_hwnd(self.parent.winfo_toplevel())
        return bool(hwnd) and padnav.window_foreground_check(hwnd)()

    def _answer_result(self, what):
        self.hide_bar()
        if self.driver:
            self.driver.answer(what)
        self.status(t("Result sent; waiting for your opponent's report..."))

    def _rematch(self, accept, swap=False):
        self.view.rematch_sent(bool(accept))
        self.hide_bar()
        if self.driver:
            if swap:
                self.driver.rematch(None, accept, swap=True)      # P1 and P2 the other way round (tk_casual.py)
            else:
                self.driver.rematch(None, accept)
        if accept:
            self.status(t("Rematch offered; waiting for your opponent..."))

    def _fill_lists(self, ev):
        self._last_lobby = ev
        me = self.client.me if self.client else None
        mine = self.client.build.build_id if self.client else None
        entries = []
        rtt_of = {}
        plates = self.view.plates_on()
        challenged = self.chal.challenged_ids()
        self.view.mention_hint.configure(text=t("Mention a player with @name; press Tab to complete.")
                                         if self.client is not None and self.client.mentions_ok() else "")
        for p in ev.get("players", []):
            # another version: that is what matters (no challenge either way), not what they are doing
            same = self.client.compatible(p) if self.client else p["build"] == mine
            status = _word(STATUS_TEXT, p["status"]) if same else t("other version")
            where = tk_search.where_text(p)      # area and language ("EU de"), from a server with search options
            if where:
                status += "  " + where
            # (1.1.5: the best relay both measured, as the server estimates it; measured in a match: no "~")
            ms, measured = _list_ping(self.client, p, me)
            rtt_of[p["id"]] = (ms, measured)
            ping = _ping_cell(ms, measured)
            rating = "" if p["guest"] else p["rating"]
            rec = p.get("record") or [0, 0, 0]
            name = chat.display_name(dict(p, badge=self._player_badge(p))) + (
                self._you_suffix() if me and p["id"] == me["id"] else "")
            edition = edition_note(p, me)
            if edition:
                status += " · " + edition
            main = self.table.fighter_name(p.get("main")) if p.get("main") else ""
            tags = ("me",) if me and p["id"] == me["id"] else ("other",) if not same else ()
            if edition:
                tags += ("edition",)           # keep the status note readable when columns stretch
            if not self.chal.playable(p, me, mine, compatible_build=same):
                tags += ("away",)              # (1.1.9: below the players you can play now)
            if p["id"] in challenged:
                tags += ("challenged",)            # (your open challenge: the accent colour, tk_challenges.py)
            mute = "" if me and p["id"] == me["id"] else t("Unmute") if self._is_muted(p["name"]) else t("Mute")
            if p["id"] in challenged:
                status = self.chal.pending_text(p["id"])
                ping = self.chal.pending_clock(p["id"])
                mute = t("Cancel")
            entries.append((p["id"], (name, rank_text(p, plates), rating, _record(rec), main, status, ping, mute),
                            self.view.player_image(ms, p), tags, p, ms))
        self._list_rtt = rtt_of
        tklist.sync(self.tv_players, self.chal.order_players(entries, (me or {}).get("id")))
        rows = []
        for r in ev.get("rooms", []):
            same = self.client.compatible(r) if self.client else r["build"] == mine
            state = " ".join([_word(ROOM_STATE_TEXT, r["status"])] + self.rooms_ui.list_state(r)
                             + ([t("(other version)")] if not same else [])
                             + ([t("ranked")] if r["ranked"] else [])
                             + ([tk_search.where_text(r)] if tk_search.where_text(r) else []))
            # the lock: nobody can join it now -- or only with its password / invite code
            closed = r["status"] != "open" or not same or bool(r.get("private"))
            ms, measured = rtt_of.get(r["owner"].get("id"), (None, False))
            rows.append((r["id"], (r["name"], r["owner"]["name"], state, _ping_cell(ms, measured)),
                         self.view.room_image(closed), ("closed",) if closed else ()))
        tklist.sync(self.tv_rooms, rows)
        _reselect(self.tv_rooms)
        self._queue_status()

    def _answer(self, accept):
        cid, self.challenge = self.challenge, None
        self.hide_bar()
        if cid:
            self.call(self.client.answer_challenge, cid, accept)

    def _ready_text(self):
        """The blind ready check: only the ping and the rules, and the seconds left."""
        m = self.match or {}
        where = ping_text(m.get("ping"))         # (estimated or measured last time, and the likely path: 1.1.5)
        left = max(0, int((self.ready_deadline or 0) - time.monotonic() + 0.99)) if self.ready_deadline else 0
        parts = [t("Opponent found")] + ([t("RANKED")] if m.get("ranked") else []) + tk_rules.rules_parts(m) + [
            where, t("accept within {seconds} s?", seconds=left)]
        return " -- ".join(parts)

    def _tick_ready(self):
        """Keep the countdown in the ready bar current."""
        if self.ready_deadline is None or self.ready_sent or not self.match or not self.match.get("blind"):
            return
        self.bar_text.set(self._ready_text())

    def _ready(self, accept):
        m = self.match
        if not m:
            return
        drv = self.driver
        if drv is not None and getattr(drv, "_challenger", None) is not None:
            if not drv.challenger_ready(accept):
                return
        else:
            self.call(self.client.ready, accept, m["match"])
        self.ready_sent = bool(accept)
        self.show_bar(self.bar_text.get() + (" -- " + t("waiting for the opponent...") if accept else ""), [])

    def _show_lag(self, ev):
        """After a match: ping X should mean Y frames behind, it was Z -- and a way out when it was worse."""
        self.lag = ev
        text = lag.describe_event(ev)
        self.match_var.set(t("Lag check: {text}", text=text))
        self.status(t("Lag check: {text}", text=text))
        if self.rematch_bar is not None:
            self._show_rematch_bar()
        elif self.set_bar is not None:
            self._show_set_bar()

    def _set_ended(self, ev):
        self.set_locked = False
        if (ev.get("rated") or ev.get("casual")) and ev.get("games"):
            # a ranked set is over: its result and its one rating change, on the last game's result card
            self.set_bar = None
            text = sets.result_text(ev)
            if ev.get("tournament") and ev.get("status") not in ("confirmed", "forfeit"):
                text = t("The set has no result; the tournament calls it again or its organizer decides")
            w = ev.get("wins") or [0, 0]
            self.set_var.set(sets.status_text(dict(ev, state="ended")) if ev.get("casual") else
                             t("Set {mine}-{theirs}", mine=w[0], theirs=w[1]))
            self.status(text if text.endswith(".") else text + ".")
            if self.last_result is not None:
                res = ev.get("result")
                self.view.result(self.last_result, True if res == "win" else False if res == "loss" else None, text,
                                 set_end=ev)
            if ev.get("reason") == "decided" and self.rematch_bar is not None:
                self.rematch_bar = (text if len(text) < 70 else t("Rematch? (a new set)"), self.rematch_bar[1])
                self._show_rematch_bar()          # a rematch is a new set
            else:
                self.rematch_bar = None
                self.hide_bar()
            if self.client:
                self._show_me()
                self._set_actions()
            # the set is over and the game waits for a choice (once: the last game's result may have done it)
            self._come_forward(("result", (self.last_result or {}).get("match")))
            return
        if self.rematch_bar is not None:
            self.rematch_bar = None
            self.hide_bar()
        reason, by = ev.get("reason"), ev.get("by")
        if reason == "lag":
            self.status(t("You left after the lag check. No penalty, no rating change.") if by == "you" else
                        t("Your opponent left after the lag check. No penalty for anyone."))
        elif by == "opponent":
            self.status(t("Your opponent left. The set is over."))
        if self.client:
            self._set_actions()

    def _show_rematch_bar(self):
        text, opp = self.rematch_bar
        buttons = [(t("Rematch {name}", name=opp), lambda: self._rematch(True), "cross"),
                   *self.casual.rematch_buttons(),            # Rematch: swap sides (Triangle), casual by choice
                   (t("Next game"), self._next_game),
                   (t("Leave"), lambda: self._rematch(False), "circle"),
                   (t("Block {name}", name=opp), lambda: self.block_opponent(opp))]
        check = self.lag
        if check and lag.lagged(check.get("verdict")) and check.get("can_leave"):
            buttons.insert(3, (t("Leave: too laggy"), self._leave_for_lag))
        self.show_bar(text, buttons)

    def _next_game(self):
        """After a game: no rematch, search again the way the player searched last."""
        mode = self._pad_search_mode()
        self.rematch_bar = None
        self._rematch(False)
        if mode:
            self.do_queue(mode)

    def _leave_for_lag(self):
        self.hide_bar()
        self.rematch_bar = None
        self.set_bar = None
        self.call(self.client.leave_set, "lag", then=lambda _r: self.status(
            t("You left after the lag check. No penalty, no rating change.")))

    # ------------------------------------------------------------------ ranked sets (best of 3)
    def _show_set_bar(self):
        """Between two games of a ranked set: the countdown to the next game (no vote), and a way out."""
        info, slot, _end = self.set_bar
        buttons = [(t("Leave set") if info.get("casual") else t("Leave set (counts as a loss)"),
                    self._leave_set, "circle")]
        check = self.lag
        if check and lag.lagged(check.get("verdict")) and check.get("can_leave"):
            buttons.insert(0, (t("Leave: too laggy"), self._leave_for_lag))
        self.show_bar(self._set_bar_text(), buttons)

    def _set_bar_text(self):
        info, slot, end = self.set_bar
        nxt = dict(info.get("next") or {}, **{"in": max(0.0, end - time.monotonic())})
        return sets.status_text(dict(info, next=nxt), slot)

    def _tick_set(self):
        """Keep the countdown in the set bar current."""
        if self.set_bar is not None and self.bar_spec:
            self.bar_text.set(self._set_bar_text())

    def _leave_set(self):
        info = self.set_bar[0] if self.set_bar is not None else {}
        if info.get("tournament"):
            ok = self.ask_yes_no(t("Leave the tournament set"),
                                 t("Leave this tournament set?\n\nYou lose the set."), parent=self.parent)
        elif info.get("casual"):
            ok = self.ask_yes_no(t("Leave the casual set"),
                                 t("Leave this casual set?\n\nCompleted games keep their results. No set penalty or rating change."),
                                 parent=self.parent)
        else:
            ok = self.ask_yes_no(t("Leave the ranked set"),
                                 t("Leave this ranked set?\n\nLeaving a ranked set counts as losing it."),
                                 parent=self.parent)
        if not ok:
            return
        self.hide_bar()
        self.set_bar = None
        self.call(self.client.leave_set)

    def _show_result(self, ev):
        self.match = None
        self.last_result = ev
        if hasattr(self.app, "report_problem") and not self.report_btn.winfo_ismapped():
            self.report_btn.pack(side="right")
        st = ev["status"]
        text = _word(RESULT_TEXT, st)
        if ev.get("reason") and ev["reason"] in REASON_TEXT:
            text += " (" + _word(REASON_TEXT, ev["reason"]) + ")"
        mine = None
        if ev.get("winner") is not None and self.driver is not None and self.driver.session_ticket is not None:
            mine = ev["winner"] == self.driver.session_ticket.slot
        self.view.result(ev, mine, text)              # the result card: banner, score, rating, rank
        if st in ("confirmed", "onesided", "forfeit", "resolved"):
            text = (t("You won.") + " " if mine else t("You lost.") + " " if mine is False else "") + text
        r = ev.get("rating")
        if r:
            text += "; " + t("rating {rating} ({delta})", rating=f"{r['after']['r']:.0f}", delta=f"{r['delta']:+.0f}")
            after = r.get("rank_after") or {}
            if r.get("event") == "promoted":
                text += " -- " + t("PROMOTED to {rank}!", rank=after.get("rank"))
            elif r.get("event") == "demoted":
                text += " -- " + t("demoted to {rank}", rank=after.get("rank"))
            elif r.get("event") == "placed":
                text += " -- " + t("placed at {rank}", rank=after.get("rank"))
            elif after.get("placement"):
                text += " -- " + t("placement {done}/{total}", done=after["placement"][0], total=after["placement"][1])
        self.status(text + ".")
        self.hide_bar()
        s = ev.get("set") or {}
        slot = self.driver.session_ticket.slot if self.driver and self.driver.session_ticket else 0
        if s.get("rated") or s.get("casual"):
            self.set_var.set(sets.status_text(dict(s, next=None), slot))     # the cards' gold tag (no countdown)
        if (s.get("rated") or s.get("casual")) and s.get("next"):
            # the set goes on by itself: count down to the next game
            self.set_bar = (s, slot, time.monotonic() + float(s["next"].get("in") or 0))
            self._show_set_bar()
        elif ev.get("rematch_window"):
            opp = (self.driver.session_ticket.opponent.get("name") if self.driver and self.driver.session_ticket
                   else t("your opponent"))
            self.rematch_bar = (text if len(text) < 60 else t("Rematch?"), opp)
            self._show_rematch_bar()
        if self.client and self.client.me:
            self._show_me()
        self._come_forward(("result", ev.get("match")))

    # ------------------------------------------------------------------ controller (padnav.py)
    # A pad or arcade stick runs the whole online loop: Cross (A) accepts a found match or a challenge,
    # starts the rematch, and searches; Circle (B) declines, leaves, and stops the search. Which stick
    # button is Cross comes from the game's controls.ini. Triangle (Y) is Rematch: swap sides after a casual
    # match by choice (tk_casual.py); the stage is chosen in the launcher, never on the pad.
    def _tab_viewable(self):
        return bool(self.parent.winfo_viewable())

    def start_pad(self, sources=None, foreground=None, clock=None, thread=True):
        """Start reading controllers (once). The launcher does it when the tab is first shown. Tests
        pass fake sources and a clock, and drive `tab.pad.step(now)` themselves with thread=False."""
        if self.pad is not None:
            return self.pad
        if sources is None:
            if os.environ.get("T5_PAD_NAV") == "0":
                self._pad_info()
                return None
            sources = padnav.default_sources(log=_launcher_log)
            if not sources:                 # (not Windows, no scripted pad)
                return None
        if foreground is None:
            foreground = padnav.ForegroundCheck(self.parent)
        settings = self.app.settings
        files = padmap.ControlsFile(lambda: _controls_path_for(settings))
        self.pad = padnav.PadNav(sources, controls=files, foreground=foreground, **({"clock": clock} if clock else {}))
        self.pad.enabled = bool(self.pad_var.get())
        self.pad.visible = self._safe_visible()
        if thread:
            self.pad.start()
        return self.pad

    def _safe_visible(self):
        try:
            return bool(self.pad_visible())
        except tk.TclError:
            return False

    def _pad_toggle(self):
        self._save_cfg()
        if self.pad is not None:
            self.pad.enabled = bool(self.pad_var.get())
        self._pad_relabel()
        self._pad_info()

    def _pad_on(self):
        return self.pad is not None and bool(self.pad_var.get()) and self.pad.has_devices()

    def _pad_label(self, text, button):
        """'Accept' -> 'Accept (A)' while a pad is plugged in: the controller button that presses it."""
        if button and self._pad_on():
            name = self.pad.label(button)
            if name:
                return f"{text} ({name})"
        return text

    def _pad_search_mode(self):
        """The search the controller's A button starts: the one used last, else ranked (accounts), else quick."""
        on = {k: str(self.actions[k].cget("state")) == "normal" for k in ("ranked", "quick")}
        last = self.cfg.get("last_search")
        for mode in ([last] if last in on else []) + ["ranked", "quick"]:
            if on.get(mode):
                return mode
        return None

    def _pad_plan(self):
        """What the controller buttons do right now: {'cross': (action key or None, command), ...}."""
        plan = {}
        if self.client is None:
            return plan
        cs = getattr(self, "charsel", None)
        if cs is not None and cs.is_open():        # the character select grid: pick / close (tk_charsel.py)
            return cs.pad_plan()
        if self.bar.winfo_manager():               # a question is up: its own buttons answer, nothing else
            return {b: (None, fn) for b, fn in self.bar_pad.items()}
        if str(self.actions["cancel"].cget("state")) == "normal":
            plan["circle"] = ("cancel", self.actions["cancel"].invoke)
        mode = self._pad_search_mode()
        if mode:
            plan["cross"] = (mode, self.actions[mode].invoke)
        aw = self.actions.get("room_autowatch")      # in a room: Triangle (Y) = "Automatically watch" on / off
        if aw is not None and str(aw.cget("state")) == "normal":
            plan["triangle"] = ("room_autowatch", aw.invoke)
        return plan

    def _pad_relabel(self):
        """Put the controller button names on the buttons that the pad presses (and take them off)."""
        if not hasattr(self, "pad_var"):
            return                                   # (the UI is still being built)
        plan = self._pad_plan() if self._pad_on() else {}
        for key, b in self.actions.items():
            pb = next((pb for pb, (k, _fn) in plan.items() if k == key), None)
            text = self._pad_label(self.action_text[key], pb)
            if str(b.cget("text")) != text:
                b.configure(text=text)
        for b, label, pb in self.bar_spec:
            text = self._pad_label(label, pb)
            try:
                if str(b.cget("text")) != text:
                    b.configure(text=text)
            except tk.TclError:
                pass

    def _pad_info(self):
        p = self.pad
        if p is None and os.environ.get("T5_PAD_NAV") == "0":
            text = t("Controller navigation is disabled by T5_PAD_NAV=0.")
        elif not self.pad_var.get():
            text = t("Controller off.")
        elif p is None or not p.stats["polls"]:
            text = ""
        elif not p.has_devices():
            text = t("No controller found.")
        else:
            text = t("Controller: {summary}", summary=p.summary)
        if text != self.pad_info_var.get():
            self.pad_info_var.set(text)

    def _pad_tick(self):
        """Every poll: tell the pad thread whether the tab is showing, refresh the names, run the presses."""
        p = self.pad
        if p is None:
            self._pad_info()
            return
        p.visible = self._safe_visible()
        p.enabled = bool(self.pad_var.get())
        if p.generation != self._pad_gen:
            self._pad_gen = p.generation
            self._pad_relabel()
        self._pad_info()
        try:
            while True:
                self._pad_press(p.events.get_nowait())
        except queue.Empty:
            pass

    def _pad_press(self, ev):
        p = self.pad
        now = p.clock()
        if now - ev.t > PAD_STALE_S or now < self._pad_until:
            return
        # The pad thread looked at the foreground window when it saw the press; look again, since a dialog
        # or the game may have come forward since. The same for the tab and the switch.
        if not (self.pad_var.get() and p.foreground_now() and self._safe_visible()):
            return
        act = self._pad_plan().get(ev.button)
        if act is None:
            return
        if act[0] is None and ev.t < self._bar_t + BAR_ARM_S:
            return                  # a question's button, pressed before the question was there to be read
        self._pad_until = now + PAD_COOLDOWN_S
        act[1]()

    # ------------------------------------------------------------------ problem report
    def do_report(self):
        fn = getattr(self.app, "report_problem", None)
        if fn:
            fn()

    def report_identity(self):
        """(lobby name, "account" | "guest" | "") for a problem report sent to the developer (launcher/report_send.py):
        the player logged in now, else the remembered account login, else the name typed in the tab (a guest)."""
        c = self.client
        if c is not None and c.me:
            return c.me.get("name", ""), "guest" if c.me.get("guest") else "account"
        s = self._saved_session()
        if s and s.get("name"):
            return str(s["name"]), "account"
        name = (self.cfg.get("name") or "").strip()
        return (name, "guest") if name else ("", "")

    def report_info(self):
        """Technical lines about the lobby and the last match for the problem report. No names,
        addresses, keys or tokens: the report tool cleans every file again, this is the first filter."""
        L = []

        def add(label, fn):
            try:
                L.append(f"{label}: {fn()}")
            except Exception as e:      # noqa: BLE001 -- whatever is missing stays out
                L.append(f"{label}: ? ({e})")
        c = self.client
        add("Server", lambda: self._server_key())
        add("Logged in", lambda: "no" if not (c and c.me) else ("as a guest" if c.me.get("guest") else "with an account"))
        add("Encrypted connection", lambda: bool(c and c.tls))
        add("Ping to the server (ms)", lambda: f"{c.server_rtt:.0f}" if c and c.server_rtt else "?")
        add("Game mode setting", lambda: self.cfg.get("game_mode", "auto"))
        add("Windows Firewall", lambda: "not checked" if self.fw_status is None else
            f"{self.fw_status.state}, blocks {', '.join(self.fw_status.blocked) or 'nothing'}, programs "
            f"{self.fw_status.programs}, network profile {self.fw_status.profiles or 'unknown'}"
            + (f", a match showed {self.fw_seen}" if self.fw_seen else ""))
        d = self.driver
        if d is not None:
            add("Match driver mode", lambda: d.mode)
            add("Games that failed to answer", lambda: d.ctl_failures)
            add("Speed of this PC in its last match (fps)", lambda: d.last_fps)
            add("Matches reported", lambda: [(h[0], h[1].get("source")) for h in d.history[-6:]])
            t = d.session_ticket
            if t is not None:
                add("Last match", lambda: (f"id {t.match_id}, {t.role} slot {t.slot}, path {t.path}, ping {t.rtt_ms:.0f} ms, "
                                           f"jitter {t.jitter_ms:.0f} ms, delay {t.delay}, rounds {t.rounds}, "
                                           f"ranked {t.ranked}, input delay {t.input_delay}, build {t.build}"))
        r = self.last_result
        if r:
            keep = ("match", "status", "reason", "winner", "score", "blame", "ranked", "fight", "rematch_window")
            add("Last result", lambda: {k: r.get(k) for k in keep})
        return "\n".join(L) + "\n"

    # ------------------------------------------------------------------ launcher hooks
    def on_show(self):
        self.check_firewall()
        self.start_pad()
        if self.client:
            self._set_actions()
        else:
            self.try_saved_login()

    def on_close(self):
        if self._closed:
            return
        self._closed = True
        self._chat_pending = None
        self.private_chat.reset()
        if self._after is not None:
            try:
                self.parent.after_cancel(self._after)
            except (tk.TclError, ValueError):
                pass
            self._after = None
        direct = getattr(self, "direct", None)
        if direct is not None:               # Play by IP: hosting, its session, its game, the router ports
            try:
                direct.close()
            except Exception:   # noqa: BLE001 -- closing the launcher must always finish
                pass
            self.direct = None
        self.spec.stop()
        self._stop_presence(wait=True)
        self.view.close()
        if self.pad is not None:
            self.pad.stop()
            self.pad = None
        if self.driver is not None:
            self.driver.close()
            self.driver = None
        if self.client:
            self.client.close()
            self.client = None
        self.stop_hosting(wait=3.0)

    # ------------------------------------------------------------------ Host for friends
    def do_host(self):
        if self.host_proc is not None:
            self.stop_hosting()
            return
        run_py = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "run.py")
        cmd = [sys.executable, "-u", run_py, "host", "--json", "--stdin-control"] + list(self.host_args)
        if self.map_var.get():
            cmd.append("--map-ports")
        try:
            self.host_proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            self.status(t("Cannot start the lobby server: {error}", error=e))
            return
        self.b_host.configure(text=t("Stop hosting"))
        self.status(t("Starting a lobby server on this PC and asking the router to forward its ports...")
                    if self.map_var.get() else t("Starting a lobby server on this PC..."))
        proc = self.host_proc
        ui_q = self.ui_q
        tab_ref = weakref.ref(self)

        def deliver(ev):
            # Resolve only when the UI polls its queue. A reader finishing after
            # on_close must never own the last reference to Tk objects.
            tab = tab_ref()
            if tab is not None and not tab._closed:
                tab._host_event(proc, ev)

        def read():
            try:
                for line in proc.stdout:
                    try:
                        ev = json.loads(line)
                    except ValueError:
                        continue
                    ui_q.put(lambda ev=ev: deliver(ev))
            finally:
                proc.stdout.close()
                # The host emits "stopped" before its process exits. Keep owning
                # it until the reader reaps it, without waiting on the UI thread.
                proc.wait()
                try:
                    proc.stdin.close()
                except (OSError, ValueError):
                    pass
                ui_q.put(lambda: deliver({"event": "exited"}))
        threading.Thread(target=read, daemon=True).start()

    def _host_event(self, proc, ev):
        if proc is not self.host_proc:
            return
        kind = ev.get("event")
        if kind == "ready":
            self.host_info = ev
            # Hosting may finish after a login to another server has completed.
            # Account actions must keep that login's server and saved-session key.
            if self.client is None:
                self.server_var.set(ev["local"])
            share = ev.get("internet") or f"{t('<your public IP>')}:{ev['port']}" + (
                f"#{ev['fingerprint']}" if ev.get("fingerprint") else "")
            try:
                self.parent.clipboard_clear()
                self.parent.clipboard_append(share)
            except tk.TclError:
                pass
            self.chat_line(t("Hosting. Friends paste this as their Server (copied to the clipboard):\n  {share}",
                             share=share)
                           + (t("\n  same network: {lan}", lan=ev["lan"]) if ev.get("lan") else "")
                           + ("" if ev.get("mapped") else t("\n  Forward TCP+UDP 7781 and UDP 7782 on your router "
                                                            "(or tick 'Open router ports').")))
            self.status(t("Hosting a lobby on this PC. Log in to join it yourself."))
            self.view.hosting(ev)
        elif kind == "error":
            self.status(t("Hosting failed: {message}", message=translate_message(ev.get("message"))), error=True)
        elif kind == "exited":
            self.host_proc = None
            self.host_info = None
            self.view.hosting(None)
            self.b_host.configure(text=t("Host for friends"))
            if kind == "exited" and proc.poll() not in (0, None):
                folder = "%LOCALAPPDATA%\\T5DR Online\\lobby-host\\logs"
                if self.recomp_data:
                    folder = os.path.join(self.recomp_data, "lobby-host", "logs")
                self.status(t("The lobby server stopped (exit code {code}); see its log in {folder}.",
                              code=proc.returncode, folder=folder))
            else:
                self.status(t("Stopped hosting."))

    def stop_hosting(self, wait=0.0):
        proc = self.host_proc
        if proc is None:
            return
        try:
            proc.stdin.write("stop\n")
            proc.stdin.flush()
        except (OSError, ValueError):
            pass
        finally:
            try:
                proc.stdin.close()
            except (OSError, ValueError):
                pass
        if wait:
            try:
                proc.wait(wait)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def fighters_random():
    return fighters.RANDOM


def _launcher_log(text):
    """A line in launcher.log when the launcher runs this tab (Rich Presence notes); nothing otherwise."""
    core = sys.modules.get("core")              # (the launcher's module, imported by the launcher itself)
    if core is not None and hasattr(core, "log"):
        try:
            core.log(text)
        except Exception:       # noqa: BLE001 -- the log is best effort
            pass


# ---------------------------------------------------------------------- standalone (testing)
class _FakeSettings(dict):
    path = os.path.join(os.getcwd(), "launcher.json")
    out_dir = os.getcwd()


class _StubGame:
    def __init__(self, env):
        import subprocess
        import sys
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.makedirs(os.path.join(os.getcwd(), "logs"), exist_ok=True)
        self.log_path = os.path.join(os.getcwd(), "logs", f"stub-{int(time.time())}.log")
        with open(self.log_path, "w") as lf:
            self.proc = subprocess.Popen([sys.executable, os.path.join(here, "tools", "stub_game.py")],
                                         env=dict(os.environ, T5_STUB_SECONDS="35", T5_STUB_LINGER="60", **env),
                                         stdout=lf, stderr=lf)

    def running(self):
        return self.proc.poll() is None

    def stop(self):
        if self.running():
            self.proc.kill()


class _FakeApp:
    """Enough of the launcher to run the tab alone: a test build id and the stub game."""

    def __init__(self):
        self.settings = _FakeSettings(nickname="")
        self.game = None

    def game_state(self):
        return {"ok": True}

    def start_game(self, env):
        self.game = _StubGame(env)
        return self.game

    def set_status(self, text):
        print("[status]", text)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=DEFAULT_SERVER)
    a = ap.parse_args()
    theme.enable_dpi_awareness()
    root = tk.Tk()
    root.title("T5DR Online -- lobby (standalone)")
    root.geometry("1100x780")
    app = _FakeApp()
    tab = OnlineTab(root, app)
    tab.server_var.set(a.server)
    tab._build_info = lambda: (BuildInfo("be80165b84e30b6334baa6d6331b9db4ffd5a6a4", "standalone", "dev"), None)
    root.protocol("WM_DELETE_WINDOW", lambda: (tab.on_close(), root.destroy()))
    root.after(200, tab.on_show)        # (the launcher calls this when the tab is selected)
    root.mainloop()


if __name__ == "__main__":
    main()
