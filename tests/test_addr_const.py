"""1.2.8: no address of the game program may depend on the order of static constructors
(docs/ROLLBACK.md section 36, src/platform/t5_addr.h "addresses as constants").

1.2.1 .. 1.2.7 wrote `const uint32_t k = T5A(0x...)` and lists of them at namespace scope. T5A was a function call, so
every such constant was filled in by its file's static initialiser -- and rb_hooks.cpp's static constructor read
rb_icall.cpp's skip lists before that had run: two of the three draw skip lists were empty in every released
1.2.x game. Four guards, each of which a new list of the old kind trips:

* Scope: the source scanner (tests/addr_scope.py). T5A / T5R / T5REG and a direct t5game::addr() / region() call
  appear only inside functions; a constant at namespace scope is a t5game::Addr made with T5K / T5KR.
* Compiler: the same rule as the compiler enforces it (statement expressions, a deleted conversion, consteval),
  on small files -- the old forms do not compile.
* Order: a static constructor of one file reads another file's constants, linked in both orders, for the US
  program and the European Online edition: t5game::Addr is right every time; the old kind reads zeros in one
  order (the contrast that shows the test would see it).
* GlobalConstructors: clang -Wglobal-constructors over src/. No scalar or plain-aggregate variable at namespace
  scope may have an initialiser that runs at start (whatever it reads), but for a reviewed list.

Compiler tests need clang-cl / clang and are skipped without one."""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from helpers import ROOT, NativeTemporaryDirectory
import addr_scope

SRC = os.path.join(ROOT, "src")
LLVM = r"C:\Program Files\LLVM"
FN_ONLY = r"\b(?:T5A|T5R|T5REG)\s*\(|\bt5game::(?:addr|region)\s*\("
CONST = r"\bT5KR?\s*\("


def src_files(exts=(".cpp", ".c", ".h")):
    for root, _, files in os.walk(SRC):
        for f in sorted(files):
            if f.endswith(exts):
                yield os.path.relpath(os.path.join(root, f), SRC).replace(os.sep, "/"), os.path.join(root, f)


def read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


class Scope(unittest.TestCase):
    def test_translations_only_inside_functions(self):
        bad, uses = [], 0
        for rel, p in src_files():
            if rel == "platform/t5_addr.h":
                continue                                  # the definitions themselves
            for line, kind, text in addr_scope.uses(read(p), FN_ONLY):
                uses += 1
                if kind != "fn":
                    bad.append(f"src/{rel}:{line}: {text.strip()[:110]}")
        self.assertGreater(uses, 100)                     # the scanner sees them (134 when this was written)
        self.assertEqual(bad, [], "an address translated at namespace scope is filled in by a static constructor: "
                                  "write `const t5game::Addr k = T5K(0x...)`, or a function-local static list")

    def test_constants_are_addr_objects(self):
        """T5K / T5KR make a t5game::Addr: in an initialiser at namespace scope or of a static/member, never as a
        temporary inside an expression (the conversion of a temporary is deleted, so this is belt and braces)."""
        n = 0
        for rel, p in src_files():
            if rel == "platform/t5_addr.h":
                continue
            for line, kind, text in addr_scope.uses(read(p), CONST):
                n += 1
                self.assertIn(kind, ("ns", "init", "type"), f"src/{rel}:{line}: {text.strip()[:110]}")
        self.assertGreater(n, 150)

    def test_no_plain_value_copies_an_addr_at_namespace_scope(self):
        """`const uint32_t kB = kA + 4;` with kA a t5game::Addr compiles and is the old fault again (the conversion
        runs at static init). The declared names of every namespace-scope Addr, used in another namespace-scope
        initialiser of a non-Addr variable, are reported."""
        bad = []
        for rel, p in src_files((".cpp", ".h")):
            code = addr_scope.blank(read(p))
            names = set(re.findall(r"\bt5game::Addr&?\s+(k\w+)", code)) | set(re.findall(r",\s*(k\w+)\s*=\s*T5KR?\(", code))
            if not names:
                continue
            text, marks = addr_scope.scopes(code)
            for m in re.finditer(r"^[ \t]*(?:static\s+|inline\s+)*(?:const|constexpr)\s+(?!t5game::Addr)([\w:]+)\s+(\w+)(\[[^\]]*\])?\s*=([^;]*);",
                                 text, re.M):
                if addr_scope.kind_at(marks, m.start(2)) != "ns":
                    continue
                init = re.sub(r"\bsizeof\s*(?:\([^)]*\)|\w+(?:\[[^\]]*\])?)", "", m.group(4))   # a size is no read
                used = [n for n in names if re.search(r"\b%s\b" % re.escape(n), init)]
                if used:
                    bad.append(f"src/{rel}:{text.count(chr(10), 0, m.start()) + 1}: {m.group(2)} copies {', '.join(used)}")
        self.assertEqual(bad, [])

    def test_scanner_sees_the_old_kind(self):
        """The scanner on the forms 1.2.1 .. 1.2.7 had, and on what is allowed."""
        old = """
            namespace rb { namespace {
            const uint32_t kOne = T5A(0x1008F070u);
            const uint32_t kList[] = { T5A(0x31F778u), T5A(0x2AAD50u) };
            struct ApiFn { uint32_t addr; int n; };
            const ApiFn kApi[] = { { T5A(0x328CC4u), 1 } };
            const Range kSave[] = { { T5REG(0x10053000u, 0x1000) } };
            inline const uint32_t kClock = t5game::addr(0x106D4D88u);
            struct S { uint32_t a = T5A(0x10u); };
            } }
        """
        kinds = [k for _, k, _ in addr_scope.uses(old, FN_ONLY)]
        self.assertEqual(len(kinds), 7)
        self.assertNotIn("fn", kinds)
        ok = """
            namespace rb { namespace {
            const t5game::Addr kOne = T5K(0x1008F070u);
            const t5game::Addr kList[] = { T5K(0x31F778u), T5K(0x2AAD50u) };
            uint32_t f() { return T5A(0x10u) + kOne; }
            Ranges save() { static const Range k[] = { { T5REG(0x10053000u, 0x1000) } }; return { k, 1 }; }
            struct Register { Register() { g = T5A(0x20u); } } g_register;
            auto lam = [](uint32_t x) { return x + T5A(0x30u); };
            } }
            extern "C" void h(ppu_context* ctx) { wr(T5A(0x40u)); }
        """
        self.assertEqual({k for _, k, _ in addr_scope.uses(ok, FN_ONLY)}, {"fn"})
        self.assertEqual(len(addr_scope.uses(ok, FN_ONLY)), 5)


def find_clang_cl():
    from test_ps_hid import find_vcvars
    vcvars = find_vcvars()
    clang = shutil.which("clang-cl") or (os.path.join(LLVM, "bin", "clang-cl.exe")
                                         if os.path.isfile(os.path.join(LLVM, "bin", "clang-cl.exe")) else None)
    return (vcvars, clang) if vcvars and clang else (None, None)


class _Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != "nt":
            raise unittest.SkipTest("built with clang-cl")
        cls.vcvars, cls.clang = find_clang_cl()
        if not cls.clang:
            raise unittest.SkipTest("no clang-cl / Visual Studio build tools")
        cls.tmp = NativeTemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)

    @classmethod
    def cl(cls, args, timeout=900):
        cmd = f'"{cls.vcvars}" >nul 2>&1 && "{cls.clang}" /nologo /EHsc /W3 /D_CRT_SECURE_NO_WARNINGS {args}'
        return subprocess.run(f'cmd /s /c "{cmd}"', capture_output=True, text=True, timeout=timeout, cwd=cls.tmp.name)


HEAD = '#include "%s"\n' % os.path.join(SRC, "platform", "t5_addr.h").replace("\\", "/")


class Compiler(_Built):
    """What does not compile, and what does. Each file is the whole translation unit."""
    REFUSED = {
        "a constant from T5A": ("const uint32_t kX = T5A(0x1008F070u);", "statement expression not allowed at file scope"),
        "a list from T5A": ("const uint32_t kL[] = { T5A(0x31F778u), T5A(0x2AAD50u) };", "statement expression not allowed at file scope"),
        "a range from T5R": ("const uint32_t kR = T5R(0x1074F218u, 0x10C);", "statement expression not allowed at file scope"),
        "a region list from T5REG": ("struct R { uint32_t a, n; }; const R kS[] = { { T5REG(0x10053000u, 0x1000) } };",
                                     "statement expression not allowed at file scope"),
        "a default member from T5A": ("struct S { uint32_t a = T5A(0x10u); };", "statement expression not allowed"),
        "a plain value from T5K": ("const uint32_t kX = T5K(0x1008F070u);", "deleted"),
        "a copy of an Addr": ("const t5game::Addr kA = T5K(0x10u); const t5game::Addr kB = kA;", "deleted"),
        "an Addr from a run-time value": ("uint32_t f(uint32_t x) { static const t5game::Addr k{ x }; return k; }", "consteval"),
    }
    ACCEPTED = """
        namespace { const t5game::Addr kOne = T5K(0x1008F070u), kTwo = T5KR(0x1074F218u, 0x10C);
                    const t5game::Addr kList[] = { T5K(0x31F778u), T5K(0x2AAD50u) };
                    struct Fn { t5game::Addr addr; int n; };
                    const Fn kApi[] = { { T5K(0x328CC4u), 1 }, { T5K(0x328D68u), 2 } }; }
        constinit const t5game::Addr kChecked = T5K(0x10u);
        static_assert(sizeof(t5game::Addr) == 12);
        struct Range { uint32_t base, len; };
        const Range* save(unsigned* n) { static const Range k[] = { { T5REG(0x10053000u, 0x1000) } }; *n = 1; return k; }
        uint32_t f() { uint32_t s = T5A(0x40u) + T5R(0x1008E000u, 0xB80) + kOne + kTwo; for (uint32_t a : kList) s += a;
                       for (const Fn& x : kApi) s += x.addr + x.n; return s; }
        int main() { unsigned n; return f() && save(&n)->len == 0x1000 ? 0 : 1; }
    """

    def test_old_forms_do_not_compile(self):
        for name, (code, want) in self.REFUSED.items():
            with self.subTest(form=name):
                p = os.path.join(self.tmp.name, "refused.cpp")
                with open(p, "w") as f:
                    f.write(HEAD + code + "\nint main() { return 0; }\n")
                r = self.cl(f'/std:c++20 /c "{p}" /Fo:"{os.path.join(self.tmp.name, "refused.obj")}"')
                self.assertNotEqual(r.returncode, 0, code)
                self.assertIn(want, r.stdout + r.stderr, code)

    def test_new_forms_compile_and_run(self):
        p = os.path.join(self.tmp.name, "accepted.cpp")
        with open(p, "w") as f:
            f.write(HEAD + self.ACCEPTED)
        exe = os.path.join(self.tmp.name, "accepted.exe")
        r = self.cl(f'/std:c++20 /O2 "{p}" /Fe:"{exe}" /Fo:"{os.path.join(self.tmp.name, "accepted.obj")}"')
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])
        self.assertEqual(subprocess.run([exe], timeout=60).returncode, 0)


def stand_in_elf(path, entry, size):
    """An ELF header t5game::identify() tells apart (e_entry and the file's size), zeros after it."""
    with open(path, "wb") as f:
        f.write(b"\x7fELF" + bytes(0x14) + struct.pack(">Q", entry) + bytes(0x20))
        f.truncate(size)


class Order(_Built):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        c = os.path.join(ROOT, "tests", "c")
        t = cls.tmp.name
        r = cls.cl(f'/std:c++20 /O2 /c "{os.path.join(c, "addr_order_reader.cpp")}" "{os.path.join(c, "addr_order_lists.cpp")}"')
        if r.returncode != 0:
            raise AssertionError("could not build tests/c/addr_order_*.cpp: " + (r.stdout + r.stderr)[-3000:])
        for name, objs in (("reader_first", "addr_order_reader.obj addr_order_lists.obj"),
                           ("lists_first", "addr_order_lists.obj addr_order_reader.obj")):
            r = cls.cl(f'{objs} /Fe:"{os.path.join(t, name + ".exe")}"')
            if r.returncode != 0:
                raise AssertionError("could not link: " + (r.stdout + r.stderr)[-3000:])
        stand_in_elf(os.path.join(t, "us.elf"), 0x447690, 5294536)
        stand_in_elf(os.path.join(t, "eu2.elf"), 0x457898, 5363592)

    def run_one(self, exe, elf):
        r = subprocess.run([os.path.join(self.tmp.name, exe + ".exe"), elf], capture_output=True, text=True, timeout=60,
                           cwd=self.tmp.name)
        m = re.match(r"game (\d+) new (\d)/5 old (\d)/5 zeros (\d) moved (\d) us ([0-9A-F]{8})", r.stdout)
        self.assertTrue(m, r.stdout + r.stderr)
        return r.returncode, [int(x) for x in m.groups()[:5]], m.group(6)

    def test_addr_is_right_whatever_runs_first(self):
        for elf, game in (("us.elf", 1), ("eu2.elf", 3)):
            for exe in ("reader_first", "lists_first"):
                with self.subTest(program=elf, order=exe):
                    rc, (g, new, old, zeros, moved), us = self.run_one(exe, elf)
                    self.assertEqual((rc, g, new, us), (0, game, 5, "000AC594"))
                    if game == 3:
                        self.assertEqual(moved, 5)          # the EU Online edition has every one of them elsewhere

    def test_the_old_kind_reads_zeros_in_one_order(self):
        """The contrast: what this file guards against really happens with these tools. If a compiler ever makes the
        old kind right in both orders, this test has nothing to show and says so."""
        got = {exe: self.run_one(exe, "eu2.elf")[1] for exe in ("reader_first", "lists_first")}
        self.assertEqual(got["lists_first"][2], 5)             # initialised before the reader ran
        self.assertEqual(got["reader_first"][2:4], [0, 5])     # read before its initialiser: five zeros


import test_macos_port as mac   # noqa: E402  (its clang command for src/: the stand-in sysroot, the include paths)


class GlobalConstructors(unittest.TestCase):
    """clang -Wglobal-constructors: every namespace-scope variable of src/ whose initialiser runs at start. A class
    object with a constructor may (a mutex, a vector, the Register objects that install the hooks); a number, a
    pointer or a plain aggregate may not -- that is a value another file's static constructor can read too early."""
    PLAIN = (r"^(?:static\s+|inline\s+|extern\s+|thread_local\s+)*(?:const\s+|constexpr\s+)?"
             r"(?:unsigned\s+|signed\s+)?(?:u?int(?:8|16|32|64|ptr)?_t|size_t|int|long|short|char|bool|float|double|"
             r"GuestFn|Range|Mask|OptArea|ApiFn|t5game::Range32|np::PadInput)\b(?!\s*\()")
    # file -> names, each with the reason it may run at start
    REVIEWED = {
        # reads the environment only (no address, no other file's variable); nothing asks for it before main
        "rollback/rb_hooks.cpp": {"g_early_commit_at_flip"},
    }

    @classmethod
    def setUpClass(cls):
        cls.clang = mac.find_clang()
        cls.tree = mac.find_ps3recomp()
        if not cls.clang:
            raise unittest.SkipTest("no clang")
        if not cls.tree:
            raise unittest.SkipTest("no ps3recomp checkout (set PS3RECOMP_DIR)")
        mac.MacSourceSyntax.setUpClass.__func__(cls)
        cls.addClassCleanup(lambda: shutil.rmtree(getattr(cls, "tmp", ""), ignore_errors=True))

    cmd = mac.MacSourceSyntax.cmd
    TARGET = mac.MacSourceSyntax.TARGET

    def warnings(self, files):
        def one(p):
            r = subprocess.run(self.cmd(p) + ["-Wglobal-constructors"], capture_output=True, text=True, errors="replace")
            return p, r.returncode, r.stderr
        with ThreadPoolExecutor(max(2, min(8, (os.cpu_count() or 4) // 2))) as ex:
            return list(ex.map(one, files))

    def test_no_plain_value_is_made_at_start(self):
        files = [p for rel, p in src_files((".cpp",)) if os.path.basename(p) not in mac.MacSourceSyntax.WINDOWS_ONLY]
        bad, seen = [], 0
        for p, rc, err in self.warnings(files):
            rel = os.path.relpath(p, SRC).replace(os.sep, "/")
            self.assertEqual(rc, 0, rel + "\n" + "\n".join(l for l in err.splitlines() if "error" in l)[:2000])
            lines = read(p).splitlines()
            for m in re.finditer(r"^(.*?):(\d+):\d+: warning: declaration requires a global constructor", err, re.M):
                if os.path.normcase(os.path.abspath(m.group(1))) != os.path.normcase(os.path.abspath(p)):
                    w = os.path.relpath(m.group(1), SRC).replace(os.sep, "/")
                    if w.startswith(".."):
                        continue                              # a header outside src/
                    decl = read(m.group(1)).splitlines()[int(m.group(2)) - 1]
                else:
                    w, decl = rel, lines[int(m.group(2)) - 1]
                seen += 1
                if not re.match(self.PLAIN, decl.strip()):
                    continue
                name = re.search(r"\b(\w+)\s*(?:\[[^\]]*\])?\s*(?:=|\{|;)", re.sub(self.PLAIN, "", decl.strip(), count=1))
                name = name.group(1) if name else decl.strip()
                if name in self.REVIEWED.get(w, {}):
                    continue
                bad.append(f"src/{w}:{m.group(2)}: {decl.strip()[:120]}")
        self.assertGreater(seen, 10)                          # the warning is on and the objects are found
        self.assertEqual(sorted(set(bad)), [], "a plain value filled in by a static constructor; make it constexpr, a "
                         "t5game::Addr, or a function-local static -- or add it to REVIEWED with the reason")

    def test_the_check_sees_the_old_kind(self):
        p = os.path.join(self.tmp, "old_kind.cpp")
        with open(p, "w") as f:
            f.write('#include "%s"\n' % os.path.join(SRC, "platform", "t5_addr.h").replace("\\", "/") +
                    "const uint32_t kOld = t5game::addr(0x1008F070u);\n"
                    "const t5game::Addr kNew = T5K(0x1008F070u);\n"
                    "const t5game::Addr kList[] = { T5K(0x31F778u), T5K(0x2AAD50u) };\n"
                    "const uint32_t kCopy = kNew + 4;\n")
        (_, rc, err), = self.warnings([p])
        self.assertEqual(rc, 0, err)
        at = sorted(int(m.group(1)) for m in re.finditer(r"old_kind\.cpp:(\d+):\d+: warning: declaration requires a global constructor", err))
        self.assertEqual(at, [2, 5])                           # the old kind and the copy; never a t5game::Addr


if __name__ == "__main__":
    unittest.main()
