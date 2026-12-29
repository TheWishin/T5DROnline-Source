"""Checkpoint-only zlib cancellation, cleanup and legacy stream compatibility."""
import os
import shutil
import subprocess
import tempfile
import unittest

from helpers import ROOT


class CheckpointZlib(unittest.TestCase):
    def test_cancellation(self):
        from test_replays import find_stb
        stb = find_stb()
        if not stb:
            self.skipTest("no ps3recomp stb codec headers")
        scratch = os.path.join(ROOT, "build", "tests")
        os.makedirs(scratch, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="replay-checkpoint-zlib-", dir=scratch) as tmp:
            env = dict(os.environ, APPDATA=tmp, LOCALAPPDATA=tmp, OPENRECOMP_HOME=tmp, TEMP=tmp, TMP=tmp, VSCMD_SKIP_SENDTELEMETRY="1")
            sources = [os.path.join(ROOT, "tests", "c", "replay_checkpoint_zlib_test.cpp"),
                       os.path.join(ROOT, "src", "netplay", "replay_zlib.cpp")]
            exe = os.path.join(tmp, "checkpoint-zlib.exe" if os.name == "nt" else "checkpoint-zlib")
            if os.name == "nt":
                from test_ps_hid import find_vcvars
                vcvars = find_vcvars()
                clang = shutil.which("clang-cl") or r"C:\Program Files\LLVM\bin\clang-cl.exe"
                if not vcvars or not os.path.isfile(clang):
                    self.skipTest("no clang-cl / Visual Studio build tools")
                cmd = (f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /std:c++17 /EHsc /O2 /W4 '
                       f'/D_CRT_SECURE_NO_WARNINGS /DT5_REPLAY_INFLATE_LIMIT=4194304 /I "{stb}" ' + " ".join(f'"{p}"' for p in sources)
                       + f' /Fe:"{exe}" /Fo:"{tmp}\\\\"')
                result = subprocess.run(f'cmd /s /c "{cmd}"', cwd=tmp, env=env,
                                        capture_output=True, text=True, timeout=120)
            else:
                compiler = shutil.which("c++") or shutil.which("clang++") or shutil.which("g++")
                if not compiler:
                    self.skipTest("no C++ compiler")
                result = subprocess.run([compiler, "-std=c++17", "-O2", "-DT5_REPLAY_INFLATE_LIMIT=4194304", "-I", stb, *sources, "-o", exe],
                                        cwd=tmp, env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run([exe], cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertRegex(result.stdout, r"^PASS \d+ checks\s*$")


if __name__ == "__main__":
    unittest.main()
