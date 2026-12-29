"""Provider choices, device pins and controller profiles survive the player setup menu."""
import os
import sys
import unittest

from helpers import ROOT
sys.path.insert(0, os.path.join(ROOT, "launcher"))
sys.path.insert(0, os.path.join(ROOT, "lobby"))
from controls_edit import ControlsEditor, DeviceRef
from t5lobby import padmap


class PlayersRoutingReviewTest(unittest.TestCase):
    def test_setup_detection_ignores_every_provider_combination(self):
        for bits in range(8):
            for mode in ("one", "controllers", "mixed", "keyboard"):
                text = "[general]\n" + "".join(
                    f"{name} = {int(bool(bits & (1 << n)))} ; my choice\n"
                    for n, name in enumerate(("xinput", "dinput", "hid")))
                ed = ControlsEditor(text)
                ed.apply_players(mode)
                self.assertEqual(ed.detect_players(), (mode, 0))
                self.assertEqual(ControlsEditor(ed.doc.render()).detect_players(), (mode, 0))
                for line in text.splitlines()[1:]:
                    self.assertIn(line + "\n", ed.doc.render())

    def test_setup_detection_uses_explicit_routes_even_after_clearing_keys(self):
        for mode in ("one", "mixed", "controllers", "keyboard"):
            ed = ControlsEditor("")
            ed.apply_players(mode)
            for kind in (padmap.KEYS1, padmap.KEYS2):
                ed.doc.set_value(kind, "preset", "none")
                ed.doc.remove_lines([i for i in ed.doc.kv_indices(kind)
                                     if padmap.target_mask(ed.doc.lines[i].key)])
            ed._touch()
            self.assertEqual(ed.detect_players(), (mode, 0))

    def test_named_pin_is_a_controller_and_stays_in_one_and_two_controllers(self):
        for pin in ("dinput:Hori", "dinput:0F0D:00EE", "xinput:0"):
            for mode in ("one", "controllers"):
                text = "[port1]\ndevice = " + pin + " ; my stick\n"
                ed = ControlsEditor(text)
                self.assertEqual(ed.detect_players(), ("one", 0))
                ed.apply_players(mode)
                self.assertEqual(ed.pinned(0), pin)
                self.assertIn("; my stick", ed.doc.render())
                self.assertEqual(ed.detect_players(), (mode, 0))

    def test_named_pin_moves_with_mixed_controller_and_swap(self):
        for pin in ("dinput:Hori", "xinput:0"):
            ed = ControlsEditor("[port1]\ndevice = " + pin + " ; my stick\n")
            ed.apply_players("mixed", 0)
            self.assertEqual((ed.pinned(0), ed.pinned(1)), ("none", pin))
            self.assertEqual(ed.detect_players(), ("mixed", 0))
            ed.apply_players("mixed", 1)
            self.assertEqual((ed.pinned(0), ed.pinned(1)), (pin, "none"))
            self.assertEqual(ed.detect_players(), ("mixed", 1))
            ed.apply_players("controllers")
            self.assertEqual((ed.pinned(0), ed.pinned(1)), (pin, "auto"))

    def test_controller_pinned_to_second_player_is_not_discarded(self):
        original = "[port2]\ndevice = dinput:Hori ; my stick\nsocd = last\n"
        for mode in ("one", "controllers"):
            ed = ControlsEditor(original)
            ed.apply_players(mode)
            self.assertEqual(ed.pinned(1), "dinput:Hori")
        ed = ControlsEditor(original)
        ed.apply_players("mixed", 0)
        self.assertEqual(ed.pinned(1), "dinput:Hori")
        self.assertEqual(ed.socd_of(1), "last")
        ed.apply_players("one")
        self.assertEqual(ed.doc.render(), original)

    def test_named_pins_survive_saved_keyboard_reservation(self):
        ed = ControlsEditor("[port1]\ndevice = dinput:Hori ; my pin\n")
        ed.apply_players("keyboard")
        reopened = ControlsEditor(ed.doc.render())
        self.assertEqual(reopened.detect_players(), ("keyboard", 0))
        reopened.apply_players("mixed", 0)
        self.assertEqual(reopened.pinned(1), "dinput:Hori")
        self.assertIn("; my pin", reopened.doc.render())

    def test_mixed_keeps_both_named_pins_across_saves_swaps_and_keyboard(self):
        for modes in ((("mixed", 0),), (("mixed", 1), ("mixed", 0)),
                      (("mixed", 0), ("keyboard", 0), ("mixed", 1))):
            ed = ControlsEditor("[port1]\ndevice=xinput:0\n[port2]\ndevice=dinput:Hori\nsocd=last\n")
            for mode, player in modes:
                ed.apply_players(mode, player)
                ed = ControlsEditor(ed.doc.render())
                if mode == "mixed":
                    self.assertEqual(ed.pinned(1 - player), "xinput:0")
                    self.assertEqual(ed.pinned(player), "none")
            ed.apply_players("controllers")
            self.assertEqual((ed.pinned(0), ed.pinned(1)), ("xinput:0", "dinput:Hori"))
            self.assertEqual(ed.socd_of(1), "last")
            self.assertNotIn("launcher controller pins", ed.doc.render())

    def test_extra_pin_is_released_and_the_player_is_told(self):
        ed = ControlsEditor("[port3]\ndevice = xinput:0 ; stolen stick\n[port4]\ndevice=dinput:Hori\n")
        ed.apply_players("controllers")
        self.assertEqual((ed.pinned(2), ed.pinned(3)), ("auto", "auto"))
        self.assertEqual(len(ed.notes), 2)
        self.assertTrue(any("player 3" in note for note in ed.notes))
        self.assertTrue(any("player 4" in note for note in ed.notes))
        self.assertTrue(all("port" not in note and "[" not in note for note in ed.notes))
        self.assertIn("; stolen stick", ed.doc.render())

    def test_unused_reservations_on_later_players_do_not_steal_controllers(self):
        ed = ControlsEditor("[port3]\ndevice = none ; intentionally unused\n")
        self.assertEqual(ed.detect_players(), ("one", 0))
        ed.apply_players("one")
        self.assertEqual(ed.pinned(2), "none")
        self.assertFalse(ed.notes)

    @staticmethod
    def rich():
        return ("; owner header\r\n[general]\r\nkeyboard = 2 ; keyboard side\r\n"
                "keyboard2 = off\r\nmin_ports = 2\r\nsocd = neutral\r\n"
                "[ Port1 ] ; first profile\r\ndevice = dinput:Hori ; pin\r\n"
                "; stick options\r\nstick = dpad\r\nsocd = last\r\nmacros = tekken\r\n"
                "future_option = keep me ; unknown\r\n\r\n"
                "[port1.xinput] ; xbox buttons\r\npreset = standard\r\n1 = Y ; punch\r\n2 = X\r\n"
                "[port1.dinput]\r\n1 = B4\r\n[port1.dinput.0F0D:00EE]\r\n2 = B2 ; model\r\n"
                "[port2]\r\ndevice = none ; keyboard reservation\r\nstick = analog\r\nsocd = off\r\n"
                "[port2.xinput]\r\n1 = A\r\n[extension]\r\nfoo = bar ; untouched\r\n")

    def test_complete_controller_profile_moves_and_round_trips_exactly(self):
        original = self.rich()
        ed = ControlsEditor(original)
        self.assertEqual(ed.detect_players(), ("mixed", 1))
        ed.apply_players("mixed", 0)
        self.assertEqual(ed.stick_of(1), "dpad")
        self.assertEqual(ed.socd_of(1), "last")
        self.assertEqual(ed.doc.get("port2", "macros"), "tekken")
        self.assertEqual(ed.doc.get("port2", "future_option"), "keep me")
        self.assertEqual(ed.stick_of(0), "analog")
        self.assertEqual(ed.socd_of(0), "off")
        self.assertEqual(ed.doc.get("port2.xinput", "1"), "Y")
        self.assertEqual(ed.doc.get("port2.dinput", "1"), "B4")
        self.assertEqual(ed.doc.get("port2.dinput.0F0D:00EE", "2"), "B2")
        self.assertIn("[ Port2 ] ; first profile\r\n", ed.doc.render())
        self.assertIn("[port2.xinput] ; xbox buttons\r\n", ed.doc.render())
        ed.apply_players("mixed", 1)
        self.assertEqual(ed.doc.render(), original)

    def test_rich_profiles_move_back_after_reload(self):
        original = self.rich()
        ed = ControlsEditor(original)
        ed.apply_players("mixed", 0)
        ed = ControlsEditor(ed.doc.render())
        ed.apply_players("mixed", 1)
        self.assertEqual(ed.doc.render(), original)

    def test_one_player_profile_round_trip_restores_missing_routing_lines(self):
        original = "[port1]\n; my settings\nstick = dpad\nsocd = last\n[port1.xinput]\n1 = Y\n"
        ed = ControlsEditor(original)
        ed.apply_players("mixed", 0)
        self.assertEqual(ed.stick_of(1), "dpad")
        ed.apply_players("one")
        self.assertEqual(ed.doc.render(), original)

    def test_intervening_player_edits_are_never_discarded_by_round_trip(self):
        ed = ControlsEditor(self.rich())
        ed.apply_players("mixed", 0)
        ed.doc.set_value("port2", "socd", "up")
        ed._touch()
        ed.apply_players("mixed", 1)
        self.assertEqual(ed.socd_of(0), "up")

    def test_keyboard_does_not_inherit_controller_socd_on_transition(self):
        ed = ControlsEditor("[port1]\nstick = dpad\nsocd = last\n[port1.xinput]\n1 = Y\n")
        ed.apply_players("mixed", 0)
        self.assertEqual(ed.socd_of(0), "neutral")
        self.assertEqual(ed.socd_of(1), "last")
        dev = DeviceRef(padmap.XINPUT, 1, 0, 0)
        self.assertEqual(ed.sources(dev, "1"), ["Y"])


if __name__ == "__main__":
    unittest.main()
