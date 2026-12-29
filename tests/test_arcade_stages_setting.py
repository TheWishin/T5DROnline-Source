"""The offline Arcade stage preference: default, persistence, launch filtering and translated checkbox."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from helpers import ROOT

for part in ("launcher", "lobby"):
    sys.path.insert(0, os.path.join(ROOT, part))

import core
import problem_report
import profile_pic
from t5lobby import i18n


class ArcadeSetting(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="t5dr-arcade-setting-")
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.path = os.path.join(self.folder, "launcher.json")
        self.settings = core.Settings.__new__(core.Settings)
        dict.__init__(self.settings, core.DEFAULTS)
        self.settings.path = self.path
        self.env = mock.patch.dict(os.environ, {"T5_SETTINGS_DIR": os.path.join(self.folder, "shared")})
        self.env.start()
        self.addCleanup(self.env.stop)

    def start_env(self, extra=None):
        seen = {}

        def capture(out, env):
            seen.update(env)
            raise FileNotFoundError("capture before process creation")

        with mock.patch.object(core.run_game, "game_command", capture):
            with self.assertRaises(FileNotFoundError):
                core.GameRun(self.folder, self.settings).start(extra)
        return seen

    def test_default_off_including_old_settings(self):
        self.assertIs(core.DEFAULTS["arcade_t5_stages"], False)
        self.assertNotIn("T5_ARCADE_T5_STAGES", self.settings.env_overrides())
        with open(self.path, "w", encoding="utf-8") as stream:
            json.dump({"display": "window1080"}, stream)
        self.assertFalse(core.Settings(self.path)["arcade_t5_stages"])
        with open(self.path, "w", encoding="utf-8") as stream:
            json.dump({"arcade_t5_stages": "false"}, stream)
        self.assertIs(core.Settings(self.path)["arcade_t5_stages"], False)

    def test_preference_round_trip_and_offline_launch(self):
        self.settings["arcade_t5_stages"] = True
        self.settings.save()
        self.settings = core.Settings(self.path)
        self.assertTrue(self.settings["arcade_t5_stages"])
        self.assertEqual(self.start_env().get("T5_ARCADE_T5_STAGES"), "1")
        self.settings["arcade_t5_stages"] = False
        self.assertNotIn("T5_ARCADE_T5_STAGES", self.start_env())

    def test_online_direct_fight_and_replay_starts_clear_the_switch(self):
        self.settings["arcade_t5_stages"] = True
        blockers = {"T5_CTL_DIR": "session", "T5_NET_MODE": "host", "T5_FIGHT": "1,2,20,3",
                    "T5_FIGHT_FILE": "fight.txt", "T5_REPLAY_FILE": "match.t5r", "T5_REPLAY_LIVE": "1"}
        for name, value in blockers.items():
            with self.subTest(name=name):
                self.assertIsNone(self.start_env({name: value}).get("T5_ARCADE_T5_STAGES"))
        self.assertIsNone(self.start_env({"T5_NET_MODE": "replay"}).get("T5_ARCADE_T5_STAGES"))

    def test_inherited_blockers_and_switch_are_removed(self):
        for name in core.ARCADE_BLOCK_ENV:
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: "1", "T5_ARCADE_T5_STAGES": "1"}):
                self.assertIsNone(self.start_env().get("T5_ARCADE_T5_STAGES"))

    def test_extra_settings_cannot_enable_it_for_a_replay(self):
        self.settings["extra_env"] = "T5_ARCADE_T5_STAGES=1\nT5_REPLAY_FILE=match.t5r"
        self.assertIsNone(self.start_env().get("T5_ARCADE_T5_STAGES"))

    def test_hidden_profile_picture_game_clears_it(self):
        self.assertIn("T5_ARCADE_T5_STAGES", profile_pic.game_env("1,2,20,3", "save", "pic"))
        self.assertIsNone(profile_pic.game_env("1,2,20,3", "save", "pic")["T5_ARCADE_T5_STAGES"])

    def test_problem_report_records_preference(self):
        self.assertIn("arcade_t5_stages", problem_report.SETTING_KEYS)
        lines = problem_report.settings_lines({"arcade_t5_stages": True})
        self.assertIn("Arcade Mode with the Tekken 5 stages (offline): yes", lines)

    def test_label_in_every_language(self):
        label = "Arcade Mode with the Tekken 5 stages"
        for language in i18n.LANGUAGES:
            if language == "en":
                continue
            with self.subTest(language=language):
                translated = i18n.catalog(language).get(label)
                self.assertTrue(translated)
                self.assertNotEqual(translated, label)


if __name__ == "__main__":
    unittest.main()
