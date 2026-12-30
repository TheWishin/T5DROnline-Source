"""tests/parallel_unittest.py: every test runs exactly once, and nothing that goes wrong in a module gets lost."""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parallel_unittest as pu

GOOD = """
    import unittest
    class A(unittest.TestCase):
        def test_1(self): pass
        def test_2(self): pass
        @unittest.skip("not here")
        def test_3(self): pass
"""


class Suite(unittest.TestCase):
    def suite(self, files, *args):
        with tempfile.TemporaryDirectory(prefix="t5dr_pu_") as d:
            for name, text in files.items():
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(textwrap.dedent(text))
            env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "PYTHONPATH")}
            runner = os.path.join(HERE, "parallel_unittest.py")
            r = subprocess.run([sys.executable, "-B", runner, "-s", d, "--jobs", "2", *args], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", env=env)
            return r.returncode, r.stdout + r.stderr

    def test_everything_passes(self):
        rc, out = self.suite({"test_x.py": GOOD, "test_y.py": GOOD,
                              "test_z.py": 'import unittest\nraise unittest.SkipTest("no such thing here")\n'})
        self.assertEqual(rc, 0, out)
        self.assertIn("Ran 7 of 7 tests", out)
        self.assertIn("skipped as a whole: test_z (no such thing here)", out)
        self.assertTrue(out.rstrip().endswith("OK"), out)

    def test_a_failure_fails_the_run_and_shows_its_traceback(self):
        bad = GOOD + "        def test_4(self): self.assertEqual(1, 2, 'one is not two')\n"
        rc, out = self.suite({"test_x.py": GOOD, "test_y.py": bad})
        self.assertEqual(rc, 1, out)
        self.assertIn("one is not two", out)
        self.assertIn("FAILED: test_y", out)
        self.assertIn("ok   test_x", out)

    def test_import_error_crash_and_deadline_fail_the_run(self):
        rc, out = self.suite({"test_x.py": GOOD, "test_import.py": "import no_such_module_at_all\n"})
        self.assertEqual(rc, 1, out)
        self.assertIn("FAILED: test_import", out)
        crash = GOOD.replace("def test_2(self): pass", "def test_2(self):\n            import os; os._exit(0)")
        rc, out = self.suite({"test_crash.py": crash})
        self.assertEqual(rc, 1, out)
        self.assertIn("FAILED", out)
        hang = GOOD.replace("def test_2(self): pass", "def test_2(self):\n            import time; time.sleep(600)")
        rc, out = self.suite({"test_hang.py": hang}, "--timeout", "4")
        self.assertEqual(rc, 1, out)
        self.assertIn("test_hang: 0 tests", out)
        self.assertIn("deadline", out)

    def test_the_slow_modules_start_first(self):
        mods = {"test_a": {"ids": ["a", "b"]}, "test_off": {"ids": [], "skipped": "why"},
                pu.SLOW[0]: {"ids": ["c"]}, pu.WINDOWS[-1]: {"ids": ["d"]}, pu.WINDOWS[0]: {"ids": ["e", "f"]}}
        self.assertEqual(pu.make_parts(mods),
                         [(pu.WINDOWS[0], 2), (pu.WINDOWS[-1], 1), (pu.SLOW[0], 1), ("test_a", 2)])

    def test_the_window_suites_run_one_at_a_time(self):
        """Two stand-ins write when they start and end; the times must not overlap, although four could run at once."""
        text = """
            import os, time, unittest
            class A(unittest.TestCase):
                def test_1(self):
                    a = time.time(); time.sleep(1.0)
                    with open(os.path.join(os.path.dirname(__file__), __name__ + ".time"), "w") as f:
                        f.write("%r %r" % (a, time.time()))
        """
        with tempfile.TemporaryDirectory(prefix="t5dr_pu_") as d:
            mods = ("test_window_a", "test_window_b")
            for mod in mods:
                with open(os.path.join(d, mod + ".py"), "w", encoding="utf-8") as f:
                    f.write(textwrap.dedent(text))
            code = ("import sys, parallel_unittest as p\n"
                    f"p.WINDOWS = {mods!r}\n"
                    "sys.exit(p.main(['-s', sys.argv[1], '--jobs', '4']))")
            r = subprocess.run([sys.executable, "-B", "-c", code, d], cwd=HERE, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            spans = []
            for mod in mods:
                with open(os.path.join(d, mod + ".time"), encoding="utf-8") as f:
                    spans.append(tuple(map(float, f.read().split())))
        (_, end), (start, _) = sorted(spans)
        self.assertLessEqual(end, start)

    def test_the_named_modules_exist(self):
        for mod in pu.WINDOWS + pu.SLOW:
            self.assertTrue(os.path.isfile(os.path.join(HERE, mod + ".py")), mod)


if __name__ == "__main__":
    unittest.main()
