"""DirectInput 8 contract tests with an injected, read-only device provider."""
import ast
import ctypes
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from t5lobby import padnav  # noqa: E402


def state(**values):
    out = padnav.DIJOYSTATE2()
    for i in range(4):
        out.rgdwPOV[i] = 0xFFFFFFFF
    for name, value in values.items():
        setattr(out, name, value)
    return out


def info(key="stick", vid=0x0F0D, pid=0x00EE):
    return dict(key=key, name="Test controller " + key, vid=vid, pid=pid)


class FakeProvider:
    """Records lifecycle, enumeration and reads on their calling threads; never loads a DLL."""
    def __init__(self, *devices):
        self.devices = list(devices)
        self.snapshot = (2, (101, 202))
        self.ids = set()
        self.states = {d["key"]: state() for d in devices}
        self.calls = []
        self.enum_count = self.raw_count = 0
        self.read_ready = threading.Event()
        self.read_gate = None

    def record(self, action, key=None):
        self.calls.append((action, key, threading.get_ident()))

    def start(self):
        self.record("start")

    def raw_snapshot(self):
        self.raw_count += 1
        return self.snapshot

    def xinput_ids(self):
        return self.ids

    def enumerate_devices(self):
        self.enum_count += 1
        return list(self.devices)

    def open_device(self, device):
        self.record("open", device["key"])
        return device["key"]

    def read_device(self, token):
        self.record("read", token)
        self.read_ready.set()
        if self.read_gate is not None:
            self.read_gate.wait(2)
        result = self.states.get(token)
        if isinstance(result, Exception):
            raise result
        return result

    def close_device(self, token):
        self.record("close_device", token)

    def close(self):
        self.record("close")


class DirectInputTest(unittest.TestCase):
    def make(self, *devices, **kwargs):
        self.now = 1000.0
        provider = FakeProvider(*(devices or (info(),)))
        source = padnav.DirectInput8Source(provider=provider, clock=lambda: self.now, **kwargs)
        self.addCleanup(source.close)
        return provider, source

    def ready_scan(self, source):
        source.scan()
        self.now += padnav.DI_SETTLE_S + .001

    def tick(self, source):
        self.now += padnav.SCAN_S + .01
        self.ready_scan(source)

    def test_buttons_axes_and_hats_keep_binding_names(self):
        provider, source = self.make()
        packet = state(lX=32767, lY=-32768, lRx=-32768, lRy=32767)
        packet.rgbButtons[0] = packet.rgbButtons[31] = packet.rgbButtons[127] = 0x80
        packet.rgbButtons[3] = 1
        packet.rgdwPOV[0], packet.rgdwPOV[1] = 4500, 18000
        packet.rglSlider[0], packet.rglSlider[1] = 32767, -32768
        provider.states["stick"] = packet
        self.ready_scan(source)
        devices = source.read()
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].kind, padnav.DINPUT)
        self.assertEqual(devices[0].pressed, frozenset({"B1", "B32", "B128", "X+", "Y-", "RX-", "RY+",
                                                     "S0+", "S1-", "HAT_UP", "HAT_RIGHT", "HAT2_DOWN"}))

    def test_axis_threshold_is_strict_and_centre_is_quiet(self):
        for value, expected in ((-32768, {"X-"}), (-16385, {"X-"}), (-16384, set()),
                                (0, set()), (16384, set()), (16385, {"X+"}), (32767, {"X+"})):
            with self.subTest(value=value):
                self.assertEqual(padnav.dinput_sources(state(lX=value)), expected)

    def test_each_axis_and_each_hat_uses_the_controls_ini_name(self):
        for field, name in (("lX", "X"), ("lY", "Y"), ("lZ", "Z"),
                            ("lRx", "RX"), ("lRy", "RY"), ("lRz", "RZ")):
            for value, suffix in ((-32768, "-"), (32767, "+")):
                with self.subTest(field=field, value=value):
                    self.assertEqual(padnav.dinput_sources(state(**{field: value})), {name + suffix})
        for index in range(4):
            packet = state()
            packet.rgdwPOV[index] = 22500
            prefix = "HAT_" if index == 0 else f"HAT{index + 1}_"
            self.assertEqual(padnav.dinput_sources(packet), {prefix + "DOWN", prefix + "LEFT"})

    def test_raw_list_count_and_handles_gate_enumeration(self):
        provider, source = self.make()
        self.ready_scan(source)
        self.assertEqual(provider.enum_count, 1)
        for _ in range(3):
            self.tick(source)
        self.assertEqual(provider.enum_count, 1)
        provider.snapshot = (2, (101, 303))
        self.tick(source)
        self.assertEqual(provider.enum_count, 2)
        provider.snapshot = (1, (101,))
        self.tick(source)
        self.assertEqual(provider.enum_count, 3)

    def test_changed_raw_list_is_not_checked_more_than_scan_interval(self):
        provider, source = self.make()
        self.ready_scan(source)
        provider.snapshot = (1, (303,))
        for _ in range(20):
            self.now += .01
            source.scan()
        self.assertEqual(provider.raw_count, 1)
        self.assertEqual(provider.enum_count, 1)
        self.tick(source)
        self.assertEqual(provider.enum_count, 2)

    def test_unavailable_raw_snapshot_retries_enumeration_for_hotplug(self):
        provider, source = self.make()
        provider.snapshot = None
        self.ready_scan(source)
        provider.devices.append(info("late"))
        provider.states["late"] = state()
        self.tick(source)
        self.assertEqual(provider.enum_count, 2)
        self.assertEqual(len(source.read()), 2)

    def test_xinput_and_hid_playstation_devices_are_not_opened_twice(self):
        devices = (info(), info("xbox", 0x045E, 0x02FF), info("xinput-stick", 0x0F0D, 0x1234),
                   info("ds4", 0x054C, 0x05C4), info("ds4v2", 0x054C, 0x09CC),
                   info("dualsense", 0x054C, 0x0CE6), info("edge", 0x054C, 0x0DF2))
        provider, source = self.make(*devices, covered=lambda vid, pid: vid == 0x054C)
        provider.ids = {(0x045E, 0x02FF), (0x0F0D, 0x1234)}
        self.ready_scan(source)
        self.assertEqual([c[1] for c in provider.calls if c[0] == "open"], ["stick"])
        self.assertEqual([d.vid for d in source.read()], [0x0F0D])

    def test_microsoft_fallback_when_xinput_ids_unavailable(self):
        provider, source = self.make(info(), info("xbox", 0x045E, 0x02FF))
        provider.ids = None
        self.ready_scan(source)
        self.assertEqual([c[1] for c in provider.calls if c[0] == "open"], ["stick"])

    def test_covered_device_is_skipped(self):
        provider, source = self.make(info(), info("covered", 0x1234, 0x5678),
                                     covered=lambda vid, pid: (vid, pid) == (0x1234, 0x5678))
        self.ready_scan(source)
        self.assertEqual([d.pid for d in source.read()], [0x00EE])

    def test_coverage_changes_reconcile_without_enumerating_unchanged_raw_list(self):
        covered = [True]
        provider, source = self.make(covered=lambda vid, pid: covered[0])
        self.ready_scan(source)
        self.assertEqual(source.read(), [])
        covered[0] = False
        self.tick(source)
        self.assertEqual(len(source.read()), 1)
        self.assertEqual(provider.enum_count, 1)
        covered[0] = True
        self.tick(source)
        self.assertEqual(source.read(), [])
        self.assertEqual(provider.enum_count, 1)
        self.assertEqual([c[0] for c in provider.calls].count("close_device"), 1)

    def test_steam_playstation_coverage_and_disabled_hid_fallback(self):
        from test_padnav_hid import DS_BT, FakeApi
        env = {"SDL_GAMECONTROLLER_IGNORE_DEVICES": "0x054C/0x0CE6"}
        for config, should_read in (("", False), ("[general]\nhid = 0\n", True),
                                    ("[general]\nsteam_input = 0\n", True)):
            with self.subTest(config=config):
                api = FakeApi(DS_BT)
                api.refuse.add(DS_BT.path)
                hid = padnav.HidSource(api=api, env=env, xinput_present=lambda: True)
                self.addCleanup(hid.pause)
                hid.configure(padnav.padmap.Controls(config))
                hid.scan()
                provider, source = self.make(info("dualsense", 0x054C, 0x0CE6), covered=hid.covers)
                self.ready_scan(source)
                self.assertEqual(bool(source.read()), should_read)
                self.assertEqual(provider.enum_count, 1)
                source.pause()

    def test_unplug_while_reading_releases_device(self):
        for failure in (None, OSError("unplugged")):
            with self.subTest(failure=failure):
                provider, source = self.make()
                self.ready_scan(source)
                provider.states["stick"] = failure
                self.assertEqual(source.read(), [])
                self.assertEqual(source.read(), [])
                self.assertEqual([c[0] for c in provider.calls].count("close_device"), 1)
                source.pause()

    def test_raw_list_removal_closes_disappeared_device(self):
        provider, source = self.make()
        self.ready_scan(source)
        provider.devices = []
        provider.snapshot = (0, ())
        self.tick(source)
        self.assertEqual(source.read(), [])
        self.assertEqual([c[0] for c in provider.calls].count("close_device"), 1)

    def test_ten_focus_changes_keep_enumeration_and_reset_scan_time(self):
        provider, source = self.make()
        for _ in range(10):
            self.ready_scan(source)
            self.assertEqual(len(source.read()), 1)
            source.pause()
            self.assertEqual(source.read(), [])
            self.now += .1
        self.assertEqual(provider.enum_count, 1)
        self.assertEqual([c[0] for c in provider.calls].count("start"), 1)
        self.assertEqual([c[0] for c in provider.calls].count("close_device"), 10)
        self.assertEqual([c[0] for c in provider.calls].count("close"), 0)
        source.close()
        source.close()
        self.assertEqual([c[0] for c in provider.calls].count("close"), 1)
        self.ready_scan(source)
        self.assertEqual(len(source.read()), 1)
        self.assertEqual(provider.enum_count, 2)

    def test_first_empty_state_is_hidden_while_device_settles(self):
        provider, source = self.make()
        source.scan()
        self.assertEqual(source.read(), [])
        provider.states["stick"] = state(lRx=-32768, lRy=-32768)
        self.now += .004
        self.assertEqual(source.read(), [])
        self.now += padnav.DI_SETTLE_S
        self.assertEqual(source.read()[0].pressed, {"RX-", "RY-"})
        self.assertEqual([c[0] for c in provider.calls].count("read"), 3)

    def test_failed_enumeration_and_open_log_once_per_message_and_device(self):
        messages = []
        provider, source = self.make(log=messages.append)
        provider.enumerate_devices = mock.Mock(side_effect=OSError("enum failure"))
        for _ in range(3):
            self.tick(source)
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("enumeration failed", messages[0])
        provider.enumerate_devices = lambda: list(provider.devices)
        provider.open_device = mock.Mock(side_effect=OSError("open failure"))
        for _ in range(3):
            self.tick(source)
        self.assertEqual(len(messages), 2, messages)
        self.assertIn("stick", messages[1])
        self.assertIn("cannot be opened", messages[1])
        provider.devices.append(info("second"))
        provider.snapshot = (3, (101, 202, 303))
        self.tick(source)
        self.assertEqual(len(messages), 3, messages)
        self.assertIn("second", messages[-1])

    def test_device_open_returning_none_logs_once(self):
        messages = []
        provider, source = self.make(log=messages.append)
        provider.open_device = lambda device: None
        for _ in range(3):
            self.tick(source)
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("stick", messages[0])
        self.assertIn("cannot be opened", messages[0])

    def test_unavailable_directinput_reads_nothing_and_logs_once(self):
        provider = FakeProvider(info())
        provider.start = mock.Mock(side_effect=OSError("dinput8 unavailable"))
        messages = []
        now = [1000.0]
        with mock.patch.object(padnav, "_DI_UNAVAILABLE_LOGGED", False):
            source = padnav.DirectInput8Source(provider=provider, log=messages.append, clock=lambda: now[0])
            self.addCleanup(source.close)
            for _ in range(3):
                source.scan()
                self.assertEqual(source.read(), [])
                source.pause()
                now[0] += padnav.SCAN_S + .01
            self.assertEqual(len(messages), 1, messages)
            self.assertEqual(provider.start.call_count, 3)
            self.assertIn("DirectInput", messages[0])
            self.assertEqual(provider.enum_count, 0)
            self.assertFalse(any(c[0] == "open" for c in provider.calls))


class StructuresTest(unittest.TestCase):
    @unittest.skipUnless(ctypes.sizeof(ctypes.c_void_p) == 8 and os.name == "nt", "Windows x64 ABI")
    def test_documented_windows_64_bit_layouts(self):
        sizes = {"GUID": 16, "DIDEVICEINSTANCEW": 1100, "DIDEVICEOBJECTINSTANCEW": 576,
                 "DIDATAFORMAT": 32, "DIOBJECTDATAFORMAT": 24, "DIJOYSTATE2": 272,
                 "DIPROPHEADER": 16, "DIPROPRANGE": 24, "DIPROPDWORD": 20, "RAWINPUTDEVICELIST": 16}
        for name, expected in sizes.items():
            with self.subTest(structure=name):
                self.assertEqual(ctypes.sizeof(getattr(padnav, name)), expected)
        self.assertEqual(padnav.DIDATAFORMAT.rgodf.offset, 24)
        self.assertEqual(padnav.DIOBJECTDATAFORMAT.dwOfs.offset, 8)
        self.assertEqual(padnav.DIJOYSTATE2.rgbButtons.offset, 48)
        self.assertEqual(padnav.DIJOYSTATE2.rgdwPOV.offset, 32)


class ThreadOwnershipTest(unittest.TestCase):
    def consumers(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "launcher"))
        import controls_ui
        return (padnav.PadNav, controls_ui.DevicePoller)

    def test_both_consumers_release_on_creator_thread_and_restart(self):
        for consumer in self.consumers():
            with self.subTest(consumer=consumer.__name__):
                provider = FakeProvider(info())
                source = padnav.DirectInput8Source(provider=provider)
                nav = consumer([source], foreground=lambda: True)
                self.addCleanup(nav.stop)
                for cycle in range(2):
                    provider.read_ready.clear()
                    before = len(provider.calls)
                    nav.start()
                    self.assertTrue(provider.read_ready.wait(2), nav.error)
                    worker = nav._thread
                    nav.stop()
                    self.assertFalse(worker.is_alive())
                    calls = provider.calls[before:]
                    self.assertEqual([c[0] for c in calls].count("close_device"), 1)
                    self.assertEqual([c[0] for c in calls].count("close"), 1)
                    self.assertTrue(all(c[2] == worker.ident for c in calls), calls)
                    self.assertNotEqual(worker.ident, threading.get_ident())

    def test_timed_out_stop_cannot_start_a_second_worker(self):
        for consumer in self.consumers():
            with self.subTest(consumer=consumer.__name__):
                provider = FakeProvider(info())
                provider.read_gate = threading.Event()
                source = padnav.DirectInput8Source(provider=provider)
                nav = consumer([source], foreground=lambda: True)
                self.addCleanup(nav.stop)
                nav.start()
                try:
                    self.assertTrue(provider.read_ready.wait(2), nav.error)
                    worker = nav._thread
                    nav.stop(wait=0)
                    nav.start()
                    self.assertIs(nav._thread, worker)
                    self.assertEqual([c[0] for c in provider.calls].count("start"), 1)
                finally:
                    provider.read_gate.set()
                    nav.stop()
                self.assertFalse(worker.is_alive())

    def test_pending_restart_reuses_enumeration_until_the_worker_ends(self):
        for consumer in self.consumers():
            with self.subTest(consumer=consumer.__name__):
                provider = FakeProvider(info())
                entered, release = threading.Event(), threading.Event()
                enumerate_devices = provider.enumerate_devices

                def slow_scan():
                    entered.set()
                    release.wait(3)
                    return enumerate_devices()

                provider.enumerate_devices = slow_scan
                source = padnav.DirectInput8Source(provider=provider)
                nav = consumer([source], foreground=lambda: True)
                self.addCleanup(nav.stop)
                self.addCleanup(release.set)
                nav.start()
                self.assertTrue(entered.wait(2))
                worker = nav._thread
                nav.stop(wait=0)
                nav.start()
                release.set()
                deadline = time.monotonic() + 2
                while not nav.devices and time.monotonic() < deadline:
                    time.sleep(.005)
                self.assertTrue(nav.devices, nav.error)
                self.assertIs(nav._thread, worker)
                self.assertEqual(provider.enum_count, 1)
                self.assertEqual([c[0] for c in provider.calls].count("start"), 1)
                self.assertEqual([c[0] for c in provider.calls].count("close"), 0)
                nav.stop()
                worker.join(2)
                self.assertFalse(worker.is_alive())
                self.assertEqual([c[0] for c in provider.calls].count("close"), 1)
                self.assertTrue(all(c[2] == worker.ident for c in provider.calls))


class LegacyApiGuardTest(unittest.TestCase):
    def test_no_python_joystick_api_calls_in_launcher_lobby_or_tools(self):
        root = Path(__file__).resolve().parents[2]
        forbidden_prefix = "joy" + "Get"
        failures = []
        for folder in ("launcher", "lobby", "tools"):
            paths = list((root / folder).rglob("*.py")) + list((root / folder).rglob("*.pyw"))
            for path in sorted(paths):
                tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
                for node in ast.walk(tree):
                    value = (node.attr if isinstance(node, ast.Attribute) else
                             node.id if isinstance(node, ast.Name) else
                             node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else "")
                    if value.startswith(forbidden_prefix):
                        failures.append(f"{path.relative_to(root)}:{node.lineno}: {value}")
        self.assertEqual(failures, [], "unsafe joystick API reference(s): " + "; ".join(failures))


class LauncherLogTest(unittest.TestCase):
    def test_both_launcher_reader_diagnostics_reach_core_log_once(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "launcher"))
        import controls_ui
        from t5lobby import tk_tab
        for callback in (controls_ui._pad_log, tk_tab._launcher_log):
            with self.subTest(callback=callback.__name__):
                log = mock.Mock()
                provider = FakeProvider(info())
                provider.start = mock.Mock(side_effect=OSError("dinput8 unavailable"))
                with mock.patch.dict(sys.modules, {"core": SimpleNamespace(log=log)}), \
                        mock.patch.object(padnav, "_DI_UNAVAILABLE_LOGGED", False):
                    source = padnav.DirectInput8Source(provider=provider, log=callback)
                    source.scan()
                    self.assertEqual(source.read(), [])
                    source.scan()
                    source.pause()
                log.assert_called_once()
                self.assertIn("DirectInput 8 unavailable", log.call_args.args[0])

    @unittest.skipUnless(os.name == "nt", "Windows source list")
    def test_default_sources_passes_launcher_log_to_directinput(self):
        log = mock.Mock()
        sources = padnav.default_sources({}, log=log)
        directinput = [s for s in sources if isinstance(s, padnav.DirectInput8Source)]
        self.assertEqual(len(directinput), 1)
        self.assertIs(directinput[0].log, log)


if __name__ == "__main__":
    unittest.main()
