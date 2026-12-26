"""Exercise the native DirectInput provider through Python-backed COM vtables, never a DLL."""
import ctypes
import gc
import os
from pathlib import Path
import sys
import unittest
import weakref
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from t5lobby import padnav  # noqa: E402

CALLBACK = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
DWORD = ctypes.c_uint32
VOID = ctypes.c_void_p
OBJECT_CALLBACK = CALLBACK(ctypes.c_int32, ctypes.POINTER(padnav.DIDEVICEOBJECTINSTANCEW), VOID)
DEVICE_CALLBACK = CALLBACK(ctypes.c_int32, ctypes.POINTER(padnav.DIDEVICEINSTANCEW), VOID)


class FakeCom:
    def __init__(self, size=26):
        self.table = (VOID * size)()
        self.object = (ctypes.POINTER(VOID) * 1)(ctypes.cast(self.table, ctypes.POINTER(VOID)))
        self.ptr = ctypes.cast(self.object, VOID)
        self.callbacks = []

    def bind(self, slot, function, *arguments):
        callback = CALLBACK(ctypes.c_int32, VOID, *arguments)(function)
        self.callbacks.append(callback)
        self.table[slot] = ctypes.cast(callback, VOID).value


class NativeRig:
    def __init__(self):
        self.root, self.device = FakeCom(), FakeCom()
        self.calls, self.properties, self.read_sizes = [], [], []
        self.range_whole = self.range_axis = self.enum_result = 0
        self.range_get = -1
        self.reported_range = (0, 65535)
        self.acquire_result = self.format_result = 0
        self.read_results = [0]
        self.path = ""
        self.packet = padnav.DIJOYSTATE2()
        self.packet.rgdwPOV[:] = (0xFFFFFFFF,) * 4
        self.packet.rgbButtons[31] = 0x80
        self.packet.lX = 32767
        self.packet.rgdwPOV[0] = 9000

        self.root.bind(3, self.create, ctypes.POINTER(padnav.GUID), ctypes.POINTER(VOID), VOID)
        self.root.bind(4, self.enumerate, DWORD, DEVICE_CALLBACK, VOID, DWORD)
        self.root.bind(2, lambda ptr: self.record("root-release"))
        self.device.bind(2, lambda ptr: self.record("device-release"))
        self.device.bind(4, self.enum_objects, OBJECT_CALLBACK, VOID, DWORD)
        self.device.bind(5, self.get_property, VOID, VOID)
        self.device.bind(6, self.set_property, VOID, VOID)
        self.device.bind(7, lambda ptr: self.record("acquire", self.acquire_result))
        self.device.bind(8, lambda ptr: self.record("unacquire"))
        self.device.bind(9, self.read_state, DWORD, VOID)
        self.device.bind(11, self.set_format, ctypes.POINTER(padnav.DIDATAFORMAT))
        self.device.bind(25, lambda ptr: self.record("poll"))
        self.provider = padnav._DirectInput8Provider()
        self.provider.di = self.root.ptr
        self.provider._format = padnav._joystick_data_format()

    def record(self, name, result=0):
        self.calls.append(name)
        return result

    def create(self, ptr, instance, output, outer):
        self.calls.append("create")
        output[0] = self.device.ptr.value
        return 0

    def enumerate(self, ptr, device_class, callback, context, flags):
        self.enumeration_args = device_class, flags
        instance = padnav.DIDEVICEINSTANCEW()
        instance.dwSize = ctypes.sizeof(instance)
        instance.guidProduct.Data1 = 0x00EE0F0D
        instance.guidInstance = padnav._guid("12345678-1111-2222-3333-444444444444")
        encoded = "Fake arcade stick".encode("utf-16-le")
        ctypes.memmove(ctypes.addressof(instance.tszProductName), encoded, len(encoded))
        callback(ctypes.byref(instance), context)
        return 0

    def get_property(self, ptr, prop, output):
        if prop == 4:
            self.calls.append("get-range")
            values = ctypes.cast(output, ctypes.POINTER(padnav.DIPROPRANGE)).contents
            values.lMin, values.lMax = self.reported_range
            return self.range_get
        self.calls.append("get-path")
        path = ctypes.cast(output, ctypes.POINTER(padnav.DIPROPGUIDANDPATH)).contents
        encoded = self.path.encode("utf-16-le")
        ctypes.memmove(ctypes.addressof(path.wszPath), encoded, len(encoded))
        return 0

    def set_format(self, ptr, data):
        self.calls.append("set-format")
        self.format_size = data.contents.dwDataSize
        return self.format_result

    def set_property(self, ptr, prop, data):
        header = ctypes.cast(data, ctypes.POINTER(padnav.DIPROPHEADER)).contents
        self.properties.append((prop, header.dwHow, header.dwObj))
        if prop == 4:
            values = ctypes.cast(data, ctypes.POINTER(padnav.DIPROPRANGE)).contents
            self.range_values = values.lMin, values.lMax
            return self.range_whole if header.dwHow == 0 else self.range_axis
        return 0

    def enum_objects(self, ptr, callback, context, flags):
        self.calls.append("enum-axes")
        self.object_flags = flags
        for index, instance in enumerate((0x102, 0x202)):
            obj = padnav.DIDEVICEOBJECTINSTANCEW()
            obj.dwSize, obj.dwType = ctypes.sizeof(obj), instance
            obj.dwOfs = index * 4
            callback(ctypes.byref(obj), context)
        return self.enum_result

    def read_state(self, ptr, size, output):
        self.calls.append("read-state")
        self.read_sizes.append(size)
        result = self.read_results.pop(0) if self.read_results else 0
        if result >= 0:
            ctypes.memmove(output, ctypes.byref(self.packet), ctypes.sizeof(self.packet))
        return result

    def open(self):
        return self.provider.open_device({"instance": padnav._guid("12345678-1111-2222-3333-444444444444")})


@unittest.skipUnless(os.name == "nt", "native Windows callback ABI")
class NativeProviderTests(unittest.TestCase):
    def make(self):
        rig = NativeRig()
        # The provider holds raw COM addresses; the fixture owns their Python callbacks.
        # Retain both until Release has finished, including across subtest-local reassignment.
        self.addCleanup(lambda owner=rig: owner.provider.close())
        return rig

    def test_callbacks_remain_owned_until_unittest_cleanup(self):
        rig = self.make()
        calls, reference = rig.calls, weakref.ref(rig)
        del rig
        gc.collect()
        if reference() is None:
            # A regression must report an assertion, never call a freed executable thunk.
            self._cleanups.clear()
        self.assertIsNotNone(reference(), "cleanup must retain the COM callback owner")
        self.doCleanups()
        self.assertEqual(calls, ["root-release"])

    def test_enumeration_uses_attached_game_controllers_and_copies_ids(self):
        rig = self.make()
        devices = rig.provider.enumerate_devices()
        self.assertEqual(rig.enumeration_args, (4, 1))
        self.assertEqual(len(devices), 1)
        self.assertEqual((devices[0]["vid"], devices[0]["pid"], devices[0]["name"]),
                         (0x0F0D, 0x00EE, "Fake arcade stick"))
        self.assertEqual(devices[0]["key"], "12345678-1111-2222-3333-444444444444")

    def test_native_open_read_and_release_use_the_typed_vtable(self):
        rig = self.make()
        device = rig.open()
        self.assertIsNotNone(device)
        self.assertEqual(rig.format_size, 272)
        self.assertEqual(rig.range_values, (-32768, 32767))
        self.assertIn((5, 0, 0), rig.properties)  # zero deadzone; never an output command
        packet = rig.provider.read_device(device)
        self.assertEqual(padnav.dinput_sources(packet), {"B32", "X+", "HAT_RIGHT"})
        self.assertEqual(rig.read_sizes, [272])
        rig.provider.close_device(device)
        self.assertEqual(rig.calls[-2:], ["unacquire", "device-release"])
        rig.provider.close()
        rig.provider.close()
        self.assertEqual(rig.calls.count("root-release"), 1)

    def test_native_reacquire_retries_a_lost_input_packet(self):
        rig = self.make()
        rig.read_results = [-1, 0]
        packet = rig.provider.read_device(rig.device.ptr)
        self.assertIsNotNone(packet)
        self.assertEqual(rig.calls, ["poll", "read-state", "acquire", "poll", "read-state"])

    def test_native_unplug_and_failed_reacquire_return_no_state(self):
        for reads, acquire, expected_reads in (([-1], -1, 1), ([-1, -1], 0, 2)):
            with self.subTest(reads=reads, acquire=acquire):
                rig = self.make()
                rig.read_results, rig.acquire_result = reads, acquire
                self.assertIsNone(rig.provider.read_device(rig.device.ptr))
                self.assertEqual(len(rig.read_sizes), expected_reads)

    def test_native_range_fallback_sets_each_axis_by_id(self):
        rig = self.make()
        rig.range_whole = -1
        device = rig.open()
        self.assertIsNotNone(device)
        self.assertEqual(rig.object_flags, 3)
        self.assertEqual([entry for entry in rig.properties if entry[0] == 4],
                         [(4, 0, 0), (4, 2, 0x102), (4, 2, 0x202)])
        rig.provider.close_device(device)

    def test_native_unknown_ranges_and_failed_format_release_device(self):
        for failure in ("axis", "enumeration", "format"):
            with self.subTest(failure=failure):
                rig = self.make()
                if failure == "format":
                    rig.format_result = -1
                else:
                    rig.range_whole = -1
                    if failure == "axis":
                        rig.range_axis = -1
                    else:
                        rig.enum_result = -1
                with self.assertRaises(OSError):
                    rig.open()
                self.assertEqual(rig.calls[-2:], ["unacquire", "device-release"])
                self.assertNotIn("acquire", rig.calls)

    def test_range_failure_uses_reported_ranges_and_logs_once(self):
        rig = self.make()
        messages = []
        rig.provider.log = messages.append
        rig.range_whole = rig.range_axis = -1
        rig.range_get = 0
        for _ in range(2):
            device = rig.open()
            self.assertIsNotNone(device)
            self.assertEqual(device.axis_ranges, {"X": (0, 65535), "Y": (0, 65535)})
            packet = padnav.DIJOYSTATE2()
            packet.rgdwPOV[:] = (0xFFFFFFFF,) * 4
            packet.lX, packet.lY = 32768, 0
            self.assertEqual(padnav.dinput_sources(packet, ranges=device.axis_ranges), {"Y-"})
            packet.lX = 65535
            self.assertEqual(padnav.dinput_sources(packet, ranges=device.axis_ranges), {"X+", "Y-"})
            rig.provider.close_device(device)
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("using GetProperty ranges", messages[0])

    def test_invalid_reported_range_is_refused_with_reason_once(self):
        rig = self.make()
        messages = []
        rig.provider.log = messages.append
        rig.range_whole = rig.range_axis = -1
        rig.range_get = 0
        rig.reported_range = (0, 0)
        for _ in range(2):
            with self.assertRaisesRegex(OSError, "cannot read directions safely"):
                rig.open()
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("GetProperty did not provide safe axis ranges", messages[0])

    def test_range_fallback_then_unsafe_range_logs_each_message_once(self):
        rig = self.make()
        messages = []
        rig.provider.log = messages.append
        rig.range_whole = rig.range_axis = -1
        rig.range_get = 0
        device = rig.open()
        rig.provider.close_device(device)
        rig.reported_range = (0, 0)
        for _ in range(2):
            with self.assertRaises(OSError):
                rig.open()
        self.assertEqual(len(messages), 2, messages)
        self.assertIn("using GetProperty ranges", messages[0])
        self.assertIn("device skipped", messages[1])

    def test_axis_callback_exception_is_caught_and_device_released(self):
        rig = self.make()
        rig.range_whole = rig.range_axis = -1
        original = padnav._di_call

        def intercept(ptr, index, *types):
            call = original(ptr, index, *types)
            if index == 5:
                def get_property(*args):
                    if args[1] == 4:
                        raise OSError("range query failed")
                    return call(*args)
                return get_property
            return call

        with mock.patch.object(padnav, "_di_call", side_effect=intercept):
            with self.assertRaisesRegex(OSError, "cannot read directions safely"):
                rig.open()
        self.assertEqual(rig.calls[-2:], ["unacquire", "device-release"])
        self.assertNotIn("acquire", rig.calls)

    def test_native_xinput_path_is_released_before_read_setup(self):
        rig = self.make()
        rig.path = r"\\?\HID#VID_045E&PID_028E&IG_00#controller"
        self.assertIsNone(rig.open())
        self.assertEqual(rig.calls, ["create", "get-path", "unacquire", "device-release"])


class NativeFormatTests(unittest.TestCase):
    def test_optional_instances_offsets_and_guid_ownership_match_joystick2(self):
        owned = padnav._joystick_data_format()
        gc.collect()
        fmt, objects = owned[:2]
        self.assertEqual((fmt.dwDataSize, fmt.dwNumObjs, fmt.dwFlags), (272, 164, 1))
        self.assertEqual(fmt.dwObjSize, ctypes.sizeof(padnav.DIOBJECTDATAFORMAT))
        for group, (aspect, base) in enumerate(((0x100, 0), (0x200, 176), (0x300, 208), (0x400, 240))):
            for index in range(8):
                obj = objects[group * 8 + index]
                self.assertEqual((obj.dwOfs, obj.dwType, obj.dwFlags), (base + 4 * index, 0x80FFFF03, aspect))
                self.assertTrue(obj.pguid)
        self.assertEqual([objects[i].pguid.contents.Data1 for i in range(8)],
                         [0xA36D02E0, 0xA36D02E1, 0xA36D02E2, 0xA36D02F4,
                          0xA36D02F5, 0xA36D02E3, 0xA36D02E4, 0xA36D02E4])
        for index in range(4):
            obj = objects[32 + index]
            self.assertEqual((obj.dwOfs, obj.dwType), (32 + 4 * index, 0x80FFFF10))
            self.assertEqual(obj.pguid.contents.Data1, 0xA36D02F2)
        for index in range(128):
            obj = objects[36 + index]
            self.assertEqual((obj.dwOfs, obj.dwType), (48 + index, 0x80FFFF0C))
            self.assertFalse(obj.pguid)


if __name__ == "__main__":
    unittest.main()
