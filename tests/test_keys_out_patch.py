"""ps3recomp patch 0129: the runtime builds a key-free stub instead of ps3recomp's EDAT / SDAT decryptor.

Tekken 5 DR reads plain archives only. Patch 0129 adds libs/filesystem/edat_stub.c and runtime/ppu/sdata_stub.h,
filters edat.c out of the HLE sources and points ppu_fs.cpp at the stub header, so no decryption code (and none
of its key tables) is compiled. The patch is made of additions and two changed build / include lines only: it never
carries a removed line of the upstream key code.

Rules of this file (docs: the keys-out design): assertions use fixed messages, never upstream text or a
subprocess's output; upstream source is held in memory only.

Without a clone that holds the pinned commit (PS3RECOMP_DIR, else deps/ps3recomp) the upstream comparisons skip;
without a C compiler the stub harness skips.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from helpers import ROOT, load_tool, ps3recomp_series_problem

PATCH_DIR = os.path.join(ROOT, "patches", "ps3recomp")
NAME = "0129-no-edat-decryptor.patch"
PATCH = os.path.join(PATCH_DIR, NAME)

STUB_C = "libs/filesystem/edat_stub.c"
STUB_H = "runtime/ppu/sdata_stub.h"
PATHS = {"CMakeLists.txt", "runtime/ppu/ppu_fs.cpp", STUB_C, STUB_H}
CMAKE_LINE = 'list(FILTER HLE_SOURCES EXCLUDE REGEX "/libs/filesystem/edat\\\\.c$")'
# Names the patch must never hold: the guard's KEY_NAME list (read from the tool) plus these, and the strings
# that must leave the runtime programs with the decryptor.
EXTRA_NAMES = ("NP_PSX_KEY", "KLIC_CANDIDATES", "PS3_GPKG_KEY", "PSP_PKG_KEY", "PS3_RIF_KEY", ".rifkey",
               "dev_hash", "SELF-TEST FAILED")


def patch_text():
    with open(PATCH, "rb") as f:
        return f.read().decode("utf-8")


def sections(text):
    """{path: [lines of its hunks]} (CR removed), keyed by the b/ path of each diff --git."""
    out, cur = {}, None
    for ln in text.split("\n"):
        ln = ln.rstrip("\r")
        m = re.match(r"diff --git a/(\S+) b/(\S+)$", ln)
        if m:
            cur = m.group(2)
            out[cur] = []
            continue
        if cur is not None:
            out[cur].append(ln)
    return out


def added(lines):
    return [ln[1:] for ln in lines if ln.startswith("+") and not ln.startswith("+++")]


def removed(lines):
    return [ln[1:] for ln in lines if ln.startswith("-") and not ln.startswith("---")]


def stub_source():
    return "\n".join(added(sections(patch_text())[STUB_C])) + "\n"


def cut_function(text, head):
    """The function whose definition starts with `head` at column 0, up to the closing brace at column 0."""
    lines = text.replace("\r\n", "\n").split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith(head) and not ln.rstrip().endswith(";"):
            for j in range(i + 1, len(lines)):
                if lines[j].rstrip() == "}":
                    return "\n".join(lines[i:j + 1])
            return None
    return None


def norm(s):
    return " ".join(s.split()) if s is not None else None


HEADS = ("int edat_is_npd(const char* host_path)",
         "const char* edat_resolve(const char* host_path, char* buf, size_t cap)")


def pin():
    return load_tool("build_game").PS3RECOMP_COMMIT


def holds_pin(d):
    if not d or not os.path.isdir(d):
        return False
    r = subprocess.run(["git", "-C", d, "cat-file", "-e", pin() + "^{commit}"], capture_output=True)
    return r.returncode == 0


def clone():
    for d in (os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")):
        if holds_pin(d):
            return d
    return None


def show(d, path):
    r = subprocess.run(["git", "-C", d, "show", f"{pin()}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


class Series(unittest.TestCase):
    def test_exists_unique_after_0128(self):
        self.assertTrue(os.path.isfile(PATCH), "patch 0129 exists")
        names = sorted(n for n in os.listdir(PATCH_DIR) if n.endswith(".patch"))
        nums = [n[:4] for n in names]
        self.assertTrue(nums.count("0129") == 1, "patch number 0129 is unique")
        prev = [n for n in names if n.startswith("0128-")]
        self.assertTrue(len(prev) == 1, "one patch 0128")
        self.assertTrue(names.index(NAME) > names.index(prev[0]), "0129 sorts after 0128")


class Shape(unittest.TestCase):
    def setUp(self):
        self.text = patch_text()
        self.sec = sections(self.text)

    def test_four_paths(self):
        self.assertTrue(set(self.sec) == PATHS, "the patch touches exactly the four paths")
        for p in ("libs/filesystem/edat.c", "runtime/ppu/sdata_decrypt.h", "tools/extract_jobmods.py",
                  "libs/video/cellGcmSys.c"):
            self.assertFalse(f"diff --git a/{p} " in self.text, "no diff of an upstream key file or cellGcmSys.c")

    def test_one_removed_line_the_include(self):
        rem = [ln for lines in self.sec.values() for ln in removed(lines)]
        self.assertTrue(len(rem) == 1, "exactly one removed line")
        self.assertTrue(rem[0].startswith('#include "sdata_decrypt.h"'), "the removed line is the include")
        self.assertTrue(removed(self.sec["runtime/ppu/ppu_fs.cpp"]) == rem, "the removed line is in ppu_fs.cpp")
        add = added(self.sec["runtime/ppu/ppu_fs.cpp"])
        self.assertTrue(len(add) == 1 and add[0].startswith('#include "sdata_stub.h"'), "ppu_fs.cpp includes the stub")

    def test_cmake_filters_edat_c_only(self):
        add = added(self.sec["CMakeLists.txt"])
        self.assertTrue(len(add) == 2, "two added CMake lines")
        self.assertTrue(add[0].startswith("#"), "the first added CMake line is a comment")
        self.assertTrue(add[1] == CMAKE_LINE, "the second added CMake line filters edat.c")
        ctx = [ln[1:] for ln in self.sec["CMakeLists.txt"] if ln.startswith(" ")]
        self.assertTrue('list(FILTER HLE_SOURCES EXCLUDE REGEX "/tests/")' in ctx, "after the /tests/ filter")
        # the CMake regex, read as CMake reads the string ("\\." = "\.")
        rx = re.compile(re.search(r'REGEX "(.*)"\)$', add[1]).group(1).replace("\\\\", "\\"))
        self.assertTrue(rx.search("C:/x/deps/ps3recomp/libs/filesystem/edat.c"), "edat.c is filtered")
        for keep in ("libs/filesystem/edat_stub.c", "libs/filesystem/cellFs.c", "libs/filesystem/edat.c.bak"):
            self.assertFalse(rx.search("C:/x/deps/ps3recomp/" + keep), "only edat.c is filtered")

    def test_new_files_are_additions_only(self):
        for p in (STUB_C, STUB_H):
            self.assertTrue("--- /dev/null" in self.sec[p], "a new file")
            self.assertFalse(removed(self.sec[p]), "a new file has no removed lines")

    def test_no_key_material_or_key_names(self):
        self.assertFalse(re.search(r"[0-9A-Fa-f]{32,}", self.text), "no hex run of 32 or more digits")
        self.assertFalse(re.search(r"(?:0x[0-9A-Fa-f]{2}\b[\s,]*){8,}", self.text), "no run of 8 or more 0xNN")
        self.assertFalse(re.search(r"(?:\\x[0-9A-Fa-f]{2}){8,}", self.text), "no run of 8 or more \\xNN")
        guard = load_tool("check_no_game_data")
        self.assertFalse(guard.KEY_NAME.search(self.text), "none of the guard's key names")
        low = self.text.lower()
        for n in EXTRA_NAMES:
            self.assertFalse(n.lower() in low, "no key name or decryptor string")
        self.assertFalse("klicensee" in low, "no licence-key word")

    def test_stub_cannot_enter_the_nid_table(self):
        # tools/gen_hle_nids.py --all takes libs/*/*.c whose names start with cell / sce / sys
        for p in (STUB_C,):
            base = os.path.splitext(os.path.basename(p))[0]
            self.assertFalse(re.match(r"^(cell|sce|sys)", base), "the stub's name is not an HLE module name")
        d = clone()
        if d is None:
            return
        gen = show(d, "tools/gen_hle_nids.py")
        self.assertTrue(gen is not None and 're.match(r"^(cell|sce|sys)", n)' in gen,
                        "gen_hle_nids.py still picks modules by the cell / sce / sys prefix")

    def test_stub_defines_the_header_functions(self):
        src = stub_source()
        for head in HEADS + ("int edat_decrypt_file(const char* in_path, const char* out_path)",
                             "int edat_selftest(void)"):
            self.assertTrue(cut_function(src, head) is not None, "the stub defines every edat.h function")
        self.assertTrue('#include "edat.h"' in src, "the stub includes edat.h")
        self.assertTrue("return -6;" in cut_function(src, "int edat_decrypt_file("), "the missing-licence return")
        h = "\n".join(added(self.sections_h()))
        self.assertTrue("static inline uint8_t* sdata_decrypt(const uint8_t* d, size_t n, size_t* out_size)" in h,
                        "sdata_stub.h has upstream's signature")
        self.assertTrue("return NULL;" in h, "sdata_decrypt fails")

    def sections_h(self):
        return self.sec[STUB_H]


class Upstream(unittest.TestCase):
    """Against the pinned commit of a local clone (git objects, not the working tree)."""

    def setUp(self):
        self.d = clone()
        if self.d is None:
            if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"):
                self.fail("no ps3recomp clone that holds the pin (PS3RECOMP_DIR or deps/ps3recomp) under CI")
            self.skipTest("no ps3recomp clone that holds the pinned commit (PS3RECOMP_DIR or deps/ps3recomp)")

    def test_probe_and_resolve_are_upstreams(self):
        up = show(self.d, "libs/filesystem/edat.c")
        self.assertTrue(up is not None, "edat.c at the pin is readable")
        src = stub_source()
        for head in HEADS:
            a = norm(cut_function(up, head))
            b = norm(cut_function(src, head))
            self.assertTrue(a is not None, "the function exists at the pin")
            self.assertTrue(a == b, "the stub's function equals upstream's (whitespace normalised)")
        del up

    def test_reverse_applies_to_a_tree_of_this_series(self):
        if ps3recomp_series_problem(self.d) is not None:
            self.skipTest("the clone was not prepared with this checkout's series")
        r = subprocess.run(["git", "-C", self.d, "apply", "--check", "-R", PATCH], capture_output=True)
        self.assertTrue(r.returncode == 0, "git apply --check -R of 0129 on the prepared tree")


def find_vcvars():
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    vswhere = Path(pf86) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if vswhere.is_file():
        found = subprocess.run([str(vswhere), "-latest", "-products", "*", "-property", "installationPath"],
                               capture_output=True, text=True, timeout=30)
        for line in found.stdout.splitlines():
            p = Path(line.strip()) / "VC/Auxiliary/Build/vcvars64.bat"
            if p.is_file():
                return p
    return None


# Our own header with edat.h's four declarations (used when no clone holds the pin).
OWN_EDAT_H = """#ifndef PS3RECOMP_EDAT_H
#define PS3RECOMP_EDAT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
int edat_is_npd(const char* host_path);
int edat_decrypt_file(const char* in_path, const char* out_path);
const char* edat_resolve(const char* host_path, char* buf, size_t cap);
int edat_selftest(void);
#ifdef __cplusplus
}
#endif
#endif
"""

HARNESS = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "edat.h"

int main(int argc, char** argv)
{
    if (argc > 1 && strcmp(argv[1], "--decrypt") == 0) {
        printf("rc=%d selftest=%d\n", edat_decrypt_file(argv[2], argv[3]), edat_selftest());
        return 0;
    }
    int count = argc > 2 ? atoi(argv[2]) : 1;
    char buf[1024];
    int same = 0, cache = 0, other = 0, bufok = 1;
    char want[1100];
    snprintf(want, sizeof want, "%s.dec", argv[1]);
    for (int i = 0; i < count; i++) {
        const char* r = edat_resolve(argv[1], buf, sizeof buf);
        if (r == argv[1]) same++;
        else if (r == buf) { cache++; if (strcmp(buf, want) != 0) bufok = 0; }
        else other++;
    }
    printf("same=%d cache=%d other=%d bufok=%d npd=%d\n", same, cache, other, bufok, edat_is_npd(argv[1]));
    return 0;
}
"""


class Harness(unittest.TestCase):
    """The stub compiled with a small harness: what edat_resolve returns and what it logs."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="t5dr_edat_stub_")
        t = Path(cls.tmp)
        d = clone()
        hdr = show(d, "libs/filesystem/edat.h") if d else None
        (t / "edat.h").write_text(hdr if hdr is not None else OWN_EDAT_H, encoding="utf-8")
        (t / "edat_stub.c").write_text(stub_source(), encoding="utf-8")
        (t / "harness.c").write_text(HARNESS, encoding="utf-8")
        cls.exe = t / ("harness.exe" if os.name == "nt" else "harness")
        cls.why = None
        if os.name == "nt":
            clang = shutil.which("clang-cl")
            fallback = Path(r"C:\Program Files\LLVM\bin\clang-cl.exe")
            clang = clang or (str(fallback) if fallback.is_file() else None)
            vcvars = find_vcvars()
            if not clang or not vcvars:
                cls.why = "Windows clang-cl and Visual Studio C toolchain required"
                return
            cmd = (f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /O1 /W3 /D_CRT_SECURE_NO_WARNINGS '
                   f'/I"{t}" "{t / "edat_stub.c"}" "{t / "harness.c"}" /Fe:"{cls.exe}" /Fo:"{t}\\\\"')
            cls.built = subprocess.run(f'cmd /s /c "{cmd}"', capture_output=True, text=True, timeout=120, cwd=t)
        else:
            cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
            if not cc:
                cls.why = "C compiler required"
                return
            cls.built = subprocess.run([cc, "-O1", "-Wall", "-I", str(t), str(t / "edat_stub.c"),
                                        str(t / "harness.c"), "-o", str(cls.exe)],
                                       capture_output=True, text=True, timeout=120, cwd=t)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if self.why:
            self.skipTest(self.why)
        self.assertTrue(self.built.returncode == 0, "the stub and the harness compile and link")

    def run_h(self, *args, edat=None):
        env = dict(os.environ)
        env.pop("PS3_EDAT", None)
        if edat is not None:
            env["PS3_EDAT"] = edat
        r = subprocess.run([str(self.exe), *map(str, args)], capture_output=True, text=True, timeout=30, env=env)
        self.assertTrue(r.returncode == 0, "the harness runs")
        vals = dict(kv.split("=") for kv in r.stdout.split())
        lines = [ln for ln in r.stderr.splitlines() if ln.startswith("[edat] ")]
        return {k: int(v) for k, v in vals.items()}, lines, r.stderr

    def file(self, name, data, mtime=None):
        p = Path(self.tmp) / name
        p.write_bytes(data)
        if mtime is not None:
            os.utime(p, (mtime, mtime))
        return p

    def test_plain_file(self):
        p = self.file("plain.bin", b"PLAIN DATA, NOT NPD")
        v, lines, err = self.run_h(p)
        self.assertTrue(v["same"] == 1 and v["cache"] == 0 and v["other"] == 0, "a plain file: the caller's path")
        self.assertTrue(v["npd"] == 0, "a plain file is not NPD")
        self.assertTrue(err == "", "a plain file: nothing on stderr")

    def test_npd_file_one_line(self):
        p = self.file("one.edat", b"NPD\0" + bytes(60))
        v, lines, err = self.run_h(p)
        self.assertTrue(v["same"] == 1 and v["cache"] == 0, "an NPD file: the caller's path")
        self.assertTrue(v["npd"] == 1, "the probe sees the magic")
        self.assertTrue(len(lines) == 1, "an NPD file: one [edat] line")
        self.assertTrue(str(p) in lines[0] and "no decryptor" in lines[0], "the line names the file")

    def test_eight_lines_at_most(self):
        p = self.file("ten.sdat", b"NPD\0" + bytes(60))
        v, lines, err = self.run_h(p, 10)
        self.assertTrue(v["same"] == 10, "ten opens: the caller's path every time")
        self.assertTrue(len(lines) == 8, "ten opens: eight lines")

    def test_dec_cache(self):
        now = time.time()
        p = self.file("cached.edat", b"NPD\0" + bytes(60), mtime=now - 100)
        self.file("cached.edat.dec", b"DECRYPTED BEFORE", mtime=now)
        v, lines, err = self.run_h(p)
        self.assertTrue(v["cache"] == 1 and v["same"] == 0 and v["bufok"] == 1, "a newer .dec: the cache path")
        self.assertFalse(lines, "a newer .dec: no [edat] line")
        q = self.file("stale.edat", b"NPD\0" + bytes(60), mtime=now)
        self.file("stale.edat.dec", b"OLDER", mtime=now - 100)
        v, lines, err = self.run_h(q)
        self.assertTrue(v["same"] == 1 and v["cache"] == 0, "an older .dec: the caller's path")
        self.assertTrue(len(lines) == 1, "an older .dec: one [edat] line")

    def test_ps3_edat_0(self):
        now = time.time()
        p = self.file("off.edat", b"NPD\0" + bytes(60), mtime=now - 100)
        self.file("off.edat.dec", b"DECRYPTED BEFORE", mtime=now)
        v, lines, err = self.run_h(p, edat="0")
        self.assertTrue(v["same"] == 1 and v["cache"] == 0, "PS3_EDAT=0: the caller's path, no cache")
        self.assertFalse(lines, "PS3_EDAT=0: no [edat] line")

    def test_missing_file(self):
        p = Path(self.tmp) / "missing.edat"
        v, lines, err = self.run_h(p)
        self.assertTrue(v["same"] == 1 and v["npd"] == 0, "a missing file: the caller's path")
        self.assertTrue(err == "", "a missing file: nothing on stderr")

    def test_decrypt_fails_like_a_missing_licence(self):
        p = self.file("direct.edat", b"NPD\0" + bytes(60))
        v, lines, err = self.run_h("--decrypt", p, str(p) + ".out")
        self.assertTrue(v["rc"] == -6, "edat_decrypt_file returns -6")
        self.assertTrue(v["selftest"] == 0, "edat_selftest returns 0")
        self.assertTrue(len(lines) == 1, "one [edat] line")
        self.assertFalse(os.path.exists(str(p) + ".out"), "nothing written")


if __name__ == "__main__":
    unittest.main()
