"""'Check my problem' (launcher/problem_check.py, problem_check_ui.py, 1.1.5): each known case from the logs and
this PC's facts, nothing from a build that went well, the window in English and German."""
import os
import shutil
import sys
import tempfile
import time
import types
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
sys.path.insert(0, os.path.join(ROOT, "lobby"))
import problem_check as pc  # noqa: E402

try:
    import tkinter as tk
    import problem_check_ui as ui
except ImportError:      # pragma: no cover
    tk = None

FOUR = {"cores": 4, "logical": 8, "wine": None}
SFO_0101 = "  PARAM.SFO: TEKKEN 5: DARK RESURRECTION ONLINE / NPUB30009 / version 01.01\n"


def pc_tr(lang, s, **v):
    from t5lobby import i18n
    old = i18n.language() if hasattr(i18n, "language") else "en"
    i18n.set_language(lang)
    try:
        return i18n.t(s, **v)
    finally:
        i18n.set_language(old)


def no_fw(exe):
    return types.SimpleNamespace(state="allowed", blocked=[])


class Base(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp(prefix="t5dr-check")
        self.addCleanup(shutil.rmtree, self.out, True)
        os.makedirs(os.path.join(self.out, "logs"))

    def build_log(self, text, code=2):
        with open(os.path.join(self.out, "build.log"), "w", encoding="utf-8") as f:
            f.write("== Unpack the package ==\n" + text + f"\n# exit code {code}\n")

    def game_log(self, text, name="game-20261027-120000.log", age=0):
        p = os.path.join(self.out, "logs", name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        if age:
            t = time.time() - age
            os.utime(p, (t, t))

    def keys(self, facts=FOUR, fw=no_fw):
        return [f.key for f in pc.check(self.out, facts, fw)]


class BuildTest(Base):
    def test_v0101_package(self):
        self.build_log(SFO_0101 + "ERROR: The license (.rap) does not belong to this package.")
        found = pc.check(self.out, FOUR, no_fw)
        self.assertEqual([f.key for f in found], ["package_version"])
        title, seen, fix = found[0].text()
        self.assertEqual(title, "Your game package is version 01.01")
        self.assertIn("619,430,240", fix)
        self.assertIn("UP0700-NPUB30009_00-UPDATE0000010000.rap", fix)
        self.assertIn("01.01", seen)
        self.assertTrue(pc.help_url(found[0]).endswith("#this-copy-is-a-different-version-of-the-game"))

    def test_the_messages_of_1_1_5_and_before(self):
        self.build_log("ERROR: This package is version 01.01 of the game (program content ID "
                       "UP0700-NPUB30009_00-0000000000000000). The port supports only version 01.00")
        self.assertEqual(self.keys(), ["package_version"])
        self.build_log('ERROR: This copy is a different version of the game: "TEKKEN 5" version 01.01, content ID x')
        self.assertEqual(self.keys(), ["package_version"])
        self.build_log("  program content ID: UP0700-NPUB30009_00-0000000000000000 (its license: ...)\nERROR: x")
        self.assertEqual(self.keys(), ["package_version"])

    # a player's T5DR 1.2.0 log (release launcher, forwarded by the owner 2026-11-04): BUILD GAME with the EU Online
    # v02.01 package refused after 1 s
    LOG_120_EU_ONLINE = (
        "== Decrypt the game program ==\n"
        "  package content ID: EP9000-NPEA00019_00-TEKKENRETAIL0000\n"
        "  PARAM.SFO: TEKKEN\u21225 DARK RESURRECTION ONLINE / NPEA00019 / version 01.00 (VERSION 02.01)\n"
        "  program content ID: EP9000-NPEA00019_00-TEKKENRETAIL0000 (its license: "
        "EP9000-NPEA00019_00-TEKKENRETAIL0000.rap)\n"
        'ERROR: This copy is a different version of the game: "TEKKEN\u21225 DARK RESURRECTION ONLINE" version 01.00, '
        "content ID EP9000-NPEA00019_00-TEKKENRETAIL0000 (program SHA-1 ff07efe07be2...). The port supports only "
        "Tekken 5: Dark Resurrection (PS3, EU PSN, NPEA00019 v01.00), content ID EP9000-NPEA00019_00-0000000000000000.")

    def test_the_1_2_0_refusal_of_the_eu_online_edition(self):
        self.build_log(self.LOG_120_EU_ONLINE)
        found = pc.check(self.out, FOUR, no_fw)
        self.assertEqual([f.key for f in found], ["eu_online_refused"])     # not "version 01.00", not a wrong package
        title, seen, fix = found[0].text()
        self.assertEqual(title, "Your package is the European Online edition (version 02.01)")
        self.assertIn("press BUILD GAME", fix)
        self.assertIn("online against US and European Online players", fix)
        de = found[0].text(lambda s, **v: pc_tr("de", s, **v))
        self.assertNotEqual(de[0], title)

    def test_eu_online_game_hint(self):
        os.makedirs(os.path.join(self.out, "build"))
        with open(os.path.join(self.out, "build", "t5dr_build.json"), "w") as f:
            f.write('{"title": "NPEA00019", "version": "02.01"}')
        found = pc.check(self.out, FOUR, no_fw)
        self.assertEqual([f.key for f in found], ["eu_online"])
        self.assertIn("NPEA00019 version 02.01", found[0].text()[1] + found[0].text()[2])

    def test_a_build_that_went_well_says_nothing(self):
        self.build_log(SFO_0101.replace("01.01", "01.00") + "MemoryError (an old attempt)", code=0)
        self.assertEqual(self.keys(), [])
        self.build_log(SFO_0101.replace("01.01", "01.00") + "  program OK", code=2)
        self.assertEqual(self.keys(), [])                       # failed, but for none of the known reasons

    def test_unpack_out_of_memory(self):
        self.build_log("Traceback (most recent call last):\n  File \"pkg_extract.py\", line 300, in main\n"
                       "MemoryError\nERROR: step 'Unpack' failed")
        self.assertEqual(self.keys(), ["unpack_memory"])

    def test_package_cut_short(self):
        self.build_log("ERROR: The package is 600,000,000 bytes, the supported one is 619,430,240 bytes: the "
                       "download is incomplete or it is a different file. Download it again.")
        self.assertEqual(self.keys(), ["package_damaged"])

    def test_right_size_decrypt_failure_does_not_blame_the_package(self):
        self.build_log('ERROR: Decrypting the game program failed (see the log above). '
                       'The package has the right size. Tick "Redo every step" and press BUILD GAME again. If it '
                       'fails again, the license file (.rap) or the key data does not fit: press "Report a problem".')
        self.assertNotIn("package_damaged", self.keys())

    def test_generic_decrypt_failure_does_not_prove_the_package_is_short(self):
        self.build_log("ERROR: Decrypting the game program failed (see the log above).")
        self.assertNotIn("package_damaged", self.keys())

    def test_old_generic_size_hint_does_not_prove_the_package_is_short(self):
        self.build_log('ERROR: Decrypting the game program failed (see the log above). Tick "Redo every step" '
                       'and press BUILD GAME again; if it fails again, check that the package is 619,430,240 bytes.')
        self.assertNotIn("package_damaged", self.keys())


class GameLogTest(Base):
    def test_haswell_device_loss_names_the_selected_adapter(self):
        for name in ("Intel HD Graphics 4200", "Intel HD Graphics 4400", "Intel(R) HD Graphics 4600",
                     "Intel HD Graphics 5000", "Intel Iris Graphics 5100", "Intel Iris Pro Graphics 5200"):
            with self.subTest(name=name):
                self.game_log(f"[gpu] adapter: {name} (vendor 8086, 0 MB, feature level 11_0, "
                              "resource binding tier 1, integrated)\n"
                              "[gpu] device lost at Present: synthetic\n")
                found = next((f for f in pc.check_game_log(self.out) if f.key == "intel_hd4400_device_lost"), None)
                self.assertIsNotNone(found, name)
                title, seen, fix = found.text()
                self.assertEqual(title, f"{name}: graphics device lost")
                self.assertIn(name, seen)
                self.assertIn(name, fix)
                self.assertTrue(pc.help_url(found).endswith("#intel-hd-4400-exit-code-12-at-start"))

    def test_corrupted_data_box(self):
        self.game_log("[cellMsgDialog] Open2(type=0x00000001, msg='The installed game data is corrupted.\n"
                      "Delete it and install again.')\n[DIALOG] The installed game data is corrupted.\n")
        found = pc.check(self.out, FOUR, no_fw)
        self.assertEqual([f.key for f in found], ["package_damaged"])
        self.assertIn('"The installed game data is corrupted."', found[0].text()[1])

    def test_only_the_newest_game_log(self):
        self.game_log("[DIALOG] The installed game data is corrupted.\n", "game-1.log", age=3600)
        self.game_log("[gpu] adapter: X (vendor 10DE, 2048 MB, feature level 11_0, resource binding tier 2, x)\n",
                      "game-2.log")
        self.assertEqual(self.keys(), [])

    def test_old_graphics_card(self):
        self.game_log("[gpu] adapter: NVIDIA GeForce GT 730 (vendor 10DE, 4096 MB, feature level 11_0, resource "
                      "binding tier 1, dedicated)\n")
        found = pc.check(self.out, FOUR, no_fw)
        self.assertEqual([(f.key, f.kind) for f in found], [("gpu_tier1", "hint")])
        self.assertIn("NVIDIA GeForce GT 730", found[0].text()[2])


class PcTest(Base):
    def test_two_cores_and_wine(self):
        found = pc.check(self.out, {"cores": 2, "logical": 4, "wine": "Wine 9.0"}, no_fw)
        self.assertEqual([f.key for f in found], ["two_cores", "wine"])
        self.assertEqual(found[0].text()[1], "This PC: 2 cores, 4 logical processors.")
        self.assertEqual(found[1].text()[1], "This PC: Wine 9.0.")

    def test_processor_without_sse41(self):
        found = pc.check(self.out, {"cores": 2, "logical": 2, "wine": None, "sse41": False}, no_fw)
        self.assertEqual([(f.key, f.kind) for f in found], [("old_cpu", "problem"), ("two_cores", "hint")])
        self.assertEqual(found[0].text()[1], "This PC: no SSE4.1.")
        self.assertEqual(pc.help_url(found[0]).split("#")[1], "this-processor-is-too-old-or-build-the-game-again")
        self.assertEqual(self.keys(facts=dict(FOUR, sse41=True)), [])
        self.assertEqual(self.keys(facts=dict(FOUR, sse41=True, sse2_runtime=True)), [])

    def test_processor_without_sse41_with_the_sse2_runtime(self):
        # the release carries runtime/sse2: BUILD GAME uses it, so a hint with the speed, not a stop
        found = pc.check(self.out, {"cores": 4, "logical": 4, "wine": None, "sse41": False, "sse2_runtime": True},
                         no_fw)
        self.assertEqual([(f.key, f.kind) for f in found], [("old_cpu", "hint")])
        title, seen, fix = found[0].text()
        self.assertIn("slower build", title)
        self.assertEqual(seen, "This PC: no SSE4.1.")
        self.assertIn("1.3 times", fix)
        self.assertIn("estimates", fix)

    def test_wine_from_the_game_log(self):
        self.game_log("[wine] Wine 9.0 (Proton) Proton: GE-Proton10-4 on Linux -- RSX_VERTEX_THREADS=0 PS3_LWM_FAST=0\n")
        self.assertEqual(self.keys(), ["wine"])

    def test_firewall(self):
        fw = lambda exe: types.SimpleNamespace(state="blocked", blocked=["game"], exe=exe)   # noqa: E731
        found = pc.check(self.out, FOUR, fw)
        self.assertEqual([f.key for f in found], ["firewall"])
        self.assertIn(os.path.join(self.out, "build", "cmake"), found[0].text()[2])
        self.assertEqual(self.keys(fw=lambda exe: types.SimpleNamespace(state="blocked", blocked=["launcher"])), [])
        self.assertEqual(self.keys(fw=lambda exe: 1 / 0), [])                       # a failing look: nothing

    def test_problems_before_hints(self):
        self.build_log("MemoryError while unpacking")
        found = pc.check(self.out, {"cores": 2, "logical": 2, "wine": None}, no_fw)
        self.assertEqual([f.key for f in found], ["unpack_memory", "two_cores"])

    def test_facts_of_this_pc(self):
        f = pc.system_facts()
        self.assertEqual(set(f) - {"sse41"}, {"cores", "logical", "wine", "sse2_runtime"})
        if os.name == "nt":
            self.assertTrue(f["sse41"])                 # (no PC that runs these tests lacks it)
        self.assertIsNone(f["wine"])                    # (the tests run on Windows itself)

    def test_command_line(self):
        import contextlib
        import io
        from unittest import mock
        # this PC's facts and firewall stand in fixed (a 2-processor CI runner is itself a finding: "few cores")
        real = pc.check
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf),                 mock.patch.object(pc, "check", lambda out: real(out, FOUR, no_fw)):
            self.assertEqual(pc.main(["--out", self.out]), 0)
        self.assertIn("No known problem found.", buf.getvalue())


@unittest.skipIf(tk is None, "no tkinter")
class WindowTest(Base):
    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"no display: {e}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def dialog(self, facts, **kw):
        opened = []
        d = ui.CheckDialog(self.root, self.out, visible=False, facts=facts, fw=no_fw, open_url=opened.append, **kw)
        t_end = time.monotonic() + 10
        while d.findings is None and time.monotonic() < t_end:
            self.root.update()
            time.sleep(0.02)
        self.root.update()
        return d, opened

    def texts(self, w):
        out = []
        for c in w.winfo_children():
            try:
                out.append(str(c.cget("text")))
            except tk.TclError:
                pass
            out += self.texts(c)
        return out

    def test_findings_and_help(self):
        self.build_log(SFO_0101 + "ERROR: x")
        reports = []
        d, opened = self.dialog({"cores": 2, "logical": 4, "wine": None}, report=lambda: reports.append(1))
        texts = self.texts(d.top)
        self.assertIn("Your game package is version 01.01", texts)
        self.assertIn("Your processor has 2 cores", texts)
        helps = [w for w in d.list.winfo_children()[0].winfo_children()[0].winfo_children()
                 if isinstance(w, tk.ttk.Button)]
        helps[0].invoke()
        self.assertTrue(opened[0].endswith("#this-copy-is-a-different-version-of-the-game"))
        d._report()
        self.assertEqual(reports, [1])
        d.close()

    def test_nothing_found_in_german(self):
        from t5lobby import i18n
        i18n.set_language("de")
        self.addCleanup(i18n.set_language, "en")
        d, _ = self.dialog(FOUR)
        texts = self.texts(d.top)
        self.assertIn("Kein bekanntes Problem gefunden.", texts)
        self.assertIn("Mein Problem prüfen", texts)
        self.assertEqual(i18n.missing(), [])
        d.close()


if __name__ == "__main__":
    unittest.main()
