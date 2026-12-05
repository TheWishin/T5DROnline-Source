"""Play by IP: one controller per window (DESIGN_P1 3.2) -- the router ports, the listener or the connection, the
session (direct_session.DirectClient) and the MatchDriver that starts and watches the game.

    play = DirectPlay(build=..., name=..., char=..., table=..., launch=..., workdir=..., settings=...)
    play.host()  /  play.join("203.0.113.5")
    every 100 ms on the Tk thread: if play.tick(): repaint from play.state, play.status, play.info
    play.stop() / play.play_again() / play.close()

The game is started and watched by the lobby's own MatchDriver, built like tk_tab._make_driver, fed with the
lobby-shaped events of the DirectClient; so the game gets the environment a casual lobby match gets (DESIGN_P1 5).

Threads (daemon, named t5direct-*): the listener's (direct_link), t5direct-ports (the only caller of
direct_ports.HostPorts: the router may take seconds; also its close), t5direct-connect (the joiner's
direct_link.connect), the session's worker and link reader, t5direct-end (driver.close() of a session whose game
runs: it waits up to 3 s for the game to quit). Everything the controller's own state touches runs in tick() on the
caller's thread: the workers only put notes on a queue.

States: idle | hosting | connecting | opening | starting | playing | result | ended. Status keys and reason keys are
those of PLAYBYIP_PROTOCOL.md section 6; no player text is made here (the window owns the sentences).

info: host: lan_ip, public_ip, tcp (the listener's port), udp (the game's port), tcp_ext / udp_ext (the router's
outside ports), ports (working | off | none | partial | open | open_noaddr | shared), strangers; join: address (the
host's address as typed, normalized, once the host answered); a session: name, rtt_ms, delay, input_delay, outcome,
winner, score, reason, link (ok | lost), again (Play again is open), detail (the driver's last status text),
game_state; ended: ended (the reason).
"""
import logging
import queue
import threading
import time

from . import direct_link, direct_ports, nat, portmap
from . import direct_match as dm
from .direct_match import DirectError
from .direct_session import DirectClient
from .match_driver import MatchDriver

log = logging.getLogger("t5lobby.direct_play")

STATES = ("idle", "hosting", "connecting", "opening", "starting", "playing", "result", "ended")
PHASE_STATE = {"opening": "opening", "starting": "starting", "playing": "playing", "result_wait": "result",
               "again": "result"}
PORTS_RENEW = 60.0           # the router forwards are renewed about once a minute (600 s lease)
NO_ROUTE = "192.0.2.1"       # (TEST-NET-1: the interface toward the default route; no packet is sent)
# the driver's own "result sent, waiting for the lobby" lines: there is no lobby here (the window says result_wait)
_LOBBY_WAIT_TEXTS = ("Result sent; waiting for the lobby...",
                     "Result sent (the games went out of sync on {frames} frames); waiting for the lobby...")


def build_id(build):
    """The build id the handshake compares: the window hands over the tab's BuildInfo (its build_id, as the lobby
    sends it); a plain string is taken as it is; anything else is "" (the handshake then refuses to start)."""
    b = getattr(build, "build_id", build)
    return b if isinstance(b, str) else ""


def _quiet(fn, *args, **kw):
    """Call fn; a failure is logged, never raised (close paths)."""
    try:
        return fn(*args, **kw)
    except Exception:  # noqa: BLE001 -- closing must always finish
        log.exception("Play by IP: %s", getattr(fn, "__name__", fn))
        return None


class DirectPlay:
    """The controller of one Play by IP window. See the module text and DESIGN_P1 3.2."""

    def __init__(self, *, build, name, char, table, launch, workdir, settings, game_files=(), caps=(),
                 mode="auto", tcp_port=None, udp_port=None, ingame_rematch=None, ingame_labels=None,
                 always_left=None, screen_side=None, driver_hook=None, make_mapper=None, test_inbound=None):
        if table is None:
            from . import fighters
            table = fighters.table()
        self.build = build_id(build)
        self.name = dm._clean_name(name)
        self.char = char if isinstance(char, str) else "random"
        self.table = table
        self.launch = launch
        self.workdir = workdir
        self.settings = settings if settings is not None else {}
        self.game_files = tuple(game_files or ())
        self.caps = dm._own_caps(caps)
        self.mode = mode
        self.tcp_port = dm.tcp_port() if tcp_port is None else int(tcp_port)
        self.udp_port = dm.udp_port() if udp_port is None else int(udp_port)
        self.ingame_rematch = ingame_rematch
        self.ingame_labels = ingame_labels
        self.always_left = always_left
        self.screen_side = screen_side
        self.driver_hook = driver_hook
        self.make_mapper = make_mapper
        self.test_inbound = test_inbound
        # limits: instance attributes (tests shorten them)
        self.host_limit = dm.HOST_LIMIT
        self.ports_renew = PORTS_RENEW
        self.clock = time.monotonic
        # what the window reads
        self.state = "idle"
        self.status = ("idle", {})
        self.info = {}
        self.role = None
        self.driver = None
        self.client = None
        # inside
        self._notes = queue.Queue()          # worker -> tick(): ("ports", result) ("link", link) ("join_fail", ...)
        self._changed = False
        self._closed = False
        self._listener = None
        self._host_since = None
        self._ports = None                   # HostPorts of this hosting
        self._ports_stop = None              # threading.Event of its worker
        self._ports_threads = []
        self._udp_ext = None                 # the router's outside UDP port when it is not udp_port
        self._cancel = None                  # threading.Event of the joiner's connect
        self._join_thread = None
        self._target = None                  # (ip, port) the joiner connects to
        self._link_ip = None                 # the candidate's / peer's address (the listener's fail / ok)
        self._started = False                # a match of the current session has started (the listener is done)
        self._own_stop = False               # the player pressed Stop / Leave in this session
        self._end_threads = []
        self._end_drivers = []
        self._can_flag = None                # {"ok": bool}: the session's can_continue, kept by tick() (Tk thread)
        self._old_clients = []               # sessions left before their worker ended (joined in close())

    # ------------------------------------------------------------------ properties
    @property
    def busy(self):
        return self.state not in ("idle", "ended")

    # ------------------------------------------------------------------ host / join
    def host(self):
        """Start hosting: the listener (bound here, fast) and the router worker. False + status when a port is
        taken (or the controller is closed or busy). Returns within a fraction of a second: every router and
        route-table call runs on t5direct-ports."""
        if self._closed or self.busy:
            return False
        self._reset("host")
        if not direct_link.udp_free(self.udp_port):
            self._set("idle", ("port_udp_busy", {"port": self.udp_port}))
            return False
        hello = {"build": self.build, "name": self.name, "caps": list(self.caps)}
        lst = direct_link.HostListener(hello, self._on_link, tcp_port=self.tcp_port, table=self.table)
        try:
            lst.start()
        except DirectError as e:
            self._set("idle", (e.reason, dict(e.params or {})))
            return False
        self._listener = lst
        self._host_since = self.clock()
        enabled = direct_ports.enabled(self.settings, self.make_mapper)
        self.info = {"lan_ip": self._quick_lan_ip(), "public_ip": None, "tcp": lst.port, "udp": self.udp_port,
                     "tcp_ext": None, "udp_ext": None, "ports": "working" if enabled else "off", "strangers": 0}
        hp = direct_ports.HostPorts(enabled, make_mapper=self.make_mapper)
        stop = threading.Event()
        self._ports, self._ports_stop = hp, stop
        th = threading.Thread(target=self._ports_run, args=(hp, stop, lst.port, self.udp_port),
                              name="t5direct-ports", daemon=True)
        self._ports_threads.append(th)
        th.start()
        self._set("hosting", ("host_wait", {}))
        log.info("Play by IP: hosting on TCP %d, game UDP %d (router ports %s)", lst.port, self.udp_port,
                 "on" if enabled else "off")
        return True

    def join(self, address):
        """Connect to the host at `address` ("a.b.c.d" or "a.b.c.d:port"). False + status when the address is
        not accepted (or the controller is closed or busy)."""
        if self._closed or self.busy:
            return False
        self._reset("join")
        try:
            ip, port = dm.parse_address(address, default_port=self.tcp_port)
        except DirectError as e:
            self._set("idle", (e.reason, dict(e.params or {})))
            return False
        self._target = (ip, port)
        self._cancel = threading.Event()
        hello = {"build": self.build, "name": self.name, "char": self.char, "caps": list(self.caps)}
        th = threading.Thread(target=self._connect_run, args=((ip, port), hello, self._cancel),
                              name="t5direct-connect", daemon=True)
        self._join_thread = th
        th.start()
        self._set("connecting", ("join_connecting", {}))
        return True

    def stop(self):
        """Stop hosting, cancel a join, or leave the session. Idempotent."""
        if self._closed or not self.busy:
            return
        self._own_stop = True
        st = self.state
        if self.client is not None and self._started:
            # a session with a game: leave; the session's own end (tick) closes the driver and its game
            self.client.leave("left")
            return
        if self.client is not None:
            self._abandon_client("left")
        if st == "connecting" and self._cancel is not None:
            self._cancel.set()
        reason = "stopped" if self.role == "host" else ("left_me" if st != "connecting" else "idle")
        self._end_all(reason, {})

    def play_again(self):
        """My vote: yes (the driver adds whether my game can go on: keep)."""
        if self._closed or self.driver is None or self.state != "result":
            return
        try:
            self.driver.rematch(None, True)
        except Exception:  # noqa: BLE001 -- a vote that fails must not break the window
            log.exception("Play by IP: play again")

    def close(self, wait=3.0):
        """Stop everything this controller owns: hosting, the join, the session (leave), its game
        (driver.close()), the router forwards. Safe from any state, twice, while workers run; never raises.
        Waits at most about `wait` seconds for the workers."""
        if self._closed:
            return
        self._closed = True
        end = time.monotonic() + max(0.0, float(wait))
        try:
            if self._cancel is not None:
                self._cancel.set()
            cl, drv = self.client, self.driver
            self.client = self.driver = None
            if cl is not None:
                if self._started:
                    _quiet(cl.leave, "left")         # (queued first: the other PC reads "left", not "closed")
                _quiet(cl.close)
                self._old_clients.append(cl)
            self._stop_listener()
            self._stop_ports()
            if drv is not None:
                _quiet(drv.close)
                drv.launch = None
            for th in list(self._end_threads) + list(self._ports_threads) + [self._join_thread]:
                if th is not None and th is not threading.current_thread():
                    th.join(max(0.0, end - time.monotonic()))
            for c in self._old_clients:
                _quiet(c.join, max(0.0, end - time.monotonic()))
                link = getattr(c, "link", None)
                if link is not None and hasattr(link, "join"):
                    _quiet(link.join, max(0.0, end - time.monotonic()))
            self._drain_late_links()
        except Exception:  # noqa: BLE001 -- close never raises
            log.exception("Play by IP: close")
        # the window's bound methods: dropped here, on the Tk thread, never by a worker that ends later
        self.launch = self.driver_hook = None
        for _th, d in self._end_drivers:
            d.launch = None
        self._end_drivers = []
        if self.busy:
            self.state = "ended"
            self.status = ("left_me" if self._started else ("stopped" if self.role == "host" else "idle"), {})
            self.info["ended"] = self.status[0]

    # ------------------------------------------------------------------ the timer
    def tick(self):
        """Call every 100 ms on the Tk thread. True when state, status or info changed."""
        if self._closed:
            return False
        self._worker_notes()
        if self.client is not None:
            self._client_events()
        if self.driver is not None:
            self._driver_notes()
        self._keep_can_continue()
        self._host_timers()
        changed, self._changed = self._changed, False
        return changed

    # ------------------------------------------------------------------ workers (their own threads)
    def _ports_run(self, hp, stop, tcp, udp):
        try:
            res = hp.open(tcp, udp)
            self._notes.put(("ports", hp, res))
            while not stop.wait(self.ports_renew):
                hp.tick()
        except Exception:  # noqa: BLE001 -- a router that fails is "none", never a crash
            log.exception("Play by IP: router worker")
        finally:
            hp.close()

    def _connect_run(self, target, hello, cancel):
        try:
            link = direct_link.connect(target, hello, cancel=cancel)
        except DirectError as e:
            self._notes.put(("join_fail", cancel, e.reason, dict(e.params or {})))
            return
        except Exception:  # noqa: BLE001 -- a bug of ours: the attempt ends with a reason, not a dead window
            log.exception("Play by IP: connect")
            self._notes.put(("join_fail", cancel, "protocol", {}))
            return
        self._notes.put(("link", cancel, link))

    def _on_link(self, link):
        """The listener hands a welcomed joiner over (its thread; must return at once)."""
        self._notes.put(("link", None, link))

    # ------------------------------------------------------------------ tick parts
    def _worker_notes(self):
        while True:
            try:
                n = self._notes.get_nowait()
            except queue.Empty:
                return
            kind = n[0]
            if kind == "ports":
                self._ports_result(n[1], n[2])
            elif kind == "link":
                self._new_link(n[1], n[2])
            elif kind == "join_fail":
                if n[1] is self._cancel and self.state == "connecting":
                    reason = "idle" if n[2] == "stopped" else n[2]
                    params = dict(n[3])
                    if reason == "unreachable":
                        params.setdefault("port", self._target[1] if self._target else self.tcp_port)
                    self._end_all(reason, params)

    def _ports_result(self, hp, res):
        if hp is not self._ports:
            return                                   # (an earlier hosting's)
        state = res.get("state") or "none"
        public = res.get("public_ip")
        if state == "open" and not public:
            state = "open_noaddr"
        ext_udp = res.get("udp")
        self._udp_ext = ext_udp if ext_udp and ext_udp != self.udp_port else None
        self.info.update(ports=state, public_ip=public, tcp_ext=res.get("tcp"), udp_ext=res.get("udp"))
        if res.get("lan_ip"):
            self.info["lan_ip"] = res["lan_ip"]
        self._changed = True

    def _new_link(self, cancel, link):
        if self.role == "host" and cancel is None and self.state == "hosting" and self.client is None \
                and self._listener is not None:
            self._link_ip = link.peer_ip
            self._take_link(link)
            return
        if self.role == "join" and cancel is not None and cancel is self._cancel and self.state == "connecting":
            ip, port = self._target
            self._link_ip = ip
            self.info = {"address": ip if port == self.tcp_port else f"{ip}:{port}"}
            self._take_link(link)
            return
        _quiet(link.close)                           # (it came after a Stop, or a second one)
        if self.role == "host" and cancel is None and self._listener is not None and self.client is None:
            self._listener.set_busy(False)

    def _take_link(self, link):
        """A welcomed link: the session (DirectClient) and its MatchDriver, built like tk_tab._make_driver."""
        client = DirectClient(link, table=self.table, name=self.name, char=self.char, caps=self.caps,
                              udp_port=self.udp_port, udp_ext=self._udp_ext if self.role == "host" else None,
                              inbound=self.test_inbound)
        settings = self.settings
        try:
            input_delay = settings.get("input_delay")
        except AttributeError:
            input_delay = None
        try:
            driver = MatchDriver(client, self.launch, self.workdir, table=self.table, mode=self.mode,
                                 game_files=self.game_files, async_calls=True, ask_manual=False,
                                 input_delay=input_delay, always_left=self.always_left,
                                 screen_side=self.screen_side, ingame_rematch=self.ingame_rematch)
            if self.ingame_labels:
                driver.ingame_labels(self.ingame_labels)
            if self.driver_hook is not None:
                self.driver_hook(driver)
        except Exception:  # noqa: BLE001 -- no driver: this link cannot play
            log.exception("Play by IP: no match driver")
            _quiet(link.close)
            if self.role == "host":
                self._listener.set_busy(False)
                return
            self._end_all("game_failed", {})
            return
        # The worker asks can_continue(); the Tk thread keeps the answer (tick). A bound driver.connected_game here
        # made a cycle client -> driver -> client that held the closed window (its Tk variables) until the cyclic
        # collector freed it on any thread, and read the game log from the worker beside the Tk thread.
        flag = {"ok": False}
        client.can_continue = lambda: flag["ok"]
        self._can_flag = flag
        self.client, self.driver = client, driver
        self._started = False
        self.info.update(name=client.peer_name, link="ok", again=False)
        client.start()
        self._set("opening", ("host_candidate", {"name": client.peer_name}) if self.role == "host"
                  else ("opening", {"name": client.peer_name}))

    def _client_events(self):
        c = self.client
        while self.client is c:
            try:
                ev = c.events.get_nowait()
            except queue.Empty:
                break
            if ev.get("t") == "direct":
                self._session_note(c, ev)
                continue
            if ev.get("t") == "match_start" and not self._started:
                self._match_started()
            if self.driver is not None:
                try:
                    self.driver.on_event(ev)
                except Exception:  # noqa: BLE001 -- one event must not stop the session's display
                    log.exception("Play by IP: driver event %s", ev.get("t"))
        if self.client is c:
            self._sync_info(c)

    def _session_note(self, c, n):
        kind = n.get("note")
        if kind == "status":
            key, params = n.get("key"), dict(n.get("params") or {})
            if key == "opening" and self.role == "host" and not self._started:
                key = "host_candidate"
            self.status = (key, params)
            self._changed = True
        elif kind == "phase":
            st = PHASE_STATE.get(n.get("phase"))
            if st is not None and st != self.state:
                self.state = st
                self._changed = True
        elif kind == "ended":
            self._session_ended(c, n.get("reason") or "lost", dict(n.get("params") or {}))

    def _sync_info(self, c):
        ci = c.info
        upd = {"name": c.peer_name, "rtt_ms": ci.get("rtt_ms"), "delay": ci.get("delay"),
               "input_delay": ci.get("input_delay"), "outcome": ci.get("outcome"), "winner": ci.get("winner"),
               "score": ci.get("score"), "reason": ci.get("reason"), "link": ci.get("link", "ok"),
               "again": c.phase == "again"}
        for k, v in upd.items():
            if self.info.get(k) != v:
                self.info[k] = v
                self._changed = True

    def _match_started(self):
        self._started = True
        if self.role == "host" and self._listener is not None:
            _quiet(self._listener.ok, self._link_ip)
            self._stop_listener()                    # the session lives on its one connection now
        self._host_since = None

    def _keep_can_continue(self):
        flag, drv = self._can_flag, self.driver
        if flag is None or drv is None or self.client is None or not self._started:
            return
        try:
            flag["ok"] = bool(drv.connected_game())
        except Exception:  # noqa: BLE001 -- a check that fails means "no"
            flag["ok"] = False

    def _driver_notes(self):
        drv = self.driver
        try:
            notes = drv.poll()
        except Exception:  # noqa: BLE001
            log.exception("Play by IP: driver poll")
            return
        for n in notes:
            k = n.get("kind")
            if k == "status":
                text = n.get("text")
                if n.get("return_notice") or not isinstance(text, str) or self._lobby_wait(text):
                    continue
                if self.client is not None and self.client.phase == "result_wait":
                    continue                         # (the window shows result_wait)
                if self.info.get("detail") != text:
                    self.info["detail"] = text
                    self._changed = True
            elif k == "game_state":
                if self.info.get("game_state") != n.get("state"):
                    self.info["game_state"] = n.get("state")
                    self._changed = True
            elif k == "firewall_suspect":
                if not self.info.get("firewall_suspect"):
                    self.info["firewall_suspect"] = True
                    self._changed = True
            # rematch_offer (the session's again_offer says it), ingame_vote (the driver sent the vote),
            # ingame_ui_fallback, return_to_lobby, game_closed (the driver reports the game's end to the session
            # itself): nothing to do here

    @staticmethod
    def _lobby_wait(text):
        """One of the driver's "Result sent ... waiting for the lobby" lines (English or translated)."""
        try:
            from .i18n import t
            # literal texts (the driver's own), so the catalog check sees no t(variable) here
            forms = [t("Result sent; waiting for the lobby..."),
                     t("Result sent (the games went out of sync on {frames} frames); waiting for the lobby...",
                       frames="\x00")]
        except Exception:  # noqa: BLE001
            forms = []
        forms += [_LOBBY_WAIT_TEXTS[0], _LOBBY_WAIT_TEXTS[1].replace("{frames}", "\x00")]
        for form in forms:
            head, sep, tail = form.partition("\x00")
            if (not sep and text == form) or (sep and text.startswith(head) and text.endswith(tail)
                                                and len(text) > len(head) + len(tail)):
                return True
        return False

    def _host_timers(self):
        if self.state == "hosting" and self.client is None and self._listener is not None:
            n = self._listener.strangers
            if self.info.get("strangers") != n:
                self.info["strangers"] = n
                self._changed = True
            if self._host_since is not None and self.clock() - self._host_since >= self.host_limit:
                log.info("Play by IP: nobody joined in %.0f s; hosting stopped", self.host_limit)
                self._end_all("host_timeout", {})

    # ------------------------------------------------------------------ endings
    def _session_ended(self, c, reason, params):
        """The session's worker ended (its 'ended' note)."""
        if c is not self.client:
            return
        drv = self.driver
        self.client = self.driver = None
        started = self._started
        if self.role == "host" and not started and self._listener is not None and reason != "port_udp_busy" \
                and not self._own_stop:
            # a candidate whose opening failed: counted (from its second failure barred for a while); hosting goes on
            _quiet(self._listener.fail, self._link_ip)
            if drv is not None:
                _quiet(drv.close)
                drv.launch = None
            self._old_clients.append(c)
            self.info.pop("name", None)
            log.info("Play by IP: a joiner's opening failed (%s); still hosting", reason)
            self._set("hosting", ("host_wait", {}))
            return
        if reason == "left_me" and started and not self._own_stop and drv is not None and drv.game is None:
            reason = "game_failed"                  # (the driver gave the match up: its game did not start)
        keep_result = (reason == "restart" and isinstance(self.status, tuple)
                       and str(self.status[0]).startswith("result_") and not self.info.get("again"))
        self._old_clients.append(c)
        if drv is not None:
            self._close_driver(drv)
        self._end_all(reason, params, keep_status=keep_result)

    def _close_driver(self, drv):
        """driver.close() stops its game (ctl quit, up to 3 s, then stop): off the Tk thread when a game runs."""
        if getattr(drv, "game", None) is None:
            _quiet(drv.close)
            drv.launch = None
            return
        th = threading.Thread(target=_quiet, args=(drv.close,), name="t5direct-end", daemon=True)
        self._end_drivers.append((th, drv))  # (its launch is dropped on the Tk thread: _reset, close)
        self._end_threads.append(th)
        th.start()

    def _abandon_client(self, reason):
        c, drv = self.client, self.driver
        self.client = self.driver = None
        if c is not None:
            _quiet(c.leave, reason)                  # (sent by its worker; the other PC reads it, not a lost link)
            self._old_clients.append(c)
        if drv is not None:
            self._close_driver(drv)

    def _end_all(self, reason, params, keep_status=False):
        """The attempt or the session is over: listener, router forwards, session; state ended."""
        if self.client is not None:
            self._abandon_client("left")
        self._stop_listener()
        self._stop_ports()
        if self._cancel is not None:
            self._cancel.set()
        self._host_since = None
        self.info["ended"] = reason
        self.info["again"] = False
        # the driver's last line ("Playing against ...", the lobby's "it counts as a loss") is not true any more
        self.info.pop("detail", None)
        if keep_status:
            self.state = "ended"
            self._changed = True
        else:
            self._set("ended", (reason, params))
        log.info("Play by IP: ended (%s)", reason)

    def _stop_listener(self):
        lst, self._listener = self._listener, None
        if lst is not None:
            _quiet(lst.stop)

    def _stop_ports(self):
        hp, stop = self._ports, self._ports_stop
        self._ports = self._ports_stop = None
        if stop is not None:
            stop.set()
        if hp is not None and not hp.closed:
            # (open() may still be asking the router: close() makes it map nothing more and removes what is there)
            th = threading.Thread(target=hp.close, name="t5direct-ports", daemon=True)
            self._ports_threads.append(th)
            th.start()

    def _drain_late_links(self):
        while True:
            try:
                n = self._notes.get_nowait()
            except queue.Empty:
                return
            if n[0] == "link":
                _quiet(n[2].close)

    # ------------------------------------------------------------------ helpers
    def _reset(self, role):
        self.role = role
        self.info = {}
        self._started = False
        self._own_stop = False
        self._udp_ext = None
        self._link_ip = None
        self._target = None
        self._end_threads = [th for th in self._end_threads if th.is_alive()]
        for th, d in self._end_drivers:
            if not th.is_alive():
                d.launch = None
        self._end_drivers = [(th, d) for th, d in self._end_drivers if th.is_alive()]
        self._ports_threads = [th for th in self._ports_threads if th.is_alive()]
        self._old_clients = [c for c in self._old_clients if not c.ended]

    def _set(self, state, status):
        self.state = state
        self.status = status
        self._changed = True

    @staticmethod
    def _quick_lan_ip():
        """The home network address shown at once (no packet, no child process); the router worker refines it."""
        b = nat.bind_ip()
        if b != "0.0.0.0":
            return b
        return portmap.local_ip_toward(NO_ROUTE)
