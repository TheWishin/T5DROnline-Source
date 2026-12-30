"""Arcade 4:3: the 3D view (1.2.8; docs/PICTURE_FORMAT.md "Arcade 4:3: the 3D view"). No game needed.

* tests/c/arcade43_test.cpp (src/netplay/arcade43_logic.h): the switch's spellings, matrix products and
  inverses, the view matrix from guest words, the projection from the field of view and the angle factor, the
  clip matrix (a point seen by the 4:3 camera lands where that camera's projection, enlarged 1.084, puts it;
  equal cameras give the plain scale), the word merge that carries the private camera's memory, and which frame a
  private camera continues from (live, re-simulated, after a cut).
* The wiring: the private pass sits on the game's two camera functions, both listed as hook slots; everything
  the pass wrote is put back before the game goes on; the renderer gets a matrix only for frames that are shown
  (never from a re-simulated one); the frame hook calls the module before anything else in the frame.
* ps3recomp patch 0133: renderer only -- it touches libs/video/rsx_live_draw.c and .h, writes no guest memory,
  and changes nothing while the request is off.
"""
import os
import re
import subprocess
import unittest

from helpers import ROOT, NativeTemporaryDirectory
from test_always_left import build, compiler

PATCH = os.path.join(ROOT, "patches", "ps3recomp", "0133-arcade43-3d.patch")


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Logic(unittest.TestCase):
    def test_c_unit_test_passes(self):
        vcvars, clang = compiler()
        with NativeTemporaryDirectory() as d:
            exe = os.path.join(d, "arcade43_test.exe")
            build(vcvars, clang, os.path.join(ROOT, "tests", "c", "arcade43_test.cpp"), exe, "/std:c++17 /EHsc")
            r = subprocess.run([exe], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:])
        self.assertRegex(r.stdout, r"(?m)^PASS \d+ checks")

    def test_numbers_of_the_format(self):
        h = text("src", "netplay", "arcade43_logic.h")
        self.assertRegex(h, r"kZoom\s*=\s*1\.084\b")
        self.assertRegex(h, r"kMinDist43\s*=\s*4200\.0f")
        # pure: no guest memory, no runtime header
        for word in ("vm_base", "ppu_context", "#include \"rb_", "getenv"):
            self.assertNotIn(word, h)


class Wiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = text("src", "netplay", "arcade43.cpp")

    def test_switch_names(self):
        self.assertIn('a43::format_is_arcade(getenv("PS3_PICTURE")) || a43::format_is_arcade(getenv("PS3_PICTURE_FORMAT"))',
                      self.src)

    def test_hook_slots_listed(self):
        slots = text("src", "rollback", "hook_slots.txt")
        addrs = re.findall(r"kFn\w+\s*=\s*T5_US\(0x([0-9A-Fa-f]+)u\);", self.src)
        self.assertEqual(len(addrs), self.src.count("rb::detour("), "a detour without a kFn constant")
        for addr in addrs:
            self.assertRegex(slots, r"(?mi)^%08X\b" % int(addr, 16), "guest function %s is detoured but not a hook slot" % addr)
        self.assertRegex(slots, r"(?m)^00081D34\b.*arcade43")
        self.assertRegex(slots, r"(?m)^0008220C\b.*arcade43")

    def test_frame_hook_calls_the_module_first(self):
        hooks = text("src", "netplay", "t5_hooks.cpp")
        m = re.search(r"\nvoid on_frame_start\(ppu_context\* ctx\)\n\{\n((?:\s*/\*.*?\*/\n)?)(.*?)\n", hooks, re.S)
        self.assertTrue(m)
        self.assertIn("t5_arcade43_boundary(ctx,", m.group(2))

    def test_private_pass_puts_everything_back(self):
        m = re.search(r"/\* the private camera's pass \*/(.*?)\n    if \(check\)", self.src, re.S)
        self.assertTrue(m, "the private pass was reshaped: look at this test again")
        tail = m.group(1)
        # its result is taken out, then the game's own result, the stack and the registers go back, in that order
        order = [tail.index(s) for s in ("copy_out(g_priv);", "copy_in(g_post);", "memcpy(vm_base + sp - kStackBelow, g_stack.data()",
                                         "*ctx = out;")]
        self.assertEqual(order, sorted(order))
        # the only stores into guest memory: wr32 and its body, the range copies, the stack copy, and the two developer tools
        # (the check's put-back of a leaked word, the recorded screen positions of the reference playback)
        stores = re.findall(r"memcpy\(vm_base \+[^;]*;|wr32\([^;]*;", self.src)
        self.assertEqual(len(stores), 6, stores)

    def test_matrix_reaches_the_renderer_only_for_shown_frames(self):
        self.assertIn("if (!resim) rsx_live_draw_set_arcade43(1, g_matrix);", self.src)
        self.assertIn("const bool resim = rb::net::bypass();", self.src)
        # every other hand-over is the plain scale at a frame boundary of the main thread
        self.assertEqual(self.src.count("rsx_live_draw_set_arcade43(1, g_matrix)"), 3)

    def test_the_game_keeps_its_16_9_camera(self):
        # the 4:3 values go into the private copy (g_work), never straight into guest memory
        for name in ("a43::kMinDist43", "a43::kAspect43"):
            for line in [l for l in self.src.split("\n") if name in l and "wrf" in l]:
                self.assertIn("g_work.data()", line)
        self.assertIn('t5game::us_only("arcade 4:3 camera")', self.src)


class Patch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PATCH, encoding="utf-8") as f:
            cls.patch = f.read()
        cls.added = "\n".join(l[1:] for l in cls.patch.splitlines() if l.startswith("+") and not l.startswith("+++"))

    def test_patch_is_presentation_only(self):
        for guest_write in ("vm_write", "wr32(", "wr16(", "vm_base", "guest_write"):
            self.assertNotIn(guest_write, self.added)
        files = re.findall(r"^diff --git a/(\S+)", self.patch, re.M)
        self.assertEqual(sorted(files), ["libs/video/rsx_live_draw.c", "libs/video/rsx_live_draw.h"])
        self.assertIn("void rsx_live_draw_set_arcade43(int on, const float* m)", self.added)

    def test_off_changes_nothing(self):
        # no draw is classified, no PSO key gets the tag and no constant block the matrix unless the request is on
        self.assertIn("if (!g_a43_want && !g_a43.on) return 0;", self.added)
        self.assertRegex(self.added, r"if \(g_a43_draw\) \{\s*/\* patch 0133: baked into the vertex shader")
        self.assertRegex(self.added, r"if \(g_a43_draw\) \{\s*/\* patch 0133: vp_a43 \*/")

    def test_only_the_3d_target_and_only_perspective_geometry(self):
        self.assertIn("return sf.clip_w > g.width && sf.clip_h > g.height;", self.added)
        self.assertIn("if (_p.w != 1.0) _p = _p.x * vp_a43[0] + _p.y * vp_a43[1] + _p.z * vp_a43[2] + _p.w * vp_a43[3];",
                      self.added)

    def test_texts_at_a_hit(self):
        """Patch 0136: Practice's HIGH / MID / LOW are drawn 1000 in front of the 16:9 camera; only such quads move."""
        with open(os.path.join(ROOT, "patches", "ps3recomp", "0136-arcade43-texts.patch"), "rb") as f:
            raw = f.read()
        self.assertNotIn(b"\r", raw)
        added = "\n".join(l[1:] for l in raw.decode("utf-8").splitlines() if l.startswith("+") and not l.startswith("+++"))
        self.assertIn("vp_a43[4].x > 0.0 && abs(_p.w - 1000.0) < 0.01", added)
        self.assertIn("a43_n <= 16u && (rsx_dsp_reg(&g.rsx, M_BLEND_ENABLE) & 1u)", added)
        self.assertIn("if (!g_a43.text) memset(cbdst + 518 * 16, 0, 16);", added)
        self.assertIn("s_cb_a43_text == g_a43.text", added)     # no other draw's row in a reused constant block
        self.assertIn('"A432"', added)                          # another shader text is another pipeline
        src = text("src", "netplay", "arcade43.cpp")
        self.assertIn("float g_matrix[20];", src)
        self.assertEqual(src.count("plain_matrix();"), 3)       # no private camera: no row
        self.assertIn("kTextDepth = 1000.0;", text("src", "netplay", "arcade43_logic.h"))

    def test_only_the_draw_that_reads_the_picture_is_its_copy(self):
        """Patch 0137: the 3D picture left bound to a unit no program reads does not cut the HUD (stages 1, 33, 37)."""
        with open(os.path.join(ROOT, "patches", "ps3recomp", "0137-arcade43-copy-reads.patch"), "rb") as f:
            raw = f.read()
        self.assertNotIn(b"\r", raw)
        added = "\n".join(l[1:] for l in raw.decode("utf-8").splitlines() if l.startswith("+") and not l.startswith("+++"))
        self.assertIn("return (big_units & fp_reads) != 0 && ld_al_is_screen(target, W, H);", added)
        self.assertEqual(added.count("ld_is_3d_copy(target, big_units, post_reads, W, H)"), 2)

    def test_line_endings_and_series(self):
        with open(PATCH, "rb") as f:
            self.assertNotIn(b"\r", f.read())
        names = sorted(n for n in os.listdir(os.path.join(ROOT, "patches", "ps3recomp")) if n.endswith(".patch"))
        nums = [n[:4] for n in names]
        self.assertEqual(len(nums), len(set(nums)), "a patch number used twice")
        self.assertIn("0133-arcade43-3d.patch", names)

    def test_documented(self):
        doc = text("docs", "PICTURE_FORMAT.md")
        self.assertIn("## Arcade 4:3: the 3D view", doc)
        for word in ("PS3_PICTURE=arcade", "0133", "T5_ARCADE43_CHECK", "RSX_ARCADE43_TRACE", "0x81D34", "0x8220C"):
            self.assertIn(word, doc)


if __name__ == "__main__":
    unittest.main()
