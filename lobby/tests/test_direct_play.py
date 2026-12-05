"""Play by IP: the controller (t5lobby/direct_play.py) -- two DirectPlay objects on 127.0.0.1 with the real
HostListener / connect / Link (direct_link), the real DirectClient (direct_session) and real MatchDrivers that start
fake games (the style of test_direct_session.DriverBase). The tests call tick() themselves, as the window's 100 ms
timer does.

Never a real router: util sets T5_PORTMAP=0 and T5_NET_BIND=127.0.0.1; the router tests inject fakes on 127.0.0.1
(FakePcpRouter, a duck-typed mapper) and the off-switch test patches PortMapper.discover and the route table to fail
the test when they are called."""
import json
import os
import select
import shutil
import socket
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

import util  # noqa: F401 -- sys.path, T5_PORTMAP=0, T5_NET_BIND=127.0.0.1
from t5lobby import direct_link as dl
from t5lobby import direct_match as dm
from t5lobby import match_driver, nat, portmap
from t5lobby.direct_play import DirectPlay
from test_direct_link import Forwarder, free_udp_port, t5direct_threads
from test_direct_ports import Patched, mapper_on, no_router
from test_direct_session import FakeGame
from test_nat2 import FakePcpRouter

IP = "127.0.0.1"
BUILD = "0123456789abcdef"
OTHER = "fedcba9876543210"
LOBBY_WAIT = "waiting for the lobby"

# DESIGN_P1 section 5: what may differ between the two PCs' game environments (launch env + ctl fight env)
MAY_DIFFER = {"T5_NET_MODE", "T5_NET_PORT", "T5_NET_PEER", "T5_NET_RESULT_FILE", "T5_ALWAYS_LEFT", "T5_SCREEN_SIDE",
              "T5_CTL_DIR",
              # file and folder paths of each PC
              "T5_FIGHT_FILE", "T5_DF_STATUS_FILE", "T5_UI_DIR",
              # the in-game question's channel of each PC (a counter of its own UI folder)
              "T5_UI_GENERATION"}
MUST_BE_EQUAL = ("T5_FIGHT", "PS3_FIXED_TIME", "T5_RB_NET_DELAY", "T5_HUD_NAMES", "T5_NET_KEY", "T5_NET_SEED",
                 "T5_NET_DELAY", "T5_NET_ROUNDS", "T5_NET_UNLOCKS", "T5_NET_CASUAL")


def refused(port, timeout=2.0):
    """True when nothing listens on TCP 127.0.0.1:port."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((IP, port))
    except OSError:
        return True
    finally:
        s.close()
    return False


def tcp_free(port):
    """True when TCP 127.0.0.1:port can be bound and listened on again, exclusively as the host's listener binds
    it (so a Host pressed again right away gets the same port)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        dl._exclusive(s)
        s.bind((IP, port))
        s.listen(1)
        return True
    except OSError:
        return False
    finally:
        s.close()


def free_tcp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((IP, 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TcpProxy:
    """A TCP forwarder on 127.0.0.1 between joiner and host; cut() drops every connection at once (a cable pulled)."""

    def __init__(self, target):
        self.target = target
        self.lsock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.lsock.bind((IP, 0))
        self.lsock.listen(8)
        self.port = self.lsock.getsockname()[1]
        self.socks = []
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        pairs = {}
        while not self._stop.is_set():
            r = [self.lsock] + list(pairs)
            try:
                ready, _w, _x = select.select(r, [], [], 0.05)
            except OSError:
                if self._stop.is_set():
                    return
                pairs = {s: o for s, o in pairs.items() if s.fileno() != -1}
                continue
            for s in ready:
                if s is self.lsock:
                    try:
                        a, _addr = self.lsock.accept()
                    except OSError:
                        continue
                    b = socket.create_connection(self.target)
                    self.socks += [a, b]
                    pairs[a], pairs[b] = b, a
                    continue
                try:
                    data = s.recv(65536)
                except OSError:
                    data = b""
                if not data:
                    other = pairs.pop(s, None)
                    pairs.pop(other, None)
                    for x in (s, other):
                        if x is not None:
                            x.close()
                    continue
                try:
                    pairs[s].sendall(data)
                except (OSError, KeyError):
                    pass

    def cut(self):
        for s in self.socks:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def stop(self):
        self._stop.set()
        self.cut()
        self.lsock.close()
        self.thread.join(2)


class FakeMapper:
    """A duck-typed router (direct_ports' mapper interface): maps UDP to `udp_ext`, TCP to itself."""

    def __init__(self, udp_ext=None, public="203.0.113.9"):
        self.backend = types.SimpleNamespace(name="PCP")
        self.mappings = {}
        self.local_ip = IP
        self.gateway = IP
        self.udp_ext = udp_ext
        self.public = public
        self.removed = 0

    def discover(self):
        return True

    def add(self, proto, port):
        ext = self.udp_ext if proto == "UDP" and self.udp_ext else port
        self.mappings[(proto, ext)] = (port, 600)
        return ext

    def external_ip(self):
        return self.public

    def renew(self):
        pass

    def remove_all(self):
        self.mappings.clear()
        self.removed += 1


class OnlyFrom(nat.InboundFilter):
    """The host's inbound filter for the forwarder test: only the forwarder's upstream sockets get in."""

    def __init__(self, fwd):
        super().__init__("custom")
        self.fwd = fwd

    def sent_to(self, addr):
        pass

    def passes(self, addr):
        ok = int(addr[1]) in self.fwd.upstream_ports()
        if not ok:
            self.dropped += 1
        return ok


class Player:
    """One launcher: a DirectPlay with fake games; its drivers are kept (the controller drops them at the end)."""

    def __init__(self, test, name, char, mode="process", build=BUILD, host_port=False, settings=None,
                 udp_timeout=None, launch_fails=False, **kw):
        self.test = test
        self.dir = tempfile.mkdtemp(prefix="dplay")
        test.addCleanup(shutil.rmtree, self.dir, True)
        self.mode = mode
        self.games = []
        self.drivers = []
        self.details = []
        self.statuses = []
        self.udp_timeout = udp_timeout
        self.log = os.path.join(self.dir, "game.log")
        open(self.log, "w").close()

        def launch(env):
            if launch_fails:
                return None
            g = FakeGame(env, self.log)
            self.games.append(g)
            return g

        def hook(drv):
            self.drivers.append(drv)
            if self.udp_timeout is not None:
                drv.client.udp_timeout = self.udp_timeout
        if kw.get("caps"):
            # a game build that has what the caps promise (the window derives the caps from the game's files):
            # the control channel (mode auto -> persistent), the in-game select, the intro skip
            exe = os.path.join(self.dir, "t5dr.exe")
            with open(exe, "wb") as f:
                f.write(b"\x00".join((match_driver.CTL_MARKER, match_driver.PICK_MARKER,
                                     match_driver.AUTO_SKIP_INTRO_MARKER)))
            kw.setdefault("game_files", (exe,))
        if host_port:
            kw.setdefault("tcp_port", 0)
            kw.setdefault("udp_port", free_udp_port())
        self.play = DirectPlay(build=build, name=name, char=char, table=None, launch=launch, workdir=self.dir,
                               settings=settings if settings is not None else {}, mode=mode, driver_hook=hook, **kw)
        test.addCleanup(self.play.close, 5.0)

    # ------------------------------------------------------------------ helpers
    @property
    def drv(self):
        return self.drivers[-1] if self.drivers else None

    def pump(self):
        self.play.tick()
        d = self.play.info.get("detail")
        if d is not None and (not self.details or self.details[-1] != d):
            self.details.append(d)
        if not self.statuses or self.statuses[-1] != self.play.status:
            self.statuses.append(self.play.status)
        drv = self.play.driver
        if drv is not None and drv.mode == "persistent":
            self.ack(drv)

    @staticmethod
    def ack(drv):
        """The persistent game takes every control command (the test_direct_session acker)."""
        path = os.path.join(drv.workdir, "ctl", "cmd.json")
        try:
            with open(path) as f:
                seq = json.load(f)["seq"]
        except (OSError, ValueError, KeyError):
            return
        with open(os.path.join(drv.workdir, "ctl", "state.json"), "w") as f:
            json.dump({"ctl": 1, "seq": seq, "state": "fight"}, f)

    def cmd(self):
        with open(os.path.join(self.drv.workdir, "ctl", "cmd.json")) as f:
            return json.load(f)

    def say(self, *lines):
        with open(self.log, "a") as f:
            f.write("".join(ln + "\n" for ln in lines))

    def result(self, **data):
        drv = self.drv
        mid = drv.ticket.match_id
        path = drv.result_path
        with open(path + ".tmp", "w") as f:
            json.dump(dict({"match": mid}, **data), f)
        os.replace(path + ".tmp", path)
        return mid

    def game_env(self):
        """The launch environment merged with the ctl fight command's (DESIGN_P1 section 5)."""
        env = dict(self.games[-1].env)
        if self.drv.mode == "persistent":
            env.update(self.cmd().get("env") or {})
        return env


class Base(unittest.TestCase):
    def setUp(self):
        self.players = []
        self.saved = match_driver.CTL_ACK_SECONDS, match_driver.CTL_ACK_BOOT_SECONDS
        match_driver.CTL_ACK_SECONDS = match_driver.CTL_ACK_BOOT_SECONDS = 30.0

    def tearDown(self):
        for p in self.players:
            p.play.close(5.0)
        match_driver.CTL_ACK_SECONDS, match_driver.CTL_ACK_BOOT_SECONDS = self.saved
        end = time.monotonic() + 8.0
        while t5direct_threads() and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual([t.name for t in t5direct_threads()], [], "t5direct threads left behind")

    def player(self, name="Kai", char="jin", **kw):
        p = Player(self, name, char, **kw)
        self.players.append(p)
        return p

    def wait(self, cond, timeout=15.0, what="condition"):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for p in self.players:
                p.pump()
            if cond():
                return
            time.sleep(0.02)
        state = [(p.play.role, p.play.state, p.play.status, dict(p.play.info)) for p in self.players]
        self.fail(f"timed out waiting for {what}: {state}")

    def hosting(self, h):
        self.assertTrue(h.play.host())
        self.assertEqual(h.play.state, "hosting")
        return h.play.info["tcp"]

    def playing(self, h, j, address=None):
        """Host, join, both games launched and the first match started."""
        port = self.hosting(h)
        self.assertTrue(j.play.join(address or f"{IP}:{port}"))
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing" and h.games and j.games
                  and h.drv.ticket is not None and j.drv.ticket is not None, what="both playing")
        for p in (h, j):
            p.say("[netplay] connected (%s), delay 2, peer 1.2.3.4:5" % p.play.role)
        return port

    def both_results(self, h, j, winner=0, score=(2, 1), **extra):
        data = dict(winner=winner, score=list(score), hash="c0ffee", frames=3600, desync=0, **extra)
        mids = {p.result(**data) for p in (h, j)}
        self.assertEqual(len(mids), 1)
        # A status shows only after that player's tick, and wait() ticks the host before the joiner: the host's
        # verdict can reach the joiner's tick while the host's own window still says result_wait. So wait for the
        # verdict on both sides, not for any result_ status.
        def judged(p):
            return p.play.status[0].startswith("result_") and p.play.status[0] != "result_wait"
        self.wait(lambda: h.play.state == "result" and j.play.state == "result" and judged(h) and judged(j),
                  what="both results")
        return mids.pop()

    def assert_closed(self, *players):
        """After close(): no t5direct thread, nothing listening, the game ports free."""
        end = time.monotonic() + 8.0
        while t5direct_threads() and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual([t.name for t in t5direct_threads()], [])
        for p in players:
            tcp = p.play.info.get("tcp")
            if tcp:
                self.assertTrue(refused(tcp), f"something still listens on TCP {tcp}")
                self.assertTrue(tcp_free(tcp), f"TCP {tcp} cannot be bound again")
            if p.play.role == "host":
                self.assertTrue(dl.udp_free(p.play.udp_port), f"UDP {p.play.udp_port} still taken")


# ---------------------------------------------------------------------------------------------------- the flow
class FlowTest(Base):
    def test_match_play_again_leave_and_the_environment(self):
        caps = ("pick", "skip_intro")
        h = self.player("Kai", "jin", mode="auto", host_port=True, settings={"input_delay": "2"}, caps=caps)
        j = self.player("Mira", "lili", mode="auto", settings={"input_delay": "0"}, caps=caps)
        port = self.playing(h, j)
        self.assertEqual((h.drv.mode, j.drv.mode), ("persistent", "persistent"))
        self.assertEqual(j.play.info["address"], f"{IP}:{port}")
        for p in (h, j):
            self.assertEqual(p.play.info["name"], "Mira" if p is h else "Kai")
            self.assertEqual(p.play.info["link"], "ok")
            # can_continue is a flag the Tk thread keeps from driver.connected_game, never bound to the driver
            # (that made a cycle client -> driver -> client holding the closed window's Tk variables)
            self.assertIsNone(getattr(p.play.client.can_continue, "__self__", None))
            p.play.tick()
            self.assertEqual(p.play.client.can_continue(), p.drv.connected_game())
        self.assertIsNone(h.play._listener, "the listener stops at the first match_start")
        self.assertTrue(refused(port))
        # the environment test (DESIGN_P1 section 5)
        self.check_env(h, j)
        eh, ej = h.game_env(), j.game_env()
        self.assertEqual((eh["T5_NET_MODE"], ej["T5_NET_MODE"]), ("host", "join"))
        self.assertEqual(eh["T5_NET_PORT"], str(h.play.udp_port))
        self.assertEqual(ej["T5_NET_PEER"], f"{IP}:{h.play.udp_port}")
        self.assertEqual(eh["T5_NET_PEER"], f"{IP}:{ej['T5_NET_PORT']}")
        self.assertEqual(eh["T5_HUD_NAMES"], "Kai|Mira")
        self.assertEqual((eh["T5_NET_UNLOCKS"], eh["T5_NET_CASUAL"]), ("open", "1"))
        self.wait(lambda: h.drv.connected_game() and j.drv.connected_game(), what="connected games")
        # match 1: the host wins
        mid1 = self.both_results(h, j, winner=0, score=(2, 1))
        self.assertEqual((h.play.status[0], j.play.status[0]), ("result_won", "result_lost"))
        for p in (h, j):
            self.assertEqual((p.play.info["outcome"], p.play.info["winner"]), ("confirmed", 0))
            self.assertIsNone(p.drv.ticket)                              # the driver took the verdict
        # play again: host first, then the joiner
        h.play.play_again()
        self.wait(lambda: j.play.status[0] == "again_offer" and j.play.info.get("again")
                  and h.play.status[0] == "again_wait", what="again_offer")   # (the host's tick may come later)
        self.assertEqual(h.play.status[0], "again_wait")
        seq = {p.play.role: p.cmd()["seq"] for p in (h, j)}
        j.play.play_again()
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing"
                  and all(p.drv.ticket is not None and p.drv.ticket.match_id != mid1 for p in (h, j)),
                  what="the continued match")
        for p in (h, j):
            self.assertEqual(len(p.games), 1, "the same game process plays on")
            self.assertEqual(len(p.drivers), 1)
            self.assertTrue(p.games[0].alive)
            cmd = p.cmd()
            self.assertEqual((cmd["cmd"], cmd["rematch"], cmd["seq"]), ("fight", True, seq[p.play.role] + 1))
            self.assertEqual(cmd["match"], p.drv.ticket.match_id)
        self.check_env(h, j)
        # match 2: the joiner wins; then the joiner leaves
        self.both_results(h, j, winner=1, score=(1, 2))
        self.assertEqual((h.play.status[0], j.play.status[0]), ("result_lost", "result_won"))
        j.play.stop()
        self.wait(lambda: h.play.state == "ended" and j.play.state == "ended", what="both ended")
        self.assertEqual((h.play.status[0], j.play.status[0]), ("left", "left_me"))
        self.assertEqual((h.play.info["ended"], j.play.info["ended"]), ("left", "left_me"))
        self.assertFalse(h.play.busy or j.play.busy)
        self.assertIsNone(h.play.driver)
        for p in (h, j):
            self.assertNotIn("detail", p.play.info, "the driver's last line is not shown after the end")
        # every session ends with driver.close(): the persistent games are stopped (ctl quit, then stop)
        self.wait(lambda: not h.games[0].alive and not j.games[0].alive, timeout=10, what="games stopped")
        for p in (h, j):
            self.assertEqual(p.cmd()["cmd"], "quit")
            for d in p.details:
                self.assertNotIn(LOBBY_WAIT, d, "the driver's lobby note must be dropped")
            self.assertNotIn("idle", [s[0] for s in p.statuses])
        for p in (h, j):
            p.play.close()
        self.assert_closed(h, j)
        for p in (h, j):                    # the window's launch is dropped on the Tk thread by close()
            self.assertIsNone(p.play.launch)
            for d in p.drivers:
                self.assertIsNone(d.launch)

    def check_env(self, h, j):
        eh, ej = h.game_env(), j.game_env()
        differ = {k for k in set(eh) | set(ej) if eh.get(k) != ej.get(k)}
        self.assertEqual(differ - MAY_DIFFER, set(), {k: (eh.get(k), ej.get(k)) for k in differ - MAY_DIFFER})
        for key in MUST_BE_EQUAL:
            self.assertIn(key, eh)
            self.assertEqual(eh[key], ej.get(key), key)
        for key in [k for k in eh if k.startswith(("T5_NET_", "T5_HUD_", "T5_AUTO_SKIP_"))]:
            if key not in ("T5_NET_MODE", "T5_NET_PORT", "T5_NET_PEER", "T5_NET_RESULT_FILE"):
                self.assertEqual(eh[key], ej.get(key), key)
        self.assertIn(" pick=30", eh["T5_FIGHT"])
        self.assertIn("auto_skip_intro=1", eh["T5_FIGHT"])
        # the host's input delay rules both games, never each player's own setting (decision 17)
        self.assertEqual(eh["T5_RB_NET_DELAY"], ej["T5_RB_NET_DELAY"])

    def test_host_stop_in_a_match_ends_both_sessions_and_both_games(self):
        h = self.player("Kai", "jin", host_port=True)
        j = self.player("Mira", "lili")
        self.playing(h, j)
        h.play.stop()
        h.play.stop()                                                    # idempotent
        self.wait(lambda: h.play.state == "ended" and j.play.state == "ended", what="both ended")
        self.assertEqual((h.play.info["ended"], j.play.info["ended"]), ("left_me", "left"))
        for p in (h, j):
            self.assertNotIn("detail", p.play.info)
        self.wait(lambda: not h.games[0].alive and not j.games[0].alive, timeout=10, what="games stopped")
        self.assert_closed(h)

    def test_a_game_that_cannot_start(self):
        h = self.player("Kai", "jin", host_port=True)
        j = self.player("Mira", "lili", launch_fails=True)
        port = self.hosting(h)
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: j.play.state == "ended", what="the joiner gives up")
        self.assertEqual(j.play.status[0], "game_failed")
        self.wait(lambda: h.play.state == "ended", what="the host's session ends")
        self.assertNotEqual(h.play.info["ended"], "game_failed")
        self.wait(lambda: h.games and not h.games[0].alive, timeout=10, what="the host's game stopped")

    def test_host_stop_while_hosting_closes_the_port(self):
        h = self.player(host_port=True)
        port = self.hosting(h)
        self.assertFalse(refused(port))
        h.play.stop()
        self.assertEqual((h.play.state, h.play.status[0]), ("ended", "stopped"))
        self.assertTrue(refused(port))
        j = self.player("Mira", "lili")
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: j.play.state == "ended", what="join to a stopped host")
        self.assertEqual(j.play.status, ("unreachable", {"port": port}))
        # hosting again after a stop works (same controller)
        self.assertTrue(h.play.host())
        self.assertEqual(h.play.state, "hosting")
        h.play.close()
        self.assert_closed(h)


# ---------------------------------------------------------------------------------------------------- joining
class JoinTest(Base):
    def test_dead_address(self):
        j = self.player("Mira", "lili")
        port = free_tcp_port()
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.assertEqual(j.play.state, "connecting")
        self.wait(lambda: j.play.state == "ended", timeout=20, what="unreachable")
        self.assertEqual(j.play.status, ("unreachable", {"port": port}))
        self.assertEqual(j.play.info["ended"], "unreachable")
        self.assertEqual(j.games, [])

    def test_bad_addresses_are_refused_at_once(self):
        j = self.player("Mira", "lili")
        for text, key in (("abc", "bad_address"), ("::1", "ipv6"), ("", "bad_address"), ("1.2.3", "bad_address")):
            with self.subTest(text):
                self.assertFalse(j.play.join(text))
                self.assertEqual((j.play.state, j.play.status[0]), ("idle", key))
        self.assertEqual(t5direct_threads(), [])

    def test_cancel_a_join(self):
        j = self.player("Mira", "lili")
        blackhole = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blackhole.bind((IP, 0))
        blackhole.listen(1)                              # accepts the TCP connection and never says anything
        self.addCleanup(blackhole.close)
        self.assertTrue(j.play.join(f"{IP}:{blackhole.getsockname()[1]}"))
        time.sleep(0.2)
        j.play.stop()
        self.assertEqual((j.play.state, j.play.status[0]), ("ended", "idle"))
        self.wait(lambda: not t5direct_threads(), what="the connect worker ends")

    def test_double_host_and_double_join(self):
        h = self.player(host_port=True)
        port = self.hosting(h)
        self.assertFalse(h.play.host())                                 # a second press does nothing
        self.assertFalse(h.play.join(f"{IP}:{port}"))
        self.assertEqual(h.play.state, "hosting")
        # a second window on the same ports
        h2 = self.player(tcp_port=port, udp_port=free_udp_port())
        self.assertFalse(h2.play.host())
        self.assertEqual(h2.play.status, ("port_tcp_busy", {"port": port}))
        busy = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        busy.bind((IP, 0))
        self.addCleanup(busy.close)
        h3 = self.player(tcp_port=0, udp_port=busy.getsockname()[1])
        self.assertFalse(h3.play.host())
        self.assertEqual(h3.play.status, ("port_udp_busy", {"port": busy.getsockname()[1]}))
        # double join
        j = self.player("Mira", "lili")
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.assertFalse(j.play.join(f"{IP}:{port}"))
        self.assertFalse(j.play.host())
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing", what="one session")
        self.assertEqual((len(h.drivers), len(j.drivers)), (1, 1))
        self.assertEqual((len(h.games), len(j.games)), (1, 1))

    def test_different_builds(self):
        h = self.player(host_port=True)
        port = self.hosting(h)
        j = self.player("Mira", "lili", build=OTHER)
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: j.play.state == "ended", what="build refusal")
        self.assertEqual(j.play.status[0], "build")
        self.assertEqual(h.play.state, "hosting")
        self.assertEqual(h.play.info["strangers"], 0, "a build refusal is the friend, not a stranger")
        self.assertEqual((h.games, j.games), ([], []))

    def test_a_stranger_first_then_the_friend(self):
        h = self.player(host_port=True, udp_timeout=1.0)
        port = self.hosting(h)
        # strangers from other addresses: garbage and silence
        socks = []
        for i in range(2, 6):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind((f"127.0.0.{i}", 0))
            s.connect((IP, port))
            s.sendall(b"GET / HTTP/1.0\r\n\r\n" if i % 2 else b"\x00\xff" * 8 + b"\n")
            socks.append(s)
        for s in socks:
            self.addCleanup(s.close)
        self.wait(lambda: h.play.info.get("strangers", 0) >= 2, what="strangers counted")
        # a stranger with our version and build that never opens UDP: its opening fails, hosting goes on
        stranger = dl.connect((IP, port), {"build": BUILD, "name": "Eve", "char": "jin", "caps": []})
        self.addCleanup(lambda: (stranger.close(), stranger.join(3)))
        self.wait(lambda: h.play.status[0] in ("host_candidate", "measuring"), what="the candidate")
        self.assertEqual(h.play.state, "opening")
        self.assertEqual(h.play.info["name"], "Eve")
        self.assertEqual(stranger.recv(5)["t"], "open")
        stranger.send(dm.udp_msg(False))                                 # its UDP never got through
        self.wait(lambda: h.play.state == "hosting" and h.play.status[0] == "host_wait", timeout=10,
                  what="hosting again after the failed opening")
        self.assertIsNone(h.play.driver)
        self.assertEqual(h.games, [])
        self.assertNotIn("name", h.play.info)
        self.assertFalse(refused(port), "the listener goes on")
        self.assertEqual(stranger.recv(5), {"t": "refuse", "reason": "udp"})
        # the friend now gets in and plays
        j = self.player("Mira", "lili")
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing", what="the friend plays")
        self.assertEqual(h.play.info["name"], "Mira")
        self.assertEqual((len(h.drivers), len(h.games)), (2, 1), "one driver per link, a game only for the friend")


# ---------------------------------------------------------------------------------------------------- hosting
class HostTest(Base):
    def test_the_host_limit(self):
        self.assertEqual(dm.HOST_LIMIT, 1800)
        h = self.player(host_port=True)
        self.assertEqual(h.play.host_limit, 1800)
        h.play.host_limit = 0.5                                           # shortened
        port = self.hosting(h)
        self.wait(lambda: h.play.state == "ended", timeout=5, what="host_timeout")
        self.assertEqual(h.play.status[0], "host_timeout")
        self.assertTrue(refused(port))
        self.assert_closed()

    def test_the_host_limit_does_not_end_a_session(self):
        h = self.player(host_port=True)
        j = self.player("Mira", "lili")
        h.play.host_limit = 0.5
        self.playing(h, j)
        time.sleep(0.8)
        self.wait(lambda: True)
        self.assertEqual(h.play.state, "playing")

    def test_host_returns_fast_with_a_router_that_sleeps(self):
        r = FakePcpRouter()
        r.start()
        self.addCleanup(r.stop)
        release = threading.Event()
        self.addCleanup(release.set)

        class Slow(portmap.PortMapper):
            def discover(self):
                release.wait(3.0)
                return super().discover()
        h = self.player(host_port=True, make_mapper=mapper_on(r.port, cls=Slow))
        t0 = time.monotonic()
        self.assertTrue(h.play.host())
        self.assertLess(time.monotonic() - t0, 0.5)
        self.assertEqual(h.play.info["ports"], "working")
        self.assertEqual(h.play.info["lan_ip"], IP)
        # the window keeps ticking while the router thinks
        t0 = time.monotonic()
        for _ in range(5):
            h.pump()
        self.assertLess(time.monotonic() - t0, 0.5)
        self.wait(lambda: h.play.info["ports"] == "open", timeout=10, what="the router's answer")
        self.assertEqual(set(r.maps), {("TCP", h.play.info["tcp"]), ("UDP", h.play.udp_port)})
        t0 = time.monotonic()
        h.play.close(0.5)
        self.assertLess(time.monotonic() - t0, 1.5)
        self.wait(lambda: r.maps == {}, what="forwards removed")

    def test_close_while_the_router_still_thinks(self):
        r = FakePcpRouter()
        r.start()
        self.addCleanup(r.stop)
        release = threading.Event()
        self.addCleanup(release.set)

        class Slow(portmap.PortMapper):
            def discover(self):
                release.wait(3.0)
                return super().discover()
        h = self.player(host_port=True, make_mapper=mapper_on(r.port, cls=Slow))
        self.assertTrue(h.play.host())
        t0 = time.monotonic()
        h.play.close(0.5)
        self.assertLess(time.monotonic() - t0, 1.5)
        release.set()
        self.assert_closed(h)
        self.assertEqual(r.maps, {})
        self.assertFalse(any(len(q) >= 60 for q in r.requests), "no MAP request after close")

    def test_a_fake_router_maps_and_the_end_removes(self):
        r = FakePcpRouter()
        r.start()
        self.addCleanup(r.stop)
        h = self.player(host_port=True, make_mapper=mapper_on(r.port))
        port = self.hosting(h)
        self.wait(lambda: h.play.info["ports"] == "open", what="ports open")
        info = h.play.info
        self.assertEqual((info["public_ip"], info["tcp_ext"], info["udp_ext"]), ("203.0.113.9", port, h.play.udp_port))
        self.assertEqual(set(r.maps), {("TCP", port), ("UDP", h.play.udp_port)})
        # the forwards stay through a match and go with the session
        j = self.player("Mira", "lili")
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing", what="playing")
        self.assertEqual(set(r.maps), {("TCP", port), ("UDP", h.play.udp_port)})
        j.play.stop()
        self.wait(lambda: h.play.state == "ended", what="ended")
        self.wait(lambda: r.maps == {}, what="forwards removed")
        # and Stop while hosting removes them too
        self.assertTrue(h.play.host())
        self.wait(lambda: h.play.info["ports"] == "open" and r.maps, what="mapped again")
        h.play.stop()
        self.wait(lambda: r.maps == {}, what="forwards removed after Stop")

    def test_discover_is_never_called_on_loopback_with_t5_portmap_unset(self):
        env = {"T5_NET_BIND": IP}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("T5_PORTMAP", None)
            with Patched(no_router() + [mock.patch.object(portmap, "local_ip_toward",
                                                          side_effect=AssertionError("route"))]) as mocks:
                h = self.player(host_port=True)
                self.hosting(h)
                self.assertEqual(h.play.info["ports"], "off")
                end = time.monotonic() + 0.5                 # (the ports worker answers "off" at once)
                while time.monotonic() < end:
                    h.pump()
                    time.sleep(0.02)
                self.assertEqual(h.play.info["ports"], "off")
                h.play.stop()
                h.play.close()
                self.assert_closed(h)
                for m in mocks:
                    m.assert_not_called()

    def test_the_forwarder_port_reaches_the_hosts_ticket(self):
        """The joiner's UDP through a port-remapping forwarder (the router's outside UDP port): the host's filter lets
        only the forwarder in, so the host's ticket peer is the forwarder's port, never the joiner's own."""
        hp = free_udp_port()
        fwd = Forwarder((IP, hp))
        self.addCleanup(fwd.stop)
        flt = OnlyFrom(fwd)
        mapper = FakeMapper(udp_ext=fwd.port)
        h = self.player(host_port=True, udp_port=hp, make_mapper=lambda: mapper, test_inbound=flt)
        port = self.hosting(h)
        self.wait(lambda: h.play.info["ports"] == "open", what="ports open")
        self.assertEqual(h.play.info["udp_ext"], fwd.port)
        j = self.player("Mira", "lili")
        self.assertTrue(j.play.join(f"{IP}:{port}"))
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing" and h.games and j.games,
                  what="playing through the forwarder")
        th, tj = h.drv.ticket, j.drv.ticket
        self.assertIn(th.peer[1], fwd.upstream_ports())
        self.assertNotEqual(th.peer[1], tj.local_port)
        self.assertEqual(tj.peer, (IP, fwd.port))
        self.assertEqual(h.games[0].env["T5_NET_PEER"], f"{IP}:{th.peer[1]}")
        self.assertEqual(j.games[0].env["T5_NET_PEER"], f"{IP}:{fwd.port}")
        self.assertGreater(flt.dropped, 0, "the joiner's direct punches were dropped by the host's test filter")
        h.play.close()
        self.assertGreaterEqual(mapper.removed, 1)


# ---------------------------------------------------------------------------------------------------- the link
class LinkCutTest(Base):
    def test_the_link_cut_mid_match(self):
        h = self.player(host_port=True)
        j = self.player("Mira", "lili")
        port = self.hosting(h)
        proxy = TcpProxy((IP, port))
        self.addCleanup(proxy.stop)
        self.assertTrue(j.play.join(f"{IP}:{proxy.port}"))
        self.wait(lambda: h.play.state == "playing" and j.play.state == "playing" and h.games and j.games,
                  what="playing")
        for p in (h, j):
            p.say("[netplay] connected (%s), delay 2, peer 1.2.3.4:5" % p.play.role)
        proxy.cut()
        self.wait(lambda: h.play.info.get("link") == "lost" and j.play.info.get("link") == "lost", timeout=30,
                  what="both see the lost link")
        for p in (h, j):
            self.assertEqual((p.play.state, p.play.status[0]), ("playing", "playing_nolink"))
            self.assertTrue(p.games[0].alive, "a lost link never stops a running game")
            self.assertIsNotNone(p.drv.ticket)
        # both fake matches still finish; then the session ends with lost
        drivers = [h.drv, j.drv]
        for p in (h, j):
            p.result(winner=0, score=[2, 0], hash="beef", frames=3000, desync=0)
        self.wait(lambda: h.play.state == "ended" and j.play.state == "ended", what="both ended")
        for p, drv in zip((h, j), drivers):
            self.assertEqual(p.play.info["ended"], "lost")
            self.assertEqual(p.play.status[0], "lost")
            self.assertEqual(len(drv.history), 1, "the game's own result was taken")
            self.assertEqual(drv.history[-1][1]["source"], "game")
        self.wait(lambda: not h.games[0].alive and not j.games[0].alive, timeout=10, what="games stopped")


# ---------------------------------------------------------------------------------------------------- close
class CloseTest(Base):
    def test_close_in_every_state_leaves_nothing(self):
        # hosting
        h = self.player(host_port=True)
        self.hosting(h)
        h.play.close()
        h.play.close()                                                     # twice
        self.assertEqual(h.play.state, "ended")
        self.assertFalse(h.play.tick())
        self.assertFalse(h.play.host())
        self.assert_closed(h)
        # connecting
        j = self.player("Mira", "lili")
        blackhole = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blackhole.bind((IP, 0))
        blackhole.listen(1)
        self.addCleanup(blackhole.close)
        self.assertTrue(j.play.join(f"{IP}:{blackhole.getsockname()[1]}"))
        j.play.close()
        self.assert_closed(j)
        # playing (both sides close; their games stop)
        h2 = self.player(host_port=True)
        j2 = self.player("Mira", "lili")
        self.playing(h2, j2)
        h2.play.close()
        j2.play.close()
        self.assertFalse(h2.games[0].alive or j2.games[0].alive)
        self.assert_closed(h2, j2)

    def test_close_from_the_other_side_while_playing(self):
        h = self.player(host_port=True)
        j = self.player("Mira", "lili")
        self.playing(h, j)
        j.play.close()                                                     # the joiner's window closed
        self.wait(lambda: h.play.state == "ended", what="the host's session ends")
        self.assertEqual(h.play.info["ended"], "left")
        self.wait(lambda: not h.games[0].alive, timeout=10, what="the host's game stopped")
        h.play.close()
        self.assert_closed(h, j)


if __name__ == "__main__":
    unittest.main()
