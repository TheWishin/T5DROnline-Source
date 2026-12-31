"""The release tool and the guard search for the pinned ps3recomp's key constants on every path (keys-out, 1.2.5).

tools/package_release.py: the staged ps3recomp leaves out the two upstream files patch 0129 makes unused
(drop_edat_files, right after strip_pkg_keys) and the two job-module scripts (PS3_SKIP); every scan path
(the staged folder, the zip, --scan-only on a folder or a zip, --sign-stage finish) searches with an
upstream_keys.Matcher, a required argument; without a source of the constants the tool stops.
tools/check_no_game_data.py: --upstream DIR does the same for the tracked files and commits.

Always on: the drop step, the skip entries, the source order, the failures, the calls (read with ast) and a
count of Matcher.find on every path, with a synthetic matcher of fake_bytes() values. With a ps3recomp clone that
holds the pin (PS3RECOMP_DIR or deps/ps3recomp; the clone's patch series does not matter): a real value planted
in a temporary folder makes --scan-only fail, and the guard passes on this repository and fails on a temporary
repository holding a planted value. Without a clone these skip, except under CI (GITHUB_ACTIONS / CI set).

Rules (keys-out design 7): no value is ever written into this file, an assertion message or the output. Planted
bytes are built at run time and written below a temporary folder only. Only assertTrue / assertFalse with fixed
messages that name identifiers; never a subprocess's output as a message.
"""
import ast
import contextlib
import inspect
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

from helpers import PY, ROOT, TOOLS, fake_bytes, load_tool

pr = load_tool("package_release")
uk = pr.upstream_keys            # the module object package_release itself uses (isinstance checks)
guard = load_tool("check_no_game_data")

TOOL = os.path.join(TOOLS, "package_release.py")
GUARD = os.path.join(TOOLS, "check_no_game_data.py")
NAMES = [n for names in uk.REQUIRED.values() for n in names]
NEW_KEY_NAMES = ("NP_PSX_KEY", "KLIC_CANDIDATES", "PS3_GPKG_KEY", "PSP_PKG_KEY")
JOBMODS = ("tools/extract_jobmods.py", "tools/lift_jobmods.py")


def synthetic_consts():
    """One Const per required identifier, each value fake_bytes() made here (no real key anywhere)."""
    out = []
    for i, name in enumerate(NAMES):
        path = next(p for p, ns in uk.REQUIRED.items() if name in ns)
        out.append(uk.Const(path, 300 + i, name, fake_bytes(f"keys-out release test {name}")))
    return out


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def fake_stage(root, files=None):
    files = files or {"release.json": b"{}", "launcher/core.py": b"print('ok')\n", "docs/README.de.md": b"# Hallo\n"}
    for rel, data in files.items():
        put(os.path.join(root, *rel.split("/")), data)
    return len(files)


class CountFind:
    """Counts Matcher.find calls (the real method still runs)."""

    def __enter__(self):
        self.calls = 0
        orig = uk.Matcher.find

        def counting(m, name, data):
            self.calls += 1
            return orig(m, name, data)

        self._p = mock.patch.object(uk.Matcher, "find", counting)
        self._p.start()
        return self

    def __exit__(self, *exc):
        self._p.stop()
        return False


def run_main(argv):
    """package_release.main() in this process: (exit code, stdout). fail() exits with its message (code 1)."""
    out = io.StringIO()
    code = 0
    with mock.patch.object(sys, "argv", ["package_release.py", *argv]), contextlib.redirect_stdout(out):
        try:
            pr.main()
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
            if isinstance(e.code, str):
                out.write(e.code + "\n")
    return code, out.getvalue()


class Tmp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="t5dr_keysout_")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name
        self.nokeys = os.path.join(self.tmp, "no-such.keys")     # never the checkout's keys/ folder


# --------------------------------------------------------------------------- the staging step

def fake_upstream_tree(tree, jobmods=True):
    """A prepared ps3recomp tree in the shape add_ps3recomp copies from, every byte made here."""
    a, b = fake_bytes("keys-out pkg one").hex(), fake_bytes("keys-out pkg two").hex()
    pkg = ("import os\n\n"
           f'PS3_GPKG_KEY = bytes.fromhex("{a}")\n'
           f'PSP_PKG_KEY = bytes.fromhex("{b}")\n')
    files = {"include/ps3emu/x.h": "/* x */\n", "libs/filesystem/edat.c": "/* upstream */\n",
             "libs/filesystem/edat_stub.c": "/* stub */\n", "runtime/ppu/sdata_decrypt.h": "/* upstream */\n",
             "runtime/ppu/sdata_stub.h": "/* stub */\n", "runtime/ppu/ppu_fs.cpp": "/* fs */\n",
             "CMakeLists.txt": "# cmake\n", "LICENSE": "MIT\n", "tools/pkg_extract.py": pkg,
             "tools/gen_hle_nids.py": "# nids\n"}
    if jobmods:
        files.update({j: "# job modules\n" for j in JOBMODS})
    for rel, text in files.items():
        put(os.path.join(tree, *rel.split("/")), text)


class StagingStep(Tmp):
    def test_edat_file_list(self):
        self.assertTrue(pr.PS3_EDAT_FILES == ["libs/filesystem/edat.c", "runtime/ppu/sdata_decrypt.h"],
                        "PS3_EDAT_FILES is not the two files patch 0129 makes unused")

    def test_drop_removes_both_files(self):
        fake_upstream_tree(self.tmp)
        n = pr.drop_edat_files(self.tmp)
        self.assertTrue(n == 2, "drop_edat_files count")
        for rel in pr.PS3_EDAT_FILES:
            self.assertFalse(os.path.exists(os.path.join(self.tmp, *rel.split("/"))), "an upstream EDAT file stayed")
        for rel in ("libs/filesystem/edat_stub.c", "runtime/ppu/sdata_stub.h", "runtime/ppu/ppu_fs.cpp"):
            self.assertTrue(os.path.exists(os.path.join(self.tmp, *rel.split("/"))), "drop_edat_files removed a stub")

    def test_drop_fails_when_a_file_is_missing(self):
        for rel in pr.PS3_EDAT_FILES:
            with self.subTest(missing=rel):
                tree = tempfile.mkdtemp(dir=self.tmp)
                fake_upstream_tree(tree)
                os.remove(os.path.join(tree, *rel.split("/")))
                with self.assertRaises(SystemExit) as cm:
                    pr.drop_edat_files(tree)
                self.assertTrue(isinstance(cm.exception.code, str) and rel in cm.exception.code,
                                "drop_edat_files does not fail naming the missing file")
                other = [r for r in pr.PS3_EDAT_FILES if r != rel][0]
                self.assertTrue(os.path.exists(os.path.join(tree, *other.split("/"))),
                                "drop_edat_files removed a file before failing")

    def test_drop_is_called_right_after_strip_pkg_keys(self):
        lines = [ln.strip() for ln in inspect.getsource(pr.add_ps3recomp).splitlines()]
        i = next(k for k, ln in enumerate(lines) if ln.startswith("strip_pkg_keys("))
        self.assertTrue("drop_edat_files(dst)" in lines[i + 1], "drop_edat_files is not the line after strip_pkg_keys")

    def test_job_module_scripts_are_skipped(self):
        for rel in JOBMODS:
            self.assertTrue(rel in pr.PS3_SKIP, f"{rel} is not a PS3_SKIP entry")
            self.assertTrue(any(pr.fnmatch.fnmatch(rel, p) for p in pr.PS3_SKIP), f"{rel} is not skipped")

    def stage_from(self, jobmods):
        """add_ps3recomp with prepare_ps3recomp replaced by a fake tree: (stage tree, trees seen by on_tree)."""
        stage = os.path.join(self.tmp, f"stage_{int(jobmods)}")

        def fake_run(cmd, **kw):
            fake_upstream_tree(cmd[cmd.index("--dest") + 1], jobmods=jobmods)
            return subprocess.CompletedProcess(cmd, 0, "applied 2 patch(es)\n", "")

        seen = []
        with mock.patch.object(pr.subprocess, "run", fake_run), contextlib.redirect_stdout(io.StringIO()):
            pr.add_ps3recomp(stage, "https://example.invalid/ps3recomp.git", on_tree=seen.append)
        return os.path.join(stage, "deps", "ps3recomp"), seen

    def test_staged_tree_leaves_the_four_files_out(self):
        for jobmods in (True, False):
            with self.subTest(jobmods_in_upstream=jobmods):
                dst, seen = self.stage_from(jobmods)
                for rel in (*pr.PS3_EDAT_FILES, *JOBMODS):
                    self.assertFalse(os.path.exists(os.path.join(dst, *rel.split("/"))), f"{rel} was staged")
                for rel in ("libs/filesystem/edat_stub.c", "runtime/ppu/sdata_stub.h", "tools/gen_hle_nids.py"):
                    self.assertTrue(os.path.exists(os.path.join(dst, *rel.split("/"))), f"{rel} was not staged")
                self.assertTrue(len(seen) == 1, "on_tree was not called once with the prepared clone")


# --------------------------------------------------------------------------- source and failures

class Sources(Tmp):
    def deps(self):
        return os.path.abspath(os.path.join(pr.ROOT, "deps", "ps3recomp"))

    def pick(self, arg, holding):
        holding = {os.path.normcase(os.path.abspath(h)) for h in holding}
        with mock.patch.object(uk, "holds_pin", lambda d: os.path.normcase(os.path.abspath(d)) in holding):
            return pr.upstream_source(arg)

    def test_order(self):
        given = os.path.join(self.tmp, "clone")
        os.makedirs(given)
        same = lambda a, b: a is not None and os.path.normcase(a) == os.path.normcase(os.path.abspath(b))
        self.assertTrue(same(self.pick(given, [given, self.deps()]), given), "--ps3recomp is not taken first")
        self.assertTrue(same(self.pick(given, [self.deps()]), self.deps()), "deps/ps3recomp is not the second source")
        self.assertTrue(same(self.pick("https://example.invalid/x.git", [self.deps()]), self.deps()),
                        "a URL --ps3recomp does not fall back to deps/ps3recomp")
        self.assertTrue(self.pick(given, []) is None, "a source was found where none holds the pin")
        self.assertTrue(self.pick(os.path.join(self.tmp, "missing"), []) is None, "a missing folder became a source")

    def no_source(self):
        return mock.patch.object(uk, "holds_pin", lambda d: False)

    def test_scan_only_fails_without_a_source(self):
        fake_stage(os.path.join(self.tmp, "f"))
        zpath = os.path.join(self.tmp, "x.zip")
        with zipfile.ZipFile(zpath, "w") as z:
            z.writestr("x/readme.txt", "hello\n")
        for target in (os.path.join(self.tmp, "f"), zpath):
            with self.no_source(), CountFind() as c:
                code, out = run_main(["--scan-only", target, "--ps3recomp", self.tmp, "--keys", self.nokeys])
            self.assertTrue(code == 1, "--scan-only without a source does not exit 1")
            self.assertTrue("--ps3recomp" in out, "the failure does not say what to pass")
            self.assertTrue(c.calls == 0 and "scan OK" not in out, "--scan-only scanned without a source")

    def test_sign_stage_finish_fails_without_a_source(self):
        out_dir = os.path.join(self.tmp, "out")
        fake_stage(os.path.join(out_dir, "T5DR-Online-1.0.0"))
        with self.no_source(), mock.patch.object(pr, "install_signed") as signed:
            code, out = run_main(["--version", "1.0.0", "--out", out_dir, "--sign-stage", "finish",
                                  "--signed-dir", self.tmp, "--ps3recomp", self.tmp, "--keys", self.nokeys])
        self.assertTrue(code == 1, "--sign-stage finish without a source does not exit 1")
        self.assertFalse(signed.called, "--sign-stage finish installed signed files without a source")

    def test_floor_or_derivation_error_fails(self):
        err = uk.UpstreamKeysError("upstream key derivation found 3 distinct value(s), fewer than the floor of 10")
        with mock.patch.object(pr, "upstream_source", lambda a: self.tmp), mock.patch.object(uk, "derive",
                                                                                         side_effect=err):
            code, out = run_main(["--scan-only", self.tmp, "--keys", self.nokeys])
        self.assertTrue(code == 1, "a derivation under the floor does not exit 1")
        self.assertTrue("floor" in out and "scan OK" not in out, "the floor failure is not reported")

    def test_staging_run_fails_without_any_source(self):
        """No --ps3recomp clone, no deps/ps3recomp, and the clone the run prepares holds no pin: exit 1."""
        out_dir = os.path.join(self.tmp, "out")

        def fake_add(stage, src, on_tree=None, macos=False):
            on_tree(self.tmp)       # a folder that is no clone: derive fails
            return []

        with self.no_source(), mock.patch.object(pr, "find_clang", lambda llvm: (None, None)), \
                mock.patch.object(pr, "add_our_files", lambda stage: None), \
                mock.patch.object(pr, "add_ps3recomp", fake_add), \
                mock.patch.object(pr, "check_stage") as checked:
            code, out = run_main(["--version", "1.0.0", "--out", out_dir, "--ps3recomp", self.tmp,
                                  "--keys", self.nokeys])
        self.assertTrue(code == 1, "a staging run without any source does not exit 1")
        self.assertFalse(checked.called, "a staging run without a source reached the scan")

    def test_scan_only_fails_for_real_without_a_clone(self):
        """The tool as CI runs it: --ps3recomp a folder that is no clone. Only where deps/ps3recomp does not hold
        the pin (else the tool rightly takes that)."""
        if uk.holds_pin(self.deps()):
            self.skipTest("deps/ps3recomp of this checkout holds the pin")
        fake_stage(os.path.join(self.tmp, "f"))
        r = subprocess.run([PY, TOOL, "--scan-only", os.path.join(self.tmp, "f"), "--ps3recomp", self.tmp,
                            "--keys", self.nokeys], capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        self.assertTrue(r.returncode == 1, "scan-only exit code without a source")
        self.assertTrue("--ps3recomp" in (r.stdout + r.stderr), "the failure does not say what to pass")


# --------------------------------------------------------------------------- the matcher is required

class MatcherRequired(Tmp):
    def test_scan_files_refuses_anything_but_a_matcher(self):
        items = [("a.txt", b"hello\n")]
        for bad in (None, object(), [], synthetic_consts()):
            with self.assertRaises(SystemExit):
                pr.scan_files(items, [], {}, bad)
        with self.assertRaises(TypeError):
            pr.scan_files(items, [], {})
        bad, count, _ = pr.scan_files(items, [], {}, pr.NO_UPSTREAM)
        self.assertTrue(not bad and count == 1, "NO_UPSTREAM scan")
        bad, count, _ = pr.scan_files(items, [], {}, uk.Matcher(synthetic_consts()))
        self.assertTrue(not bad and count == 1, "matcher scan of a clean file")

    def test_a_planted_synthetic_value_fails_the_scan(self):
        consts = synthetic_consts()
        c = consts[0]
        bad, _, _ = pr.scan_files([("x/planted.c", uk.spellings(c.value)["c list"])], [], {}, uk.Matcher(consts))
        self.assertTrue(len(bad) == 1 and c.name in bad[0][1], "a planted value was not reported by name")

    def test_report_prints_the_matcher_count(self):
        m = uk.Matcher(synthetic_consts()[:7])        # not 10: the count comes from the matcher, not a literal
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            pr.report("folder", [], 3, 100, m, local_keys=False)
            pr.report("folder", [], 3, 100, pr.NO_UPSTREAM, local_keys=True)
        text = out.getvalue()
        self.assertTrue(f"{m.count} upstream key constants searched" in text, "report does not print Matcher.count")
        self.assertTrue("local keys file: not present" in text and "local keys file: searched" in text,
                        "report does not say whether the local keys file was searched")
        self.assertTrue("upstream key constants: NOT searched" in text, "report with NO_UPSTREAM does not say so")

    def test_every_scan_call_of_the_tool_passes_the_matcher(self):
        with open(TOOL, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        need = {"scan_files": 4, "scan_zip": 4, "check_stage": 6}
        seen = {k: 0 for k in need}
        reports = 0

        def is_sentinel(node):
            return ((isinstance(node, ast.Name) and node.id == "NO_UPSTREAM")
                    or (isinstance(node, ast.Attribute) and node.attr == "NO_UPSTREAM"))

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            fn = node.func.id
            if fn in need:
                seen[fn] += 1
                pos = node.args
                self.assertTrue(len(pos) >= need[fn] and not any(isinstance(a, ast.Starred) for a in pos),
                                f"a call of {fn} does not pass the matcher positionally")
                self.assertFalse(is_sentinel(pos[need[fn] - 1]), f"a call of {fn} passes NO_UPSTREAM")
                self.assertTrue(isinstance(pos[need[fn] - 1], ast.Name) and pos[need[fn] - 1].id == "upstream",
                                f"a call of {fn} does not pass the upstream matcher")
            elif fn == "report":
                reports += 1
                pos = node.args
                self.assertTrue(len(pos) == 3 and isinstance(pos[1], ast.Starred), "a report call has another shape")
                self.assertTrue(isinstance(pos[2], ast.Name) and pos[2].id == "upstream",
                                "a report call does not get the matcher it scanned with")
        self.assertTrue(seen["scan_files"] >= 3 and seen["scan_zip"] >= 2 and seen["check_stage"] >= 1,
                        "fewer scan calls than the tool's paths")
        self.assertTrue(reports >= 3, "fewer report calls than the tool's paths")
        # NO_UPSTREAM is only defined and compared with `is` inside the tool
        uses = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "NO_UPSTREAM"]
        compared = {id(c) for n in ast.walk(tree) if isinstance(n, ast.Compare)
                    for c in n.comparators if isinstance(c, ast.Name) and c.id == "NO_UPSTREAM"}
        stores = [n for n in uses if isinstance(n.ctx, ast.Store)]
        loads = [n for n in uses if isinstance(n.ctx, ast.Load)]
        self.assertTrue(len(stores) == 1, "NO_UPSTREAM is not defined once")
        self.assertTrue(all(id(n) in compared for n in loads), "the tool uses NO_UPSTREAM other than in a comparison")

    def test_no_upstream_is_used_by_the_two_old_tests_only(self):
        allowed = {os.path.join("tools", "package_release.py"), os.path.join("tests", "test_audit_release.py"),
                   os.path.join("tests", "test_sse2_runtime.py"), os.path.join("tests", "test_keys_out_release.py")}
        users = set()
        for sub in ("tools", "tests"):
            for dp, dns, fns in os.walk(os.path.join(ROOT, sub)):
                dns[:] = [d for d in dns if d != "__pycache__"]
                for f in fns:
                    if f.endswith(".py"):
                        p = os.path.join(dp, f)
                        with open(p, encoding="utf-8", errors="replace") as fh:
                            if "NO_UPSTREAM" in fh.read():
                                users.add(os.path.relpath(p, ROOT))
        self.assertTrue(users <= allowed, "NO_UPSTREAM is used outside the tool and its two old tests")
        for rel in ("tests/test_audit_release.py", "tests/test_sse2_runtime.py"):
            with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as fh:
                self.assertTrue(fh.read().count("NO_UPSTREAM") == 1, f"{rel} does not pass NO_UPSTREAM once")


# --------------------------------------------------------------------------- Matcher.find runs on every path

class FindOnEveryPath(Tmp):
    def setUp(self):
        super().setUp()
        self.consts = synthetic_consts()
        self.m = uk.Matcher(self.consts)
        # The zip trim's own guard (release-125's check_trimmed, run by check_stage) wants the kept build tools
        # in the staged folder; these tests stage three files and count the matcher only. tests/test_zip_trim.py
        # covers that guard. A no-op where the tool has no such guard.
        if hasattr(pr, "check_trimmed"):
            p = mock.patch.object(pr, "check_trimmed", lambda stage, *a, **k: None)
            p.start()
            self.addCleanup(p.stop)

    def source(self, stack):
        stack.enter_context(mock.patch.object(pr, "upstream_source", lambda a: self.tmp))
        stack.enter_context(mock.patch.object(uk, "derive", lambda clone: list(self.consts)))

    def test_check_stage(self):
        stage = os.path.join(self.tmp, "stage")
        n = fake_stage(stage)
        with CountFind() as c, contextlib.redirect_stdout(io.StringIO()) as out:
            pr.check_stage(stage, (None, None), True, [], {}, self.m)
        self.assertTrue(c.calls == n and c.calls > 0, "check_stage did not search every file with the matcher")
        self.assertTrue(f"{self.m.count} upstream key constants searched" in out.getvalue(),
                        "check_stage's report does not print the count")

    def test_check_stage_fails_on_a_planted_value(self):
        stage = os.path.join(self.tmp, "stage")
        fake_stage(stage)
        put(os.path.join(stage, "deps", "x.h"), uk.spellings(self.consts[3].value)["c list wrapped"])
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()) as out:
            pr.check_stage(stage, (None, None), True, [], {}, self.m)
        self.assertTrue(self.consts[3].name in out.getvalue(), "the stage failure does not name the identifier")

    def test_scan_zip(self):
        zpath = os.path.join(self.tmp, "x.zip")
        with zipfile.ZipFile(zpath, "w") as z:
            z.writestr("x/readme.txt", "hello\n")
            z.writestr("x/runtime/t5dr.exe", b"MZ" + bytes(100))
        with CountFind() as c, contextlib.redirect_stdout(io.StringIO()):
            ok = pr.scan_zip(zpath, [], {}, self.m)
        self.assertTrue(ok and c.calls == 2, "scan_zip did not search every entry with the matcher")
        with zipfile.ZipFile(zpath, "a") as z:
            z.writestr("x/runtime/sse2/t5dr.exe", b"MZ" + bytes(100) + self.consts[1].value + bytes(10))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ok = pr.scan_zip(zpath, [], {}, self.m)
        self.assertFalse(ok, "scan_zip passed a zip holding a planted value")
        self.assertTrue(self.consts[1].name in out.getvalue(), "scan_zip does not name the identifier")

    def test_scan_only_folder_and_zip(self):
        folder = os.path.join(self.tmp, "f")
        n = fake_stage(folder)
        zpath = os.path.join(self.tmp, "x.zip")
        with zipfile.ZipFile(zpath, "w") as z:
            z.writestr("x/readme.txt", "hello\n")
        for target, files in ((folder, n), (zpath, 1)):
            with self.subTest(target=os.path.basename(target)), contextlib.ExitStack() as st:
                self.source(st)
                c = st.enter_context(CountFind())
                code, out = run_main(["--scan-only", target, "--keys", self.nokeys])
                self.assertTrue(code == 0, "--scan-only of a clean target does not exit 0")
                self.assertTrue(c.calls == files and c.calls > 0, "--scan-only did not search with the matcher")
                self.assertTrue(f"{self.m.count} upstream key constants searched" in out,
                                "--scan-only does not print the count")

    def test_sign_stage_finish(self):
        out_dir = os.path.join(self.tmp, "out")
        stage = os.path.join(out_dir, "T5DR-Online-1.0.0")
        n = fake_stage(stage) + 1
        pr.add_linux_start(stage)               # the Linux download is made from the zip and needs it
        with contextlib.ExitStack() as st:
            self.source(st)
            st.enter_context(mock.patch.object(pr, "find_clang", lambda llvm: (None, None)))
            st.enter_context(mock.patch.object(pr, "install_signed", lambda stage, d, acc=False: []))
            st.enter_context(mock.patch.object(pr, "staged_code_id", lambda stage: "test"))
            st.enter_context(mock.patch.object(pr, "staged_crossplay_group", lambda stage: "test"))
            c = st.enter_context(CountFind())
            code, out = run_main(["--version", "1.0.0", "--out", out_dir, "--sign-stage", "finish",
                                  "--signed-dir", self.tmp, "--zip", "--keys", self.nokeys])
        self.assertTrue(code == 0, "a mocked --sign-stage finish does not finish")
        # the folder (check_stage) and the zip (scan_zip): release.json is rewritten, the file count stays
        self.assertTrue(c.calls == 2 * n, "--sign-stage finish did not search the folder and the zip")
        self.assertTrue(os.path.isfile(os.path.join(out_dir, "T5DR-Online-1.0.0.zip")), "no zip written")
        with open(os.path.join(out_dir, "SHA256SUMS"), encoding="utf-8") as f:
            self.assertEqual([line.split()[1] for line in f],
                             ["T5DR-Online-1.0.0.zip", "T5DR-Online-1.0.0-Linux-x64.tar.gz"])


# --------------------------------------------------------------------------- the guard

class GuardNames(unittest.TestCase):
    def test_new_key_names(self):
        for name in NEW_KEY_NAMES:
            self.assertTrue(guard.KEY_NAME.search(f"x = {name}\n"), f"KEY_NAME does not know {name}")
            text = f'{name} = bytes.fromhex("{fake_bytes("guard names " + name).hex()}")\n'
            self.assertTrue(guard.check_content("tools/x.py", text.encode()),
                            f"{name} next to a long hex value is not reported")

    def test_upstream_without_a_clone_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([PY, GUARD, "--upstream", tmp], capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
        self.assertTrue(r.returncode == 2, "guard --upstream on a folder that is no clone: exit code")


def real_source():
    return uk.pick_source([os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")])


def leaked(text, consts):
    data = text.encode("utf-8", "backslashreplace")
    low = data.lower()
    return any(s in data or s.lower() in low for c in consts for s in uk.spellings(c.value).values())


class RealClone(Tmp):
    """Needs a clone that holds the pin (only the pin's objects are read; its patch series does not matter)."""

    @classmethod
    def setUpClass(cls):
        cls.src = real_source()
        cls.consts = uk.derive(cls.src) if cls.src else None

    def setUp(self):
        if not self.src:
            if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"):
                self.fail("no ps3recomp clone that holds the pin (PS3RECOMP_DIR or deps/ps3recomp) under CI")
            self.skipTest("no ps3recomp clone that holds the pin (set PS3RECOMP_DIR)")
        super().setUp()

    def value(self, name):
        return next(c.value for c in self.consts if c.name == name)

    def run_tool(self, *args):
        return subprocess.run([PY, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")

    def test_scan_only_on_a_planted_folder(self):
        folder = os.path.join(self.tmp, "release")
        fake_stage(folder)
        planted = os.path.join(folder, "deps", "ps3recomp", "tools", "planted_tool.py")
        put(planted, b"TABLE = [\n" + uk.spellings(self.value("SDAT_KEY"))["c list one per line"] + b"]\n")
        r = self.run_tool(TOOL, "--scan-only", folder, "--ps3recomp", self.src, "--keys", self.nokeys)
        out = r.stdout + r.stderr
        self.assertTrue(r.returncode == 1, "scan-only exit code on a planted folder")
        self.assertTrue("SDAT_KEY" in out and "planted_tool.py" in out, "the scan does not name file and identifier")
        self.assertFalse(leaked(out, self.consts), "the output holds a spelling of SDAT_KEY or another constant")
        os.remove(planted)
        r = self.run_tool(TOOL, "--scan-only", folder, "--ps3recomp", self.src, "--keys", self.nokeys)
        out = r.stdout + r.stderr
        self.assertTrue(r.returncode == 0, "scan-only exit code on the clean folder")
        self.assertTrue(f"{len(self.consts)} upstream key constants searched" in out, "the clean scan has no count")

    def test_scan_only_on_a_planted_zip(self):
        zpath = os.path.join(self.tmp, "planted.zip")
        with zipfile.ZipFile(zpath, "w") as z:
            z.writestr("x/readme.txt", "hello\n")
            z.writestr("x/runtime/t5dr.exe", b"MZ" + bytes(300) + self.value("EDAT_KEY_1") + bytes(30))
        r = self.run_tool(TOOL, "--scan-only", zpath, "--ps3recomp", self.src, "--keys", self.nokeys)
        out = r.stdout + r.stderr
        self.assertTrue(r.returncode == 1, "scan-only exit code on a planted zip")
        self.assertTrue("EDAT_KEY_1" in out and "x/runtime/t5dr.exe" in out, "the zip scan does not name the entry")
        self.assertFalse(leaked(out, self.consts), "the output holds a spelling of EDAT_KEY_1 or another constant")

    def test_guard_passes_on_this_repository(self):
        r = self.run_tool(GUARD, "--upstream", self.src)
        self.assertTrue(r.returncode == 0, "guard --upstream on this repository: exit code")
        self.assertFalse(leaked(r.stdout + r.stderr, self.consts), "the guard's output holds a spelling of a value")

    def test_guard_fails_on_a_repository_with_a_planted_value(self):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(repo)
        git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True)
        git("init", "-q")
        git("config", "user.name", "t5k test")
        git("config", "user.email", "t5k@invalid")
        put(os.path.join(repo, "notes", "table.txt"),
            b"numbers:\n" + uk.spellings(self.value("NP_OMAC_KEY_2"))["hex spaced"] + b"\n")
        put(os.path.join(repo, "README.md"), b"# test\n")
        git("add", "-A")
        r = self.run_tool(GUARD, "--repo", repo, "--upstream", self.src)
        out = r.stdout + r.stderr
        self.assertTrue(r.returncode == 1, "guard --upstream on a planted repository: exit code")
        self.assertTrue("NP_OMAC_KEY_2" in out and "notes/table.txt" in out, "the guard does not name file and identifier")
        self.assertFalse(leaked(out, self.consts), "the guard's output holds a spelling of NP_OMAC_KEY_2 or another")
        git("commit", "-q", "-m", "planted")
        r = self.run_tool(GUARD, "--repo", repo, "--upstream", self.src, "--history", "HEAD")
        self.assertTrue(r.returncode == 1, "guard --upstream --history on a planted commit: exit code")
        self.assertFalse(leaked(r.stdout + r.stderr, self.consts), "the history output holds a spelling of a value")
        r = self.run_tool(GUARD, "--repo", repo, "--upstream", self.src, "--history", "")
        self.assertTrue(r.returncode == 2, "guard --upstream with an empty --history: exit code")


if __name__ == "__main__":
    unittest.main()
