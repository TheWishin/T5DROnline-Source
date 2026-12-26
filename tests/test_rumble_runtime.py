"""Patch 0130: compile the actual XInput output worker behind a fake sink.
No controller/game/network needed. PS3RECOMP_DIR selects the patched tree.
Logs and compiler output remain under build/rumble-unit for review.
"""
import os
from pathlib import Path
import shutil
import subprocess
import unittest
import time
from helpers import ROOT
from test_ps_hid import find_vcvars


class RumbleWorker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != 'nt':
            raise unittest.SkipTest('XInput output is Windows only')
        cls.tree = Path(os.environ.get('PS3RECOMP_DIR', Path(ROOT) / 'build' / 'ps3recomp'))
        if not (cls.tree / 'libs/input/pad_rumble_win32.c').exists():
            raise unittest.SkipTest('patch 0130 runtime source is not available')
        vcvars = find_vcvars()
        clang = shutil.which('clang-cl') or r'C:\Program Files\LLVM\bin\clang-cl.exe'
        if not vcvars or not Path(clang).exists():
            raise unittest.SkipTest('Windows compiler not available')
        cls.out = Path(ROOT) / 'build' / 'rumble-unit' / str(time.time_ns())
        cls.out.mkdir(parents=True, exist_ok=True)
        cls.exe = cls.out / 'rumble_test.exe'
        src = Path(ROOT) / 'tests/c/rumble_test.c'
        # Invoke the compiler directly: vcvars' nested cmd discovery can wait
        # on unrelated Visual Studio installer processes on a busy machine.
        vc = Path(vcvars).parents[2]
        msvc = sorted((vc / 'Tools/MSVC').iterdir(), key=lambda p: tuple(map(int, p.name.split('.'))))[-1]
        kits = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Windows Kits/10'
        sdk = sorted((kits / 'Include').iterdir(), key=lambda p: tuple(map(int, p.name.split('.'))))[-1].name
        include = [msvc / 'include'] + [kits / 'Include' / sdk / p for p in ('ucrt', 'shared', 'um', 'winrt')]
        libs = [msvc / 'lib/x64'] + [kits / 'Lib' / sdk / p / 'x64' for p in ('ucrt', 'um')]
        env = dict(os.environ)
        env['PATH'] = str(msvc / 'bin/Hostx64/x64') + os.pathsep + env.get('PATH', '')
        cmd = [clang, '/nologo', '/O1', '/W3', '/D_CRT_SECURE_NO_WARNINGS',
               '/I' + str(cls.tree / 'include'), '/I' + str(cls.tree / 'libs/input')]
        cmd += ['/imsvc' + str(p) for p in include]
        cmd += [str(src), '/Fe:' + str(cls.exe), '/Fo:' + str(cls.out / 'rumble_test.obj'), '/link', 'xinput.lib']
        cmd += ['/LIBPATH:' + str(p) for p in libs]
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
        (cls.out / 'compile.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)

        cls.capability_exe = cls.out / 'rumble_capability_test.exe'
        cap_cmd = [x.replace(str(src), str(Path(ROOT) / 'tests/c/rumble_capability_test.c'))
                   .replace(str(cls.exe), str(cls.capability_exe))
                   .replace(str(cls.out / 'rumble_test.obj'), str(cls.out / 'rumble_capability_test.obj')) for x in cmd]
        cap_cmd.insert(1, '/Gy')
        cap_cmd += ['/OPT:REF', 'winmm.lib', 'user32.lib']
        cap_result = subprocess.run(cap_cmd, env=env, capture_output=True, text=True, timeout=180)
        (cls.out / 'capability-compile.log').write_text(cap_result.stdout + cap_result.stderr, encoding='utf-8')
        if cap_result.returncode:
            raise AssertionError(cap_result.stdout + cap_result.stderr)

        cls.before_exe = None
        before = Path(ROOT) / 'build/rumble/after-review/runtime-before'
        if (before / 'cellPad.c').exists():
            cls.before_exe = cls.out / 'rumble_capability_before.exe'
            before_cmd = [x.replace(str(cls.capability_exe), str(cls.before_exe))
                          .replace('rumble_capability_test.obj', 'rumble_capability_before.obj') for x in cap_cmd]
            before_cmd[1:1] = ['/DRUMBLE_EXPECT_DIFFERENT', '/I' + str(before)]
            result = subprocess.run(before_cmd, env=env, capture_output=True, text=True, timeout=180)
            (cls.out / 'before-compile.log').write_text(result.stdout + result.stderr, encoding='utf-8')
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)

    def test_fatal_paths_dispatch_zero_before_diagnostics(self):
        source = (self.tree / 'runtime/ppu/tests/boot_main.cpp').read_text(encoding='utf-8')
        for signature in ('static LONG WINAPI ydkj_crash_filter(EXCEPTION_POINTERS* ep)',
                          'static void ydkj_abort_handler(int)',
                          'if (ep->ExceptionRecord->ExceptionCode == 0xC00000FDu /*STACK_OVERFLOW*/) {'):
            body = source.split(signature, 1)[1].split('\n}', 1)[0]
            self.assertLess(body.index('ps3_input_rumble_emergency_stop();'), body.index('fprintf('))
        source = (self.tree / 'libs/video/rsx_live_draw.c').read_text(encoding='utf-8')
        body = source.split('static void ld_fatal(UINT code, const char* title, const char* text)', 1)[1].split('\n}', 1)[0]
        self.assertLess(body.index('ps3_input_rumble_emergency_stop();'), body.index('fprintf('))
        self.assertLess(body.index('ps3_input_rumble_emergency_stop();'), body.index('MessageBoxW('))

    def test_before_hle_answers_differ_on_different_hardware(self):
        if self.before_exe is None:
            self.skipTest('retained pre-review runtime is unavailable')
        result = subprocess.run([str(self.before_exe)], capture_output=True, text=True, timeout=20, cwd=self.out)
        (self.out / 'capability-before.stdout.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('BEFORE: guest answers differ', result.stdout)

    def test_hle_capabilities_are_byte_identical_on_different_hardware(self):
        result = subprocess.run([str(self.capability_exe)], capture_output=True, text=True, timeout=20, cwd=self.out)
        (self.out / 'capability.stdout.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertRegex(result.stdout, r'PASS \d+ checks')

    def run_case(self, mode, strength='normal', delay=0):
        name = f'{mode}-{strength}-{delay}'
        log = self.out / f'{name}.sink.log'
        raw = self.out / f'{name}.requests.log'
        env = dict(os.environ, PS3_CONTROLLER_VIBRATION=strength,
                   PS3_RUMBLE_TEST_LOG=str(log), PS3_RUMBLE_TEST_PORTS='3',
                   PS3_RUMBLE_REQUEST_LOG=str(raw), PS3_RUMBLE_TEST_DELAY_MS=str(delay))
        result = subprocess.run([str(self.exe), mode], env=env, capture_output=True,
                                text=True, timeout=12, cwd=self.out)
        (self.out / f'{name}.stdout.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        values = [tuple(map(int, line.split())) for line in log.read_text().splitlines()]
        # This invariant applies to every scenario, port and strength.
        last = {}
        for time, port, left, right in values:
            last[port] = (left, right)
        self.assertTrue(all(pair == (0, 0) for pair in last.values()), values)
        return values, result.stdout, raw

    def test_mapping_and_explicit_stop(self):
        v, _, _ = self.run_case('mapping')
        self.assertEqual([x[1:] for x in v], [(0, 128 * 257, 65535), (0, 0, 0)])

    def test_weak(self):
        v, _, _ = self.run_case('mapping', 'weak')
        self.assertEqual(v[0][2:], (128 * 257 // 2, 65535 // 2))

    def test_small_is_binary(self):
        v, _, _ = self.run_case('small')
        self.assertEqual(v[0][2:], (0, 65535))

    def test_big_keeps_8_bit_range(self):
        v, _, _ = self.run_case('big')
        self.assertEqual(v[0][2:], (257, 0))

    def test_duplicate_requests_do_not_call_driver(self):
        v, _, _ = self.run_case('dedup')
        self.assertEqual(len(v), 2)

    def test_slow_sink_cannot_block_setters(self):
        v, out, _ = self.run_case('slow', delay=40)
        self.assertEqual(len(v), 2)
        self.assertIn('setter_10000_us=', out)
        self.assertIn('frame-thread driver calls=0', out)

    def test_request_expiry(self):
        v, _, _ = self.run_case('expiry')
        self.assertEqual(len(v), 2)
        self.assertGreater(v[-1][0] - v[0][0], 0)

    def test_request_duration_is_bounded(self):
        v, _, _ = self.run_case('timeout')
        self.assertEqual(len(v), 2)
        self.assertLess(v[-1][0] - v[0][0], 2500)

    def test_pause_cancels_and_does_not_resume_old_effect(self):
        v, _, _ = self.run_case('pause')
        self.assertEqual(len(v), 2)

    def test_removal_stops_former_slot(self):
        v, _, _ = self.run_case('remove')
        self.assertEqual(len(v), 2)

    def test_disabled_cancels_and_rejects_requests(self):
        v, _, _ = self.run_case('disable')
        self.assertEqual(len(v), 2)

    def test_unread_game_auto_is_off(self):
        v, _, _ = self.run_case('off', '')
        self.assertEqual(v, [])

    def test_invalid_setting_is_off(self):
        v, _, _ = self.run_case('off', 'unexpected')
        self.assertEqual(v, [])

    def test_off(self):
        v, _, _ = self.run_case('off', '0')
        self.assertEqual(v, [])

    def test_off_without_diagnostics_creates_nothing(self):
        env = dict(os.environ, PS3_CONTROLLER_VIBRATION='0')
        for key in ('PS3_RUMBLE_TEST_LOG', 'PS3_RUMBLE_REQUEST_LOG'):
            env.pop(key, None)
        result = subprocess.run([str(self.exe), 'off-no-diagnostics'], env=env,
                                capture_output=True, text=True, timeout=4, cwd=self.out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('no worker, event, or output call', result.stdout)

    def test_exit_is_bounded_and_worker_resources_survive_timeout(self):
        v, out, _ = self.run_case('stuck-driver', delay=1800)
        self.assertEqual(len(v), 2)
        self.assertIn('resources_retained=1', out)

    def test_fatal_zero_does_not_wait_for_request_lock(self):
        _, out, _ = self.run_case('emergency')
        self.assertIn('fatal_zero_attempts=1 lock_wait=0', out)

    def test_auto_uses_game_edition_without_launcher(self):
        for name, entry, size, expected in [('us', 0x447690, 5294536, False),
                                           ('eu', 0x356980, 4168760, False),
                                           ('eu-online', 0x457898, 5363592, True)]:
            elf = self.out / (name + '.elf')
            h = bytearray(64); h[:4] = b'\x7fELF'; h[24:32] = entry.to_bytes(8, 'big')
            with elf.open('wb') as f:
                f.write(h); f.truncate(size)
            for setting in (None, 'auto', ''):
                log = self.out / (name + str(setting) + '.auto.log')
                env = dict(os.environ, PS3_RUMBLE_TEST_LOG=str(log), PS3_RUMBLE_TEST_PORTS='3')
                env.pop('PS3_RUMBLE_REQUEST_LOG', None)
                if setting is None:
                    env.pop('PS3_CONTROLLER_VIBRATION', None)
                else:
                    env['PS3_CONTROLLER_VIBRATION'] = setting
                result = subprocess.run([str(self.exe), str(elf), 'mapping' if expected else 'off'],
                                        env=env, capture_output=True, text=True, timeout=5, cwd=self.out)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(len(log.read_text().splitlines()), 2 if expected else 0)

    def test_shutdown_during_slow_driver_stops(self):
        v, _, _ = self.run_case('shutdown-race', delay=100)
        self.assertEqual(len(v), 2)

    def test_preinit_off_survives_init(self):
        v, _, _ = self.run_case('preinit-off')
        self.assertEqual(v, [])

    def test_input_suspension_stops_and_cancels(self):
        v, _, _ = self.run_case('inputpause')
        self.assertEqual(len(v), 2)

    def test_dialog_input_capture_stops_and_cancels(self):
        v, _, _ = self.run_case('dialog')
        self.assertEqual(len(v), 2)

    def test_normal_exit_stops(self):
        v, _, _ = self.run_case('shutdown')
        self.assertEqual(len(v), 2)

    def test_non_actuator_port_has_no_output(self):
        v, _, _ = self.run_case('noactuator')
        self.assertEqual(v, [])

    def test_separate_ports(self):
        v, _, _ = self.run_case('multi')
        self.assertEqual(len(v), 4)
        self.assertEqual({x[1] for x in v}, {0, 1})

    def test_native_requests_log_and_dedup(self):
        v, _, raw = self.run_case('native')
        self.assertEqual(len(v), 2)
        self.assertEqual([tuple(map(int, line.split()))[1:] for line in raw.read_text().splitlines()],
                         [(0, 2, 128), (0, 2, 128), (0, 0, 0)])


if __name__ == '__main__':
    unittest.main()
