"""Play by IP: the TCP link between two launchers and the UDP opening before the games start.

HostListener (the host) accepts connections on TCP 7810 until a match has started. Before a joiner is welcomed it is
only a "pending handshake": at most PENDING_PER_ADDRESS per address and PENDING_TOTAL in all; over a limit the
oldest pending one of that address / of all is closed (after one last read, so a hello already in flight still
counts), so a new arrival always gets a slot and nobody can fill the listener for the host's friend. Every pending
connection must send its whole hello line within HELLO_SECONDS of the accept. A first line that is not a
well-formed hello for t5dr-direct gets no answer; another protocol version or build gets `refuse version` /
`refuse build`; an address whose UDP opening failed BAR_AFTER times gets `refuse later` for BAR_SECONDS; while the
controller is busy with one joiner every other valid hello gets `refuse busy`. Nothing that goes wrong before the
match stops the listener. Refused connections are closed after the peer closed (the refusal reaches it and this PC
keeps no TIME_WAIT); silent and broken ones are reset.

connect() (the joiner) opens the connection, sends hello and waits for welcome / refuse. `refuse busy` is tried again
quietly every BUSY_RETRY seconds for up to `retry_busy` seconds; a host that closes the connection without an answer
is tried up to NO_ANSWER_RETRIES more times; a host that says nothing (or drips bytes) for WELCOME_SECONDS, or sends
anything but welcome / refuse, ends it at once. `cancel` (a threading.Event) ends it within a tenth of a second.

Link is the welcomed connection on both sides. Its reader thread (t5direct-link) splits lines (direct_match
LineReader: 2048 bytes a line, strict JSON), answers ping with pong, sends a ping after PING_EVERY seconds without
sending, measures the TCP round trip (rtt_ms), counts messages (more than MAX_MSGS in FLOOD_WINDOW seconds = protocol
error) and ends the link when SILENCE seconds pass without a complete valid line (single bytes do not count). recv()
never returns ping / pong. open_udp() is the UDP opening of PLAYBYIP_PROTOCOL.md 3.2: a nat.GameSocket on a socket
this module binds itself (exclusive on Windows, exactly the asked port: no fallback), punch, measure.

No message from the other PC is shown or logged; peer addresses come from the socket API only. Reason keys are those
of direct_match.REASONS. Every thread is a daemon thread named t5direct-*.
"""
import asyncio
import collections
import logging
import math
import os
import queue
import select
import socket
import struct
import threading
import time

from . import direct_match as dm
from . import nat, proto

log = logging.getLogger("t5lobby.direct_link")

# Timeouts and limits (PLAYBYIP_PROTOCOL.md section 5). Module attributes, read when an object is made, so a test can
# shorten them with mock.patch.object(direct_link, ...).
HELLO_SECONDS = dm.HELLO_SECONDS            # host: the whole hello line after the accept
WELCOME_SECONDS = dm.WELCOME_SECONDS        # joiner: welcome or refuse after the connect
CONNECT_SECONDS = 5.0                       # joiner: TCP connect
BUSY_RETRY = dm.BUSY_RETRY
BUSY_RETRY_FOR = dm.BUSY_RETRY_FOR
NO_ANSWER_RETRIES = 2                       # joiner: more tries after a host closed without an answer
PING_EVERY = dm.PING_EVERY
SILENCE = dm.SILENCE
MAX_MSGS = dm.MAX_MSGS_10S
FLOOD_WINDOW = 10.0
BAR_AFTER = dm.BAR_AFTER
BAR_SECONDS = dm.BAR_SECONDS
FAIL_MEMORY = dm.FAIL_MEMORY
PENDING_PER_ADDRESS = dm.PENDING_PER_ADDRESS
PENDING_TOTAL = dm.PENDING_TOTAL
DRAIN_SECONDS = 2.0                         # a refused connection: wait this long for the peer to close first
DRAINING_MAX = 32                           # refused connections waiting for the peer's close, at most
CLOSE_DRAIN = 1.0                           # a link we close: wait this long for the peer's close (no TIME_WAIT here)
SEND_TIMEOUT = 5.0                          # one send() on a link (the peer reads nothing: lost)
OPEN_SECONDS = dm.OPEN_SECONDS              # the UDP punch
MEASURE_SECONDS = 4.0
ANSWER_GRACE = 0.6                          # after the own measure: keep answering the peer's pings this long
MEMORY_MAX = 4096                           # addresses remembered with failed openings

_TICK = 0.1
_RECV = 4096

UdpPath = collections.namedtuple("UdpPath", "local_port peer rtt_ms jitter_ms")


# ---------------------------------------------------------------------------- sockets

def _exclusive(sock):
    """Windows: nobody else may bind this port while the socket lives (leaving out SO_REUSEADDR alone does not stop
    another program from sharing it there). Elsewhere a port without SO_REUSEADDR is not shared anyway."""
    opt = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
    if os.name == "nt" and opt is not None:
        sock.setsockopt(socket.SOL_SOCKET, opt, 1)


def _abort(sock):
    """Close with a reset: no TIME_WAIT on this PC, nothing left to deliver."""
    if sock is None:
        return
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("HH" if os.name == "nt" else "ii", 1, 0))
    except OSError:
        pass
    try:
        sock.close()
    except OSError:
        pass


def _close(sock):
    try:
        sock.close()
    except OSError:
        pass


def _bind_udp(port, ip=None):
    """A non-blocking UDP socket on exactly (ip, port) (port 0 = any free one), exclusive on Windows.
    DirectError("port_udp_busy", port=port) when that port is taken."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        _exclusive(s)
        s.bind((ip or nat.bind_ip(), port))
    except OSError:
        _close(s)
        raise DirectError("port_udp_busy", port=port) from None
    proto.disable_udp_connreset(s)
    s.setblocking(False)
    return s


def udp_free(port, bind_ip=None):
    """True when UDP `port` can be bound exclusively on this PC right now."""
    try:
        _close(_bind_udp(port, bind_ip))
        return True
    except DirectError:
        return False


DirectError = dm.DirectError


# ---------------------------------------------------------------------------- the link

_END = object()


class Link:
    """The setup connection after the handshake (host and joiner). See the module text.

    role: "host" | "join"; peer_name: a valid nickname or ""; peer_char: a fighter key of the own table or "random"
    (the joiner's hello; "random" on the joiner's side); peer_caps: frozenset of known caps; peer_ip: the host's
    accept() address / the address the joiner typed; build: the build id (equal on both sides); rtt_ms: the last TCP
    round trip of a ping (None until one came back)."""

    def __init__(self, sock, role, *, peer_ip, peer_name="", peer_char="random", peer_caps=(), build="",
                 reader=None, early=()):
        self.role = role
        self.peer_ip = peer_ip
        self.peer_name = peer_name
        self.peer_char = peer_char
        self.peer_caps = frozenset(peer_caps)
        self.build = build
        self.rtt_ms = None
        self.end_reason = None               # why the link ended (a DirectError reason), None while it lives
        self._sock = sock
        self._reader = reader or dm.LineReader()
        self._q = queue.Queue()
        for msg in early:
            self._q.put(msg)
        self._wlock = threading.Lock()
        self._udp_lock = threading.Lock()
        self._udp = None                     # (loop, task) of a running open_udp, for cancel_udp()
        self._udp_cancelled = False
        self._closing = threading.Event()
        self._closed = False
        self._ping_every = PING_EVERY
        self._silence = SILENCE
        self._max_msgs = MAX_MSGS
        self._window = FLOOD_WINDOW
        self._ping_n = 0
        self._pings = collections.OrderedDict()   # n -> time.perf_counter() it was sent
        self._last_tx = time.monotonic()
        sock.settimeout(SEND_TIMEOUT)
        self._thread = threading.Thread(target=self._run, name="t5direct-link", daemon=True)
        self._thread.start()

    @property
    def closed(self):
        return self._closed or self.end_reason is not None

    # ---------------------------------------------------------------- API
    def send(self, msg):
        """Send one message (thread-safe). DirectError("lost") when the link is gone or the peer reads nothing."""
        data = dm.encode(msg)
        if self.closed:
            raise DirectError("lost")
        try:
            self._write(data)
        except OSError:
            self._end("lost")
            raise DirectError("lost") from None

    def recv(self, timeout):
        """The next message that is not ping / pong, None on timeout; DirectError("lost" | "protocol") once the
        link has ended (after every message that came before the end)."""
        try:
            item = self._q.get(timeout=timeout)
        except queue.Empty:
            return None
        if item is _END:
            self._q.put(_END)
            raise DirectError(self.end_reason or "lost")
        return item

    def close(self):
        """End the link (idempotent, any thread, never blocks): recv() raises "lost"; the reader thread closes the
        socket after the peer closed or CLOSE_DRAIN seconds."""
        if self._closed:
            return
        self._closed = True
        if self.end_reason is None:
            self.end_reason = "lost"
        self._closing.set()
        self._q.put(_END)
        self.cancel_udp()

    def cancel_udp(self):
        """End a running open_udp() at once (any thread, never blocks): it raises DirectError("lost") and its
        socket is closed, so the game port is free again. Also refuses every later open_udp() of this link."""
        with self._udp_lock:
            self._udp_cancelled = True
            running = self._udp
        if running is not None:
            loop, task = running
            try:
                loop.call_soon_threadsafe(task.cancel)
            except RuntimeError:                 # the loop has just closed: the opening is over anyway
                pass

    def join(self, timeout=None):
        """Wait for the reader thread (tests, a controller's close)."""
        self._thread.join(timeout)
        return not self._thread.is_alive()

    def open_udp(self, tag, local_port, targets=(), timeout=None, inbound=None):
        """The UDP opening (blocking, in the calling thread). The host passes targets=() and waits for the joiner's
        punches on `local_port` (its game port); the joiner passes local_port=0 (any free port) and
        targets=[(host_ip, port), ...]. inbound: a nat inbound filter mode or object (tests only).
        -> UdpPath(local_port, peer, rtt_ms, jitter_ms); peer = the other side's address as this socket saw it.
        DirectError("port_udp_busy", port=...) when the port is taken, DirectError("udp") when nothing got through
        both ways in `timeout` seconds or no round trip could be measured."""
        if not isinstance(tag, (bytes, bytearray)) or len(tag) != proto.TAG_LEN:
            raise ValueError("the punch tag is 8 bytes")
        side = 0 if self.role == "host" else 1
        cands = [(str(ip), int(port), "public") for ip, port in targets]
        if self._udp_cancelled:
            raise DirectError("lost")
        sock = _bind_udp(int(local_port))
        loop = proto.new_event_loop()
        try:
            task = loop.create_task(_open_udp(sock, bytes(tag), side, cands,
                                              OPEN_SECONDS if timeout is None else timeout, inbound))
            with self._udp_lock:
                self._udp = (loop, task)
                if self._udp_cancelled:
                    task.cancel()
            try:
                return loop.run_until_complete(task)
            except asyncio.CancelledError:
                raise DirectError("lost") from None
        finally:
            with self._udp_lock:
                self._udp = None
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:  # noqa: BLE001 -- closing a private loop never fails the caller
                pass
            loop.close()
            _close(sock)

    # ---------------------------------------------------------------- inside
    def _write(self, data):
        with self._wlock:
            self._sock.sendall(data)
            self._last_tx = time.monotonic()

    def _end(self, reason):
        if self.end_reason is None:
            self.end_reason = reason
        self._closing.set()
        self._q.put(_END)

    def _ping(self):
        self._ping_n = (self._ping_n + 1) % (dm.PING_MAX + 1)
        self._pings[self._ping_n] = time.perf_counter()
        while len(self._pings) > 8:
            self._pings.popitem(last=False)
        self._write(dm.encode(dm.ping(self._ping_n)))

    def _run(self):
        sock = self._sock
        last_rx = time.monotonic()
        seen = collections.deque()
        peer_eof = False
        try:
            while not self._closing.is_set():
                now = time.monotonic()
                if now - self._last_tx >= self._ping_every:
                    self._ping()
                if now - last_rx >= self._silence:
                    self._end("lost")
                    break
                r, _w, x = select.select([sock], [], [sock], 0.25)
                if not (r or x):
                    continue
                data = sock.recv(_RECV)
                if not data:
                    peer_eof = True
                    self._end("lost")
                    break
                for msg in self._lines(data):                 # DirectError("protocol") at a bad line
                    now = time.monotonic()
                    last_rx = now
                    seen.append(now)
                    while seen and now - seen[0] > self._window:
                        seen.popleft()
                    if len(seen) > self._max_msgs:
                        raise DirectError("protocol")
                    kind = msg.get("t")
                    if kind == "ping":
                        self._write(dm.encode(dm.pong(dm.check_ping(msg))))
                    elif kind == "pong":
                        sent = self._pings.pop(dm.check_ping(msg), None)
                        if sent is not None:
                            self.rtt_ms = round((time.perf_counter() - sent) * 1000.0, 1)
                    else:
                        self._q.put(msg)
        except DirectError as e:
            if e.reason == "protocol":
                try:
                    self._write(dm.encode(dm.leave("error")))
                except OSError:
                    pass
            self._end(e.reason)
        except (OSError, ValueError):
            self._end("lost")
        finally:
            self._finish(sock, peer_eof)

    def _lines(self, data):
        """The messages in `data`, one line at a time: the lines before a bad one are delivered, then the
        LineReader's DirectError("protocol")."""
        start = 0
        while start < len(data):
            nl = data.find(b"\n", start)
            end = len(data) if nl < 0 else nl + 1
            yield from self._reader.feed(data[start:end])
            start = end

    def _finish(self, sock, peer_eof):
        """Close the socket: after the peer's close when it came (no TIME_WAIT on this PC), else after our FIN and
        at most CLOSE_DRAIN seconds of waiting for it, then with a reset."""
        if peer_eof:
            _close(sock)
            return
        try:
            sock.shutdown(socket.SHUT_WR)
        except OSError:
            _abort(sock)
            return
        end = time.monotonic() + CLOSE_DRAIN
        try:
            while time.monotonic() < end:
                r, _w, x = select.select([sock], [], [sock], 0.05)
                if (r or x) and not sock.recv(_RECV):
                    _close(sock)
                    return
        except (OSError, ValueError):
            pass
        _abort(sock)


class _PunchSocket(nat.GameSocket):
    """nat.GameSocket on a socket direct_link bound itself (exactly the asked port, exclusive), with no lobby
    server: punches and pings only."""

    @classmethod
    async def on_socket(cls, sock, tag, side, inbound=None):
        loop = asyncio.get_running_loop()
        self = cls(("0.0.0.0", 0), None, b"", tag, side, inbound=inbound)
        self._ping_sent = {}                 # ("p", seq) -> this PC's perf_counter() when the ping went out
        await loop.create_datagram_endpoint(lambda: self, sock=sock)
        self.sock = sock
        try:
            self.ttl0 = sock.getsockopt(socket.IPPROTO_IP, socket.IP_TTL) or 64
        except OSError:
            self.ttl0 = 64
        self.port = sock.getsockname()[1]
        return self

    # The round trip is timed with this PC's own clock: nat.GameSocket takes perf_counter() minus the time the pong
    # echoes, which the other PC could make anything (NaN, a lie that sets both players' input delay).
    def _wait(self, key):
        if isinstance(key, tuple) and key[:1] == ("p",):
            self._ping_sent[key] = time.perf_counter()
        return super()._wait(key)

    def _resolve(self, key, value):
        if isinstance(key, tuple) and key[:1] == ("p",):
            sent = self._ping_sent.pop(key, None)
            if sent is None or not isinstance(value, tuple) or len(value) != 2:
                return
            value = (time.perf_counter() - sent, value[1])
        super()._resolve(key, value)


async def _open_udp(sock, tag, side, cands, timeout, inbound):
    gs = await _PunchSocket.on_socket(sock, tag, side, inbound=inbound)
    try:
        got = await gs.punch(cands, timeout=timeout)
        if got is None:
            raise DirectError("udp")
        addr, _kind = got
        m = await gs.measure(addr, timeout=MEASURE_SECONDS)
        # the other side may still be measuring: keep answering its pings a moment
        await asyncio.sleep(ANSWER_GRACE)
        if m is None:
            raise DirectError("udp")
        med, jitter, _n = m
        if not (math.isfinite(med) and math.isfinite(jitter)) or med < 0 or jitter < 0:
            raise DirectError("udp")
        return UdpPath(gs.port, (str(addr[0]), int(addr[1])), round(med, 1), round(jitter, 1))
    finally:
        try:
            await gs.close()
        except (asyncio.TimeoutError, OSError):
            pass


# ---------------------------------------------------------------------------- the joiner

class _Answer(Exception):
    def __init__(self, reason, quick=False):
        super().__init__(reason)
        self.reason = reason
        self.quick = quick                   # the host closed at once: worth another try


def _address(address):
    if isinstance(address, str):
        return dm.parse_address(address)
    ip, port = address
    ip, port = dm.parse_address(f"{ip}:{int(port)}")
    return ip, port


def _wait(cancel, seconds):
    """Sleep `seconds`; DirectError("stopped") when `cancel` is set meanwhile."""
    if cancel is None:
        time.sleep(seconds)
        return
    if cancel.wait(seconds):
        raise DirectError("stopped")


def _check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise DirectError("stopped")


def _tcp_connect(ip, port, timeout, cancel):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setblocking(False)
    end = time.monotonic() + timeout
    try:
        err = s.connect_ex((ip, port))
        if err not in (0, 10035, 115, 36, 150):   # (WSAEWOULDBLOCK, EINPROGRESS on Linux / macOS)
            raise DirectError("unreachable", port=port)
        while True:
            _check_cancel(cancel)
            left = end - time.monotonic()
            if left <= 0:
                raise DirectError("unreachable", port=port)
            _r, w, x = select.select([], [s], [s], min(_TICK, left))
            if w or x:
                err = s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                if err or x:
                    raise DirectError("unreachable", port=port)
                return s
    except BaseException:
        _abort(s)
        raise


def _attempt(ip, port, hello_line, build, connect_s, cancel):
    """One connection: -> (sock, LineReader, welcome info, early messages) or _Answer / DirectError."""
    s = _tcp_connect(ip, port, connect_s, cancel)
    try:
        s.sendall(hello_line)
        reader = dm.LineReader()
        end = time.monotonic() + WELCOME_SECONDS
        while True:
            _check_cancel(cancel)
            left = end - time.monotonic()
            if left <= 0:
                raise _Answer("no_answer")
            r, _w, x = select.select([s], [], [s], min(_TICK, left))
            if not (r or x):
                continue
            try:
                data = s.recv(_RECV)
            except OSError:
                raise _Answer("no_answer", quick=True) from None
            if not data:
                raise _Answer("no_answer", quick=True)
            msgs = reader.feed(data)                          # DirectError("protocol")
            if not msgs:
                continue
            first, early = msgs[0], msgs[1:]
            kind = first.get("t")
            if kind == "refuse":
                reason = dm.check_refuse(first)
                raise _Answer(reason if reason in ("version", "build", "busy", "later") else "no_answer")
            if kind != "welcome":
                raise DirectError("protocol")
            info = dm.check_welcome(first, build)             # protocol / version / build
            s.setblocking(True)
            return s, reader, info, early
    except BaseException as e:
        if isinstance(e, _Answer) and e.reason in ("busy", "later", "version", "build"):
            _close_after_refusal(s)
        else:
            _abort(s)
        raise


def _close_after_refusal(s):
    """The host refused and closes: close after it (it keeps no TIME_WAIT for us), at most half a second."""
    end = time.monotonic() + 0.5
    try:
        while time.monotonic() < end:
            r, _w, x = select.select([s], [], [s], 0.05)
            if (r or x) and not s.recv(_RECV):
                break
    except OSError:
        pass
    _close(s)


def connect(address, hello, timeout=None, retry_busy=None, cancel=None):
    """The joiner's side of the handshake. address: "a.b.c.d[:port]" or (ip, port); hello: {"build", "name",
    "char", "caps"} (own values). -> Link (role "join").

    timeout: TCP connect seconds (default CONNECT_SECONDS); retry_busy: how long `refuse busy` is tried again
    (default BUSY_RETRY_FOR, every BUSY_RETRY seconds); cancel: threading.Event that ends the attempt.
    DirectError: bad_address / ipv6 (the address), unreachable (no TCP connection; params port), no_answer (closed
    without an answer NO_ANSWER_RETRIES + 1 times, or nothing for WELCOME_SECONDS), version, build, busy (still
    busy after retry_busy), later, protocol (the host sent something else), stopped (cancel)."""
    ip, port = _address(address)
    build = hello.get("build")
    line = dm.encode(dm.hello(build, hello.get("name", ""), hello.get("char", "random"), hello.get("caps", ())))
    retry_busy = BUSY_RETRY_FOR if retry_busy is None else retry_busy
    connect_s = CONNECT_SECONDS if timeout is None else timeout
    first_busy = None
    quick_fails = 0
    while True:
        _check_cancel(cancel)
        try:
            sock, reader, info, early = _attempt(ip, port, line, build, connect_s, cancel)
        except _Answer as a:
            if a.reason == "busy":
                now = time.monotonic()
                if first_busy is None:
                    first_busy = now
                if now + BUSY_RETRY - first_busy > retry_busy:
                    raise DirectError("busy") from None
                _wait(cancel, BUSY_RETRY)
                continue
            if a.reason == "no_answer" and a.quick and quick_fails < NO_ANSWER_RETRIES:
                quick_fails += 1
                _wait(cancel, 0.2 * quick_fails)
                continue
            raise DirectError(a.reason) from None
        return Link(sock, "join", peer_ip=ip, peer_name=info["name"], peer_char="random",
                    peer_caps=info["caps"], build=build, reader=reader, early=early)


# ---------------------------------------------------------------------------- the host

class _Pending:
    __slots__ = ("sock", "ip", "t0", "reader")

    def __init__(self, sock, ip):
        self.sock = sock
        self.ip = ip
        self.t0 = time.monotonic()
        self.reader = dm.LineReader()


class HostListener:
    """The host's TCP listener (see the module text).

    hello: the host's own {"build", "name", "caps"}; on_link(link): called on the listener's thread with each
    welcomed Link (role "host") -- it must return quickly; the listener is busy from then on (other valid hellos get
    `refuse busy`) until fail(ip) or set_busy(False). tcp_port: default direct_match.tcp_port() (0 = any free port,
    tests); bind_ip: default nat.bind_ip(); table: the fighter table for the joiner's character.

    port: the bound port (after start()); strangers: connections turned away as not ours (garbage, silence, closed
    for the limits) or barred (`refuse later`) -- a version or build refusal is not counted, that is likely the
    friend with another version."""

    def __init__(self, hello, on_link, tcp_port=None, bind_ip=None, table=None):
        self._build = hello.get("build")
        self._welcome = dm.encode(dm.welcome(self._build, hello.get("name", ""), hello.get("caps", ())))
        self._on_link = on_link
        self._table = table
        self.port = dm.tcp_port() if tcp_port is None else int(tcp_port)
        self.bind_ip = bind_ip or nat.bind_ip()
        self.strangers = 0
        self._lock = threading.Lock()
        self._busy = False
        self._fails = collections.OrderedDict()     # ip -> [monotonic times of failed openings]
        self._barred = {}                           # ip -> monotonic time the bar ends
        self._stop = threading.Event()
        self._lsock = None
        self._thread = None
        self._pending = collections.OrderedDict()   # sock -> _Pending, oldest first
        self._draining = collections.OrderedDict()  # sock -> deadline
        self.hello_seconds = HELLO_SECONDS
        self.per_address = PENDING_PER_ADDRESS
        self.total = PENDING_TOTAL

    # ---------------------------------------------------------------- API
    def start(self):
        """Bind and listen. -> (bind ip, port). DirectError("port_tcp_busy", port=n) when the port is taken."""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            _exclusive(s)
            s.bind((self.bind_ip, self.port))
            s.listen(64)
        except OSError:
            _close(s)
            raise DirectError("port_tcp_busy", port=self.port) from None
        s.setblocking(False)
        self._lsock = s
        self.port = s.getsockname()[1]
        self._thread = threading.Thread(target=self._run, name="t5direct-listen", daemon=True)
        self._thread.start()
        return self.bind_ip, self.port

    def set_busy(self, busy):
        with self._lock:
            self._busy = bool(busy)

    @property
    def busy(self):
        return self._busy

    def fail(self, ip):
        """A welcomed link from `ip` ended before its match started: count it (from the BAR_AFTER-th failure in
        FAIL_MEMORY seconds the address gets `refuse later` for BAR_SECONDS) and take the next joiner."""
        now = time.monotonic()
        with self._lock:
            times = [t for t in self._fails.pop(ip, ()) if now - t < FAIL_MEMORY] + [now]
            self._fails[ip] = times
            while len(self._fails) > MEMORY_MAX:
                self._fails.popitem(last=False)
            if len(times) >= BAR_AFTER:
                self._barred[ip] = now + BAR_SECONDS
            self._busy = False

    def ok(self, ip):
        """The match with the joiner from `ip` started: forget its failures."""
        with self._lock:
            self._fails.pop(ip, None)
            self._barred.pop(ip, None)

    def barred(self, ip):
        with self._lock:
            return self._barred.get(ip, 0.0) > time.monotonic()

    def pending_counts(self):
        """(pending handshakes in all, {ip: count}) -- for tests."""
        with self._lock:
            per = collections.Counter(p.ip for p in list(self._pending.values()))
            return sum(per.values()), dict(per)

    def stop(self, wait=2.0):
        """Stop listening, close every connection not handed out yet (idempotent). Links handed out stay open."""
        self._stop.set()
        t = self._thread
        if t is not None and t is not threading.current_thread():
            t.join(wait)
        if t is None or not t.is_alive():
            self._close_all()

    # ---------------------------------------------------------------- the thread
    def _run(self):
        try:
            while not self._stop.is_set():
                self._step()
        except Exception:  # noqa: BLE001 -- a listener that dies would lock the friend out silently
            log.exception("Play by IP: listener stopped by an error")
        finally:
            self._close_all()

    def _step(self):
        socks = [self._lsock] + list(self._pending) + list(self._draining)
        try:
            r, _w, x = select.select(socks, [], socks, _TICK)
        except (OSError, ValueError):
            r, x = [], []
            self._sweep_broken()
        for s in set(r) | set(x):
            if s is self._lsock:
                self._accept()
            elif s in self._pending:
                self._pump(self._pending[s])
            elif s in self._draining:
                self._drain(s)
        now = time.monotonic()
        for p in [p for p in self._pending.values() if now - p.t0 >= self.hello_seconds]:
            self._drop(p)
        for s in [s for s, end in self._draining.items() if now >= end]:
            del self._draining[s]
            _abort(s)

    def _sweep_broken(self):
        for s in list(self._pending) + list(self._draining):
            if s.fileno() < 0:
                self._pending.pop(s, None)
                self._draining.pop(s, None)

    def _accept(self):
        for _ in range(64):
            try:
                s, addr = self._lsock.accept()
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                return
            s.setblocking(False)
            p = _Pending(s, addr[0])
            with self._lock:
                self._pending[s] = p
            self._limit(p.ip)

    def _limit(self, ip):
        """Over a limit the oldest pending connection of that address / of all goes (after one last read)."""
        while True:
            same = [p for p in self._pending.values() if p.ip == ip]
            if len(same) > self.per_address:
                self._last_chance(same[0])
                continue
            if len(self._pending) > self.total:
                self._last_chance(next(iter(self._pending.values())))
                continue
            return

    def _last_chance(self, p):
        self._pump(p)
        if p.sock in self._pending:
            self._drop(p)

    def _forget(self, p):
        with self._lock:
            self._pending.pop(p.sock, None)

    def _drop(self, p):
        """A pending connection that is not ours (silent, garbage, pushed out by the limits): reset it."""
        self._forget(p)
        self.strangers += 1
        _abort(p.sock)

    def _pump(self, p):
        try:
            data = p.sock.recv(_RECV)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            self._forget(p)
            _abort(p.sock)
            return
        if not data:
            self._forget(p)
            self.strangers += 1
            _close(p.sock)                       # it closed first: nothing to wait for
            return
        try:
            msgs = p.reader.feed(data)
        except DirectError:
            self._drop(p)
            return
        if msgs:
            self._forget(p)
            self._hello(p, msgs[0], msgs[1:])

    def _hello(self, p, msg, early):
        try:
            info = dm.check_hello(msg, build=self._build, table=self._table)
        except DirectError as e:
            if e.reason in ("version", "build"):
                self._refuse(p.sock, e.reason)
            else:
                self.strangers += 1
                _abort(p.sock)
            return
        with self._lock:
            if self._barred.get(p.ip, 0.0) > time.monotonic():
                reason = "later"
            elif self._busy:
                reason = "busy"
            else:
                reason = None
                self._busy = True
        if reason is not None:
            if reason == "later":
                self.strangers += 1
            self._refuse(p.sock, reason)
            return
        try:
            p.sock.setblocking(True)
            p.sock.settimeout(SEND_TIMEOUT)
            p.sock.sendall(self._welcome)
        except OSError:
            _abort(p.sock)
            self.set_busy(False)
            return
        link = Link(p.sock, "host", peer_ip=p.ip, peer_name=info["name"], peer_char=info["char"],
                    peer_caps=info["caps"], build=self._build, reader=p.reader, early=early)
        try:
            self._on_link(link)
        except Exception:  # noqa: BLE001 -- the controller's error must not stop hosting
            log.exception("Play by IP: the controller refused a link")
            link.close()
            self.set_busy(False)

    def _refuse(self, s, reason):
        """Answer refuse and close after the peer (it reads the answer, this PC keeps no TIME_WAIT)."""
        try:
            s.send(dm.encode(dm.refuse(reason)))
            s.shutdown(socket.SHUT_WR)
        except OSError:
            _abort(s)
            return
        self._draining[s] = time.monotonic() + DRAIN_SECONDS
        while len(self._draining) > DRAINING_MAX:
            old, _end = self._draining.popitem(last=False)
            _abort(old)

    def _drain(self, s):
        try:
            data = s.recv(_RECV)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            data = b""
        if not data:
            self._draining.pop(s, None)
            _close(s)

    def _close_all(self):
        with self._lock:
            pending = list(self._pending)
            self._pending.clear()
        for s in pending:
            _abort(s)
        for s in list(self._draining):
            self._draining.pop(s, None)
            _abort(s)
        if self._lsock is not None:
            _close(self._lsock)
