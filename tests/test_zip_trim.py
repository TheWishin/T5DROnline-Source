"""The zip trim of tools/package_release.py: which staged files leave the player zip (trim_reason and its
rules), the trim step on a staged folder, the packaging-time check, and the import helpers that keep the
list of kept ps3recomp tools complete (docs/RELEASE.md).

Group 3 (the import closure) needs a patched ps3recomp tree: PS3RECOMP_DIR, else deps/ps3recomp of this
checkout; it is skipped with a message when there is none.
"""
import contextlib
import io
import os
import re
import tempfile
import unittest

from helpers import ROOT, load_tool, put

package = load_tool("package_release")

INC = "toolchain/llvm/lib/clang/23/include/"
TOOLS = "deps/ps3recomp/tools/"

LEAVES = {
    "ps3-jobmods": [
        TOOLS + "extract_jobmods.py",
        TOOLS + "lift_jobmods.py",
    ],
    "ps3-tests": [
        "deps/ps3recomp/libs/audio/tests/test_mixer.c",
        "deps/ps3recomp/libs/video/tests/CMakeLists.txt",
        "deps/ps3recomp/runtime/ppu/tests/test_loader.cpp",
        "deps/ps3recomp/runtime/spu/tests/data/case1.bin",
        "deps/ps3recomp/runtime/platform/tests/fp_env_test.c",
        "deps/ps3recomp/runtime/prx/tests/prx_test.c",
        "deps/ps3recomp/libs/network/tests/net_test.c",
    ],
    "ps3-tools": [
        TOOLS + "unfself.py",
        TOOLS + "title_hacks.py",
        TOOLS + "prepare_yakuza_macos.py",
        TOOLS + "test_ppu_lifter.py",
        TOOLS + "ghidra_export.py",
        TOOLS + "some_table.json",
    ],
    "tk-demos": [
        "python/tcl/tk8.6/demos/widget",
        "python/tcl/tk8.6/demos/hello",
        "python/tcl/tk8.6/demos/images/earth.gif",
        "python/tcl/tk8.6/demos/README",
        "python/tcl/tk8.6/demos/ttkbut.tcl",
    ],
    "clang-foreign": [
        INC + "arm_neon.h",
        INC + "altivec.h",
        INC + "riscv_vector.h",
        INC + "wasm_simd128.h",
        INC + "opencl-c.h",
        INC + "omp.h",
        INC + "hlsl.h",
        INC + "__clang_cuda_math.h",
        INC + "cuda_wrappers/new",
        INC + "openmp_wrappers/cmath",
        INC + "sanitizer/asan_interface.h",
        INC + "ppc_wrappers/emmintrin.h",
    ],
}

STAYS = sorted({TOOLS + n for n in package.PS3_TOOLS_KEEP} | package.PS3_TESTS_KEEP | {
    "python/tcl/tk8.6/msgs/de.msg", "python/tcl/tk8.6/ttk/ttk.tcl", "python/tcl/tk8.6/tk.tcl",
    INC + "immintrin.h", INC + "intrin.h", INC + "avx2intrin.h", INC + "ammintrin.h", INC + "emmintrin.h",
    INC + "module.modulemap", INC + "profile/InstrProfData.inc", INC + "stdint.h",
    "deps/ps3recomp/.t5dr-vendored.json", "deps/ps3recomp/runtime/spu/spu_helpers.h",
    "deps/ps3recomp/runtime/spu/spu_dispatch_mt.c", "deps/ps3recomp/libs/filesystem/edat.c",
    "deps/ps3recomp/CMakeLists.txt", "deps/ps3recomp/LICENSE",
    "tools/unself.py", "tools/make_keys.py", "tools/build_game.py", "tools/gamedll/t5dr_lifted.proftext",
    "patches/ps3recomp/x.patch", "src/netplay/t5_hooks.cpp", "CMakeLists.txt", "runtime/t5dr.exe",
    "runtime/sse2/t5dr.exe", "tests/test_something.py", "python/Lib/unittest/__init__.py",
})


def quiet():
    return contextlib.redirect_stdout(io.StringIO())


# --------------------------------------------------------------------------- 1. keep / drop tables

class Rules(unittest.TestCase):
    def test_each_rule_takes_its_files(self):
        for rule, paths in LEAVES.items():
            for p in paths:
                with self.subTest(path=p):
                    self.assertEqual(package.trim_reason(p), rule)

    def test_the_neighbours_stay(self):
        for p in STAYS:
            with self.subTest(path=p):
                self.assertIsNone(package.trim_reason(p))

    def test_backslashes_are_the_same_path(self):
        self.assertEqual(package.trim_reason(TOOLS.replace("/", "\\") + "unfself.py"), "ps3-tools")

    def test_keep_lists_have_the_designed_size(self):
        self.assertEqual(len(package.PS3_TOOLS_KEEP), 15)
        self.assertEqual(len(package.PS3_TESTS_KEEP), 2)
        self.assertEqual(len(package.PS3_JOBMODS), 2)
        self.assertEqual(package.TRIM_ALWAYS, ("ps3-jobmods",))
        self.assertNotIn("ps3-jobmods", package.TRIM_RULES)
        self.assertFalse(package.PS3_JOBMODS & {TOOLS + n for n in package.PS3_TOOLS_KEEP})

    def test_trim_leftovers(self):
        names = STAYS + [p for ps in LEAVES.values() for p in ps]
        left = dict(package.trim_leftovers(names))
        self.assertEqual(set(left), {p for ps in LEAVES.values() for p in ps})
        self.assertEqual(package.trim_leftovers(STAYS), [])


# --------------------------------------------------------------------------- 2. what CMakeLists.txt names

class CMakeNamedFiles(unittest.TestCase):
    def test_no_file_cmake_names_has_a_trim_reason(self):
        with open(os.path.join(ROOT, "CMakeLists.txt"), encoding="utf-8") as f:
            text = f.read()
        named = {m for m in re.findall(r"\$\{PS3RECOMP_DIR\}/([^\"\s;)]+)", text) if "*" not in m}
        files = {m for m in named if "." in os.path.basename(m)}
        for must in ("runtime/ppu/tests/boot_main.cpp", "tools/gen_hle_nids.py", "tools/nid_database.py"):
            self.assertIn(must, files)
        for rel in sorted(files):
            with self.subTest(path=rel):
                self.assertIsNone(package.trim_reason("deps/ps3recomp/" + rel))


# --------------------------------------------------------------------------- 3. the import closure, real tree

def ps3recomp_tree():
    for cand in (os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")):
        if cand and os.path.isfile(os.path.join(cand, "tools", "spu_regpromo.py")):
            return cand
    return None


def read_tools(folder):
    files = {}
    for f in os.listdir(folder):
        if os.path.isfile(os.path.join(folder, f)) and f.endswith((".py", ".json")):
            with open(os.path.join(folder, f), encoding="utf-8", errors="replace") as fh:
                files[f] = fh.read() if f.endswith(".py") else ""
    return files


def build_seeds(files):
    """Every <name>.py / <name>.json word of the tools folder in our build scripts, plus `import <name>` in
    CMakeLists.txt (its -c one-liner imports ppu_lifter)."""
    seeds = set()
    for rel in ("tools/build_game.py", "tools/lift_spu_jobs.py", "tools/build_game_dll.py", "CMakeLists.txt"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            text = f.read()
        seeds |= {m for m in re.findall(r"[A-Za-z0-9_]+\.(?:py|json)", text) if m in files}
        if rel == "CMakeLists.txt":
            seeds |= {m + ".py" for m in re.findall(r"\bimport ([A-Za-z0-9_]+)", text) if m + ".py" in files}
    return seeds


class ImportClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = ps3recomp_tree()
        if not tree:
            raise unittest.SkipTest("no patched ps3recomp tree (set PS3RECOMP_DIR or prepare deps/ps3recomp): "
                                    "the import closure of the kept tools is not checked here")
        cls.files = read_tools(os.path.join(tree, "tools"))

    def test_closure_is_the_keep_list(self):
        seeds = build_seeds(self.files)
        self.assertGreaterEqual(len(seeds), 12, sorted(seeds))
        closure = package.tools_closure(seeds, self.files)
        self.assertEqual(closure, set(package.PS3_TOOLS_KEEP),
                         f"missing from the keep list: {sorted(closure - package.PS3_TOOLS_KEEP)}; "
                         f"kept but not needed: {sorted(package.PS3_TOOLS_KEEP - closure)}")
        for p in package.PS3_JOBMODS:
            self.assertNotIn(os.path.basename(p), closure)

    def test_kept_tools_import_only_what_ships(self):
        kept = {f: t for f, t in self.files.items() if f in package.PS3_TOOLS_KEEP}
        self.assertEqual(set(kept), set(package.PS3_TOOLS_KEEP))
        self.assertEqual(package.tools_import_gaps(kept), [])


# --------------------------------------------------------------------------- 4. switching rules off

class RuleSwitches(unittest.TestCase):
    def test_a_rule_taken_out_matches_nothing(self):
        for rule in package.TRIM_RULES:
            rest = tuple(r for r in package.TRIM_RULES if r != rule)
            for p in LEAVES[rule]:
                with self.subTest(rule=rule, path=p):
                    self.assertIsNone(package.trim_reason(p, rest))
            for other in rest:
                for p in LEAVES[other]:
                    self.assertEqual(package.trim_reason(p, rest), other)

    def test_jobmods_with_no_rules(self):
        for p in package.PS3_JOBMODS:
            self.assertEqual(package.trim_reason(p, ()), "ps3-jobmods")
        for rule in package.TRIM_RULES:
            for p in LEAVES[rule]:
                self.assertIsNone(package.trim_reason(p, ()))

    def test_without_ps3_tools_the_jobmods_still_leave(self):
        rules = ("ps3-tests", "tk-demos", "clang-foreign")
        for p in package.PS3_JOBMODS:
            self.assertEqual(package.trim_reason(p, rules), "ps3-jobmods")
        for p in LEAVES["ps3-tools"]:
            self.assertIsNone(package.trim_reason(p, rules))


# --------------------------------------------------------------------------- 5. trim_stage / check_trimmed

def write(root, rel, data):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    put(path, data)


def make_stage(root):
    """A small staged release folder: the vendored stamp, the kept tools (which import each other and the
    standard library), the kept test files, and one file per rule that leaves."""
    write(root, "deps/ps3recomp/.t5dr-vendored.json", "{}")
    for n in package.PS3_TOOLS_KEEP:
        write(root, TOOLS + n, "{}" if n.endswith(".json") else "import os\nimport elf_parser\n")
    for p in package.PS3_TESTS_KEEP:
        write(root, p, "// kept\n")
    for paths in LEAVES.values():
        for p in paths:
            write(root, p, "x" * 10)
    for p in ("python/tcl/tk8.6/msgs/de.msg", INC + "immintrin.h", INC + "profile/InstrProfData.inc",
              "tools/unself.py", "deps/ps3recomp/runtime/spu/spu_helpers.h"):
        write(root, p, "keep me")


class TrimStage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.stage = self.tmp.name
        make_stage(self.stage)

    def tearDown(self):
        self.tmp.cleanup()

    def test_trim_removes_files_and_empty_folders(self):
        before = package.stage_names(self.stage)
        with quiet():
            counts = package.trim_stage(self.stage)
        after = package.stage_names(self.stage)
        gone = set(before) - set(after)
        self.assertEqual(gone, {p for ps in LEAVES.values() for p in ps})
        for rule, paths in LEAVES.items():
            self.assertEqual(counts[rule], (len(paths), 10 * len(paths)))
        for d in ("python/tcl/tk8.6/demos", INC + "cuda_wrappers", INC + "sanitizer",
                  "deps/ps3recomp/libs/audio/tests", "deps/ps3recomp/libs/audio",
                  "deps/ps3recomp/runtime/spu/tests/data"):
            self.assertFalse(os.path.exists(os.path.join(self.stage, d)), d)
        with open(os.path.join(self.stage, "tools", "unself.py")) as f:
            self.assertEqual(f.read(), "keep me")
        self.assertTrue(os.path.isfile(os.path.join(self.stage, "deps/ps3recomp/runtime/spu/tests/spu_selfcheck.h")))
        with quiet():
            package.check_trimmed(self.stage)

    def test_rules_argument_reaches_the_step(self):
        with quiet():
            counts = package.trim_stage(self.stage, rules=())
        self.assertEqual(counts, {"ps3-jobmods": (2, 20)})
        self.assertTrue(os.path.isfile(os.path.join(self.stage, TOOLS + "unfself.py")))
        self.assertFalse(os.path.exists(os.path.join(self.stage, TOOLS + "extract_jobmods.py")))

    def test_refuses_a_folder_without_the_stamp(self):
        os.remove(os.path.join(self.stage, "deps", "ps3recomp", ".t5dr-vendored.json"))
        with quiet(), self.assertRaises(SystemExit):
            package.trim_stage(self.stage)
        self.assertTrue(os.path.isfile(os.path.join(self.stage, TOOLS + "unfself.py")))

    def test_refuses_a_git_checkout(self):
        os.makedirs(os.path.join(self.stage, ".git"))
        with quiet(), self.assertRaises(SystemExit):
            package.trim_stage(self.stage)
        self.assertTrue(os.path.isfile(os.path.join(self.stage, TOOLS + "unfself.py")))

    def test_check_fails_on_a_leftover(self):
        with quiet():
            package.trim_stage(self.stage)
        write(self.stage, TOOLS + "unfself.py", "x")
        with quiet(), self.assertRaises(SystemExit) as cm:
            package.check_trimmed(self.stage)
        self.assertIn("unfself.py", str(cm.exception))

    def test_check_fails_before_the_trim(self):
        with quiet(), self.assertRaises(SystemExit):
            package.check_trimmed(self.stage)

    def test_check_fails_on_a_missing_keep_file(self):
        with quiet():
            package.trim_stage(self.stage)
        os.remove(os.path.join(self.stage, TOOLS + "spu_disasm.py"))
        with quiet(), self.assertRaises(SystemExit) as cm:
            package.check_trimmed(self.stage)
        self.assertIn("spu_disasm.py", str(cm.exception))
        with quiet():
            package.trim_stage(self.stage)
        os.remove(os.path.join(self.stage, "deps/ps3recomp/runtime/ppu/tests/boot_main.cpp"))
        write(self.stage, TOOLS + "spu_disasm.py", "import os\n")
        with quiet(), self.assertRaises(SystemExit) as cm:
            package.check_trimmed(self.stage)
        self.assertIn("boot_main.cpp", str(cm.exception))

    def test_check_fails_on_a_missing_neighbour(self):
        with quiet():
            package.trim_stage(self.stage)
        write(self.stage, TOOLS + "ppu_lifter.py", "import os\nimport ppu_helpers_new\n")
        with quiet(), self.assertRaises(SystemExit) as cm:
            package.check_trimmed(self.stage)
        self.assertIn("ppu_helpers_new", str(cm.exception))


# --------------------------------------------------------------------------- 6. what must keep shipping

class OurFilesStay(unittest.TestCase):
    def test_build_and_decrypt_files_still_ship(self):
        files = set(package.OUR_FILES) | set(package.OUR_OPTIONAL_FILES)
        for f in ("tools/unself.py", "tools/make_keys.py", "tools/build_game.py",
                  "tools/gamedll/t5dr_lifted.proftext", "CMakeLists.txt"):
            self.assertIn(f, files)
            self.assertIsNone(package.trim_reason(f))
        self.assertIn("patches/ps3recomp/*.patch", package.OUR_GLOBS)
        for g in ("src/*/*.cpp", "src/*/*.h"):
            self.assertIn(g, package.OUR_GLOBS)


# --------------------------------------------------------------------------- 7. the import helpers

class ImportHelpers(unittest.TestCase):
    def test_py_imports(self):
        src = ("import os, sys\n"
               "import xml.etree.ElementTree as ET\n"
               "from collections import OrderedDict\n"
               "from Crypto.Cipher import AES\n"
               "from . import sibling\n"
               "from .pkg import thing\n"
               "def f():\n"
               "    import elf_parser\n"
               "    from ppu_disasm import decode\n"
               "    return 1\n")
        self.assertEqual(package.py_imports(src),
                         {"os", "sys", "xml", "collections", "Crypto", "elf_parser", "ppu_disasm"})

    def test_tools_closure(self):
        files = {
            "a.py": "import b\n",
            "b.py": "def run():\n    from c import x\n",
            "c.py": "DATA = 'table.json'\n",
            "table.json": "",
            "d.py": "import a\n",            # imports a seed, is not reached
            "e.py": "",
        }
        self.assertEqual(package.tools_closure({"a.py", "missing.py"}, files), {"a.py", "b.py", "c.py", "table.json"})
        self.assertEqual(package.tools_closure(set(), files), set())

    def test_tools_import_gaps(self):
        files = {
            "a.py": "import os\nimport json\nfrom Crypto.Cipher import AES\nimport b\n",
            "b.py": "def f():\n    import numpy\n    import gone\n",
            "c.py": "import zzz_unknown\n",
        }
        self.assertEqual(package.tools_import_gaps(files),
                         [("b.py", "gone"), ("b.py", "numpy"), ("c.py", "zzz_unknown")])
        self.assertEqual(package.tools_import_gaps(files, check={"a.py", "nothere.py"}), [])
        self.assertEqual(package.tools_import_gaps(files, check={"a.py"}, ok=frozenset()), [("a.py", "Crypto")])
        # a neighbour that is missing from the folder is a gap
        self.assertEqual(package.tools_import_gaps({"a.py": "import b\n"}), [("a.py", "b")])


if __name__ == "__main__":
    unittest.main()
