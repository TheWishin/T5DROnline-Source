#!/usr/bin/env python3
"""Stand-in for t5dr.exe: reads the same environment the lobby hands the game, does the
netplay layer's handshake on it, "plays" a match and writes what the real game writes.

    T5_NET_MODE=host|join  T5_NET_PORT=<local port>  T5_NET_PEER=<ip:port>  T5_NET_DELAY=<frames>
    T5_NET_RESULT_FILE     {"winner": 0|1|null, "score": [p1, p2]} at the end of each match
    T5_NET_SEED            shared by both sides: picks the winner the same way on both

Like src/netplay: both bind T5_NET_PORT; the joiner sends HELLO to T5_NET_PEER every
100 ms (the host also calls T5_NET_PEER when given one); the host answers whoever said
hello; the joiner adopts the host's delay. Then both exchange input packets at 60 Hz and
log netplay-style lines ("[netplay] connected", "sync check through frame N: M
mismatching frame(s)", "DESYNC at frame", "frame N: match K over, P1 a - P2 b", "no
input from the peer ... peer lost").

Knobs for tests (all optional):

    T5_STUB_SECONDS   length of one match (default 1)
    T5_STUB_MATCHES   matches in this process (default 1; the real game goes back to
                      character select after a match and can play the next one)
    T5_STUB_GAP       seconds between matches (default 2)
    T5_STUB_WINNER    0 | 1 | draw (default: from T5_NET_SEED)
    T5_STUB_WINNERS   0,1,0: the winner of this process's 1st, 2nd, 3rd ... game (P1 = 0), cycled (ranked sets:
                      2-1 needs a different winner per game; the same list on both sides)
    T5_STUB_DESYNC    1: this side's state hash differs from frame 30 on (both sides log it)
    T5_STUB_DESYNC_AT 1,3: only this process's 1st and 3rd game desync
    T5_STUB_NORESULT  1: the match ends without a result file (status says 0-0, no winner)
    T5_STUB_FAIL_AT   2: T5_STUB_FAIL only in this process's 2nd game (default: every game)
    T5_STUB_FAIL      crash | quit | vanish | lost | close   (close: like the real game's closed window -- result
                      file with "reason": "quit", exit code 7; crash: exit 3 with a [CRASH] line mid-match;
                      quit: exit 0 mid-match, like closing the window; vanish: stop sending
                      mid-match without exiting, the opponent's game loses the peer; lost: like
                      the real game losing its opponent -- result file with "reason", exit 3)
    T5_STUB_FPS       this PC's speed written into the result file ("fps", default 59.9)
    T5_STUB_LINGER    seconds to stay open after the last match (default 0)
    T5_FIGHT_FILE     like direct-fight: before the 2nd, 3rd ... match wait for this file
                      (the next fight), then rename it to .done
    T5_DF_STATUS_FILE like direct-fight: {"state": pick|fight|over|neutral, "match": n, "p1": id, "p2": id}
    T5_STUB_PICKS     "<P1 id>,<P2 id>": what the players "pick in the game" when the fight line has
                      pick=N (in-game select); the status file then says these at "fight"
    T5_CTL_DIR        persistent mode (docs/RANKED.md, "Game control channel"): boot to
                      idle, then run every "fight" command from <dir>/cmd.json with its env;
                      "idle" ends the session, "quit" exits
    T5_NET_TEST_INBOUND  stateful | block: Windows Firewall blocking the game, emulated on the session's
                      socket like the real game does it (src/netplay/netplay_core.cpp test_inbound_pass):
                      only replies to this socket's own packets get in / nothing but 127.0.0.1

Exit code 0 = every match connected and finished.
"""
import json
import os
import socket
import struct
import sys
import time
import zlib

MAGIC = b"T5NP"
HELLO, INPUT, BYE = 1, 2, 3     # BYE: this game was closed (like the real netplay's: the peer ends at once)
LOBBY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def log(msg):
    print(f"[netplay] {msg}", flush=True)


def bind_ip(env):
    """T5_NET_BIND when it is an IPv4 address, else 127.0.0.1: a stub game only ever plays on this PC, so it
    never binds every interface (no Windows Firewall prompt; the real game: src/netplay/net_bind.h)."""
    v = (env.get("T5_NET_BIND") or "").strip()
    try:
        socket.inet_pton(socket.AF_INET, v)
        return v
    except OSError:
        return "127.0.0.1"


class InboundFirewall:
    """T5_NET_TEST_INBOUND on one socket (tests only): what a firewall that blocks the game lets through.
    A dropped datagram reads as "nothing arrived" (socket.timeout), as with the real firewall."""

    def __init__(self, sock, mode):
        self.sock, self.mode = sock, mode
        self.sent = set()
        self.dropped = 0
        self.logged = set()
        log(f"TEST: inbound firewall emulated ({mode})")

    def sendto(self, data, addr):
        if self.mode == "stateful":
            self.sent.add((addr[0], int(addr[1])))
        return self.sock.sendto(data, addr)

    def recvfrom(self, n):
        data, src = self.sock.recvfrom(n)
        ok = (src[0], src[1]) in self.sent if self.mode == "stateful" else src[0] == "127.0.0.1"
        if ok:
            return data, src
        self.dropped += 1
        if len(self.logged) < 8 and src not in self.logged:
            self.logged.add(src)
            log(f"TEST: inbound firewall dropped a packet from {src[0]}:{src[1]}")
        raise socket.timeout("dropped by the emulated firewall")

    def __getattr__(self, name):
        return getattr(self.sock, name)


def replace(tmp, path):
    """os.replace that waits out a reader: the launcher may be reading `path` this very moment,
    and Windows refuses to replace a file another process has open without delete sharing. The
    real game retries the same way (src/directfight/df_fight.cpp write_text); a stub that did not
    died with PermissionError instead, which the launcher saw as a crash (exit 1) and the lobby
    voided the match -- the flaky DriverTest.test_process_mode_with_rematch_in_the_same_game."""
    for _ in range(400):                 # up to ~2 s; a launcher read takes microseconds
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.005)
    os.replace(tmp, path)


class Session:
    """One netplay session (one opponent) from an environment dict."""

    def __init__(self, env, game_no=1):
        self.env = env
        self.game_no = game_no                       # this process's n-th game (T5_STUB_*_AT, T5_STUB_WINNERS)
        self.mode = env.get("T5_NET_MODE", "")
        self.port = int(env.get("T5_NET_PORT", "0") or 0)
        self.delay = int(env.get("T5_NET_DELAY", "3") or 3)
        self.timeout = float(env.get("T5_NET_TIMEOUT", "20") or 20)
        self.seed = int(env.get("T5_NET_SEED", "0") or 0)
        self.peer = None
        peer = env.get("T5_NET_PEER", "")
        if peer:
            h, p = peer.rsplit(":", 1)
            self.peer = (h, int(p))
        self.sock = None
        self.frame = 0
        # Short exchanges at character select share the same peer deadline.
        self.last_heard = time.time()
        self.mismatches = 0
        self.desync = env.get("T5_STUB_DESYNC") == "1" or str(game_no) in _list(env.get("T5_STUB_DESYNC_AT"))
        self.vanished = False
        self.match_id = env.get("T5_NET_MATCH") or None   # like the game: the fight line's match= replaces it

    def open(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((bind_ip(self.env), self.port))
        if os.name == "nt":
            sys.path.insert(0, LOBBY)
            from t5lobby.proto import disable_udp_connreset
            disable_udp_connreset(s)
        s.settimeout(0.05)
        mode = (self.env.get("T5_NET_TEST_INBOUND") or "").strip().lower()
        self.sock = InboundFirewall(s, mode) if mode in ("stateful", "block") else s
        log(f"mode {self.mode}, delay {self.delay}" + (f", lobby match {self.env['T5_NET_MATCH']}"
                                                         if self.env.get("T5_NET_MATCH") else ""))
        if self.env.get("T5_FIGHT"):
            log(f"direct fight requested: T5_FIGHT={self.env['T5_FIGHT']} (stub: logged only)")
        if self.env.get("T5_HUD_NAMES"):
            log(f"HUD: {self.env['T5_HUD_NAMES']} ranks {self.env.get('T5_HUD_RANKS', '')}")

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def connect(self):
        t0 = time.time()
        t_end = t0 + self.timeout
        last = 0.0
        last_note = t0
        arrived = 0
        target = self.peer
        while time.time() < t_end:
            if time.time() - last_note >= 5.0:
                last_note = time.time()       # (like the game: the launcher looks for "nothing arrived yet")
                log(f"waiting for the opponent's game to answer ({int(last_note - t0)}s, "
                    f"{'packets arrive' if arrived else 'nothing arrived yet'})...")
            if target is not None and time.time() - last >= 0.1:
                self.sock.sendto(MAGIC + bytes([HELLO, 1, self.delay, 1 if self.mode == "join" else 0]) + b"\0" * 4,
                                 target)
                last = time.time()
            try:
                data, src = self.sock.recvfrom(2048)
            except (socket.timeout, ConnectionResetError):
                continue
            arrived += 1
            if data[:4] != MAGIC or data[4] != HELLO:
                continue
            if self.mode == "host":
                self.peer = src
                self.sock.sendto(MAGIC + bytes([HELLO, 1, self.delay, 0]) + b"\0" * 4, src)
                break
            else:
                self.delay = data[6]
                self.peer = src
                # make sure the host has heard us too (our earlier hellos may have hit a closed port)
                self.sock.sendto(MAGIC + bytes([HELLO, 1, self.delay, 1]) + b"\0" * 4, src)
                break
        else:
            fw = f", the emulated firewall dropped {self.sock.dropped}" if isinstance(self.sock, InboundFirewall) else ""
            log(f"no peer within {self.timeout:.0f}s{fw}")
            return False
        log(f"connected ({self.mode}, P{1 if self.mode == 'host' else 2}), delay {self.delay}")
        log(f"lockstep starts: frame 0, delay {self.delay}")
        self.last_heard = time.time()
        return True

    def hash(self, f):
        h = zlib.crc32(struct.pack("!II", self.seed, f))
        return h ^ (0xDEAD if self.desync and f >= 30 else 0)

    def exchange(self, frames, fail=None, fail_at=None):
        """`frames` frames of input exchange with per-frame hashes. -> 'ok' | 'lost' | fail."""
        # Like the real game, the frames start with the opponent's first input: until then a peer that is there (its
        # HELLOs come) is waited for, up to T5_NET_START_TIMEOUT (the real game's start_timeout).
        started = self.frame > 0
        t_wait = time.time()
        start_timeout = float(self.env.get("T5_NET_START_TIMEOUT", "120") or 120)
        done = 0
        while done < frames:
            if not started and time.time() - t_wait > start_timeout:
                log(f"peer lost (start_timeout): no input from the opponent's game within {start_timeout:.0f}s")
                return "lost"
            f = self.frame
            if fail_at is not None and f >= fail_at:
                if fail == "vanish":
                    self.vanished = True
                    log("stub: stopped sending (vanish)")
                    time.sleep(self.timeout + 1)
                    return "vanish"
                return fail
            self.sock.sendto(MAGIC + bytes([INPUT, 1, self.delay, 0]) + struct.pack("!II", f, self.hash(f)), self.peer)
            t_frame = time.perf_counter() + 1 / 60
            while time.perf_counter() < t_frame:
                try:
                    data, _ = self.sock.recvfrom(2048)
                except (socket.timeout, ConnectionResetError):
                    break
                if data[:4] == MAGIC and data[4] == INPUT and len(data) >= 16:
                    self.last_heard = time.time()
                    started = True
                    rf, rh = struct.unpack_from("!II", data, 8)
                    if rh != self.hash(rf):
                        self.mismatches += 1
                        if self.mismatches <= 10:
                            log(f"DESYNC at frame {rf}: local state hash {self.hash(rf):016x}, peer {rh:016x}")
                elif data[:4] == MAGIC and data[4] == HELLO:
                    if not started:
                        self.last_heard = time.time()  # (the opponent's game is there, still in its handshake)
                    if self.mode == "host":
                        self.sock.sendto(MAGIC + bytes([HELLO, 1, self.delay, 0]) + b"\0" * 4, self.peer)
                elif data[:4] == MAGIC and data[4] == BYE:
                    log("peer lost (peer_quit): the opponent left (its game was closed)")
                    return "peer_quit"
            if time.time() - self.last_heard > min(self.timeout, 5.0):
                log(f"no input from the peer for {min(self.timeout, 5.0):.0f}s -- peer lost, continuing with "
                    f"P{2 if self.mode == 'host' else 1} idle")
                return "lost"
            if not started:
                continue
            done += 1
            self.frame += 1
            if self.frame % 60 == 0:
                log(f"sync check through frame {self.frame - 1}: {self.mismatches} mismatching frame(s)"
                    + ("" if self.mismatches else " -- in sync"))
        return "ok"

    def play(self, n, env):
        """One match: exchange for T5_STUB_SECONDS, then the result. -> 'ok' or a failure."""
        seconds = float(env.get("T5_STUB_SECONDS", "1") or 1)
        frames = max(30, int(seconds * 60))
        fail = env.get("T5_STUB_FAIL")
        if fail and env.get("T5_STUB_FAIL_AT") and str(self.game_no) not in _list(env.get("T5_STUB_FAIL_AT")):
            fail = None
        if fail == "close":
            # the window closed mid-match: the real game writes "quit" and ends itself (exit code 7)
            self.exchange(frames // 2)
            for _ in range(3):                       # tell the opponent's game, like the real game's BYE
                self.sock.sendto(MAGIC + bytes([BYE, 1, self.delay, 0]) + b"\0" * 8, self.peer)
            path = env.get("T5_NET_RESULT_FILE")
            if path:
                with open(path + ".tmp", "w") as f:
                    json.dump({"match": self.match_id, "winner": None, "score": [0, 0], "reason": "quit"}, f)
                replace(path + ".tmp", path)
            log("stub: the window was closed (quit)")
            return "close"
        r = self.exchange(frames, fail, frames // 2 if fail else None)
        if r == "peer_quit":
            path = env.get("T5_NET_RESULT_FILE")
            if path:
                with open(path + ".tmp", "w") as f:
                    json.dump({"match": self.match_id, "winner": None, "score": [0, 0], "reason": "peer_quit"}, f)
                replace(path + ".tmp", path)
            return "lost"
        if r == "lost":
            # the real game since netplay hardening: result with the reason, then it closes (exit 3)
            log("peer lost (peer_timeout): stub")
            path = env.get("T5_NET_RESULT_FILE")
            if path:
                with open(path + ".tmp", "w") as f:
                    json.dump({"match": self.match_id, "winner": None, "score": [0, 0], "reason": "peer_timeout"}, f)
                replace(path + ".tmp", path)
            return "lost"
        if r != "ok":
            return r
        w = env.get("T5_STUB_WINNER")
        ws = _list(env.get("T5_STUB_WINNERS"))
        if ws:
            w = ws[(self.game_no - 1) % len(ws)]
        if w in ("0", "1"):
            winner = int(w)
        elif w == "draw":
            winner = None
        else:
            winner = (self.seed >> n) & 1
        score = [3, 3] if winner is None else ([3, (self.seed >> 3) % 3] if winner == 0 else [(self.seed >> 3) % 3, 3])
        log(f"frame {self.frame}: match {n} over, P1 {score[0]} - P2 {score[1]}, winner "
            f"{'none (draw)' if winner is None else 'P%d' % (winner + 1)}")
        path = env.get("T5_NET_RESULT_FILE")
        if env.get("T5_STUB_NORESULT") == "1":
            path = None                   # like a fight left without a winner: no result file
            winner, score = None, [0, 0]
        self.last = (winner, score)
        if path:
            tmp = path + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"match": self.match_id, "winner": winner, "score": score,
                           "fps": float(env.get("T5_STUB_FPS", "59.9")), "desync": self.mismatches}, f)   # (as the game: its own count)
            replace(tmp, path)
        # drain: let the opponent see our last frames
        self.exchange(20)
        return "ok"


def _list(v):
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def fight_chars(env, line):
    """[P1 id, P2 id] of a fight line -- or, with pick=N on it (in-game select), T5_STUB_PICKS -- and
    whether the line asks for the in-game select."""
    toks = (line or "").replace(",", " ").split()
    ids = [int(t) for t in toks[:2] if t.isdigit()]
    pick = any(t.startswith("pick=") and t[5:] not in ("", "0") for t in toks)
    if pick and env.get("T5_STUB_PICKS"):
        ids = [int(x) for x in env["T5_STUB_PICKS"].split(",")[:2]]
    return (ids if len(ids) == 2 else None), pick


def status(env, state, match, last=None, chars=None):
    """T5_DF_STATUS_FILE, as the direct-fight code writes it."""
    path = env.get("T5_DF_STATUS_FILE")
    if path:
        with open(path + ".tmp", "w") as f:
            d = {"state": state, "match": match}
            if last is not None:
                d["last_winner"], d["last_score"] = last
            if chars:
                d["p1"], d["p2"] = chars
            json.dump(d, f)
        replace(path + ".tmp", path)


def env_log(env, match=None, fight=None):
    """T5_STUB_ENV_LOG=<file>: one JSON line per fight with the environment this game fought it with (every T5_* and
    PS3_FIXED_TIME; fight = the fight line actually played, match = its id) -- e2e direct_ip compares the two games'
    lines (docs DESIGN 5: what must be equal on both PCs). Appended; a write that fails is only logged."""
    path = env.get("T5_STUB_ENV_LOG") or os.environ.get("T5_STUB_ENV_LOG")
    if not path:
        return
    keep = {k: v for k, v in env.items() if k.startswith("T5_") or k == "PS3_FIXED_TIME"}
    keep.pop("T5_STUB_ENV_LOG", None)
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"match": match, "fight": fight, "env": keep}, sort_keys=True) + "\n")
    except OSError as e:
        log(f"env log {path}: {e}")


def run_env(env):
    s = Session(env)
    if s.mode not in ("host", "join"):
        log("T5_NET_MODE must be host or join")
        return 2
    s.open()
    try:
        if not s.connect():
            return 1
        fight_file = env.get("T5_FIGHT_FILE")
        line = env.get("T5_FIGHT", "")
        for n in range(1, int(env.get("T5_STUB_MATCHES", "1") or 1) + 1):
            if n > 1:
                r = s.exchange(int(float(env.get("T5_STUB_GAP", "2")) * 60))
                if r != "ok":
                    return 1
                if fight_file:
                    # Like direct-fight: wait at character select for the next fight from the file.
                    status(env, "neutral", n - 1)
                    t_end = time.time() + 120
                    while not os.path.exists(fight_file):
                        if time.time() > t_end or s.exchange(15) != "ok":
                            return 1
                    with open(fight_file) as f:
                        line = f.read().strip()
                    log(f"next fight from T5_FIGHT_FILE: {line}")
                    for tok in line.replace(",", " ").split():
                        if tok.startswith("match="):
                            s.match_id = tok[6:]
                    replace(fight_file, fight_file + ".done")
            chars, pick = fight_chars(env, line)
            env_log(env, getattr(s, "match_id", None) or env.get("T5_NET_MATCH"), line)
            if pick:
                status(env, "pick", n - 1, chars=chars)
            status(env, "fight", n, chars=chars)
            s.game_no = n
            s.desync = env.get("T5_STUB_DESYNC") == "1" or str(n) in _list(env.get("T5_STUB_DESYNC_AT"))
            r = s.play(n, env)
            status(env, "over", n, getattr(s, "last", None), chars=chars)
            if r == "crash":
                print("[CRASH] stub: simulated crash", flush=True)
                return 3
            if r in ("quit",):
                return 0
            if r == "close":
                return 7
            if r == "lost":
                return 3
            if r != "ok":
                return 1
        linger = float(env.get("T5_STUB_LINGER", "0") or 0)
        if linger:
            s.exchange(int(linger * 60))
        return 0
    finally:
        s.close()


def persistent(ctl_dir):
    """Control channel: state.json says where the game is, cmd.json says what to do next."""
    def state(st, seq, **kw):
        path = os.path.join(ctl_dir, "state.json")
        with open(path + ".tmp", "w") as f:
            json.dump(dict(kw, state=st, seq=seq, ctl=1), f)
        replace(path + ".tmp", path)     # the launcher may be reading it this moment

    seen = 0
    games = 0
    sessions = 0
    session_games = 0
    s = None

    def close_session():
        nonlocal s
        if s is not None:
            s.close()
            s = None
            log(f"session {sessions} ends")

    fights = 0          # the status file's match counter, as the game's (every fight in the process)
    state("idle", 0)
    log(f"control channel {ctl_dir}: idle")
    t_idle = time.time()
    try:
        while True:
            try:
                with open(os.path.join(ctl_dir, "cmd.json")) as f:
                    cmd = json.load(f)
            except (OSError, ValueError):
                cmd = None
            if cmd is None or cmd.get("seq", 0) <= seen:
                if time.time() - t_idle > float(os.environ.get("T5_STUB_IDLE_EXIT", "600")):
                    return 0
                if s is not None:
                    # Character select still services the connection: the other
                    # game may be draining its last frames or awaiting its command.
                    if s.exchange(3) != "ok":
                        close_session()
                else:
                    time.sleep(0.05)
                continue
            seen = cmd["seq"]
            if cmd["cmd"] == "quit":
                state("quit", seen)
                return 0
            if cmd["cmd"] == "idle":
                close_session()
                state("idle", seen)
                t_idle = time.time()
                continue
            if cmd["cmd"] == "fight":
                env = dict(os.environ)
                env.update(cmd.get("env") or {})
                games += 1
                if s is None or not cmd.get("rematch"):
                    close_session()
                    sessions += 1
                    session_games = 0
                    s = Session(env, games)
                    log(f"session {sessions} set up (handshake running)")
                    s.open()
                    state("connecting", seen, match=cmd.get("match"))
                    if not s.connect():
                        close_session()
                        state("error", seen, match=cmd.get("match"), error="no peer")
                        continue
                # A continuation retains the socket, negotiated peer and frame
                # stream, like run_env's later fights. Only fight metadata changes.
                session_games += 1
                s.env = env
                s.match_id = env.get("T5_NET_MATCH") or cmd.get("match")
                s.game_no = games
                s.desync = env.get("T5_STUB_DESYNC") == "1" or str(games) in _list(env.get("T5_STUB_DESYNC_AT"))
                s.mismatches = 0
                state("fight", seen, match=cmd.get("match"))
                chars, pick = fight_chars(env, env.get("T5_FIGHT", ""))
                env_log(env, s.match_id, env.get("T5_FIGHT", ""))
                if pick:
                    status(env, "pick", fights, chars=chars)
                fights += 1
                status(env, "fight", fights, chars=chars)
                r = s.play(session_games, env)
                status(env, "over", fights, getattr(s, "last", None), chars=chars)
                if r == "crash":
                    print("[CRASH] stub: simulated crash", flush=True)
                    return 3
                if r == "close":
                    return 7
                state("result" if r == "ok" else "error", seen, match=cmd.get("match"))
                if r != "ok":
                    close_session()
                t_idle = time.time()
    finally:
        close_session()


def main():
    ctl = os.environ.get("T5_CTL_DIR")
    if ctl:
        return persistent(ctl)
    return run_env(dict(os.environ))


if __name__ == "__main__":
    sys.exit(main())
