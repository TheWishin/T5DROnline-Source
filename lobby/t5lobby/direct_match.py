"""Play by IP: the wire protocol between two launchers without the lobby server (pure module).

One TCP connection from the joiner to the host carries JSON lines (at most MAX_LINE bytes with the newline):
the handshake (hello, welcome | refuse), the UDP opening (open, udp), each match's setup (start, ready), its
result (result from the joiner, the host's verdict), play again (rematch, again), leave and the keepalive (ping,
pong). The host is P1 (slot 0) and decides every value of a match; the joiner validates, reports and votes.
The protocol is written down in the night plan's PLAYBYIP_PROTOCOL.md (sections 2-4 and 7.1); docs/ONLINE.md
"Play by IP" describes it for players.

This module holds no socket, no thread and no player text: it builds messages, checks every message from the
other PC strictly (type, range, length, character set) and turns anything else into DirectError with a reason
key, which the window turns into a sentence. Nothing a peer sends reaches an environment variable, a file name,
a command or the UI as it came: fighter and stage keys are looked up in the own table, names go through
proto.valid_name, reasons are keys of fixed lists, the match id through a regex.
"""
import dataclasses
import ipaddress
import json
import math
import os
import re
import secrets
import time

from . import proto

PROTO = "t5dr-direct"
VERSION = 2
TCP_PORT = 7810              # the host's setup port (T5_DIRECT_TCP overrides)
UDP_PORT = 7811              # the host's game port (T5_DIRECT_UDP overrides)
DEFAULT_PORT = TCP_PORT      # the draft window (tk_direct.py) reads this name until it is rewritten
MAX_LINE = 2048              # bytes of one line, the newline included
KNOWN_CAPS = ("pick", "skip_intro", "ingame_ui")

HELLO_SECONDS = WELCOME_SECONDS = READY_SECONDS = 5.0
OPEN_SECONDS = 6.0
START_SECONDS = 15.0
RESULT_WAIT = 30.0           # host: the second report after the first (the game's peer timeout is 20 s)
VERDICT_WAIT = 45.0          # joiner: the verdict after its own result
REMATCH_WINDOW = 20
REMATCH_WINDOW_UI = 10
PING_EVERY = 5.0
SILENCE = 20.0
MAX_MSGS_10S = 100
BUSY_RETRY = 2.0
BUSY_RETRY_FOR = 20.0
BAR_AFTER = 2
BAR_SECONDS = 60.0
FAIL_MEMORY = 600.0
HOST_LIMIT = 1800.0
PENDING_PER_ADDRESS = 2
PENDING_TOTAL = 16
DEFAULT_ROUNDS = 3

# Reason keys a DirectError carries (the window has one sentence per key).
REASONS = frozenset((
    "stopped", "host_timeout", "left_me", "left", "closed", "lost", "timeout", "restart", "unreachable",
    "no_answer", "version", "build", "busy", "later", "udp", "udp_host", "bad_setup", "protocol", "bad_address",
    "ipv6", "port_tcp_busy", "port_udp_busy", "game_failed",
))
# Reason keys inside `result` and `verdict` (PLAYBYIP_PROTOCOL.md 3.6); anything else is "other".
RESULT_REASONS = frozenset((
    "desync", "too_short", "disputed", "crash", "early_quit", "quit", "disconnect", "connection", "no_report",
    "both_left", "timeout", "no_result", "peer_quit", "peer_timeout", "peer_lost", "peer_stalled",
    "peer_restarted", "load_timeout", "peer_load_timeout", "other",
))
REFUSE_REASONS = ("version", "build", "busy", "later", "udp")
LEAVE_REASONS = ("left", "closed", "bad_setup", "timeout", "restart", "error")
SOURCES = ("game", "quit", "disconnect", "crash")
STATUSES = ("confirmed", "void", "forfeit", "onesided")
AGAIN_STATES = ("offered", "accepted", "declined", "expired")
MESSAGES = ("hello", "welcome", "refuse", "open", "udp", "start", "ready", "result", "verdict", "rematch",
            "again", "leave", "ping", "pong")

# The friend-challenge Auto curve of the lobby server (server/lobby.py _challenge_auto_delay): one frame, one more
# above each threshold. A test compares this copy with the server's function.
AUTO_DELAY_STEPS_MS = (60, 100, 150, 200, 250, 300, 350)

SEED_MAX = 0xFFFFFFFF
DELAY_MAX = 10
INPUT_DELAY_MAX = 8
ROUNDS_MIN, ROUNDS_MAX = 1, 5
TIME_MIN, TIME_MAX = 1577836800, 4102444800      # 2020-01-01 .. 2100-01-01
RTT_MAX = 5000.0
SCORE_MAX = 9
COUNT_MAX = 10_000_000                           # desync and frames
WINDOW_MAX = 60
PING_MAX = 2147483647
NAME_MAX = 32
CAPS_MAX = 16

_A = re.ASCII
BUILD_RE = re.compile(r"[0-9A-Za-z._-]{1,64}", _A)
CHAR_RE = re.compile(r"[a-z0-9_]{1,24}", _A)
CAP_RE = re.compile(r"[a-z_]{1,24}", _A)
TAG_RE = re.compile(r"[0-9a-f]{16}", _A)
SESSION_RE = re.compile(r"[0-9a-f]{8}", _A)
MATCH_RE = re.compile(r"ip-([0-9a-f]{8})-([0-9]{1,4})", _A)
KEY_RE = re.compile(r"[0-9a-f]{32}", _A)
HASH_RE = re.compile(r"[0-9a-fA-F]{1,64}", _A)
REASON_RE = re.compile(r"[a-z_]{1,32}", _A)
_PORT_RE = re.compile(r"[0-9]{1,5}", _A)
_IPV4_RE = re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.(?:0|[1-9][0-9]{0,2})){3}", _A)   # no leading zeros
_EXIT_RE = re.compile(r"exit -?[0-9]+", _A)
_NO_HOST = tuple(ipaddress.IPv4Network(n) for n in ("0.0.0.0/8", "224.0.0.0/4", "240.0.0.0/4"))
_ADDRESS_MAX = 64


class DirectError(Exception):
    """A Play by IP step failed. `reason` is a key of REASONS; `params` holds numbers and validated strings the
    window may put into its sentence (never raw text from the other PC)."""

    def __init__(self, reason, **params):
        if reason not in REASONS:
            raise ValueError(f"unknown Play by IP reason {reason!r}")
        super().__init__(reason)
        self.reason = reason
        self.params = params


# ---------------------------------------------------------------------------- settings from the environment

def _env_int(name, lo, hi, default, env=None):
    value = (os.environ if env is None else env).get(name)
    if isinstance(value, str):
        value = value.strip()
        if _PORT_RE.fullmatch(value) and lo <= int(value) <= hi:
            return int(value)
    return default


def tcp_port(env=None):
    """The host's setup port: T5_DIRECT_TCP (1..65535) or TCP_PORT."""
    return _env_int("T5_DIRECT_TCP", 1, 65535, TCP_PORT, env)


def udp_port(env=None):
    """The host's game port: T5_DIRECT_UDP (1..65535) or UDP_PORT."""
    return _env_int("T5_DIRECT_UDP", 1, 65535, UDP_PORT, env)


def rounds(env=None):
    """Rounds to win a match the host sets up: T5_DIRECT_ROUNDS (1..5) or 3, the lobby's default."""
    return _env_int("T5_DIRECT_ROUNDS", ROUNDS_MIN, ROUNDS_MAX, DEFAULT_ROUNDS, env)


# ---------------------------------------------------------------------------- the address the joiner types

def _looks_ipv6(text):
    inner = text
    if inner.startswith("["):
        end = inner.find("]")
        inner = inner[1:end] if end > 0 else inner[1:]
    inner = inner.split("%", 1)[0]
    try:
        ipaddress.IPv6Address(inner)
        return True
    except ValueError:
        return False


def parse_address(text, default_port=None):
    """The host's address as the joiner typed it: "a.b.c.d" or "a.b.c.d:port" -> (ip, port).

    Only IPv4 literals: host names, IPv6, 0.0.0.0/8, multicast (224.0.0.0/4), 240.0.0.0/4 (broadcast
    included), octets with leading zeros and port 0 are refused (DirectError "bad_address" or "ipv6").
    Loopback and private addresses are allowed. Spaces around the text are ignored."""
    port = tcp_port() if default_port is None else default_port
    if not isinstance(text, str):
        raise DirectError("bad_address")
    text = text.strip()
    if not text or len(text) > _ADDRESS_MAX:
        raise DirectError("bad_address")
    if text.count(":") >= 2 or text.startswith("["):
        raise DirectError("ipv6" if _looks_ipv6(text) else "bad_address")
    host = text
    if ":" in text:
        host, _, port_text = text.partition(":")
        if not _PORT_RE.fullmatch(port_text):
            raise DirectError("bad_address")
        port = int(port_text)
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise DirectError("bad_address")
    if not _IPV4_RE.fullmatch(host):
        raise DirectError("bad_address")
    try:
        ip = ipaddress.IPv4Address(host)
    except ValueError:
        raise DirectError("bad_address") from None
    if any(ip in net for net in _NO_HOST):
        raise DirectError("bad_address")
    return str(ip), port


# ---------------------------------------------------------------------------- framing

def encode(msg):
    """One protocol line (ASCII JSON + newline). ValueError when it would be too long or holds a non-finite
    number: that is a bug of ours, never something the other PC caused."""
    if not isinstance(msg, dict) or msg.get("t") not in MESSAGES:
        raise ValueError("not a Play by IP message")
    data = (json.dumps(msg, ensure_ascii=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
    if len(data) > MAX_LINE:
        raise ValueError(f"Play by IP line of {len(data)} bytes")
    return data


def _no_constant(name):
    raise ValueError(f"non-finite number {name}")


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def _all_finite(obj):
    """True when no float anywhere in obj (dicts and lists walked without recursion) is NaN or infinite."""
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, float):
            if not math.isfinite(cur):
                return False
        elif isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return True


def decode(line):
    """One received line (bytes, with or without its newline) -> the message dict, or DirectError("protocol"):
    too long, not UTF-8, not JSON, not an object, no known "t", a duplicate key, or a number that is not
    finite anywhere in the object (NaN, Infinity, 1e999)."""
    if not isinstance(line, (bytes, bytearray)):
        raise DirectError("protocol")
    if len(line) > MAX_LINE:
        raise DirectError("protocol")
    body = bytes(line)
    if body.endswith(b"\n"):
        body = body[:-1]
    if body.endswith(b"\r"):
        body = body[:-1]
    if b"\n" in body:
        raise DirectError("protocol")
    try:
        text = body.decode("utf-8")
        msg = json.loads(text, object_pairs_hook=_pairs, parse_constant=_no_constant)
    except (UnicodeDecodeError, ValueError, RecursionError, OverflowError, TypeError):
        raise DirectError("protocol") from None
    if not isinstance(msg, dict) or msg.get("t") not in MESSAGES or not _all_finite(msg):
        raise DirectError("protocol")
    return msg


class LineReader:
    """Splits a byte stream into messages. feed() returns the complete messages of the data so far; a line
    over MAX_LINE (also while it is still incomplete) or a bad line raises DirectError("protocol"), and so
    does every later feed(). `pending` is the number of bytes of an incomplete line."""

    def __init__(self):
        self._buf = bytearray()
        self._broken = False

    @property
    def pending(self):
        return len(self._buf)

    def feed(self, data):
        if self._broken:
            raise DirectError("protocol")
        out = []
        try:
            self._buf += data
            while True:
                nl = self._buf.find(b"\n")
                if nl < 0:
                    if len(self._buf) >= MAX_LINE:       # MAX_LINE bytes and still no newline: too long
                        raise DirectError("protocol")
                    return out
                line = bytes(self._buf[:nl + 1])
                del self._buf[:nl + 1]
                out.append(decode(line))
        except (DirectError, TypeError):
            self._broken = True
            self._buf = bytearray()
            raise DirectError("protocol") from None


# ---------------------------------------------------------------------------- small checks

def _need(msg, kind):
    if not isinstance(msg, dict) or msg.get("t") != kind:
        raise DirectError("protocol")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _int(msg, key, lo, hi, reason):
    value = msg.get(key)
    if not _is_int(value) or not lo <= value <= hi:
        raise DirectError(reason)
    return value


def _bool(msg, key, reason):
    value = msg.get(key)
    if not isinstance(value, bool):
        raise DirectError(reason)
    return value


def _number(msg, key, lo, hi, reason):
    value = msg.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DirectError(reason)
    value = float(value)
    if not math.isfinite(value) or not lo <= value <= hi:
        raise DirectError(reason)
    return value


def _text(msg, key, regex, reason):
    value = msg.get(key)
    if not isinstance(value, str) or not regex.fullmatch(value):
        raise DirectError(reason)
    return value


def _clean_name(value):
    """A nickname from the other PC: proto.valid_name() or "" (never an error)."""
    if isinstance(value, str) and len(value) <= NAME_MAX and proto.valid_name(value):
        return value
    return ""


def _caps(value):
    """Caps from the other PC: a list of at most CAPS_MAX short words; the known ones, in KNOWN_CAPS order."""
    if not isinstance(value, list) or len(value) > CAPS_MAX:
        raise DirectError("protocol")
    for cap in value:
        if not isinstance(cap, str) or not CAP_RE.fullmatch(cap):
            raise DirectError("protocol")
    return tuple(cap for cap in KNOWN_CAPS if cap in value)


def _own_caps(caps):
    return tuple(cap for cap in KNOWN_CAPS if cap in (caps or ()))


def _table(table):
    if table is None:
        from . import fighters
        table = fighters.table()
    return table


def _fighter_key(table, key):
    """The table's own key for fighter `key`, or None ("random", unknown, not a string)."""
    if not isinstance(key, str) or not CHAR_RE.fullmatch(key) or key == "random":
        return None
    row = table.fighter(key)
    return row["key"] if row else None


def _stage_key(table, key):
    if not isinstance(key, str) or not CHAR_RE.fullmatch(key) or key == "random":
        return None
    row = table.stage(key)
    return row["key"] if row else None


def _score(value, reason):
    if value is None:
        return None
    if (isinstance(value, list) and len(value) == 2
            and all(_is_int(v) and 0 <= v <= SCORE_MAX for v in value)):
        return [value[0], value[1]]
    raise DirectError(reason)


def _winner(value, reason):
    if value is None or (_is_int(value) and value in (0, 1)):
        return value
    raise DirectError(reason)


def _reason_key(value, reason):
    if value is None:
        return None
    if not isinstance(value, str) or not REASON_RE.fullmatch(value):
        raise DirectError(reason)
    return value if value in RESULT_REASONS else "other"


def _match_form(value, reason):
    if not isinstance(value, str):
        raise DirectError(reason)
    m = MATCH_RE.fullmatch(value)
    if not m or not proto.valid_match_id(value) or int(m.group(2)) < 1:
        raise DirectError(reason)
    return value


# ---------------------------------------------------------------------------- match ids, names, delay

def new_session():
    """The fixed part of a link's match ids: 8 random hex digits."""
    return secrets.token_hex(4)


def match_id(session, n):
    """ip-<session>-<n>; n counts the link's matches from 1."""
    if not isinstance(session, str) or not SESSION_RE.fullmatch(session):
        raise ValueError("bad session")
    if not _is_int(n) or not 1 <= n <= 9999:
        raise ValueError("bad match number")
    return f"ip-{session}-{n}"


def split_match(mid):
    """(session, n) of a well-formed match id, else DirectError("protocol")."""
    _match_form(mid, "protocol")
    m = MATCH_RE.fullmatch(mid)
    return m.group(1), int(m.group(2))


def fallback_name(slot):
    """The name used where a player's nickname is not valid: "Player 1" (host) / "Player 2" (joiner)."""
    return "Player 1" if slot == 0 else "Player 2"


def auto_input_delay(rtt_ms):
    """Rollback input delay for both PCs from the round trip (ms): one frame, one more above each of 60, 100, 150,
    200, 250, 300 and 350 ms (thresholds strict). None for an unknown round trip. A copy of the lobby server's
    friend-challenge Auto curve (server/lobby.py _challenge_auto_delay)."""
    if isinstance(rtt_ms, bool) or not isinstance(rtt_ms, (int, float)) or not math.isfinite(rtt_ms) or rtt_ms < 0:
        return None
    return 1 + sum(rtt_ms > ms for ms in AUTO_DELAY_STEPS_MS)


# ---------------------------------------------------------------------------- the setup of a match

@dataclasses.dataclass(frozen=True)
class Setup:
    """One match's values as the host decided them. A continued match (play again) carries only match, time,
    fight and names on the wire; merge_continue() takes the rest from the link's first match."""
    match: str
    cont: bool
    time: int
    fight: dict
    names: tuple
    key: str = ""
    seed: int = 0
    delay: int = 0
    input_delay: object = None       # int 0..8, or None = each game uses its player's own setting
    rounds: int = DEFAULT_ROUNDS
    rtt_ms: float = 0.0
    jitter_ms: float = 0.0

    @property
    def session(self):
        return split_match(self.match)[0]

    @property
    def number(self):
        return split_match(self.match)[1]


def _rand_bits(rng, bits):
    fn = getattr(rng, "randbits", None) or getattr(rng, "getrandbits")
    return fn(bits)


def _ms(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("round trip must be a finite number")
    return round(min(RTT_MAX, max(0.0, float(value))), 1)


def make_setup(session, n, table, host_char, join_char, names, caps, rtt_ms=0.0, jitter_ms=0.0, cont=False,
               now=None, rng=secrets, win_rounds=None, first=None):
    """The host's setup of match `n` of link `session`.

    host_char / join_char: the players' fighter keys or "random" (anything not in the table counts as random);
    random fighters and the stage (the full pool, Tekken 5 stages included) are drawn with table.resolve from a
    fresh random number. names: (P1, P2); an invalid one becomes fallback_name(slot). caps: the caps BOTH sides
    sent (pick -> fight.pick 30, skip_intro -> fight.skip_intro). The lockstep delay is proto.suggest_delay of the
    measured round trip; the rollback input delay is auto_input_delay capped by it. win_rounds: 1..5 (default
    T5_DIRECT_ROUNDS). For a continued match (cont) give `first`, the link's first Setup: its key, seed, delays,
    rounds and round trip stay."""
    table = _table(table)
    mid = match_id(session, n)
    caps = _own_caps(caps)
    draw = _rand_bits(rng, 32)
    # only fighters a player can pick (no boss, no unverified one: the lobby refuses them too); others are random
    pickable = {x["key"] for x in table.selectable()}
    p1 = _fighter_key(table, host_char)
    p2 = _fighter_key(table, join_char)
    p1 = p1 if p1 in pickable else "random"
    p2 = p2 if p2 in pickable else "random"
    p1, p2, stage = table.resolve(p1, p2, "random", draw, old_stages=True)
    fight = {"p1": p1, "p2": p2, "stage": stage, "pick": 30 if "pick" in caps else 0,
             "skip_intro": "skip_intro" in caps}
    names = tuple(names or ())
    names = tuple(names[slot] if slot < len(names) and _clean_name(names[slot]) else fallback_name(slot)
                  for slot in (0, 1))
    clock = int(time.time() if now is None else now)
    clock = max(TIME_MIN, min(TIME_MAX, clock))
    if cont:
        if first is None:
            return Setup(match=mid, cont=True, time=clock, fight=fight, names=names)
        return dataclasses.replace(first, match=mid, cont=True, time=clock, fight=fight, names=names)
    rtt = _ms(rtt_ms)
    jitter = _ms(jitter_ms)
    delay = max(0, min(DELAY_MAX, proto.suggest_delay(rtt, jitter)))
    input_delay = min(delay, auto_input_delay(rtt))
    if win_rounds is None:
        win_rounds = rounds()
    if not _is_int(win_rounds) or not ROUNDS_MIN <= win_rounds <= ROUNDS_MAX:
        raise ValueError("rounds must be 1..5")
    key = f"{_rand_bits(rng, 128):032x}"
    seed = _rand_bits(rng, 32)
    return Setup(match=mid, cont=False, time=clock, fight=fight, names=names, key=key, seed=seed, delay=delay,
                 input_delay=input_delay, rounds=win_rounds, rtt_ms=rtt, jitter_ms=jitter)


def merge_continue(first, cont):
    """The full setup of a continued match: `cont`'s match, time, fight and names, the rest from `first`."""
    return dataclasses.replace(first, match=cont.match, cont=True, time=cont.time, fight=dict(cont.fight),
                               names=tuple(cont.names))


# ---------------------------------------------------------------------------- handshake

def hello(build, name, char, caps):
    """J -> H: the first line. name: the player's nickname ("" when not valid); char: a fighter key or random."""
    if not isinstance(build, str) or not BUILD_RE.fullmatch(build):
        raise ValueError("bad build id")
    return {"t": "hello", "proto": PROTO, "v": VERSION, "build": build, "name": _clean_name(name),
            "char": char if isinstance(char, str) and CHAR_RE.fullmatch(char) else "random",
            "caps": list(_own_caps(caps))}


def check_hello(msg, build=None, table=None):
    """The host's check of a first line -> {"build", "name", "char", "caps"}.

    DirectError "protocol" (close without an answer): not a well-formed hello for t5dr-direct; "version": another
    protocol version (answer refuse version); "build": another build than `build` (answer refuse build)."""
    if not isinstance(msg, dict) or msg.get("t") != "hello" or msg.get("proto") != PROTO:
        raise DirectError("protocol")
    v = msg.get("v")
    if not _is_int(v):
        raise DirectError("protocol")
    if v != VERSION:
        raise DirectError("version")
    peer_build = _text(msg, "build", BUILD_RE, "protocol")
    caps = _caps(msg.get("caps"))
    if build is not None and peer_build != build:
        raise DirectError("build")
    char = _fighter_key(_table(table), msg.get("char"))
    if char is not None and char not in {x["key"] for x in _table(table).selectable()}:
        char = None
    return {"build": peer_build, "name": _clean_name(msg.get("name")), "char": char or "random", "caps": caps}


def welcome(build, name, caps):
    """H -> J: the hello was accepted."""
    if not isinstance(build, str) or not BUILD_RE.fullmatch(build):
        raise ValueError("bad build id")
    return {"t": "welcome", "v": VERSION, "build": build, "name": _clean_name(name), "caps": list(_own_caps(caps))}


def check_welcome(msg, build):
    """The joiner's check of the host's welcome -> {"build", "name", "caps"} (DirectError protocol / version /
    build)."""
    _need(msg, "welcome")
    v = msg.get("v")
    if not _is_int(v):
        raise DirectError("protocol")
    if v != VERSION:
        raise DirectError("version")
    peer_build = _text(msg, "build", BUILD_RE, "protocol")
    caps = _caps(msg.get("caps"))
    if peer_build != build:
        raise DirectError("build")
    return {"build": peer_build, "name": _clean_name(msg.get("name")), "caps": caps}


def refuse(reason):
    if reason not in REFUSE_REASONS:
        raise ValueError(f"bad refuse reason {reason!r}")
    return {"t": "refuse", "reason": reason}


def check_refuse(msg):
    """The refusal's reason (a key of REFUSE_REASONS); anything else counts as "no_answer"."""
    _need(msg, "refuse")
    reason = msg.get("reason")
    return reason if isinstance(reason, str) and reason in REFUSE_REASONS else "no_answer"


# ---------------------------------------------------------------------------- UDP opening

def open_msg(tag, udp, udp_ext=None):
    """H -> J: the punch tag (8 bytes) and the host's UDP port; udp_ext when the router mapped another one."""
    if not isinstance(tag, (bytes, bytearray)) or len(tag) != 8:
        raise ValueError("the tag is 8 bytes")
    for port in (udp,) + (() if udp_ext is None else (udp_ext,)):
        if not _is_int(port) or not 1 <= port <= 65535:
            raise ValueError("bad UDP port")
    msg = {"t": "open", "tag": bytes(tag).hex(), "udp": udp}
    if udp_ext is not None and udp_ext != udp:
        msg["udp_ext"] = udp_ext
    return msg


def check_open(msg):
    """-> (tag bytes, [udp, udp_ext]) with udp_ext only when present and different (DirectError protocol)."""
    _need(msg, "open")
    tag = bytes.fromhex(_text(msg, "tag", TAG_RE, "protocol"))
    ports = [_int(msg, "udp", 1, 65535, "protocol")]
    if "udp_ext" in msg:
        ext = _int(msg, "udp_ext", 1, 65535, "protocol")
        if ext not in ports:
            ports.append(ext)
    return tag, ports


def udp_msg(ok):
    return {"t": "udp", "ok": bool(ok)}


def check_udp(msg):
    _need(msg, "udp")
    return _bool(msg, "ok", "protocol")


# ---------------------------------------------------------------------------- start of a match

def start(setup):
    """H -> J: the setup of a match (a continued one carries only what changes)."""
    msg = {"t": "start", "continue": bool(setup.cont), "match": setup.match, "time": setup.time,
           "fight": {"p1": setup.fight["p1"], "p2": setup.fight["p2"], "stage": setup.fight["stage"],
                     "pick": setup.fight["pick"], "skip_intro": bool(setup.fight["skip_intro"])},
           "names": list(setup.names)}
    if not setup.cont:
        msg.update(key=setup.key, seed=setup.seed, delay=setup.delay, input_delay=setup.input_delay,
                   rounds=setup.rounds, rtt=setup.rtt_ms, jitter=setup.jitter_ms)
    return msg


def check_start(msg, table, own_caps, session=None, last_n=0, may_continue=False):
    """The joiner's check of the host's start -> Setup.

    session: the link's 8 hex (None before the first start: taken from this one); last_n: the number of the last
    match (a new one must be larger); may_continue: a continued start is expected (a confirmed verdict, an own yes
    vote with keep, again accepted). DirectError "bad_setup" for any field out of its rules (answer leave
    bad_setup); "restart" for a continued start that is not expected (answer leave restart); "protocol" when it is
    not a start message at all. A continued Setup has only match, time, fight and names: see merge_continue()."""
    _need(msg, "start")
    table = _table(table)
    own = _own_caps(own_caps)
    cont = _bool(msg, "continue", "bad_setup")
    mid = _match_form(msg.get("match"), "bad_setup")
    m = MATCH_RE.fullmatch(mid)
    if session is not None and m.group(1) != session:
        raise DirectError("bad_setup")
    if int(m.group(2)) <= last_n:
        raise DirectError("bad_setup")
    if cont and not may_continue:
        raise DirectError("restart")
    if not cont and (last_n > 0 or may_continue):
        raise DirectError("bad_setup")          # one game session per link: a second first start is wrong
    clock = _int(msg, "time", TIME_MIN, TIME_MAX, "bad_setup")
    fight = msg.get("fight")
    if not isinstance(fight, dict):
        raise DirectError("bad_setup")
    p1 = _fighter_key(table, fight.get("p1"))
    p2 = _fighter_key(table, fight.get("p2"))
    stage = _stage_key(table, fight.get("stage"))
    if p1 is None or p2 is None or stage is None:
        raise DirectError("bad_setup")
    pickable = {x["key"] for x in table.selectable()}
    if p1 not in pickable or p2 not in pickable:
        raise DirectError("bad_setup")          # (a boss or unverified fighter: an honest host never draws one)
    pick = fight.get("pick")
    if not _is_int(pick) or pick not in (0, 30) or (pick == 30 and "pick" not in own):
        raise DirectError("bad_setup")
    skip = fight.get("skip_intro")
    if not isinstance(skip, bool) or (skip and "skip_intro" not in own):
        raise DirectError("bad_setup")
    names = msg.get("names")
    if (not isinstance(names, list) or len(names) != 2
            or not all(isinstance(x, str) and len(x) <= NAME_MAX and proto.valid_name(x) for x in names)):
        raise DirectError("bad_setup")
    clean = dict(match=mid, cont=cont, time=clock, names=(names[0], names[1]),
                 fight={"p1": p1, "p2": p2, "stage": stage, "pick": pick, "skip_intro": skip})
    if cont:
        return Setup(**clean)
    key = _text(msg, "key", KEY_RE, "bad_setup")
    seed = _int(msg, "seed", 0, SEED_MAX, "bad_setup")
    delay = _int(msg, "delay", 0, DELAY_MAX, "bad_setup")
    input_delay = msg.get("input_delay")
    if input_delay is not None and (not _is_int(input_delay) or not 0 <= input_delay <= INPUT_DELAY_MAX
                                    or input_delay > delay):
        raise DirectError("bad_setup")
    if "input_delay" not in msg:
        raise DirectError("bad_setup")
    win_rounds = _int(msg, "rounds", ROUNDS_MIN, ROUNDS_MAX, "bad_setup")
    rtt = _number(msg, "rtt", 0.0, RTT_MAX, "bad_setup")
    jitter = _number(msg, "jitter", 0.0, RTT_MAX, "bad_setup")
    return Setup(key=key, seed=seed, delay=delay, input_delay=input_delay, rounds=win_rounds, rtt_ms=rtt,
                 jitter_ms=jitter, **clean)


def ready(match):
    return {"t": "ready", "match": match}


def check_ready(msg, match):
    """The host's check of the joiner's ready for the start with match id `match` (DirectError protocol)."""
    _need(msg, "ready")
    if not isinstance(msg.get("match"), str) or msg.get("match") != match:
        raise DirectError("protocol")


# ---------------------------------------------------------------------------- results and the verdict

def clean_report(winner, score, source="game", desync=0, hash=None, frames=None, reason=None):  # noqa: A002
    """What MatchDriver._report passes to client.report_result -> the wire form of a report.

    score: None or two small ints; desync: the count of mismatching frames (a bool counts as 1 / 0); hash: hex
    in lower case or None; frames: a count or None; reason: a key of RESULT_REASONS, "exit <code>" (a crashed game)
    becomes "crash", any other text "other"; source "manual" (the player's own answer) counts as "game", any
    other unknown source as "disconnect"."""
    if not (_is_int(winner) and winner in (0, 1)):
        winner = None
    if not (isinstance(score, (list, tuple)) and len(score) == 2
            and all(_is_int(v) and 0 <= v <= SCORE_MAX for v in score)):
        score = None
    else:
        score = [score[0], score[1]]
    if source not in SOURCES:
        source = "game" if source == "manual" else "disconnect"
    if isinstance(desync, bool):
        desync = 1 if desync else 0
    elif _is_int(desync):
        desync = max(0, min(COUNT_MAX, desync))
    elif isinstance(desync, float) and math.isfinite(desync):
        desync = max(0, min(COUNT_MAX, int(desync)))
    else:
        desync = 0
    hash = hash.lower() if isinstance(hash, str) and HASH_RE.fullmatch(hash) else None  # noqa: A001
    frames = frames if _is_int(frames) and 0 <= frames <= COUNT_MAX else None
    if reason is not None:
        if isinstance(reason, str) and _EXIT_RE.fullmatch(reason.strip()):
            reason = "crash"
        elif not (isinstance(reason, str) and reason in RESULT_REASONS):
            reason = "other"
    return {"winner": winner, "score": score, "source": source, "desync": desync, "hash": hash,
            "frames": frames, "reason": reason}


_MISSING = object()


def result(match, report):
    """J -> H: the joiner's own game's report of match `match` (a dict as clean_report makes it)."""
    rep = clean_report(**{k: report.get(k) for k in ("winner", "score", "source", "desync", "hash", "frames",
                                                      "reason")})
    return dict({"t": "result", "match": match}, **rep)


def check_result(msg):
    """The host's check of a result -> the clean report with "match" (the match id in its form only: whether it
    is the current match is the caller's question). DirectError "protocol" for anything out of the rules."""
    _need(msg, "result")
    for key in ("match", "winner", "score", "source", "desync", "hash", "frames", "reason"):
        if msg.get(key, _MISSING) is _MISSING:
            raise DirectError("protocol")
    mid = _match_form(msg["match"], "protocol")
    source = msg["source"]
    if not isinstance(source, str) or source not in SOURCES:
        raise DirectError("protocol")
    peer_hash = msg["hash"]
    if peer_hash is not None and (not isinstance(peer_hash, str) or not HASH_RE.fullmatch(peer_hash)):
        raise DirectError("protocol")
    frames = msg["frames"]
    if frames is not None and not (_is_int(frames) and 0 <= frames <= COUNT_MAX):
        raise DirectError("protocol")
    return {"match": mid, "winner": _winner(msg["winner"], "protocol"), "score": _score(msg["score"], "protocol"),
            "source": source, "desync": _int(msg, "desync", 0, COUNT_MAX, "protocol"),
            "hash": peer_hash.lower() if peer_hash is not None else None, "frames": frames,
            "reason": _reason_key(msg["reason"], "protocol")}


def _quit(report):
    return report is not None and report.get("source") in ("quit", "crash")


def judge(host_report, join_report, left=None):
    """The host's verdict on one match from the two clean reports (None = no report in time); left: the slot of a
    peer whose launcher left before reporting, or None. -> {"status", "winner", "score", "reason", "again"}.

    First rule that fits: (1) a quit or crashed game or a peer that left -> forfeit for the other slot, reason
    quit (both sides gone -> void, both_left); (2) a desync count above 0, or two different hashes -> void,
    desync; (3) a disconnect -> void, connection; (4) both from the game: equal winner and score -> confirmed,
    else void, disputed; (5) one report only -> onesided with its winner and score (reason no_report). Play
    again is offered after a confirmed match only."""
    reports = (host_report, join_report)
    gone = {slot for slot in (0, 1) if _quit(reports[slot])}
    if left in (0, 1):
        gone.add(left)
    if len(gone) == 2:
        return _verdict("void", None, None, "both_left")
    if gone:
        return _verdict("forfeit", 1 - gone.pop(), None, "quit")
    present = [r for r in reports if r is not None]
    if not present:
        return _verdict("void", None, None, "no_report")
    hashes = [r.get("hash") for r in present if r.get("hash")]
    if any((r.get("desync") or 0) > 0 for r in present) or (len(hashes) == 2 and hashes[0] != hashes[1]):
        return _verdict("void", None, None, "desync")
    if any(r.get("source") == "disconnect" for r in present):
        return _verdict("void", None, None, "connection")
    if len(present) == 2:
        a, b = present
        if a.get("winner") == b.get("winner") and a.get("score") == b.get("score"):
            return _verdict("confirmed", a.get("winner"), a.get("score"), None)
        return _verdict("void", None, None, "disputed")
    only = present[0]
    return _verdict("onesided", only.get("winner"), only.get("score"), "no_report")


def _verdict(status, winner, score, reason):
    return {"status": status, "winner": winner, "score": list(score) if score is not None else None,
            "reason": reason, "again": status == "confirmed"}


def verdict(match, v, window, ui):
    """H -> J: the host's verdict `v` (as judge() makes it). window: the play-again window in seconds (sent as 0
    when play again is not offered); ui: both games ask the play-again question themselves."""
    again_ok = bool(v.get("again")) and v.get("status") == "confirmed"
    window = int(window) if again_ok else 0
    if not 0 <= window <= WINDOW_MAX:
        raise ValueError("bad play-again window")
    return {"t": "verdict", "match": match, "status": v["status"], "winner": v.get("winner"),
            "score": v.get("score"), "reason": v.get("reason"), "again": again_ok, "window": window,
            "ui": bool(ui) and again_ok}


def check_verdict(msg, match, own_caps):
    """The joiner's check of the host's verdict for match `match` -> {"match", "status", "winner", "score",
    "reason", "again", "window", "ui"} (DirectError protocol)."""
    _need(msg, "verdict")
    if not isinstance(msg.get("match"), str) or msg.get("match") != match:
        raise DirectError("protocol")
    status = msg.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise DirectError("protocol")
    for key in ("winner", "score", "reason"):
        if key not in msg:
            raise DirectError("protocol")
    winner = _winner(msg["winner"], "protocol")
    score = _score(msg["score"], "protocol")
    reason = _reason_key(msg["reason"], "protocol")
    again_raw = msg.get("again")
    ui_raw = msg.get("ui")
    if not isinstance(again_raw, bool) or not isinstance(ui_raw, bool):
        raise DirectError("protocol")
    window = _int(msg, "window", 0, WINDOW_MAX, "protocol")
    again_ok = again_raw and status == "confirmed"
    return {"match": match, "status": status, "winner": winner, "score": score, "reason": reason,
            "again": again_ok, "window": window if again_ok else 0,
            "ui": ui_raw and again_ok and "ingame_ui" in _own_caps(own_caps)}


# ---------------------------------------------------------------------------- play again, leave, keepalive

def rematch(match, accept, keep):
    """J -> H: the joiner's vote on the judged match (accept: play again; keep: my game can go on)."""
    return {"t": "rematch", "match": match, "accept": bool(accept), "keep": bool(keep)}


def check_rematch(msg):
    """-> (match id, accept, keep). Whether the id is the judged match is the caller's question."""
    _need(msg, "rematch")
    mid = _match_form(msg.get("match"), "protocol")
    return mid, _bool(msg, "accept", "protocol"), _bool(msg, "keep", "protocol")


def again(match, state):
    """H -> J: what the votes did (offered, accepted, declined, expired)."""
    if state not in AGAIN_STATES:
        raise ValueError(f"bad again state {state!r}")
    return {"t": "again", "match": match, "state": state}


def check_again(msg, match):
    _need(msg, "again")
    if not isinstance(msg.get("match"), str) or msg.get("match") != match:
        raise DirectError("protocol")
    state = msg.get("state")
    if not isinstance(state, str) or state not in AGAIN_STATES:
        raise DirectError("protocol")
    return state


def leave(reason):
    if reason not in LEAVE_REASONS:
        raise ValueError(f"bad leave reason {reason!r}")
    return {"t": "leave", "reason": reason}


def check_leave(msg):
    """The other side ends the session: its reason (a key of LEAVE_REASONS; anything else counts as "left")."""
    _need(msg, "leave")
    reason = msg.get("reason")
    return reason if isinstance(reason, str) and reason in LEAVE_REASONS else "left"


def ping(n):
    if not _is_int(n) or not 0 <= n <= PING_MAX:
        raise ValueError("bad ping number")
    return {"t": "ping", "n": n}


def pong(n):
    if not _is_int(n) or not 0 <= n <= PING_MAX:
        raise ValueError("bad ping number")
    return {"t": "pong", "n": n}


def check_ping(msg):
    """The number of a ping or a pong (DirectError protocol)."""
    if not isinstance(msg, dict) or msg.get("t") not in ("ping", "pong"):
        raise DirectError("protocol")
    return _int(msg, "n", 0, PING_MAX, "protocol")
