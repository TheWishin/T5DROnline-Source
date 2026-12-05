"""Play by IP: the wire protocol module (lobby/t5lobby/direct_match.py).

Covers: every message built by the module passes its own checker; every field of every message wrong by type,
range, length and character set is refused with the documented reason; framing (line cap, duplicate keys,
NaN / Infinity / 1e999 at any depth, split and joined lines, a reader that stays broken); 2,000 random byte lines
and 2,000 mutated messages never raise anything but DirectError; the address table; the environment overrides;
the host's setup (input delay = the server's friend-challenge Auto curve capped by the lockstep delay, rounds,
names, picks); clean_report on what MatchDriver._report really passes; the verdict rule of PLAYBYIP_PROTOCOL.md
3.4 row by row; auto_input_delay equals server.lobby._challenge_auto_delay.
"""
import copy
import json
import random
import unittest

import util  # noqa: F401 -- sys.path, T5_PORTMAP=0
from t5lobby import direct_match as dm
from t5lobby import fighters
from t5lobby.server import lobby as server_lobby

BUILD = "0123456789abcdef"
CAPS = ("pick", "skip_intro", "ingame_ui")
SESSION = "0a1b2c3d"
TABLE = fighters.table()
MID = "ip-0a1b2c3d-1"


def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


def first_setup(**kw):
    args = dict(session=SESSION, n=1, table=TABLE, host_char="jin", join_char="lili", names=("Kai", "Mira"),
                caps=CAPS, rtt_ms=41.5, jitter_ms=2.0, now=1796430000, rng=random.Random(5), win_rounds=3)
    args.update(kw)
    return dm.make_setup(**args)


def wire(msg):
    """The message as the other PC receives it."""
    return dm.decode(dm.encode(msg))


def report(winner=0, score=(2, 1), source="game", desync=0, hash="ab12", frames=5000, reason=None):  # noqa: A002
    return dm.clean_report(winner, list(score) if score is not None else None, source, desync, hash, frames, reason)


def valid_messages():
    """One valid instance of every message type, as received."""
    setup = first_setup()
    cont = first_setup(n=2, cont=True, first=setup, now=1796430300)
    v = dm.judge(report(), report())
    return {
        "hello": wire(dm.hello(BUILD, "Mira", "lili", CAPS)),
        "welcome": wire(dm.welcome(BUILD, "Kai", CAPS)),
        "refuse": wire(dm.refuse("busy")),
        "open": wire(dm.open_msg(bytes(range(8)), 7811, 8811)),
        "udp": wire(dm.udp_msg(True)),
        "start": wire(dm.start(setup)),
        "start_cont": wire(dm.start(cont)),
        "ready": wire(dm.ready(MID)),
        "result": wire(dm.result(MID, report())),
        "verdict": wire(dm.verdict(MID, v, dm.REMATCH_WINDOW, True)),
        "rematch": wire(dm.rematch(MID, True, True)),
        "again": wire(dm.again(MID, "accepted")),
        "leave": wire(dm.leave("closed")),
        "ping": wire(dm.ping(17)),
        "pong": wire(dm.pong(17)),
    }


def run_checker(msg):
    """Every checker with the context a launcher in the right phase gives it (what the fuzz tests call)."""
    kind = msg.get("t")
    if kind == "hello":
        return dm.check_hello(msg, BUILD, TABLE)
    if kind == "welcome":
        return dm.check_welcome(msg, BUILD)
    if kind == "refuse":
        return dm.check_refuse(msg)
    if kind == "open":
        return dm.check_open(msg)
    if kind == "udp":
        return dm.check_udp(msg)
    if kind == "start":
        if msg.get("continue") is True:
            return dm.check_start(msg, TABLE, CAPS, session=SESSION, last_n=1, may_continue=True)
        return dm.check_start(msg, TABLE, CAPS)
    if kind == "ready":
        return dm.check_ready(msg, MID)
    if kind == "result":
        return dm.check_result(msg)
    if kind == "verdict":
        return dm.check_verdict(msg, MID, CAPS)
    if kind == "rematch":
        return dm.check_rematch(msg)
    if kind == "again":
        return dm.check_again(msg, MID)
    if kind == "leave":
        return dm.check_leave(msg)
    if kind in ("ping", "pong"):
        return dm.check_ping(msg)
    raise AssertionError(f"decode let {kind!r} through")


class ValidMessages(unittest.TestCase):
    def test_every_message_passes_its_checker(self):
        msgs = valid_messages()
        expect(set(m["t"] for m in msgs.values()) == set(dm.MESSAGES), "one instance of every message type")
        for name, msg in msgs.items():
            run_checker(msg)
            expect(len(dm.encode(msg)) <= dm.MAX_LINE, f"{name} fits in a line")

    def test_handshake_values(self):
        h = dm.check_hello(wire(dm.hello(BUILD, "Mira", "lili", ["ingame_ui", "pick", "skip_intro"])), BUILD, TABLE)
        expect(h == {"build": BUILD, "name": "Mira", "char": "lili", "caps": CAPS}, f"hello read back: {h}")
        w = dm.check_welcome(wire(dm.welcome(BUILD, "Kai", ["pick"])), BUILD)
        expect(w == {"build": BUILD, "name": "Kai", "caps": ("pick",)}, f"welcome read back: {w}")
        tag, ports = dm.check_open(wire(dm.open_msg(b"\x01\x02\x03\x04\x05\x06\x07\x08", 7811, 8811)))
        expect(tag == b"\x01\x02\x03\x04\x05\x06\x07\x08" and ports == [7811, 8811], "tag and both ports")
        msg = dm.open_msg(b"\x00" * 8, 7811, 7811)
        expect("udp_ext" not in msg, "an equal external port is not sent")
        expect(dm.check_open(wire(msg))[1] == [7811], "one port")
        expect(dm.check_udp(wire(dm.udp_msg(False))) is False, "udp ok false")
        for reason in dm.REFUSE_REASONS:
            expect(dm.check_refuse(wire(dm.refuse(reason))) == reason, f"refuse {reason}")
        for reason in dm.LEAVE_REASONS:
            expect(dm.check_leave(wire(dm.leave(reason))) == reason, f"leave {reason}")
        for state in dm.AGAIN_STATES:
            expect(dm.check_again(wire(dm.again(MID, state)), MID) == state, f"again {state}")
        expect(dm.check_rematch(wire(dm.rematch(MID, False, True))) == (MID, False, True), "rematch read back")
        expect(dm.check_ping(wire(dm.pong(dm.PING_MAX))) == dm.PING_MAX, "largest ping number")

    def test_start_reads_back_as_the_same_setup(self):
        setup = first_setup()
        got = dm.check_start(wire(dm.start(setup)), TABLE, CAPS)
        expect(got == setup, f"the joiner holds the host's setup: {got} vs {setup}")
        cont = first_setup(n=2, cont=True, first=setup, now=1796430300, host_char="paul", join_char="king")
        msg = wire(dm.start(cont))
        for key in ("key", "seed", "delay", "input_delay", "rounds", "rtt", "jitter"):
            expect(key not in msg, f"a continued start does not carry {key}")
        got2 = dm.check_start(msg, TABLE, CAPS, session=SESSION, last_n=1, may_continue=True)
        expect(dm.merge_continue(setup, got2) == cont, "continued setup = first + what changed")
        expect(cont.key == setup.key and cont.seed == setup.seed and cont.delay == setup.delay
               and cont.input_delay == setup.input_delay and cont.rounds == setup.rounds,
               "key, seed, delays and rounds stay those of the first match")
        expect(cont.fight["p1"] == "paul" and cont.fight["p2"] == "king", "new fighters in the continued match")
        expect(got2.session == SESSION and got2.number == 2, "session and number of the match id")

    def test_result_and_verdict_read_back(self):
        rep = report(winner=1, score=(1, 3), hash="ABCDEF", frames=12345)
        got = dm.check_result(wire(dm.result(MID, rep)))
        expect(got == dict(rep, match=MID), f"result read back: {got}")
        expect(got["hash"] == "abcdef", "hash in lower case")
        v = dm.judge(rep, rep)
        got = dm.check_verdict(wire(dm.verdict(MID, v, 20, True)), MID, CAPS)
        expect(got == {"match": MID, "status": "confirmed", "winner": 1, "score": [1, 3], "reason": None,
                       "again": True, "window": 20, "ui": True}, f"verdict read back: {got}")
        got = dm.check_verdict(wire(dm.verdict(MID, v, 20, True)), MID, ("pick",))
        expect(got["ui"] is False, "ui counts as false without the own cap ingame_ui")
        void = dm.judge(rep, report(winner=0, score=(3, 1)))
        msg = wire(dm.verdict(MID, void, 20, True))
        expect(msg["again"] is False and msg["window"] == 0 and msg["ui"] is False,
               "no play again after a void match, window 0")

    def test_longest_messages_fit_the_line(self):
        long_name = "A" * 16
        setup = first_setup(names=(long_name, long_name), rtt_ms=4999.9, jitter_ms=4999.9)
        expect(len(dm.encode(dm.start(setup))) < dm.MAX_LINE // 2, "start with the longest values is short")
        expect(len(dm.encode(dm.hello("x" * 64, long_name, "x" * 24, CAPS))) < 400, "hello")
        rep = report(hash="f" * 64, frames=dm.COUNT_MAX, desync=dm.COUNT_MAX, reason="peer_load_timeout")
        expect(len(dm.encode(dm.result("ip-ffffffff-9999", rep))) < 400, "result")


# ---------------------------------------------------------------------------- wrong fields

INT_JUNK = [True, False, None, "3", 1.5, [], {}, -1, 2 ** 64]
STR_JUNK = [5, None, True, [], {}, "", "a b", "abc\n", "\u00e9t\u00e9", "x" * 200]


def _set(msg, path, value):
    m = copy.deepcopy(msg)
    target = m
    for key in path[:-1]:
        target = target[key]
    if value is _DEL:
        target.pop(path[-1], None)
    else:
        target[path[-1]] = value
    return m


_DEL = object()


class WrongFields(unittest.TestCase):
    def refused(self, msg, path, values, reason, check):
        for value in values:
            bad = _set(msg, path, value)
            with self.assertRaises(dm.DirectError, msg=f"{msg['t']}.{'.'.join(map(str, path))} = {value!r}") as cm:
                check(bad)
            expect(cm.exception.reason == reason,
                   f"{msg['t']}.{path} = {value!r}: reason {cm.exception.reason}, wanted {reason}")

    def test_hello(self):
        h = valid_messages()["hello"]
        check = lambda m: dm.check_hello(m, BUILD, TABLE)  # noqa: E731
        self.refused(h, ["t"], ["welcome", None, 1], "protocol", check)
        self.refused(h, ["proto"], ["t5dr", None, 1, _DEL, "T5DR-DIRECT"], "protocol", check)
        self.refused(h, ["v"], [True, "2", 2.0, None, _DEL], "protocol", check)
        self.refused(h, ["v"], [1, 3, 0, -2], "version", check)
        self.refused(h, ["build"], STR_JUNK + ["x" * 65, "abc/def", "a\\b", _DEL], "protocol", check)
        self.refused(h, ["build"], ["fedcba9876543210"], "build", check)
        self.refused(h, ["caps"], [None, "pick", {}, ["Pick"], ["pick", 3], ["a" * 25], ["x"] * 17, _DEL,
                                   ["pick", None]], "protocol", check)
        # never an error: names and characters fall back
        for name in [None, 5, "", "x", "a" * 17, "a" * 40, "<b>", "Kai\n", " Kai", "K\u00e4i"]:
            expect(check(_set(h, ["name"], name))["name"] == "", f"name {name!r} counts as empty")
        for char in [None, 5, "", "JIN", "jin ", "nobody", "random", "jinpachi", "panda", "../x", "x" * 25]:
            expect(check(_set(h, ["char"], char))["char"] == "random", f"char {char!r} counts as random")
        got = check(_set(h, ["caps"], ["pick", "future_cap", "pick"]))
        expect(got["caps"] == ("pick",), "unknown caps dropped, duplicates once")
        expect(check(_set(h, ["extra"], {"x": 1}))["build"] == BUILD, "unknown keys are ignored")

    def test_welcome(self):
        w = valid_messages()["welcome"]
        check = lambda m: dm.check_welcome(m, BUILD)  # noqa: E731
        self.refused(w, ["t"], ["hello"], "protocol", check)
        self.refused(w, ["v"], [True, "2", None, _DEL], "protocol", check)
        self.refused(w, ["v"], [1, 3], "version", check)
        self.refused(w, ["build"], STR_JUNK + ["x" * 65], "protocol", check)
        self.refused(w, ["build"], ["fedcba9876543210"], "build", check)
        self.refused(w, ["caps"], [None, ["PICK"], ["x"] * 17], "protocol", check)

    def test_refuse_leave_unknown_reasons(self):
        r = valid_messages()["refuse"]
        for reason in [None, 5, "", "Busy", "build_mismatch", "x" * 100, _DEL]:
            expect(dm.check_refuse(_set(r, ["reason"], reason)) == "no_answer", f"refuse {reason!r} = no answer")
        lv = valid_messages()["leave"]
        for reason in [None, 5, "", "LEFT", "kicked", _DEL]:
            expect(dm.check_leave(_set(lv, ["reason"], reason)) == "left", f"leave {reason!r} = left")

    def test_open_udp(self):
        o = valid_messages()["open"]
        self.refused(o, ["tag"], STR_JUNK + ["0" * 15, "0" * 17, "ABCDEF0123456789", "g" * 16, _DEL], "protocol",
                     dm.check_open)
        self.refused(o, ["udp"], INT_JUNK + [0, 65536, _DEL], "protocol", dm.check_open)
        self.refused(o, ["udp_ext"], INT_JUNK + [0, 65536], "protocol", dm.check_open)
        u = valid_messages()["udp"]
        self.refused(u, ["ok"], [1, 0, "true", None, _DEL], "protocol", dm.check_udp)

    def test_start(self):
        s = valid_messages()["start"]
        check = lambda m: dm.check_start(m, TABLE, CAPS)  # noqa: E731
        self.refused(s, ["t"], ["ready"], "protocol", check)
        self.refused(s, ["continue"], [1, None, "false", _DEL], "bad_setup", check)
        self.refused(s, ["match"], STR_JUNK + ["ip-0a1b2c3d-0", "ip-0A1B2C3D-1", "ip-0a1b2c3-1", "ip-0a1b2c3d-12345",
                                               "m0a1b2c3d0a1", "ip-0a1b2c3d-1/..", _DEL], "bad_setup", check)
        self.refused(s, ["key"], STR_JUNK + ["0" * 31, "0" * 33, "A" * 32, _DEL], "bad_setup", check)
        self.refused(s, ["seed"], INT_JUNK[:-2] + [-1, 2 ** 32, _DEL], "bad_setup", check)
        self.refused(s, ["delay"], INT_JUNK + [11, _DEL], "bad_setup", check)
        self.refused(s, ["input_delay"], [True, "1", 1.0, -1, 9, 4, _DEL], "bad_setup", check)   # delay is 3
        self.refused(s, ["rounds"], INT_JUNK + [0, 6, _DEL], "bad_setup", check)
        self.refused(s, ["time"], INT_JUNK + [1577836799, 4102444801, _DEL], "bad_setup", check)
        for key in ("rtt", "jitter"):
            self.refused(s, [key], [True, None, "41", [], -0.1, 5000.1, 1e300, _DEL], "bad_setup", check)
        self.refused(s, ["fight"], [None, [], "1,2,3", _DEL], "bad_setup", check)
        for key in ("p1", "p2"):
            self.refused(s, ["fight", key], STR_JUNK + ["random", "nobody", "JIN", "s20", _DEL], "bad_setup", check)
        self.refused(s, ["fight", "stage"], STR_JUNK + ["random", "s99", "jin", _DEL], "bad_setup", check)
        self.refused(s, ["fight", "pick"], INT_JUNK + [15, 31, _DEL], "bad_setup", check)
        self.refused(s, ["fight", "skip_intro"], [1, None, "true", _DEL], "bad_setup", check)
        self.refused(s, ["names"], [None, "Kai", ["Kai"], ["Kai", "Mira", "Zed"], ["Kai", 5], ["Kai", ""],
                                    ["Kai", "x" * 17], ["Kai", "Mi\nra"], ["Kai", " Mira"], _DEL], "bad_setup", check)
        # the own game's caps limit what the host may ask for
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(s, TABLE, ("skip_intro",))
        expect(cm.exception.reason == "bad_setup", "pick 30 without the own cap pick")
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(s, TABLE, ("pick",))
        expect(cm.exception.reason == "bad_setup", "skip_intro without the own cap")
        ok = dm.check_start(_set(_set(s, ["fight", "pick"], 0), ["fight", "skip_intro"], False), TABLE, ())
        expect(ok.fight["pick"] == 0, "a game without caps takes pick 0, no skip")
        ok = dm.check_start(_set(s, ["input_delay"], None), TABLE, CAPS)
        expect(ok.input_delay is None, "input_delay null = each player's own setting")
        expect(dm.check_start(_set(s, ["rtt"], 41), TABLE, CAPS).rtt_ms == 41.0, "an integer round trip")
        # a boss / unverified fighter is a key the game knows, but no player can pick it (the lobby refuses it too)
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(_set(s, ["fight", "p1"], "jinpachi"), TABLE, CAPS)
        expect(cm.exception.reason == "bad_setup", "a boss as p1 is bad_setup")

    def test_start_order_rules(self):
        s = valid_messages()["start"]
        c = valid_messages()["start_cont"]
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(s, TABLE, CAPS, session="ffffffff")
        expect(cm.exception.reason == "bad_setup", "another session's match id")
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(s, TABLE, CAPS, session=SESSION, last_n=1)
        expect(cm.exception.reason == "bad_setup", "a counter that does not grow")
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(c, TABLE, CAPS, session=SESSION, last_n=1, may_continue=False)
        expect(cm.exception.reason == "restart", "a continued start nobody agreed to")
        with self.assertRaises(dm.DirectError) as cm:
            dm.check_start(_set(s, ["match"], "ip-0a1b2c3d-2"), TABLE, CAPS, session=SESSION, last_n=1,
                           may_continue=True)
        expect(cm.exception.reason == "bad_setup", "a second first start in one link")
        check = lambda m: dm.check_start(m, TABLE, CAPS, session=SESSION, last_n=1, may_continue=True)  # noqa: E731
        self.refused(c, ["time"], INT_JUNK + [_DEL], "bad_setup", check)
        self.refused(c, ["fight", "p1"], ["random", None], "bad_setup", check)
        self.refused(c, ["names"], [None, ["Kai"]], "bad_setup", check)
        self.refused(c, ["match"], ["ip-0a1b2c3d-1", "ip-ffffffff-2"], "bad_setup", check)

    def test_ready(self):
        r = valid_messages()["ready"]
        check = lambda m: dm.check_ready(m, MID)  # noqa: E731
        self.refused(r, ["match"], STR_JUNK + ["ip-0a1b2c3d-2", _DEL], "protocol", check)

    def test_result(self):
        r = valid_messages()["result"]
        check = dm.check_result
        self.refused(r, ["match"], STR_JUNK + ["m0123456789ab", "ip-0a1b2c3d-0", "ip-0a1b2c3d-1 ", _DEL], "protocol",
                     check)
        self.refused(r, ["winner"], [True, False, 2, -1, "0", 0.0, [], _DEL], "protocol", check)
        self.refused(r, ["score"], [[2], [2, 1, 0], [2, "1"], [2, True], [10, 0], [-1, 0], [2.0, 1], "2-1", {},
                                    _DEL], "protocol", check)
        self.refused(r, ["source"], STR_JUNK + ["manual", "GAME", _DEL], "protocol", check)
        self.refused(r, ["desync"], INT_JUNK[:-2] + [-1, dm.COUNT_MAX + 1, _DEL], "protocol", check)
        self.refused(r, ["hash"], [5, True, "", "xyz", "a" * 65, "ab cd", [], _DEL], "protocol", check)
        self.refused(r, ["frames"], [True, "5", 1.5, -1, dm.COUNT_MAX + 1, [], _DEL], "protocol", check)
        self.refused(r, ["reason"], [5, True, "", "Quit", "exit 3", "a" * 33, "x-y", [], _DEL], "protocol", check)
        expect(check(_set(r, ["reason"], "something_new"))["reason"] == "other", "an unknown reason key = other")
        expect(check(_set(r, ["score"], None))["score"] is None, "no score")

    def test_verdict(self):
        v = valid_messages()["verdict"]
        check = lambda m: dm.check_verdict(m, MID, CAPS)  # noqa: E731
        self.refused(v, ["match"], STR_JUNK + ["ip-0a1b2c3d-2", _DEL], "protocol", check)
        self.refused(v, ["status"], STR_JUNK + ["CONFIRMED", "won", _DEL], "protocol", check)
        self.refused(v, ["winner"], [True, 2, "1", _DEL], "protocol", check)
        self.refused(v, ["score"], [[1], [1, 2, 3], [11, 0], _DEL], "protocol", check)
        self.refused(v, ["reason"], [5, "Desync", "", _DEL], "protocol", check)
        self.refused(v, ["again"], [1, None, "true", _DEL], "protocol", check)
        self.refused(v, ["ui"], [1, None, _DEL], "protocol", check)
        self.refused(v, ["window"], INT_JUNK + [61, _DEL], "protocol", check)
        got = check(_set(v, ["status"], "void"))
        expect(got["again"] is False and got["window"] == 0 and got["ui"] is False,
               "again counts as false unless the match was confirmed")

    def test_rematch_again_ping(self):
        rm = valid_messages()["rematch"]
        self.refused(rm, ["match"], STR_JUNK + [_DEL], "protocol", dm.check_rematch)
        self.refused(rm, ["accept"], [1, None, "yes", _DEL], "protocol", dm.check_rematch)
        self.refused(rm, ["keep"], [1, None, _DEL], "protocol", dm.check_rematch)
        ag = valid_messages()["again"]
        check = lambda m: dm.check_again(m, MID)  # noqa: E731
        self.refused(ag, ["match"], STR_JUNK + ["ip-0a1b2c3d-2"], "protocol", check)
        self.refused(ag, ["state"], STR_JUNK + ["ACCEPTED", "maybe", _DEL], "protocol", check)
        for kind in ("ping", "pong"):
            p = valid_messages()[kind]
            self.refused(p, ["n"], INT_JUNK + [dm.PING_MAX + 1, _DEL], "protocol", dm.check_ping)

    def test_checkers_refuse_other_messages_and_non_dicts(self):
        msgs = valid_messages()
        checkers = [lambda m: dm.check_hello(m, BUILD, TABLE), lambda m: dm.check_welcome(m, BUILD), dm.check_refuse,
                    dm.check_open, dm.check_udp, lambda m: dm.check_start(m, TABLE, CAPS),
                    lambda m: dm.check_ready(m, MID), dm.check_result, lambda m: dm.check_verdict(m, MID, CAPS),
                    dm.check_rematch, lambda m: dm.check_again(m, MID), dm.check_leave, dm.check_ping]
        for check in checkers:
            for junk in (None, [], "hello", 5, {"t": 5}):
                with self.assertRaises(dm.DirectError):
                    check(junk)
            wrong = [m for m in msgs.values() if m["t"] not in ("ping", "pong")]
            hits = 0
            for msg in wrong:
                try:
                    check(msg)
                    hits += 1
                except dm.DirectError as e:
                    expect(e.reason in ("protocol", "bad_setup", "restart"), f"reason {e.reason}")
            expect(hits <= 2, "a checker takes only its own message type")


# ---------------------------------------------------------------------------- framing

class Framing(unittest.TestCase):
    def bad(self, line):
        with self.assertRaises(dm.DirectError, msg=repr(line[:80])) as cm:
            dm.decode(line)
        expect(cm.exception.reason == "protocol", "framing errors are protocol errors")

    def test_decode_refuses(self):
        for line in [b"", b"\n", b"null\n", b"[]\n", b"5\n", b'"x"\n', b"{}\n", b'{"t":"nope"}\n', b'{"t":5}\n',
                     b'{"t":"ping","n":1', b"\xff\xfe\n", b'{"t":"ping","n":1}\n{"t":"ping","n":2}\n',
                     b'{"t":"ping","n":1,"n":2}\n', b'{"t":"ping","t":"ping","n":1}\n',
                     b'{"t":"ping","n":NaN}\n', b'{"t":"ping","n":Infinity}\n', b'{"t":"ping","n":-Infinity}\n',
                     b'{"t":"ping","n":1e999}\n', b'{"t":"ping","n":-1e999}\n',
                     b'{"t":"ping","x":{"y":[1,2,[3,1e999]]}}\n', b'{"t":"ping","x":{"y":{"z":1,"z":2}}}\n',
                     b'{"t":"ping","x":"\x01"}\n', b"[" * 1500 + b"]" * 500 + b"\n",
                     b'{"t":"ping","n":' + b"1" * 5000 + b"}\n"]:
            self.bad(line)
        self.bad("not bytes")
        self.bad(b'{"t":"ping","pad":"' + b"x" * dm.MAX_LINE + b'"}\n')

    def test_decode_accepts(self):
        expect(dm.decode(b'{"t":"ping","n":1}') == {"t": "ping", "n": 1}, "without the newline")
        expect(dm.decode(b'{"t":"ping","n":1}\r\n') == {"t": "ping", "n": 1}, "CR LF")
        expect(dm.decode(b'{"t":"ping","n":1,"x":1.5e3}\n')["x"] == 1500.0, "finite floats are fine")
        line = b'{"t":"ping","n":1,"pad":"'
        line += b"x" * (dm.MAX_LINE - len(line) - 3) + b'"}\n'
        expect(len(line) == dm.MAX_LINE and dm.decode(line)["n"] == 1, "exactly MAX_LINE bytes with the newline")
        self.bad(line[:-3] + b'x"}\n')
        expect(dm.decode(json.dumps({"t": "ping", "n": 1, "s": "\u00e9"}).encode())["s"] == "\u00e9",
               "escaped non-ASCII text decodes")
        expect(dm.decode('{"t":"ping","n":1,"s":"\u00e9"}'.encode("utf-8"))["s"] == "\u00e9", "raw UTF-8")

    def test_encode(self):
        line = dm.encode(dm.hello(BUILD, "Mira", "lili", CAPS))
        expect(line.endswith(b"\n") and line.count(b"\n") == 1 and line.isascii(), "one ASCII line")
        with self.assertRaises(ValueError):
            dm.encode({"t": "ping", "n": float("nan")})
        with self.assertRaises(ValueError):
            dm.encode({"t": "ping", "pad": "x" * dm.MAX_LINE})
        with self.assertRaises(ValueError):
            dm.encode({"t": "nope"})
        expect(b"\\u00e9" in dm.encode({"t": "ping", "n": 1, "s": "\u00e9"}), "ensure_ascii")

    def test_line_reader(self):
        r = dm.LineReader()
        a, b = dm.encode(dm.ping(1)), dm.encode(dm.pong(2))
        expect(r.feed(a[:5]) == [] and r.pending == 5, "half a line waits")
        expect(r.feed(a[5:] + b[:3]) == [{"t": "ping", "n": 1}] and r.pending == 3, "one complete line")
        expect(r.feed(b[3:] + a + a) == [{"t": "pong", "n": 2}, {"t": "ping", "n": 1}, {"t": "ping", "n": 1}],
               "several lines in one read")
        expect(r.pending == 0, "nothing left")
        # a line that never ends is cut at MAX_LINE bytes, even when it arrives one byte at a time
        r = dm.LineReader()
        with self.assertRaises(dm.DirectError):
            for _ in range(dm.MAX_LINE + 1):
                r.feed(b"x")
        expect(r.pending == 0, "the buffer is dropped")
        with self.assertRaises(dm.DirectError):
            r.feed(a)
        r = dm.LineReader()
        with self.assertRaises(dm.DirectError):
            r.feed(a + b"garbage\n" + a)
        with self.assertRaises(dm.DirectError):
            r.feed(a)                                      # broken for good
        r = dm.LineReader()
        expect(r.feed(b"x" * (dm.MAX_LINE - 1)) == [] and r.pending == dm.MAX_LINE - 1,
               "MAX_LINE - 1 bytes may still end with a newline")
        with self.assertRaises(dm.DirectError):
            r.feed(b"\n")                                  # (but they are not JSON)
        with self.assertRaises(dm.DirectError):
            dm.LineReader().feed("text, not bytes")


# ---------------------------------------------------------------------------- fuzz

_POOL = [None, True, False, 0, 1, -1, 30, 2 ** 31, 2 ** 64, -(2 ** 70), 0.5, 1e308, float("nan"), float("inf"),
         float("-inf"), "", "x", "jin", "random", "s20", "ip-0a1b2c3d-1", "ip-0a1b2c3d-2", "0" * 32, "f" * 16,
         "\u00e9\u4e2d", "a" * 300, [], [1, 2], [0, 1], ["Kai", "Mira"], ["Kai"], {}, {"p1": "jin"}, {"t": "ping"},
         [[[]]], {"a": {"b": [None]}}]


def _mutate(msg, rng):
    m = copy.deepcopy(msg)
    for _ in range(rng.randint(1, 3)):
        target = m
        if "fight" in m and isinstance(m["fight"], dict) and rng.random() < 0.3:
            target = m["fight"]
        action = rng.random()
        keys = list(target.keys())
        if action < 0.15 and keys:
            target.pop(rng.choice(keys))
        elif action < 0.25:
            target[rng.choice(["x", "extra", "t2", "n", "match"])] = rng.choice(_POOL)
        elif keys:
            target[rng.choice(keys)] = copy.deepcopy(rng.choice(_POOL))
    return m


def _mutate_bytes(line, rng):
    b = bytearray(line)
    for _ in range(rng.randint(1, 4)):
        op = rng.random()
        i = rng.randrange(len(b)) if b else 0
        if op < 0.4 and b:
            b[i] = rng.randrange(256)
        elif op < 0.7 and b:
            del b[i]
        else:
            b.insert(i, rng.choice(b'{}[]":,0123456789.eE-+ntfa\\\n\xff'))
    return bytes(b)


class Fuzz(unittest.TestCase):
    def run_line(self, line, stats):
        try:
            msg = dm.decode(line)
        except dm.DirectError:
            stats["framing"] += 1
            return
        try:
            run_checker(msg)
            stats["ok"] += 1
        except dm.DirectError as e:
            expect(e.reason in dm.REASONS, f"reason {e.reason}")
            stats["refused"] += 1

    def test_random_byte_lines(self):
        rng = random.Random(1205)
        stats = {"framing": 0, "ok": 0, "refused": 0}
        alphabet = b'{}[]":,0123456789.eE-+tnulrfasNIy \\\x00\xff\xc3\xa9'
        for i in range(2000):
            n = rng.randint(0, 300) if i % 10 else rng.randint(2000, 2100)
            if i % 2:
                line = bytes(rng.randrange(256) for _ in range(n))
            else:
                line = b'{"t":"' + rng.choice([b"ping", b"start", b"result", b"verdict", b"hello"]) + b'",' + \
                    bytes(rng.choice(alphabet) for _ in range(n))
            self.run_line(line, stats)
            reader = dm.LineReader()
            try:
                for k in range(0, len(line), 7):
                    reader.feed(line[k:k + 7])
                reader.feed(b"\n")
            except dm.DirectError:
                pass
        expect(sum(stats.values()) == 2000, "every line was handled")

    def test_mutated_messages(self):
        rng = random.Random(512)
        base = list(valid_messages().values())
        stats = {"framing": 0, "ok": 0, "refused": 0}
        for i in range(2000):
            msg = rng.choice(base)
            if i % 2:
                line = json.dumps(_mutate(msg, rng), allow_nan=True).encode() + b"\n"
            else:
                line = _mutate_bytes(dm.encode(msg), rng)
            self.run_line(line, stats)
        expect(sum(stats.values()) == 2000, "every message was handled")
        expect(stats["refused"] > 200 and stats["ok"] > 50,
               f"the mutations reach the checkers both ways: {stats}")


# ---------------------------------------------------------------------------- addresses and settings

class Addresses(unittest.TestCase):
    def test_table(self):
        good = [("203.0.113.5", ("203.0.113.5", 7810)), ("203.0.113.5:7810", ("203.0.113.5", 7810)),
                ("  203.0.113.5:9000 ", ("203.0.113.5", 9000)), ("127.0.0.1", ("127.0.0.1", 7810)),
                ("192.168.1.20:1", ("192.168.1.20", 1)), ("10.0.0.1:65535", ("10.0.0.1", 65535)),
                ("100.64.0.1", ("100.64.0.1", 7810)), ("223.255.255.255", ("223.255.255.255", 7810)),
                ("1.0.0.0", ("1.0.0.0", 7810)), ("8.8.8.8:07810", ("8.8.8.8", 7810)),
                ("1.2.3.4\n", ("1.2.3.4", 7810)), ("\t1.2.3.4:80 ", ("1.2.3.4", 80))]   # pasted text
        for text, want in good:
            expect(dm.parse_address(text, 7810) == want, f"{text!r} -> {want}")
        bad = ["", "   ", "localhost", "example.com", "example.com:7810", "203.0.113", "203.0.113.5.6",
               "203.0.113.256", "203.0.113.5:", "203.0.113.5:0", "203.0.113.5:65536", "203.0.113.5:99999",
               "203.0.113.5:-1", "203.0.113.5:+80", "203.0.113.5:80a", "203.0.113.5:007810", "203.0.113.5 :7810", "203.0.113 .5",
               "0.0.0.0", "0.1.2.3", "224.0.0.1", "239.255.255.250", "240.0.0.1", "255.255.255.255",
               "010.0.0.1", "10.00.0.1", "1.2.3.04", "\uff11.2.3.4", "1.2.3.\u0664", "0x7f.0.0.1", "2130706433",
               "1.2.3.4/24", "1.2.3.4\n5","x" * 100, "1.2.3.4:7810:1", "http://1.2.3.4"]
        for text in bad:
            with self.assertRaises(dm.DirectError, msg=repr(text)) as cm:
                dm.parse_address(text, 7810)
            expect(cm.exception.reason == "bad_address", f"{text!r}: {cm.exception.reason}")
        for text in ["::1", "[::1]", "[::1]:7810", "fe80::1%3", "2001:db8::5", "[2001:db8::5]:7810",
                     "::ffff:1.2.3.4"]:
            with self.assertRaises(dm.DirectError, msg=repr(text)) as cm:
                dm.parse_address(text, 7810)
            expect(cm.exception.reason == "ipv6", f"{text!r}: {cm.exception.reason}")
        for junk in (None, 5, b"1.2.3.4", ["1.2.3.4"]):
            with self.assertRaises(dm.DirectError):
                dm.parse_address(junk, 7810)
        with self.assertRaises(dm.DirectError):
            dm.parse_address("1.2.3.4", 0)

    def test_default_port_from_the_environment(self):
        import os
        old = os.environ.get("T5_DIRECT_TCP")
        try:
            os.environ["T5_DIRECT_TCP"] = "9100"
            expect(dm.parse_address("1.2.3.4") == ("1.2.3.4", 9100), "T5_DIRECT_TCP is the default port")
        finally:
            if old is None:
                os.environ.pop("T5_DIRECT_TCP", None)
            else:
                os.environ["T5_DIRECT_TCP"] = old

    def test_environment_values(self):
        expect(dm.tcp_port({}) == 7810 and dm.udp_port({}) == 7811 and dm.rounds({}) == 3, "defaults")
        expect(dm.tcp_port({"T5_DIRECT_TCP": " 9100 "}) == 9100, "a port")
        expect(dm.udp_port({"T5_DIRECT_UDP": "9101"}) == 9101, "a UDP port")
        for value in ("0", "65536", "-5", "abc", "", "7810.0", "\uff17\uff18\uff11\uff10"):
            expect(dm.tcp_port({"T5_DIRECT_TCP": value}) == 7810, f"T5_DIRECT_TCP={value!r} ignored")
            expect(dm.udp_port({"T5_DIRECT_UDP": value}) == 7811, f"T5_DIRECT_UDP={value!r} ignored")
        for value, want in (("1", 1), ("5", 5), ("0", 3), ("6", 3), ("x", 3)):
            expect(dm.rounds({"T5_DIRECT_ROUNDS": value}) == want, f"T5_DIRECT_ROUNDS={value!r}")

    def test_direct_error(self):
        e = dm.DirectError("udp", port=7811)
        expect(e.reason == "udp" and e.params == {"port": 7811}, "reason and parameters")
        with self.assertRaises(ValueError):
            dm.DirectError("some free text")
        expect("protocol" in dm.REASONS and "bad_setup" in dm.REASONS and len(dm.REASONS) == 23, "23 reason keys")


# ---------------------------------------------------------------------------- the host's setup

class MakeSetup(unittest.TestCase):
    def test_delays_follow_the_round_trip(self):
        for rtt in (0, 10, 59.9, 60, 60.1, 99, 150, 151, 220, 300, 351, 900, 4999):
            s = first_setup(rtt_ms=rtt, jitter_ms=0)
            auto = server_lobby._challenge_auto_delay(float(rtt))
            expect(2 <= s.delay <= 10, "lockstep delay in the game's range")
            expect(s.input_delay == min(s.delay, auto), f"rtt {rtt}: input delay {s.input_delay}")
            dm.check_start(wire(dm.start(s)), TABLE, CAPS)
        s = first_setup(rtt_ms=9999, jitter_ms=-3)
        expect(s.rtt_ms == dm.RTT_MAX and s.jitter_ms == 0, "measurements clamped into the wire's range")
        with self.assertRaises(ValueError):
            first_setup(rtt_ms=float("nan"))

    def test_values(self):
        s = first_setup()
        expect(dm.KEY_RE.fullmatch(s.key) and 0 <= s.seed <= dm.SEED_MAX, "key and seed")
        expect(s.match == MID and s.names == ("Kai", "Mira") and s.rounds == 3, "match id, names, rounds")
        expect(s.fight["p1"] == "jin" and s.fight["p2"] == "lili", "chosen fighters kept")
        expect(s.fight["pick"] == 30 and s.fight["skip_intro"] is True, "both caps -> pick and skip")
        s2 = first_setup(caps=("ingame_ui",), host_char="random", join_char="no_such", names=("x", None))
        expect(s2.fight["pick"] == 0 and s2.fight["skip_intro"] is False, "no common caps")
        expect(TABLE.valid_fighter(s2.fight["p1"]) and s2.fight["p1"] != "random", "random resolved")
        expect(TABLE.valid_fighter(s2.fight["p2"]) and s2.fight["p2"] != "random", "unknown = random, resolved")
        expect(s2.names == ("Player 1", "Player 2"), "invalid names -> fixed names")
        expect(first_setup(now=1).time == dm.TIME_MIN and first_setup(now=9e9).time == dm.TIME_MAX, "clock bounds")
        for n in (1, 5):
            expect(first_setup(win_rounds=n).rounds == n, f"rounds {n}")
        for n in (0, 6, True, "3"):
            with self.assertRaises(ValueError):
                first_setup(win_rounds=n)
        stages = {first_setup(rng=random.Random(i)).fight["stage"] for i in range(300)}
        expect(any(TABLE.stage(k).get("t5") for k in stages) and len(stages) > 25, "the full stage pool is drawn")
        keys = {dm.make_setup(SESSION, 1, TABLE, "jin", "lili", ("a1", "b2"), CAPS).key for _ in range(20)}
        expect(len(keys) == 20, "secrets gives a new key every time")

    def test_only_selectable_fighters_reach_the_fight(self):
        # a boss / unverified key (a hand-edited online.json, a modified host) is random on the host and refused
        # by the joiner, like the lobby server refuses it
        pickable = {x["key"] for x in TABLE.selectable()}
        outside = [x["key"] for x in TABLE.fighters if x["key"] not in pickable]
        expect(set(outside) >= {"jinpachi", "panda"}, "the table has fighters outside selectable()")
        for i, key in enumerate(outside):
            s = first_setup(host_char=key, join_char=key, rng=random.Random(i))
            expect(s.fight["p1"] in pickable and s.fight["p2"] in pickable, f"{key}: drawn at random")
            dm.check_start(wire(dm.start(s)), TABLE, CAPS)
            for side in ("p1", "p2"):
                msg = wire(dm.start(first_setup()))
                msg["fight"][side] = key
                with self.assertRaises(dm.DirectError) as cm:
                    dm.check_start(msg, TABLE, CAPS)
                expect(cm.exception.reason == "bad_setup", f"{key} as {side}: bad_setup")

    def test_match_ids(self):
        sess = dm.new_session()
        expect(dm.SESSION_RE.fullmatch(sess), "8 hex digits")
        expect(dm.match_id(sess, 3) == f"ip-{sess}-3" and dm.split_match(f"ip-{sess}-3") == (sess, 3), "ids")
        for bad in (("XYZ", 1), (sess, 0), (sess, 10000), (sess, True)):
            with self.assertRaises(ValueError):
                dm.match_id(*bad)
        expect(dm.fallback_name(0) == "Player 1" and dm.fallback_name(1) == "Player 2", "fixed names")


class AutoDelay(unittest.TestCase):
    def test_equals_the_servers_curve(self):
        for ms in range(0, 501):
            for value in (ms, float(ms), ms + 0.5):
                expect(dm.auto_input_delay(value) == server_lobby._challenge_auto_delay(value),
                       f"{value} ms: {dm.auto_input_delay(value)} vs {server_lobby._challenge_auto_delay(value)}")
        for value in (None, -1, float("nan"), float("inf"), True, "60"):
            expect(dm.auto_input_delay(value) == server_lobby._challenge_auto_delay(value), f"{value!r}")
        expect(dm.auto_input_delay(60) == 1 and dm.auto_input_delay(61) == 2 and dm.auto_input_delay(500) == 8,
               "thresholds are strict")


# ---------------------------------------------------------------------------- reports and the verdict

class CleanReport(unittest.TestCase):
    def test_table(self):
        rows = [
            # what MatchDriver._report passes                          -> wire form
            ((0, [2, 1], "game", 0, "00AB" * 4, 9000, None), (0, [2, 1], "game", 0, "00ab" * 4, 9000, None)),
            ((None, None, "quit", 0, None, None, "quit"), (None, None, "quit", 0, None, None, "quit")),
            ((None, [1, 2], "disconnect", 3, None, None, "peer_quit"),
             (None, [1, 2], "disconnect", 3, None, None, "peer_quit")),
            ((None, None, "disconnect", None, None, None, "peer_timeout"),
             (None, None, "disconnect", 0, None, None, "peer_timeout")),
            ((None, None, "crash", None, None, None, "exit 3"), (None, None, "crash", 0, None, None, "crash")),
            ((None, None, "crash", 0, None, None, "exit -1073741819"), (None, None, "crash", 0, None, None, "crash")),
            ((1, None, "game", 0, None, None, "no_result"), (1, None, "game", 0, None, None, "no_result")),
            ((None, None, "disconnect", 0, None, None, "no_peer"), (None, None, "disconnect", 0, None, None, "other")),
            ((None, None, "disconnect", 0, None, None, "x" * 500), (None, None, "disconnect", 0, None, None, "other")),
            ((0, None, "manual", None, None, None, None), (0, None, "game", 0, None, None, None)),
            ((0, [2, 1], "spectate", 0, None, None, None), (0, [2, 1], "disconnect", 0, None, None, None)),
            ((True, (2, 1), "game", True, "zz", -5, 7), (None, [2, 1], "game", 1, None, None, "other")),
            ((2, [2, 1, 0], "game", 10 ** 9, "a" * 65, 10 ** 9, None),
             (None, None, "game", dm.COUNT_MAX, None, None, None)),
            ((0, [10, 0], "game", 2.7, "ab", True, None), (0, None, "game", 2, "ab", None, None)),
            ((0, ["2", 1], "game", float("nan"), 5, 1.5, None), (0, None, "game", 0, None, None, None)),
            ((1, [0, 3], "game", -4, "ab", 0, None), (1, [0, 3], "game", 0, "ab", 0, None)),
        ]
        keys = ("winner", "score", "source", "desync", "hash", "frames", "reason")
        for args, want in rows:
            got = dm.clean_report(*args)
            expect(got == dict(zip(keys, want)), f"{args!r}: {got}")
            dm.check_result(wire(dm.result(MID, got)))   # every cleaned report is a valid wire result
        # the driver's keyword call shape (match_driver.py _report -> client.report_result)
        got = dm.clean_report(0, [2, 0], source="game", desync=0, hash="ff", frames=12)
        expect(got["hash"] == "ff" and got["frames"] == 12, "keyword form")


def _r(winner=0, score=(2, 1), source="game", desync=0, hash="ab"):  # noqa: A002
    return dm.clean_report(winner, list(score) if score else None, source, desync, hash, 100, None)


class Judge(unittest.TestCase):
    def test_table(self):
        rows = [
            # rule 1: a quit or crashed game, or a peer that left -> forfeit for the other slot
            (_r(source="quit", winner=None, score=None), _r(), None, ("forfeit", 1, None, "quit")),
            (_r(), _r(source="quit", winner=None, score=None), None, ("forfeit", 0, None, "quit")),
            (_r(), _r(source="crash", winner=None, score=None), None, ("forfeit", 0, None, "quit")),
            (_r(), None, 1, ("forfeit", 0, None, "quit")),
            (None, _r(winner=1), 0, ("forfeit", 1, None, "quit")),
            (_r(desync=5), _r(source="quit"), None, ("forfeit", 0, None, "quit")),       # rule 1 before rule 2
            (_r(source="quit"), _r(source="crash"), None, ("void", None, None, "both_left")),
            (_r(source="quit"), None, 1, ("void", None, None, "both_left")),
            # rule 2: desync count or different hashes -> void
            (_r(desync=1), _r(), None, ("void", None, None, "desync")),
            (_r(), _r(desync=300), None, ("void", None, None, "desync")),
            (_r(hash="aa"), _r(hash="bb"), None, ("void", None, None, "desync")),
            (_r(hash="aa"), _r(hash=None), None, ("confirmed", 0, [2, 1], None)),       # one hash: nothing to compare
            (_r(source="disconnect", desync=2), _r(), None, ("void", None, None, "desync")),  # rule 2 before 3
            (_r(desync=4), None, None, ("void", None, None, "desync")),
            # rule 3: a disconnect -> void, connection
            (_r(source="disconnect", winner=None), _r(), None, ("void", None, None, "connection")),
            (_r(), _r(source="disconnect", winner=None, score=None), None, ("void", None, None, "connection")),
            (None, _r(source="disconnect"), None, ("void", None, None, "connection")),
            # rule 4: both from the game
            (_r(), _r(), None, ("confirmed", 0, [2, 1], None)),
            (_r(winner=None, score=(2, 2)), _r(winner=None, score=(2, 2)), None, ("confirmed", None, [2, 2], None)),
            (_r(winner=1), _r(winner=0), None, ("void", None, None, "disputed")),
            (_r(score=(2, 0)), _r(score=(2, 1)), None, ("void", None, None, "disputed")),
            (_r(score=None), _r(), None, ("void", None, None, "disputed")),
            # rule 5: one report only
            (_r(winner=1, score=(0, 2)), None, None, ("onesided", 1, [0, 2], "no_report")),
            (None, _r(), None, ("onesided", 0, [2, 1], "no_report")),
            (None, None, None, ("void", None, None, "no_report")),
        ]
        for host, join, left, want in rows:
            got = dm.judge(host, join, left)
            status, winner, score, reason = want
            expect(got == {"status": status, "winner": winner, "score": score, "reason": reason,
                           "again": status == "confirmed"}, f"{host} / {join} / left {left}: {got}")
            msg = wire(dm.verdict(MID, got, dm.REMATCH_WINDOW, True))
            back = dm.check_verdict(msg, MID, CAPS)
            expect(back["status"] == status and back["again"] == (status == "confirmed"), "verdict on the wire")

    def test_judge_does_not_change_the_reports(self):
        a, b = _r(), _r()
        before = copy.deepcopy((a, b))
        v = dm.judge(a, b)
        v["score"].append(9)
        expect((a, b) == before, "the reports stay as they were")


if __name__ == "__main__":
    unittest.main()
