"""tests/parallel_unittest.py: every test runs exactly once, and nothing that goes wrong in a part gets lost."""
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
            r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "parallel_unittest.py"), "-s", d, "--jobs", "2",
                                *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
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

    def test_split_parts_hold_every_test_once(self):
        ids = [f"test_big.A.test_{i}" for i in range(10)]
        parts = pu.make_parts({"test_big": {"ids": ids, "named": True}, "test_a": {"ids": ["test_a.A.t"], "named": True},
                               "test_odd": {"ids": ["other.A.t", "other.A.u"], "named": False},
                               "test_off": {"ids": [], "skipped": "why"}}, {"test_big": 4, "test_odd": 2})
        big = [p for p in parts if p[1] == "test_big"]
        self.assertEqual(len(big), 4)
        self.assertEqual(sorted(i for p in big for i in p[2]), sorted(ids))
        self.assertEqual([p[3] for p in big], [len(p[2]) for p in big])
        self.assertEqual(parts[0][1], "test_big", "the slow ones start first")
        self.assertEqual([p[2] for p in parts if p[1] == "test_odd"], [["test_odd"]], "foreign ids: never split")
        self.assertNotIn("test_off", [p[1] for p in parts])

    def test_the_split_modules_exist(self):
        for mod in list(pu.SPLIT) + list(pu.SLOW):
            self.assertTrue(os.path.isfile(os.path.join(HERE, mod + ".py")), mod)


if __name__ == "__main__":
    unittest.main()
