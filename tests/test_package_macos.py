"""tools/package_release.py --macos (1.2.6): the macOS source package -- its starter, README, zip and the online
switch build_game.py reads from its release.json. Pure: no clone, no compiler, runs on every OS."""
import json
import os
import shutil
import stat
import tempfile
import unittest
import zipfile
from unittest import mock

from helpers import load_tool

package = load_tool("package_release")
build_game = load_tool("build_game")


class Starter(unittest.TestCase):
    def test_starter_checks_tools_sets_up_python_and_starts_the_launcher(self):
        s = package.MACOS_STARTER_TEXT
        self.assertTrue(s.startswith("#!/bin/bash\n"))
        self.assertIn('cd "$(dirname "$0")"', s)                    # works wherever the zip was unpacked
        self.assertIn("/opt/homebrew/bin", s)                        # a double-clicked .command has a bare PATH
        self.assertIn("xcode-select -p", s)
        self.assertIn("sys.version_info >= (3, 10)", s)              # build_game's MIN_PYTHON, with tkinter
        for tool in ("cmake", "ninja", "glslangValidator", "spirv-cross", "libSDL2"):
            self.assertIn(tool, s)
        self.assertIn("-m venv .venv", s)
        self.assertIn('pip install -q --disable-pip-version-check "pycryptodome${pin:+==$pin}"', s)
        self.assertIn("T5DR_STARTER_CHECK", s)                       # tests: set up, check, do not start the GUI
        self.assertTrue(s.rstrip().endswith("launcher/t5dr_launcher.pyw > launcher-start.log 2>&1 &"))
        self.assertIn("import Crypto, tkinter", s)                    # a broken or half-made .venv is made again
        self.assertIn("tools/release-requirements.txt", s)            # the Windows zip's pycryptodome version
        self.assertNotIn("\r", s)
        self.assertNotIn("quarantine", s)                            # Gatekeeper is the player's call (README)

    def test_add_macos_files_writes_an_executable_starter_and_the_hook_slots(self):
        with tempfile.TemporaryDirectory() as stage:
            package.add_macos_files(stage)
            starter = os.path.join(stage, package.MACOS_STARTER)
            self.assertTrue(os.path.isfile(starter))
            if os.name != "nt":
                self.assertTrue(os.stat(starter).st_mode & stat.S_IXUSR)
            with open(starter, "rb") as f:
                self.assertNotIn(b"\r\n", f.read())
            for rel in package.MACOS_FILES:
                self.assertTrue(os.path.isfile(os.path.join(stage, rel)), rel)


class Zip(unittest.TestCase):
    def test_the_starter_stays_executable_in_the_zip_and_other_files_are_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = os.path.join(tmp, "stage")
            os.makedirs(os.path.join(stage, "tools"))
            with open(os.path.join(stage, package.MACOS_STARTER), "w", newline="\n") as f:
                f.write(package.MACOS_STARTER_TEXT)
            with open(os.path.join(stage, "tools", "x.py"), "w", newline="\n") as f:
                f.write("print(1)\n")
            zpath = os.path.join(tmp, "p.zip")
            package.write_zip(stage, zpath, "T5DR-Online-9.9.9-macOS")
            with zipfile.ZipFile(zpath) as zf:
                info = zf.getinfo(f"T5DR-Online-9.9.9-macOS/{package.MACOS_STARTER}")
                self.assertEqual((info.external_attr >> 16) & 0o777, 0o755)
                self.assertEqual(info.create_system, 3)                 # also when the zip is made on Windows
                self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
                self.assertEqual(zf.read(info).decode(), package.MACOS_STARTER_TEXT)
                self.assertEqual(zf.read("T5DR-Online-9.9.9-macOS/tools/x.py"), b"print(1)\n")


class Vendoring(unittest.TestCase):
    def test_the_macos_trim_keeps_ps3recomp_tests_and_the_windows_trim_is_unchanged(self):
        self.assertNotIn("ps3-tests", package.MACOS_TRIM_RULES)
        self.assertIn("ps3-tests", package.TRIM_RULES)                       # Windows: as before
        self.assertEqual(set(package.MACOS_TRIM_RULES) | {"ps3-tests"}, set(package.TRIM_RULES))
        for rel in ("deps/ps3recomp/libs/video/tests/test_shader_msl.c",      # ps3recomp's CMake adds them on APPLE
                    "deps/ps3recomp/runtime/ppu/tests/smoke/smoke_recomp.c"):
            self.assertIsNone(package.trim_reason(rel, package.MACOS_TRIM_RULES), rel)
            self.assertEqual(package.trim_reason(rel, package.TRIM_RULES), "ps3-tests", rel)

    def test_objective_c_is_skipped_for_windows_only(self):
        self.assertIn("*.m", package.PS3_SKIP)                               # the Windows zip has no Metal backend
        self.assertIn("macos and p in (\"*.m\", \"*.mm\")", open(package.__file__, encoding="utf-8").read())


class Readme(unittest.TestCase):
    def run_docs(self, online):
        with tempfile.TemporaryDirectory() as stage:
            with open(os.path.join(stage, "README.txt"), "w", encoding="utf-8", newline="\r\n") as f:
                f.write("players section\n")
            package.add_macos_docs(stage, "1.2.6", online)
            with open(os.path.join(stage, "README.txt"), "rb") as f:
                return f.read().decode("utf-8")

    def test_macos_steps_come_first_and_say_whether_online_is_on(self):
        on, off = self.run_docs(True), self.run_docs(False)
        self.assertTrue(on.startswith("T5DR Online 1.2.6 for macOS"))
        self.assertIn("brew install python@3.12 python-tk@3.12 cmake ninja sdl2 glslang spirv-cross", on)
        self.assertIn("T5DR Online.command", on)
        self.assertIn(package.MACOS_ONLINE_ON, on)
        self.assertIn(package.MACOS_ONLINE_OFF, off)
        self.assertTrue(on.endswith("players section\n"))         # the player section follows, LF only
        self.assertNotIn("\r", on)


class OnlineSwitch(unittest.TestCase):
    def with_release(self, info):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        if info is not None:
            with open(os.path.join(tmp, "release.json"), "w", encoding="utf-8") as f:
                f.write(info if isinstance(info, str) else json.dumps(info))
        with mock.patch.object(build_game, "ROOT", tmp):
            return build_game.mac_package_online()

    def test_only_a_macos_package_that_says_so_builds_online(self):
        self.assertTrue(self.with_release({"platform": "macos", "macos_online": True}))
        self.assertFalse(self.with_release({"platform": "macos", "macos_online": False}))
        self.assertFalse(self.with_release({"platform": "macos"}))
        self.assertFalse(self.with_release({"macos_online": True}))          # a Windows release says nothing
        self.assertFalse(self.with_release({"platform": "macos", "macos_online": "yes"}))
        self.assertFalse(self.with_release(None))                            # a developer checkout
        self.assertFalse(self.with_release("{not json"))


if __name__ == "__main__":
    unittest.main()
