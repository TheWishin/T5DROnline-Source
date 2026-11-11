"""ps3recomp patch 0128 (docs/RENDER_PERF.md "1.2.4: the fifth hang, and patch 0128"): a second fence signalled
after every Present so a GPU hang between two command lists says whether it stopped in the Present's work (the
hybrid copy) or at our list's start. Logging only. No game needed: checked in the patch's text."""
import os
import unittest

from helpers import ROOT

PATCH = os.path.join(ROOT, "patches", "ps3recomp", "0128-igpu-hang-diag.patch")


def added():
    with open(PATCH, encoding="utf-8") as f:
        return "\n".join(ln[1:] for ln in f.read().splitlines() if ln.startswith("+") and not ln.startswith("+++"))


def removed():
    with open(PATCH, encoding="utf-8") as f:
        return [ln for ln in f.read().splitlines() if ln.startswith("-") and not ln.startswith("---")]


class Patch(unittest.TestCase):
    def test_one_file_nothing_removed(self):
        with open(PATCH, encoding="utf-8") as f:
            files = [ln for ln in f.read().splitlines() if ln.startswith("diff --git")]
        self.assertEqual(files, ["diff --git a/libs/video/rsx_live_draw.c b/libs/video/rsx_live_draw.c"])
        self.assertEqual(removed(), [])   # only additions: no existing call changes

    def test_signal_after_each_present(self):
        a = added()
        # both Present call sites (frame and movie) queue the present fence after a successful Present
        self.assertEqual(a.count("if (SUCCEEDED(present_hr)) ld_gs_present_signal();"), 2)
        self.assertIn("g.queue->lpVtbl->Signal(g.queue, g_ld_gs.pfence, n)", a)
        self.assertIn("g_ld_gs.pf_after_list[n & 7u] = g.fence_value;", a)

    def test_loss_report_keeps_the_last_real_value(self):
        a = added()
        # a removed device reads UINT64_MAX: the report falls back to the value read while the device lived
        self.assertIn("const u64 pd = pnow != UINT64_MAX ? pnow : g_ld_gs.pf_seen;", a)
        self.assertIn("if (pd != UINT64_MAX && pd > g_ld_gs.pf_seen)", a)
        for verdict in ("stopped in a Present's work (the list before it finished)",
                        "every queued Present's work finished: stopped in or before a list",
                        "stopped in or before the list before that Present"):
            self.assertIn(verdict, a)


if __name__ == "__main__":
    unittest.main()
