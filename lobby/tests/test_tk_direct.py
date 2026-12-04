"""Play by IP window (lobby/t5lobby/tk_direct.py): the window's logic without a display.

DirectPlay.__init__ needs a Tk root, so these tests build the object with __new__ and give it fakes for the
widgets (a StringVar stand-in, buttons that record their state, a window that records `after`). What they cover:
the failure texts for each setup reason, the poll loop (errors and game starts from the queue, rescheduling), the
game environment the start hands to the launcher (start_game), the "no game may be running" guard in front of the
host and join buttons, and the button the Online tab's guest pane gives the window (tk_views.py).
"""
import os
import queue
import unittest

import util  # noqa: F401 -- sys.path, test environment
from t5lobby import direct_match, tk_direct
from t5lobby.i18n import t


class Var:
    def __init__(self, value=""):
        self.value = value

    def set(self, value):
        self.value = value

    def get(self):
        return self.value


class Btn:
    def __init__(self):
        self.state = "normal"

    def configure(self, **kw):
        if "state" in kw:
            self.state = kw["state"]


class Win:
    def __init__(self):
        self.after_calls = []

    def winfo_exists(self):
        return True

    def after(self, ms, fn):
        self.after_calls.append((ms, fn))
        return len(self.after_calls)


class FakeGame:
    def __init__(self, running):
        self._running = running

    def running(self):
        return self._running


class FakeApp:
    """The launcher's part the window uses: start_game(env) -> GameRun or None, and the `game` attribute."""

    def __init__(self, game=None, returns="game"):
        self.game = game
        self.returns = returns
        self.envs = []

    def start_game(self, env=None):
        self.envs.append(env)
        if self.returns == "game":
            return FakeGame(True)
        return None


class FakeTab:
    def __init__(self, build=("abc123", None)):
        self._build = build
        self.name_var = Var("Tester")
        self.table = None

    def _build_info(self):
        if self._build[0] is None:
            return None, self._build[1]

        class Info:
            build_id = self._build[0]
        return Info(), None


def make_window(app=None, tab=None):
    """A DirectPlay without Tk: the attributes __init__ sets, with fakes."""
    dp = object.__new__(tk_direct.DirectPlay)
    dp.tab = tab or FakeTab()
    dp.app = app or FakeApp()
    dp.q = queue.Queue()
    dp.server = None
    dp.busy = False
    dp.win = Win()
    dp.host_btn = Btn()
    dp.join_btn = Btn()
    dp.status = Var("")
    dp.host_info = Var("")
    dp.ip_var = Var("")
    return dp


def setup_line(role_port=7811):
    return {"t": "setup", "seed": 12345, "delay": 2, "rounds": 3, "udp": role_port, "name": "Friend",
            "fight": None, "start_time": 1700000000, "rtt_ms": 18.5, "peer": ("203.0.113.7", role_port)}


class ConstantsTest(unittest.TestCase):
    def test_ports_match_the_documented_ones(self):
        # The window's text names these ports: the host's setup port and game port must be forwarded, the
        # joiner's game port must differ from the host's.
        self.assertEqual(tk_direct.HOST_PORT, 7810)
        self.assertEqual(tk_direct.HOST_PORT, direct_match.DEFAULT_PORT)
        self.assertEqual(tk_direct.HOST_UDP, 7811)
        self.assertEqual(tk_direct.JOIN_UDP, 7812)
        self.assertNotEqual(tk_direct.HOST_UDP, tk_direct.JOIN_UDP)

    def test_failure_texts_are_translated_lookups(self):
        # _failed picks its text from a map keyed by the setup reason; each reason must name a known catalog key.
        dp = make_window()
        for reason in ("build_mismatch", "version", "timeout", "unreachable", "closed"):
            dp._failed(reason, "")
            self.assertTrue(dp.status.get(), reason)
            self.assertNotIn("{", dp.status.get(), reason)     # no placeholder left unfilled


class FailedTest(unittest.TestCase):
    def test_each_reason_has_its_own_text(self):
        expect = {
            "build_mismatch": "Your friend has another build of the game. Both need the same version.",
            "version": "Your friend's launcher is too old or too new for Play by IP.",
            "timeout": "No answer from the other PC. Check the IP address and that the host's ports are open.",
            "unreachable": "Could not reach the host. Check the IP address and that the host is hosting.",
            "closed": "Hosting stopped.",
        }
        for reason, english in expect.items():
            dp = make_window()
            dp._failed(reason, "detail text")
            self.assertEqual(dp.status.get(), t(english), reason)

    def test_unknown_reason_shows_the_detail(self):
        dp = make_window()
        dp._failed("protocol", "a setup line is too long")
        self.assertEqual(dp.status.get(), t("Play by IP failed: {error}", error="a setup line is too long"))

    def test_failure_frees_the_buttons_and_the_server(self):
        dp = make_window()
        dp.busy = True
        dp.host_btn.state = dp.join_btn.state = "disabled"
        closed = []

        class Srv:
            def close(self):
                closed.append(True)
        dp.server = Srv()
        dp._failed("timeout", "")
        self.assertFalse(dp.busy)
        self.assertEqual((dp.host_btn.state, dp.join_btn.state), ("normal", "normal"))
        self.assertIsNone(dp.server)
        self.assertEqual(closed, [True])



class PollTest(unittest.TestCase):
    def test_error_items_go_to_failed_and_the_poll_reschedules(self):
        dp = make_window()
        dp.busy = True
        dp.q.put(("error", "unreachable", "x"))
        dp._poll()
        self.assertEqual(dp.status.get(), t("Could not reach the host. Check the IP address and that the host is hosting."))
        self.assertFalse(dp.busy)
        self.assertEqual(dp.win.after_calls[-1][0], tk_direct.POLL_MS)

    def test_start_items_go_to_start_game(self):
        dp = make_window()
        seen = []
        dp._start_game = lambda role, setup, build: seen.append((role, setup["seed"], build))
        dp.q.put(("start", "host", {"seed": 7}, "abc123"))
        dp._poll()
        self.assertEqual(seen, [("host", 7, "abc123")])

    def test_empty_queue_only_reschedules(self):
        dp = make_window()
        dp._poll()
        self.assertEqual(len(dp.win.after_calls), 1)


class StartGameTest(unittest.TestCase):
    def test_joiner_environment_and_status(self):
        app = FakeApp()
        dp = make_window(app=app)
        dp._set_busy(True)
        dp._start_game("join", setup_line(), "abc123")
        self.assertEqual(len(app.envs), 1)
        env = app.envs[0]
        self.assertEqual(env["T5_NET_MODE"], "join")
        self.assertEqual(env["T5_NET_PORT"], str(tk_direct.JOIN_UDP))
        self.assertEqual(env["T5_NET_PEER"], "203.0.113.7:7811")
        self.assertEqual(env["T5_NET_BUILD"], "abc123")
        self.assertFalse(dp.busy)
        self.assertEqual(dp.status.get(), t("Game started. You play as {role}, casual, input delay {delay} frames.",
                                            role=t("guest"), delay=2))

    def test_host_uses_the_host_game_port(self):
        app = FakeApp()
        dp = make_window(app=app)
        dp._start_game("host", setup_line(), "abc123")
        self.assertEqual(app.envs[0]["T5_NET_MODE"], "host")
        self.assertEqual(app.envs[0]["T5_NET_PORT"], str(tk_direct.HOST_UDP))

    def test_no_game_says_so(self):
        dp = make_window(app=FakeApp(returns=None))
        dp._start_game("join", setup_line(), "abc123")
        self.assertEqual(dp.status.get(), t("The game did not start. See the launcher's status line."))


class RunningGameGuardTest(unittest.TestCase):
    """start_game hands back a game that is already running, so the window refuses before any setup."""

    def test_join_refused_while_a_game_runs(self):
        app = FakeApp(game=FakeGame(True))
        dp = make_window(app=app)
        dp.ip_var.set("203.0.113.7")
        dp.start_join()
        self.assertEqual(dp.status.get(), t("A game is already running in this launcher. Close it first."))
        self.assertFalse(dp.busy)
        self.assertEqual(app.envs, [])

    def test_host_refused_while_a_game_runs(self):
        app = FakeApp(game=FakeGame(True))
        dp = make_window(app=app)
        dp.start_host()
        self.assertEqual(dp.status.get(), t("A game is already running in this launcher. Close it first."))
        self.assertIsNone(dp.server)                            # no listening socket was opened
        self.assertFalse(dp.busy)

    def test_a_finished_game_does_not_block(self):
        dp = make_window(app=FakeApp(game=FakeGame(False)), tab=FakeTab(build=(None, "The game is not built.")))
        dp.ip_var.set("203.0.113.7")
        dp.start_join()
        self.assertEqual(dp.status.get(), "The game is not built.")   # the build check is next, not the guard

    def test_no_game_attribute_does_not_block(self):
        dp = make_window(app=object(), tab=FakeTab(build=(None, "The game is not built.")))
        self.assertFalse(dp._game_running())

    def test_empty_ip_is_asked_for_first(self):
        dp = make_window(app=FakeApp(game=FakeGame(True)))
        dp.start_join()
        self.assertEqual(dp.status.get(), t("Type the host's IP address first."))


class ButtonWiringTest(unittest.TestCase):
    """The Online tab's guest pane opens the window (tk_views.py builds the widgets; a display is not needed to
    check the source line that connects them)."""

    def test_guest_pane_button_calls_open_window(self):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, os.pardir, "t5lobby", "tk_views.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        self.assertIn("from . import tk_direct", src)
        self.assertIn('t("Play by IP")', src)
        self.assertIn("tk_direct.open_window(tab)", src)


if __name__ == "__main__":
    unittest.main()
