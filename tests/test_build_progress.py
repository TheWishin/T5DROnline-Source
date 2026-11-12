"""The compile step shows that it is alive (1.2.4; two problem reports from a player with 3-4 GB free memory: 24 files,
3 at a time, 18-51 s each, ~5-6 minutes behind a status bar that said only "Building..."). The Build tab and the status
bar show k of n files and the time left, estimated from the files done so far; when low free memory cut the number of
compilers, one line says so and what helps. The lines are the ones tools/build_game_dll.py prints. No game needed."""
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("tools", "lobby", "launcher"):
    p = os.path.join(ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_game_dll  # noqa: E402
import core  # noqa: E402
from t5lobby import i18n  # noqa: E402

GB = 1 << 30


def jobs_line(cpus, free_bytes):
    """The line build_game_dll.main() prints for the default number of compilers."""
    jobs, why = build_game_dll.auto_jobs(cpus, free_bytes)
    return jobs, f"jobs: {jobs} -- {why}"


class FakeProc:
    pid = 0

    def __init__(self, lines):
        self.stdout = io.BytesIO("".join(ln + "\n" for ln in lines).encode("utf-8"))

    def wait(self, timeout=None):
        return 0

    def poll(self):
        return 0


def drain(b):
    out = []
    while not b.events.empty():
        out.append(b.events.get_nowait())
    return out


class English(unittest.TestCase):
    def setUp(self):
        i18n.set_language("en")
        self.addCleanup(i18n.set_language, "en")


class Progress(English):
    def test_low_memory_line_from_the_compiler_script(self):
        jobs, line = jobs_line(12, int(3.4 * GB))            # the player: 12 processors, ~3.4 GB free
        self.assertLess(jobs, 12)
        p = core.CompileProgress()
        self.assertTrue(p.feed(line, now=0.0))
        self.assertEqual(p.jobs, jobs)
        self.assertEqual(p.memory_note(), f"Compiling {jobs} at a time because only 3.4 GB of memory are free; "
                                          "closing other programs makes it faster.")

    def test_no_note_when_memory_was_not_the_reason(self):
        for cpus, free in ((8, 64 * GB), (4, None)):
            _, line = jobs_line(cpus, free)
            p = core.CompileProgress()
            p.feed(line, now=0.0)
            self.assertIsNone(p.memory_note(), line)
        p = core.CompileProgress()
        p.feed("jobs: 3 -- --jobs 3, 12 processors", now=0.0)    # chosen by hand
        self.assertIsNone(p.memory_note())

    def test_files_and_time_left(self):
        p = core.CompileProgress()
        self.assertIsNone(p.text(now=0.0))                     # before the step says how many files
        p.feed("compiling 24 files with C:\\T5DR\\toolchain\\llvm\\bin\\clang-cl.exe (3 jobs)", now=10.0)
        self.assertEqual(p.text(now=30.0), "Compiling: 0 of 24 files done")
        self.assertIsNone(p.seconds_left(now=30.0))
        p.feed("[3/24] ppu_recomp_001: 51.2 s, 0.6 GB", now=70.0)     # 3 files in the first 60 s
        self.assertAlmostEqual(p.seconds_left(now=70.0), 60.0 / 3 * 21)
        self.assertEqual(p.text(now=70.0), "Compiling: 3 of 24 files done, about 7 min left")
        self.assertEqual(p.text(now=130.0), "Compiling: 3 of 24 files done, about 6 min left")     # counts down
        p.feed("[23/24] spu_snd: 18.0 s", now=310.0)
        self.assertEqual(p.text(now=310.0), "Compiling: 23 of 24 files done, less than a minute left")
        self.assertEqual(p.seconds_left(now=400.0), 0.0)                # never below zero
        p.feed("[24/24] spu_skin: 18.4 s", now=330.0)
        self.assertEqual(p.text(now=330.0), "Compiling: 24 of 24 files done")

    def test_failure_lines_count_too(self):
        p = core.CompileProgress()
        p.feed("compiling 24 files with clang-cl.exe (3 jobs)", now=0.0)
        p.feed("[1/24] ppu_recomp_007: 4.8 s FAILED (exit code 1)", now=5.0)
        self.assertEqual(p.done, 1)
        self.assertFalse(p.feed("  error lines:", now=6.0))
        self.assertFalse(p.feed("    | ppu_recomp_007.cpp(12): error: x", now=6.0))
        self.assertEqual(p.done, 1)

    def test_developer_build(self):
        """CMake + Ninja print only "[k/n] ..." lines: the clock starts at the step's first line."""
        p = core.CompileProgress()
        p.feed("  > cmake --build build/cmake", now=0.0)
        p.feed("[1/45] Building CXX object CMakeFiles/t5dr.dir/src/main.cpp.obj", now=4.0)
        self.assertEqual(p.text(now=4.0), "Compiling: 1 of 45 files done, about 3 min left")

    def test_every_language(self):
        p = core.CompileProgress()
        _, line = jobs_line(12, int(3.4 * GB))
        p.feed(line, now=0.0)
        p.feed("compiling 24 files with clang-cl.exe (3 jobs)", now=0.0)
        for lang in i18n.LANGUAGES:
            i18n.set_language(lang)
            i18n.clear_missing()
            texts = [p.text(now=1.0)]
            p.feed("[3/24] a: 50 s", now=60.0)
            texts += [p.text(now=60.0), p.text(now=1000.0), p.memory_note()]
            p.done, p.t_last = 0, None
            self.assertEqual(i18n.missing(), [], lang)
            for x in texts:
                self.assertNotIn("{", x, (lang, x))
            self.assertIn("24", texts[0], lang)
            self.assertIn("7", texts[1], lang)
            self.assertIn("3,4" if lang in i18n.DECIMAL_COMMA else "3.4", texts[3], lang)

    def test_german(self):
        i18n.set_language("de")
        p = core.CompileProgress()
        p.feed("compiling 24 files with clang-cl.exe (3 jobs)", now=0.0)
        p.feed("[3/24] a: 50 s", now=60.0)
        self.assertEqual(p.text(now=60.0), "Kompilieren: 3 von 24 Dateien fertig, noch etwa 7 Min.")


class Run(English):
    def test_build_run(self):
        jobs, line = jobs_line(12, int(3.4 * GB))
        with tempfile.TemporaryDirectory() as d:
            b = core.BuildRun(None, None, d)
            b.proc = FakeProc(["[spu]", "jobs: 12 -- not the compile step", "[compile]", line,
                               f"compiling 24 files with clang-cl.exe ({jobs} jobs)", "[1/24] ppu_recomp_001: 51.0 s"])
            logged = []
            with mock.patch.object(core, "keep_awake"), mock.patch.object(core, "log", logged.append):
                b._pump()
            note = (f"Compiling {jobs} at a time because only 3.4 GB of memory are free; closing other programs "
                    "makes it faster.")
            lines = [v for e, v in drain(b) if e == "line"]
            self.assertEqual(lines.count("[launcher] " + note), 1)
            self.assertEqual(lines.index("[launcher] " + note), lines.index(line) + 1)     # right after the jobs line
            with open(b.log_path, encoding="utf-8") as f:
                self.assertIn("[launcher] " + note + "\n", f.read())
            self.assertEqual(logged, [f"build: compiling {jobs} at a time, 3.4 GB free memory"])
            files, n = b.compile_text()
            self.assertTrue(files.startswith("Compiling: 1 of 24 files done"), files)
            self.assertEqual(n, note)
            # the next step: no compile text any more
            b.proc = FakeProc(["[shaders]"])
            with mock.patch.object(core, "keep_awake"), mock.patch.object(core, "log", logged.append):
                b._pump()
            self.assertEqual(b.compile_text(), (None, None))

    def test_launcher_shows_it(self):
        """The Build tab's detail line and the status bar take compile_text() (the launcher is not started here)."""
        with open(os.path.join(ROOT, "launcher", "t5dr_launcher.pyw"), encoding="utf-8") as f:
            src = f.read()
        body = src[src.index("    def _drain_build(self):"):src.index("    def _build_finished(self, code):")]
        self.assertIn("b.compile_text()", body)
        self.assertIn("self.status.set(files)", body)


if __name__ == "__main__":
    unittest.main()
