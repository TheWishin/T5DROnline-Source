"""Play by IP: one session over one setup link -- the object a MatchDriver gets as its `client`.

A DirectClient stands where LobbyClient stands in a lobby match: the MatchDriver calls report_result, rematch,
game_started, leave_match on it and gets the lobby's events from it (match_found, match_start with a
handover.MatchTicket, match_result, rematch), so the game is started, watched and reported by the lobby's own
code (handover.MatchTicket.game_env, MatchDriver.match_env). Both PCs build those events from the one `start`
message the host sends, so both games get the same values (DESIGN_P1 section 5).

The host (P1, slot 0) is the one judge, as the lobby server is in a lobby match: it opens the UDP path, makes the
match's setup (direct_match.make_setup), collects both reports (its own from its driver, the joiner's `result`;
the second up to RESULT_WAIT seconds after the first), judges alone (direct_match.judge), sends the verdict, owns
the play-again window and sends `again`. When both vote yes and both games can go on (the votes' `keep` and
can_continue() right before the continue on both sides) it sends `start {continue}`; else `leave restart`. The
joiner (P2, slot 1) checks every message and builds its match_result and rematch question from the verdict only.

A lost link while a match is played stops nothing: the game plays on, and when this PC's own game has reported
the session shows a local result from that one report and ends with `lost`. The session never emits
`disconnected` (that event would clear the driver's ticket and stop its result check): it ends by itself and the
controller (direct_play.DirectPlay) closes the driver. Late or repeated `result` and `rematch` messages are
ignored. Every public method returns at once and is safe from any thread; one worker thread (`t5direct-session`)
does the rest.

Besides the lobby-shaped events, `events` carries notes for the controller, all {"t": "direct", "note": ...}:
"phase" (phase), "status" (key, params: a status key of PLAYBYIP_PROTOCOL.md section 6) and, once, "ended"
(reason, params). No text for players is made here: keys only.
"""
import logging
import queue
import secrets
import threading
import time

from . import direct_match as dm
from .direct_match import DirectError
from .handover import MatchTicket, match_casual, match_unlocks

log = logging.getLogger("t5lobby.direct")

# what a `leave` from the other PC means here (its reason word -> this side's end reason)
LEAVE_TO_REASON = {"left": "left", "closed": "closed", "bad_setup": "bad_setup", "timeout": "timeout",
                   "restart": "restart", "error": "protocol"}
# a leave that ends a match: the other player stopped its game (a forfeit for this side)
FORFEIT_LEAVES = ("left", "closed")
HOLD_MARGIN = 2.0       # the host closes the vote this much before the window ends: its start {continue} reaches
#                         both drivers before their own rematch hold (MatchDriver._finished) lets the game go
END_WAIT = dm.READY_SECONDS   # joiner: the host's leave after a verdict / again that ends the session
UDP_ANSWER_GRACE = 3.0  # the host waits for the joiner's `udp` this much longer than the UDP opening's own limit
TICK = 0.05             # the worker's wait for a message between two looks at the commands and the clocks
PHASES = ("opening", "starting", "playing", "result_wait", "again", "closed")


class _Stop(Exception):
    """The session ended (end_reason is set); unwinds the worker."""


class DirectClient:
    """The client of a MatchDriver in a Play by IP session (PLAYBYIP_PROTOCOL.md 7.4). See the module text."""

    spectate = False
    live_dir = None
    watch_dir = None

    def __init__(self, link, *, table, name, char, caps, udp_port=None, udp_ext=None, inbound=None):
        self.link = link
        self.role = "host" if link.role == "host" else "join"
        self.is_host = self.role == "host"
        self.slot = 0 if self.is_host else 1
        self.table = dm._table(table)
        self.name = dm._clean_name(name)
        self.char = dm._fighter_key(self.table, char) or "random"
        self.caps = dm._own_caps(caps)
        # the caps both sides sent (the host's setup: pick, skip_intro; the verdict's ui)
        self.both_caps = tuple(c for c in self.caps if c in frozenset(getattr(link, "peer_caps", ()) or ()))
        self.udp_port = dm.udp_port() if udp_port is None else int(udp_port)
        self.udp_ext = udp_ext
        self.inbound = inbound
        self.events = queue.Queue()
        self._names = None                       # (P1, P2) as the host fixed them, once the first start is in
        self.welcome = {"caps": ["boss_chars"]}
        self.match = None
        self.phase = "opening"
        self.end_reason = None
        self.end_params = {}
        self.status = ("opening", {"name": self._peer_display()})
        self.peer_name = self._peer_display()
        self.info = {"rtt_ms": None, "delay": None, "input_delay": None, "match": None, "outcome": None,
                     "winner": None, "score": None, "reason": None, "link": "ok"}
        self.can_continue = lambda: True       # the controller sets driver.connected_game
        # clocks and limits: instance attributes (tests shorten them or give a clock of their own)
        self.clock = time.monotonic
        self.rng = secrets
        self.tick = TICK
        self.udp_timeout = None                  # None = direct_link's own (OPEN_SECONDS)
        self.start_seconds = dm.START_SECONDS
        self.ready_seconds = dm.READY_SECONDS
        self.result_wait = dm.RESULT_WAIT
        self.verdict_wait = dm.VERDICT_WAIT
        self.windows = (dm.REMATCH_WINDOW, dm.REMATCH_WINDOW_UI)
        self.hold_margin = HOLD_MARGIN
        self.end_wait = END_WAIT
        # state, worker thread only
        self._inbox = queue.Queue()
        self._thread = None
        self._done = threading.Event()
        self._linkok = True
        self._link_reason = None
        self._path = None                        # the UdpPath of the opening
        self._peer = None                        # (ip, port) the game sends to
        self._session = None
        self._n = 0
        self._first = None                       # the link's first Setup (key, seed, delays, rounds, round trip)
        self._setup = None                       # the current match's full Setup
        self._mid = None
        self._prev_mid = None
        self._judged = set()
        self._reports = [None, None]             # host: [own, joiner's]
        self._own = None                         # this side's own report of the current match
        self._first_report_at = None
        self._early_vote = None                  # host: the joiner's vote before the verdict (kept until then)
        self._again = None                       # the play-again window of the judged match
        self._verdict_by = None                  # joiner: the verdict deadline after its own result
        self._pending_end = None                 # (deadline, reason, fixed): the session ends; waiting for the
        #                                          other side's leave (fixed: its reason does not change ours)

    # ------------------------------------------------------------------ API (any thread, returns at once)
    def start(self):
        """Start the worker (opening, then the session)."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="t5direct-session", daemon=True)
        self._thread.start()

    def join(self, timeout=None):
        """Wait for the worker (tests, a controller's close). True when it is gone."""
        if self._thread is None:
            return True
        self._thread.join(timeout)
        return not self._thread.is_alive()

    @property
    def ended(self):
        return self._done.is_set()

    def game_started(self, mid):
        self._inbox.put(("game_started", mid))

    def ready(self, accept, mid):
        """The lobby's ready check: there is none in a Play by IP session."""
        return None

    def report_result(self, winner, score, mid, source="game", desync=False, hash=None, frames=None,  # noqa: A002
                      reason=None, chars=None, costumes=None, **more):
        """The own game's report (MatchDriver._report) -> the wire form (direct_match.clean_report)."""
        rep = dm.clean_report(winner, score, source=source, desync=desync, hash=hash, frames=frames, reason=reason)
        self._inbox.put(("report", mid, rep))

    def rematch(self, mid, accept, keep, swap=False):
        """The own vote on the judged match (swap is not offered here and ignored)."""
        self._inbox.put(("vote", mid, bool(accept), bool(keep)))

    def leave_match(self, mid):
        """The driver gives the match up (the game is gone, or the player said quit): a quit of this side."""
        self._inbox.put(("leave_match", mid))

    def leave(self, reason="left"):
        """The player leaves the session (sends `leave`, closes the link)."""
        self._inbox.put(("leave", reason if reason in dm.LEAVE_REASONS else "left"))
        self._cancel_udp()

    def close(self):
        """End the session from any state (leave closed when the link still lives); safe twice."""
        self._inbox.put(("close",))
        self._cancel_udp()
        if self._thread is None or not self._thread.is_alive():
            self._finish_without_worker()

    def _cancel_udp(self):
        """A UDP opening in the worker ends at once (it would hold the game port for up to ~11 s and keep the
        worker from reading the command): the worker then sees the command and ends the session."""
        cancel = getattr(self.link, "cancel_udp", None)
        if cancel is not None:
            try:
                cancel()
            except Exception:  # noqa: BLE001 -- cancelling never fails the caller
                pass

    # ------------------------------------------------------------------ worker
    def _run(self):
        try:
            self._guard(self._opening)
            while True:
                self._guard(self._step)
        except _Stop:
            pass
        except Exception:  # noqa: BLE001 -- a bug of ours must still end the session cleanly
            log.exception("direct session")
            try:
                self._end("protocol", send=dm.leave("error"))
            except _Stop:
                pass
        finally:
            self._close_link()
            self._done.set()

    def _finish_without_worker(self):
        if self._done.is_set():
            return
        self._mark_end("left_me", {})
        self._close_link()
        self._note("phase", phase="closed")
        self._note("ended", reason=self.end_reason, params=dict(self.end_params))
        self._done.set()

    def _guard(self, fn):
        try:
            fn()
        except DirectError as e:
            self._fail(e.reason)

    def _fail(self, reason):
        """A DirectError out of a check or the link: protocol -> leave error; then like a lost link."""
        if reason == "protocol" and self._linkok:
            self._send_quiet(dm.leave("error"))
        if self.phase in ("opening", "starting"):
            self._end(reason if reason in dm.REASONS else "protocol")
        self._link_lost(reason if reason in ("lost", "protocol") else "lost")

    def _step(self):
        self._commands()
        msg = self._recv(self.tick)
        if msg is not None:
            self._on_msg(msg)
        self._timers()

    # ------------------------------------------------------------------ helpers
    def _peer_display(self):
        if self._names is not None:
            return self._names[1 - self.slot]
        return dm._clean_name(getattr(self.link, "peer_name", "")) or dm.fallback_name(1 - self.slot)

    def _note(self, kind, **kw):
        self.events.put(dict({"t": "direct", "note": kind}, **kw))

    def _status(self, key, **params):
        self.status = (key, params)
        self._note("status", key=key, params=params)

    def _set_phase(self, phase):
        if phase != self.phase:
            self.phase = phase
            self._note("phase", phase=phase)

    def _emit(self, ev):
        self.events.put(ev)

    def _mark_end(self, reason, params):
        if self.end_reason is None:
            self.end_reason = reason
            self.end_params = dict(params or {})
        self.phase = "closed"

    def _end(self, reason, params=None, send=None):
        """End the session: send `send` when the link lives, close it, the notes; unwinds the worker."""
        if self.end_reason is None:
            if send is not None and self._linkok:
                self._send_quiet(send)
            self._mark_end(reason, params)
            self._close_link()
            self._note("phase", phase="closed")
            self._note("ended", reason=self.end_reason, params=dict(self.end_params))
        raise _Stop()

    def _close_link(self):
        try:
            self.link.close()
        except Exception:  # noqa: BLE001 -- closing never fails the session
            pass

    def _send(self, msg):
        """Send; False (and the link counts as lost) when it is gone."""
        if not self._linkok:
            return False
        try:
            self.link.send(msg)
            return True
        except DirectError:
            self._link_lost("lost")
            return False

    def _send_quiet(self, msg):
        try:
            self.link.send(msg)
        except DirectError:
            pass

    def _recv(self, timeout):
        if not self._linkok:
            time.sleep(timeout)
            return None
        try:
            return self.link.recv(timeout)
        except DirectError as e:
            self._link_lost(e.reason if e.reason in ("lost", "protocol") else "lost")
            return None

    def _can(self):
        try:
            return bool(self.can_continue())
        except Exception:  # noqa: BLE001 -- a controller's check that fails means "no"
            return False

    def _commands(self):
        while True:
            try:
                cmd = self._inbox.get_nowait()
            except queue.Empty:
                return
            kind = cmd[0]
            if kind == "close":
                self._end("left_me", send=dm.leave("closed"))
            elif kind == "leave":
                self._end("left_me", send=dm.leave(cmd[1]))
            elif kind == "report":
                self._on_report(cmd[1], cmd[2])
            elif kind == "leave_match":
                if cmd[1] == self._mid and self._own is None and self._mid not in self._judged \
                        and self.phase == "playing":
                    self._on_report(cmd[1], dm.clean_report(None, None, source="quit", reason="quit"))
            elif kind == "vote":
                self._on_own_vote(cmd[1], cmd[2], cmd[3])
            # game_started: nothing to do (the match counts from the start message)

    def _expect(self, kinds, seconds):
        """Opening and starting: the next message of `kinds` within `seconds` (None on time out). A leave ends the
        session; late result / rematch messages are skipped; anything else is a protocol error."""
        deadline = self.clock() + seconds
        while True:
            self._commands()
            if not self._linkok:
                self._end(self._link_reason or "lost")
            if self.clock() >= deadline:
                return None
            msg = self._recv(self.tick)
            if msg is None:
                continue
            kind = msg.get("t")
            if kind == "leave":
                self._end(LEAVE_TO_REASON.get(dm.check_leave(msg), "left"))
            if kind in kinds:
                return msg
            if kind in ("result", "rematch") and self.is_host:
                if kind == "rematch":
                    dm.check_rematch(msg)          # (its form is still checked)
                else:
                    dm.check_result(msg)
                continue
            raise DirectError("protocol")

    # ------------------------------------------------------------------ opening
    def _opening(self):
        self._status("opening", name=self._peer_display())
        if self.is_host:
            self._open_host()
        else:
            self._open_join()

    def _open_host(self):
        tag = secrets.token_bytes(8)
        if not self._send(dm.open_msg(tag, self.udp_port, self.udp_ext)):
            self._end(self._link_reason or "lost")
        # the joiner's `udp` comes after its own opening, which has the same limit: a joiner that says nothing by
        # then (a stranger with a valid hello) is refused like a failed opening, so hosting goes on (DESIGN_P1 6)
        opening = dm.OPEN_SECONDS if self.udp_timeout is None else self.udp_timeout
        udp_deadline = self.clock() + opening + UDP_ANSWER_GRACE
        self._status("measuring", name=self._peer_display())
        path, fail = None, None
        try:
            path = self.link.open_udp(tag, self.udp_port, (), timeout=self.udp_timeout, inbound=self.inbound)
        except DirectError as e:
            fail = e
        # (at least a second: a joiner's `udp ok` already queued is read even when this side's own opening came
        # back after the deadline)
        msg = self._expect(("udp",), min(self.start_seconds, max(1.0, udp_deadline - self.clock())))
        if msg is None:
            self._end("udp_host", {"port": self.udp_port}, send=dm.refuse("udp"))
        peer_ok = dm.check_udp(msg)
        if fail is not None and fail.reason == "port_udp_busy":
            self._end("port_udp_busy", {"port": self.udp_port}, send=dm.refuse("udp"))
        if path is None or not peer_ok:
            self._end("udp_host", {"port": self.udp_port}, send=dm.refuse("udp"))
        self._path = path
        self._peer = (str(path.peer[0]), int(path.peer[1]))
        self._session = dm.new_session()
        self._n = 1
        names = (self.name, dm._clean_name(getattr(self.link, "peer_name", "")))
        setup = dm.make_setup(self._session, 1, self.table, self.char, getattr(self.link, "peer_char", "random"),
                              names, self.both_caps, rtt_ms=path.rtt_ms or 0.0, jitter_ms=path.jitter_ms or 0.0,
                              rng=self.rng)
        self._first = setup
        self._names = tuple(setup.names)
        self._set_phase("starting")
        self._starting_status(setup)
        if not self._send(dm.start(setup)):
            self._end(self._link_reason or "lost")
        msg = self._expect(("ready",), self.ready_seconds)
        if msg is None:
            self._end("lost")
        dm.check_ready(msg, setup.match)
        self._begin(setup)

    def _open_join(self):
        msg = self._expect(("open",), self.start_seconds)
        if msg is None:
            self._end("lost")
        tag, ports = dm.check_open(msg)
        self._status("measuring", name=self._peer_display())
        targets = [(self.link.peer_ip, port) for port in ports]
        try:
            path = self.link.open_udp(tag, 0, targets, timeout=self.udp_timeout, inbound=self.inbound)
        except DirectError:
            path = None
        self._commands()                     # a Stop / close pressed during the opening ends the session here
        if not self._send(dm.udp_msg(path is not None)):
            self._end(self._link_reason or "lost")
        if path is None:
            self._end("udp", {"port": ports[0]})
        self._path = path
        self._peer = (str(self.link.peer_ip), int(path.peer[1]))
        msg = self._expect(("start", "refuse"), self.start_seconds)
        if msg is None:
            self._end("lost")
        if msg.get("t") == "refuse":
            self._end("udp" if dm.check_refuse(msg) == "udp" else "no_answer", {"port": ports[0]})
        try:
            setup = dm.check_start(msg, self.table, self.caps)
        except DirectError as e:
            if e.reason in ("bad_setup", "restart"):
                self._end("bad_setup", send=dm.leave("bad_setup"))
            raise
        self._session, self._n = setup.session, setup.number
        self._first = setup
        self._names = tuple(setup.names)
        self._set_phase("starting")
        self._starting_status(setup)
        if not self._send(dm.ready(setup.match)):
            self._end(self._link_reason or "lost")
        self._begin(setup)

    def _starting_status(self, setup):
        first = self._first
        self.info.update(rtt_ms=first.rtt_ms, delay=first.delay, input_delay=first.input_delay)
        self._status("starting", name=self._peer_display(), ms=int(round(first.rtt_ms)),
                     delay=first.input_delay if first.input_delay is not None else first.delay)

    # ------------------------------------------------------------------ a match
    def _begin(self, setup):
        """The match runs: match_found + match_start to the driver (both sides the same values)."""
        cont = bool(setup.cont)
        self._prev_mid = self._mid
        self._setup = setup
        self._mid = setup.match
        self._names = tuple(setup.names)
        self._reports = [None, None]
        self._own = None
        self._first_report_at = None
        self._early_vote = None
        self._again = None
        self._verdict_by = None
        self._pending_end = None
        self.peer_name = self._peer_display()
        self.info.update(match=setup.match, outcome=None, winner=None, score=None, reason=None)
        found, start = self._match_events(setup, cont)
        self.match = dict(found, state="ready")
        self._emit(found)
        self.match["state"] = "playing"
        self._emit(start)
        self._set_phase("playing")
        self._status("playing", name=self.peer_name)

    def _match_events(self, setup, cont):
        first = self._first
        names = tuple(setup.names)
        players = [{"name": names[0], "tier": None}, {"name": names[1], "tier": None}]
        opponent = dict(players[1 - self.slot])
        fight = {"p1": setup.fight["p1"], "p2": setup.fight["p2"], "stage": setup.fight["stage"],
                 "rounds": first.rounds}
        if setup.fight.get("pick"):
            fight["pick"] = int(setup.fight["pick"])
        if setup.fight.get("skip_intro"):
            fight["auto_skip_intro"] = True
        found = {"t": "match_found", "match": setup.match, "opponent": dict(opponent), "ranked": False,
                 "casual": True, "path": "direct"}
        if cont:
            found["keep"] = True
        start = {"t": "match_start", "match": setup.match, "role": self.role, "slot": self.slot, "path": "direct",
                 "peer": list(self._peer), "rtt_ms": first.rtt_ms, "jitter_ms": first.jitter_ms,
                 "delay": first.delay, "input_delay": first.input_delay, "rounds": first.rounds, "ranked": False,
                 "casual": True, "build": str(getattr(self.link, "build", "") or ""), "opponent": opponent,
                 "seed": first.seed, "key": first.key, "fight": fight, "start_time": setup.time,
                 "players": players, "continue": cont, "rematch_of": self._prev_mid if cont else None,
                 "set": None, "ticket": None}
        if not cont:
            start["ticket"] = MatchTicket(
                match_id=setup.match, role=self.role, slot=self.slot, local_port=int(self._path.local_port),
                peer=tuple(self._peer), path="direct", rtt_ms=first.rtt_ms, jitter_ms=first.jitter_ms,
                delay=first.delay, rounds=first.rounds, ranked=False, opponent=dict(opponent), build=start["build"],
                seed=first.seed, key=first.key, input_delay=first.input_delay, unlocks=match_unlocks(start),
                casual=match_casual(start))
        return found, start

    # ------------------------------------------------------------------ reports and the verdict
    def _on_report(self, mid, rep):
        if mid != self._mid or self._own is not None or mid in self._judged or self.phase != "playing":
            return                                  # (another match's, a second one, a judged match's)
        self._own = rep
        if rep["source"] == "quit":
            self._own_quit(rep)
        if not self._linkok:
            self._local_verdict()
        if self.is_host:
            self._reports[0] = rep
            if self._first_report_at is None:
                self._first_report_at = self.clock()
            self._set_phase("result_wait")
            self._status("result_wait", name=self.peer_name)
            self._maybe_judge()
        else:
            self._set_phase("result_wait")
            self._status("result_wait", name=self.peer_name)
            self._verdict_by = self.clock() + self.verdict_wait
            self._send(dm.result(mid, rep))
            if not self._linkok:
                self._local_verdict()

    def _own_quit(self, rep):
        """The own game was closed: the result (quit), then leave closed; the outcome is a forfeit either way."""
        mid = self._mid
        self._judged.add(mid)
        if self.is_host:
            v = dm.judge(rep, None)
            if self._linkok:
                self._send(dm.verdict(mid, v, 0, False))
        else:
            if self._linkok:
                self._send(dm.result(mid, rep))
            v = dm.judge(None, rep)
        self._result_event(mid, v, 0, False)
        self._end("left_me", send=dm.leave("closed"))

    def _local_verdict(self):
        """No link: this side's own report alone decides what this PC shows; the session is over (lost)."""
        mid = self._mid
        if mid in self._judged:
            self._end(self._link_reason or "lost")
        self._judged.add(mid)
        v = dm.judge(self._own, None) if self.is_host else dm.judge(None, self._own)
        self._result_event(mid, v, 0, False)
        self._end(self._link_reason or "lost")

    def _maybe_judge(self):
        if not self.is_host or self._mid is None or self._mid in self._judged or not self._linkok:
            return
        if self.phase not in ("playing", "result_wait"):
            return
        own, peer = self._reports
        quits = any(r is not None and r.get("source") in ("quit", "crash") for r in (own, peer))
        late = self._first_report_at is not None and self.clock() - self._first_report_at >= self.result_wait
        if (own is not None and peer is not None) or quits or late:
            self._judge()

    def _judge(self):
        mid = self._mid
        own, peer = self._reports
        v = dm.judge(own, peer)
        self._judged.add(mid)
        ui = bool(v["again"]) and "ingame_ui" in self.both_caps
        window = (self.windows[1] if ui else self.windows[0]) if v["again"] else 0
        sent = self._send(dm.verdict(mid, v, window, ui))
        if not sent:
            window, ui = 0, False
        self._result_event(mid, v, window, ui)
        if not sent:
            # (a joiner that closed its game sends result quit, leave closed, then FIN: the link can be gone
            # before the verdict goes out, and that is the closed game, not a lost connection)
            quit_ = peer is not None and peer.get("source") == "quit"
            self._end("closed" if quit_ else (self._link_reason or "lost"))
        if window:
            self._open_again(mid, window)
            return
        if peer is not None and peer.get("source") == "quit":
            self._end("closed")                    # (its leave closed follows)
        self._end("restart", send=dm.leave("restart"))

    def _on_verdict(self, msg):
        mid = self._mid
        v = dm.check_verdict(msg, mid, self.caps)
        self._judged.add(mid)
        self._verdict_by = None
        window = v["window"] if v["again"] else 0
        self._result_event(mid, v, window, v["ui"])
        if window:
            self._open_again(mid, window)
        else:
            self._pending_end = (self.clock() + self.end_wait, "restart", False)

    def _result_event(self, mid, v, window, ui):
        """match_result to the driver (client.match cleared, like LobbyClient), the outcome in info."""
        status, winner, score, reason = v["status"], v.get("winner"), v.get("score"), v.get("reason")
        blame = None
        if status == "forfeit" and winner in (0, 1):
            blame = "you" if 1 - winner == self.slot else "opponent"
        fight = None
        if self._setup is not None:
            fight = {k: self._setup.fight[k] for k in ("p1", "p2", "stage")}
        ev = {"t": "match_result", "match": mid, "status": status, "winner": winner,
              "score": list(score) if score is not None else None, "reason": reason, "blame": blame,
              "ranked": False, "rating": None, "fight": fight, "set": None, "rematch_window": int(window)}
        if ui and window:
            # (the players see the time the host really keeps the vote open: it closes hold_margin early)
            ev["rematch_ui"] = {"v": 1, "kind": "rematch", "policy": "both_confirm",
                                "timeout": float(max(0.5, window - self.hold_margin)),
                                "auto_after": min(5.0, window / 2.0), "room_mode": "casual",
                                "actions": ["accept", "decline"]}
        if self.match is not None and self.match.get("match") == mid:
            self.match = None
        self.info.update(outcome=status, winner=winner, score=ev["score"], reason=reason)
        self._emit(ev)
        key, params = self._result_status(status, winner, score, reason)
        self._status(key, **params)

    def _result_status(self, status, winner, score, reason):
        name = self.peer_name
        mine = theirs = None
        if isinstance(score, list) and len(score) == 2:
            mine, theirs = score[self.slot], score[1 - self.slot]
        if status == "forfeit":
            key = "result_quit_them" if winner == self.slot else "result_quit_me"
            return key, {"name": name}
        if status == "void":
            return ("result_void_conn" if reason == "connection" else "result_void"), {"name": name}
        if winner is None:
            return "result_draw", {"name": name, "mine": mine, "theirs": theirs}
        key = "result_won" if winner == self.slot else "result_lost"
        return key, {"name": name, "mine": mine, "theirs": theirs}

    # ------------------------------------------------------------------ play again
    def _open_again(self, mid, window):
        now = self.clock()
        if self.is_host:
            deadline = now + max(0.5, window - self.hold_margin)
        else:
            deadline = now + window + self.start_seconds        # (a backstop: the host closes the window)
        self._again = {"match": mid, "deadline": deadline, "votes": [None, None], "offered": False,
                       "accepted": False, "window": window, "opened": now}
        self._set_phase("again")
        early, self._early_vote = self._early_vote, None
        if self.is_host and early is not None:
            self._again["votes"][1] = early
            self._votes_changed()

    def _seconds_left(self):
        a = self._again
        if a is None:
            return 0
        return max(0, int(round(a["window"] - self.hold_margin - (self.clock() - a["opened"]))))

    def _rematch_event(self, state):
        ev = {"t": "rematch", "match": self._again["match"], "state": state}
        if state in ("offered", "declined"):
            ev["from"] = {"name": self.peer_name}
        if state == "offered":
            ev["timeout"] = self._seconds_left()
        self._emit(ev)

    def _on_own_vote(self, mid, accept, keep):
        a = self._again
        if a is None or self.phase != "again" or mid != a["match"] or a["votes"][self.slot] is not None:
            return                                  # (no window open for it, or a second vote)
        a["votes"][self.slot] = (accept, keep)
        if self.is_host:
            self._votes_changed()
            return
        self._send(dm.rematch(mid, accept, keep))
        if not self._linkok:
            self._again_lost()
        if accept and not a["accepted"]:
            self._status("again_wait", name=self.peer_name)

    def _on_peer_vote(self, msg):
        mid, accept, keep = dm.check_rematch(msg)
        a = self._again
        if a is not None and self.phase == "again" and mid == a["match"]:
            if a["votes"][1] is None:
                a["votes"][1] = (accept, keep)
                self._votes_changed()
            return
        if mid == self._mid and mid not in self._judged and self._early_vote is None:
            self._early_vote = (accept, keep)       # (before the verdict: kept until then)
        # anything else: late or repeated -- ignored

    def _votes_changed(self):
        """Host: what the two votes do (the again messages, the own driver's rematch events)."""
        a = self._again
        mid = a["match"]
        mine, theirs = a["votes"]
        if (mine is not None and not mine[0]) or (theirs is not None and not theirs[0]):
            self._send(dm.again(mid, "declined"))
            if theirs is not None and not theirs[0]:
                self._rematch_event("declined")
            self._end("left_me" if mine is not None and not mine[0] else "left", send=dm.leave("left"))
        if mine is not None and theirs is not None:
            a["accepted"] = True
            self._send(dm.again(mid, "accepted"))
            self._rematch_event("accepted")
            if not self._linkok:
                self._end(self._link_reason or "lost")
            if mine[1] and theirs[1] and self._can():
                self._continue()
                return
            self._end("restart", send=dm.leave("restart"))
        if mine is not None and not a["offered"]:
            a["offered"] = True
            self._send(dm.again(mid, "offered"))
            if not self._linkok:
                self._again_lost()
            self._status("again_wait", name=self.peer_name)
        elif theirs is not None and mine is None and not a["offered"]:
            a["offered"] = True
            self._rematch_event("offered")
            self._status("again_offer", name=self.peer_name)

    def _on_again(self, msg):
        a = self._again
        state = dm.check_again(msg, a["match"])
        mine = a["votes"][self.slot]
        if state == "offered":
            if a["offered"] or a["accepted"]:
                raise DirectError("protocol")
            a["offered"] = True
            self._rematch_event("offered")
            if mine is None:
                self._status("again_offer", name=self.peer_name)
        elif state == "accepted":
            if a["accepted"]:
                raise DirectError("protocol")
            a["accepted"] = True
            self._rematch_event("accepted")
            a["deadline"] = self.clock() + self.start_seconds       # start {continue} or leave restart now
        elif state == "declined":
            if mine is None or mine[0]:
                self._rematch_event("declined")
            self._pending_end = (self.clock() + self.end_wait,
                                 "left_me" if mine is not None and not mine[0] else "left", True)
        else:
            self._rematch_event("expired")
            self._pending_end = (self.clock() + self.end_wait, "timeout", True)

    def _continue(self):
        """Host: both said yes and both games can go on -> the next match in the running games."""
        self._n += 1
        setup = dm.make_setup(self._session, self._n, self.table, self.char,
                              getattr(self.link, "peer_char", "random"), self._first.names, self.both_caps,
                              cont=True, rng=self.rng, first=self._first)
        self._set_phase("starting")
        if not self._send(dm.start(setup)):
            self._end(self._link_reason or "lost")
        msg = self._expect(("ready",), self.ready_seconds)
        if msg is None:
            self._end("lost")
        dm.check_ready(msg, setup.match)
        self._begin(setup)

    def _on_continue_start(self, msg):
        """Joiner: start {continue} after again accepted (or a first start where none belongs: bad_setup)."""
        a = self._again
        mine = a["votes"][self.slot]
        may = bool(a["accepted"] and mine is not None and mine[0] and mine[1])
        if may and not self._can():
            may = False
        try:
            cont = dm.check_start(msg, self.table, self.caps, session=self._session, last_n=self._n,
                                  may_continue=may)
        except DirectError as e:
            if e.reason == "restart":
                self._end("restart", send=dm.leave("restart"))
            if e.reason == "bad_setup":
                self._end("bad_setup", send=dm.leave("bad_setup"))
            raise
        setup = dm.merge_continue(self._first, cont)
        self._n = setup.number
        self._set_phase("starting")
        if not self._send(dm.ready(setup.match)):
            self._end(self._link_reason or "lost")
        self._begin(setup)

    def _again_lost(self):
        a = self._again
        if a is not None and not a["accepted"] and self._pending_end is None:
            self._rematch_event("expired")
        self._end(self._link_reason or "lost")

    # ------------------------------------------------------------------ messages, the link, the clocks
    def _on_msg(self, msg):
        kind = msg.get("t")
        if kind == "leave":
            self._on_leave(dm.check_leave(msg))
            return
        if self.is_host:
            if kind == "result":
                rep = dm.check_result(msg)
                mid = rep.pop("match")
                if (mid == self._mid and mid not in self._judged and self._reports[1] is None
                        and self.phase in ("playing", "result_wait")):
                    self._reports[1] = rep
                    if self._first_report_at is None:
                        self._first_report_at = self.clock()
                    self._maybe_judge()
                return                              # (late or repeated: ignored)
            if kind == "rematch":
                self._on_peer_vote(msg)
                return
            raise DirectError("protocol")
        if kind == "verdict" and self.phase in ("playing", "result_wait") and self._mid not in self._judged:
            self._on_verdict(msg)
            return
        if kind == "again" and self.phase == "again" and self._pending_end is None:
            self._on_again(msg)
            return
        if kind == "start" and self.phase == "again" and self._pending_end is None:
            self._on_continue_start(msg)
            return
        raise DirectError("protocol")

    def _on_leave(self, word):
        reason = LEAVE_TO_REASON.get(word, "left")
        self._linkok = False
        self._link_reason = "lost"
        self.info["link"] = "lost"
        self._close_link()
        if self._pending_end is not None:
            self._end(self._pending_end[1] if self._pending_end[2] else reason)
        playing = self._mid is not None and self._mid not in self._judged and self.phase in ("playing",
                                                                                            "result_wait")
        if playing and word in FORFEIT_LEAVES:
            # the other player stopped its game: a forfeit for this side, judged here (no verdict can come)
            self._judged.add(self._mid)
            v = dm.judge(self._own, None, left=1) if self.is_host else dm.judge(None, self._own, left=0)
            self._result_event(self._mid, v, 0, False)
            self._end(reason)
        if playing:
            self._link_reason = reason
            self._link_lost_playing()
            return
        if self.phase == "again":
            a = self._again
            if a is not None and not a["accepted"]:
                self._rematch_event("declined")
        self._end(reason)

    def _link_lost(self, reason):
        if not self._linkok:
            return
        self._linkok = False
        self._link_reason = reason
        self.info["link"] = "lost"
        self._close_link()
        if self.phase in ("opening", "starting"):
            self._end(reason)
        if self._pending_end is not None:
            self._end(self._pending_end[1])
        if self.phase == "again":
            self._again_lost()
        if self._mid is not None and self._mid not in self._judged:
            self._link_lost_playing()

    def _link_lost_playing(self):
        """A match runs and the link is gone: the game plays on; the own report gives the local result."""
        if self._own is not None:
            self._local_verdict()
        self._status("playing_nolink", name=self.peer_name)

    def _timers(self):
        now = self.clock()
        if self._pending_end is not None and now >= self._pending_end[0]:
            self._end(self._pending_end[1])
        if self.is_host:
            self._maybe_judge()
            a = self._again
            if a is not None and self.phase == "again" and not a["accepted"] and now >= a["deadline"]:
                self._send(dm.again(a["match"], "expired"))
                self._rematch_event("expired")
                self._end("timeout", send=dm.leave("timeout"))
            return
        if self._verdict_by is not None and now >= self._verdict_by and self._mid not in self._judged:
            # no verdict in VERDICT_WAIT after the own result: the link counts as lost
            self._link_lost("lost")
        a = self._again
        if a is not None and self.phase == "again" and now >= a["deadline"]:
            if not a["accepted"]:
                self._rematch_event("expired")
                self._end("timeout")
            self._end("lost")
