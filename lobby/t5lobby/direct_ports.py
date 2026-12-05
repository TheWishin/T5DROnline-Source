"""Play by IP: the host's router forwards and the host's addresses (docs/ONLINE.md "Play by IP").

A Play by IP host needs two ports open on its home router: the TCP setup port (7810) and the game's UDP port
(7811). HostPorts asks the router for both through portmap.PortMapper (PCP, then NAT-PMP, then UPnP IGD), keeps
them with a short lease (600 s, renewed by tick()) and removes them in close(). The public address comes from
the router only; no outside "what is my IP" service is ever asked.

    hp = HostPorts(enabled(app.settings))
    info = hp.open(7810, 7811)      # {"state", "backend", "public_ip", "tcp", "udp", "lan_ip"}
    ...                             # hp.tick() about once a minute while hosting and playing
    hp.close()                      # Stop, leave, window close, launcher close

States of open():
    off      router ports are not used (the setting, T5_PORTMAP=0, a loopback bind, or close() came first)
    none     no router answered, or it mapped neither port, or it only gives permanent UPnP mappings
    partial  one of the two ports was mapped
    open     both ports were mapped; public_ip is the router's public address or None when it gave none
    shared   at least one port was mapped, but the router's own outside address is not public (100.64.0.0/10,
             192.0.0.0/24, 198.18.0.0/15: DS-Lite / CGNAT; or a private address: a second router in front)

The router may map another external port than asked (PCP / NAT-PMP): "tcp" and "udp" are the external ports
the router gave, None when that port was not mapped.

Threads: every method may block for seconds (route.exe, PCP / NAT-PMP retries, SSDP, SOAP calls). Call open(),
tick(), lan_ip() and close() from ONE worker thread, never from the Tk thread. The one exception: close() may
also come from another thread while open() still runs; it then waits at most for the router call in progress,
and open() maps nothing more.

Tests never reach a real router: lobby/tests/util.py sets T5_PORTMAP=0 and T5_NET_BIND=127.0.0.1, and either
one keeps HostPorts off unless a test injects make_mapper (a PortMapper pointed at a fake router).
"""
import ipaddress
import logging
import struct
import threading

from . import nat, portmap

log = logging.getLogger("t5lobby.direct_ports")

LIFETIME = 600          # seconds; a crash leaves the forwards for at most this long
NO_ROUTE = "192.0.2.1"  # TEST-NET-1: only used to pick the outgoing interface (no packet is sent)

# Explicit ranges: ipaddress.is_private / is_global call the documentation ranges (203.0.113.0/24 ...) private
# and 100.64.0.0/10 neither private nor global, which is not what a player's router means.
_SHARED = tuple(ipaddress.IPv4Network(n) for n in ("100.64.0.0/10", "192.0.0.0/24", "198.18.0.0/15"))
_PRIVATE = tuple(ipaddress.IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
                                                     "169.254.0.0/16", "127.0.0.0/8"))
_BAD = tuple(ipaddress.IPv4Network(n) for n in ("0.0.0.0/8", "224.0.0.0/4", "240.0.0.0/4"))

_MAP_ERRORS = (portmap.PortMapError, OSError, ValueError, struct.error)


def address_kind(ip):
    """'public' | 'shared' | 'private' | 'bad' for an IPv4 address given as text.

    shared  = carrier-grade NAT / DS-Lite / benchmarking (100.64.0.0/10, 192.0.0.0/24, 198.18.0.0/15)
    private = 10/8, 172.16/12, 192.168/16, link-local 169.254/16, loopback 127/8
    bad     = not a plain IPv4 address, 0.0.0.0/8, multicast 224.0.0.0/4, 240.0.0.0/4 (broadcast included)
    public  = every other IPv4 address (documentation ranges included: the test routers use them)"""
    if not isinstance(ip, str) or not ip or len(ip) > 15:
        return "bad"
    try:
        a = ipaddress.IPv4Address(ip)
    except ValueError:
        return "bad"
    if str(a) != ip:            # no leading zeros, spaces or other spellings
        return "bad"
    if any(a in n for n in _BAD):
        return "bad"
    if any(a in n for n in _SHARED):
        return "shared"
    if any(a in n for n in _PRIVATE):
        return "private"
    return "public"


def _loopback_bind():
    try:
        return ipaddress.IPv4Address(nat.bind_ip()).is_loopback
    except ValueError:
        return False


def _environment_allows():
    """T5_PORTMAP is not off and the game / listener does not bind a loopback address (T5_NET_BIND=127.0.0.1:
    every player is on this PC, a router has nothing to forward)."""
    return portmap.portmap_allowed() and not _loopback_bind()


def enabled(settings, make_mapper=None):
    """Whether a host may ask its router for the forwards.

    True when make_mapper is given (tests: a mapper on a fake router). Otherwise all of: the launcher setting
    router_ports (default on), portmap.portmap_allowed() (T5_PORTMAP), and nat.bind_ip() not loopback."""
    if make_mapper is not None:
        return True
    try:
        on = bool((settings or {}).get("router_ports", True))
    except AttributeError:
        on = False
    return on and _environment_allows()


class HostPorts:
    """The router forwards of one Play by IP host. Every method may block: ONE worker thread only (close() may
    also come from another thread while open() runs, see the module text)."""

    def __init__(self, enabled, make_mapper=None, lifetime=LIFETIME):
        self.enabled = bool(enabled)
        self.make_mapper = make_mapper
        self.lifetime = lifetime
        self.mapper = None
        self.result = self._info("off")
        self._lock = threading.Lock()      # serializes the router calls of open / tick / close
        self._closed = False

    # ------------------------------------------------------------------ helpers
    def _active(self):
        """Enabled, and (without an injected mapper) the environment still allows the real router."""
        if not self.enabled:
            return False
        if self.make_mapper is not None:
            return True
        return _environment_allows()          # second line of defence: never the real router in tests

    def _make(self):
        if self.make_mapper is not None:
            return self.make_mapper()
        return portmap.PortMapper(lifetime=self.lifetime)

    def _info(self, state, backend=None, public_ip=None, tcp=None, udp=None, lan_ip=None):
        return {"state": state, "backend": backend, "public_ip": public_ip, "tcp": tcp, "udp": udp,
                "lan_ip": lan_ip}

    def lan_ip(self):
        """This PC's address in the home network (the one the router forwards to), or None.

        A specific T5_NET_BIND address wins (the listener binds only that one); else the address the router
        forward points at; else the interface toward the gateway or, before discovery, toward the default
        route. No packet is sent and route.exe is not run here."""
        b = nat.bind_ip()
        if b != "0.0.0.0":
            return b
        m = self.mapper
        ip = getattr(m, "local_ip", None) if m is not None else None
        if ip and address_kind(ip) in ("private", "public", "shared") and ip != "127.0.0.1":
            return ip
        gw = getattr(m, "gateway", None) if m is not None else None
        return portmap.local_ip_toward(gw or NO_ROUTE)

    def _lease_of(self, proto, ext):
        try:
            return self.mapper.mappings[(proto, ext)][1]
        except (KeyError, IndexError, TypeError, AttributeError):
            return None

    def _remove_all_locked(self):
        m = self.mapper
        if m is None:
            return
        try:
            m.remove_all()
        except Exception as e:      # noqa: BLE001 -- PortMapper swallows per mapping; a duck-typed one may not
            log.warning("router: removing the Play by IP forwards failed: %s", e)

    # ------------------------------------------------------------------ the API
    def open(self, tcp_port, udp_port):
        """Map TCP tcp_port and UDP udp_port to this PC. Blocks (up to ~10 s with no router). Never raises.
        -> {"state", "backend", "public_ip", "tcp", "udp", "lan_ip"} (also kept in self.result)."""
        if self._closed or not self._active():
            self.result = self._info("off", lan_ip=self.lan_ip())
            return self.result
        with self._lock:
            if self._closed:
                self.result = self._info("off", lan_ip=self.lan_ip())
                return self.result
            self._remove_all_locked()           # a second open() starts from nothing
            try:
                m = self._make()
            except Exception as e:      # noqa: BLE001
                log.info("router: no port mapper: %s", e)
                self.result = self._info("none", lan_ip=self.lan_ip())
                return self.result
            self.mapper = m
        # discovery without the lock: close() must not wait for it (seconds with no router)
        try:
            found = bool(m.discover())
        except Exception as e:      # noqa: BLE001 -- no router to talk to is the normal case
            log.info("router: discovery failed: %s", e)
            found = False
        backend = getattr(getattr(m, "backend", None), "name", None)
        if self._closed:
            self.result = self._info("off", backend=backend, lan_ip=self.lan_ip())
            return self.result
        if not found:
            log.info("router: no PCP / NAT-PMP / UPnP router answered; the host forwards the ports by hand")
            self.result = self._info("none", lan_ip=self.lan_ip())
            return self.result
        ext = {}
        permanent = False
        with self._lock:
            for proto, port in (("TCP", tcp_port), ("UDP", udp_port)):
                if self._closed:
                    break
                try:
                    got = m.add(proto, port)
                except _MAP_ERRORS as e:
                    log.info("router: no forward for %s %d: %s", proto, port, e)
                    continue
                if self._lease_of(proto, got) == 0:
                    # permanent-only UPnP: a crash would leave the forward for good -- not used (as GamePortMapper)
                    permanent = True
                    log.info("router: %s gives permanent forwards only; not used", backend)
                    break
                ext[proto] = got
            if self._closed or permanent:
                self._remove_all_locked()
                state = "off" if self._closed else "none"
                self.result = self._info(state, backend=backend, lan_ip=self.lan_ip())
                return self.result
            public = None
            if ext:
                try:
                    public = m.external_ip()        # after the adds: PCP learns it from the MAP answer
                except _MAP_ERRORS as e:
                    log.info("router: no outside address: %s", e)
                    public = None
            kind = address_kind(public) if public is not None else None
            if kind == "bad":
                public = None
            if not ext:
                state = "none"
            elif kind in ("shared", "private"):
                state = "shared"
            elif len(ext) == 2:
                state = "open"
            else:
                state = "partial"
            self.result = self._info(state, backend=backend, public_ip=public, tcp=ext.get("TCP"),
                                     udp=ext.get("UDP"), lan_ip=self.lan_ip())
            log.info("router: Play by IP forwards %s (%s): TCP %s, UDP %s", state, backend,
                     ext.get("TCP"), ext.get("UDP"))
            return self.result

    def tick(self):
        """Renew the forwards past half their lease. Call about once a minute while hosting and playing."""
        if self._closed:
            return
        with self._lock:
            m = self.mapper
            if self._closed or m is None or not getattr(m, "mappings", None):
                return
            try:
                m.renew()
            except Exception as e:      # noqa: BLE001 -- PortMapper logs per mapping already
                log.warning("router: renewing the Play by IP forwards failed: %s", e)

    def close(self):
        """Remove every forward. Safe twice, from any state, and while open() runs on another thread (open()
        then maps nothing more). Never raises."""
        self._closed = True
        with self._lock:
            self._remove_all_locked()
        st = self.result.get("state")
        if st not in ("off", "none"):
            self.result = self._info("off", lan_ip=self.result.get("lan_ip"))

    @property
    def closed(self):
        return self._closed
