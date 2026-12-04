"""Direct match between two PCs without the lobby server ("play by IP").

The two launchers talk over one TCP connection (the setup, JSON lines) and then start their games with the
same netplay variables a lobby match hands over (docs/ONLINE.md "Handover to the game"). Each game's peer is
the other PC's UDP endpoint. No account, no server, casual only: the result is not reported anywhere.

Flow (host listens, joiner connects):
  joiner -> host   {"t": "join", "v": 1, "build": ID, "udp": PORT, "name": NAME}
  host   -> joiner {"t": "refuse", "reason": "build_mismatch" | "version"}   (then close), or
  host   -> joiner {"t": "ping", "n": N}   joiner -> host {"t": "pong", "n": N}   (RTT probe, repeated)
  host   -> joiner {"t": "setup", "seed", "delay", "rounds", "udp": PORT, "name", "fight", "start_time"}
  joiner -> host   {"t": "ok"}
Both sides then build their game environment with game_env() and start the game. The host decides the
seed, the input delay (proto.suggest_delay of the measured round trip), the fight and the shared clock.
The netplay build check (T5_NET_BUILD) is the same id on both sides.
"""
import json
import random
import socket
import time

from . import proto

PROTOCOL = 1
DEFAULT_PORT = 7810          # TCP setup and UDP netplay both use the host's port; the host forwards it
DEFAULT_TIMEOUT = 20         # T5_NET_TIMEOUT: seconds a peer may be silent before the match ends
MAX_LINE = 4096
PINGS = 5


class SetupError(Exception):
    """The direct setup failed; `reason` is a short key the launcher names (refuse, timeout, ...)."""

    def __init__(self, reason, detail=""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def _send(f, obj):
    f.write((json.dumps(obj, separators=(",", ":")) + "\n").encode("utf-8"))
    f.flush()


def _recv(f):
    # The socket's timeout (set by the caller) applies to this read; a silent peer raises socket.timeout.
    try:
        line = f.readline(MAX_LINE + 1)
    except socket.timeout:
        raise SetupError("timeout", "the other side stopped answering") from None
    if not line:
        raise SetupError("closed", "the other side closed the connection")
    if len(line) > MAX_LINE:
        raise SetupError("protocol", "a setup line is too long")
    try:
        msg = json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SetupError("protocol", str(e)) from None
    if not isinstance(msg, dict) or "t" not in msg:
        raise SetupError("protocol", "not a setup message")
    return msg


def _port_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 65535


def listen(port=DEFAULT_PORT, host=""):
    """The host's listening socket (port 0 picks a free one; read it back with getsockname())."""
    return socket.create_server((host, port), reuse_port=False)


def host_setup(server, *, build, udp_port, name, fight=None, rounds=3, accept_timeout=600, setup_timeout=10,
               rng=None, now=None):
    """Host side: wait for one joiner, check the build, measure the round trip, send the setup.

    fight: the T5_FIGHT line for both games (direct fight: fighters, stage, rounds) or None.
    Returns (conn_info dict, joiner dict, setup dict). The caller keeps the returned `peer` address for the game
    and starts its own game with game_env(role="host", ...).
    """
    if not _port_ok(udp_port):
        raise SetupError("protocol", "bad UDP port")
    server.settimeout(accept_timeout)
    try:
        conn, addr = server.accept()
    except socket.timeout:
        raise SetupError("timeout", "nobody joined") from None
    with conn, conn.makefile("rwb", buffering=0) as f:
        conn.settimeout(setup_timeout)
        join = _recv(f)
        if join.get("t") != "join" or join.get("v") != PROTOCOL:
            _send(f, {"t": "refuse", "reason": "version"})
            raise SetupError("version", "the other launcher speaks another setup version")
        if join.get("build") != build:
            _send(f, {"t": "refuse", "reason": "build_mismatch"})
            raise SetupError("build_mismatch", "the other PC has another 1.x build")
        if not _port_ok(join.get("udp")):
            _send(f, {"t": "refuse", "reason": "protocol"})
            raise SetupError("protocol", "the joiner sent no UDP port")
        rtts = []
        for n in range(PINGS):
            t0 = time.perf_counter()
            _send(f, {"t": "ping", "n": n})
            pong = _recv(f)
            if pong.get("t") != "pong" or pong.get("n") != n:
                raise SetupError("protocol", "bad pong")
            rtts.append((time.perf_counter() - t0) * 1000.0)
        rtt = sorted(rtts)[len(rtts) // 2]              # median
        jitter = max(rtts) - min(rtts)
        rng = rng or random.SystemRandom()
        seed = rng.getrandbits(32)
        delay = proto.suggest_delay(rtt, jitter)
        start = int(now if now is not None else time.time())
        setup = {"t": "setup", "seed": seed, "delay": delay, "rounds": int(rounds), "udp": int(udp_port),
                 "name": str(name)[:40], "fight": fight, "start_time": start, "rtt_ms": round(rtt, 1)}
        _send(f, setup)
        ok = _recv(f)
        if ok.get("t") != "ok":
            raise SetupError("protocol", "the joiner did not confirm the setup")
        peer = (addr[0], int(join["udp"]))
        info = {"peer": peer, "rtt_ms": rtt, "jitter_ms": jitter, "name": str(join.get("name", ""))[:40]}
        return info, join, setup


def join_setup(host, port, *, build, udp_port, name, timeout=10):
    """Joiner side: connect to the host, answer the pings, read the setup. Returns the setup dict with the
    host's UDP endpoint in "peer" (host ip, host's udp port)."""
    if not _port_ok(udp_port):
        raise SetupError("protocol", "bad UDP port")
    try:
        conn = socket.create_connection((host, int(port)), timeout=timeout)
    except socket.timeout:
        raise SetupError("timeout", "the host did not answer") from None
    except OSError as e:
        raise SetupError("unreachable", str(e)) from None
    with conn, conn.makefile("rwb", buffering=0) as f:
        conn.settimeout(timeout)
        _send(f, {"t": "join", "v": PROTOCOL, "build": build, "udp": int(udp_port), "name": str(name)[:40]})
        while True:
            msg = _recv(f)
            t = msg.get("t")
            if t == "refuse":
                raise SetupError(str(msg.get("reason", "refused")), "the host refused the match")
            if t == "ping":
                _send(f, {"t": "pong", "n": msg.get("n")})
                continue
            if t == "setup":
                break
            raise SetupError("protocol", f"unexpected {t!r}")
        if not _port_ok(msg.get("udp")) or not isinstance(msg.get("seed"), int):
            raise SetupError("protocol", "bad setup")
        _send(f, {"t": "ok"})
        out = dict(msg)
        out["peer"] = (host, int(msg["udp"]))
        return out


def match_id(setup):
    """A stable id for this direct match (the result file names it; the launcher refuses another)."""
    return f"direct-{int(setup['seed']) & 0xFFFFFFFF:08x}-{int(setup.get('start_time', 0)) & 0xFFFFFFFF:08x}"


def game_env(role, *, my_udp, setup, build, result_file=None, path="direct", casual=True):
    """The game's environment for this side of a direct match (the same keys a lobby match gives)."""
    if role not in ("host", "join"):
        raise ValueError("role must be host or join")
    peer_ip, peer_udp = setup["peer"]
    env = {
        "T5_NET_MODE": role,
        "T5_NET_PORT": str(int(my_udp)),
        "T5_NET_PEER": f"{peer_ip}:{int(peer_udp)}",
        "T5_NET_DELAY": str(int(setup["delay"])),
        "T5_NET_TIMEOUT": str(DEFAULT_TIMEOUT),
        "T5_NET_MATCH": match_id(setup),
        "T5_NET_ROUNDS": str(int(setup.get("rounds", 3))),
        "T5_NET_PATH": path,
        "T5_NET_RTT_MS": f"{float(setup.get('rtt_ms', 0.0)):.1f}",
        "T5_NET_SEED": str(int(setup["seed"])),
        "T5_NET_BUILD": build,
        "T5_NET_UNLOCKS": "closed",
        "T5_NET_CASUAL": "1" if casual else "0",
    }
    if result_file:
        env["T5_NET_RESULT_FILE"] = result_file
    fight = setup.get("fight")
    if fight:
        env["T5_FIGHT"] = fight
        env["T5_NET_START"] = "external"
        if setup.get("start_time"):
            env["PS3_FIXED_TIME"] = str(int(setup["start_time"]))
    return env


def read_result(path, expect_match):
    """The game's result file for this match, or None (missing, unreadable, or another match's)."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("match") != expect_match:
        return None
    return data
