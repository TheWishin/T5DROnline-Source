"""BUILD GAME reuses complete public key data and refreshes older files safely; no network or real keys."""
import argparse
import io
import os
import subprocess
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from unittest import mock

from helpers import fake_bytes, get, load_tool, put


class KeyReuse(unittest.TestCase):
    def setUp(self):
        self.bg = load_tool("build_game")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bg.P = self.bg.Paths(self.tmp.name)
        os.makedirs(os.path.dirname(self.bg.P.keys))
        self.args = argparse.Namespace(force=False, pkg=None)

    def write(self, missing=(), pair=True):
        names = list(self.bg.WRITTEN_NAMES)
        if pair:
            names += ["NPDRM_0001_ERK", "NPDRM_0001_RIV"]
        put(self.bg.P.keys, "# synthetic test entries\n" + "".join(
            name + "=" + fake_bytes(name).hex() + "\n" for name in names if name not in missing))

    def package(self, program):
        self.args.pkg = os.path.join(self.tmp.name, "chosen.pkg")
        cid = program["content_ids"][0]
        put(self.args.pkg, b"\x7fPKG" + bytes(0x2C) + cid.encode().ljust(0x24, b"\0") + bytes(0x40))

    def failure(self, output="URLError: temporary network fault"):
        return subprocess.CalledProcessError(1, ["make_keys.py"], output=output)

    def test_complete_file_skips_download_even_with_redo(self):
        self.write()
        for force in (False, True):
            with self.subTest(force=force), mock.patch.object(self.bg, "run") as run, redirect_stdout(io.StringIO()) as out:
                self.args.force = force
                self.bg.step_keys(self.args)
                run.assert_not_called()
                self.assertEqual(out.getvalue(), "  already done\n")

    def test_each_missing_entry_refreshes_without_redo(self):
        for name in self.bg.WRITTEN_NAMES:
            with self.subTest(name=name), mock.patch.object(self.bg, "run", return_value="") as run:
                self.write(missing=(name,))
                self.bg.step_keys(self.args)
                run.assert_called_once()
                self.assertTrue(run.call_args.kwargs["capture"])

    def test_absent_file_downloads(self):
        with mock.patch.object(self.bg, "run", return_value="") as run:
            self.bg.step_keys(self.args)
            run.assert_called_once()

    def test_pair_must_exist_and_have_the_same_revision(self):
        for suffix in ("", "NPDRM_0001_ERK", "NPDRM_0001_RIV", "NPDRM_0001_ERK\nNPDRM_0002_RIV"):
            with self.subTest(suffix=suffix), mock.patch.object(self.bg, "run", return_value="") as run:
                self.write(pair=False)
                with open(self.bg.P.keys, "a") as f:
                    for name in suffix.splitlines():
                        f.write(name + "=" + fake_bytes(name).hex() + "\n")
                self.bg.step_keys(self.args)
                run.assert_called_once()

    def test_old_file_refresh_failure_keeps_every_other_supported_edition(self):
        for program in self.bg.PROGRAMS.values():
            if program["key"] == "eu_online200":
                continue
            with self.subTest(edition=program["key"]):
                self.write(missing=("NP_KLIC_FREE",))
                self.package(program)
                before = get(self.bg.P.keys)
                with mock.patch.object(self.bg, "run", side_effect=self.failure()) as run, redirect_stdout(io.StringIO()) as out:
                    self.bg.step_keys(self.args)
                run.assert_called_once()
                self.assertEqual(get(self.bg.P.keys), before)
                self.assertEqual(out.getvalue().splitlines(), [
                    "  downloading the public PS3 key data (a few KB, up to 3 tries)",
                    "  Could not update the public PS3 key data; keeping the existing file for this package."])

    def test_free_edition_cannot_keep_old_file_on_failed_refresh(self):
        self.write(missing=("NP_KLIC_FREE",))
        self.package(next(p for p in self.bg.PROGRAMS.values() if p["key"] == "eu_online200"))
        with mock.patch.object(self.bg, "run", side_effect=self.failure()):
            with self.assertRaises(self.bg.BuildError) as error:
                self.bg.step_keys(self.args)
        self.assertIn("raw.githubusercontent.com", str(error.exception))
        self.assertIn("Some internet providers and security programs block this host", str(error.exception))

    def test_failed_refresh_prints_only_one_fallback_line_with_real_runner(self):
        self.write(missing=("NP_KLIC_FREE",))
        self.package(self.bg.US_PROGRAM)
        before = get(self.bg.P.keys)
        process = types.SimpleNamespace(stdout=iter(["synthetic traceback\n", "URLError: download failed\n"]),
                                        returncode=1, wait=lambda: None)
        with mock.patch.object(self.bg.subprocess, "Popen", return_value=process), redirect_stdout(io.StringIO()) as out:
            self.bg.step_keys(self.args)
        self.assertEqual(out.getvalue(),
                         "  downloading the public PS3 key data (a few KB, up to 3 tries)\n"
                         "  Could not update the public PS3 key data; keeping the existing file for this package.\n")
        self.assertEqual(get(self.bg.P.keys), before)

    def test_shared_runner_still_echoes_commands_and_output_by_default(self):
        process = types.SimpleNamespace(stdout=iter(["synthetic output\n"]), returncode=0, wait=lambda: None)
        with mock.patch.object(self.bg.subprocess, "Popen", return_value=process), redirect_stdout(io.StringIO()) as out:
            result = self.bg.run(["synthetic-tool", "one argument"], capture=True)
        self.assertEqual(result, "synthetic output\n")
        self.assertEqual(out.getvalue(), '  > synthetic-tool "one argument"\nsynthetic output\n')

    def test_successful_refresh_still_prints_tool_result(self):
        process = types.SimpleNamespace(stdout=iter(["wrote synthetic fixture (10 entries)\n"]),
                                        returncode=0, wait=lambda: None)
        with mock.patch.object(self.bg.subprocess, "Popen", return_value=process), redirect_stdout(io.StringIO()) as out:
            self.bg.step_keys(self.args)
        self.assertEqual(out.getvalue(), "  downloading the public PS3 key data (a few KB, up to 3 tries)\n"
                                         "wrote synthetic fixture (10 entries)\n")

    def test_other_missing_entry_cannot_be_kept(self):
        self.write(missing=("RAP_E1",))
        self.package(self.bg.US_PROGRAM)
        with mock.patch.object(self.bg, "run", side_effect=self.failure()):
            with self.assertRaises(self.bg.BuildError):
                self.bg.step_keys(self.args)

    def test_unknown_or_no_package_cannot_reuse_incomplete_file(self):
        self.write(missing=("NP_KLIC_FREE",))
        for pkg in (None, os.path.join(self.tmp.name, "missing.pkg")):
            self.args.pkg = pkg
            with self.subTest(pkg=bool(pkg)), mock.patch.object(self.bg, "run", side_effect=self.failure()):
                with self.assertRaises(self.bg.BuildError):
                    self.bg.step_keys(self.args)

    def test_game_in_the_folder_replaces_a_package_that_is_gone(self):
        self.write(missing=("NP_KLIC_FREE",))
        self.args.pkg = os.path.join(self.tmp.name, "moved.pkg")
        for program in self.bg.PROGRAMS.values():
            for built in (True, False):         # decrypted already, or only taken out of the package
                with self.subTest(edition=program["key"], built=built), \
                        mock.patch.object(self.bg, "built_program", return_value=program if built else None), \
                        mock.patch.object(self.bg, "self_content_id", return_value=program["content_ids"][0]), \
                        mock.patch.object(self.bg, "run", side_effect=self.failure()), redirect_stdout(io.StringIO()):
                    if program["key"] == "eu_online200":
                        with self.assertRaises(self.bg.BuildError):
                            self.bg.step_keys(self.args)
                    else:
                        self.bg.step_keys(self.args)

    def test_certificate_error_has_its_own_remedy(self):
        with mock.patch.object(self.bg, "run", side_effect=self.failure("ssl: CERTIFICATE_VERIFY_FAILED")):
            with self.assertRaises(self.bg.BuildError) as error:
                self.bg.step_keys(self.args)
        self.assertEqual(str(error.exception),
            "Windows could not verify the certificate of raw.githubusercontent.com: run Windows Update, "
            "check the PC's date and time, or turn off HTTPS scanning in the antivirus program, then "
            "press BUILD GAME again.")

    def test_unrelated_tool_error_is_not_reworded(self):
        with mock.patch.object(self.bg, "run", side_effect=self.failure("invalid local source")):
            with self.assertRaises(subprocess.CalledProcessError):
                self.bg.step_keys(self.args)


if __name__ == "__main__":
    unittest.main()
