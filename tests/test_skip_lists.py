"""1.2.8: the skip lists of re-simulated frames (docs/ROLLBACK.md section 36).

Three rules, checked on the source:

* Safety: a function that can advance one of the game's random number generators is never skipped, nor one that moves
  an animation on while it draws. The known ones (the stage's effect emitter 0x000A25A8, the two vtable entries that
  call it, the effect animation 0x001EC6FC) are in kNeverCut, in none of the built-in lists, and a list from the
  environment that names one is refused unless T5_RB_CUT_UNSAFE=1. The health bars' 0x001357A0 is in no list either.
* Honest installs: a list that does not go in whole says FAULT with what is missing; "N built-in targets" is only
  printed when all of them were taken; the loop's start prints one verdict line (skips_check) after the last install,
  in the netplay loop and in the test mode.
* The private random streams are part of what a rollback puts back: saved at every boundary next to the reader's
  token, restored with the state.

The order-of-initialisation rule itself is tests/test_addr_const.py.
"""
import os
import re
import unittest

from helpers import ROOT

RB = os.path.join(ROOT, "src", "rollback")


def read(name):
    with open(os.path.join(RB, name), encoding="utf-8", errors="replace") as f:
        return f.read()


def strip_comments(code):
    return re.sub(r"/\*.*?\*/", "", code, flags=re.S)


def addr_list(code, name):
    m = re.search(r"const t5game::Addr " + re.escape(name) + r"\[\] = \{(.*?)\};", code, re.S)
    assert m, name
    return [int(x, 16) for x in re.findall(r"T5K\((0x[0-9A-Fa-f]+)u?\)", strip_comments(m.group(1)))]


class Safety(unittest.TestCase):
    def setUp(self):
        self.code = read("rb_icall.cpp")
        self.never = addr_list(self.code, "kNeverCut")

    def test_the_emitter_its_two_entries_and_the_animation_are_never_skipped(self):
        self.assertEqual(sorted(self.never), [0x0009DC04, 0x000A25A8, 0x001EC6FC, 0x00264220])

    def test_no_built_in_list_names_a_function_that_must_run(self):
        for name, count in (("kDrawCut", 17), ("kDrawCut2", 18), ("kDetourCut", 5)):
            lst = addr_list(self.code, name)
            self.assertEqual(len(lst), count, f"{name}: a changed list needs the audit again (T5_RB_CUT_AUDIT=1, "
                                              f"docs/ROLLBACK.md section 36) and this count")
            self.assertEqual(len(set(lst)), len(lst), f"{name}: an address twice")
            self.assertFalse(0 in lst, f"{name}: a zero")
            self.assertFalse(set(lst) & (set(self.never) | {0x001357A0}), f"{name} names a function that draws random numbers or moves an animation on")

    def test_a_list_from_the_environment_cannot_name_one_either(self):
        code = strip_comments(self.code)
        # both installs ask never_cut() for every address before they take it, and say what they refused
        self.assertRegex(code, r"if \(list\[i\] && never_cut\(list\[i\]\)\) \{[^}]*refused\+\+[^}]*note\(")
        self.assertRegex(code, r"if \(a && never_cut\(a\)\) \{[^}]*refused\+\+;[^}]*note\(")
        self.assertRegex(code, r"bool never_cut\(uint32_t a\)\s*\{\s*if \(cut_unsafe_ok\(\)\) return false;")
        self.assertIn('getenv("T5_RB_CUT_UNSAFE")', code)

    def test_the_sound_hooks_are_not_in_a_draw_list(self):
        sound = read("rb_sound.cpp")
        targets = {int(x, 16) for x in re.findall(r"T5K\((0x[0-9A-Fa-f]+)u?\)", strip_comments(sound))}
        self.assertTrue({0xAC594, 0x32819C} <= targets)
        self.assertFalse(targets & set(self.never))


class HonestInstalls(unittest.TestCase):
    def test_a_list_that_is_not_whole_is_a_fault(self):
        code = strip_comments(read("rb_icall.cpp"))
        # the vtable lists: the success line only when everything was taken
        m = re.search(r'if \(ls\.have == ls\.want\) note\("%s: %u %s targets", name, ls\.have, from\);\s*'
                      r'else note\("%s: FAULT -- %u of %u %s targets taken', code)
        self.assertTrue(m, "icall_install: the count is printed as a success only when the list went in whole")
        self.assertEqual(len(re.findall(r'note\("%s: %u %s targets"', code)), 1)
        # zeros are counted, not dropped in silence
        self.assertIn("if (!list[i]) ls.zero++;", code)
        # the direct-call list
        self.assertRegex(code, r'else if \(bad\.empty\(\)\) note\("direct-call cut in re-simulated frames: %d function\(s\)%s"')
        self.assertIn('direct-call cut in re-simulated frames: FAULT -- %d of %u function(s)%s; NOT installed', code)

    def test_one_verdict_line_at_the_loop_start(self):
        code = strip_comments(read("rb_icall.cpp"))
        self.assertIn('note("skips: all in -- draw cut %s, draw-thread cut %s, direct-call cut %s, sound hooks, sound heap, random generators"', code)
        self.assertIn('note("SKIPS NOT COMPLETE: %s', code)
        # a target that is no lifted function of this program is taken out and named
        self.assertIn("host_of_guest(a)", code)
        for part in ("sound_hooks_ok(&what)", "sndheap_ok(&what)", "rand_ok(&what)"):
            self.assertIn(part, code)
        for name in ("rb_net.cpp", "rb_test.cpp"):
            c = strip_comments(read(name))
            self.assertRegex(c, r"dcut_install\(\);\s*skips_check\(\);", f"{name}: the verdict follows the last install")

    def test_the_other_installs_report_too(self):
        self.assertRegex(strip_comments(read("rb_sound.cpp")), r"bool sound_hooks_ok\(const char\*\* what\)")
        self.assertRegex(strip_comments(read("rb_sndheap.cpp")), r"bool sndheap_ok\(const char\*\* what\)")
        self.assertRegex(strip_comments(read("rb_rand.cpp")), r"bool rand_ok\(const char\*\* what\)")


class PrivateStreams(unittest.TestCase):
    def test_saved_at_every_boundary_and_put_back_by_a_rollback(self):
        net = strip_comments(read("rb_net.cpp"))
        self.assertRegex(net, r"reader_sem_save\(f\);\s*rand_streams_save\(f\);")
        self.assertRegex(net, r"reader_sem_restore\(first_wrong\);\s*rand_streams_restore\(first_wrong\);")
        rnd = strip_comments(read("rb_rand.cpp"))
        self.assertIn("void rand_streams_save(uint32_t f)", rnd)
        self.assertIn("void rand_streams_restore(uint32_t f)", rnd)
        # a copy older than the history is said, never taken for the boundary's
        self.assertIn("if (s.tag != f + 1)", rnd)
        m = re.search(r"constexpr uint32_t kStreamHist = (\d+);", rnd)
        self.assertTrue(m and int(m.group(1)) >= 16, "the history covers the rollback window (8 frames) twice over")


if __name__ == "__main__":
    unittest.main()
