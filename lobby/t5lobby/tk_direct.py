"""Play by IP window (direct_match.py): one friend hosts, the other types the host's IP address.

No account and no lobby server. Casual only, and nothing is reported anywhere. The host picks the fighters
and the stage (random, seeded) and sends them with the setup, so both games start the same direct fight.
Ports: the host listens for the setup on TCP 7810 and plays on UDP 7811; the joiner plays on UDP 7812. The
host's router has to forward TCP 7810 and UDP 7811 (no hole punching here).

Threads only do the network part; every Tk call happens on the window's own thread through `after` polling.
"""
import queue
import random
import socket
import threading
import tkinter as tk
from tkinter import ttk

from . import direct_match, fighters
from .i18n import t

HOST_PORT = direct_match.DEFAULT_PORT   # TCP setup, host side
HOST_UDP = 7811                         # the host's game port (forward it)
JOIN_UDP = 7812                         # the joining game's port
POLL_MS = 150
ROUNDS = 3


def local_ip():
    """This PC's address on the local network (no packet is sent: a UDP connect only picks the route)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return "?"


def open_window(tab):
    """Open the Play by IP window for the Online tab `tab` (one window per click; the last one stays)."""
    win = getattr(tab, "_direct_win", None)
    if win is not None:
        try:
            if win.win.winfo_exists():
                win.win.lift()
                return win
        except tk.TclError:
            pass
    tab._direct_win = DirectPlay(tab)
    return tab._direct_win


class DirectPlay:
    def __init__(self, tab):
        self.tab = tab
        self.app = tab.app
        self.q = queue.Queue()
        self.server = None
        self.busy = False
        self.win = tk.Toplevel(tab.parent)
        self.win.title(t("Play by IP"))
        self.win.transient(tab.parent.winfo_toplevel())
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        box = ttk.Frame(self.win, padding=16)
        box.pack(fill="both", expand=True)
        ttk.Label(box, wraplength=520, justify="left", text=t(
            "Play a friend directly by IP address. No account and no lobby server: a casual match, not reported "
            "anywhere. One of you hosts, the other types the host's IP address. The host's router must forward "
            "TCP 7810 and UDP 7811.")).pack(anchor="w")

        host = ttk.LabelFrame(box, text="  " + t("Host") + "  ", padding=(12, 8))
        host.pack(fill="x", pady=(12, 0))
        self.host_btn = ttk.Button(host, text=t("Start hosting"), command=self.start_host)
        self.host_btn.pack(anchor="w")
        self.host_info = tk.StringVar(value=t("Your address on this network: {ip}", ip=local_ip()))
        ttk.Label(host, textvariable=self.host_info, wraplength=520, justify="left").pack(anchor="w", pady=(6, 0))

        join = ttk.LabelFrame(box, text="  " + t("Join") + "  ", padding=(12, 8))
        join.pack(fill="x", pady=(12, 0))
        row = ttk.Frame(join)
        row.pack(anchor="w")
        ttk.Label(row, text=t("Host's IP address:")).pack(side="left")
        self.ip_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.ip_var, width=24).pack(side="left", padx=(8, 8))
        self.join_btn = ttk.Button(join, text=t("Join"), command=self.start_join)
        self.join_btn.pack(anchor="w", pady=(8, 0))

        self.status = tk.StringVar(value="")
        ttk.Label(box, textvariable=self.status, wraplength=520, justify="left").pack(anchor="w", pady=(12, 0))
        self.win.after(POLL_MS, self._poll)

    # ------------------------------------------------------------------ helpers
    def _say(self, text):
        self.status.set(text)

    def _build(self):
        """(build id, None) or (None, the reason): the same check the lobby makes before a match."""
        info, err = self.tab._build_info()
        if info is None:
            return None, err or t("The game is not built.")
        return info.build_id, None

    def _name(self):
        return (self.tab.name_var.get() or "").strip()[:40] or "Player"

    def _game_running(self):
        """A game of this launcher is still running: start_game would hand that one back, not start a new one."""
        game = getattr(self.app, "game", None)
        try:
            return game is not None and bool(game.running())
        except Exception:      # noqa: BLE001 -- a status check must never stop the window
            return False

    def _set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.host_btn.configure(state=state)
        self.join_btn.configure(state=state)

    # ------------------------------------------------------------------ host
    def start_host(self):
        if self.busy:
            return
        if self._game_running():
            return self._say(t("A game is already running in this launcher. Close it first."))
        build, err = self._build()
        if build is None:
            return self._say(err)
        try:
            self.server = direct_match.listen(HOST_PORT)
        except OSError as e:
            self.server = None
            return self._say(t("Cannot listen on TCP port {port}: {error}", port=HOST_PORT, error=e))
        self._set_busy(True)
        self.host_info.set(t("Waiting for your friend. Your address on this network: {ip}. Give your friend your "
                             "public IP address if you are not on the same network.", ip=local_ip()))
        self._say(t("Waiting for your friend..."))
        threading.Thread(target=self._host_worker, args=(self.server, build, self._name()), daemon=True).start()

    def _host_worker(self, server, build, name):
        try:
            rng = random.SystemRandom()
            p1, p2, stage = self.tab.table.resolve(fighters.RANDOM, fighters.RANDOM, fighters.RANDOM,
                                                   rng.getrandbits(32))
            fight = self.tab.table.fight_env(p1, p2, stage, ROUNDS)
            info, _join, setup = direct_match.host_setup(server, build=build, udp_port=HOST_UDP, name=name,
                                                         fight=fight, rounds=ROUNDS, rng=rng)
            setup["peer"] = info["peer"]
            self.q.put(("start", "host", setup, build))
        except direct_match.SetupError as e:
            self.q.put(("error", e.reason, e.detail))
        except OSError as e:          # the window closed the listener while we waited
            self.q.put(("error", "closed", str(e)))
        finally:
            try:
                server.close()
            except OSError:
                pass

    # ------------------------------------------------------------------ join
    def start_join(self):
        if self.busy:
            return
        ip = self.ip_var.get().strip()
        if not ip:
            return self._say(t("Type the host's IP address first."))
        if self._game_running():
            return self._say(t("A game is already running in this launcher. Close it first."))
        build, err = self._build()
        if build is None:
            return self._say(err)
        self._set_busy(True)
        self._say(t("Connecting to {ip}...", ip=ip))
        threading.Thread(target=self._join_worker, args=(ip, build, self._name()), daemon=True).start()

    def _join_worker(self, ip, build, name):
        try:
            setup = direct_match.join_setup(ip, HOST_PORT, build=build, udp_port=JOIN_UDP, name=name)
            self.q.put(("start", "join", setup, build))
        except direct_match.SetupError as e:
            self.q.put(("error", e.reason, e.detail))

    # ------------------------------------------------------------------ main thread
    def _poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "start":
                    _kind, role, setup, build = item
                    self._start_game(role, setup, build)
                elif item[0] == "error":
                    self._failed(item[1], item[2])
        except queue.Empty:
            pass
        if self.win.winfo_exists():
            self.win.after(POLL_MS, self._poll)

    def _start_game(self, role, setup, build):
        my_udp = HOST_UDP if role == "host" else JOIN_UDP
        env = direct_match.game_env(role, my_udp=my_udp, setup=setup, build=build)
        self._stop_server()
        self._set_busy(False)
        game = self.app.start_game(env)
        if game is None:
            return self._say(t("The game did not start. See the launcher's status line."))
        self._say(t("Game started. You play as {role}, casual, input delay {delay} frames.",
                    role=t("host") if role == "host" else t("guest"), delay=setup["delay"]))

    def _failed(self, reason, detail):
        self._stop_server()
        self._set_busy(False)
        texts = {
            "build_mismatch": t("Your friend has another build of the game. Both need the same version."),
            "version": t("Your friend's launcher is too old or too new for Play by IP."),
            "timeout": t("No answer from the other PC. Check the IP address and that the host's ports are open."),
            "unreachable": t("Could not reach the host. Check the IP address and that the host is hosting."),
            "closed": t("Hosting stopped."),
        }
        self._say(texts.get(reason) or t("Play by IP failed: {error}", error=detail or reason))

    def _stop_server(self):
        if self.server is not None:
            try:
                self.server.close()
            except OSError:
                pass
            self.server = None

    def close(self):
        self._stop_server()
        self.tab._direct_win = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass
