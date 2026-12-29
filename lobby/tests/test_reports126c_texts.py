"""Player-facing ranked selection and ticket delay; no game, process or server."""
import json
import os
import tempfile
import types
import unittest
from unittest import mock

import util  # noqa: F401
from t5lobby import fighters, i18n, tk_views
from t5lobby.handover import MatchTicket
from t5lobby.match_driver import MatchDriver


class Reports126cTextsTest(unittest.TestCase):
    def setUp(self):
        i18n.set_language("en")

    def test_select_explains_launcher_fighters_only_without_ingame_pick(self):
        with tempfile.TemporaryDirectory() as folder:
            driver = MatchDriver(types.SimpleNamespace(), lambda env: self.fail("no launch"), folder)
            driver.ticket = object()
            driver.status_path = os.path.join(folder, "state.json")
            with open(driver.status_path, "w", encoding="utf-8") as stream:
                json.dump({"state": "select", "match": 1}, stream)
            with mock.patch.object(driver, "game_running", return_value=True), \
                    mock.patch.object(driver, "status") as status:
                for fight in ({}, {"pick": 0}, {"pick": 30}):
                    driver.game_state = None
                    driver.match_ev = {"fight": fight}
                    driver._watch_state()
                    expected = ("Character select..." if fight.get("pick") else
                                "Character select: the fighters come from the launcher, nothing to pick in the game...")
                    self.assertEqual(status.call_args.args, (expected,))

    def search(self, key="jin", name="Jin", costume=2, takes=True, mode="ranked"):
        view = tk_views.OnlineView.__new__(tk_views.OnlineView)
        view.tab = types.SimpleNamespace(
            cfg={"last_search": mode, "costumes": {key: costume}},
            strict_var=mock.Mock(get=lambda: True), _char_key=lambda: key,
            char_var=mock.Mock(get=lambda: name), client=types.SimpleNamespace(costume_ok=lambda: takes))
        for attr in ("search_pill", "search_title", "search_rules", "search_queue"):
            setattr(view, attr, mock.Mock())
        view.queue_counts = None
        view._update_elapsed = mock.Mock()
        view._update_search()
        return view.search_rules.configure.call_args.kwargs["text"]

    def test_ranked_search_names_the_same_costume_as_the_fighter_button(self):
        self.assertIn("You play Jin, costume 3: chosen here, not in the game.", self.search())
        self.assertIn("You play Ling Xiaoyu, costume 4: chosen here, not in the game.",
                      self.search("xiaoyu", "Ling Xiaoyu", 4))
        self.assertNotIn("You play", self.search(takes=False))
        self.assertNotIn("You play", self.search(mode="quick"))

    def test_random_search_has_its_own_sentence_without_a_costume_number(self):
        rules = self.search(fighters.RANDOM, "Random")
        self.assertIn("You play a random fighter: chosen here, not in the game.", rules)
        self.assertNotIn("costume", rules)

    def test_summary_uses_the_tickets_fixed_delay_including_zero_then_falls_back(self):
        ticket = MatchTicket("m1", "host", 0, 50001, ("127.0.0.1", 50002), "direct", 31.0, 2.0, 10,
                             opponent={"name": "Bob"}, input_delay=0)
        for fixed, expected in ((0, 0), (2, 2), (None, 10)):
            ticket.input_delay = fixed
            self.assertEqual(ticket.summary(), f"Bob -- direct connection, ping 31 ms, input delay {expected}")


if __name__ == "__main__":
    unittest.main()
