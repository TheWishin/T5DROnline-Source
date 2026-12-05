"""Play by IP: the link between two launchers (lobby/t5lobby/direct_link.py), on 127.0.0.x with ephemeral ports.

Covers: the handshake both ways; refusals (version, build, busy then free, busy for too long, later); connections
that are not ours (garbage, a line that never ends, silence, a byte a second, another message first) closed without
an answer; 30 strangers from 127.0.0.2..127.0.0.20 and silent ones from 127.0.0.1 never keep the friend out (welcome
within 3 s, the limits of 2 per address and 16 in all hold); a stranger looping valid hellos without opening UDP is
barred and the friend gets in; hostile or slow fake hosts make connect() raise within 6 s; cancel; Stop frees the
port, a second listener on it fails; keepalive and the TCP round trip; a byte drip after the handshake ends as lost;
a message flood and garbage end as protocol; open_udp both ways, a wrong tag, through a port-remapping forwarder
(the host sees the forwarder's port), a stateful inbound filter on the joiner (works) and on the host (udp), a taken
UDP port (port_udp_busy, no other port); no t5direct-* thread is left after a test.
"""
import json
import math
import select
import socket
import threading
import time
import unittest
from unittest import mock

import util  # noqa: F401 -- sys.path, T5_PORTMAP=0, T5_NET_BIND=127.0.0.1
from t5lobby import direct_link as dl
from t5lobby import direct_match as dm
from t5lobby import nat

BUILD = "0123456789abcdef"
OTHER = "fedcba9876543210"
IP = "127.0.0.1"
HOST_HELLO = {"build": BUILD, "name": "Kai", "caps": ["pick", "skip_intro", "ingame_ui"]}
JOIN_HELLO = {"build": BUILD, "name": "Mira", "char": "lili", "caps": ["pick", "ingame_ui"]}
TAG = bytes.fromhex("0011223344556677")


def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


def line(msg):
    return (json.dumps(msg, separators=(",", ":")) + "\n").encode()


def free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((IP, 0))
    port = s.getsockname()[1]
    s.close()
    return port


def raw(port, src=IP, timeout=5.0):
    """A plain TCP connection to the listener from source address `src`."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((src, 0))
    s.settimeout(timeout)
    s.connect((IP, port))
    return s


def read_line(s, timeout=3.0):
    """One line from `s`, b"" at EOF / reset, None when nothing came in `timeout` seconds."""
    s.settimeout(timeout)
    buf = b""
    try:
        while b"\n" not in buf:
            data = s.recv(4096)
            if not data:
                return b""
            buf += data
    except socket.timeout:
        return None if not buf else buf
    except OSError:
        return b""
    return buf.split(b"\n", 1)[0]


def closed_within(s, seconds):
    """Seconds until the other side closed / reset `s` without sending a line, or None (still open, or it sent)."""
    t0 = time.monotonic()
    s.settimeout(seconds)
    try:
        data = s.recv(4096)
    except socket.timeout:
        return None
    except OSError:
        data = b""
    if data:
        return None
    return time.monotonic() - t0


def t5direct_threads():
    return [t for t in threading.enumerate() if t.name.startswith("t5direct-")]


class Collector:
    """on_link for a listener: keeps every link handed out."""

    def __init__(self):
        self.links = []
        self.cond = threading.Condition()

    def __call__(self, link):
        with self.cond:
            self.links.append(link)
            self.cond.notify_all()

    def wait(self, n=1, timeout=3.0):
        with self.cond:
            self.cond.wait_for(lambda: len(self.links) >= n, timeout)
            expect(len(self.links) >= n, f"{n} link(s) expected, got {len(self.links)}")
            return self.links[n - 1]


class Base(unittest.TestCase):
    def setUp(self):
        self.closers = []

    def tearDown(self):
        for fn in reversed(self.closers):
            try:
                fn()
            except Exception:  # noqa: BLE001
                pass
        end = time.monotonic() + 5.0
        while t5direct_threads() and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual([t.name for t in t5direct_threads()], [], "t5direct threads left behind")

    def listener(self, on_link=None, **kw):
        col = on_link or Collector()
        lst = dl.HostListener(HOST_HELLO, col, tcp_port=0, bind_ip=IP, **kw)
        lst.start()
        self.closers.append(lst.stop)
        return lst, col

    def keep(self, link):
        self.closers.append(lambda: (link.close(), link.join(3)))
        return link

    def keep_sock(self, s):
        self.closers.append(s.close)
        return s

    def pair(self):
        lst, col = self.listener()
        j = self.keep(dl.connect((IP, lst.port), JOIN_HELLO))
        h = self.keep(col.wait())
        return lst, h, j


# ---------------------------------------------------------------------------- handshake

class HandshakeTest(Base):
    def test_hello_welcome_both_sides(self):
        lst, h, j = self.pair()
        self.assertEqual((h.role, j.role), ("host", "join"))
        self.assertEqual((h.peer_name, h.peer_char, h.peer_ip), ("Mira", "lili", IP))
        self.assertEqual(h.peer_caps, frozenset({"pick", "ingame_ui"}))
        self.assertEqual((j.peer_name, j.peer_ip, j.peer_char), ("Kai", IP, "random"))
        self.assertEqual(j.peer_caps, frozenset({"pick", "skip_intro", "ingame_ui"}))
        self.assertEqual((h.build, j.build), (BUILD, BUILD))
        self.assertTrue(lst.busy, "the listener is busy once it handed a link out")
        j.send(dm.udp_msg(True))
        self.assertEqual(h.recv(2.0), {"t": "udp", "ok": True})
        h.send(dm.leave("left"))
        self.assertEqual(j.recv(2.0), {"t": "leave", "reason": "left"})
        self.assertIsNone(j.recv(0.2))
        self.assertEqual(lst.strangers, 0)

    def test_string_address_and_bad_addresses(self):
        lst, col = self.listener()
        j = self.keep(dl.connect(f"{IP}:{lst.port}", JOIN_HELLO))
        self.keep(col.wait())
        self.assertEqual(j.peer_name, "Kai")
        for text, reason in (("example.com", "bad_address"), ("::1", "ipv6"), ("0.0.0.0:7810", "bad_address"),
                             ("127.0.0.1:0", "bad_address")):
            with self.assertRaises(dm.DirectError) as cm:
                dl.connect(text, JOIN_HELLO)
            self.assertEqual(cm.exception.reason, reason, text)

    def test_wrong_version_gets_refuse_version(self):
        lst, col = self.listener()
        s = self.keep_sock(raw(lst.port))
        bad = dict(dm.hello(BUILD, "Mira", "lili", ()), v=3)
        s.sendall(line(bad))
        self.assertEqual(json.loads(read_line(s)), {"t": "refuse", "reason": "version"})
        self.assertEqual(read_line(s), b"", "the host closes after the refusal")
        self.assertEqual(col.links, [])
        self.assertFalse(lst.busy)

    def test_wrong_build_refused_both_ways(self):
        lst, col = self.listener()
        with self.assertRaises(dm.DirectError) as cm:
            dl.connect((IP, lst.port), dict(JOIN_HELLO, build=OTHER))
        self.assertEqual(cm.exception.reason, "build")
        self.assertEqual(col.links, [])
        # a host with another version or build answering welcome
        for welcome, reason in ((dict(dm.welcome(BUILD, "Kai", ()), v=1), "version"),
                                (dm.welcome(OTHER, "Kai", ()), "build")):
            host = FakeHost(lambda c, w=welcome: (c.recv(4096), c.sendall(line(w)), time.sleep(1.0)))
            self.closers.append(host.stop)
            with self.assertRaises(dm.DirectError) as cm:
                dl.connect((IP, host.port), JOIN_HELLO)
            self.assertEqual(cm.exception.reason, reason)
        # the listener still welcomes the right build afterwards
        self.keep(dl.connect((IP, lst.port), JOIN_HELLO))
        self.keep(col.wait())

    def test_busy_then_free(self):
        lst, col = self.listener()
        lst.set_busy(True)
        out = {}

        def join():
            t0 = time.monotonic()
            try:
                out["link"] = dl.connect((IP, lst.port), JOIN_HELLO)
            except dm.DirectError as e:
                out["err"] = e.reason
            out["t"] = time.monotonic() - t0
        th = threading.Thread(target=join)
        th.start()
        time.sleep(2.6)
        self.assertNotIn("link", out, "a busy host does not welcome anybody")
        lst.set_busy(False)
        th.join(10)
        self.assertIn("link", out, out)
        self.keep(out["link"])
        self.keep(col.wait())
        self.assertGreaterEqual(out["t"], 2.5)
        self.assertLess(out["t"], 8.0)

    def test_busy_for_too_long(self):
        lst, _col = self.listener()
        lst.set_busy(True)
        with mock.patch.object(dl, "BUSY_RETRY", 0.3):
            t0 = time.monotonic()
            with self.assertRaises(dm.DirectError) as cm:
                dl.connect((IP, lst.port), JOIN_HELLO, retry_busy=1.2)
        self.assertEqual(cm.exception.reason, "busy")
        self.assertLess(time.monotonic() - t0, 3.0)

    def test_cancel(self):
        lst, _col = self.listener()
        lst.set_busy(True)
        cancel = threading.Event()
        threading.Timer(0.5, cancel.set).start()
        t0 = time.monotonic()
        with self.assertRaises(dm.DirectError) as cm:
            dl.connect((IP, lst.port), JOIN_HELLO, cancel=cancel)
        self.assertEqual(cm.exception.reason, "stopped")
        self.assertLess(time.monotonic() - t0, 1.5)

    def test_unreachable(self):
        s = socket.socket()                # a TCP port nobody listens on
        s.bind((IP, 0))
        port = s.getsockname()[1]
        s.close()
        t0 = time.monotonic()
        with self.assertRaises(dm.DirectError) as cm:
            dl.connect((IP, port), JOIN_HELLO)
        self.assertEqual(cm.exception.reason, "unreachable")
        self.assertEqual(cm.exception.params.get("port"), port)
        self.assertLess(time.monotonic() - t0, 6.5)


# ---------------------------------------------------------------------------- connections that are not ours

class StrangerTest(Base):
    def test_garbage_and_other_first_lines_get_no_answer(self):
        lst, col = self.listener()
        for data in (b"GET / HTTP/1.1\r\nHost: x\r\n\r\n", b"\x00\xff\xfe binary\n", b"x" * 3000,
                     line({"t": "welcome", "v": 2, "build": BUILD, "name": "x", "caps": []}),
                     line({"t": "hello", "proto": "other", "v": 2, "build": BUILD, "caps": []}),
                     b'{"t":"hello","proto":"t5dr-direct","v":2,"build":"' + BUILD.encode() + b'","caps":[],"n":NaN}\n',
                     b'{"t":"hello","t":"hello"}\n', b"[1,2,3]\n"):
            s = self.keep_sock(raw(lst.port))
            s.sendall(data)
            took = closed_within(s, 2.0)
            self.assertIsNotNone(took, data[:40])
        self.assertEqual(col.links, [])
        self.assertGreaterEqual(lst.strangers, 8)
        self.keep(dl.connect((IP, lst.port), JOIN_HELLO))
        self.keep(col.wait())

    def test_silence_and_a_byte_a_second_are_closed_at_the_hello_deadline(self):
        lst, col = self.listener()
        silent = self.keep_sock(raw(lst.port))
        drip = self.keep_sock(raw(lst.port, src="127.0.0.3"))
        stop = threading.Event()
        dripped = []

        def dripper():
            payload = line(dm.hello(BUILD, "Slow", "jin", ()))
            for b in payload[:-1]:
                if stop.wait(1.0):
                    return
                try:
                    drip.send(bytes([b]))
                    dripped.append(b)
                except OSError:
                    return
        th = threading.Thread(target=dripper)
        th.start()
        self.closers.append(lambda: (stop.set(), th.join(3)))
        t0 = time.monotonic()
        took_silent = closed_within(silent, 8.0)
        took_drip = closed_within(drip, 8.0 - (time.monotonic() - t0))
        total = time.monotonic() - t0
        self.assertIsNotNone(took_silent, "a silent connection is closed")
        self.assertIsNotNone(took_drip, "a dripping connection is closed")
        self.assertGreater(total, dl.HELLO_SECONDS - 0.6)
        self.assertLess(total, dl.HELLO_SECONDS + 2.0)
        self.assertGreaterEqual(len(dripped), 3, "single bytes do not keep it open")
        self.assertEqual(col.links, [])

    def test_strangers_from_many_addresses_never_keep_the_friend_out(self):
        lst, col = self.listener()
        strangers = []
        for i in range(30):                                   # 30 strangers from 127.0.0.2 .. 127.0.0.20
            s = raw(lst.port, src=f"127.0.0.{2 + i % 19}")
            if i % 3 == 0:
                s.send(b'{"t":"hel')                          # a line that never ends
            strangers.append(self.keep_sock(s))
        for _ in range(5):                                    # silent ones from the friend's own address
            strangers.append(self.keep_sock(raw(lst.port)))
        time.sleep(0.4)
        total, per = lst.pending_counts()
        self.assertLessEqual(total, dl.PENDING_TOTAL)
        self.assertLessEqual(max(per.values()), dl.PENDING_PER_ADDRESS, per)
        # strangers keep coming while the friend connects
        stop = threading.Event()

        def flood():
            i = 0
            while not stop.is_set():
                try:
                    strangers.append(raw(lst.port, src=f"127.0.0.{2 + i % 19}", timeout=1.0))
                except OSError:
                    pass
                i += 1
                time.sleep(0.01)
        th = threading.Thread(target=flood)
        th.start()
        self.closers.append(lambda: (stop.set(), th.join(3), [x.close() for x in strangers]))
        time.sleep(0.3)
        t0 = time.monotonic()
        j = self.keep(dl.connect((IP, lst.port), JOIN_HELLO))
        h = self.keep(col.wait(timeout=3.0))
        took = time.monotonic() - t0
        stop.set()
        self.assertLess(took, 3.0, "the friend is welcomed within 3 s")
        self.assertEqual((h.peer_name, j.peer_name), ("Mira", "Kai"))
        total, per = lst.pending_counts()
        self.assertLessEqual(total, dl.PENDING_TOTAL)
        self.assertGreater(lst.strangers, 10)

    def test_a_stranger_looping_valid_hellos_is_barred_and_the_friend_gets_in(self):
        lst = None
        handed = []

        def controller(link):
            handed.append(link)
            if link.peer_ip == IP:                            # the friend: the opening works
                lst.ok(link.peer_ip)
                return

            def opening_fails():                              # the stranger never opens UDP
                try:
                    while link.recv(1.0) is not None or True:
                        pass
                except dm.DirectError:
                    pass
                link.close()
                lst.fail(link.peer_ip)
            threading.Thread(target=opening_fails, name="test-opening").start()
        lst, _ = self.listener(on_link=controller)
        answers = []
        stop = threading.Event()

        def stranger():
            while not stop.is_set() and len(answers) < 20:
                try:
                    s = raw(lst.port, src="127.0.0.2")
                    s.sendall(line(dm.hello(BUILD, "Evil", "jin", ())))
                    got = read_line(s, 2.0)
                    answers.append(json.loads(got)["t"] + ":" + json.loads(got).get("reason", "")
                                   if got else "none")
                    s.close()                                 # the opening "fails" at once
                except OSError:
                    answers.append("error")
                time.sleep(0.05)
        th = threading.Thread(target=stranger)
        th.start()
        self.closers.append(lambda: (stop.set(), th.join(5)))
        end = time.monotonic() + 5
        while "refuse:later" not in answers and time.monotonic() < end:
            time.sleep(0.05)
        self.assertIn("refuse:later", answers, answers)
        self.assertEqual(answers.count("welcome:"), 2, answers)
        self.assertTrue(lst.barred("127.0.0.2"))
        self.assertFalse(lst.barred(IP))
        j = self.keep(dl.connect((IP, lst.port), JOIN_HELLO))
        stop.set()
        end = time.monotonic() + 2
        while not [x for x in handed if x.peer_ip == IP] and time.monotonic() < end:
            time.sleep(0.02)                                  # (on_link runs right after the welcome went out)
        friend = [x for x in handed if x.peer_ip == IP]
        self.assertEqual(len(friend), 1)
        self.keep(friend[0])
        for x in handed:
            self.keep(x)
        self.assertEqual(j.peer_name, "Kai")
        self.assertGreaterEqual(lst.strangers, 1)

    def test_barred_only_from_the_second_failure_and_for_a_while(self):
        lst, _col = self.listener()
        with mock.patch.object(dl, "BAR_SECONDS", 0.5):
            lst.fail("127.0.0.9")
            self.assertFalse(lst.barred("127.0.0.9"), "one failure is free")
            lst.fail("127.0.0.9")
            self.assertTrue(lst.barred("127.0.0.9"))
            time.sleep(0.7)
            self.assertFalse(lst.barred("127.0.0.9"))
            lst.fail("127.0.0.9")
            self.assertTrue(lst.barred("127.0.0.9"), "the count stays for FAIL_MEMORY")
            lst.ok("127.0.0.9")
            self.assertFalse(lst.barred("127.0.0.9"))


# ---------------------------------------------------------------------------- hostile hosts

class FakeHost:
    """A TCP server on 127.0.0.1 that runs `behave(conn)` for every connection (a host that is not ours)."""

    def __init__(self, behave):
        self.sock = socket.socket()
        self.sock.bind((IP, 0))
        self.sock.listen(8)
        self.sock.settimeout(0.2)
        self.port = self.sock.getsockname()[1]
        self.accepts = 0
        self.behave = behave
        self._stop = threading.Event()
        self.conns = []
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        while not self._stop.is_set():
            try:
                c, _ = self.sock.accept()
            except OSError:
                continue
            self.accepts += 1
            self.conns.append(c)
            threading.Thread(target=self._one, args=(c,), daemon=True).start()

    def _one(self, c):
        try:
            self.behave(c)
        except OSError:
            pass

    def stop(self):
        self._stop.set()
        self.thread.join(2)
        self.sock.close()
        for c in self.conns:
            c.close()


class HostileHostTest(Base):
    def fake(self, behave):
        host = FakeHost(behave)
        self.closers.append(host.stop)
        return host

    def assert_raises_within(self, host, reason, seconds=6.0):
        t0 = time.monotonic()
        with self.assertRaises(dm.DirectError) as cm:
            dl.connect((IP, host.port), JOIN_HELLO)
        took = time.monotonic() - t0
        self.assertEqual(cm.exception.reason, reason)
        self.assertLess(took, seconds)
        return took

    def test_garbage(self):
        self.assert_raises_within(self.fake(lambda c: (c.recv(4096), c.sendall(b"HTTP/1.1 400 Bad\r\n\r\n"),
                                                       time.sleep(2))), "protocol", 2.0)

    def test_endless_line(self):
        self.assert_raises_within(self.fake(lambda c: (c.sendall(b"a" * 5000), time.sleep(2))), "protocol", 2.0)

    def test_another_message_first(self):
        msg = line(dm.open_msg(TAG, 7811))
        self.assert_raises_within(self.fake(lambda c: (c.sendall(msg), time.sleep(2))), "protocol", 2.0)

    def test_unknown_refusal_counts_as_no_answer(self):
        msg = line({"t": "refuse", "reason": "go away"})
        self.assert_raises_within(self.fake(lambda c: (c.sendall(msg), time.sleep(2))), "no_answer", 2.0)

    def test_later(self):
        msg = line(dm.refuse("later"))
        self.assert_raises_within(self.fake(lambda c: (c.sendall(msg), time.sleep(0.5))), "later", 2.0)

    def test_silent_host(self):
        took = self.assert_raises_within(self.fake(lambda c: time.sleep(8)), "no_answer")
        self.assertGreater(took, dl.WELCOME_SECONDS - 0.5)

    def test_byte_a_second_host(self):
        def drip(c):
            for b in line(dm.welcome(BUILD, "Kai", ()))[:-1]:
                c.send(bytes([b]))
                time.sleep(1.0)
        self.assert_raises_within(self.fake(drip), "no_answer")

    def test_host_that_closes_at_once_is_tried_three_times(self):
        host = self.fake(lambda c: c.close())
        self.assert_raises_within(host, "no_answer", 3.0)
        self.assertEqual(host.accepts, 1 + dl.NO_ANSWER_RETRIES)


# ---------------------------------------------------------------------------- the listener's port

class PortTest(Base):
    def test_second_listener_on_the_port_fails_and_stop_frees_it(self):
        lst, col = self.listener()
        other = dl.HostListener(HOST_HELLO, Collector(), tcp_port=lst.port, bind_ip=IP)
        with self.assertRaises(dm.DirectError) as cm:
            other.start()
        self.assertEqual(cm.exception.reason, "port_tcp_busy")
        self.assertEqual(cm.exception.params, {"port": lst.port})
        # a whole session and some strangers, then Stop: the port is free again at once
        j = dl.connect((IP, lst.port), JOIN_HELLO)
        h = col.wait()
        s = raw(lst.port, src="127.0.0.4")
        r = raw(lst.port, src="127.0.0.5")
        r.sendall(line(dict(dm.hello(BUILD, "x", "jin", ()), v=9)))
        self.assertIn(b"version", read_line(r))
        h.send(dm.leave("left"))
        j.recv(2.0)
        j.close()
        h.close()
        self.assertTrue(j.join(3) and h.join(3))
        lst.stop()
        s.close()
        r.close()
        again = dl.HostListener(HOST_HELLO, Collector(), tcp_port=lst.port, bind_ip=IP)
        self.assertEqual(again.start()[1], lst.port)
        self.closers.append(again.stop)

    def test_stopped_listener_refuses_connections(self):
        lst, _col = self.listener()
        port = lst.port
        lst.stop()
        with self.assertRaises(dm.DirectError) as cm:
            dl.connect((IP, port), JOIN_HELLO, timeout=2.0)
        self.assertIn(cm.exception.reason, ("unreachable", "no_answer"))


# ---------------------------------------------------------------------------- the link after the handshake

def raw_joined(port, src=IP):
    """A hand-made joiner after the handshake: -> the socket (the welcome line read)."""
    s = raw(port, src=src)
    s.sendall(line(dm.hello(BUILD, "Mira", "lili", ())))
    got = read_line(s)
    expect(got and json.loads(got)["t"] == "welcome", got)
    return s


class LinkTest(Base):
    def test_keepalive_keeps_an_idle_link_and_measures_the_round_trip(self):
        with mock.patch.object(dl, "PING_EVERY", 0.2), mock.patch.object(dl, "SILENCE", 1.0):
            lst, h, j = self.pair()
            time.sleep(2.5)
        self.assertIsNone(h.recv(0.1), "ping and pong never reach recv()")
        self.assertIsNone(j.recv(0.1))
        self.assertFalse(h.closed or j.closed)
        self.assertIsNotNone(h.rtt_ms)
        self.assertIsNotNone(j.rtt_ms)
        self.assertLess(h.rtt_ms, 500)

    def test_byte_drip_after_the_handshake_ends_as_lost(self):
        lst, col = self.listener()
        with mock.patch.object(dl, "SILENCE", 1.5):
            s = self.keep_sock(raw_joined(lst.port))
            h = self.keep(col.wait())
        stop = threading.Event()

        def drip():
            while not stop.wait(0.3):
                try:
                    s.send(b" ")
                except OSError:
                    return
        th = threading.Thread(target=drip)
        th.start()
        self.closers.append(lambda: (stop.set(), th.join(2)))
        t0 = time.monotonic()
        with self.assertRaises(dm.DirectError) as cm:
            while time.monotonic() - t0 < 5:
                h.recv(0.5)
        self.assertEqual(cm.exception.reason, "lost")
        self.assertLess(time.monotonic() - t0, 3.5, "single bytes do not move the silence clock")

    def test_flood_ends_as_protocol(self):
        lst, col = self.listener()
        s = self.keep_sock(raw_joined(lst.port))
        h = self.keep(col.wait())
        s.sendall(b"".join(line(dm.pong(5)) for _ in range(dl.MAX_MSGS + 20)))
        with self.assertRaises(dm.DirectError) as cm:
            for _ in range(20):
                h.recv(0.25)
        self.assertEqual(cm.exception.reason, "protocol")
        got = read_line(s)
        self.assertEqual(json.loads(got), {"t": "leave", "reason": "error"})

    def test_garbage_after_the_handshake_ends_as_protocol(self):
        lst, col = self.listener()
        s = self.keep_sock(raw_joined(lst.port))
        h = self.keep(col.wait())
        s.sendall(line(dm.udp_msg(True)) + b"{not json}\n")
        self.assertEqual(h.recv(2.0), {"t": "udp", "ok": True}, "what came before the error is delivered")
        with self.assertRaises(dm.DirectError) as cm:
            h.recv(2.0)
        self.assertEqual(cm.exception.reason, "protocol")
        with self.assertRaises(dm.DirectError):
            h.recv(0.1)                                       # and stays ended
        with self.assertRaises(dm.DirectError) as cm:
            h.send(dm.udp_msg(True))
        self.assertEqual(cm.exception.reason, "lost")

    def test_eof_after_messages(self):
        lst, h, j = self.pair()
        j.send(dm.udp_msg(False))
        j.send(dm.leave("closed"))
        j.close()
        self.assertEqual(h.recv(2.0)["t"], "udp")
        self.assertEqual(h.recv(2.0), {"t": "leave", "reason": "closed"})
        with self.assertRaises(dm.DirectError) as cm:
            h.recv(3.0)
        self.assertEqual(cm.exception.reason, "lost")

    def test_close_is_idempotent_and_wakes_recv(self):
        lst, h, j = self.pair()
        got = {}

        def waiter():
            try:
                got["msg"] = j.recv(10.0)
            except dm.DirectError as e:
                got["err"] = e.reason
        th = threading.Thread(target=waiter)
        th.start()
        time.sleep(0.2)
        t0 = time.monotonic()
        j.close()
        j.close()
        th.join(2)
        self.assertEqual(got, {"err": "lost"})
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertTrue(j.closed)
        with self.assertRaises(dm.DirectError):
            j.send(dm.udp_msg(True))
        with self.assertRaises(dm.DirectError):
            h.recv(3.0)


# ---------------------------------------------------------------------------- UDP opening

class Forwarder:
    """A port-remapping UDP forwarder on 127.0.0.1: every client gets its own upstream socket (another port) toward
    `target`, answers go back through the front port -- what a NAT does to the joiner's packets."""

    def __init__(self, target):
        self.target = target
        self.front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.front.bind((IP, 0))
        self.port = self.front.getsockname()[1]
        self.up = {}                 # client addr -> upstream socket
        self.back = {}               # upstream socket -> client addr
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def upstream_ports(self):
        return [s.getsockname()[1] for s in list(self.back)]

    def _run(self):
        while not self._stop.is_set():
            socks = [self.front] + list(self.back)
            try:
                r, _w, _x = select.select(socks, [], [], 0.05)
            except OSError:
                continue
            for s in r:
                try:
                    data, addr = s.recvfrom(2048)
                except OSError:
                    continue
                if s is self.front:
                    u = self.up.get(addr)
                    if u is None:
                        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                        u.bind((IP, 0))
                        self.up[addr] = u
                        self.back[u] = addr
                    u.sendto(data, self.target)
                else:
                    self.front.sendto(data, self.back[s])

    def stop(self):
        self._stop.set()
        self.thread.join(2)
        for s in [self.front] + list(self.back):
            s.close()


class UdpTest(Base):
    def run_both(self, h, j, host_port, targets, tag_h=TAG, tag_j=TAG, timeout=None, inbound_h=None,
                 inbound_j=None):
        out = {}

        def side(name, link, tag, port, tg, inbound):
            try:
                out[name] = link.open_udp(tag, port, tg, timeout=timeout, inbound=inbound)
            except dm.DirectError as e:
                out[name] = e
        th = threading.Thread(target=side, args=("h", h, tag_h, host_port, (), inbound_h))
        tj = threading.Thread(target=side, args=("j", j, tag_j, 0, targets, inbound_j))
        th.start()
        tj.start()
        th.join(15)
        tj.join(15)
        return out["h"], out["j"]

    def test_open_udp_both_ways(self):
        _lst, h, j = self.pair()
        hp = free_udp_port()
        uh, uj = self.run_both(h, j, hp, [(IP, hp)])
        self.assertIsInstance(uh, dl.UdpPath, uh)
        self.assertIsInstance(uj, dl.UdpPath, uj)
        self.assertEqual(uh.local_port, hp)
        self.assertEqual(uh.peer, (IP, uj.local_port), "the host sees the joiner's socket")
        self.assertEqual(uj.peer, (IP, hp))
        for u in (uh, uj):
            self.assertIsNotNone(u.rtt_ms)
            self.assertGreaterEqual(u.rtt_ms, 0.0)
        self.assertTrue(dl.udp_free(hp, IP), "the punch socket is closed afterwards")
        self.assertTrue(dl.udp_free(uj.local_port, IP))

    def test_wrong_tag_is_never_confirmed(self):
        _lst, h, j = self.pair()
        hp = free_udp_port()
        uh, uj = self.run_both(h, j, hp, [(IP, hp)], tag_j=bytes(8), timeout=1.5)
        self.assertIsInstance(uh, dm.DirectError)
        self.assertIsInstance(uj, dm.DirectError)
        self.assertEqual((uh.reason, uj.reason), ("udp", "udp"))

    def test_through_a_port_remapping_forwarder(self):
        _lst, h, j = self.pair()
        hp = free_udp_port()
        fwd = Forwarder((IP, hp))
        self.closers.append(fwd.stop)
        dead = free_udp_port()
        uh, uj = self.run_both(h, j, hp, [(IP, dead), (IP, fwd.port)])
        self.assertIsInstance(uh, dl.UdpPath, uh)
        self.assertIsInstance(uj, dl.UdpPath, uj)
        self.assertEqual(uj.peer, (IP, fwd.port), "the joiner keeps the port that answered")
        self.assertIn(uh.peer[1], fwd.upstream_ports(), "the host sees the forwarder's port")
        self.assertNotEqual(uh.peer[1], uj.local_port, "never the joiner's own bound port")

    def test_stateful_filter_on_the_joiner_works(self):
        _lst, h, j = self.pair()
        hp = free_udp_port()
        flt = nat.InboundFilter("stateful")
        uh, uj = self.run_both(h, j, hp, [(IP, hp)], inbound_j=flt)
        self.assertIsInstance(uh, dl.UdpPath, uh)
        self.assertIsInstance(uj, dl.UdpPath, uj)

    def test_stateful_filter_on_the_host_gives_udp(self):
        _lst, h, j = self.pair()
        hp = free_udp_port()
        flt = nat.InboundFilter("stateful")
        uh, uj = self.run_both(h, j, hp, [(IP, hp)], inbound_h=flt, timeout=1.5)
        self.assertIsInstance(uh, dm.DirectError, uh)
        self.assertEqual(uh.reason, "udp")
        self.assertIsInstance(uj, dm.DirectError, uj)
        self.assertEqual(uj.reason, "udp")
        self.assertGreater(flt.dropped, 0, "the joiner's punches were dropped by the host's filter")

    def test_taken_port_is_port_udp_busy_with_no_fallback(self):
        _lst, h, _j = self.pair()
        busy = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        busy.bind((IP, 0))
        self.keep_sock(busy)
        port = busy.getsockname()[1]
        self.assertFalse(dl.udp_free(port, IP))
        with self.assertRaises(dm.DirectError) as cm:
            h.open_udp(TAG, port, (), timeout=0.5)
        self.assertEqual(cm.exception.reason, "port_udp_busy")
        self.assertEqual(cm.exception.params, {"port": port})

    def test_bad_tag_is_a_bug(self):
        _lst, h, _j = self.pair()
        with self.assertRaises(ValueError):
            h.open_udp(b"short", 0)

    def test_close_ends_a_running_opening_and_frees_the_port(self):
        # Stop hosting / closing the window while the host waits for punches: the game port must be free at once
        # (it used to stay bound up to ~11 s: "UDP port in use" on the next Host, a frozen launcher on close)
        for how in ("close", "cancel_udp"):
            with self.subTest(how=how):
                _lst, h, _j = self.pair()
                hp = free_udp_port()
                out = {}

                def run():
                    t0 = time.monotonic()
                    try:
                        out["r"] = h.open_udp(TAG, hp, (), timeout=6.0)
                    except dm.DirectError as e:
                        out["r"] = e
                    out["t"] = time.monotonic() - t0
                th = threading.Thread(target=run)
                th.start()
                time.sleep(0.3)
                self.assertFalse(dl.udp_free(hp, IP), "the opening holds the game port")
                getattr(h, how)()
                th.join(5)
                self.assertFalse(th.is_alive())
                self.assertIsInstance(out["r"], dm.DirectError, out["r"])
                self.assertEqual(out["r"].reason, "lost")
                self.assertLess(out["t"], 2.0)
                self.assertTrue(dl.udp_free(hp, IP), "the port is free after the cancel")
                with self.assertRaises(dm.DirectError) as cm:      # (a later opening of this link is refused)
                    h.open_udp(TAG, hp, (), timeout=0.5)
                self.assertEqual(cm.exception.reason, "lost")

    def test_the_round_trip_is_timed_with_the_own_clock(self):
        # the pong echoes the ping's time; a peer that writes NaN or an old time into it must not set the round
        # trip (NaN raised ValueError in make_setup, a lie set both players' input delay)
        for lie in (float("nan"), float("inf"), -5.0, "old"):
            with self.subTest(lie=lie):
                _lst, h, _j = self.pair()
                hp = free_udp_port()
                stop = threading.Event()
                fake = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                fake.bind((IP, 0))
                fake.settimeout(0.02)
                self.keep_sock(fake)

                def joiner():
                    seq = 0
                    while not stop.is_set():
                        seq += 1
                        fake.sendto(nat.proto.pk_punch(TAG, 1, nat.proto.F_HEARD, seq), (IP, hp))
                        try:
                            data, addr = fake.recvfrom(2048)
                        except OSError:
                            continue
                        if nat.proto.udp_type(data) == nat.proto.U_PPING and len(data) == nat.proto.PPING.size:
                            _m, _k, _v, _tag, _side, pseq, _t = nat.proto.PPING.unpack(data)
                            t = time.perf_counter() - 5.0 if lie == "old" else lie
                            fake.sendto(nat.proto.pk_pping(nat.proto.U_PPONG, TAG, 1, pseq, t), addr)
                th = threading.Thread(target=joiner)
                th.start()
                try:
                    path = h.open_udp(TAG, hp, (), timeout=3.0)
                finally:
                    stop.set()
                    th.join(3)
                self.assertIsInstance(path, dl.UdpPath)
                for v in (path.rtt_ms, path.jitter_ms):
                    self.assertTrue(math.isfinite(v), path)
                    self.assertGreaterEqual(v, 0.0)
                self.assertLess(path.rtt_ms, 1000.0, "the echoed time is not the round trip")


if __name__ == "__main__":
    unittest.main()
