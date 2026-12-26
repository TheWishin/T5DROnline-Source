"""Extra settings pin the intended local player; no real process or network is used."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "launcher"))
import core


class OnlinePlayerSetting(unittest.TestCase):
    def test_extra_settings_reach_online_game_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.dict(os.environ, {key: folder for key in
                                 ("OPENRECOMP_HOME", "APPDATA", "LOCALAPPDATA", "T5_ONLINE_DIR")}):
                settings = core.Settings(str(Path(folder, "launcher.json")),
                                         shared=str(Path(folder, "shared")))
                exe = Path(folder, "t5dr.exe")
                exe.touch()
                for player in (1, 2):
                    with self.subTest(player=player):
                        settings["extra_env"] = f"# online player\nT5_NET_PADPORT = {player}\n"
                        self.assertEqual(settings.env_overrides()["T5_NET_PADPORT"], str(player))
                        game = core.GameRun(folder, settings)
                        def command(out, overrides):
                            self.assertEqual(overrides["T5_NET_PADPORT"], str(player))
                            return [str(exe)], dict(overrides), out
                        with mock.patch.object(core.run_game, "game_command", side_effect=command), \
                                mock.patch.object(core.run_game, "under_wine", return_value=False), \
                                mock.patch.object(core, "costume_env"), \
                                mock.patch.object(core.warmup, "pause_all"), \
                                mock.patch.object(core.threading, "Thread"), \
                                mock.patch.object(core.process_owner, "popen") as spawn:
                            spawn.return_value.pid = 123
                            self.assertEqual(game.start({"T5_NET_MODE": "host"}), 123)
                            self.assertEqual(spawn.call_args.kwargs["env"]["T5_NET_PADPORT"], str(player))

    def test_runtime_values_are_one_based_local_players(self):
        source = (ROOT / "src/netplay/local_pad.cpp").read_text(encoding="utf-8")
        # Guard the user-facing 1/2 explanation against a future zero-based policy change.
        self.assertIn('t5_env("T5_NET_PADPORT")', source)
        self.assertIn("return n - 1;", source)
        self.assertIn("n >= 1 && n <= lp::kPorts", source)

    def test_player_docs_explain_online_selection_and_both_fixed_players(self):
        for name in ("README.md", "docs/README.de.md", "docs/TROUBLESHOOTING.md"):
            with self.subTest(document=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn("T5_NET_PADPORT=1", text)
                self.assertIn("T5_NET_PADPORT=2", text)
                self.assertIn("device = none", text)
        german = (ROOT / "docs/README.de.md").read_text(encoding="utf-8")
        self.assertIn("### Zwei Spieler an einem PC", german)
        self.assertIn("Niemand sollte", german)
        self.assertNotIn("festgelegtes `[port1] device` bleibt der einzige", german)


if __name__ == "__main__":
    unittest.main()
