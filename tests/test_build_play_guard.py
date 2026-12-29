"""A build blocks every launcher game start and disables PLAY until any build outcome. No processes or Tk."""
import importlib.machinery
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "launcher"), str(ROOT / "lobby")]
TEXT = "A build is running. Wait until it has finished, then start the game."


class Button:
    def __init__(self):
        self.values = {}

    def configure(self, **values):
        self.values.update(values)


class Settings(dict):
    out_dir = "unused-build-guard-output"

    def env_overrides(self):
        return {}


class BuildPlayGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loader = importlib.machinery.SourceFileLoader(
            "build_guard_launcher", str(ROOT / "launcher/t5dr_launcher.pyw"))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        cls.launcher = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.launcher)

    def setUp(self):
        self.app = types.SimpleNamespace(
            readonly=False, build=None, game=None,
            settings=Settings(pkg="fake.pkg", rap="fake.rap", gpu_build_warning=False),
            status=mock.Mock(), error=mock.Mock(), detail=mock.Mock(),
            play_btn=Button(), stop_btn=Button(), build_btn=Button(), cancel_btn=Button(),
            log=mock.Mock(), progress={}, step_state={}, cur_step=None,
            force_var=mock.Mock(get=lambda: False), lowprio_var=mock.Mock(get=lambda: True),
            game_state=lambda: {"ok": True}, play=mock.Mock(), build_from_play=mock.Mock(),
            refresh_inputs=mock.Mock(), _paint_step=mock.Mock(), _show_skip_btn=mock.Mock(),
            refresh_rank_art=mock.Mock(), refresh_game_state=mock.Mock(),
            save_settings=mock.Mock(), _pic_stop=mock.Mock(),
            _replay_folder_status=lambda: ("", None), _hwnd=lambda: None,
            _playtime_start=mock.Mock(), power_saving_text=lambda: (False, ""))
        self.app.error.get.return_value = ""
        for name in ("start_build", "_build_finished", "_update_play_buttons", "start_game"):
            setattr(self.app, name, types.MethodType(getattr(self.launcher.App, name), self.app))
        for obj, name, kw in ((self.launcher, "t", {"side_effect": lambda text, **values: text.format(**values)}),
                              (self.launcher.core, "log", {}),
                              (self.launcher.core.warmup, "start", {"return_value": False})):
            patch = mock.patch.object(obj, name, **kw)
            patch.start()
            self.addCleanup(patch.stop)

    def test_build_blocks_game_before_settings_or_process_start(self):
        self.app.build = object()
        with mock.patch.object(self.launcher.core, "GameRun") as game_run:
            self.assertIsNone(self.app.start_game({"T5_NETPLAY": "1"}))
        game_run.assert_not_called()
        self.app.save_settings.assert_not_called()
        self.app.status.set.assert_called_once_with(TEXT)

    def test_play_button_before_during_and_after_every_build_outcome(self):
        for code in (0, 1, -1):
            with self.subTest(exit_code=code):
                self.app._update_play_buttons()
                self.assertEqual(self.app.play_btn.values["state"], "normal")
                with mock.patch.object(self.launcher.core, "BuildRun") as build_run:
                    self.app.start_build()
                    self.assertIs(self.app.build, build_run.return_value)
                    self.assertEqual(self.app.play_btn.values["state"], "disabled")
                    self.app._build_finished(code)
                self.assertIsNone(self.app.build)
                # The async game-state refresh has not run: PLAY must already be enabled again.
                self.assertEqual(self.app.play_btn.values["state"], "normal")

    def test_build_start_failure_restores_play(self):
        during_start = []

        def fail_start():
            during_start.append(self.app.play_btn.values["state"])
            raise OSError("synthetic build start failure")

        self.app._update_play_buttons()
        with mock.patch.object(self.launcher.core, "BuildRun") as build_run:
            build_run.return_value.start.side_effect = fail_start
            self.app.start_build()
        self.assertEqual(during_start, ["disabled"])
        self.assertIsNone(self.app.build)
        self.assertEqual(self.app.play_btn.values["state"], "normal")


if __name__ == "__main__":
    unittest.main()
