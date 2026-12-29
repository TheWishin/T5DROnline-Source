"""tools/make_keys.py against a fake key vault in RPCS3's source layout
(--source, so no network), and its output read back by unself.load_keys."""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from helpers import PY, TOOLS, fake_bytes, fake_keys, get, load_tool, put


def c_array(name, val):
    body = ", ".join(f"0x{b:02X}" for b in val)
    return f"constexpr u8 {name}[0x{len(val):X}] = {{\n\t{body}\n}};\n"


NAMED = load_tool("make_keys").NAMED      # the 16-byte arrays make_keys.py takes from key_vault.h


def all_fake_keys(*revisions):
    keys = {}
    for rev in revisions:
        keys.update(fake_keys(rev))
    for name in NAMED:
        keys.setdefault(name, fake_bytes(name))          # e.g. the package keys
    return keys


def vault(keys, revisions):
    """key_vault.h / key_vault.cpp text shaped like RPCS3's, holding fake values."""
    h = "#pragma once\n\n"
    for name in NAMED:
        h += c_array(name, keys[name]) + "\n"
    h += c_array("NP_UNRELATED", keys["RAP_E1"][::-1])
    cpp = "void KeyVault::LoadSelfAPPKeys()\n{\n\tsk_APP_arr.clear();\n" \
          '\tsk_APP_arr.emplace_back(0x0000009200000000, 0x0000, 0x0001, KEY_APP,\n' \
          f'\t\t"{"AB" * 32}",\n\t\t"{"CD" * 16}",\n\t\t"00",\n\t\t"00",\n\t\t0x11);\n}}\n\n'
    cpp += "void KeyVault::LoadSelfNPDRMKeys()\n{\n\tsk_NPDRM_arr.clear();\n"
    for rev in revisions:
        erk, riv = keys[f"NPDRM_{rev:04X}_ERK"], keys[f"NPDRM_{rev:04X}_RIV"]
        cpp += (f"\tsk_NPDRM_arr.emplace_back(0x0001000000000000, 0x0001000000000000, 0x{rev:04X}, KEY_NPDRM,\n"
                f'\t\t"{erk.hex().upper()}",\n\t\t"{riv.hex().upper()}",\n\t\t"00",\n\t\t"00",\n\t\t0x11);\n')
    cpp += "}\n\nvoid KeyVault::LoadSelfUNK7Keys()\n{\n}\n"
    return h, cpp


class MakeKeys(unittest.TestCase):
    def run_in_process(self, out):
        mk = load_tool("make_keys")
        h, cpp = vault(all_fake_keys(1), [1])
        return mk, h, cpp, mock.patch.object(mk.sys, "argv", ["make_keys.py", "--out", out])

    def test_replaces_only_a_closed_complete_file_in_the_same_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "ps3.keys")
            put(out, b"old synthetic file\n")
            mk, h, cpp, argv = self.run_in_process(out)
            replace = os.replace
            seen = []

            def check_replace(src, dst):
                self.assertEqual(os.path.abspath(os.path.dirname(src)), os.path.abspath(d))
                self.assertNotEqual(src, dst)
                self.assertEqual(get(dst), b"old synthetic file\n")
                self.assertTrue(get(src).endswith(b"\n"))
                # Opening for append succeeds on Windows only after NamedTemporaryFile has closed.
                with open(src, "a"):
                    pass
                seen.append(src)
                replace(src, dst)

            with argv, mock.patch.object(mk, "read", side_effect=[h, cpp]), mock.patch.object(mk.os, "replace", check_replace):
                mk.main()
            self.assertEqual(len(seen), 1)
            self.assertEqual(os.listdir(d), ["ps3.keys"])

    def test_locked_destination_keeps_the_old_file_and_cleans_temporary_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "ps3.keys")
            put(out, b"old synthetic file\n")
            mk, h, cpp, argv = self.run_in_process(out)
            with argv, mock.patch.object(mk, "read", side_effect=[h, cpp]), \
                    mock.patch.object(mk.os, "replace", side_effect=PermissionError("synthetic lock")):
                with self.assertRaises(PermissionError):
                    mk.main()
            self.assertEqual(get(out), b"old synthetic file\n")
            self.assertEqual(os.listdir(d), ["ps3.keys"])

    def test_from_local_source(self):
        keys = all_fake_keys(1, 4)
        with tempfile.TemporaryDirectory() as d:
            h, cpp = vault(keys, [1, 4])
            put(os.path.join(d, "key_vault.h"), h)
            put(os.path.join(d, "key_vault.cpp"), cpp)
            out = os.path.join(d, "out", "ps3.keys")
            r = subprocess.run([PY, os.path.join(TOOLS, "make_keys.py"), "--source", d, "--out", out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(f"{len(NAMED) + 4} entries", r.stdout)
            text = get(out).decode()
            self.assertTrue(text.startswith("# Local only. Never commit."))
            got = load_tool("unself").load_keys(out)
            # Exactly the named keys plus ERK/RIV per NPDRM revision --
            # not the APP keys, not unrelated arrays.
            self.assertEqual(got, keys)

    def test_free_edition_entry_when_available(self):
        keys = all_fake_keys(1)
        h, cpp = vault(keys, [1])
        with tempfile.TemporaryDirectory() as d:
            keys["NP_KLIC_FREE"] = fake_bytes("free edition")
            put(os.path.join(d, "key_vault.h"), h + c_array("NP_KLIC_FREE", keys["NP_KLIC_FREE"]))
            put(os.path.join(d, "key_vault.cpp"), cpp)
            out = os.path.join(d, "ps3.keys")
            subprocess.run([PY, os.path.join(TOOLS, "make_keys.py"), "--source", d, "--out", out],
                           capture_output=True, check=True)
            self.assertEqual(load_tool("unself").load_keys(out), keys)

    def test_missing_key_fails(self):
        keys = all_fake_keys(1)
        with tempfile.TemporaryDirectory() as d:
            h, cpp = vault(keys, [1])
            put(os.path.join(d, "key_vault.h"), h.replace("RAP_E2", "RAP_XX"))
            put(os.path.join(d, "key_vault.cpp"), cpp)
            r = subprocess.run([PY, os.path.join(TOOLS, "make_keys.py"), "--source", d,
                                "--out", os.path.join(d, "ps3.keys")], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("RAP_E2 not found", r.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "ps3.keys")))

class FetchRetries(unittest.TestCase):
    """1.2.2: a missing internet for the public key data is tried 3 times before the build fails."""

    mk = load_tool("make_keys")

    class Resp:
        def __init__(self, text):
            self.text = text

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return self.text.encode()

    def opener(self, fails, calls):
        import urllib.error

        def f(url, timeout=None):
            calls.append(url)
            if len(calls) <= fails:
                raise urllib.error.URLError("getaddrinfo failed")
            return self.Resp("ok")
        return f

    def test_second_try_succeeds(self):
        calls = []
        self.assertEqual(self.mk.fetch("https://x/y.h", wait=0, opener=self.opener(2, calls)), "ok")
        self.assertEqual(len(calls), 3)

    def test_three_failures_raise_the_url_error(self):
        import urllib.error
        calls = []
        with self.assertRaises(urllib.error.URLError):
            self.mk.fetch("https://x/y.h", wait=0, opener=self.opener(9, calls))
        self.assertEqual(len(calls), 3)

    def test_first_try_needs_no_wait(self):
        calls = []
        self.assertEqual(self.mk.fetch("https://x/y.h", wait=60, opener=self.opener(0, calls)), "ok")
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
