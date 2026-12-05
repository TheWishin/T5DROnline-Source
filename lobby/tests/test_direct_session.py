"""Play by IP: DirectClient (direct_session.py), the client a MatchDriver sees in a session without the lobby server.

Two fake links joined by queues stand for the TCP setup link (every message goes through direct_match.encode /
decode, as on the wire); the session's clock is a fake one, so the 30 s / 45 s / play-again windows are moved by
the tests, not waited for. The driver tests use a real MatchDriver with fake games (the style of
test_driver_persistent.py): process mode for every branch of MatchDriver._check, persistent mode for play again
inside the running game."""
import collections
import copy
import dataclasses
import json
import os
import queue
import random
import shutil
import tempfile
import threading
import time
import types
import unittest

import util  # noqa: F401  (sets sys.path, T5_PORTMAP=0)
from t5lobby import direct_match as dm
from t5lobby import direct_session as ds
from t5lobby import match_driver
from t5lobby.direct_match import DirectError
from t5lobby.direct_session import HOLD_MARGIN as HOLD
from t5lobby.direct_session import DirectClient
from t5lobby.handover import MatchTicket
from t5lobby.match_driver import MatchDriver

UdpPath = collections.namedtuple("UdpPath", "local_port peer rtt_ms jitter_ms")
_END = object()
IP = "127.0.0.1"
HOST_UDP, HOST_EXT, JOINER_UDP = 7811, 8811, 50002
ALL_CAPS = ("pick", "skip_intro", "ingame_ui")


class Clock:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


class FakeLink:
    """direct_link.Link's members (DESIGN_P1 3.1) over a queue; the other side's FakeLink is `other`."""

    def __init__(self, role, peer_name, peer_char, peer_caps, build="0123456789abcdef"):
        self.role = role
        self.peer_name = peer_name
        self.peer_char = peer_char
        self.peer_caps = frozenset(peer_caps)
        self.peer_ip = IP
        self.build = build
        self.rtt_ms = 12.0
        self.closed = False
        self.end_reason = None
        self.other = None
        self.inbox = queue.Queue()
        self.sent = []
        self.udp_calls = []
        self.udp_fail = None            # a DirectError reason for open_udp
        self.peer_gone = False          # the other side closed: what we send vanishes, recv ends after the rest
        self.lock = threading.Lock()

    def send(self, msg):
        line = dm.encode(msg)                    # (a message the real link could not send fails the test)
        with self.lock:
            if self.closed:
                raise DirectError("lost")
            wire = dm.decode(line)
            self.sent.append(wire)
            other = None if self.peer_gone else self.other
        if other is not None:
            other._arrive(wire)

    def _arrive(self, msg):
        with self.lock:
            if not self.closed:
                self.inbox.put(msg)

    def recv(self, timeout):
        try:
            item = self.inbox.get(timeout=timeout)
        except queue.Empty:
            return None
        if item is _END:
            self.inbox.put(_END)
            self.closed = True
            raise DirectError(self.end_reason or "lost")
        return item

    def _lose(self, reason="lost"):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            self.end_reason = self.end_reason or reason
            self.inbox.put(_END)

    def close(self):
        self._lose()
        other = self.other
        if other is not None:
            with other.lock:
                other.peer_gone = True
                other.inbox.put(_END)            # (the other side reads EOF after what was sent before)

    def cut(self):
        """The connection breaks: both sides see "lost", nothing more arrives."""
        self._lose()
        if self.other is not None:
            self.other._lose()

    def open_udp(self, tag, local_port, targets=(), timeout=None, inbound=None):
        self.udp_calls.append((bytes(tag), local_port, list(targets), timeout, inbound))
        if self.udp_fail:
            raise DirectError(self.udp_fail)
        if self.role == "host":
            return UdpPath(local_port, (IP, JOINER_UDP), 40.0, 2.0)
        return UdpPath(JOINER_UDP, (IP, targets[0][1]), 41.0, 2.5)

    # tests: what the other side sent, read on this side
    def take(self, kind, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            msg = self.recv(0.05)
            if msg is not None and msg.get("t") == kind:
                return msg
        raise AssertionError(f"no {kind}")


def link_pair(host_name="Kai", join_name="Mira", host_caps=(), join_caps=(), join_char="lili"):
    h = FakeLink("host", join_name, join_char, join_caps)
    j = FakeLink("join", host_name, "random", host_caps)
    h.other, j.other = j, h
    return h, j


class Side:
    """One client, its events, and (when given) a real MatchDriver fed with them like the controller does."""

    def __init__(self, client, driver=None):
        self.c = client
        self.driver = driver
        self.events = []
        self.notes = []
        self.dnotes = []
        self.ack = None

    def pump(self):
        while True:
            try:
                ev = self.c.events.get_nowait()
            except queue.Empty:
                break
            if ev.get("t") == "direct":
                self.notes.append(ev)
                continue
            self.events.append(ev)
            if self.driver is not None:
                self.driver.on_event(ev)
        if self.driver is not None:
            if self.ack is not None:
                self.ack()
            self.dnotes.extend(self.driver.poll())

    def of(self, kind, **match):
        return [e for e in self.events if e.get("t") == kind and all(e.get(k) == v for k, v in match.items())]

    def kinds(self):
        return [e["t"] for e in self.events]

    def statuses(self):
        return [n["key"] for n in self.notes if n["note"] == "status"]

    def ended(self):
        return [n for n in self.notes if n["note"] == "ended"]


class Base(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.sides = []

    def tearDown(self):
        for s in self.sides:
            s.c.close()
            self.assertTrue(s.c.join(3.0), "the session worker did not end")
            s.pump()
            self.assertFalse(s.of("disconnected"), "a DirectClient never emits disconnected")
            self.assertLessEqual(len(s.ended()), 1)

    def client(self, link, name, char, caps, **kw):
        c = DirectClient(link, table=None, name=name, char=char, caps=caps, **kw)
        c.clock = self.clock
        c.tick = 0.005
        c.rng = random.Random(len(self.sides) + 7)
        return c

    def pair(self, host_caps=(), join_caps=(), start=True, host_char="jin", join_char="lili", drivers=(None, None)):
        hl, jl = link_pair(host_caps=host_caps, join_caps=join_caps, join_char=join_char)
        h = Side(self.client(hl, "Kai", host_char, host_caps, udp_port=HOST_UDP, udp_ext=HOST_EXT), drivers[0])
        j = Side(self.client(jl, "Mira", join_char, join_caps), drivers[1])
        self.sides += [h, j]
        self.hl, self.jl = hl, jl
        if start:
            h.c.start()
            j.c.start()
        return h, j

    def wait(self, cond, timeout=5.0, what="condition"):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for s in self.sides:
                s.pump()
            if cond():
                for s in self.sides:
                    s.pump()                         # (what came with the condition: an event before an end)
                return
            time.sleep(0.005)
        for s in self.sides:
            s.pump()
        if not cond():
            raise AssertionError(f"timed out waiting for {what}: " + "; ".join(
                f"{s.c.role} phase={s.c.phase} end={s.c.end_reason} events={s.kinds()}" for s in self.sides))

    def started(self, **kw):
        h, j = self.pair(**kw)
        self.wait(lambda: h.of("match_start") and j.of("match_start"), what="match_start on both")
        return h, j

    def both_results(self, h, j, n=1):
        self.wait(lambda: len(h.of("match_result")) >= n and len(j.of("match_result")) >= n, what="match_result")
        return h.of("match_result")[n - 1], j.of("match_result")[n - 1]

    def until_ended(self, *sides):
        self.wait(lambda: all(s.c.ended for s in sides), what="the end")

    def mid(self, side, n=-1):
        return side.of("match_start")[n]["match"]

    def report(self, side, winner=0, score=(2, 1), source="game", **kw):
        side.c.report_result(winner, list(score) if score is not None else None, self.mid(side), source=source,
                             **kw)

    def confirmed(self, **kw):
        h, j = self.started(**kw)
        self.report(h, hash="abcd", frames=1000)
        self.report(j, hash="ABCD", frames=1000)
        rh, rj = self.both_results(h, j)
        self.assertEqual((rh["status"], rj["status"]), ("confirmed", "confirmed"))
        self.wait(lambda: h.c.phase == "again" and j.c.phase == "again", what="the again phase")
        return h, j


# ---------------------------------------------------------------------------------------------------- opening
class OpeningTest(Base):
    def test_the_two_tickets_differ_only_in_role_slot_port_and_peer(self):
        h, j = self.started()
        found_h, found_j = h.of("match_found")[0], j.of("match_found")[0]
        self.assertEqual(h.kinds()[:2], ["match_found", "match_start"])
        self.assertEqual(j.kinds()[:2], ["match_found", "match_start"])
        self.assertNotIn("keep", found_h)
        self.assertEqual(found_h["match"], found_j["match"])
        eh, ej = h.of("match_start")[0], j.of("match_start")[0]
        th, tj = eh["ticket"], ej["ticket"]
        self.assertIsInstance(th, MatchTicket)
        self.assertIsInstance(tj, MatchTicket)
        dh, dj = dataclasses.asdict(th), dataclasses.asdict(tj)
        differ = {k for k in dh if dh[k] != dj[k]}
        # opponent names the other player on each PC (the HUD gets both names from `players`, equal on both)
        self.assertEqual(differ, {"role", "slot", "local_port", "peer", "opponent"})
        self.assertEqual((th.role, th.slot, tj.role, tj.slot), ("host", 0, "join", 1))
        self.assertEqual((th.opponent["name"], tj.opponent["name"]), ("Mira", "Kai"))
        # the host's game gets the joiner's address as the host's socket saw it; the joiner's the typed address
        # and the port that answered
        self.assertEqual((th.local_port, th.peer), (HOST_UDP, (IP, JOINER_UDP)))
        self.assertEqual((tj.local_port, tj.peer), (JOINER_UDP, (IP, HOST_UDP)))
        self.assertEqual(th.input_delay, dm.auto_input_delay(40.0))
        self.assertEqual(th.delay, min(dm.DELAY_MAX, dm.proto.suggest_delay(40.0, 2.0)))
        self.assertEqual(th.rounds, dm.DEFAULT_ROUNDS)
        self.assertEqual((th.path, th.ranked, th.unlocks, th.casual), ("direct", False, "open", True))
        self.assertRegex(th.key, r"^[0-9a-f]{32}$")
        self.assertRegex(th.match_id, r"^ip-[0-9a-f]{8}-1$")
        envh, envj = th.game_env(), tj.game_env()
        self.assertEqual({k for k in envh if envh[k] != envj.get(k)}, {"T5_NET_MODE", "T5_NET_PORT", "T5_NET_PEER"})
        self.assertEqual(envh["T5_RB_NET_DELAY"], str(th.input_delay))
        # the events: every field the same on both PCs but the side's own
        side_keys = {"role", "slot", "peer", "opponent", "ticket"}
        self.assertEqual({k: v for k, v in eh.items() if k not in side_keys},
                         {k: v for k, v in ej.items() if k not in side_keys})
        self.assertEqual(eh["players"], [{"name": "Kai", "tier": None}, {"name": "Mira", "tier": None}])
        self.assertEqual(eh["fight"]["p1"], "jin")
        self.assertEqual(eh["fight"]["p2"], "lili")
        self.assertEqual(eh["fight"]["rounds"], th.rounds)
        self.assertNotIn("pick", eh["fight"])
        self.assertEqual((eh["continue"], eh["casual"], eh["start_time"] >= dm.TIME_MIN), (False, True, True))
        # the UDP opening: one tag, the joiner punches both host ports
        tag_h, port_h, targets_h = self.hl.udp_calls[0][:3]
        tag_j, port_j, targets_j = self.jl.udp_calls[0][:3]
        self.assertEqual((tag_h, port_h, targets_h), (tag_j, HOST_UDP, []))
        self.assertEqual((port_j, targets_j), (0, [(IP, HOST_UDP), (IP, HOST_EXT)]))
        # client.match like LobbyClient: set at match_found, playing at match_start
        for s in (h, j):
            self.assertEqual((s.c.match["match"], s.c.match["state"]), (th.match_id, "playing"))
            self.assertEqual(s.c.phase, "playing")
            self.assertIn("playing", s.statuses())
            self.assertEqual(s.c.welcome, {"caps": ["boss_chars"]})
            self.assertEqual((s.c.spectate, s.c.live_dir, s.c.watch_dir), (False, None, None))
        self.assertEqual((h.c.info["rtt_ms"], j.c.info["rtt_ms"]), (40.0, 40.0))

    def test_both_caps_give_pick_and_intro_skip(self):
        h, j = self.started(host_caps=ALL_CAPS, join_caps=ALL_CAPS)
        for s in (h, j):
            fight = s.of("match_start")[0]["fight"]
            self.assertEqual((fight["pick"], fight["auto_skip_intro"]), (30, True))
        h2, j2 = self.started(host_caps=ALL_CAPS, join_caps=("ingame_ui",))
        self.assertNotIn("pick", h2.of("match_start")[0]["fight"])
        self.assertNotIn("auto_skip_intro", j2.of("match_start")[0]["fight"])

    def test_random_fighters_are_drawn_by_the_host(self):
        h, j = self.started(host_char="random", join_char="random")
        fh, fj = h.of("match_start")[0]["fight"], j.of("match_start")[0]["fight"]
        self.assertEqual(fh, fj)
        self.assertNotEqual(fh["p1"], "random")
        self.assertNotEqual(fh["p2"], "random")

    def test_the_joiners_punch_fails(self):
        h, j = self.pair(start=False)
        self.jl.udp_fail = "udp"
        h.c.start()
        j.c.start()
        self.until_ended(h, j)
        self.assertEqual((h.c.end_reason, h.c.end_params), ("udp_host", {"port": HOST_UDP}))
        self.assertEqual((j.c.end_reason, j.c.end_params), ("udp", {"port": HOST_UDP}))
        self.assertIn({"t": "udp", "ok": False}, self.jl.sent)
        self.assertIn({"t": "refuse", "reason": "udp"}, self.hl.sent)
        self.assertFalse(h.of("match_found") or j.of("match_found"))

    def test_the_hosts_punch_fails_or_its_port_is_taken(self):
        for fail, reason in (("udp", "udp_host"), ("port_udp_busy", "port_udp_busy")):
            h, j = self.pair(start=False)
            self.hl.udp_fail = fail
            h.c.start()
            j.c.start()
            self.until_ended(h, j)
            self.assertEqual((h.c.end_reason, h.c.end_params["port"]), (reason, HOST_UDP))
            self.assertEqual(j.c.end_reason, "udp")
            self.assertEqual(self.hl.sent[-1], {"t": "refuse", "reason": "udp"})

    def test_nobody_answers_the_opening(self):
        h, j = self.pair(start=False)
        h.c.start()                                          # (the joiner's worker never runs)
        self.wait(lambda: self.hl.udp_calls, what="the host's punch")
        time.sleep(0.05)
        # a valid hello that never says `udp` holds the host only as long as an opening may take (DESIGN_P1 6:
        # "6 s, refuse udp, hosting goes on"), not START_SECONDS
        self.clock.advance(dm.OPEN_SECONDS + ds.UDP_ANSWER_GRACE + 0.5)
        self.until_ended(h)
        self.assertEqual((h.c.end_reason, h.c.end_params), ("udp_host", {"port": HOST_UDP}))
        self.assertEqual(self.hl.sent[-1], {"t": "refuse", "reason": "udp"})
        self.sides.remove(j)

    def test_a_queued_udp_ok_is_read_after_a_slow_own_opening(self):
        # the host's own opening may take up to ~10.6 s (punch + measure + grace), past udp_deadline: the
        # joiner's `udp ok` already in the queue must still be read, not refused
        h, j = self.pair(start=False)
        orig = self.hl.open_udp

        def slow(*a, **kw):
            path = orig(*a, **kw)
            self.hl._arrive({"t": "udp", "ok": True})
            self.clock.advance(dm.OPEN_SECONDS + ds.UDP_ANSWER_GRACE + 1.0)
            return path
        self.hl.open_udp = slow
        h.c.start()                                          # (the joiner's side is played by hand)
        start = self.jl.take("start")
        self.jl.send({"t": "ready", "match": start["match"]})
        self.wait(lambda: h.of("match_start"), what="match_start on the host")
        self.assertIsNone(h.c.end_reason)
        self.assertNotIn({"t": "refuse", "reason": "udp"}, self.hl.sent)
        self.sides.remove(j)

    def test_a_close_during_the_opening_cancels_it(self):
        # Stop hosting during the UDP opening: the opening is cancelled (the real link frees the game port at
        # once) and the session ends as the player's own leave
        for role in ("host", "join"):
            with self.subTest(role=role):
                h, j = self.pair(start=False)
                me = h if role == "host" else j
                link = self.hl if role == "host" else self.jl
                entered, release = threading.Event(), threading.Event()
                cancelled = []

                def blocking(*a, **kw):
                    entered.set()
                    release.wait(5)
                    raise DirectError("lost")

                def cancel_udp():
                    cancelled.append(True)
                    release.set()
                link.open_udp = blocking
                link.cancel_udp = cancel_udp
                h.c.start()
                j.c.start()
                self.assertTrue(entered.wait(3))
                me.c.close()
                self.wait(lambda: me.c.ended, what="the end")
                self.assertTrue(cancelled)
                self.assertEqual(me.c.end_reason, "left_me")

    def test_the_joiner_waits_for_open_and_start(self):
        for stop_after in ("open", "udp"):
            hl, jl = link_pair()
            j = Side(self.client(jl, "Mira", "lili", ()))
            self.sides.append(j)
            j.c.start()
            if stop_after == "udp":
                hl.send(dm.open_msg(b"12345678", HOST_UDP))
                hl.take("udp")
            time.sleep(0.05)
            self.clock.advance(dm.START_SECONDS + 1)
            self.until_ended(j)
            self.assertEqual(j.c.end_reason, "lost")


# ---------------------------------------------------------------------------------------------------- bad starts
def _valid_start(table=None, caps=()):
    setup = dm.make_setup("3fa9c1d2", 1, table, "jin", "lili", ("Kai", "Mira"), caps, rtt_ms=41.5, jitter_ms=2.0,
                          rng=random.Random(1))
    return dm.start(setup)


def _bad_starts():
    """(name, mutate(msg)) -- one field out of its rule each (PLAYBYIP_PROTOCOL.md section 4)."""
    def setf(key, value):
        return lambda m: m.__setitem__(key, value)

    def fight(key, value):
        return lambda m: m["fight"].__setitem__(key, value)

    def drop(key):
        return lambda m: m.pop(key)
    return [
        ("match form", setf("match", "ip-3fa9c1d2-x")), ("match upper", setf("match", "ip-3FA9C1D2-1")),
        ("match zero", setf("match", "ip-3fa9c1d2-0")), ("match type", setf("match", 7)),
        ("match path", setf("match", "..\\..\\evil")), ("continue first", setf("continue", True)),
        ("continue type", setf("continue", "no")), ("key short", setf("key", "ab" * 15)),
        ("key upper", setf("key", "AB" * 16)), ("key missing", drop("key")), ("seed big", setf("seed", 2 ** 32)),
        ("seed negative", setf("seed", -1)), ("seed bool", setf("seed", True)), ("delay big", setf("delay", 11)),
        ("delay float", setf("delay", 2.5)), ("input_delay big", setf("input_delay", 9)),
        ("input_delay above delay", lambda m: m.update(delay=1, input_delay=2)),
        ("input_delay missing", drop("input_delay")), ("rounds 0", setf("rounds", 0)), ("rounds 6", setf("rounds", 6)),
        ("time old", setf("time", 1_000_000)), ("time late", setf("time", 5_000_000_000)),
        ("rtt negative", setf("rtt", -1)), ("rtt bool", setf("rtt", True)), ("rtt text", setf("rtt", "41")),
        ("rtt big", setf("rtt", 5001)), ("jitter missing", drop("jitter")),
        ("p1 random", fight("p1", "random")), ("p1 unknown", fight("p1", "goku")), ("p2 type", fight("p2", 3)),
        ("p2 case", fight("p2", "LILI")), ("stage unknown", fight("stage", "s99")), ("stage random", fight("stage", "random")),
        ("pick 15", fight("pick", 15)), ("pick without cap", fight("pick", 30)),
        ("skip without cap", fight("skip_intro", True)), ("skip type", fight("skip_intro", "yes")),
        ("fight type", setf("fight", ["jin"])), ("names one", setf("names", ["Kai"])),
        ("names bad", setf("names", ["Kai", "<script>"])), ("names type", setf("names", "Kai,Mira")),
        ("names long", setf("names", ["Kai", "M" * 33])),
    ]


class BadStartTest(Base):
    def test_every_bad_start_field_is_bad_setup(self):
        cases = _bad_starts()
        self.assertGreater(len(cases), 40)
        for name, mutate in cases:
            with self.subTest(name):
                hl, jl = link_pair()
                j = Side(self.client(jl, "Mira", "lili", ()))
                self.sides.append(j)
                j.c.start()
                hl.send(dm.open_msg(b"abcdefgh", HOST_UDP))
                self.assertEqual(hl.take("udp")["ok"], True)
                msg = copy.deepcopy(_valid_start())
                mutate(msg)
                hl.send(msg)
                self.assertEqual(hl.take("leave"), {"t": "leave", "reason": "bad_setup"})
                self.until_ended(j)
                self.assertEqual(j.c.end_reason, "bad_setup")
                self.assertFalse(j.of("match_found") or j.of("match_start"))

    def test_the_valid_start_and_its_capped_variants_are_taken(self):
        for caps, fight in (((), {}), (("pick", "skip_intro"), {"pick": 30, "skip_intro": True})):
            hl, jl = link_pair()
            j = Side(self.client(jl, "Mira", "lili", caps))
            self.sides.append(j)
            j.c.start()
            hl.send(dm.open_msg(b"abcdefgh", HOST_UDP))
            hl.take("udp")
            msg = _valid_start(caps=caps)
            msg["fight"].update(fight)
            hl.send(msg)
            self.assertEqual(hl.take("ready"), {"t": "ready", "match": "ip-3fa9c1d2-1"})
            self.wait(lambda: j.of("match_start"), what="match_start")
            self.assertEqual(j.of("match_start")[0]["ticket"].key, msg["key"])

    def test_the_host_hears_bad_setup(self):
        h, j = self.pair(start=False)
        orig = dm.check_start

        def refuse(*a, **kw):
            raise DirectError("bad_setup")
        dm.check_start = refuse
        try:
            h.c.start()
            j.c.start()
            self.until_ended(h, j)
        finally:
            dm.check_start = orig
        self.assertEqual((h.c.end_reason, j.c.end_reason), ("bad_setup", "bad_setup"))
        self.assertFalse(h.of("match_start"))


# ---------------------------------------------------------------------------------------------------- the verdict
class VerdictTest(Base):
    def test_reports_25_s_apart_give_one_verdict_on_both_sides(self):
        for first in ("host", "join"):
            with self.subTest(first=first):
                h, j = self.started()
                a, b = (h, j) if first == "host" else (j, h)
                self.report(a, hash="ab", frames=900)
                self.wait(lambda: a.c.phase == "result_wait", what="result_wait")
                time.sleep(0.05)
                self.clock.advance(25)
                time.sleep(0.05)
                self.assertFalse(h.of("match_result"))      # (the host still waits: 25 s < 30 s)
                self.report(b, hash="AB", frames=900)
                rh, rj = self.both_results(h, j)
                for r in (rh, rj):
                    self.assertEqual((r["status"], r["winner"], r["score"]), ("confirmed", 0, [2, 1]))
                    self.assertEqual(r["rematch_window"], dm.REMATCH_WINDOW)
                self.assertEqual([m["t"] for m in self.hl.sent].count("verdict"), 1)
                self.assertEqual(h.statuses()[-1], "result_won")
                self.assertEqual(j.statuses()[-1], "result_lost")
                self.assertEqual((h.c.info["outcome"], j.c.info["score"]), ("confirmed", [2, 1]))
                self.assertIsNone(h.c.match)
                self.assertIsNone(j.c.match)

    def test_the_second_report_after_30_s_is_too_late(self):
        h, j = self.started()
        self.report(h)
        self.wait(lambda: h.c.phase == "result_wait")
        self.clock.advance(dm.RESULT_WAIT + 0.5)
        rh, rj = self.both_results(h, j)
        self.assertEqual((rh["status"], rh["reason"], rj["status"]), ("onesided", "no_report", "onesided"))
        self.assertEqual((rh["rematch_window"], rj["rematch_window"], "rematch_ui" in rj), (0, 0, False))
        self.assertEqual([m for m in self.hl.sent if m["t"] == "verdict"][0]["again"], False)
        self.report(j)                                       # (judged: the joiner sends nothing for it)
        self.until_ended(h, j)
        self.assertNotIn("result", [m["t"] for m in self.jl.sent])
        self.assertNotIn("again", [m["t"] for m in self.hl.sent])
        self.assertEqual((h.c.end_reason, j.c.end_reason), ("restart", "restart"))

    def test_void_forfeit_and_onesided_never_offer_play_again(self):
        game = dict(winner=0, score=(2, 1))
        cases = [
            ("desync", dict(game, desync=4), dict(game), "void", "desync"),
            ("hashes", dict(game, hash="aa"), dict(game, hash="bb"), "void", "desync"),
            ("connection", dict(game), dict(winner=None, score=None, source="disconnect", reason="peer_timeout"),
             "void", "connection"),
            ("disputed", dict(game), dict(winner=1, score=(1, 2)), "void", "disputed"),
            ("crash", dict(game), dict(winner=None, score=None, source="crash", reason="exit 3"), "forfeit", "quit"),
        ]
        for name, rh_kw, rj_kw, status, reason in cases:
            with self.subTest(name):
                h, j = self.started(host_caps=ALL_CAPS, join_caps=ALL_CAPS)
                self.report(h, **rh_kw)
                self.report(j, **rj_kw)
                rh, rj = self.both_results(h, j)
                for r in (rh, rj):
                    self.assertEqual((r["status"], r["reason"], r["rematch_window"]), (status, reason, 0))
                    self.assertNotIn("rematch_ui", r)
                verdict = [m for m in self.hl.sent if m["t"] == "verdict"][-1]
                self.assertEqual((verdict["again"], verdict["window"], verdict["ui"]), (False, 0, False))
                self.until_ended(h, j)
                self.assertNotIn("again", [m["t"] for m in self.hl.sent])
                self.assertEqual((h.c.end_reason, j.c.end_reason), ("restart", "restart"))
                self.assertFalse(h.of("rematch") or j.of("rematch"))

    def test_a_crash_is_a_forfeit_for_the_other_side(self):
        h, j = self.started()
        self.report(j, winner=None, score=None, source="crash", reason="exit 1")
        rh, rj = self.both_results(h, j)
        self.assertEqual((rh["status"], rh["winner"], rh["blame"]), ("forfeit", 0, "opponent"))
        self.assertEqual((rj["status"], rj["winner"], rj["blame"]), ("forfeit", 0, "you"))
        self.assertEqual((h.statuses()[-1], j.statuses()[-1]), ("result_quit_them", "result_quit_me"))
        sent = [m for m in self.jl.sent if m["t"] == "result"][0]
        self.assertEqual((sent["source"], sent["reason"]), ("crash", "crash"))

    def test_a_closed_game_sends_quit_then_leave_closed(self):
        for quitter in ("join", "host"):
            with self.subTest(quitter=quitter):
                h, j = self.started()
                q, o = (j, h) if quitter == "join" else (h, j)
                q.c.leave_match(self.mid(q))                 # (MatchDriver.answer("quit") / no game any more)
                self.both_results(h, j)
                rq, ro = q.of("match_result")[0], o.of("match_result")[0]
                self.assertEqual((rq["status"], rq["winner"]), ("forfeit", o.c.slot))
                self.assertEqual((ro["status"], ro["winner"]), ("forfeit", o.c.slot))
                self.until_ended(h, j)
                self.assertEqual((q.c.end_reason, o.c.end_reason), ("left_me", "closed"))
                qlink = self.jl if quitter == "join" else self.hl
                kinds = [m["t"] for m in qlink.sent]
                self.assertEqual(kinds[-1], "leave")
                self.assertEqual(qlink.sent[-1]["reason"], "closed")
                self.assertIn("result" if quitter == "join" else "verdict", kinds)

    def test_a_link_gone_before_the_verdict_after_a_quit_is_closed(self):
        # the joiner closed its game: result quit, leave closed, FIN. When the host's reader saw the FIN before the
        # worker judged, the verdict cannot go out; that is still "closed the game", not "connection lost"
        h, j = self.started()
        rep = dm.result(self.mid(h), dm.clean_report(None, None, source="quit", reason="quit"))
        with self.hl.lock:
            self.hl.inbox.put(rep)
            self.hl.closed = True
            self.hl.end_reason = "lost"
            self.hl.inbox.put(_END)
        self.until_ended(h)
        self.assertEqual(h.c.end_reason, "closed")
        self.assertEqual(h.of("match_result")[0]["status"], "forfeit")

    def test_late_and_repeated_results_are_ignored(self):
        h, j = self.started()
        mid = self.mid(h)
        rep = dm.result(mid, dm.clean_report(0, [2, 1]))
        self.jl.send(dict(rep, match=mid.rsplit("-", 1)[0] + "-7"))        # (another match of this link)
        self.jl.send(dm.rematch(mid, True, True))                           # (a vote before the verdict: kept)
        self.report(j)
        self.wait(lambda: [m for m in self.jl.sent if m["t"] == "result" and m["match"] == mid])
        self.jl.send(dict(rep, winner=1, score=[0, 2]))                     # (a second result: ignored)
        self.wait(lambda: self.hl.inbox.empty())
        time.sleep(0.05)                                                     # (the host has read it)
        self.report(h)
        rh, rj = self.both_results(h, j)
        self.assertEqual((rh["status"], rh["winner"]), ("confirmed", 0))
        self.jl.send(rep)                                                   # (a result after the verdict)
        self.wait(lambda: h.of("rematch", state="offered"), what="the early vote")
        self.assertEqual(h.of("rematch", state="offered")[0]["from"], {"name": "Mira"})
        time.sleep(0.05)
        self.assertEqual(h.c.phase, "again")
        self.assertIsNone(h.c.end_reason)

    def test_the_joiner_takes_no_verdict_for_another_match(self):
        h, j = self.started()
        hl2 = self.hl
        self.report(j)
        hl2.send({"t": "verdict", "match": self.mid(j)[:-1] + "9", "status": "confirmed", "winner": 0,
                  "score": [2, 0], "reason": None, "again": True, "window": 20, "ui": False})
        self.wait(lambda: j.c.ended)
        self.assertEqual(j.c.end_reason, "protocol")          # (a protocol error: link closed, local result)
        self.assertEqual(j.of("match_result")[0]["status"], "onesided")
        self.assertEqual(self.jl.sent[-1], {"t": "leave", "reason": "error"})

    def test_the_joiner_waits_45_s_for_the_verdict(self):
        h, j = self.started()
        h.c.result_wait = 1e9                                  # (this host never judges)
        self.report(j)
        self.wait(lambda: j.c.phase == "result_wait")
        self.clock.advance(dm.VERDICT_WAIT - 1)
        time.sleep(0.05)
        self.assertFalse(j.of("match_result"))
        self.clock.advance(2)
        self.until_ended(j)
        rj = j.of("match_result")[0]
        self.assertEqual((rj["status"], rj["rematch_window"], j.c.end_reason), ("onesided", 0, "lost"))

    def test_the_in_game_question_when_both_have_it(self):
        h, j = self.confirmed(host_caps=ALL_CAPS, join_caps=ALL_CAPS)
        for r in (h.of("match_result")[0], j.of("match_result")[0]):
            self.assertEqual(r["rematch_window"], dm.REMATCH_WINDOW_UI)
            ui = r["rematch_ui"]
            self.assertEqual(ui, {"v": 1, "kind": "rematch", "policy": "both_confirm",
                                  "timeout": float(dm.REMATCH_WINDOW_UI - HOLD), "auto_after": 5.0,
                                  "room_mode": "casual",
                                  "actions": ["accept", "decline"]})
            # the shape MatchDriver.offer_ingame_ui takes
            self.assertIsNotNone(match_driver._ui_seconds(ui["timeout"]))
        h2, j2 = self.confirmed(host_caps=ALL_CAPS, join_caps=("pick",))
        r = j2.of("match_result")[0]
        self.assertEqual((r["rematch_window"], "rematch_ui" in r), (dm.REMATCH_WINDOW, False))


# ---------------------------------------------------------------------------------------------------- play again
class AgainTest(Base):
    def vote(self, side, accept=True, keep=True):
        side.c.rematch(side.of("match_result")[-1]["match"], accept, keep)

    def test_both_yes_continues_in_the_running_games(self):
        h, j = self.confirmed()
        first = h.of("match_start")[0]
        self.vote(j)
        self.wait(lambda: h.of("rematch", state="offered"))
        self.assertIn("again_offer", h.statuses())
        self.vote(h)
        self.wait(lambda: len(h.of("match_start")) == 2 and len(j.of("match_start")) == 2, what="the continue")
        for s in (h, j):
            self.assertEqual(s.kinds()[-3:], ["rematch", "match_found", "match_start"])
            found, start = s.of("match_found")[-1], s.of("match_start")[-1]
            self.assertEqual(found["keep"], True)
            self.assertEqual((start["continue"], start["ticket"]), (True, None))
            self.assertEqual(s.of("rematch", state="accepted")[0]["match"], first["match"])
            self.assertEqual(s.c.match["state"], "playing")
            self.assertEqual(s.c.phase, "playing")
        sh, sj = h.of("match_start")[-1], j.of("match_start")[-1]
        self.assertRegex(sh["match"], r"^ip-[0-9a-f]{8}-2$")
        self.assertEqual(sh["match"][:-1], first["match"][:-1])
        side_keys = {"role", "slot", "peer", "opponent", "ticket"}
        self.assertEqual({k: v for k, v in sh.items() if k not in side_keys},
                         {k: v for k, v in sj.items() if k not in side_keys})
        for key in ("key", "seed", "delay", "input_delay", "rounds", "rtt_ms", "jitter_ms", "build", "peer"):
            self.assertEqual(sh[key], first[key], key)
        self.assertEqual(sh["rematch_of"], first["match"])
        self.assertEqual([m for m in self.hl.sent if m["t"] == "again"], [
            {"t": "again", "match": first["match"], "state": "accepted"}])
        self.assertEqual(self.hl.sent[-1]["t"], "start")
        self.assertEqual(self.hl.sent[-1]["continue"], True)
        self.assertEqual(self.jl.sent[-1], {"t": "ready", "match": sh["match"]})
        # the second match is judged like the first
        self.report(h, winner=1, score=(0, 2))
        self.report(j, winner=1, score=(0, 2))
        rh, rj = self.both_results(h, j, 2)
        self.assertEqual((rh["match"], rh["status"], rj["winner"]), (sh["match"], "confirmed", 1))

    def test_the_host_votes_first(self):
        h, j = self.confirmed()
        self.vote(h)
        self.wait(lambda: j.of("rematch", state="offered"))
        offer = j.of("rematch", state="offered")[0]
        # (the time the host really keeps the vote open: it closes HOLD early)
        self.assertEqual((offer["from"], offer["timeout"]), ({"name": "Kai"}, dm.REMATCH_WINDOW - HOLD))
        self.assertIn("again_wait", h.statuses())
        self.assertIn("again_offer", j.statuses())
        self.vote(j)
        self.wait(lambda: len(j.of("match_start")) == 2 and len(h.of("match_start")) == 2)

    def test_decline(self):
        for who in ("host", "join"):
            for first_yes in (False, True):
                with self.subTest(who=who, first_yes=first_yes):
                    h, j = self.confirmed()
                    no, other = (h, j) if who == "host" else (j, h)
                    if first_yes:
                        self.vote(other)
                        self.wait(lambda: no.of("rematch", state="offered"))
                    self.vote(no, accept=False, keep=False)
                    self.until_ended(h, j)
                    self.assertEqual((no.c.end_reason, other.c.end_reason), ("left_me", "left"))
                    self.assertEqual(len(other.of("rematch", state="declined")), 1)
                    self.assertEqual(other.of("rematch", state="declined")[0]["from"]["name"], no.c.name)
                    self.assertFalse(no.of("rematch", state="declined"))
                    self.assertIn({"t": "again", "match": self.mid(h), "state": "declined"}, self.hl.sent)
                    self.assertEqual(self.hl.sent[-1], {"t": "leave", "reason": "left"})
                    self.assertEqual(len(h.of("match_start")), 1)

    def test_the_window_runs_out(self):
        for votes in ((), ("host",), ("join",)):
            with self.subTest(votes=votes):
                h, j = self.confirmed()
                for who in votes:
                    self.vote(h if who == "host" else j)
                time.sleep(0.05)
                self.clock.advance(dm.REMATCH_WINDOW - HOLD - 0.5)
                time.sleep(0.05)
                self.assertEqual(h.c.phase, "again")
                self.clock.advance(1)
                self.until_ended(h, j)
                self.assertEqual((h.c.end_reason, j.c.end_reason), ("timeout", "timeout"))
                for s in (h, j):
                    self.assertEqual(len(s.of("rematch", state="expired")), 1)
                self.assertEqual(self.hl.sent[-2:], [{"t": "again", "match": self.mid(h), "state": "expired"},
                                                     {"t": "leave", "reason": "timeout"}])
                # a vote after the window: nothing is sent
                votes_sent = [m["t"] for m in self.jl.sent].count("rematch")
                self.vote(j)
                time.sleep(0.03)
                self.assertEqual([m["t"] for m in self.jl.sent].count("rematch"), votes_sent)

    def test_a_game_that_cannot_go_on_ends_with_restart(self):
        cases = (("host keep", dict(hk=False)), ("join keep", dict(jk=False)), ("host check", dict(hc=False)),
                 ("join check", dict(jc=False)))
        for name, kw in cases:
            with self.subTest(name):
                h, j = self.confirmed()
                h.c.can_continue = lambda v=kw.get("hc", True): v
                j.c.can_continue = lambda v=kw.get("jc", True): v
                self.vote(h, keep=kw.get("hk", True))
                self.vote(j, keep=kw.get("jk", True))
                self.until_ended(h, j)
                self.assertEqual((h.c.end_reason, j.c.end_reason), ("restart", "restart"))
                self.assertEqual(len(h.of("match_start")), 1)
                self.assertEqual(len(j.of("match_start")), 1)
                for s in (h, j):
                    self.assertEqual(len(s.of("rematch", state="accepted")), 1)
                if name == "join check":
                    self.assertEqual(self.hl.sent[-1]["t"], "start")             # (the host could go on ...)
                    self.assertEqual(self.jl.sent[-1], {"t": "leave", "reason": "restart"})   # (... the joiner not)
                else:
                    self.assertEqual(self.hl.sent[-1], {"t": "leave", "reason": "restart"})

    def test_a_continue_start_nobody_agreed_to_is_restart(self):
        h, j = self.confirmed()
        # a hostile host: start {continue} right after the verdict, nobody voted
        session = self.mid(h).split("-")[1]
        cont = dm.make_setup(session, 2, None, "jin", "lili", ("Kai", "Mira"), (), cont=True, rng=random.Random(3))
        self.jl.inbox.put(dm.decode(dm.encode(dm.start(cont))))
        self.until_ended(h, j)
        self.assertEqual((j.c.end_reason, h.c.end_reason), ("restart", "restart"))
        self.assertEqual(self.jl.sent[-1], {"t": "leave", "reason": "restart"})
        self.assertEqual(len(j.of("match_start")), 1)
        # and a second first start in the same link is bad_setup
        h2, j2 = self.confirmed()
        first = dm.make_setup(self.mid(h2).split("-")[1], 2, None, "jin", "lili", ("Kai", "Mira"), (),
                              rng=random.Random(4))
        self.jl.inbox.put(dm.decode(dm.encode(dm.start(first))))
        self.until_ended(h2, j2)
        self.assertEqual((j2.c.end_reason, h2.c.end_reason), ("bad_setup", "bad_setup"))

    def test_repeated_votes_are_ignored(self):
        h, j = self.confirmed()
        self.vote(j)
        self.vote(j, accept=False)                          # (a second vote: ignored)
        self.wait(lambda: h.of("rematch", state="offered"))
        self.assertEqual([m["accept"] for m in self.jl.sent if m["t"] == "rematch"], [True])
        self.jl.send(dm.rematch(self.mid(j), False, False))  # (a repeat on the wire: ignored)
        time.sleep(0.05)
        self.assertEqual(h.c.phase, "again")
        self.vote(h)
        self.wait(lambda: len(h.of("match_start")) == 2)



# ---------------------------------------------------------------------------------------------------- leave, lost
class LeaveAndLostTest(Base):
    def test_leave_in_every_phase(self):
        phases = ("opening", "playing", "result_wait", "again", "starting")
        for phase in phases:
            for who in ("host", "join"):
                with self.subTest(phase=phase, who=who):
                    h, j = self.at_phase(phase)
                    me, other = (h, j) if who == "host" else (j, h)
                    me.c.leave()
                    self.release()
                    self.until_ended(h, j)
                    self.assertEqual(me.c.end_reason, "left_me")
                    self.assertEqual(other.c.end_reason, "left")
                    if phase in ("playing", "result_wait"):
                        # the other player stopped its game: a forfeit for this side, judged here
                        r = other.of("match_result")[-1]
                        self.assertEqual((r["status"], r["winner"], r["blame"]), ("forfeit", other.c.slot,
                                                                                   "opponent"))
                        self.assertFalse(me.of("match_result"))
                    if phase == "again":
                        self.assertEqual(len(other.of("rematch", state="declined")), 1)

    def test_a_lost_link_in_every_phase(self):
        for phase in ("opening", "starting", "playing", "result_wait", "again"):
            with self.subTest(phase=phase):
                h, j = self.at_phase(phase)
                before = (len(h.events), len(j.events))
                self.hl.cut()
                self.release()
                if phase == "playing":
                    # nothing to the driver, the games play on; each side's own report gives its local result
                    self.wait(lambda: "playing_nolink" in h.statuses() and "playing_nolink" in j.statuses())
                    time.sleep(0.05)
                    self.assertEqual((len(h.events), len(j.events)), before)
                    self.assertEqual((h.c.phase, j.c.phase, h.c.info["link"]), ("playing", "playing", "lost"))
                    self.report(h, winner=0, score=(2, 0))
                    self.report(j, winner=0, score=(2, 0))
                    self.until_ended(h, j)
                    for s in (h, j):
                        r = s.of("match_result")[-1]
                        self.assertEqual((r["status"], r["winner"], r["rematch_window"]), ("onesided", 0, 0))
                        self.assertEqual(s.c.end_reason, "lost")
                        self.assertFalse(s.of("rematch"))
                    continue
                if phase == "result_wait":
                    # the host reported (waiting for the joiner's): its local result at once; the joiner later
                    self.until_ended(h)
                    self.assertEqual(h.of("match_result")[-1]["status"], "onesided")
                    self.report(j, winner=0, score=(2, 0))
                    self.until_ended(j)
                    self.assertEqual(j.of("match_result")[-1]["status"], "onesided")
                    self.assertEqual((h.c.end_reason, j.c.end_reason), ("lost", "lost"))
                    continue
                if phase == "starting":
                    # the host waited for ready: lost; the joiner had started its match: its own report ends it
                    self.until_ended(h)
                    self.report(j, winner=1, score=(0, 2))
                self.until_ended(h, j)
                self.assertEqual((h.c.end_reason, j.c.end_reason), ("lost", "lost"))
                if phase == "again":
                    for s in (h, j):
                        self.assertEqual(len(s.of("rematch", state="expired")), 1)
                if phase == "starting":
                    self.assertEqual((len(h.of("match_start")), len(j.of("match_start"))), (0, 1))

    def test_a_lost_link_while_the_continue_starts(self):
        h, j = self.at_phase("again")
        j.c.rematch(self.mid(j), True, True)
        self.wait(lambda: h.of("rematch", state="offered"))
        orig = self.jl.send

        def send(msg):
            if msg["t"] == "ready":
                self.jl.cut()
                raise DirectError("lost")
            orig(msg)
        self.jl.send = send
        h.c.rematch(self.mid(h), True, True)
        self.until_ended(h, j)
        self.assertEqual((h.c.end_reason, j.c.end_reason), ("lost", "lost"))
        self.assertEqual(len(h.of("match_start")), 1)

    def test_close_and_leave_are_safe_twice_and_from_any_state(self):
        h, j = self.pair(start=False)
        h.c.close()
        h.c.close()
        self.assertTrue(h.c.ended)
        self.assertEqual(h.c.end_reason, "left_me")
        self.assertTrue(self.hl.closed)
        j.c.start()
        self.until_ended(j)
        self.assertEqual(j.c.end_reason, "lost")
        h2, j2 = self.started()
        threads = [threading.Thread(target=fn) for fn in (h2.c.close, h2.c.leave, j2.c.leave, j2.c.close)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.until_ended(h2, j2)
        # (each side's own leave, or the other's leave closed when that came first)
        self.assertIn(h2.c.end_reason, ("left_me", "left"))
        self.assertIn(j2.c.end_reason, ("left_me", "closed"))

    def release(self):
        pass

    def at_phase(self, phase):
        self.release = lambda: None
        if phase == "opening":
            h, j = self.pair(start=False)
            gate = threading.Event()
            orig = self.hl.open_udp

            def slow(*a, **kw):
                gate.wait(2.0)
                return orig(*a, **kw)
            self.hl.open_udp = slow
            h.c.start()
            j.c.start()
            self.wait(lambda: h.c.status[0] == "measuring" and self.jl.udp_calls)
            self.addCleanup(gate.set)
            self.release = gate.set
            return h, j
        if phase == "starting":
            h, j = self.pair(start=False)
            orig = self.jl.send
            held = []

            def send(msg):
                if msg["t"] == "ready":
                    held.append(msg)             # (the joiner's ready never leaves: the host stays in starting)
                    return
                orig(msg)
            self.jl.send = send
            h.c.start()
            j.c.start()
            self.wait(lambda: held and h.c.phase == "starting")
            return h, j
        if phase == "playing":
            return self.started()
        if phase == "result_wait":
            h, j = self.started()
            self.report(h)
            self.wait(lambda: h.c.phase == "result_wait")
            return h, j
        if phase == "again":
            return self.confirmed()
        raise ValueError(phase)


# ---------------------------------------------------------------------------------------------------- real drivers
class FakeGame:
    def __init__(self, env, log_path):
        self.env = env
        self.alive = True
        self.log_path = log_path
        self.proc = types.SimpleNamespace(returncode=None, pid=1)

    def running(self):
        return self.alive

    def stop(self):
        self.alive = False

    def exit(self, code):
        self.proc.returncode = code
        self.alive = False


class DriverBase(Base):
    def setUp(self):
        super().setUp()
        self.dirs = []
        self.saved = match_driver.CTL_ACK_SECONDS, match_driver.CTL_ACK_BOOT_SECONDS
        match_driver.CTL_ACK_SECONDS = match_driver.CTL_ACK_BOOT_SECONDS = 30.0

    def tearDown(self):
        try:
            super().tearDown()
            for s in self.sides:
                if s.driver is not None:
                    s.driver.close()
        finally:
            match_driver.CTL_ACK_SECONDS, match_driver.CTL_ACK_BOOT_SECONDS = self.saved
            for d in self.dirs:
                shutil.rmtree(d, ignore_errors=True)

    def make_driver(self, mode):
        d = tempfile.mkdtemp(prefix="dsess")
        self.dirs.append(d)
        log = os.path.join(d, "game.log")
        open(log, "w").close()
        games = []

        def launch(env):
            g = FakeGame(env, log)
            games.append(g)
            return g
        return launch, games, log, d

    def driven_pair(self, mode="process", caps=()):
        h, j = self.pair(start=False, host_caps=caps, join_caps=caps)
        for s in (h, j):
            launch, games, log, d = self.make_driver(mode)
            s.driver = MatchDriver(s.c, launch, d, mode=mode, ask_manual=False)
            s.driver.games, s.driver.log, s.driver.dir = games, log, d
            s.c.can_continue = s.driver.connected_game
            if mode == "persistent":
                s.ack = self._acker(s.driver)
        h.c.start()
        j.c.start()
        self.wait(lambda: h.driver.games and j.driver.games, what="both games launched")
        return h, j

    @staticmethod
    def _acker(drv):
        def ack():
            path = os.path.join(drv.dir, "ctl", "cmd.json")
            try:
                with open(path) as f:
                    seq = json.load(f)["seq"]
            except (OSError, ValueError, KeyError):
                return
            with open(os.path.join(drv.dir, "ctl", "state.json"), "w") as f:
                json.dump({"ctl": 1, "seq": seq, "state": "fight"}, f)
        return ack

    @staticmethod
    def say(drv, *lines):
        with open(drv.log, "a") as f:
            f.write("".join(ln + "\n" for ln in lines))

    @staticmethod
    def result_file(drv, mid, **data):
        path = drv.result_path
        with open(path + ".tmp", "w") as f:
            json.dump(dict({"match": mid}, **data), f)
        os.replace(path + ".tmp", path)


class DriverReportTest(DriverBase):
    """report_result fed by a real MatchDriver for every branch of MatchDriver._check."""

    GOOD = {"winner": 0, "score": [2, 0], "hash": "c0ffee", "frames": 4000, "desync": 0}

    def branches(self):
        def result(**kw):
            return lambda t, drv, mid: t.result_file(drv, mid, **kw)

        def status_over(t, drv, mid):
            with open(drv.status_path, "w") as f:
                json.dump({"state": "fight", "match": 1, "p1": 1, "p2": 2}, f)
            drv.poll()
            with open(drv.status_path, "w") as f:
                json.dump({"state": "over", "match": 1, "last_winner": 0, "last_score": [2, 0]}, f)
            drv.poll()
            drv.t_over -= 6.0                          # (the 5 s the driver waits for a result file)

        def log_over(t, drv, mid):
            t.say(drv, "[netplay] frame 3600: match 1 over, P1 2 - P2 0")
            drv.games[-1].exit(0)

        def log_lost(t, drv, mid):
            t.say(drv, "[netplay] peer lost (peer_timeout)")
            drv.games[-1].exit(0)

        def code(n):
            return lambda t, drv, mid: drv.games[-1].exit(n)
        # name, the branch, the wire report it must give, the verdict (status, winner, reason)
        return [
            ("result file", result(**self.GOOD), ("game", 0, [2, 0], None), ("confirmed", 0, None)),
            ("result desync", result(**dict(self.GOOD, desync=5)), ("game", 0, [2, 0], None), ("void", None, "desync")),
            ("result quit", result(winner=None, score=None, reason="quit"), ("quit", None, None, "quit"),
             ("forfeit", 0, "quit")),
            ("result peer lost", result(winner=None, score=None, reason="peer_quit"),
             ("disconnect", None, None, "peer_quit"), ("void", None, "connection")),
            ("status over", status_over, ("game", 0, [2, 0], None), ("confirmed", 0, None)),
            ("log over", log_over, ("game", 0, [2, 0], None), ("confirmed", 0, None)),
            ("log peer lost", log_lost, ("disconnect", None, None, "peer_timeout"), ("void", None, "connection")),
            ("exit quit", code(7), ("quit", None, None, "quit"), ("forfeit", 0, "quit")),
            ("exit peer lost", code(3), ("disconnect", None, None, "peer_lost"), ("void", None, "connection")),
            ("exit crash", code(1), ("crash", None, None, "crash"), ("forfeit", 0, "quit")),
            ("exit no result", code(0), ("quit", None, None, "quit"), ("forfeit", 0, "quit")),
        ]

    def test_every_check_branch_on_the_joiner(self):
        for name, branch, wire, verdict in self.branches():
            with self.subTest(name):
                h, j = self.driven_pair()
                mid = self.mid(h)
                self.result_file(h.driver, mid, **self.GOOD)
                branch(self, j.driver, mid)
                self.both_results(h, j)
                sent = [m for m in self.jl.sent if m["t"] == "result"]
                self.assertEqual(len(sent), 1)
                self.assertEqual((sent[0]["source"], sent[0]["winner"], sent[0]["score"], sent[0]["reason"]), wire)
                for s in (h, j):
                    r = s.of("match_result")[0]
                    self.assertEqual((r["status"], r["winner"], r["reason"]), verdict)
                    self.assertIsNone(s.driver.ticket)              # (the driver took the result)
                if wire[0] == "quit":
                    self.until_ended(h, j)
                    self.assertEqual((j.c.end_reason, h.c.end_reason), ("left_me", "closed"))

    def test_the_hosts_own_branches(self):
        for name, branch, wire, verdict in self.branches():
            if name not in ("result quit", "exit crash", "log over", "result peer lost"):
                continue
            with self.subTest(name):
                h, j = self.driven_pair()
                mid = self.mid(h)
                branch(self, h.driver, mid)
                self.result_file(j.driver, mid, **self.GOOD)
                self.both_results(h, j)
                status, winner, reason = verdict
                if status == "forfeit":
                    winner = 1                                      # (the host gave up: the joiner wins)
                for s in (h, j):
                    r = s.of("match_result")[0]
                    self.assertEqual((r["status"], r["winner"], r["reason"]), (status, winner, reason))
                self.assertEqual(h.driver.history[-1][1]["source"], wire[0])


class DriverFlowTest(DriverBase):
    def test_a_real_driver_takes_every_event_and_keeps_its_game_until_the_continue(self):
        h, j = self.driven_pair(mode="persistent", caps=("pick",))
        for s in (h, j):
            self.say(s.driver, "[netplay] connected (%s), delay 2, peer 1.2.3.4:5" % s.c.role)
        mid1 = self.mid(h)
        cmds = {}
        for s in (h, j):
            with open(os.path.join(s.driver.dir, "ctl", "cmd.json")) as f:
                cmds[s.c.role] = json.load(f)
        # the environment test (DESIGN_P1 section 5): the game values from the one start message
        eh, ej = cmds["host"]["env"], cmds["join"]["env"]
        # (paths, and the in-game question's channel of each PC: T5_UI_DIR, T5_UI_GENERATION)
        may_differ = {"T5_NET_MODE", "T5_NET_PORT", "T5_NET_PEER", "T5_NET_RESULT_FILE", "T5_FIGHT_FILE",
                      "T5_DF_STATUS_FILE", "T5_UI_DIR", "T5_UI_GENERATION"}
        self.assertEqual({k for k in set(eh) | set(ej) if eh.get(k) != ej.get(k)} - may_differ, set())
        for key in ("T5_FIGHT", "T5_NET_KEY", "T5_NET_SEED", "PS3_FIXED_TIME", "T5_RB_NET_DELAY", "T5_HUD_NAMES",
                    "T5_NET_UNLOCKS", "T5_NET_CASUAL", "T5_NET_DELAY", "T5_NET_ROUNDS"):
            self.assertIn(key, eh)
        self.assertIn(" pick=30", eh["T5_FIGHT"])
        self.assertEqual((eh["T5_NET_UNLOCKS"], eh["T5_NET_CASUAL"], eh["T5_HUD_NAMES"]), ("open", "1", "Kai|Mira"))
        self.assertEqual((eh["T5_NET_MODE"], ej["T5_NET_MODE"]), ("host", "join"))
        self.assertEqual(ej["T5_NET_PEER"], f"{IP}:{HOST_UDP}")
        self.assertEqual(eh["T5_NET_PEER"], f"{IP}:{JOINER_UDP}")
        self.wait(lambda: h.driver.connected_game() and j.driver.connected_game(), what="connected games")
        # the match ends in both games
        for s in (h, j):
            self.result_file(s.driver, mid1, winner=1, score=[1, 2], hash="beef", frames=3000, desync=0)
        self.both_results(h, j)
        for s in (h, j):
            self.assertEqual(s.of("match_result")[0]["status"], "confirmed")
            self.assertIsNone(s.driver.ticket)
        seq = {s.c.role: self._seq(s) for s in (h, j)}
        # the players vote through their drivers (keep = the driver's connected_game)
        h.driver.rematch(mid1, True)
        self.wait(lambda: j.of("rematch", state="offered"))
        self.assertTrue(any(n.get("kind") == "rematch_offer" for n in j.dnotes), j.dnotes)
        time.sleep(0.1)
        for s in (h, j):
            self.assertEqual(self._seq(s), seq[s.c.role])           # (no idle: the game keeps its session)
            self.assertTrue(s.driver.games[0].alive)
        j.driver.rematch(mid1, True)
        self.wait(lambda: len(h.of("match_start")) == 2 and len(j.of("match_start")) == 2, what="the continue")
        self.wait(lambda: all(s.driver.ticket is not None for s in (h, j)))
        mid2 = self.mid(h)
        for s in (h, j):
            self.assertEqual(len(s.driver.games), 1)                 # (the same game process)
            with open(os.path.join(s.driver.dir, "ctl", "cmd.json")) as f:
                cmd = json.load(f)
            self.assertEqual((cmd["cmd"], cmd["match"], cmd["rematch"]), ("fight", mid2, True))
            self.assertEqual(cmd["seq"], seq[s.c.role] + 1)
            self.assertEqual(s.driver.ticket.match_id, mid2)
            self.assertEqual(s.driver.ticket.slot, s.c.slot)
            cmds[s.c.role] = cmd
        eh, ej = cmds["host"]["env"], cmds["join"]["env"]
        self.assertEqual({k for k in set(eh) | set(ej) if eh.get(k) != ej.get(k)} - may_differ, set())
        # the second match
        for s in (h, j):
            self.result_file(s.driver, mid2, winner=0, score=[2, 1], hash="f00d", frames=2500, desync=0)
        rh, rj = self.both_results(h, j, 2)
        self.assertEqual((rh["match"], rh["status"], rj["winner"]), (mid2, "confirmed", 0))
        # declined this time: the session ends, the drivers go back (the controller then closes them)
        j.driver.rematch(mid2, False)
        self.until_ended(h, j)
        self.assertEqual((h.c.end_reason, j.c.end_reason), ("left", "left_me"))
        self.assertEqual(len(h.of("rematch", state="declined")), 1)

    @staticmethod
    def _seq(s):
        with open(os.path.join(s.driver.dir, "ctl", "cmd.json")) as f:
            return json.load(f)["seq"]

    def test_a_game_gone_after_its_yes_ends_with_restart(self):
        h, j = self.driven_pair(mode="process")
        mid1 = self.mid(h)
        for s in (h, j):
            self.say(s.driver, "[netplay] connected (x), delay 2, peer 1.2.3.4:5")
        self.wait(lambda: h.driver.connected_game() and j.driver.connected_game())
        for s in (h, j):
            self.result_file(s.driver, mid1, **DriverReportTest.GOOD)
        self.both_results(h, j)
        j.driver.rematch(mid1, True)                       # (keep: its game was connected then)
        self.wait(lambda: h.of("rematch", state="offered"))
        self.assertEqual([m["keep"] for m in self.jl.sent if m["t"] == "rematch"], [True])
        j.driver.games[0].alive = False                    # (and then it was closed)
        h.driver.rematch(mid1, True)
        self.until_ended(h, j)
        self.assertEqual((h.c.end_reason, j.c.end_reason), ("restart", "restart"))
        self.assertEqual(self.jl.sent[-1], {"t": "leave", "reason": "restart"})
        self.assertEqual(len(j.of("match_start")), 1)


if __name__ == "__main__":
    unittest.main()
