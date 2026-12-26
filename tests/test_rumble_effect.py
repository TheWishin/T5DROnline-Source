"""US fight feedback: actual observer/glue, fake host output and synthetic guest memory."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from helpers import ROOT
from test_ps_hid import find_vcvars


class FightFeedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != "nt":
            raise unittest.SkipTest("Windows host feedback harness")
        vc = find_vcvars()
        cc = shutil.which("clang-cl") or r"C:\Program Files\LLVM\bin\clang-cl.exe"
        if not vc or not os.path.isfile(cc):
            raise unittest.SkipTest("clang-cl / Visual Studio unavailable")
        cls.tmp = tempfile.TemporaryDirectory(prefix="rumble_effect_")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.exe = os.path.join(cls.tmp.name,"rumble_effect_test.exe")
        src = os.path.join(ROOT,"tests","c","rumble_effect_test.cpp")
        obj = os.path.join(cls.tmp.name,"rumble_effect_test.obj")
        # Discover the SDK from disk and invoke the compiler directly. Running
        # vcvars through a nested cmd can stall on unrelated installer work.
        vc_root = Path(vc).parents[2]
        msvc = sorted((vc_root / "Tools/MSVC").iterdir(),
                      key=lambda p: tuple(map(int,p.name.split("."))))[-1]
        kits = Path(os.environ.get("ProgramFiles(x86)",r"C:\Program Files (x86)")) / "Windows Kits/10"
        sdk = sorted((kits / "Include").iterdir(),
                     key=lambda p: tuple(map(int,p.name.split("."))))[-1].name
        include = [msvc / "include"] + [kits / "Include" / sdk / p for p in ("ucrt","shared","um","winrt")]
        libs = [msvc / "lib/x64"] + [kits / "Lib" / sdk / p / "x64" for p in ("ucrt","um")]
        env = dict(os.environ)
        env["PATH"] = str(msvc / "bin/Hostx64/x64") + os.pathsep + env.get("PATH","")
        cmd = [cc,"/nologo","/std:c++17","/EHsc","/O1","/W3","/D_CRT_SECURE_NO_WARNINGS"]
        cmd += ["/imsvc" + str(p) for p in include]
        cmd += [src,"/Fe:" + cls.exe,"/Fo:" + obj,"/link"]
        cmd += ["/LIBPATH:" + str(p) for p in libs]
        p = subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=180,cwd=cls.tmp.name)
        if p.returncode:
            raise AssertionError((p.stdout+p.stderr)[-6000:])
        hooks = Path(ROOT,"src/netplay/t5_hooks.cpp").read_text(encoding="utf-8")
        start = hooks.index("void h_cellPadSetActDirect(ppu_context* ctx)")
        end = hooks.index("\nvoid h_cellPadGetData",start)
        Path(cls.tmp.name,"rumble_hook_under_test.h").write_text(hooks[start:end],encoding="utf-8")
        cls.hook_exe = os.path.join(cls.tmp.name,"rumble_hook_test.exe")
        hook_cmd = [arg.replace(src,str(Path(ROOT,"tests/c/rumble_hook_test.cpp")))
                    .replace(cls.exe,cls.hook_exe).replace(obj,str(Path(cls.tmp.name,"rumble_hook_test.obj")))
                    for arg in cmd]
        hook_cmd.insert(1,"/I" + cls.tmp.name)
        p = subprocess.run(hook_cmd,env=env,capture_output=True,text=True,timeout=180,cwd=cls.tmp.name)
        if p.returncode:
            raise AssertionError((p.stdout+p.stderr)[-6000:])

    def test_actual_native_hook_always_ok_and_parameter_readonly(self):
        p = subprocess.run([self.hook_exe],capture_output=True,text=True,timeout=20,cwd=self.tmp.name)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertRegex(p.stdout,r"PASS \d+ checks")

    def run_harness(self,*args,setting="normal"):
        env = dict(os.environ)
        env["PS3_CONTROLLER_VIBRATION"] = setting
        env.pop("T5_RUMBLE_LOG",None)
        p = subprocess.run([self.exe,*args],env=env,capture_output=True,text=True,timeout=20,cwd=self.tmp.name)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertRegex(p.stdout,r"PASS \d+ checks")
        return p.stdout

    def test_contacts_strength_routing_ko_replay_and_guest_bytes(self):
        self.assertIn("PASS",self.run_harness())

    def test_off_never_touches_guest_memory(self):
        for setting in ("off","0","","invalid"):
            with self.subTest(setting=setting): self.run_harness("off",setting=setting)

    def test_auto_default_us_does_not_touch_guest_memory(self):
        for setting in ("auto",None):
            env = dict(os.environ)
            if setting is None: env.pop("PS3_CONTROLLER_VIBRATION",None)
            else: env["PS3_CONTROLLER_VIBRATION"] = setting
            p = subprocess.run([self.exe,"off"],env=env,capture_output=True,text=True,timeout=20,cwd=self.tmp.name)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)

    def test_replay_and_spectating_never_touch_guest_memory(self):
        self.run_harness("replay")

    def test_boot_cover_never_touches_guest_memory(self):
        self.run_harness("cover")

    def test_eu_programs_use_native_calls_without_guest_reads(self):
        for entry,size in ((0x457898,5363592),(0x356980,4168760)):
            path = os.path.join(self.tmp.name,f"fake_{entry:x}.elf")
            header = bytearray(64); header[:4] = b"\x7fELF"; struct.pack_into(">Q",header,0x18,entry)
            with open(path,"wb") as f: f.write(header); f.truncate(size)
            self.run_harness(path)
            if entry == 0x457898:
                self.run_harness(path,"monitor")
                self.run_harness(path,"monitor",setting="auto")

    def test_capability_hook_is_not_installed(self):
        src = Path(ROOT,"src/netplay/t5_hooks.cpp").read_text(encoding="utf-8")
        self.assertNotIn("h_cellPadGetCapabilityInfo",src)


class LiveBoundaryContract(unittest.TestCase):
    def test_effect_runs_only_outside_resimulation_on_main_thread(self):
        src = Path(ROOT,"src","netplay","t5_hooks.cpp").read_text(encoding="utf-8")
        self.assertIn('if (!rb::net::bypass() && ctx->thread_id == (g_main_tid != ~0ull ? g_main_tid : 1)) t5_rumble_frame();',src)
        self.assertEqual(src.count("t5_rumble_frame();"),2)
        self.assertIn('if (boundary && r == 0) t5_rumble_frame();',src)
        body = src.split('if (g_rumble_observe_only) {',1)[1].split('return r;',1)[0]
        self.assertIn('g_orig_wait(ctx)',body)
        self.assertNotIn('keyread_tick',body)


if __name__ == "__main__": unittest.main()
