"""Local-player setups: runtime parser routing, hand-edited files and preservation."""
import os
import sys
import tempfile
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
sys.path.insert(0, os.path.join(ROOT, "lobby"))
from controls_edit import ControlsEditor, PLAYER_SETUPS
from t5lobby import padmap, padnav


class PlayersTest(unittest.TestCase):
    def pads(self, ed, kind=padmap.XINPUT):
        devices = [padnav.Device(kind, "pad0", "First pad", 0, 0, 0, frozenset()),
                   padnav.Device(kind, "pad1", "Second pad", 0, 0, 1, frozenset())]
        return padmap.PortMap(ed.controls()).update(devices)

    def test_all_choices_and_swap_round_trip(self):
        for mode, _title in PLAYER_SETUPS:
            for player in (0, 1) if mode == "mixed" else (0,):
                with self.subTest(mode=mode, player=player):
                    ed = ControlsEditor("")
                    self.assertEqual(ed.apply_players(mode, player), (mode, player))
                    fresh = ControlsEditor(ed.doc.render())
                    self.assertEqual(fresh.detect_players(), (mode, player))
                    self.assertEqual(fresh.doc.get("general", "min_ports"), "1" if mode == "one" else "2")
                    before = fresh.doc.render()
                    fresh.apply_players(mode, player)
                    self.assertEqual(fresh.doc.render(), before)
                    c = fresh.controls()
                    want = {"one": (0, -1), "mixed": (player, -1),
                            "keyboard": (0, 1), "controllers": (0, -1)}[mode]
                    self.assertEqual((c.keyboard_port(padmap.KEYS1), c.keyboard_port(padmap.KEYS2)), want)
                    for kind in (padmap.XINPUT, padmap.DINPUT):
                        ports = self.pads(fresh, kind)
                        self.assertEqual(ports["pad0"], {"one": 0, "mixed": 1 - player,
                                                      "keyboard": 2, "controllers": 0}[mode])
                        if mode == "controllers":
                            self.assertEqual(ports["pad1"], 1)

    def test_default_and_documented_default_read_as_one_player(self):
        self.assertEqual(ControlsEditor("").detect_players(), ("one", 0))
        with open(os.path.join(ROOT, "docs", "controls.ini"), encoding="latin-1") as f:
            self.assertEqual(ControlsEditor(f.read()).detect_players(), ("one", 0))

    def test_default_two_keyboard_layouts_do_not_share_any_physical_key(self):
        ed = ControlsEditor("")
        ed.apply_players("keyboard")
        self.assertFalse(ed.shared_keyboard_keys())
        c = ed.controls()
        for kind, start, select in ((padmap.KEYS1, "ENTER", "BACKSPACE"),
                                    (padmap.KEYS2, "NUMADD", "NUMSUB")):
            table = c.table(kind)
            self.assertEqual(table.mask_of(start), padmap.target_mask("START"))
            self.assertEqual(table.mask_of(select), padmap.target_mask("SELECT"))
        self.assertEqual(c.table(padmap.KEYS1).mask_of("U"), padmap.target_mask("1"))
        self.assertEqual(c.table(padmap.KEYS2).mask_of("NUM4"), padmap.target_mask("1"))

    def test_existing_keys_preserved_and_new_keys_avoid_their_clashes(self):
        for first in (True, False):
            kind = padmap.KEYS1 if first else padmap.KEYS2
            text = f"[{kind}]\npreset = classic\nSTART = F5\n; my bindings\n"
            ed = ControlsEditor(text)
            before = ed.controls().table(kind).binds[:]
            ed.apply_players("keyboard")
            self.assertEqual(ed.controls().table(kind).binds, before)
            self.assertIn(text, ed.doc.render())
            self.assertFalse(ed.shared_keyboard_keys())
            self.assertTrue(any(kind in note for note in ed.notes))

    def test_two_existing_overlapping_sets_are_kept_with_explicit_warning(self):
        text = "[keys1]\npreset = tekken\n[ keys2 ]\npreset = tekken\nSTART = RETURN\n"
        ed = ControlsEditor(text)
        before = {kind: ed.controls().table(kind).binds[:] for kind in padmap.KEYS}
        ed.apply_players("keyboard")
        for kind in padmap.KEYS:
            self.assertEqual(ed.controls().table(kind).binds, before[kind])
        self.assertIn("ENTER", ed.shared_keyboard_keys())
        self.assertTrue(any("share these keys" in note for note in ed.notes))

    def test_generated_clash_replacements_avoid_game_shortcuts(self):
        # Both presets use the arrows/numpad: replacing many keys must skip F11 (fullscreen).
        ed = ControlsEditor("[keys1]\npreset=numpad\n")
        original = ed.controls().table(padmap.KEYS1).binds[:]
        ed.apply_players("keyboard")
        self.assertEqual(ed.controls().table(padmap.KEYS1).binds, original)
        generated = {source for source, _mask in ed.controls().table(padmap.KEYS2).binds}
        self.assertFalse(generated.intersection({"ESC", "F2", "F3", "F11"}))
        self.assertFalse(ed.shared_keyboard_keys())

    def test_foreign_lines_comments_and_newlines_survive_all_choices(self):
        foreign = "; foreign comment\r\n[extension]\r\nfoo = bar  ; keep exact\r\n\r\n"
        text = foreign + "[general]\r\n  keyboard  = 7  ; side\r\nsocd = last\r\n" \
               "[port1]\r\ndevice = dinput:FFFF:1234 ; pad\r\nstick = dpad\r\n" \
               "[keys1]\r\npreset = tekken\r\n1 = C ; custom attack\r\n"
        for mode, _title in PLAYER_SETUPS:
            ed = ControlsEditor(text)
            ed.apply_players(mode)
            rendered = ed.doc.render()
            self.assertTrue(rendered.startswith(foreign))
            for line in ("socd = last\r\n", "stick = dpad\r\n", "1 = C ; custom attack\r\n"):
                self.assertIn(line, rendered)
            self.assertIn("; side", rendered)
            self.assertIn("; pad", rendered)
            ed.revert()
            self.assertEqual(ed.doc.render(), text)
            self.assertFalse(ed.dirty)

    def test_custom_routing_is_reported_without_modifying_file(self):
        for text in ("[general]\nkeyboard = 3\n", "[port1]\ndevice = xinput:0\n",
                     "[keys2]\npreset=numpad\n", "[general]\nxinput=off\n",
                     "[port7]\ndevice=dinput:FFFF:FFFF\n", "[general]\nmin_ports=3\n"):
            ed = ControlsEditor(text)
            self.assertEqual(ed.detect_players(), ("custom", 0))
            self.assertEqual(ed.doc.render(), text)

    def test_duplicate_routing_and_preset_lines_keep_every_comment(self):
        text = "[general]\r\nkeyboard = 7 ; first keyboard\r\nkeyboard = 4 ; active keyboard\r\n" \
               "min_ports = 3 # first minimum\r\nmin_ports = 7 # active minimum\r\n" \
               "[port1]\r\ndevice = xinput:0 ; first device\r\ndevice = dinput ; active device\r\n" \
               "[keys1]\r\npreset = classic ; first preset\r\npreset = none ; active preset\r\n" \
               "START = ; first cleared start\r\nSTART = ; active cleared start\r\n"
        for mode, _title in PLAYER_SETUPS:
            with self.subTest(mode=mode):
                ed = ControlsEditor(text)
                ed.apply_players(mode)
                rendered = ed.doc.render()
                for line in text.splitlines():
                    if "first " in line or "cleared start" in line:
                        self.assertIn(line + "\r\n", rendered)
                    elif ";" in line or "#" in line:
                        comment = line[line.index(";"):] if ";" in line else line[line.index("#"):]
                        self.assertIn(comment + "\r\n", rendered)
                self.assertEqual(ed.detect_players(), (mode, 0))
                ed.revert()
                self.assertEqual(ed.doc.render(), text)

    def test_changing_modes_keeps_inactive_keyboard_bindings_for_later(self):
        ed = ControlsEditor("[keys1]\npreset=tekken\n1=C\n[keys2]\npreset=numpad\nSTART=F10\n")
        before = {kind: ed.controls().table(kind).binds[:] for kind in padmap.KEYS}
        for mode in ("controllers", "one", "mixed", "keyboard"):
            ed.apply_players(mode)
            for kind in padmap.KEYS:
                self.assertEqual(ed.controls().table(kind).binds, before[kind])

    def test_explicitly_empty_keyboard_set_can_be_enabled(self):
        ed = ControlsEditor("[keys2]\npreset=none\nSTART= ; cleared before\n1=\n")
        ed.apply_players("keyboard")
        self.assertEqual(ed.controls().table(padmap.KEYS2).mask_of("NUMADD"), padmap.target_mask("START"))
        self.assertEqual(ed.controls().table(padmap.KEYS2).mask_of("NUM4"), padmap.target_mask("1"))
        self.assertIn("START= ; cleared before", ed.doc.render())

    def test_disabled_input_providers_are_enabled_for_controllers(self):
        for mode in ("one", "mixed", "controllers"):
            ed = ControlsEditor("[general]\nxinput=off\ndinput=off\nhid=off\n")
            ed.apply_players(mode)
            c = ed.controls()
            self.assertTrue(c.use_xinput and c.use_dinput and c.use_hid)
            self.assertEqual(ed.detect_players()[0], mode)
        ed = ControlsEditor("[general]\nxinput=off\ndinput=off\nhid=off\n")
        ed.apply_players("keyboard")
        self.assertFalse(ed.controls().use_xinput or ed.controls().use_dinput or ed.controls().use_hid)
        self.assertEqual(ed.detect_players(), ("keyboard", 0))

    def test_save_load_and_undo_follow_the_normal_editor_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "controls.ini")
            ed = ControlsEditor.load(path)
            ed.apply_players("keyboard")
            ed.save()
            self.assertEqual(ControlsEditor.load(path).detect_players(), ("keyboard", 0))
            saved = ed.doc.render()
            ed.apply_players("controllers")
            ed.revert()
            self.assertEqual(ed.doc.render(), saved)

    def test_invalid_choice_is_atomic(self):
        ed = ControlsEditor("; original\n")
        for mode, player in (("unknown", 0), ("mixed", 3)):
            with self.assertRaises(ValueError):
                ed.apply_players(mode, player)
            self.assertEqual(ed.doc.render(), "; original\n")


if __name__ == "__main__":
    unittest.main()
