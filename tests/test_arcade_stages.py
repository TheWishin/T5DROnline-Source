"""Execute the offline Arcade stage policy and verify the session boundary.

The C++ policy test exhausts regular opponent / DR pick / previous-stage
combinations. The runtime wiring tests protect the persistent online boundary,
which must override an enabled offline setting before the picker is changed.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from helpers import ROOT, load_tool
from test_ps_hid import find_vcvars


class StagePolicy(unittest.TestCase):
    def test_executable_policy(self):
        if os.name != "nt":
            raise unittest.SkipTest("the policy harness currently uses clang-cl")
        clang = shutil.which("clang-cl") or r"C:\Program Files\LLVM\bin\clang-cl.exe"
        vcvars = find_vcvars()
        if not vcvars or not os.path.isfile(clang):
            raise unittest.SkipTest("no clang-cl / Visual Studio build tools")
        with tempfile.TemporaryDirectory(prefix="arcade-policy-") as d:
            exe = os.path.join(d, "arcade_logic_test.exe")
            obj = os.path.join(d, "arcade_logic_test.obj")
            src = os.path.join(ROOT, "tests", "c", "arcade_logic_test.cpp")
            cmd = (f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /std:c++17 /EHsc /O2 /W3 '
                   f'"{src}" /Fe:"{exe}" /Fo:"{obj}"')
            built = subprocess.run(f'cmd /d /s /c "{cmd}"', capture_output=True, text=True, timeout=90)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            result = subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertRegex(result.stdout, r"(?m)^PASS \d+ checks$")
            for label in ("offline gate ok", "single-human gate ok", "table bounds and no repeat ok", "final boss ok",
                          "unknown opponents ok"):
                self.assertIn(label, result.stdout)
            print(result.stdout.strip())


class RuntimeBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (Path(ROOT) / "src" / "directfight" / "df_arcade.cpp").read_text(encoding="utf-8")

    def test_dynamic_session_boundaries_latch_the_option_off(self):
        gate = self.source.split("bool blocked()", 1)[1].split("void reset()", 1)[0]
        self.assertIn("if (g_blocked.load()) return true;", gate)
        self.assertIn("g_blocked.store(true);", gate)
        for guard in ("arcade::blocked", "df::fight_configured()", "t5_netplay_enabled()",
                      "t5_replay_unlocks_open() >= 0"):
            self.assertIn(guard, gate)
        setup = self.source.split("void h_setup(", 1)[1].split("void h_music(", 1)[0]
        self.assertLess(setup.index("blocked()"), setup.index("df::wr32("))
        self.assertRegex(setup, re.compile(r"if\s*\(blocked\(\)\).*?return;", re.S))

    def test_only_one_human_reaches_stage_writes_or_retry_bookkeeping(self):
        setup = self.source.split("void h_setup(", 1)[1].split("void h_music(", 1)[0]
        self.assertIn("const uint32_t humans = df::rd8(run + 0x24);", setup)
        guard = setup.index("if (!arcade::single_human(humans))")
        end = setup.index("if (blocked()) return;", guard)
        self.assertIn("return;", setup[guard:end])
        self.assertIn("stage and retry state unchanged", setup[guard:end])
        # The gate precedes even opponent/retry reads and the session latch.
        self.assertLess(guard, setup.index("blocked()"))
        for later in ("run + 0x27", "const bool retry", "df::wr32(",
                      "g_previous =", "++g_serial", "g_run =", "g_stage ="):
            self.assertLess(end, setup.index(later))

    def test_unsupported_programs_are_disabled_before_installing_hooks(self):
        install = self.source.split('extern "C" void t5_arcade_install(', 1)[1]
        self.assertLess(install.index("t5game::hooks_ok("), install.index("rb::detour("))
        self.assertLess(install.index("arcade::blocked("), install.index("rb::detour("))
        before_hooks = install[:install.index("rb::detour(")]
        self.assertNotIn("t5_netplay_enabled()", before_hooks)
        self.assertNotIn("t5_replay_unlocks_open()", before_hooks)

    def test_dll_first_frame_and_executable_boot_both_install_the_feature(self):
        hooks = (Path(ROOT) / "src" / "netplay" / "t5_hooks.cpp").read_text(encoding="utf-8")
        frame = hooks.split("void on_frame_start(ppu_context* ctx)\n{", 1)[1].split("\n}", 1)[0]
        self.assertIn("t5_arcade_install();", frame)
        self.assertRegex(self.source, r"AutoInstall\(\)\s*\{\s*t5_arcade_install\(\);")

    def test_dll_without_late_input_installs_arcade_with_or_without_vibration(self):
        hooks = (Path(ROOT) / "src/netplay/t5_hooks.cpp").read_text(encoding="utf-8")
        native = hooks.split("void h_cellPadInitNativePads(ppu_context* ctx)", 1)[1].split("\n}", 1)[0]
        self.assertIn("ctx->gpr[3] = (uint64_t)(int64_t)cellPadInit((uint32_t)ctx->gpr[3]);", native)
        self.assertRegex(native, r"t5_arcade_install\(\);\s+if \(g_rumble_observe_only\) install_syscall_hooks\(\);")
        registration = hooks.split("if (li && *li == '0') {", 1)[1].split("g_offline = true;", 1)[0]
        self.assertIn('if (vibration || getenv("T5_ARCADE_T5_STAGES") || getenv("T5_ARCADE_T5_TRACE"))', registration)
        self.assertIn("g_rumble_observe_only = vibration;", registration)
        self.assertRegex(registration, r'ps3_hle_register_ctx\(NID_cellPadInit, "[^"]+", h_cellPadInitNativePads\);\s*}\s*return;')
        self.assertNotIn("NID_cellPadGetData", registration)

    def test_upcoming_opponent_is_read_from_native_selection_before_fighter_loading(self):
        setup = self.source.split("void h_setup(", 1)[1].split("void h_music(", 1)[0]
        self.assertRegex(setup, r"const uint32_t model\s*=\s*df::rd32\(T5A\(0x10093F50\)\s*\+\s*cpu\s*\*\s*4\)")
        self.assertNotIn("0x10090072", setup)
        self.assertLess(setup.index("0x10093F50"), setup.index("arcade::stage_for("))


class SmokeIsolation(unittest.TestCase):
    def test_eu_mapping_requires_a_complete_proven_span(self):
        tool = load_tool("arcade_stage_check")
        self.assertEqual(tool.guest_address(0x100906EC, "eu-online", 2), 0x10090EFC)
        self.assertEqual(tool.guest_address(0x1008F088, "eu-online", 4), 0x1008F890)
        for address, size in ((0xDEADBEEF, 4), (0x1009322C, 8), (0x1009322C, 0)):
            with self.subTest(address=address, size=size), self.assertRaises(ValueError):
                tool.guest_address(address, "eu-online", size)
        with self.assertRaises(ValueError):
            tool.guest_address(0x100906EC, "eu-offline", 2)

    def test_eu_run_copies_its_own_title_and_uses_mapped_observation_addresses(self):
        tool = load_tool("arcade_stage_check")
        with tempfile.TemporaryDirectory(prefix="arcade-eu-smoke-") as d:
            root = Path(d)
            assets = root / "source" / "dev_hdd0" / "game" / "NPEA00019" / "USRDIR"
            assets.mkdir(parents=True)
            (assets / "fixture.bin").write_bytes(b"EU fixture")
            env = tool.private_environment(root / "run", root / "source", True, 60, program="eu-online")
            copied = Path(env["PS3_HDD0_ROOT"]) / "game" / "NPEA00019" / "USRDIR" / "fixture.bin"
            self.assertEqual(copied.read_bytes(), b"EU fixture")
            self.assertFalse((Path(env["PS3_HDD0_ROOT"]) / "game" / "NPUB30009").exists())
            self.assertIn("1008F890", env["T5_DF_WATCH"].split(","))
            self.assertIn("10053B98", env["T5_DF_WATCH"].split(","))
            self.assertIn(":100917CC:2:1", env["T5_DF_POKE"])
            self.assertIn(":10090EFC:2:91", env["T5_DF_POKE"])
            for name in ("OPENRECOMP_HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "PS3_SAVEDATA_DIR"):
                self.assertTrue(Path(env[name]).is_relative_to(root / "run"), name)

    def test_eu_stage_parser_ignores_us_and_unloaded_stage_words(self):
        tool = load_tool("arcade_stage_check")
        log = ("[df] frame 120: [0x10053B98] 0xFFFFFFFF -> 0x00000011\n"
               "[df] frame 130: [0x10053A08] 0xFFFFFFFF -> 0x0000000F\n"
               "[df] frame 140: [0x10053B98] 0x00000011 -> 0xFFFFFFFF\n")
        self.assertEqual(tool.stage_events(log, "eu-online"), [{"frame": 120, "stage": 17}])

    def test_cpu_model_probe_uses_native_selected_array(self):
        tool = load_tool("arcade_stage_check")
        memory = mock.Mock(vm=0x100000000)
        memory.read.side_effect = [b"\x01", (31).to_bytes(4, "big")]
        result = tool.selected_opponent(memory, {"run": "1008EBAC"})
        self.assertEqual(result, {"cpu_side": 1, "native_selected_model": 31})
        self.assertEqual(memory.read.call_args_list,
                         [mock.call(memory.vm + 0x1008EBAC + 0x27, 1), mock.call(memory.vm + 0x10093F54, 4)])

    def test_eu_cpu_model_probe_uses_the_proven_two_word_array(self):
        tool = load_tool("arcade_stage_check")
        memory = mock.Mock(vm=0x100000000)
        memory.read.side_effect = [b"\x01", (31).to_bytes(4, "big")]
        result = tool.selected_opponent(memory, {"run": "40123456"}, "eu-online")
        self.assertEqual(result, {"cpu_side": 1, "native_selected_model": 31})
        self.assertEqual(memory.read.call_args_list,
                         [mock.call(memory.vm + 0x40123456 + 0x27, 1), mock.call(memory.vm + 0x10094764, 4)])
        self.assertEqual(tool.guest_address(0x10093F50, "eu-online", 8), 0x10094760)
        with self.assertRaises(ValueError):
            tool.guest_address(0x10093F50, "eu-online", 12)

    def test_retry_hud_snapshot_checks_native_model_and_mapped_loaded_stage(self):
        tool = load_tool("arcade_stage_check")
        selection = {"run": "40123456", "model": 31, "stage": 13, "retry": True}
        memory = mock.Mock(vm=0x100000000)
        memory.read.side_effect = [b"\x01", (31).to_bytes(4, "big"), (13).to_bytes(4, "big")]
        evidence = tool.retry_snapshot(memory, selection, "eu-online")
        self.assertEqual(evidence["native_selected_model"], 31)
        self.assertEqual(evidence["loaded_stage"], 13)
        self.assertEqual(memory.read.call_args_list[-1], mock.call(memory.vm + 0x10053B98, 4))
        for model, stage in ((30, 13), (31, 12)):
            memory.read.side_effect = [b"\x01", model.to_bytes(4, "big"), stage.to_bytes(4, "big")]
            with self.subTest(model=model, stage=stage), self.assertRaises(ValueError):
                tool.retry_snapshot(memory, selection, "eu-online")

    def test_retry_music_requires_a_new_matching_stream_after_its_selection(self):
        tool = load_tool("arcade_stage_check")
        old = "arcade-t5: music stream channel 2 id 15 stage 13 expected 15 match 1\n"
        retry = "arcade-t5: selection 1 run 0x40123456 position 0 opponent 31 model 31 picked 20 -> stage 13 previous -1 retry 1 enabled 1\n"
        wrong = "arcade-t5: music stream channel 2 id 12 stage 13 expected 15 match 0\n"
        other = "arcade-t5: music stream channel 2 id 15 stage 12 expected 15 match 1\n"
        log = old + retry + wrong + other
        offset = list(tool.SELECTION.finditer(log))[-1].end()
        self.assertEqual(tool.confirmed_stream_ids(tool.stream_records(log[offset:]), 13), [])
        self.assertEqual(tool.confirmed_stream_ids(tool.stream_records((log + old)[offset:]), 13), [15])

    def test_save_evidence_records_progress_without_dumping_save_contents(self):
        tool = load_tool("arcade_stage_check")
        with tempfile.TemporaryDirectory(prefix="arcade-save-") as d:
            path = Path(d) / "fixture" / "SYS-DATA"
            path.parent.mkdir()
            data = bytearray(0x60)
            data[0x4A] = 2
            data[0x4C:0x50] = (9).to_bytes(4, "big")
            path.write_bytes(data)
            snapshots = tool.save_snapshot(d)
            self.assertEqual(len(snapshots), 1)
            self.assertEqual(snapshots[0]["fight_counter"], 9)
            self.assertEqual(snapshots[0]["unlock_byte"], 2)
            self.assertEqual(len(snapshots[0]["sha256"]), 64)
            self.assertNotIn("data", snapshots[0])

    def test_native_map_resolver_uses_symbol_rva_and_rejects_missing_symbols(self):
        tool = load_tool("arcade_stage_check")
        text = (" Preferred load address is 0000000140000000\n"
                " 0003:00000100       vm_base                   0000000140123100     fixture.obj\n")
        self.assertEqual(tool.native_vm_rva(text), 0x123100)
        for invalid in ("", text.replace("vm_base", "unrelated"), text.replace("140123100", "130123100")):
            with self.assertRaises(ValueError):
                tool.native_vm_rva(invalid)

    def test_dynamic_pokes_are_bounded_to_documented_child_health(self):
        import ctypes
        tool = load_tool("arcade_stage_check")
        health = tool.ChildHealth.__new__(tool.ChildHealth)
        health.handle = 123
        health.vm = 0x100000000
        writes = []

        def write(handle, address, data, size, done):
            writes.append((handle, address, ctypes.string_at(data, size)))
            ctypes.cast(done, ctypes.POINTER(ctypes.c_size_t))[0] = size
            return True

        health.k32 = mock.Mock(WriteProcessMemory=write)
        health.health(0, 145)
        health.health(1, 1)
        self.assertEqual(writes, [(123, health.vm + 0x100906EC, b"\x00\x91"),
                                  (123, health.vm + 0x10090FBC, b"\x00\x01")])
        for side, value in ((-1, 1), (2, 1), (0, -1), (1, 146)):
            with self.assertRaises(ValueError):
                health.health(side, value)
        self.assertEqual(len(writes), 2)
        health.program = "eu-online"
        health.health(0, 145)
        health.health(1, 1)
        self.assertEqual(writes[2:], [(123, health.vm + 0x10090EFC, b"\x00\x91"),
                                     (123, health.vm + 0x100917CC, b"\x00\x01")])

    def test_each_run_gets_private_application_and_save_directories(self):
        tool = load_tool("arcade_stage_check")
        with tempfile.TemporaryDirectory(prefix="arcade-smoke-") as d:
            root = Path(d)
            assets = root / "source" / "dev_hdd0" / "game" / "NPUB30009" / "USRDIR"
            assets.mkdir(parents=True)
            (assets / "fixture.bin").write_bytes(b"test asset")
            env = tool.private_environment(root / "run", root / "source", True, 60)
            for name in ("OPENRECOMP_HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "PS3_SAVEDATA_DIR"):
                self.assertTrue(Path(env[name]).is_dir(), name)
                self.assertTrue(Path(env[name]).is_relative_to(root / "run"), name)
            copied = Path(env["PS3_HDD0_ROOT"]) / "game" / "NPUB30009" / "USRDIR" / "fixture.bin"
            self.assertEqual(copied.read_bytes(), b"test asset")
            self.assertEqual(env["PS3_AUDIO_MUTE"], "1")
            self.assertEqual(env["PS3_WINDOW_BACKGROUND"], "1")
            self.assertEqual(env["PS3_NET_BIND"], "127.0.0.1")
            self.assertEqual(env["T5_ARCADE_T5_STAGES"], "1")

    def test_inherited_online_replay_and_direct_fight_settings_are_removed(self):
        tool = load_tool("arcade_stage_check")
        blocked = {name: "active" for name in ("T5_NET_MODE", "T5_CTL_DIR", "T5_FIGHT", "T5_FIGHT_FILE",
                                              "T5_REPLAY_FILE", "T5_REPLAY_LIVE")}
        with tempfile.TemporaryDirectory(prefix="arcade-smoke-") as d, mock.patch.dict(os.environ, blocked):
            root = Path(d)
            (root / "source" / "dev_hdd0" / "game" / "NPUB30009" / "USRDIR").mkdir(parents=True)
            env = tool.private_environment(root / "run", root / "source", False, 60)
            for name in blocked:
                self.assertIsNone(env[name], name)
            self.assertEqual(env["T5_ARCADE_T5_STAGES"], "0")
            self.assertNotIn("T5_FIGHT", env["T5_DF_POKE"])

    def test_stage_watch_parser_keeps_frame_and_ignores_invalid_values(self):
        tool = load_tool("arcade_stage_check")
        log = ("[df] frame 120: [0x10053A08] 0xFFFFFFFF -> 0x00000011\n"
               "[df] frame 250: [0x10053A08] 0x00000011 -> 0x0000000F\n"
               "[df] frame 260: [0x10053A08] 0x0000000F -> 0xFFFFFFFF\n")
        self.assertEqual(tool.stage_events(log), [{"frame": 120, "stage": 17}, {"frame": 250, "stage": 15}])

    def test_selection_parser_distinguishes_next_opponent_from_a_retry(self):
        tool = load_tool("arcade_stage_check")
        lines = [
            "[df] arcade-t5: selection 1 run 0x40123456 position 0 opponent 1 model 1 picked 20 -> stage 0 previous -1 retry 0 enabled 1",
            "[df] arcade-t5: selection 2 run 0x40123456 position 0 opponent 1 model 1 picked 20 -> stage 0 previous -1 retry 1 enabled 1",
            "[df] arcade-t5: selection 3 run 0x40123456 position 1 opponent 3 model 3 picked 22 -> stage 6 previous 0 retry 0 enabled 1",
        ]
        selected = tool.selections("\n".join(lines))
        self.assertEqual(len(selected), 3)
        self.assertEqual(tool.selection_key(selected[0]), tool.selection_key(selected[1]))
        self.assertNotEqual(tool.selection_key(selected[1]), tool.selection_key(selected[2]))
        self.assertTrue(selected[1]["retry"])
        self.assertEqual(selected[2]["stage"], 6)

    def test_music_stream_evidence_keeps_the_complete_native_match_line(self):
        tool = load_tool("arcade_stage_check")
        line = "[df] arcade-t5: music stream channel 2 id 9 stage 7 expected 9 match 1"
        self.assertEqual(tool.STREAM.findall(line), [("9", "7", "9", "1")])
        self.assertEqual(tool.WATCH_MUSIC.findall(line), [line[5:]])
        streams = [
            {"stage": 7, "id": 9, "expected": 9, "match": True},
            {"stage": 7, "id": 10, "expected": 10, "match": False},
            {"stage": 7, "id": 11, "expected": 12, "match": True},
            {"stage": 6, "id": 8, "expected": 8, "match": True},
        ]
        self.assertEqual(tool.confirmed_stream_ids(streams, 7), [9])
        self.assertEqual(tool.confirmed_stream_ids(streams, 15), [])


if __name__ == "__main__":
    unittest.main()
