"""Native test results survive an unrelated Windows scanner's retained handle."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from helpers import NativeTemporaryDirectory


class NativeTempTests(unittest.TestCase):
    def test_unlocked_files_are_removed(self):
        with NativeTemporaryDirectory() as folder:
            with open(os.path.join(folder, "harness.exe"), "wb") as f:
                f.write(b"synthetic test image")
        self.assertFalse(os.path.exists(folder))

    def test_unrelated_cleanup_errors_still_fail(self):
        directory = NativeTemporaryDirectory()
        try:
            with mock.patch.object(tempfile.TemporaryDirectory, "cleanup", side_effect=OSError("disk error")):
                with self.assertRaisesRegex(OSError, "disk error"):
                    directory.cleanup()
        finally:
            directory.cleanup()

    def test_unrelated_permission_errors_still_fail(self):
        directory = NativeTemporaryDirectory()
        error = PermissionError("unrelated permission error")
        try:
            with mock.patch.object(tempfile.TemporaryDirectory, "cleanup", side_effect=error):
                with self.assertRaises(PermissionError):
                    directory.cleanup()
        finally:
            directory.cleanup()

    def test_native_assertions_still_fail(self):
        with self.assertRaisesRegex(AssertionError, "native result failed"):
            with NativeTemporaryDirectory():
                raise AssertionError("native result failed")

    @unittest.skipUnless(os.name == "nt", "Windows sharing locks")
    def test_scanner_handle_reports_retained_files_without_retry(self):
        directory = NativeTemporaryDirectory()
        path = os.path.join(directory.name, "harness.exe")
        with open(path, "wb") as f:
            f.write(b"synthetic test image")
        script = """
import ctypes, sys
k = ctypes.WinDLL('kernel32', use_last_error=True)
k.CreateFileW.restype = ctypes.c_void_p
k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong,
                         ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
h = k.CreateFileW(sys.argv[1], 0x80000000, 1, None, 3, 0, None)
assert h != ctypes.c_void_p(-1).value, ctypes.get_last_error()
print('locked', flush=True)
sys.stdin.readline()
k.CloseHandle.argtypes = [ctypes.c_void_p]
k.CloseHandle(h)
"""
        scanner = subprocess.Popen([sys.executable, "-c", script, path], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(scanner.stdout.readline().strip(), "locked")
            with self.assertWarnsRegex(RuntimeWarning, "Windows still holds native test temporary files"):
                directory.cleanup()
            self.assertTrue(os.path.isfile(path))
        finally:
            scanner.communicate("\n", timeout=10)
            directory.cleanup()
        self.assertEqual(scanner.returncode, 0)
        self.assertFalse(os.path.exists(directory.name))


if __name__ == "__main__":
    unittest.main()
