"""The zip-trim checks of tools/smoke_release.py on name sets and synthetic tool sources: every build input the
trim keeps is there (missing_build_inputs), nothing the trim removes is there (package_release.trim_leftovers),
and the kept ps3recomp tools import only what ships (read_tools + package_release.tools_import_gaps). The lists
and rules are package_release's (tests/test_zip_trim.py covers them); no release folder or zip is needed."""
import contextlib
import io
import os
import tempfile
import unittest

from helpers import load_tool, put

smoke = load_tool("smoke_release")
package = load_tool("package_release")

INC = "toolchain/llvm/lib/clang/23/include/"
TOOLS = "deps/ps3recomp/tools/"

# A complete trimmed folder: every build input, plus neighbours that stay.
COMPLETE = sorted({TOOLS + n for n in package.PS3_TOOLS_KEEP} | set(package.PS3_TESTS_KEEP) | {
    smoke.SPU_DISPATCH, "deps/ps3recomp/.t5dr-vendored.json", "deps/ps3recomp/runtime/spu/spu_helpers.h",
    "python/python.exe", "python/tcl/tk8.6/tk.tcl", "python/tcl/tk8.6/msgs/de.msg",
    INC + "avx2intrin.h", INC + "module.modulemap", INC + "profile/InstrProfData.inc",
    "tools/build_game.py", "tools/unself.py", "tools/make_keys.py", "runtime/t5dr.exe",
} | {INC + h for h in smoke.CLANG_HEADERS})

# One file per rule that the trim removes.
LEFTOVER = {
    "ps3-jobmods": TOOLS + "extract_jobmods.py",
    "ps3-tests": "deps/ps3recomp/libs/audio/tests/test_mixer.c",
    "ps3-tools": TOOLS + "unfself.py",
    "tk-demos": "python/tcl/tk8.6/demos/widget",
    "clang-foreign": INC + "arm_neon.h",
}

# Kept tools as small sources: they import the standard library, Crypto and each other.
KEPT_SOURCES = {n: "" for n in package.PS3_TOOLS_KEEP}
KEPT_SOURCES.update({
    "ppu_lifter.py": "import os, sys\nimport ppu_disasm\n\ndef f():\n    from elf_parser import load\n",
    "spu_lifter.py": "import struct\nfrom spu_disasm import decode\n\ndef g():\n    import find_spu_functions\n",
    "pkg_extract.py": "import hashlib\nfrom Crypto.Cipher import AES\n",
    "nid_database.py": "import json, os\n",
})


def quiet():
    return contextlib.redirect_stdout(io.StringIO())


class BuildInputs(unittest.TestCase):
    def test_a_complete_set_passes(self):
        self.assertEqual(smoke.missing_build_inputs(COMPLETE), [])

    def test_backslashes_are_the_same_names(self):
        self.assertEqual(smoke.missing_build_inputs([n.replace("/", "\\") for n in COMPLETE]), [])

    def test_one_tool_missing(self):
        for tool in ("ppu_lifter.py", "spu_disasm.py", "nid_from_protos.json"):
            with self.subTest(tool=tool):
                names = [n for n in COMPLETE if n != TOOLS + tool]
                self.assertEqual(smoke.missing_build_inputs(names), [TOOLS + tool])

    def test_one_test_file_missing(self):
        for kept in sorted(package.PS3_TESTS_KEEP):
            with self.subTest(path=kept):
                self.assertEqual(smoke.missing_build_inputs([n for n in COMPLETE if n != kept]), [kept])

    def test_spu_dispatcher_missing(self):
        names = [n for n in COMPLETE if n != smoke.SPU_DISPATCH]
        self.assertEqual(smoke.missing_build_inputs(names), [smoke.SPU_DISPATCH])

    def test_one_header_missing(self):
        for h in smoke.CLANG_HEADERS:
            with self.subTest(header=h):
                self.assertEqual(smoke.missing_build_inputs([n for n in COMPLETE if n != INC + h]), [INC + h])

    def test_the_header_list_is_the_designed_one(self):
        self.assertEqual(set(smoke.CLANG_HEADERS), {
            "immintrin.h", "emmintrin.h", "smmintrin.h", "intrin.h", "stdint.h", "stddef.h", "stdarg.h",
            "stdbool.h", "stdatomic.h"})
        for h in smoke.CLANG_HEADERS:
            self.assertIsNone(package.trim_reason(INC + h), h)

    def test_any_clang_version_folder(self):
        names = [n.replace("/clang/23/", "/clang/24/") for n in COMPLETE]
        self.assertEqual(smoke.missing_build_inputs(names), [])

    def test_no_clang_include_folder(self):
        names = [n for n in COMPLETE if not n.startswith(INC)]
        self.assertEqual(smoke.missing_build_inputs(names),
                         [f"{smoke.CLANG_INCLUDE}/{h}" for h in smoke.CLANG_HEADERS])

    def test_two_clang_include_folders(self):
        names = COMPLETE + [INC.replace("/23/", "/22/") + "stdint.h"]
        gone = smoke.missing_build_inputs(names)
        self.assertEqual(len(gone), 1 + len(smoke.CLANG_HEADERS), gone)
        self.assertIn("one folder expected, found 2", gone[0])

    def test_lists_come_from_package_release(self):
        self.assertIs(smoke.PS3_TOOLS_KEEP, smoke.trim_leftovers.__globals__["PS3_TOOLS_KEEP"])
        self.assertEqual(smoke.PS3_TOOLS_KEEP, package.PS3_TOOLS_KEEP)
        self.assertEqual(smoke.PS3_TESTS_KEEP, package.PS3_TESTS_KEEP)


class NothingTheTrimRemoves(unittest.TestCase):
    def test_a_complete_set_has_no_leftover(self):
        self.assertEqual(smoke.trim_leftovers(COMPLETE), [])

    def test_one_leftover_per_rule(self):
        self.assertEqual(set(LEFTOVER), set(package.TRIM_RULES) | set(package.TRIM_ALWAYS))
        for rule, path in LEFTOVER.items():
            with self.subTest(rule=rule):
                self.assertEqual(smoke.trim_leftovers(COMPLETE + [path]), [(path, rule)])

    def test_a_rule_taken_out_is_no_leftover_but_jobmods_always_is(self):
        for rule in package.TRIM_RULES:
            rest = tuple(r for r in package.TRIM_RULES if r != rule)
            with self.subTest(rule=rule):
                self.assertEqual(smoke.trim_leftovers(COMPLETE + [LEFTOVER[rule]], rest), [])
                for jm in sorted(package.PS3_JOBMODS):
                    self.assertEqual(smoke.trim_leftovers(COMPLETE + [jm], rest), [(jm, "ps3-jobmods")])
        for jm in sorted(package.PS3_JOBMODS):
            self.assertEqual(smoke.trim_leftovers([jm], ()), [(jm, "ps3-jobmods")])


class ToolImports(unittest.TestCase):
    def gaps(self, files):
        return smoke.tools_import_gaps(files, check=smoke.PS3_TOOLS_KEEP)

    def test_kept_tools_that_import_each_other_pass(self):
        self.assertEqual(self.gaps(dict(KEPT_SOURCES)), [])

    def test_a_kept_tool_that_imports_a_missing_neighbour(self):
        files = dict(KEPT_SOURCES)
        files["ppu_lifter.py"] += "\ndef h():\n    import title_hacks\n"
        self.assertEqual(self.gaps(files), [("ppu_lifter.py", "title_hacks")])
        files["title_hacks.py"] = "import os\n"     # the neighbour ships: no gap
        self.assertEqual(self.gaps(files), [])

    def test_a_kept_neighbour_that_was_trimmed(self):
        files = dict(KEPT_SOURCES)
        del files["ppu_disasm.py"]
        self.assertEqual(self.gaps(files), [("ppu_lifter.py", "ppu_disasm")])

    def test_tools_outside_the_keep_list_are_not_checked(self):
        files = dict(KEPT_SOURCES, **{"title_hacks.py": "import numpy\n"})
        self.assertEqual(self.gaps(files), [])

    def test_read_tools(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(smoke.read_tools(root), {})
            folder = os.path.join(root, "deps", "ps3recomp", "tools")
            os.makedirs(os.path.join(folder, "sub"))
            put(os.path.join(folder, "a.py"), "import b\n")
            put(os.path.join(folder, "b.py"), "import os\n")
            put(os.path.join(folder, "t.json"), "{}")
            self.assertEqual(smoke.read_tools(root), {"a.py": "import b\n", "b.py": "import os\n", "t.json": ""})


class LayoutChecks(unittest.TestCase):
    """trim_layout_checks on a synthetic unpacked folder: what it prints and records."""

    def run_checks(self, names, sources=None):
        with tempfile.TemporaryDirectory() as root:
            for n in names:
                path = os.path.join(root, *n.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                put(path, (sources or {}).get(os.path.basename(n), "") if n.startswith(TOOLS) else "x")
            smoke.results.clear()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                smoke.trim_layout_checks(root)
            got = dict(smoke.results)
            smoke.results.clear()
            return got, out.getvalue()

    def test_a_complete_folder_passes(self):
        got, out = self.run_checks(COMPLETE, KEPT_SOURCES)
        self.assertEqual(got, {"layout: build inputs": True, "layout: nothing the trim removes": True,
                               "layout: build tools import only what ships": True}, out)

    def test_each_check_fails_on_its_own(self):
        got, out = self.run_checks([n for n in COMPLETE if n != INC + "stdatomic.h"], KEPT_SOURCES)
        self.assertFalse(got["layout: build inputs"])
        self.assertTrue(got["layout: nothing the trim removes"])
        self.assertIn(INC + "stdatomic.h", out)
        got, out = self.run_checks(COMPLETE + list(LEFTOVER.values()), KEPT_SOURCES)
        self.assertTrue(got["layout: build inputs"])
        self.assertFalse(got["layout: nothing the trim removes"])
        self.assertIn("unfself.py (ps3-tools)", out)
        bad = dict(KEPT_SOURCES, **{"spu_lifter.py": "import spu_jobhelpers\n"})
        got, out = self.run_checks(COMPLETE, bad)
        self.assertFalse(got["layout: build tools import only what ships"])
        self.assertIn("spu_lifter.py: spu_jobhelpers", out)

    def test_a_kept_tool_that_does_not_parse_fails(self):
        got, out = self.run_checks(COMPLETE, dict(KEPT_SOURCES, **{"ppu_loader.py": "def (:\n"}))
        self.assertFalse(got["layout: build tools import only what ships"])
        self.assertIn("does not parse", out)

    def test_a_detail_names_at_most_ten_paths(self):
        extra = [f"deps/ps3recomp/libs/audio/tests/t{i:02d}.c" for i in range(25)]
        got, out = self.run_checks(COMPLETE + extra, KEPT_SOURCES)
        self.assertFalse(got["layout: nothing the trim removes"])
        line = [ln for ln in out.splitlines() if "nothing the trim removes" in ln][0]
        self.assertEqual(line.count("(ps3-tests)"), 10, line)
        self.assertIn("and 15 more", line)
        got, out = self.run_checks([], KEPT_SOURCES)
        line = [ln for ln in out.splitlines() if "layout: build inputs" in ln][0]
        self.assertFalse(got["layout: build inputs"])
        gone = smoke.missing_build_inputs([])
        self.assertEqual(len(gone), len(package.PS3_TOOLS_KEEP) + len(package.PS3_TESTS_KEEP) + 1
                         + len(smoke.CLANG_HEADERS))
        self.assertEqual(line.count("deps/ps3recomp/") + line.count("toolchain/"), 10, line)
        self.assertIn(f"and {len(gone) - 10} more", line)

    def test_few(self):
        self.assertEqual(smoke.few([]), "")
        self.assertEqual(smoke.few(["a", "b"]), "a, b")
        self.assertEqual(smoke.few([str(i) for i in range(12)]), "0, 1, 2, 3, 4, 5, 6, 7, 8, 9 ... and 2 more")


class RequiredUnchanged(unittest.TestCase):
    def test_required_still_holds_the_lifter_and_the_stamp(self):
        self.assertIn("deps/ps3recomp/tools/ppu_lifter.py", smoke.REQUIRED)
        self.assertIn("deps/ps3recomp/.t5dr-vendored.json", smoke.REQUIRED)
        for p in smoke.REQUIRED:
            self.assertIsNone(package.trim_reason(p), p)


if __name__ == "__main__":
    unittest.main()
