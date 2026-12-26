""""Always left" (1.1.9, casual matches only; docs/NETPLAY.md "Always left"): the player the game made P2 sees the
fight with themselves on the left. No game needed.

* tests/c/always_left_test.cpp (src/netplay/always_left.h): when this PC shows a fight mirrored (online P2,
  offline Versus; never the attract demo, a replay or outside a fight) and the input mapping (left <-> right,
  stick X mirrored, nothing else).
* tests/c/always_left_render_test.c (ps3recomp patch 0086, libs/video/rsx_always_left.h, taken from the patch
  itself): the vertex program run on the CPU, stable half-width HUD translation from the first frame,
  picture-copy geometry and bounded scissor shifts; mixed-side batches remain unverified.
  Synthetic scissored bars check the issue-31 diagnostic marker on both sides, full/damaged/draining bars,
  and the absence of that marker for centred/empty draws; these checks do not prove a game display fix.
  With a patched ps3recomp tree (PS3RECOMP_DIR) the test program is also checked against the runtime's
  decompiler.
* The wiring: the swap is in the exchanged local sample (both PCs simulate the same input), the frame hook
  never runs in a re-simulated frame, the renderer patch writes no guest memory, the launcher setting
  (off by default) gives T5_ALWAYS_LEFT=1.
* Casual only (1.1.9): the lobby's match kind -> T5_NET_CASUAL (a challenge / invite / unranked room: 1; ranked,
  Quick, a tournament set: 0), the setting in every match's environment, the game reads both per session.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, NativeTemporaryDirectory
from test_ps_hid import find_vcvars
from test_stage_blur import find_ps3recomp

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import core  # noqa: E402
import problem_report as report  # noqa: E402

PATCH = os.path.join(ROOT, "patches", "ps3recomp", "0086-always-left.patch")
# patch 0110 (review fix-31-hpbar P2): a flush in the middle of the HUD -- the header's layout as the series has it
SPLIT_PATCH = os.path.join(ROOT, "patches", "ps3recomp", "0110-always-left-split-hud.patch")
LLVM_CL = r"C:\Program Files\LLVM\bin\clang-cl.exe"


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def new_file_from_patch(patch_text, path):
    """The content of a file the patch adds (all '+' lines of its one hunk)."""
    out, inside = [], False
    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            inside = line.endswith(" b/" + path)
            continue
        if not inside or line.startswith(("+++", "---", "@@", "new file", "index ")):
            continue
        if line.startswith("+"):
            out.append(line[1:])
    return "\n".join(out) + "\n"


def series_header(patch_text, directory):
    """libs/video/rsx_always_left.h as the whole series leaves it: 0086's new file with 0110's hunks applied
    (git apply in a scratch folder; nothing else of the tree is needed). -> its folder."""
    root = os.path.join(directory, "series")
    hdr = os.path.join(root, "libs", "video", "rsx_always_left.h")
    os.makedirs(os.path.dirname(hdr))
    with open(hdr, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_file_from_patch(patch_text, "libs/video/rsx_always_left.h"))
    if os.path.isfile(SPLIT_PATCH):
        # A scratch directory can be below this checkout. Without its own git
        # root, apply can discover the ancestor worktree and silently skip the
        # header because its path is outside the current-directory prefix.
        r = subprocess.run(["git", "init", "-q"], cwd=root, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise AssertionError("could not initialize the header fixture: " + r.stderr[-1500:])
        r = subprocess.run(["git", "apply", "--include=libs/video/rsx_always_left.h", "--whitespace=nowarn",
                            SPLIT_PATCH], cwd=root, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise AssertionError("0110 does not apply to 0086's rsx_always_left.h: " + r.stderr[-1500:])
    return os.path.dirname(hdr)


def compiler():
    if os.name != "nt":
        raise unittest.SkipTest("built with the Windows C compiler")
    vcvars = find_vcvars()
    clang = shutil.which("clang-cl") or (LLVM_CL if os.path.isfile(LLVM_CL) else None)
    if not vcvars or not clang:
        raise unittest.SkipTest("no clang-cl / Visual Studio build tools")
    return vcvars, clang


def build(vcvars, clang, src, exe, flags=""):
    obj = os.path.splitext(exe)[0] + ".obj"
    cmd = f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /O1 /W3 /D_CRT_SECURE_NO_WARNINGS {flags} "{src}" /Fe:"{exe}" /Fo:"{obj}"'
    r = subprocess.run(f'cmd /s /c "{cmd}"', capture_output=True, text=True, timeout=600)
    if not os.path.isfile(exe):
        raise AssertionError(f"could not build {src}: " + (r.stdout + r.stderr)[-2000:])


class GameLayer(unittest.TestCase):
    def test_c_unit_test_passes(self):
        vcvars, clang = compiler()
        with NativeTemporaryDirectory() as d:
            exe = os.path.join(d, "always_left_test.exe")
            build(vcvars, clang, os.path.join(ROOT, "tests", "c", "always_left_test.cpp"), exe, "/std:c++17 /EHsc")
            r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:])
        self.assertRegex(r.stdout, r"(?m)^PASS \d+ checks$")


class Renderer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PATCH, encoding="utf-8") as f:
            cls.patch = f.read()

    def test_c_unit_test_passes(self):
        vcvars, clang = compiler()
        with NativeTemporaryDirectory() as d:
            hdr_dir = series_header(self.patch, d)
            with open(os.path.join(hdr_dir, "rsx_always_left.h"), encoding="utf-8") as f:
                hdr = f.read()
            self.assertIn("al_vp_eval", hdr)
            self.assertIn("al_hud_layout_frame", hdr)
            flags = f'/I "{hdr_dir}"'
            tree = find_ps3recomp()
            if tree:      # the runtime's own decompiler reads the test's program the same way
                flags += " /DAL_WITH_DECOMPILER " + " ".join(
                    f'/I "{os.path.join(tree, *p)}"' for p in (("libs", "video"), ("libs",), ("runtime",), ("include",)))
            exe = os.path.join(d, "always_left_render_test.exe")
            build(vcvars, clang, os.path.join(ROOT, "tests", "c", "always_left_render_test.c"), exe, flags)
            r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:])
        self.assertRegex(r.stdout, r"(?m)^PASS \d+ checks$")

    def test_series_header_applies_when_scratch_is_inside_checkout(self):
        scope = os.path.join(ROOT, "build", "always-left-fixture-tests")
        os.makedirs(scope, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scope) as directory:
            hdr_dir = series_header(self.patch, directory)
            with open(os.path.join(hdr_dir, "rsx_always_left.h"), encoding="utf-8") as f:
                hdr = f.read()
        self.assertIn("al_vp_eval", hdr)
        self.assertIn("al_hud_layout_frame", hdr, "0110 must actually patch the nested fixture")

    def test_patch_is_presentation_only(self):
        added = [l[1:] for l in self.patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
        body = "\n".join(added)
        for guest_write in ("vm_write", "wr32(", "wr16(", "vm_base", "guest_write"):
            self.assertNotIn(guest_write, body)
        files = re.findall(r"^diff --git a/(\S+)", self.patch, re.M)
        self.assertEqual(sorted(files), ["libs/video/rsx_always_left.h", "libs/video/rsx_live_draw.c",
                                         "libs/video/rsx_live_draw.h"])
        self.assertIn("void rsx_live_draw_set_always_left(int on)", body)
        # The off-by-default trace can inspect ordinary draws too; actual placement still requires the HUD gate.
        self.assertRegex(body, r"if \(g_al.active \|\| g_al_req \|\| ld_al_trace_enabled\(\)\)\s+ld_al_draw\(")
        self.assertIn("(al_mirror || al_dx_px != 0.0f)", body)

    def test_scissor_trace_uses_actual_scissor_and_does_not_change_placement(self):
        """Source-only wiring check: no compiler, external runtime tree, game, or server is consulted."""
        body = "\n".join(l[1:] for l in self.patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
        trace = re.search(r"static void ld_al_trace_scissor\(.*?\n\}\n", body, re.S)
        self.assertIsNotNone(trace)
        trace = trace.group(0)
        self.assertIn("if (!g_al_trace.enabled) return;", trace)
        self.assertIn("al_quad q = g_al_trace.raw;", trace)
        self.assertRegex(trace, r"al_hud_clip\(&h, &q, \(float\)before->left, \(float\)before->top,\s*"
                                r"\(float\)before->right, \(float\)before->bottom\)")
        self.assertIn("al_hud_side_clipped_center(&g_al_trace.raw, &q)", trace)
        self.assertIn("side_clipped_center=%d", trace)
        self.assertNotIn("al_hud_place(", trace)
        self.assertNotIn("al_hud_note(", trace)
        self.assertNotRegex(trace, r"(?:before|after)->\w+\s*=(?!=)")
        self.assertNotRegex(trace, r"g_al_trace\.raw\s*=")
        # The clipped COPY appears only in this diagnostic; the layout and transform keep the original q.
        draw = re.search(r"static void ld_al_draw\(.*?\n\}\n", body, re.S)
        self.assertIsNotNone(draw)
        draw = draw.group(0)
        self.assertNotIn("al_hud_clip(", draw)
        self.assertIn("const int hud = want && g_al.active && g_al.copy_seen;", draw)
        # Issue #31: the placement is decided from this draw alone -- no layout remembered from earlier frames
        # (that history kept a fill touching the timer in place while its frame moved, and flickered).
        self.assertIn("al_hud_place(&q, n, &why)", draw)
        self.assertNotIn("al_hud_note(", body)
        self.assertNotIn("al_hud_frame_end(", body)
        self.assertLess(draw.index("g_al_trace.raw = q;"), draw.index("al_hud_place("))
        # Capture the renderer's already-computed scissor before mirror/move, then trace before host scaling.
        capture = self.patch.index("+    const D3D12_RECT al_sc_before = sc;")
        transform = self.patch.index("+    if ((al_mirror || al_dx_px != 0.0f)")
        emit = self.patch.index("+    if (ld_al_trace_enabled()) ld_al_trace_scissor(&al_sc_before, &sc,")
        scale = self.patch.index("     if (tscale != 1.0f)", emit)
        self.assertLess(capture, transform)
        self.assertLess(transform, emit)
        self.assertLess(emit, scale)

    def test_side_hud_placed_from_the_frame_before_its_list_runs(self):
        """The owner's look (normal-view layout) without frame history: side draws are placed together
        right before the command list that holds them runs, each in a constant block of its own."""
        body = "\n".join(l[1:] for l in self.patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
        # first thing of ld_flush_owned, which closes and executes the list (the hunk's context)
        self.assertRegex(self.patch, r" static void ld_flush_owned\(ld_flush_reason reason\)\r?\n \{\r?\n"
                                     r"     ld_begin_recording\(\);\r?\n\+    ld_al_resolve\(reason\);")
        resolve = re.search(r"static void ld_al_resolve\(ld_flush_reason reason\)\n\{.*?\n\}\n", body, re.S).group(0)
        self.assertIn("al_hud_layout(g_al_pend.q, g_al_pend.can_mirror, n, mir, dxs);", resolve)
        self.assertIn("g_al_pend.n = 0;", resolve)          # this frame's draws only
        self.assertIn("const int cb_reuse = !al_defer && ", body)
        self.assertIn("if (al_defer) s_cb_after = 0;", body)
        # culling on: never mirrored (a mirror reverses the winding)
        self.assertIn("g_al_dcm = !(rsx_dsp_reg(&g.rsx, M_CULL_FACE_ENABLE) & 1u);", body)
        # a narrow scissor cannot follow a later placement: that draw is moved at once
        self.assertIn("sc.left <= 0 && sc.top <= 0 && sc.right >= (LONG)W && sc.bottom >= (LONG)H", body)

    def test_scene_copy_requires_evaluated_geometry_and_actual_texture_reads(self):
        added = "\n".join(l[1:] for l in self.patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
        start = added.index("static void ld_al_draw(")
        draw = added[start:added.index("\n}\n", start)]
        # A stale render-target binding cannot identify the copy on its own. Use the current FP's
        # actual TEX instructions even on tier 2 (its cached descriptor mask is intentionally all).
        self.assertIn("rsx_fp_texture_mask(fp, g_ld_current_pso.fp_size)", draw)
        self.assertRegex(draw, r"if \(\(reads & 1u\) && t0\.enabled && al_picture_quad\(")
        self.assertLess(draw.index("al_vp_eval("), draw.index("al_picture_quad("))
        self.assertIn("xy[k][0] = x; xy[k][1] = y;", draw)
        self.assertIn("if (!((reads >> t) & 1u)) continue;", draw)
        # Guest scissors must be clipped before the unsigned host-pixel scaling in the renderer.
        self.assertIn("al_clip_scissor(W, al_dx_px, al_mirror, &l, &rr);", added)

    def test_filter_kernel_copy_counts_as_the_3d_picture(self):
        """patch 0111: a soft-focus stage's screen copy reads the 3D target through its guest-size view
        (view_big), which is not in surf_used -- Always left must see that view, or it never switches on."""
        path = os.path.join(ROOT, "patches", "ps3recomp", "0111-always-left-kernel-copy.patch")
        with open(path, encoding="utf-8") as f:
            patch = f.read()
        files = re.findall(r"^diff --git a/(\S+)", patch, re.M)
        self.assertEqual(files, ["libs/video/rsx_live_draw.c"])
        added = "\n".join(l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
        removed = "\n".join(l[1:] for l in patch.splitlines() if l.startswith("-") and not l.startswith("---"))
        self.assertIn("ld_al_draw(target, surf_used, n_surf_used,", removed)
        self.assertIn("if (view_big >= 0)", added)
        self.assertIn("if (!seen) al_surf[n_al++] = (u32)view_big;", added)
        self.assertIn("ld_al_draw(target, al_surf, n_al,", added)
        # room for the extra surface; the draw's own list (used by the rest of the draw) stays as it was
        self.assertIn("u32 al_surf[SRV_TABLE_SIZE + 1]", added)
        self.assertNotRegex(added, r"surf_used\[[^\]]*\]\s*=(?!=)")
        for guest_write in ("vm_write", "wr32(", "wr16(", "guest_write"):
            self.assertNotIn(guest_write, added)

    def test_series_order(self):
        names = sorted(n for n in os.listdir(os.path.join(ROOT, "patches", "ps3recomp")) if n.endswith(".patch"))
        # in the series, its number taken once (the Mac patches 0100-0102 come later)
        self.assertIn("0086-always-left.patch", names)
        nums = [n[:4] for n in names]
        self.assertEqual(len(nums), len(set(nums)), "a patch number used twice")


class Wiring(unittest.TestCase):
    def test_swap_in_the_exchanged_sample(self):
        core_src = text("src", "netplay", "netplay_core.cpp")
        m = re.search(r"PadInput sample_local\(uint32_t f\)\n\{(.*?)\n\}", core_src.replace("\r\n", "\n"), re.S)
        self.assertTrue(m)
        self.assertIn("return always_left_input(in);", m.group(1))
        # the menu inject (direct fight driving the select screen) is never swapped
        self.assertLess(m.group(1).index("g_local_inject_on"), m.group(1).index("always_left_input"))

    def test_frame_hook_not_in_resimulation(self):
        hooks = text("src", "netplay", "t5_hooks.cpp")
        self.assertIn("if (!rb::net::bypass()) t5_always_left_frame();", hooks)
        self.assertIn("if (t5_always_left_enabled() && !t5_always_left_df_pads())", hooks)
        self.assertIn('"cellPadGetData(always left)", t5_always_left_pad_read', hooks)

    def test_game_side_writes_only_the_pad_data_the_game_reads(self):
        src = text("src", "netplay", "always_left.cpp").replace("\r\n", "\n")
        # Writes: only the selected mirrored port's requested pad data.
        start = src.index('extern "C" void t5_always_left_pad_fix')
        fn = src[start:src.index("\n}\n", start)]
        self.assertEqual(src.count("wr16("), fn.count("wr16(") + 1)   # + its definition
        self.assertIn("port != g_mirrored_port.load(std::memory_order_relaxed)", fn)
        self.assertNotIn("wr32(", src)
        # both offline pad hooks mirror port 2 through it; the direct fight's menu inject does not
        df = text("src", "directfight", "df_hooks.cpp").replace("\r\n", "\n")
        m = re.search(r"void h_cellPadGetData\(ppu_context\* ctx\)\n\{(.*?)\n\}", df, re.S)
        self.assertEqual(m.group(1).count("t5_always_left_pad_fix(port, ea)"), 2)
        self.assertLess(m.group(1).index("g_inject_on"), m.group(1).index("t5_always_left_pad_fix"))


class Setting(unittest.TestCase):
    def path(self, saved=None):
        import json
        d = tempfile.mkdtemp(prefix="t5dr-al")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "launcher.json")
        if saved is not None:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(saved, f)
        return p

    def test_as_dealt_by_default_and_choices_give_session_env(self):
        s = core.Settings(self.path())
        self.assertEqual(s["screen_side"], "dealt")
        self.assertEqual(s.env_overrides()["T5_SCREEN_SIDE"], "dealt")
        for side in ("dealt", "left", "right"):
            s["screen_side"] = side
            self.assertEqual(s.env_overrides()["T5_SCREEN_SIDE"], side)

    def test_saved_and_loaded(self):
        p = self.path()
        s = core.Settings(p)
        s["screen_side"] = "right"
        s.save()
        self.assertEqual(core.Settings(p)["screen_side"], "right")
        self.assertEqual(core.Settings(p).env_overrides()["T5_SCREEN_SIDE"], "right")

    def test_old_checkbox_migrates_but_new_choice_wins(self):
        for legacy, expected in ((False, "dealt"), (True, "left")):
            s = core.Settings(self.path({"always_left": legacy}))
            self.assertEqual(s["screen_side"], expected)
        s = core.Settings(self.path({"always_left": True, "screen_side": "right"}))
        self.assertEqual(s["screen_side"], "right")

    def test_invalid_choice_fails_closed(self):
        for invalid in ("unknown", "", None, True, ["left"], {"side": "right"}):
            s = core.Settings(self.path({"always_left": True, "screen_side": invalid}))
            self.assertEqual(s["screen_side"], "dealt")
            self.assertEqual(s.env_overrides()["T5_SCREEN_SIDE"], "dealt")
            self.assertFalse(s["always_left"])

    def test_save_synchronizes_legacy_checkbox(self):
        import json
        s = core.Settings(self.path())
        for side in ("left", "right", "dealt"):
            s["screen_side"] = side
            s.save()
            with open(s.path, encoding="utf-8") as f:
                saved = json.load(f)
            self.assertEqual(saved["screen_side"], side)
            self.assertEqual(saved["always_left"], side == "left")

    def test_problem_report(self):
        self.assertIn("always_left", report.SETTING_KEYS)
        lines = report.settings_lines({"always_left": True})
        self.assertIn("Always see me on the left (casual matches): yes", lines)

    def test_launcher_has_three_screen_side_choices(self):
        ui = text("launcher", "t5dr_launcher.pyw")
        self.assertIn("screen_side_var", ui)
        self.assertIn('self.settings["screen_side"]', ui)
        labels = text("launcher", "core.py") + ui
        for choice in ("As dealt", "Always left", "Always right"):
            self.assertIn(f'"{choice}"', labels)


LOBBY = os.path.join(ROOT, "lobby")
if LOBBY not in sys.path:
    sys.path.insert(0, LOBBY)


class CasualOnly(unittest.TestCase):
    """1.1.9: the owner's rule -- ranked keeps the server's sides by coin and the game's own picture; casual matches
    get the choice."""

    def test_match_kind(self):
        from t5lobby.handover import match_casual
        self.assertTrue(match_casual({"ranked": False, "casual": {"swap": True}}))          # challenge, invite, room
        self.assertFalse(match_casual({"ranked": False}))                                   # the Quick queue
        self.assertFalse(match_casual({"ranked": True}))
        self.assertFalse(match_casual({"ranked": True, "casual": {"swap": True}}))          # (never, whatever it says)
        self.assertFalse(match_casual({"casual": {"swap": True}, "set": {"tournament": "t1"}}))
        self.assertFalse(match_casual(None))

    def test_ticket_env(self):
        from t5lobby.handover import MatchTicket
        kw = dict(match_id="m", role="join", slot=1, local_port=1, peer=("127.0.0.1", 2), path="lan", rtt_ms=1.0,
                  jitter_ms=0.0, delay=2)
        self.assertEqual(MatchTicket(**kw).game_env()["T5_NET_CASUAL"], "0")
        self.assertEqual(MatchTicket(casual=True, **kw).game_env()["T5_NET_CASUAL"], "1")

    def test_client_ticket_from_match_start(self):
        src = text("lobby", "t5lobby", "client.py")
        self.assertIn("casual=match_casual(msg)", src)

    def test_every_match_gets_the_setting(self):
        from t5lobby.handover import MatchTicket
        from t5lobby.match_driver import MatchDriver
        d = tempfile.mkdtemp(prefix="t5dr-al")
        self.addCleanup(shutil.rmtree, d, True)
        on = [True]
        drv = MatchDriver(client=None, launch=lambda env: None, workdir=d, mode="process", always_left=lambda: on[0])
        tk = MatchTicket(match_id="m", role="join", slot=1, local_port=1, peer=("127.0.0.1", 2), path="lan",
                         rtt_ms=1.0, jitter_ms=0.0, delay=2, casual=True)
        env = drv.match_env({}, tk)
        self.assertEqual((env["T5_ALWAYS_LEFT"], env["T5_NET_CASUAL"]), ("1", "1"))
        on[0] = False                       # changed in the launcher: the next match has it
        self.assertEqual(drv.match_env({}, tk)["T5_ALWAYS_LEFT"], "0")
        plain = MatchDriver(client=None, launch=lambda env: None, workdir=d, mode="process")
        self.assertNotIn("T5_ALWAYS_LEFT", plain.match_env({}, tk))      # (no launcher setting: the process's)

    def test_game_reads_the_session_values(self):
        src = text("src", "netplay", "always_left.cpp")
        self.assertIn('t5_env("T5_ALWAYS_LEFT")', src)
        self.assertIn('t5_env("T5_NET_CASUAL")', src)
        hdr = text("src", "netplay", "always_left.h")
        self.assertIn("f.casual", hdr)
        self.assertIn("f.side == Side::Right ? 0 : 1", hdr)
        self.assertIn('t5_env("T5_SCREEN_SIDE")', src)

    def test_every_match_gets_three_way_choice_and_clear(self):
        from t5lobby.handover import MatchTicket
        from t5lobby.match_driver import MatchDriver
        d = tempfile.mkdtemp(prefix="t5dr-side")
        self.addCleanup(shutil.rmtree, d, True)
        choice = ["right"]
        drv = MatchDriver(client=None, launch=lambda env: None, workdir=d, mode="process",
                          screen_side=lambda: choice[0])
        ticket = MatchTicket(match_id="m", role="host", slot=0, local_port=1, peer=("127.0.0.1", 2),
                             path="lan", rtt_ms=0.0, jitter_ms=0.0, delay=2, casual=True)
        for side in ("right", "left", "dealt", "unknown"):
            choice[0] = side
            env = drv.match_env({}, ticket)
            self.assertEqual(env["T5_SCREEN_SIDE"], side if side != "unknown" else "dealt")
            self.assertEqual(env["T5_ALWAYS_LEFT"], "1" if side == "left" else "0")


if __name__ == "__main__":
    unittest.main()
