"""Play by IP: the direct setup between two launchers without the lobby server (lobby/t5lobby/direct_match.py).

Covers: the handshake (join, RTT pings, setup, ok) gives both sides the same seed, delay, fight and clock and the
host's UDP endpoint as the joiner's peer; a build mismatch or another setup version is refused on both sides; a
host nobody joins times out; a silent joiner times out; bad ports are refused; the game environment has the keys
a lobby match hands over (docs/ONLINE.md) and a direct fight adds the fight line and the external start; the
result file is read only for its own match.
"""
import json
import os
import random
import socket
import tempfile
import threading
import unittest

import util  # noqa: F401 -- sys.path, T5_PORTMAP=0
from t5lobby import direct_match as dm

BUILD = "abcdef0123456789"


def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _host_in_thread(server, **kw):
    box = {}

    def run():
        try:
            box["ok"] = dm.host_setup(server, **kw)
        except dm.SetupError as e:
            box["err"] = e

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t, box


class Handshake(unittest.TestCase):
    def setUp(self):
        self.server = dm.listen(port=0, host="127.0.0.1")
        self.port = self.server.getsockname()[1]

    def tearDown(self):
        self.server.close()

    def test_same_setup_on_both_sides(self):
        t, box = _host_in_thread(self.server, build=BUILD, udp_port=7790, name="Host",
                                 fight="1,2,3,3", rng=random.Random(7), now=1700000000)
        joined = dm.join_setup("127.0.0.1", self.port, build=BUILD, udp_port=7791, name="Guest")
        t.join(10)
        expect("err" not in box, f"host failed: {box.get('err')}")
        info, join, setup = box["ok"]
        expect(joined["seed"] == setup["seed"], "both sides get the host's seed")
        expect(joined["delay"] == setup["delay"], "both sides get the same input delay")
        expect(joined["fight"] == "1,2,3,3", "the fight line reaches the joiner")
        expect(joined["start_time"] == 1700000000, "the shared clock is the host's")
        expect(joined["peer"] == ("127.0.0.1", 7790), "the joiner's peer is the host's UDP port")
        expect(info["peer"] == ("127.0.0.1", 7791), "the host's peer is the joiner's UDP port")
        expect(2 <= setup["delay"] <= 10, "delay within the game's range")
        expect(setup["rounds"] == 3 and join["name"] == "Guest", "rounds and the joiner's name")
        expect(0 <= info["rtt_ms"] < 5000, "a round trip was measured")

    def test_build_mismatch_is_refused(self):
        t, box = _host_in_thread(self.server, build=BUILD, udp_port=7790, name="Host")
        with self.assertRaises(dm.SetupError) as cm:
            dm.join_setup("127.0.0.1", self.port, build="0000000000000000", udp_port=7791, name="Guest")
        t.join(10)
        expect(cm.exception.reason == "build_mismatch", "the joiner is told the build differs")
        expect(box.get("err") is not None and box["err"].reason == "build_mismatch",
               "the host reports the same refusal")

    def test_other_setup_version_is_refused(self):
        t, box = _host_in_thread(self.server, build=BUILD, udp_port=7790, name="Host")
        conn = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        with conn:
            conn.sendall(b'{"t":"join","v":99,"build":"%s","udp":7791,"name":"x"}\n' % BUILD.encode())
            with conn.makefile("rb") as rf:
                reply = json.loads(rf.readline().decode())
        t.join(10)
        expect(reply == {"t": "refuse", "reason": "version"}, "an unknown setup version is refused")
        expect(box.get("err") is not None and box["err"].reason == "version", "the host reports it")

    def test_nobody_joins_times_out(self):
        with self.assertRaises(dm.SetupError) as cm:
            dm.host_setup(self.server, build=BUILD, udp_port=7790, name="Host", accept_timeout=0.2)
        expect(cm.exception.reason == "timeout", "no joiner in time is a timeout")

    def test_silent_joiner_times_out(self):
        # A joiner that connects and says nothing must not hold the host for ever.
        conn = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        try:
            with self.assertRaises(dm.SetupError) as cm:
                dm.host_setup(self.server, build=BUILD, udp_port=7790, name="Host", setup_timeout=0.3,
                              accept_timeout=5)
            expect(cm.exception.reason == "timeout", "a silent joiner is a timeout")
        finally:
            conn.close()

    def test_refused_port_is_unreachable(self):
        free = socket.socket()
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
        free.close()
        with self.assertRaises(dm.SetupError) as cm:
            dm.join_setup("127.0.0.1", port, build=BUILD, udp_port=7791, name="Guest", timeout=2)
        expect(cm.exception.reason in ("unreachable", "timeout"), "nothing listening is reported, not raised raw")

    def test_bad_udp_port_is_refused_before_any_traffic(self):
        with self.assertRaises(dm.SetupError):
            dm.host_setup(self.server, build=BUILD, udp_port=0, name="Host", accept_timeout=0.2)
        with self.assertRaises(dm.SetupError):
            dm.join_setup("127.0.0.1", self.port, build=BUILD, udp_port=70000, name="Guest")


class Env(unittest.TestCase):
    SETUP = {"seed": 0xDEADBEEF, "delay": 3, "rounds": 2, "fight": None, "start_time": 1700000000,
             "rtt_ms": 41.25, "peer": ("203.0.113.5", 7790)}

    def test_lobby_keys_for_a_plain_match(self):
        env = dm.game_env("join", my_udp=7791, setup=self.SETUP, build=BUILD, result_file="r.json")
        expect(env["T5_NET_MODE"] == "join" and env["T5_NET_PORT"] == "7791", "mode and own port")
        expect(env["T5_NET_PEER"] == "203.0.113.5:7790", "peer is the other PC's UDP endpoint")
        expect(env["T5_NET_DELAY"] == "3" and env["T5_NET_TIMEOUT"] == str(dm.DEFAULT_TIMEOUT), "delay, timeout")
        expect(env["T5_NET_SEED"] == str(0xDEADBEEF), "the shared seed")
        expect(env["T5_NET_BUILD"] == BUILD, "the build check id")
        expect(env["T5_NET_PATH"] == "direct" and env["T5_NET_CASUAL"] == "1", "direct, casual")
        expect(env["T5_NET_UNLOCKS"] == "closed", "no unlocks on a direct match")
        expect(env["T5_NET_RESULT_FILE"] == "r.json", "result file")
        expect(env["T5_NET_RTT_MS"] == "41.2" or env["T5_NET_RTT_MS"] == "41.3", "rtt rounded to 0.1 ms")
        expect("T5_FIGHT" not in env and "T5_NET_START" not in env, "no fight line means the game's own start")

    def test_direct_fight_adds_the_fight_and_the_clock(self):
        setup = dict(self.SETUP, fight="1,2,3,3")
        env = dm.game_env("host", my_udp=7790, setup=setup, build=BUILD)
        expect(env["T5_FIGHT"] == "1,2,3,3", "the fight line")
        expect(env["T5_NET_START"] == "external", "the netplay start comes from the driver")
        expect(env["PS3_FIXED_TIME"] == "1700000000", "both games share the clock")
        expect("T5_NET_RESULT_FILE" not in env, "no result file when none is given")

    def test_match_id_is_the_same_on_both_sides(self):
        expect(dm.match_id(self.SETUP) == dm.match_id(dict(self.SETUP)), "same setup, same id")
        other = dict(self.SETUP, seed=1)
        expect(dm.match_id(self.SETUP) != dm.match_id(other), "another seed, another id")

    def test_bad_role_is_rejected(self):
        with self.assertRaises(ValueError):
            dm.game_env("spectate", my_udp=7791, setup=self.SETUP, build=BUILD)


class Result(unittest.TestCase):
    def test_only_the_own_match_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"match": "direct-1-2", "winner": 0, "score": [2, 1]}, f)
            expect(dm.read_result(path, "direct-1-2")["winner"] == 0, "the own match is read")
            expect(dm.read_result(path, "direct-9-9") is None, "another match's file is ignored")
            expect(dm.read_result(os.path.join(d, "missing.json"), "direct-1-2") is None, "missing file is None")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json")
            expect(dm.read_result(path, "direct-1-2") is None, "a half-written file is None, not an error")


if __name__ == "__main__":
    unittest.main()
