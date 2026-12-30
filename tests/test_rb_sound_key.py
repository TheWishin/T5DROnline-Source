"""Sounds across a rollback (src/rollback/rb_sound.cpp, rb_sound_key.h; docs/ROLLBACK.md section 37).

* A start of a re-simulated frame counts as one that plays already only when every argument is the same, the id too:
  a cry of pain is not the attack shout on the same fighter's channel. The header is compiled and asked; the rule of
  1.2.7, which left the id of a sound on a channel out, must fail the same questions.
* The game's play call runs in re-simulated frames as well (its repeat guard and the record of the K.O. replay are
  match state); only the library's start behind it is held back.
"""
import os
import subprocess
import unittest

from helpers import ROOT, NativeTemporaryDirectory
from test_always_left import build, compiler

HEADER = os.path.join(ROOT, "src", "rollback", "rb_sound_key.h")
SOURCE = os.path.join(ROOT, "src", "rollback", "rb_sound.cpp")

PROGRAM = r"""
#include <stdio.h>
#include "rb_sound_key.h"
using rb::SoundKey;
static int bad = 0;
static void ask(const char* what, const SoundKey& a, const SoundKey& b, bool want)
{
    if (rb::same_sound(a, b) != want || rb::same_sound(b, a) != want) { printf("WRONG %s\n", what); bad++; }
}
int main()
{
    const SoundKey voice{ 5, 1, 12, 1, false }, effect{ 2, -1, 40, 1, true };
    ask("same voice", voice, voice, true);
    ask("same effect", effect, effect, true);
    ask("voice id", voice, { 5, 1, 13, 1, false }, false);
    ask("effect id", effect, { 2, -1, 41, 1, true }, false);
    ask("group", voice, { 6, 1, 12, 1, false }, false);
    ask("channel", voice, { 5, 2, 12, 1, false }, false);
    ask("flags", voice, { 5, 1, 12, 0, false }, false);
    ask("position", effect, { 2, -1, 40, 1, false }, false);
    printf(bad ? "FAIL %d\n" : "PASS\n", bad);
    return bad != 0;
}
"""


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def body(src, head):
    i = src.index(head)
    return src[i:src.index("\n}\n", i)]


class Rule(unittest.TestCase):
    def run_with(self, header):
        vcvars, clang = compiler()
        with NativeTemporaryDirectory() as d:
            for name, s in (("rb_sound_key.h", header), ("key_test.cpp", PROGRAM)):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(s)
            exe = os.path.join(d, "key_test.exe")
            build(vcvars, clang, os.path.join(d, "key_test.cpp"), exe, "/std:c++17 /EHsc")
            return subprocess.run([exe], capture_output=True, text=True, timeout=60)

    def test_only_the_same_sound_matches(self):
        r = self.run_with(text(HEADER))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))

    def test_the_rule_without_the_id_fails(self):
        h = text(HEADER)
        old = h.replace("a.id == b.id", "(a.ch >= 0 || a.id == b.id)")
        self.assertNotEqual(old, h)
        r = self.run_with(old)
        self.assertEqual(r.returncode, 1)
        self.assertIn("WRONG voice id", r.stdout)
        self.assertNotIn("WRONG effect id", r.stdout)


class Wiring(unittest.TestCase):
    def test_the_play_call_always_runs(self):
        play = body(text(SOURCE), "void h_play(ppu_context* ctx)")
        self.assertNotIn("same_sound", play)
        # the one way out without the game's call is the switch that leaves the voices out
        self.assertEqual([ln for ln in play.splitlines() if "return;" in ln and "o_play(ctx)" not in ln and "g_novoice" not in ln], [])
        self.assertRegex(play, r"else o_play\(ctx\);")

    def test_the_library_start_is_what_is_matched(self):
        s = text(SOURCE)
        start = body(s, "void h_start(ppu_context* ctx)")
        self.assertRegex(start, r"!K\.e\[i\]\.used && same_sound\(K\.e\[i\]\.key, k\)")
        self.assertRegex(start, r"if \(out\) wr32\(out, hit->out_val\);\n\s*ctx->gpr\[3\] = hit->ret;")
        self.assertRegex(s, r"detour\(kLibStart, h_start, &o_start\)")


if __name__ == "__main__":
    unittest.main()
