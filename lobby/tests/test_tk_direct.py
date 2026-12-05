"""The Play by IP window (tk_direct.py) on a real Online tab, with a fake controller in place of
direct_play.DirectPlay (DESIGN_P1 3.2): the card on the login view opens it; every status, reason and port key
renders a sentence; the guards (not built, logged in, a game running, busy); double clicks; Enter / Escape; close
in every state (the controller is closed, the timer is gone, the tab forgets the window); the firewall line; the
remembered address (a damaged value is ignored); the other PC's address never reaches the tab's status line; a
login while a session runs is refused."""
import json
import os
import re
import time
import unittest

import util
from util import BUILD

try:
    import tkinter as tk
    from t5lobby import fwcheck, tk_direct
    from test_tk_tab import FakeGame, TkBase
except ImportError:      # pragma: no cover
    tk = None
    TkBase = unittest.TestCase


STATUS_PARAMS = {"name": "Mira", "ms": 41.5, "delay": 2, "mine": 3, "theirs": 1, "port": 7810}
STATES_FOR = {"idle": "idle", "host_wait": "hosting", "host_candidate": "hosting", "join_connecting": "connecting",
              "opening": "opening", "measuring": "opening", "starting": "starting", "playing": "playing",
              "playing_nolink": "playing", "result_wait": "result", "result_won": "result", "result_lost": "result",
              "result_draw": "result", "result_void": "result", "result_void_conn": "result",
              "result_quit_them": "result", "result_quit_me": "result", "again_wait": "result",
              "again_offer": "result"}
REASONS = ("stopped", "host_timeout", "left_me", "left", "closed", "lost", "timeout", "restart", "unreachable",
           "no_answer", "version", "build", "busy", "later", "udp", "udp_host", "bad_setup", "protocol",
           "bad_address", "ipv6", "port_tcp_busy", "port_udp_busy", "game_failed")
PORT_KEYS = ("working", "open", "open_noaddr", "partial", "none", "off", "shared")


def fire(widget, sequence):
    """Run the widget's own binding for `sequence` (a withdrawn window never has the keyboard focus, so a
    generated key event would not reach it)."""
    script = widget.bind(sequence)
    m = re.search(r"\[(\S+) ((?:%\S ?)+)\]", script)
    assert m, script
    args = [str(widget) if tok == "%W" else "0" for tok in m.group(2).split()]
    return widget.tk.call(m.group(1), *args)


class FakePlay:
    """The controller's interface (DESIGN_P1 3.2) with state set by the test."""
    made = []

    def __init__(self, **kw):
        self.kw = kw
        self.state = "idle"
        self.status = ("idle", {})
        self.info = {}
        self.driver = None
        self.calls = []
        self.changed = False
        self.host_result = True
        self.join_result = True
        FakePlay.made.append(self)

    @property
    def busy(self):
        return self.state not in ("idle", "ended")

    def set(self, state, key, params=None, **info):
        self.state, self.status = state, (key, dict(params or {}))
        self.info.update(info)
        self.changed = True

    def host(self):
        self.calls.append("host")
        if not self.host_result:
            self.set("idle", "port_tcp_busy", {"port": 7810})
            return False
        self.set("hosting", "host_wait", lan_ip="192.168.1.20", tcp=7810, udp=7811, ports="working")
        return True

    def join(self, address):
        self.calls.append(("join", address))
        if not self.join_result:
            self.set("ended", "bad_address")
            return False
        self.set("connecting", "join_connecting")
        return True

    def stop(self):
        self.calls.append("stop")
        self.set("ended", "stopped" if self.state == "hosting" else "left_me")

    def play_again(self):
        self.calls.append("play_again")

    def tick(self):
        c, self.changed = self.changed, False
        return c

    def close(self, wait=3.0):
        self.calls.append("close")
        self.state = "ended"


@unittest.skipIf(tk is None, "no tkinter")
class TkDirectTest(TkBase):
    def setUp(self):
        super().setUp()
        FakePlay.made = []
        self.tab.direct_play_factory = FakePlay
        self.fw_calls = []
        self.tab.check_firewall = lambda force=False: self.fw_calls.append(force)

    def open(self):
        self.tab.b_direct.invoke()
        w = self.tab.direct
        self.assertIsNotNone(w)
        return w

    def hosting(self):
        w = self.open()
        w.host_button.invoke()
        play = w.play
        self.assertEqual(play.calls, ["host"])
        w._tick()
        return w, play

    # ------------------------------------------------------------------ the card and the window
    def test_card_opens_one_hidden_window(self):
        tab = self.tab
        self.assertEqual(str(tab.b_direct.cget("style")), "Card.TButton")
        self.assertTrue(tab.b_direct.winfo_ismapped() or tab.b_direct.winfo_manager() == "grid")
        # the card is in the side column, outside the guest pane: there in every login mode
        for mode in ("login", "register", "guest"):
            tab.view.mode_var.set(mode)
            tab.view._mode_changed(save=False)
            self.assertEqual(tab.b_direct.winfo_manager(), "grid")
        w = self.open()
        self.assertEqual(w.window.state(), "withdrawn")       # (the test's hidden window)
        self.assertIs(self.open(), w)                          # a second click: the same window
        self.assertEqual(FakePlay.made, [])                    # no controller before Host / Join
        self.assertEqual(w.status_var.get(), tk_direct.status_text("idle"))
        for b in (w.stop_button, w.leave_button, w.again_button):
            self.assertTrue(b.instate(["disabled"]))
        for b in (w.host_button, w.join_button):
            self.assertFalse(b.instate(["disabled"]))

    def test_controller_gets_the_tab_hooks(self):
        hook, inbound = object(), object()
        self.tab.direct_driver_hook = hook
        self.tab.direct_test_inbound = inbound
        w, play = self.hosting()
        kw = play.kw
        self.assertIs(kw["build"], BUILD)
        self.assertIs(kw["driver_hook"], hook)
        self.assertIs(kw["test_inbound"], inbound)
        self.assertIs(kw["table"], self.tab.table)
        self.assertIs(kw["settings"], self.app.settings)
        self.assertEqual(kw["workdir"], os.path.join(self.dir, "logs", "direct"))
        self.assertEqual(kw["name"], "TabUser")
        self.assertTrue(callable(kw["launch"]) and callable(kw["always_left"]) and callable(kw["screen_side"]))
        self.assertIsInstance(kw["ingame_labels"], dict)
        for k in ("char", "caps", "mode", "game_files", "ingame_rematch"):
            self.assertIn(k, kw)
        # launch starts the game through the app
        g = kw["launch"]({"T5_NET_MODE": "host"})
        self.assertIs(g, self.app.games[-1])

    def test_no_factory_and_no_direct_play_module_shows_a_sentence(self):
        # a launcher without direct_play (it exists now: its import is made to fail for this test)
        import sys
        from unittest import mock

        import t5lobby
        self.tab.direct_play_factory = None
        missing = object()
        attr = t5lobby.__dict__.pop("direct_play", missing)
        try:
            with mock.patch.dict(sys.modules, {"t5lobby.direct_play": None}):
                w = self.open()
                w.host_button.invoke()
        finally:
            if attr is not missing:
                t5lobby.direct_play = attr
        self.assertIsNone(w.play)
        self.assertEqual(w.status_var.get(), "Play by IP is not available in this launcher.")

    # ------------------------------------------------------------------ every key renders a sentence
    def test_every_key_renders_a_sentence(self):
        w, play = self.hosting()
        keys = list(STATES_FOR) + ["ended"] + list(REASONS)
        seen = set()
        for key in keys:
            state = STATES_FOR.get(key, "ended")
            for params in (STATUS_PARAMS, {}):
                play.set(state, key, params)
                w._tick()
                text = w.status_var.get()
                self.assertTrue(text and "{" not in text and "}" not in text, (key, params, text))
                self.assertNotEqual(text, tk_direct.UNKNOWN(None), key)
                self.assertEqual(text, tk_direct.status_text(key, params, w._peer_fallback()))
            seen.add(w.status_var.get())
        self.assertIn("Mira", tk_direct.status_text("starting", STATUS_PARAMS))
        self.assertIn("42 ms", tk_direct.status_text("starting", STATUS_PARAMS))
        self.assertIn("3-1", tk_direct.status_text("result_won", STATUS_PARAMS))
        # reasons that mean an error are shown in the error colour
        play.set("ended", "unreachable", {"port": 7810})
        w._tick()
        self.assertEqual(str(w.status_label.cget("style")), "Card.error.TLabel")
        play.set("hosting", "host_wait")
        w._tick()
        self.assertEqual(str(w.status_label.cget("style")), "Card.TLabel")
        # an unknown key: a sentence, never the key
        play.set("ended", "no_such_key_xyz")
        w._tick()
        self.assertEqual(w.status_var.get(), tk_direct.UNKNOWN(None))
        self.assertNotIn("no_such_key_xyz", w.status_var.get())

    def test_port_lines(self):
        w, play = self.hosting()
        info = {"lan_ip": "192.168.1.20", "public_ip": "203.0.113.5", "tcp": 7810, "udp": 7811}
        for key in PORT_KEYS:
            for extra in (info, {}):
                text = tk_direct.ports_text(dict(extra, ports=key))
                self.assertTrue(text and "{" not in text, (key, extra))
        self.assertEqual(tk_direct.ports_text({}), "")
        self.assertIn("203.0.113.5", tk_direct.ports_text(dict(info, ports="open")))
        self.assertIn("203.0.113.5:8810", tk_direct.ports_text(dict(info, ports="open", tcp=8810)))
        self.assertIn("router's status page", tk_direct.ports_text(dict(info, ports="open", public_ip=None)))
        self.assertIn("192.168.1.20", tk_direct.ports_text(dict(info, ports="off")))
        # in the window: the home network line and the port line while hosting
        play.set("hosting", "host_wait", ports="open", public_ip="203.0.113.5")
        w._tick()
        self.assertEqual(w.own_addr_var.get(), "In the same home network your friend types: 192.168.1.20")
        self.assertIn("Your friend types: 203.0.113.5", w.ports_var.get())
        play.set("hosting", "host_wait", strangers=3)
        w._tick()
        self.assertIn("3", w.strangers_var.get())
        # garbage from the controller is never shown
        play.set("hosting", "host_wait", lan_ip="evil{name}", public_ip="1.2.3.4; rm", tcp="x", udp=True,
                 strangers=float("nan"))
        w._tick()
        self.assertEqual(w.own_addr_var.get(), "")
        self.assertNotIn("evil", w.ports_var.get() + w.strangers_var.get())
        # a match: the host's lines go away
        play.set("playing", "playing", {"name": "Mira"})
        w._tick()
        self.assertEqual((w.own_addr_var.get(), w.ports_var.get()), ("", ""))

    def test_only_a_valid_name_is_shown(self):
        w, play = self.hosting()
        for bad in ("{0}", "A" * 40, "x\ny", " lead", 5, None):
            play.set("playing", "playing", {"name": bad})
            w._tick()
            self.assertEqual(w.status_var.get(), "Playing against Player 2.")
        play.set("playing", "playing", {"name": "Mira", "ms": "41", "delay": float("inf")})
        w._tick()
        self.assertEqual(w.status_var.get(), "Playing against Mira.")
        # an end reason without a name (left, closed): the checked name of this session, never a bad one
        for key, text in (("left", "Mira left. The session is over."),
                          ("closed", "Mira closed the game. The session is over.")):
            play.set("ended", key, {}, name="Mira")
            w._tick()
            self.assertEqual(w.status_var.get(), text)
        for bad in ("{0}", "x\ny", 5):
            play.set("ended", "left", {}, name=bad)
            w._tick()
            self.assertEqual(w.status_var.get(), "Player 2 left. The session is over.")
        play.info.pop("name", None)
        play.set("starting", "starting", {"name": "Mira", "ms": "41", "delay": 2})
        w._tick()
        self.assertEqual(w.status_var.get(), "Starting the match against Mira...")

    # ------------------------------------------------------------------ guards
    def test_guard_not_built(self):
        self.tab._build_info = lambda: (None, "The game is not built.")
        w = self.open()
        w.host_button.invoke()
        self.assertEqual(FakePlay.made, [])
        self.assertEqual(w.status_var.get(), "The game is not built.")
        w.addr_var.set("203.0.113.5")
        w.join_button.invoke()
        self.assertEqual(FakePlay.made, [])

    def test_guard_logged_in(self):
        class Client:
            def close(self):
                pass
        w = self.open()
        self.tab.client = Client()
        try:
            w.host_button.invoke()
            self.assertEqual(FakePlay.made, [])
            self.assertIn("Log out of the lobby first", w.status_var.get())
        finally:
            self.tab.client = None

    def test_guard_game_running(self):
        self.app.game = FakeGame({})
        w = self.open()
        w.addr_var.set("203.0.113.5")
        w.join_button.invoke()
        self.assertEqual(FakePlay.made, [])
        self.assertEqual(w.status_var.get(), "A game is already running. Close it first.")
        self.app.game.stop()
        w.join_button.invoke()
        self.assertEqual(len(FakePlay.made), 1)

    def test_empty_address_and_refused_address(self):
        w = self.open()
        w.addr_var.set("   ")
        w.join_button.invoke()
        self.assertEqual(FakePlay.made, [])
        self.assertEqual(w.status_var.get(), tk_direct.status_text("bad_address"))
        w.addr_var.set("host.example")

        def factory(**kw):
            p = FakePlay(**kw)
            p.join_result = False
            return p
        self.tab.direct_play_factory = factory
        w.join_button.invoke()
        play = w.play
        self.assertEqual(play.calls, [("join", "host.example")])    # (the controller parses the address)
        w._tick()
        self.assertEqual(w.status_var.get(), tk_direct.status_text("bad_address"))
        self.assertFalse(w.join_button.instate(["disabled"]))    # (ended: try again)

    def test_host_port_taken(self):
        w = self.open()

        def factory(**kw):
            p = FakePlay(**kw)
            p.host_result = False
            return p
        self.tab.direct_play_factory = factory
        w.host_button.invoke()
        w._tick()
        self.assertIn("TCP port 7810 is in use", w.status_var.get())
        self.assertFalse(w.host_button.instate(["disabled"]))

    # ------------------------------------------------------------------ double clicks
    def test_double_clicks(self):
        w, play = self.hosting()
        self.assertTrue(w.host_button.instate(["disabled"]) and w.join_button.instate(["disabled"]))
        w.do_host()
        w.do_join()
        w.host_button.invoke()
        self.assertEqual(play.calls, ["host"])
        self.assertEqual(len(FakePlay.made), 1)
        # Stop twice: once
        self.assertEqual(str(w.stop_button.cget("text")), "Stop hosting")
        w.stop_button.invoke()
        w.stop_button.invoke()
        w.do_stop()
        self.assertEqual(play.calls, ["host", "stop"])
        w._tick()
        self.assertEqual(w.status_var.get(), "Hosting stopped.")
        # Play again twice: one vote
        w.host_button.invoke()
        play2 = w.play
        self.assertIsNot(play2, play)
        self.assertIn("close", play.calls)                     # the ended controller was closed first
        play2.set("result", "result_won", {"name": "Mira", "mine": 2, "theirs": 0})
        w._tick()
        self.assertFalse(w.again_button.instate(["disabled"]))
        w.again_button.invoke()
        w.again_button.invoke()
        w.do_again()
        self.assertEqual(play2.calls.count("play_again"), 1)
        self.assertTrue(w.again_button.instate(["disabled"]))
        # the next match's result can be voted on again
        play2.set("playing", "playing", {"name": "Mira"})
        w._tick()
        play2.set("result", "result_lost", {"name": "Mira", "mine": 1, "theirs": 2})
        w._tick()
        w.again_button.invoke()
        self.assertEqual(play2.calls.count("play_again"), 2)

    def test_again_not_offered_after_a_void_result(self):
        w, play = self.hosting()
        play.set("result", "result_void", {"name": "Mira"})
        w._tick()
        self.assertTrue(w.again_button.instate(["disabled"]))
        play.set("result", "result_won", {"name": "Mira"}, again=False)
        w._tick()
        self.assertTrue(w.again_button.instate(["disabled"]))
        play.set("result", "again_offer", {"name": "Mira"}, again=True)
        w._tick()
        self.assertFalse(w.again_button.instate(["disabled"]))
        self.assertFalse(w.leave_button.instate(["disabled"]))
        w.leave_button.invoke()
        self.assertEqual(play.calls[-1], "stop")

    # ------------------------------------------------------------------ keyboard
    def test_enter_joins_and_escape_closes(self):
        w = self.open()
        w.addr_var.set("203.0.113.5:7810")
        fire(w.addr_entry, "<Return>")
        self.assertEqual(len(FakePlay.made), 1)
        play = w.play
        self.assertEqual(play.calls, [("join", "203.0.113.5:7810")])
        fire(w.addr_entry, "<Return>")                        # busy: a second Enter does nothing
        self.assertEqual(play.calls, [("join", "203.0.113.5:7810")])
        # Escape while connecting: closes without a question
        asked = []
        self.tab.ask_yes_no = lambda *a, **k: asked.append(a) or False
        fire(w.window, "<Escape>")
        self.assertEqual(asked, [])
        self.assertFalse(w.alive())
        self.assertIn("close", play.calls)
        self.assertIsNone(self.tab.direct)

    def test_escape_in_a_match_asks_first(self):
        w, play = self.hosting()
        play.set("playing", "playing", {"name": "Mira"})
        w._tick()
        answers = [False, True]
        asked = []
        self.tab.ask_yes_no = lambda *a, **k: asked.append(a) or answers.pop(0)
        w.request_close()
        self.assertTrue(w.alive())
        self.assertNotIn("close", play.calls)
        w.request_close()
        self.assertFalse(w.alive())
        self.assertEqual(play.calls.count("close"), 1)
        self.assertEqual(len(asked), 2)

    # ------------------------------------------------------------------ closing
    def test_close_in_every_state(self):
        states = sorted(set(STATES_FOR.values()) | {"ended"})
        for state in states:
            with self.subTest(state=state):
                w, play = self.hosting()
                play.set(state, "idle" if state == "idle" else "playing", {"name": "Mira"})
                w._tick()
                self.assertIsNotNone(w._after)
                w.close()
                w.close()                                     # twice: nothing more
                self.assertEqual(play.calls.count("close"), 1)
                self.assertFalse(w.alive())
                self.assertIsNone(w._after)
                self.assertIsNone(self.tab.direct)
                self.root.update()                            # no timer left that touches the window
                w._tick()
                w.repaint(force=True)
        # a window that was never used
        w = self.open()
        w.close()
        self.assertIsNone(self.tab.direct)

    def test_window_destroyed_from_outside_closes_the_controller(self):
        w, play = self.hosting()
        w.window.destroy()
        self.root.update()
        self.assertEqual(play.calls.count("close"), 1)
        self.assertIsNone(self.tab.direct)

    def test_tab_close_closes_the_window(self):
        w, play = self.hosting()
        play.set("playing", "playing", {"name": "Mira"})
        self.tab.on_close()
        self.assertEqual(play.calls.count("close"), 1)
        self.assertFalse(w.alive())
        self.assertIsNone(self.tab.direct)

    def test_controller_errors_never_stop_the_window(self):
        w, play = self.hosting()

        def boom():
            raise RuntimeError("tick")
        play.tick = boom
        w._tick()
        self.assertIsNotNone(w._after)
        play.status = "not a tuple"
        play.info = ["not a dict"]
        w._tick()
        self.assertTrue(w.status_var.get())

        def boom_close(wait=3.0):
            raise RuntimeError("close")
        play.close = boom_close
        w.close()
        self.assertFalse(w.alive())

    # ------------------------------------------------------------------ firewall line
    def test_firewall_line(self):
        w = self.open()
        self.tab.fw_status = fwcheck.Status("blocked", ["game"])
        w._tick()
        self.assertEqual(w.fw_var.get(), "")                   # not hosting: no line
        w.host_button.invoke()
        self.assertEqual(self.fw_calls, [True])                # Host asks for a fresh check
        w._tick()
        self.assertEqual(w.fw_var.get(), "Windows Firewall blocks t5dr.exe. Your friend cannot connect until you "
                                          "allow it for this network.")
        self.tab.fw_status = fwcheck.Status("ask", [], programs={"game": "ask", "launcher": "allowed"})
        w._tick()
        self.assertIn("will ask about t5dr.exe", w.fw_var.get())
        self.tab.fw_status = fwcheck.Status("blocked", ["game", "launcher"],
                                            paths={"launcher": r"C:\x\T5DR Online.exe"})
        w._tick()
        self.assertIn("t5dr.exe, T5DR Online.exe", w.fw_var.get())
        for st in (fwcheck.Status("allowed"), fwcheck.Status("off"), fwcheck.Status("unknown"), None):
            self.tab.fw_status = st
            w._tick()
            self.assertEqual(w.fw_var.get(), "")
        # the joiner never sees it
        self.tab.fw_status = fwcheck.Status("blocked", ["game"])
        w.play.set("ended", "stopped")
        w._tick()
        w.addr_var.set("203.0.113.5")
        w.join_button.invoke()
        w._tick()
        self.assertEqual(w.fw_var.get(), "")

    # ------------------------------------------------------------------ the remembered address
    def test_remembered_address(self):
        w = self.open()
        self.assertEqual(w.addr_var.get(), "")
        w.addr_var.set(" 203.0.113.5 ")
        w.join_button.invoke()
        play = w.play
        self.assertEqual(play.calls, [("join", "203.0.113.5")])
        w._tick()
        self.assertNotIn("direct_last", self.tab.cfg)          # not before the host answered
        play.set("opening", "opening", {"name": "Mira"}, address="203.0.113.5:7810")
        w._tick()
        self.assertEqual(self.tab.cfg["direct_last"], "203.0.113.5:7810")
        with open(self.tab.cfg_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["direct_last"], "203.0.113.5:7810")
        # never the address in the tab's status line
        self.assertNotIn("203.0.113.5", self.tab.status_var.get())
        w.close()
        w2 = self.open()
        self.assertEqual(w2.addr_var.get(), "203.0.113.5:7810")
        w2.close()
        for bad in ("evil; rm -rf", 12345, ["1.2.3.4"], "1" * 30, "1.2.3", "", None, "1.2.3.4\n"):
            self.tab.cfg["direct_last"] = bad
            w3 = self.open()
            self.assertEqual(w3.addr_var.get(), "", repr(bad))
            w3.close()
        # a host's own window never remembers its own address
        self.tab.cfg.pop("direct_last", None)
        w4, play4 = self.hosting()
        play4.set("hosting", "host_wait", address="192.168.1.20")
        w4._tick()
        self.assertNotIn("direct_last", self.tab.cfg)

    def test_address_never_in_the_tab_status(self):
        w, play = self.hosting()
        play.set("hosting", "host_wait", lan_ip="192.168.1.20", public_ip="203.0.113.5", ports="open")
        w._tick()
        for key in list(STATES_FOR) + list(REASONS):
            play.set(STATES_FOR.get(key, "ended"), key, STATUS_PARAMS)
            w._tick()
        text = self.tab.status_var.get()
        self.assertNotIn("192.168.1.20", text)
        self.assertNotIn("203.0.113.5", text)

    # ------------------------------------------------------------------ the lobby login while a session runs
    def test_login_refused_while_busy(self):
        w, play = self.hosting()
        self.tab.server_var.set(self.s.addr)
        self.tab.do_login("guest")
        self.root.update()
        self.assertIsNone(self.tab.client)
        self.assertEqual(self.tab.status_var.get(), "Play by IP is running. Leave it first, then log in.")
        self.tab.do_login("session", session="x")             # the automatic login: refused without a word
        self.assertIsNone(self.tab.client)
        play.set("ended", "stopped")
        w._tick()
        self.tab.do_login("guest")
        self.pump(lambda: self.tab.client is not None and self.tab.client.me is not None)

    def test_a_login_on_its_way_blocks_host_and_join(self):
        self.tab._login_busy = True
        try:
            w = self.open()
            w.host_button.invoke()
            w.addr_var.set("203.0.113.5")
            w.join_button.invoke()
            self.assertEqual(FakePlay.made, [])
            self.assertIn("Log out of the lobby first", w.status_var.get())
        finally:
            self.tab._login_busy = False

    def test_a_login_that_comes_back_while_play_by_ip_runs_is_dropped(self):
        # the login started first; Play by IP started before it came back: two drivers must never exist together
        captured = {}
        self.tab.call = lambda fn, then=None, fail=None: captured.update(fn=fn, then=then, fail=fail)
        self.tab.server_var.set(self.s.addr)
        self.tab.do_login("guest")
        self.assertTrue(self.tab._login_busy)
        result = captured["fn"]()                              # (the worker's part, here in the test)
        self.tab._login_busy = False                           # (only so the test can press Host meanwhile)
        w, play = self.hosting()
        self.tab._login_busy = True
        captured["then"](result)
        self.assertFalse(self.tab._login_busy)
        self.assertIsNone(self.tab.client)
        self.assertEqual(self.tab.status_var.get(), "Play by IP is running. Leave it first, then log in.")
        self.assertIsNotNone(w.play, "Play by IP goes on")


@unittest.skipIf(tk is None, "no tkinter")
class TkDirectPairTest(TkBase):
    """Two Online tabs on one root, each with its Play by IP window and the REAL controller (direct_play.DirectPlay:
    listener, link, session, MatchDriver) on loopback; only the games are fakes. Hard imports: a missing module
    fails here, never skips. Proves the wiring the fake-controller tests cannot: the tab's BuildInfo reaches the
    handshake as its build id, the window's launch starts the game, the result reaches both windows, Leave ends both."""

    def setUp(self):
        super().setUp()
        import tempfile
        from unittest import mock
        import test_direct_play                    # noqa: F401  (hard: t5direct_threads, the fake game below)
        import test_direct_session
        from t5lobby import direct_play            # noqa: F401  (hard: the window must find the real controller)
        from t5lobby.tk_tab import OnlineTab
        self.t5direct_threads = test_direct_play.t5direct_threads
        self.refused, self.tcp_free = test_direct_play.refused, test_direct_play.tcp_free
        from test_direct_ports import mapper_on
        from test_nat2 import FakePcpRouter
        self.router = FakePcpRouter()                 # the host's router: a fake on 127.0.0.1, never a real one
        self.router.start()
        self.addCleanup(self.router.stop)
        tcp, udp = test_direct_play.free_tcp_port(), test_direct_play.free_udp_port()
        patch = mock.patch.dict(os.environ, {"T5_DIRECT_TCP": str(tcp), "T5_DIRECT_UDP": str(udp),
                                             "T5_PORTMAP": "0", "T5_FW_CHECK": "0"})
        patch.start()
        self.addCleanup(patch.stop)
        self.tcp, self.udp = tcp, udp
        fake_game = test_direct_session.FakeGame

        class GameApp(type(self.app)):
            """FakeApp whose games have a log and a process stand-in, as MatchDriver reads them."""

            def __init__(self, d):
                super().__init__(d)
                self.settings["router_ports"] = False
                self.log = os.path.join(d, "game.log")
                open(self.log, "w").close()
                self.game = None

            def start_game(self, env):
                g = fake_game(env, self.log)
                self.games.append(g)
                self.game = g
                return g

        self.tabs, self.drivers = [], {}
        for k in range(2):
            d = tempfile.mkdtemp(prefix="tkdpair")
            self.addCleanup(__import__("shutil").rmtree, d, True)
            os.environ["T5_ONLINE_DIR"] = os.path.join(d, "user")
            app = GameApp(d)
            tab = self.tab if k == 0 else OnlineTab(self.root, app)
            if k == 0:
                self.tab.app = app
            tab._build_info = lambda: (BUILD, None)
            tab.new_window = lambda parent: (lambda w: (w.withdraw(), w)[1])(tk.Toplevel(parent))
            tab.ask_string = lambda *a, **k: None
            tab.ask_yes_no = lambda *a, **k: False
            tab.check_firewall = lambda force=False: None
            tab.name_var.set(("Kai", "Mira")[k])
            self.drivers[k] = []
            tab.direct_driver_hook = self.drivers[k].append
            if k == 0:                                # the host's real controller asks the fake router
                mapper = mapper_on(self.router.port)
                tab.direct_play_factory = lambda **kw: direct_play.DirectPlay(make_mapper=mapper, **kw)
            self.tabs.append(tab)

    def tearDown(self):
        for tab in self.tabs[1:]:
            tab.on_close()
        super().tearDown()

    def spin(self, cond, timeout=20.0, what="condition"):
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            self.root.update()
            if cond():
                return
            time.sleep(0.02)
        self.fail(f"timed out waiting for {what}: " + repr([(w.play and (w.play.state, w.play.status))
                                                           for w in self.windows]))

    def assert_nothing_left(self):
        """After the windows closed: no t5direct thread, nothing listens on the host's TCP port and it can be bound
        again, the game's UDP port is free, the router has no forward left."""
        from t5lobby import direct_link
        end = time.monotonic() + 8.0
        while (self.t5direct_threads() or self.router.maps) and time.monotonic() < end:
            self.root.update()
            time.sleep(0.05)
        self.assertEqual([t.name for t in self.t5direct_threads()], [], "t5direct threads left behind")
        self.assertTrue(self.refused(self.tcp), f"something still listens on TCP {self.tcp}")
        self.assertTrue(self.tcp_free(self.tcp), f"TCP {self.tcp} cannot be bound again")
        self.assertTrue(direct_link.udp_free(self.udp), f"UDP {self.udp} still taken")
        self.assertEqual(self.router.maps, {}, "router forwards left behind")

    def test_host_then_close_leaves_nothing(self):
        th = self.tabs[0]
        th.b_direct.invoke()
        w = th.direct
        self.windows = (w,)
        w.host_button.invoke()
        ph = w.play
        self.assertEqual(type(ph).__name__, "DirectPlay")
        self.spin(lambda: ph.state == "hosting" and ph.info.get("ports") == "open", what="hosting, ports open")
        self.assertEqual(set(self.router.maps), {("TCP", self.tcp), ("UDP", self.udp)})
        self.assertFalse(self.refused(self.tcp), "the host listens")
        w.window.destroy()                            # the window closed from outside (the title bar's X)
        self.root.update()
        self.assertIsNone(th.direct)
        self.assert_nothing_left()

    def test_loopback_pair_host_join_result_leave(self):
        th, tj = self.tabs
        for tab in self.tabs:
            tab.b_direct.invoke()
        wh, wj = th.direct, tj.direct
        self.windows = (wh, wj)
        self.assertIsNotNone(wh)
        self.assertIsNotNone(wj)
        self.assertIsNot(wh, wj)
        wh.host_button.invoke()
        ph = wh.play
        self.assertEqual(type(ph).__name__, "DirectPlay", "the window made the real controller")
        self.assertEqual(ph.build, BUILD.build_id, "the tab's BuildInfo reaches the controller as its build id")
        self.spin(lambda: ph.state == "hosting" and ph.info.get("tcp") == self.tcp
                  and ph.info.get("ports") == "open", what="hosting, ports open")
        self.assertEqual(set(self.router.maps), {("TCP", self.tcp), ("UDP", self.udp)})
        wj.addr_var.set(f"127.0.0.1:{self.tcp}")
        wj.join_button.invoke()
        pj = wj.play
        self.spin(lambda: ph.state == "playing" and pj.state == "playing" and th.app.games and tj.app.games
                  and self.drivers[0] and self.drivers[1] and self.drivers[0][-1].ticket is not None
                  and self.drivers[1][-1].ticket is not None, what="both playing")
        dh, dj = self.drivers[0][-1], self.drivers[1][-1]
        self.assertEqual(dh.ticket.match_id, dj.ticket.match_id)
        self.assertEqual((dh.ticket.role, dj.ticket.role), ("host", "join"))
        self.assertEqual(th.app.games[0].env["T5_NET_MODE"], "host")
        self.assertEqual(tj.app.games[0].env["T5_NET_MODE"], "join")
        self.assertEqual(th.app.games[0].env["T5_NET_BUILD"], tj.app.games[0].env["T5_NET_BUILD"])
        mid = dh.ticket.match_id
        for d in (dh, dj):
            with open(d.result_path + ".tmp", "w") as f:
                json.dump({"match": mid, "winner": 1, "score": [0, 1], "hash": "c0ffee", "frames": 3600,
                           "desync": 0}, f)
            os.replace(d.result_path + ".tmp", d.result_path)
        self.spin(lambda: (ph.status[0], pj.status[0]) == ("result_lost", "result_won"), what="both results")
        for w in (wh, wj):
            self.assertEqual((w.play.info.get("outcome"), w.play.info.get("winner")), ("confirmed", 1))
            self.assertTrue(w.status_var.get())
        self.assertNotIn("127.0.0.1", th.status_var.get())
        wj.leave_button.invoke()
        self.spin(lambda: ph.state == "ended" and pj.state == "ended", what="both ended")
        self.assertEqual((ph.info.get("ended"), pj.info.get("ended")), ("left", "left_me"))
        self.assertEqual(tj.cfg.get("direct_last"), "127.0.0.1")
        for w in (wh, wj):
            w.close()
        self.assertIsNone(th.direct)
        self.assertIsNone(tj.direct)
        self.assert_nothing_left()


@unittest.skipIf(tk is None, "no tkinter")
class TextTablesTest(unittest.TestCase):
    """The tables themselves, without a window."""

    def test_remembered(self):
        self.assertEqual(tk_direct.remembered("203.0.113.5"), "203.0.113.5")
        self.assertEqual(tk_direct.remembered("203.0.113.5:7810"), "203.0.113.5:7810")
        for bad in ("a.b.c.d", "1.2.3", 7, None, "1.2.3.4 ", "1" * 22):
            self.assertEqual(tk_direct.remembered(bad), "")

    def test_address_text(self):
        self.assertEqual(tk_direct.address_text("10.0.0.2", 7810), "10.0.0.2")
        self.assertEqual(tk_direct.address_text("10.0.0.2", 9000), "10.0.0.2:9000")
        self.assertEqual(tk_direct.address_text("10.0.0.2", None), "10.0.0.2")
        for bad in ("::1", "host", "10.0.0.256", 5, None):
            self.assertIsNone(tk_direct.address_text(bad, 7810))

    def test_every_reason_and_status_has_its_own_entry(self):
        for key in list(STATES_FOR) + list(REASONS) + ["ended"]:
            self.assertIn(key, tk_direct.STATUS)


if __name__ == "__main__":
    unittest.main()
