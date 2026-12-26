"""Vibration is an explicit persisted choice; no game or controller is started."""
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "launcher"))
sys.path.insert(0, str(ROOT / "tests"))
import core


class VibrationSettingTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "build/rumble-launcher/tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "launcher.json"

    def settings(self, **values):
        self.path.write_text(json.dumps(dict(replays=False, **values)), encoding="utf-8")
        return core.Settings(str(self.path))

    def test_new_and_upgraded_settings_default_to_auto(self):
        self.assertEqual(core.Settings(str(self.path))["controller_vibration"], "auto")
        self.assertEqual(self.settings(mute=True)["controller_vibration"], "auto")

    def test_invalid_saved_choices_are_auto(self):
        for bad in (None, True, False, 0, 1, [], {}, "on", "Normal", ""):
            with self.subTest(value=bad):
                self.assertEqual(self.settings(controller_vibration=bad)["controller_vibration"], "auto")

    def test_choices_survive_save_and_reach_game_environment(self):
        for choice, value in (("auto", "0"), ("off", "0"), ("weak", "weak"), ("normal", "normal")):
            with self.subTest(choice=choice):
                settings = self.settings(controller_vibration=choice)
                settings.save()
                loaded = core.Settings(str(self.path))
                self.assertEqual(loaded["controller_vibration"], choice)
                env = loaded.env_overrides()
                self.assertEqual(env["PS3_CONTROLLER_VIBRATION"], value)
                with mock.patch.dict(os.environ, {"PS3_CONTROLLER_VIBRATION": "normal"}):
                    _cmd, game_env, _cwd = core.run_game.game_command(self.tmp.name, env)
                self.assertEqual(game_env["PS3_CONTROLLER_VIBRATION"], value)

    def test_explicit_choice_overrides_extra_environment_in_any_case(self):
        for choice, value in (("auto", "0"), ("off", "0"), ("weak", "weak"), ("normal", "normal")):
            with self.subTest(choice=choice):
                env = self.settings(controller_vibration=choice,
                                    extra_env="ps3_controller_vibration=normal\nPS3_CONTROLLER_VIBRATION=weak").env_overrides()
                self.assertEqual(env["PS3_CONTROLLER_VIBRATION"], value)
                if core.IS_WIN:
                    self.assertEqual([k for k in env if k.upper() == "PS3_CONTROLLER_VIBRATION"],
                                     ["PS3_CONTROLLER_VIBRATION"])

    def test_choice_is_shared_between_installs(self):
        shared = Path(self.tmp.name) / "shared"
        first = core.Settings(str(self.path), shared=str(shared))
        first["controller_vibration"] = "weak"
        first.save()
        second = core.Settings(str(Path(self.tmp.name) / "second.json"), shared=str(shared))
        self.assertEqual(second["controller_vibration"], "weak")

    def test_auto_resolves_after_identifying_each_game_edition(self):
        for program in core.build_game.PROGRAMS.values():
            with self.subTest(program=program["key"]):
                expected = "normal" if program["key"].startswith("eu_online") else "0"
                settings = self.settings(extra_env="PS3_CONTROLLER_VIBRATION=weak")
                with mock.patch.object(core, "game_program", return_value=program):
                    self.assertEqual(settings.env_overrides()["PS3_CONTROLLER_VIBRATION"], expected)
                self.assertEqual(settings.env_overrides(program)["PS3_CONTROLLER_VIBRATION"], expected)
                for choice, level in (("off", "0"), ("weak", "weak"), ("normal", "normal")):
                    settings["controller_vibration"] = choice
                    self.assertEqual(settings.env_overrides(program)["PS3_CONTROLLER_VIBRATION"], level)

    def test_game_start_enforces_resolved_choice_after_extra_environment(self):
        program = next(p for p in core.build_game.PROGRAMS.values() if p["key"] == "eu_online")
        settings = self.settings()
        game = core.GameRun(self.tmp.name, settings)
        captured = {}

        def game_command(out, env):
            captured.update(env)
            return [sys.executable], env, out

        with mock.patch.object(core, "game_program", return_value=program), \
                mock.patch.object(core, "costume_env"), \
                mock.patch.object(core.run_game, "game_command", side_effect=game_command), \
                mock.patch.object(core.run_game, "under_wine", return_value=None), \
                mock.patch.object(core.warmup, "pause_all", return_value=None), \
                mock.patch.object(core.process_owner, "popen", side_effect=OSError("test stops before launch")):
            with self.assertRaises(OSError):
                game.start(extra_env={"PS3_CONTROLLER_VIBRATION": "0"})
        self.assertEqual(captured["PS3_CONTROLLER_VIBRATION"], "normal")

    def test_problem_report_includes_choice_effective_level_game_and_environment(self):
        import problem_report
        settings = self.settings(controller_vibration="weak")
        lines = problem_report.settings_lines(settings, {"controller_vibration": core.VIBRATION_MODES},
                                               settings.env_overrides(), vibration_game={"key": "us"})
        self.assertIn("Controller vibration: Weak [weak]; weak for US Online", lines)
        self.assertIn("PS3_CONTROLLER_VIBRATION=weak", "\n".join(lines))
        settings["controller_vibration"] = "auto"
        for key, edition, expected in (("us", "US Online", "off"), ("eu", "EU 01.00", "off"),
                                        ("eu_online", "EU Online", "normal"),
                                        ("eu_online200", "EU Online", "normal")):
            program = {"key": key}
            lines = problem_report.settings_lines(settings, {"controller_vibration": core.VIBRATION_MODES},
                                                  settings.env_overrides(program), vibration_game=program)
            self.assertIn(f"Controller vibration: Auto [auto]; {expected} for {edition}", lines)

    def test_standalone_report_resolves_legacy_auto_for_installed_game(self):
        import problem_report
        self.settings(mute=True)  # An older settings file has no vibration choice.
        program = {"key": "eu_online"}
        captured = {}

        def build(ctx, *_args):
            captured["lines"] = ctx.settings_lines
            return SimpleNamespace(path="report.zip", zip_size=0, members=[], skipped=[])

        with mock.patch.object(core, "game_program", return_value=program), \
                mock.patch.object(problem_report, "build", side_effect=build), \
                mock.patch.object(problem_report, "build_info_for", return_value={}), \
                mock.patch("builtins.print"):
            self.assertEqual(problem_report.main(["--out", self.tmp.name, "--root", self.tmp.name,
                                                  "--dest-dir", self.tmp.name]), 0)
        self.assertIn("Controller vibration: Auto [auto]; normal for EU Online", captured["lines"])


if __name__ == "__main__":
    unittest.main()
