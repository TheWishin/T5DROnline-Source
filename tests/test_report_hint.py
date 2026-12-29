"""Known BUILD GAME stops: English logs only, no game data or network access."""
import os
import subprocess
import sys
import tempfile
import types
import unittest
import zipfile
from unittest import mock

from helpers import ROOT, load_tool

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import problem_report as report  # noqa: E402

build_game = load_tool("build_game")


class KnownStops(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = self.tmp.name
        self.log = os.path.join(self.out, "build.log")
        self.mode = mock.patch.dict(os.environ, {"RECOMPLAUNCHER_DATA": ""})
        self.mode.start()
        self.addCleanup(self.mode.stop)

    def write(self, text, code=2, header=True, footer=True):
        with open(self.log, "w", encoding="utf-8", newline="") as f:
            if header:
                f.write("# T5DR Online build log, 2026-12-29 08:14:12, launcher 1.2.6\n"
                        "# python tools/build_game.py --out native\n[decrypt]\n")
            f.write(text + "\n")
            if footer:
                f.write(f"# exit code {code}\n")
        return self.log

    def hint(self, error, expected):
        self.write("ERROR: " + error)
        stop = report.known_stop(self.out)
        self.assertIsNotNone(stop, error)
        self.assertEqual(stop.kind, expected)
        self.assertEqual(stop.needs_note, expected != "key_download")
        self.assertTrue(1 <= len(stop.messages) <= 3)
        return stop

    def test_missing_package(self):
        self.hint("Choose your game package (.pkg) first.", "missing_package")

    def test_missing_files(self):
        self.hint("Choose your game package (.pkg) and its license (.rap) first. Both come from your own PSN purchase; "
                  "T5DR Online does not contain the game.", "missing_files")

    def test_missing_license(self):
        self.hint("Choose your license file (.rap) first. The .rap is the PSN license of your own purchase.",
                  "missing_license")

    def test_invalid_license(self):
        self.hint(r"D:\My copy\license.rap is not a PS3 license: a .rap file is exactly 16 bytes.",
                  "invalid_license")

    def test_unsupported_version(self):
        self.hint("This package is version 01.01 of the game (program content ID test). "
                  "The port cannot build this version, whatever the license (.rap). The port builds: test.",
                  "unsupported_game")

    def test_unsupported_edition(self):
        self.hint("This package is an unsupported edition (program content ID test). "
                  "The port cannot build this edition, whatever the license (.rap): it is another build of the game.",
                  "unsupported_game")

    def test_key_download(self):
        stop = self.hint("Could not download the public PS3 key data from raw.githubusercontent.com "
                         "(needed once, a few KB), even after 3 tries.", "key_download")
        self.assertIn("raw.githubusercontent.com", " ".join(stop.messages))

    def test_previous_key_download_wording(self):
        self.hint("Could not download the public PS3 key data from github.com (needed once, a few KB), "
                  "even after 3 tries. Check your internet connection or firewall and press BUILD GAME again.",
                  "key_download")

    def test_missing_log(self):
        self.assertIsNone(report.known_stop(self.out))

    def test_success(self):
        self.write("ERROR: Choose your game package (.pkg) first.", code=0)
        self.assertIsNone(report.known_stop(self.out))

    def test_unfinished_build(self):
        self.write("ERROR: Choose your game package (.pkg) first.", footer=False)
        self.assertIsNone(report.known_stop(self.out))

    def test_unknown_header(self):
        self.write("ERROR: Choose your game package (.pkg) first.", header=False)
        self.assertIsNone(report.known_stop(self.out))

    def test_real_compile_failure(self):
        self.write("[compile]\nnative/build/recomp/unit.cpp(12,7): error: use of undeclared identifier 'sample'\n"
                   "ERROR: step 'compile' failed: a tool exited with code 1 -- the lines above say why.")
        self.assertIsNone(report.known_stop(self.out))

    def test_last_error_decides(self):
        self.write("ERROR: Choose your game package (.pkg) first.\n"
                   "ERROR: step 'compile' failed: a tool exited with code 1 -- the lines above say why.")
        self.assertIsNone(report.known_stop(self.out))

    def test_translated_text_is_not_matched(self):
        self.write("ERROR: Wähle zuerst deine Lizenzdatei (.rap).")
        self.assertIsNone(report.known_stop(self.out))

    def test_newer_game_log(self):
        self.write("ERROR: Choose your game package (.pkg) first.")
        os.makedirs(os.path.join(self.out, "logs"))
        game = os.path.join(self.out, "logs", "game-20261229-090000.log")
        with open(game, "w", encoding="utf-8") as f:
            f.write("[run] synthetic game log\n")
        os.utime(game, ns=(os.stat(self.log).st_mtime_ns + 1_000_000_000,) * 2)
        self.assertIsNone(report.known_stop(self.out))

    def test_older_game_log_does_not_hide_build(self):
        self.test_newer_game_log()
        game = os.path.join(self.out, "logs", "game-20261229-090000.log")
        os.utime(game, ns=(os.stat(self.log).st_mtime_ns - 1_000_000_000,) * 2)
        self.assertEqual(report.known_stop(self.out).kind, "missing_package")

    def test_recomplauncher_unchanged(self):
        self.write("ERROR: Choose your game package (.pkg) first.")
        with mock.patch.dict(os.environ, {"RECOMPLAUNCHER_DATA": self.out}):
            self.assertIsNone(report.known_stop(self.out))

    def build_error(self, callback, expected):
        # Call the actual build tool: changing its English output must break the detector test.
        with self.assertRaises(build_game.BuildError) as caught:
            callback()
        self.hint(str(caught.exception), expected)

    def test_drift_actual_missing_package_error(self):
        self.build_error(lambda: build_game.need_pkg(types.SimpleNamespace(pkg=None)), "missing_package")

    def test_drift_actual_missing_files_error(self):
        with mock.patch.object(build_game, "P", build_game.Paths(self.out)):
            self.build_error(lambda: build_game.step_decrypt(types.SimpleNamespace(pkg=None, rap=None, force=False)),
                             "missing_files")

    def test_drift_actual_missing_license_error(self):
        self.build_error(lambda: build_game.need_rap(types.SimpleNamespace(rap=None)), "missing_license")

    def test_drift_actual_invalid_license_error(self):
        rap = os.path.join(self.out, "test.rap")
        with open(rap, "wb") as f:
            f.write(b"bad")
        self.build_error(lambda: build_game.need_rap(types.SimpleNamespace(rap=rap)), "invalid_license")

    def test_drift_actual_unsupported_version_error(self):
        self.build_error(lambda: build_game.fail_version("99.99", "test-program"), "unsupported_game")

    def test_drift_actual_unsupported_edition_error(self):
        self.build_error(lambda: build_game.fail_version("01.01", next(iter(build_game.OTHER_VERSIONS))),
                         "unsupported_game")

    def test_drift_actual_key_download_error(self):
        error = subprocess.CalledProcessError(1, ["test"], output="URLError: getaddrinfo failed")
        with mock.patch.object(build_game, "run", side_effect=error), \
                mock.patch.object(build_game.os.path, "exists", return_value=False):
            self.build_error(lambda: build_game.step_keys(types.SimpleNamespace(force=False)), "key_download")
        with open(self.log, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("raw.githubusercontent.com", text)
        self.assertIn("internet providers and security programs", text)

    def make_zip(self):
        ctx = report.Context(self.out, user_names=[], pc_names=[])
        with mock.patch.object(report, "windows_version", return_value="Windows test"), \
                mock.patch.object(report, "cpu_info", return_value="CPU test"), \
                mock.patch.object(report, "memory_info", return_value="16 GB"), \
                mock.patch.object(report, "graphics_settings_info", return_value="default"), \
                mock.patch.object(report, "wine_text", return_value=""), \
                mock.patch.object(report, "gpu_info", return_value=[]), \
                mock.patch.object(report, "display_info", return_value=[]), \
                mock.patch.object(report, "system_dpi", return_value=None), \
                mock.patch.object(report, "display_adapters", return_value={}), \
                mock.patch.object(report, "power_source_info", return_value="AC"), \
                mock.patch.object(report, "power_plan_info", return_value="test"), \
                mock.patch.object(report, "processor_clock_info", return_value="test"), \
                mock.patch.object(report, "thermal_info", return_value=None):
            result = report.build(ctx, os.path.join(self.out, "reports"))
        with zipfile.ZipFile(result.path) as z:
            return z.read("system.txt").decode("utf-8")

    def test_zip_known_stop_line(self):
        self.write("ERROR: Choose your game package (.pkg) first.")
        text = self.make_zip()
        self.assertEqual(text.count("Known stop: missing_package\n"), 1)

    def test_zip_no_known_stop_line_for_compile_failure(self):
        self.write("ERROR: step 'compile' failed: a tool exited with code 1 -- the lines above say why.")
        self.assertNotIn("Known stop:", self.make_zip())


if __name__ == "__main__":
    unittest.main()
