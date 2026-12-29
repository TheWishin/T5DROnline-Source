"""BUILD GAME input and decrypt failures, using only synthetic files."""
import argparse
import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from helpers import fake_bytes, load_tool, put


class DecryptReports(unittest.TestCase):
    def setUp(self):
        self.bg = load_tool("build_game")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bg.P = self.bg.Paths(self.tmp.name)
        self.args = argparse.Namespace(pkg=None, rap=None, force=False)

    def failure(self):
        with redirect_stdout(io.StringIO()), self.assertRaises(self.bg.BuildError) as error:
            self.bg.step_decrypt(self.args)
        return str(error.exception)

    def test_neither_input_names_both_and_the_players_purchase(self):
        text = self.failure()
        self.assertTrue(text.startswith("Choose your game package (.pkg) and its license (.rap) first."), text)
        self.assertIn("Both come from your own PSN purchase", text)
        self.assertIn("T5DR Online does not contain the game", text)

    def test_only_package_missing_keeps_its_existing_message(self):
        self.args.rap = os.path.join(self.tmp.name, "synthetic.rap")
        put(self.args.rap, fake_bytes("reports license"))
        self.assertEqual(self.failure(), "Choose your game package (.pkg) first.")

    def test_only_license_missing_keeps_its_existing_message(self):
        self.args.pkg = os.path.join(self.tmp.name, "synthetic.pkg")
        put(self.args.pkg, b"synthetic package")
        self.assertTrue(self.failure().startswith("Choose your license file (.rap) first."))

    def test_unpacked_program_keeps_the_existing_license_message(self):
        eboot = os.path.join(self.bg.P.pkg_dir, "USRDIR", "EBOOT.BIN")
        os.makedirs(os.path.dirname(eboot))
        put(eboot, b"synthetic program")
        self.assertTrue(self.failure().startswith("Choose your license file (.rap) first."))

    def failed_decryption(self, size, free=False):
        bg = self.bg
        want = next(p for p in bg.PROGRAMS.values() if p["key"] == ("eu_online200" if free else "us"))
        self.args.pkg = os.path.join(self.tmp.name, "synthetic.pkg")
        self.args.rap = None if free else os.path.join(self.tmp.name, "synthetic.rap")
        put(self.args.pkg, b"synthetic package")
        if self.args.rap:
            put(self.args.rap, fake_bytes("reports license"))
        eboot = os.path.join(bg.P.pkg_dir, "USRDIR", "EBOOT.BIN")
        os.makedirs(os.path.dirname(eboot), exist_ok=True)
        put(eboot, b"synthetic program")
        put(os.path.join(bg.P.pkg_dir, "PARAM.SFO"), b"synthetic SFO")
        real_getsize = os.path.getsize
        with mock.patch.object(bg, "built_program", return_value=None), \
                mock.patch.object(bg, "other_package", return_value=False), \
                mock.patch.object(bg, "pkg_content_id", return_value=want["content_ids"][0]), \
                mock.patch.object(bg, "read_sfo", return_value={"TITLE_ID": want["title_id"], "APP_VER": "01.00"}), \
                mock.patch.object(bg, "sfo_matches", return_value=True), \
                mock.patch.object(bg, "program_of", return_value=want), \
                mock.patch.object(bg, "program_kind", return_value="self"), \
                mock.patch.object(bg, "self_content_id", return_value=want["content_ids"][0]), \
                mock.patch.object(bg, "self_license_type", return_value=3 if free else 2), \
                mock.patch.object(bg, "run", side_effect=subprocess.CalledProcessError(2, "synthetic", "decrypt failed")) as run, \
                mock.patch.object(bg.os.path, "getsize", side_effect=lambda p: size if p == self.args.pkg else real_getsize(p)):
            text = self.failure()
        return text, run

    def test_right_size_failure_does_not_blame_package_size(self):
        want = next(p for p in self.bg.PROGRAMS.values() if p["key"] == "us")
        text, _ = self.failed_decryption(want["pkg_size"])
        self.assertIn("The package has the right size", text)
        self.assertIn('Tick "Redo every step" and press BUILD GAME again', text)
        self.assertIn("license file (.rap) or the key data does not fit", text)
        self.assertIn('press "Report a problem"', text)
        self.assertNotIn("check that the package is", text)

    def test_wrong_size_failure_still_names_the_size(self):
        text, _ = self.failed_decryption(17)
        self.assertIn("The package is 17 bytes", text)
        self.assertIn("the download is incomplete", text)

    def test_eu_free_license_still_does_not_need_a_rap(self):
        want = next(p for p in self.bg.PROGRAMS.values() if p["key"] == "eu_online200")
        text, run = self.failed_decryption(want["pkg_size"], free=True)
        self.assertIn("The package has the right size", text)
        self.assertEqual(run.call_args.args[0][3], "-")


if __name__ == "__main__":
    unittest.main()
