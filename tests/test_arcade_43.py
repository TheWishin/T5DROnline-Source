"""Arcade 4:3 (ps3recomp patch 0134, launcher Settings -> Picture format, docs/PICTURE_FORMAT.md "Arcade 4:3").
No game needed.

* tests/c/hud43_test.c checks the layout rules (libs/video/rsx_hud43.h, taken out of the patch itself): the
  fight's top HUD on the arcade screen's places, the mirror, the fit of menus, the clip and scissor forms, the
  sides' enlarged picture. With a runtime tree that has the patch (PS3RECOMP_DIR) also the present's rectangle.
  Skipped without a Windows C compiler.
* The patch: it is presentation only (no guest memory write, nothing the simulation reads), its switches, the
  series order.
* The game side (src/netplay/hud43.cpp) only reads which screen is up, never in a re-simulated frame.
* The launcher: "Arcade 4:3" in place of "True 4:3" (a saved choice migrates), the same setting for offline,
  online and replays, "Sides of the screen" sent with the 4:3 formats only, every text in every catalog.
"""
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, NativeTemporaryDirectory

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import core  # noqa: E402

PATCH_DIR = os.path.join(ROOT, "patches", "ps3recomp")
PATCH = os.path.join(PATCH_DIR, "0134-arcade-43-hud.patch")
LLVM_CL = r"C:\Program Files\LLVM\bin\clang-cl.exe"


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def new_file_from_patch(patch_text, path):
    """The content of a file the patch creates (its '+' lines)."""
    m = re.search(r"(?ms)^diff --git a/%s b/%s\n.*?^@@[^\n]*\n(.*?)(?=^diff --git |\Z)" % (re.escape(path),
                                                                                      re.escape(path)), patch_text)
    if not m:
        raise AssertionError(f"{path} is not a new file of the patch")
    lines = [ln[1:] for ln in m.group(1).split("\n") if ln.startswith("+")]
    return "\n".join(lines) + "\n"


def added_lines(patch_text, path=None):
    out, cur = [], None
    for ln in patch_text.split("\n"):
        if ln.startswith("diff --git a/"):
            cur = ln.split(" b/")[-1]
        elif ln.startswith("+") and not ln.startswith("+++") and (path is None or cur == path):
            out.append(ln[1:])
    return out


def find_vcvars():
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    vswhere = os.path.join(pf86, "Microsoft Visual Studio", "Installer", "vswhere.exe")
    if os.path.isfile(vswhere):
        r = subprocess.run([vswhere, "-latest", "-products", "*", "-property", "installationPath"],
                           capture_output=True, text=True, timeout=60)
        for line in r.stdout.splitlines():
            p = os.path.join(line.strip(), "VC", "Auxiliary", "Build", "vcvars64.bat")
            if os.path.isfile(p):
                return p
    return None


def tree_with_patch():
    for c in (os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")):
        if c and os.path.isfile(os.path.join(c, "libs", "video", "rsx_hud43.h")):
            return c
    return None


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(PATCH):
            raise unittest.SkipTest("patch 0134 not in this tree")
        if os.name != "nt":
            raise unittest.SkipTest("built with the Windows toolchain")
        vcvars = find_vcvars()
        clang = shutil.which("clang-cl") or (LLVM_CL if os.path.isfile(LLVM_CL) else None)
        if not vcvars or not (clang or shutil.which("cl")):
            raise unittest.SkipTest("no Windows C compiler")
        cls.tmp = NativeTemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        inc = os.path.join(cls.tmp.name, "inc")
        os.makedirs(inc)
        header = os.path.join(inc, "libs", "video", "rsx_hud43.h")
        os.makedirs(os.path.dirname(header))
        with open(header, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_file_from_patch(text("patches", "ps3recomp", "0134-arcade-43-hud.patch"),
                                        "libs/video/rsx_hud43.h"))
        # the later patch that changes the header (0138: one factor for the letters of a line)
        r = subprocess.run(["git", "apply", "-p1", "--include=libs/video/rsx_hud43.h",
                            os.path.join(ROOT, "patches", "ps3recomp", "0138-arcade43-letters.patch")], cwd=inc,
                           env=dict(os.environ, GIT_CEILING_DIRECTORIES=cls.tmp.name),
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError("0138 does not apply to the header of 0134: " + r.stderr[-500:])
        flags = f'/I "{os.path.dirname(header)}"'
        tree = tree_with_patch()
        cls.with_rect = bool(tree)
        if tree:
            flags += f' /DHUD43_WITH_RECT /I "{os.path.join(tree, "libs", "video")}"'
        exe = os.path.join(cls.tmp.name, "hud43_test.exe")
        src = os.path.join(ROOT, "tests", "c", "hud43_test.c")
        cc = f'"{clang}"' if clang else "cl"
        cmd = (f'"{vcvars}" >nul 2>&1 && {cc} /nologo /O1 /W3 /D_CRT_SECURE_NO_WARNINGS {flags} "{src}" '
               f'/Fe:"{exe}" /Fo:"{os.path.join(cls.tmp.name, "hud43_test.obj")}"')
        r = subprocess.run(f'cmd /s /c "{cmd}"', capture_output=True, text=True, timeout=600)
        if not os.path.isfile(exe):
            raise AssertionError("could not build tests/c/hud43_test.c: " + (r.stdout + r.stderr)[-1500:])
        cls.exe = exe

    def test_c_unit_test_passes(self):
        r = subprocess.run([self.exe], capture_output=True, text=True, timeout=120, cwd=self.tmp.name)
        tail = r.stdout[-3000:]
        self.assertEqual(r.returncode, 0, tail)
        self.assertRegex(r.stdout, r"(?m)^PASS \d+ checks$", tail)


class Patch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(PATCH):
            raise unittest.SkipTest("patch 0134 not in this tree")
        cls.patch = text("patches", "ps3recomp", "0134-arcade-43-hud.patch")

    def test_files_it_touches(self):
        files = re.findall(r"(?m)^diff --git a/(\S+)", self.patch)
        self.assertEqual(sorted(files), ["libs/video/rsx_hud43.h", "libs/video/rsx_live_draw.c",
                                         "libs/video/rsx_live_draw.h", "libs/video/rsx_picture_rect.h"])

    def test_presentation_only(self):
        # nothing the game or the simulation reads: no guest memory access, no register file, no display mode
        added = "\n".join(added_lines(self.patch))
        for bad in ("vm_write", "vm_read", "vm_base", "ppu_ctx", "cellVideoOut", "s_report_aspect",
                    "CELL_VIDEO_OUT", "PS3_VIDEO_ASPECT", "sys_memory", "getenv(\"T5_"):
            self.assertNotIn(bad, added, bad)
        # the layout header is pure arithmetic: no state of its own, no library but math
        hdr = new_file_from_patch(self.patch, "libs/video/rsx_hud43.h")
        self.assertEqual(sorted(set(re.findall(r"(?m)^#include\s+[<\"]([^>\"]+)", hdr))), ["math.h", "stdint.h"])
        self.assertNotRegex(hdr, r"(?m)^static\s+(?!inline)(?!const)\w")      # no file-scope variables

    def test_switches(self):
        added = "\n".join(added_lines(self.patch))
        for want in ('"arcade"', "RSX_PIC_ARCADE", "PS3_PICTURE_SIDES", "PS3_HUD43", "RSX_HUD43_TRACE",
                     "rsx_live_draw_set_hud43_scene", "[hud43]", "[display] sides:"):
            self.assertIn(want, added, want)
        # the 16:9 formats never reach the layout: it is asked for by the picture format (or the test switch)
        self.assertIn("rsx_picture_mode_env() == RSX_PIC_ARCADE", added)

    def test_sides_only_beside_the_picture(self):
        # the blurred picture is drawn in the present, after the clear and only into the bars
        added = "\n".join(added_lines(self.patch, "libs/video/rsx_live_draw.c"))
        self.assertIn("ld_sides_wanted(", added)
        self.assertIn("ld_sides_draw(", added)
        self.assertIn("h43_cover(", added)

    def test_series_order(self):
        names = sorted(n for n in os.listdir(PATCH_DIR) if n.endswith(".patch"))
        i = names.index("0134-arcade-43-hud.patch")
        self.assertTrue(all(n[:4] < "0134" for n in names[:i]), names[max(0, i - 3):i + 1])
        self.assertTrue(all(n[:4] > "0134" for n in names[i + 1:]), names[i:])

    def test_documented(self):
        doc = text("docs", "PICTURE_FORMAT.md")
        for want in ("Arcade 4:3", "PS3_PICTURE=arcade", "PS3_PICTURE_SIDES", "patch 0134", "Sides of the screen"):
            self.assertIn(want, doc, want)


class GameSide(unittest.TestCase):
    def test_reads_only_which_screen_is_up(self):
        src = text("src", "netplay", "hud43.cpp")
        self.assertIn("t5_df_mode_cur()", src)
        self.assertIn("rsx_live_draw_set_hud43_scene(", src)
        for bad in ("vm_write", "write32", "write16", "write8", "memcpy(", "ps3_icall", "detour"):
            self.assertNotIn(bad, src, bad)

    def test_frame_hook_not_in_resimulation(self):
        src = text("src", "netplay", "t5_hooks.cpp")
        self.assertIn("if (!rb::net::bypass()) t5_hud43_frame();", src)

    def test_state_hash_does_not_know_it(self):
        # nothing of the picture format reaches the code that hashes or exchanges state
        for parts in (("src", "netplay", "netplay_core.cpp"), ("src", "rollback", "rb_net.cpp")):
            p = os.path.join(ROOT, *parts)
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as f:
                    s = f.read()
                self.assertNotIn("hud43", s, parts)
                self.assertNotIn("PS3_PICTURE", s, parts)


class Launcher(unittest.TestCase):
    def settings(self, saved):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "launcher.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        return core.Settings(p)

    def test_offered_in_place_of_true_43(self):
        self.assertEqual(list(core.PICTURE_FORMATS), ["fit", "fill", "stretch", "4:3", "arcade"])
        for label in core.PICTURE_FORMATS.values():
            self.assertNotIn("offline only", label)
            self.assertNotIn("True 4:3", label)
        self.assertTrue(core.PICTURE_FORMATS[core.ARCADE_43].startswith("Arcade 4:3"))

    def test_old_setting_migrates_and_is_saved_as_arcade(self):
        s = self.settings({"picture": "true43"})
        self.assertEqual(s["picture"], "arcade")
        s.save()
        with open(s.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["picture"], "arcade")

    def test_env(self):
        env = self.settings({"picture": "arcade"}).env_overrides()
        self.assertEqual((env.get("PS3_PICTURE"), env.get("PS3_PICTURE_SIDES")), ("arcade", "blur"))
        self.assertNotIn("PS3_VIDEO_ASPECT", env)
        env = self.settings({"picture": "arcade", "picture_sides": "black"}).env_overrides()
        self.assertEqual(env.get("PS3_PICTURE_SIDES"), "black")
        env = self.settings({"picture": "4:3", "picture_sides": "black"}).env_overrides()
        self.assertEqual((env.get("PS3_PICTURE"), env.get("PS3_PICTURE_SIDES")), ("4:3", "black"))
        # the sides only matter beside a 4:3 picture
        for key in ("fit", "fill", "stretch"):
            self.assertNotIn("PS3_PICTURE_SIDES", self.settings({"picture": key, "picture_sides": "black"})
                             .env_overrides(), key)
        s = self.settings({"picture": "arcade", "picture_sides": "plaid"})
        self.assertEqual(s["picture_sides"], "blur")

    def test_same_setting_online_and_in_replays(self):
        # picture only: a game started for online play, a spectator's game and a replay get it unchanged
        for online in ({"T5_CTL_DIR": "x"}, {"T5_NET_MODE": "replay"}, {"T5_NET_MODE": "net"}):
            env = self.settings({"picture": "arcade", "picture_sides": "black"}).env_overrides()
            env.update(online)
            self.assertTrue(core.is_online_env(env), online)
            core.online_picture_env(env)
            self.assertEqual((env.get("PS3_PICTURE"), env.get("PS3_PICTURE_SIDES")), ("arcade", "black"), online)
            self.assertIsNone(env["PS3_VIDEO_ASPECT"])

    def test_extra_settings_line_is_named(self):
        s = self.settings({"picture": "arcade", "extra_env": "PS3_PICTURE_SIDES=black"})
        self.assertEqual(core.extra_env_override(s, "picture_sides"), "PS3_PICTURE_SIDES=black")

    def test_settings_window(self):
        src = text("launcher", "t5dr_launcher.pyw")
        for want in ('t("Sides of the screen")', "self.picture_sides_state()", "core.PICTURE_43",
                     'self.settings["picture_sides"] = self.picture_sides_var.get()'):
            self.assertIn(want, src, want)
        self.assertNotIn("offline only", src[src.index('t("Picture format")'):src.index('t("VSync")')])

    def test_texts_in_every_catalog(self):
        sys.path.insert(0, os.path.join(ROOT, "lobby"))
        texts = list(core.PICTURE_FORMATS.values()) + list(core.PICTURE_SIDES.values()) + [
            "Sides of the screen", "What is shown beside a 4:3 picture on a wider screen.",
            "Arcade 4:3 shows the game like the arcade machine did: a 4:3 picture with larger life bars at its "
            "edges, offline and online."]
        for lang in ("de", "es", "fr", "ja", "ko", "pt_br"):
            cat = importlib.import_module(f"t5lobby.i18n_{lang}").MESSAGES
            for w in texts:
                self.assertIn(w, cat, (lang, w))
                self.assertTrue(cat[w].strip(), (lang, w))
            self.assertFalse([k for k in cat if k.startswith("True 4:3")], lang)


if __name__ == "__main__":
    unittest.main()
