"""Run real live-renderer depth clear/snapshot functions with a recording GPU.

Set PS3RECOMP_DIR to a prepared runtime tree. The old tree must fail the
clear-only case; no game data or graphics adapter is required.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from helpers import ROOT


def function(source, signature):
    lines = source.splitlines()
    for start, line in enumerate(lines):
        if line.startswith(signature) and not line.rstrip().endswith(";"):
            for end in range(start + 1, len(lines)):
                if lines[end] == "}":
                    return "\n".join(lines[start:end + 1]) + "\n"
    raise AssertionError("missing production function: " + signature)


class DepthPublication(unittest.TestCase):
    def test_clear_only_depth_is_sampleable(self):
        candidates = [os.environ.get("PS3RECOMP_DIR"), Path(ROOT) / "build" / "ps3recomp",
                      Path(ROOT) / "deps" / "ps3recomp"]
        source_path = next((Path(tree) / "libs" / "video" / "rsx_live_draw.c"
                            for tree in candidates if tree and
                            (Path(tree) / "libs" / "video" / "rsx_live_draw.c").is_file()), None)
        if source_path is None:
            self.skipTest("no ps3recomp source tree (PS3RECOMP_DIR)")
        compiler = shutil.which("clang") or shutil.which("cc") or shutil.which("gcc")
        if not compiler:
            clang = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "LLVM" / "bin" / "clang.exe"
            compiler = str(clang) if clang.is_file() else None
        if not compiler:
            self.skipTest("no C compiler")
        source = source_path.read_text(encoding="utf-8")
        bodies = "\n".join(function(source, name) for name in
                           ("static int zdepth_snapshot(", "static void sink_clear_impl("))
        with tempfile.TemporaryDirectory(prefix="t5dr-shadow-clear-") as folder:
            work = Path(folder)
            (work / "shadow_clear_functions.inc").write_text(bodies, encoding="utf-8")
            exe = work / ("shadow_clear_test.exe" if os.name == "nt" else "shadow_clear_test")
            result = subprocess.run([compiler, "-std=c11", "-O1", "-I", str(work),
                                     str(Path(ROOT) / "tests" / "c" / "shadow_clear_test.c"),
                                     "-o", str(exe)], capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertRegex(result.stdout, r"(?m)^PASS \d+ checks$")
            print(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
