"""Play by IP: the host's router forwards (t5lobby/direct_ports.py) against the repo's fake routers on 127.0.0.1.

Never against a real router: util sets T5_PORTMAP=0 and T5_NET_BIND=127.0.0.1, every PortMapper here is pointed
at a fake (gateway 127.0.0.1, a fake's port, ssdp_addr on 127.0.0.1), and the tests of the off switches patch
PortMapper.discover, portmap.default_gateway and Upnp.discover to fail the test when they are called."""
import os
import socket
import threading
import time
import unittest
from unittest import mock

import util  # noqa: F401 -- sys.path, T5_PORTMAP=0, T5_NET_BIND=127.0.0.1
from t5lobby import direct_ports, portmap
from test_hosting import FakeIgd, FakeNatPmp
from test_nat2 import FakePcpRouter

TCP, UDP = 7810, 7811


def _closed_udp_port():
    """A UDP port on 127.0.0.1 nobody listens on: a request there gets an ICMP port-unreachable (fast fail)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Silent:
    """A UDP socket on 127.0.0.1 that reads and never answers (a router that ignores the request)."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]

    def stop(self):
        self.sock.close()


def mapper_on(natpmp_port, ssdp_port=None, cls=portmap.PortMapper, **kw):
    """make_mapper for HostPorts: a real PortMapper that can only reach fakes on 127.0.0.1."""
    if ssdp_port is None:
        ssdp_port = _closed_udp_port()
    return lambda: cls(gateway="127.0.0.1", local_ip="127.0.0.1", natpmp_port=natpmp_port,
                       ssdp_addr=("127.0.0.1", ssdp_port), lifetime=kw.get("lifetime", 600))


def no_router():
    """Patches that fail the test if anything would start talking to a router or read the route table."""
    boom = AssertionError("router contacted")
    return [mock.patch.object(portmap.PortMapper, "discover", side_effect=boom),
            mock.patch.object(portmap, "default_gateway", side_effect=boom),
            mock.patch.object(portmap.Upnp, "discover", side_effect=boom),
            mock.patch.object(portmap.Pcp, "_ask", side_effect=boom),
            mock.patch.object(portmap.NatPmp, "_ask", side_effect=boom)]


class Patched:
    def __init__(self, patches):
        self.patches = patches

    def __enter__(self):
        self.mocks = [p.start() for p in self.patches]
        return self.mocks

    def __exit__(self, *a):
        for p in reversed(self.patches):
            p.stop()


class AddressKindTest(unittest.TestCase):
    def test_table(self):
        table = {
            "203.0.113.9": "public", "198.51.100.7": "public", "192.0.2.1": "public", "8.8.8.8": "public",
            "1.2.3.4": "public", "100.63.255.255": "public", "100.128.0.0": "public", "198.17.255.255": "public",
            "198.20.0.0": "public", "192.0.1.255": "public", "192.0.1.0": "public", "11.0.0.1": "public",
            "172.15.255.255": "public", "172.32.0.0": "public", "223.255.255.255": "public",
            "100.64.0.0": "shared", "100.64.1.2": "shared", "100.127.255.255": "shared",
            "192.0.0.0": "shared", "192.0.0.170": "shared", "192.0.0.255": "shared",
            "198.18.0.0": "shared", "198.19.255.255": "shared",
            "10.0.0.1": "private", "10.255.255.255": "private", "172.16.0.1": "private", "172.31.255.255": "private",
            "192.168.1.20": "private", "169.254.1.1": "private", "127.0.0.1": "private",
            "0.0.0.0": "bad", "0.1.2.3": "bad", "224.0.0.1": "bad", "239.255.255.250": "bad",
            "240.0.0.1": "bad", "255.255.255.255": "bad",
            "": "bad", "abc": "bad", "1.2.3": "bad", "1.2.3.4.5": "bad", "256.1.1.1": "bad", "01.2.3.4": "bad",
            " 1.2.3.4": "bad", "1.2.3.4 ": "bad", "::1": "bad", "2001:db8::1": "bad", "1.2.3.4:7810": "bad",
            "1" * 40: "bad",
        }
        for ip, kind in table.items():
            self.assertEqual(direct_ports.address_kind(ip), kind, ip)
        for v in (None, 3, b"1.2.3.4", ["1.2.3.4"]):
            self.assertEqual(direct_ports.address_kind(v), "bad", repr(v))


class EnabledTest(unittest.TestCase):
    def test_rules(self):
        allowed = {"T5_PORTMAP": "", "T5_NET_BIND": ""}
        with mock.patch.dict(os.environ, allowed):
            self.assertTrue(direct_ports.enabled({"router_ports": True}))
            self.assertTrue(direct_ports.enabled({}))                       # the launcher's default: on
            self.assertTrue(direct_ports.enabled(None))
            self.assertFalse(direct_ports.enabled({"router_ports": False}))
            self.assertFalse(direct_ports.enabled({"router_ports": 0}))
            self.assertFalse(direct_ports.enabled("garbage"))               # no .get(): off
        for off in ("0", "off", "no", "false", "OFF"):
            with mock.patch.dict(os.environ, {"T5_PORTMAP": off, "T5_NET_BIND": ""}):
                self.assertFalse(direct_ports.enabled({"router_ports": True}), off)
        with mock.patch.dict(os.environ, {"T5_NET_BIND": "127.0.0.1"}):
            os.environ.pop("T5_PORTMAP", None)
            self.assertFalse(direct_ports.enabled({"router_ports": True}))
        with mock.patch.dict(os.environ, {"T5_NET_BIND": "127.5.6.7", "T5_PORTMAP": "1"}):
            self.assertFalse(direct_ports.enabled({"router_ports": True}))
        with mock.patch.dict(os.environ, {"T5_NET_BIND": "192.168.1.20", "T5_PORTMAP": "1"}):
            self.assertTrue(direct_ports.enabled({"router_ports": True}))

    def test_injected_mapper_is_on(self):
        self.assertEqual(os.environ.get("T5_PORTMAP"), "0")
        self.assertTrue(direct_ports.enabled({"router_ports": False}, make_mapper=lambda: None))


class NeverTheRouterTest(unittest.TestCase):
    """PortMapper.discover (and every other way to the router) is never called when Play by IP must not map."""

    def _check_off(self, env, settings):
        with mock.patch.dict(os.environ, {k: v for k, v in env.items() if v is not None}):
            for k, v in env.items():
                if v is None:
                    os.environ.pop(k, None)
            with Patched(no_router()) as mocks:
                on = direct_ports.enabled(settings)
                self.assertFalse(on)
                hp = direct_ports.HostPorts(on)
                info = hp.open(TCP, UDP)
                self.assertEqual(info["state"], "off")
                self.assertIsNone(info["tcp"])
                self.assertIsNone(info["udp"])
                hp.tick()
                hp.close()
                hp.close()
                # second line of defence: told "enabled" by a careless caller, still off without an injected mapper
                if settings.get("router_ports", True):
                    hp2 = direct_ports.HostPorts(True)
                    self.assertEqual(hp2.open(TCP, UDP)["state"], "off")
                    hp2.close()
                for m in mocks:
                    m.assert_not_called()

    def test_setting_off(self):
        self._check_off({"T5_PORTMAP": None, "T5_NET_BIND": None}, {"router_ports": False})

    def test_t5_portmap_0(self):
        self._check_off({"T5_PORTMAP": "0", "T5_NET_BIND": None}, {"router_ports": True})

    def test_loopback_bind_with_t5_portmap_unset(self):
        self._check_off({"T5_PORTMAP": None, "T5_NET_BIND": "127.0.0.1"}, {"router_ports": True})

    def test_positive_control_reaches_discover(self):
        """With everything allowed the real path does call discover (patched here: no packet leaves)."""
        with mock.patch.dict(os.environ, {"T5_PORTMAP": "1", "T5_NET_BIND": ""}):
            with mock.patch.object(portmap.PortMapper, "discover", return_value=False) as d, \
                    mock.patch.object(portmap, "default_gateway", side_effect=AssertionError("route table")):
                on = direct_ports.enabled({"router_ports": True})
                self.assertTrue(on)
                hp = direct_ports.HostPorts(on)
                info = hp.open(TCP, UDP)
                d.assert_called_once()
                self.assertEqual(info["state"], "none")
                self.assertIsInstance(hp.mapper, portmap.PortMapper)
                self.assertEqual(hp.mapper.lifetime, 600)
                hp.close()


class BackendTest(unittest.TestCase):
    def _open_close(self, router, make, public, backend, maps_of):
        self.assertEqual(os.environ.get("T5_PORTMAP"), "0")            # the fake maps even with the switch off
        hp = direct_ports.HostPorts(direct_ports.enabled({"router_ports": False}, make), make_mapper=make)
        info = hp.open(TCP, UDP)
        self.assertEqual(info["state"], "open", info)
        self.assertEqual(info["backend"], backend)
        self.assertEqual(info["public_ip"], public)
        self.assertEqual((info["tcp"], info["udp"]), (TCP, UDP))
        self.assertEqual(info["lan_ip"], "127.0.0.1")                   # T5_NET_BIND wins
        self.assertEqual(set(maps_of()), {("TCP", TCP), ("UDP", UDP)})
        self.assertEqual(hp.result, info)
        hp.tick()                                                       # nothing past half the lease yet
        hp.close()
        self.assertEqual(maps_of(), {})
        self.assertEqual(hp.mapper.mappings, {})
        hp.close()                                                      # twice: fine
        self.assertEqual(hp.open(TCP, UDP)["state"], "off")             # after close: nothing more
        self.assertEqual(maps_of(), {})
        return hp

    def test_pcp(self):
        r = FakePcpRouter()
        r.start()
        try:
            self._open_close(r, mapper_on(r.port), "203.0.113.9", "PCP", lambda: r.maps)
            self.assertEqual(r.maps, {})
        finally:
            r.stop()

    def test_natpmp(self):
        f = FakeNatPmp()
        f.start()
        try:
            self._open_close(f, mapper_on(f.port), "203.0.113.50", "NAT-PMP", lambda: f.maps)
        finally:
            f.stop()

    def test_natpmp_after_pcp_unsupported(self):
        r = FakePcpRouter(natpmp_only=True, ext_ip="198.51.100.4")
        r.start()
        try:
            self._open_close(r, mapper_on(r.port), "198.51.100.4", "NAT-PMP", lambda: r.maps)
        finally:
            r.stop()

    def test_upnp(self):
        igd = FakeIgd()
        try:
            make = mapper_on(_closed_udp_port(), ssdp_port=igd.ssdp_port)
            hp = direct_ports.HostPorts(True, make_mapper=make)
            t0 = time.monotonic()
            info = hp.open(TCP, UDP)
            self.assertEqual(info["state"], "open", info)
            self.assertEqual(info["backend"], "UPnP")
            self.assertEqual(info["public_ip"], "203.0.113.77")
            self.assertEqual((info["tcp"], info["udp"]), (TCP, UDP))
            adds = [b for a, b in igd.calls if a == "AddPortMapping"]
            self.assertEqual(len(adds), 2)
            for body, (proto, port) in zip(adds, (("TCP", TCP), ("UDP", UDP))):
                for frag in (f"<NewExternalPort>{port}<", f"<NewProtocol>{proto}<", "<NewLeaseDuration>600<",
                             "<NewInternalClient>127.0.0.1<"):
                    self.assertIn(frag, body)
            self.assertLess(time.monotonic() - t0, 15)
            hp.close()
            dels = [b for a, b in igd.calls if a == "DeletePortMapping"]
            self.assertEqual(len(dels), 2)
            self.assertTrue(any(f"<NewExternalPort>{TCP}<" in b and "<NewProtocol>TCP<" in b for b in dels))
            self.assertTrue(any(f"<NewExternalPort>{UDP}<" in b and "<NewProtocol>UDP<" in b for b in dels))
            hp.close()
            self.assertEqual(len([a for a, _ in igd.calls if a == "DeletePortMapping"]), 2)
        finally:
            igd.stop()

    def test_another_external_port(self):
        r = FakePcpRouter(taken={TCP, UDP})
        r.start()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port))
            info = hp.open(TCP, UDP)
            self.assertEqual(info["state"], "open")
            self.assertEqual((info["tcp"], info["udp"]), (TCP + 1000, UDP + 1000))
            self.assertEqual(r.maps[("TCP", TCP)][0], TCP + 1000)
            self.assertEqual(r.maps[("UDP", UDP)][0], UDP + 1000)
            hp.close()
            self.assertEqual(r.maps, {})
        finally:
            r.stop()

    def test_one_port_refused_is_partial(self):
        class UdpRefused(portmap.PortMapper):
            def add(self, proto, port, int_port=None):
                if proto == "UDP":
                    raise portmap.PortMapError("refused")
                return super().add(proto, port, int_port)
        r = FakePcpRouter()
        r.start()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port, cls=UdpRefused))
            info = hp.open(TCP, UDP)
            self.assertEqual(info["state"], "partial")
            self.assertEqual((info["tcp"], info["udp"]), (TCP, None))
            self.assertEqual(info["public_ip"], "203.0.113.9")
            self.assertEqual(set(r.maps), {("TCP", TCP)})
            hp.close()
            self.assertEqual(r.maps, {})
        finally:
            r.stop()

    def test_shared_and_private_outside_address(self):
        for ext, state, public in (("100.64.1.2", "shared", "100.64.1.2"), ("192.0.0.9", "shared", "192.0.0.9"),
                                   ("198.18.3.4", "shared", "198.18.3.4"), ("192.168.0.2", "shared", "192.168.0.2"),
                                   ("0.0.0.0", "open", None), ("224.1.2.3", "open", None)):
            r = FakePcpRouter(ext_ip=ext)
            r.start()
            try:
                hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port))
                info = hp.open(TCP, UDP)
                self.assertEqual((info["state"], info["public_ip"]), (state, public), ext)
                hp.close()
                self.assertEqual(r.maps, {}, ext)
            finally:
                r.stop()

    def test_permanent_only_upnp_leaves_nothing(self):
        igd = FakeIgd(permanent_only=True)
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(_closed_udp_port(), ssdp_port=igd.ssdp_port))
            info = hp.open(TCP, UDP)
            self.assertEqual(info["state"], "none", info)
            self.assertEqual(info["backend"], "UPnP")
            self.assertIsNone(info["tcp"])
            self.assertIsNone(info["udp"])
            self.assertEqual(hp.mapper.mappings, {})
            permanent = [b for a, b in igd.calls if a == "AddPortMapping" and "<NewLeaseDuration>0<" in b]
            dels = [b for a, b in igd.calls if a == "DeletePortMapping"]
            self.assertGreaterEqual(len(permanent), 1)
            for body in permanent:          # every permanent forward that was made was deleted again
                port = body.split("<NewExternalPort>")[1].split("<")[0]
                proto = body.split("<NewProtocol>")[1].split("<")[0]
                self.assertTrue(any(f"<NewExternalPort>{port}<" in d and f"<NewProtocol>{proto}<" in d
                                    for d in dels), body)
            self.assertEqual(len(dels), len(permanent))
            self.assertEqual(igd.calls[-1][0], "DeletePortMapping")
            n = len(igd.calls)
            hp.close()
            self.assertEqual(len(igd.calls), n)
        finally:
            igd.stop()

    def test_nobody_answers(self):
        quiet, ssdp = Silent(), Silent()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(quiet.port, ssdp_port=ssdp.port))
            t0 = time.monotonic()
            info = hp.open(TCP, UDP)
            self.assertEqual(info["state"], "none")
            self.assertIsNone(info["backend"])
            self.assertIsNone(info["public_ip"])
            self.assertEqual((info["tcp"], info["udp"]), (None, None))
            self.assertEqual(info["lan_ip"], "127.0.0.1")
            self.assertLess(time.monotonic() - t0, 15)
            hp.tick()
            hp.close()
            hp.close()
        finally:
            quiet.stop()
            ssdp.stop()

    def test_tick_renews_past_half_the_lease(self):
        f = FakeNatPmp()
        f.start()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(f.port))
            self.assertEqual(hp.open(TCP, UDP)["state"], "open")
            calls = []
            real = hp.mapper.add

            def spy(proto, port, int_port=None):
                calls.append((proto, port))
                return real(proto, port, int_port)
            hp.mapper.add = spy
            hp.tick()
            self.assertEqual(calls, [])
            key = ("UDP", UDP)
            ip, life, _made = hp.mapper.mappings[key]
            hp.mapper.mappings[key] = (ip, life, time.monotonic() - life)     # past half the lease
            hp.tick()
            self.assertEqual(calls, [("UDP", UDP)])
            self.assertEqual(f.maps[("UDP", UDP)], (UDP, 600))
            hp.close()
            self.assertEqual(f.maps, {})
            hp.tick()                                                          # after close: nothing
            self.assertEqual(len(calls), 1)
        finally:
            f.stop()

    def test_second_open_starts_from_nothing(self):
        r = FakePcpRouter()
        r.start()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port))
            first = hp.mapper
            self.assertIsNone(first)
            hp.open(TCP, UDP)
            first = hp.mapper
            self.assertEqual(hp.open(TCP + 1, UDP + 1)["state"], "open")
            self.assertEqual(first.mappings, {})
            self.assertEqual(set(r.maps), {("TCP", TCP + 1), ("UDP", UDP + 1)})
            hp.close()
            self.assertEqual(r.maps, {})
        finally:
            r.stop()


class CloseWhileOpenTest(unittest.TestCase):
    def test_close_during_a_slow_discovery(self):
        r = FakePcpRouter()
        r.start()
        started, release = threading.Event(), threading.Event()

        class Slow(portmap.PortMapper):
            def discover(self):
                started.set()
                release.wait(5)
                return super().discover()
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port, cls=Slow))
            out = {}
            t = threading.Thread(target=lambda: out.setdefault("info", hp.open(TCP, UDP)), daemon=True)
            t.start()
            self.assertTrue(started.wait(5))
            t0 = time.monotonic()
            hp.close()                                   # from another thread while open() is in discovery
            self.assertLess(time.monotonic() - t0, 0.5)  # does not wait for the discovery
            release.set()
            t.join(10)
            self.assertFalse(t.is_alive())
            self.assertEqual(out["info"]["state"], "off")
            self.assertEqual(r.maps, {})
            self.assertFalse(any(len(q) >= 60 for q in r.requests))   # no MAP request ever left
            hp.close()
        finally:
            release.set()
            r.stop()

    def test_close_during_a_slow_add(self):
        r = FakePcpRouter()
        r.start()
        in_add, release = threading.Event(), threading.Event()

        class SlowAdd(portmap.PortMapper):
            def add(self, proto, port, int_port=None):
                got = super().add(proto, port, int_port)
                in_add.set()
                release.wait(5)
                return got
        try:
            hp = direct_ports.HostPorts(True, make_mapper=mapper_on(r.port, cls=SlowAdd))
            out = {}
            t = threading.Thread(target=lambda: out.setdefault("info", hp.open(TCP, UDP)), daemon=True)
            t.start()
            self.assertTrue(in_add.wait(5))
            self.assertEqual(set(r.maps), {("TCP", TCP)})
            closer = threading.Thread(target=hp.close, daemon=True)
            closer.start()
            time.sleep(0.2)
            release.set()
            closer.join(10)
            t.join(10)
            self.assertFalse(t.is_alive() or closer.is_alive())
            self.assertEqual(out["info"]["state"], "off")
            self.assertEqual(r.maps, {})                 # TCP removed, UDP never asked for
            self.assertNotIn(("UDP", UDP), hp.mapper.mappings)
        finally:
            release.set()
            r.stop()

    def test_mapper_errors_never_raise(self):
        class Broken:
            backend = None
            mappings = {}
            gateway = local_ip = None

            def discover(self):
                raise RuntimeError("broken router code")

            def remove_all(self):
                raise RuntimeError("broken too")
        hp = direct_ports.HostPorts(True, make_mapper=Broken)
        self.assertEqual(hp.open(TCP, UDP)["state"], "none")
        hp.tick()
        hp.close()
        hp2 = direct_ports.HostPorts(True, make_mapper=lambda: (_ for _ in ()).throw(OSError("no")))
        self.assertEqual(hp2.open(TCP, UDP)["state"], "none")
        hp2.close()


class LanIpTest(unittest.TestCase):
    def test_bind_address_wins(self):
        self.assertEqual(direct_ports.HostPorts(False).lan_ip(), "127.0.0.1")
        with mock.patch.dict(os.environ, {"T5_NET_BIND": "192.168.1.20"}):
            self.assertEqual(direct_ports.HostPorts(False).lan_ip(), "192.168.1.20")

    def test_every_interface_needs_no_route_table(self):
        with mock.patch.dict(os.environ, {"T5_NET_BIND": ""}), \
                mock.patch.object(portmap, "default_gateway", side_effect=AssertionError("route table")), \
                mock.patch.object(portmap, "local_ip_toward", return_value="192.168.7.8") as toward:
            hp = direct_ports.HostPorts(False)
            self.assertEqual(hp.lan_ip(), "192.168.7.8")
            toward.assert_called_with("192.0.2.1")
            hp.mapper = mock.Mock(local_ip=None, gateway="192.168.7.1")
            hp.lan_ip()
            toward.assert_called_with("192.168.7.1")
            hp.mapper = mock.Mock(local_ip="192.168.7.9", gateway="192.168.7.1")
            self.assertEqual(hp.lan_ip(), "192.168.7.9")


if __name__ == "__main__":
    unittest.main()
