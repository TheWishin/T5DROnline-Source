"""Review regressions: complete usable blocks and temporary first-player keys."""
import os
import random
import sys
import tempfile
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
sys.path.insert(0, os.path.join(ROOT, "lobby"))
import controls_keyboard as ck
from controls_edit import ControlsEditor, DeviceRef, SCOPE_KIND, Line
from t5lobby import padmap


FORBIDDEN = {"ESC", "F2", "F3", "F10", "F11", "VK_5B", "VK_5C"} | {
    f"F{i}" for i in range(13, 25)}


def section(editor, kind):
    return ck._text(ck._section(editor.doc, kind))


class KeyboardReviewTest(unittest.TestCase):
    def assert_usable(self, editor, generated):
        table = editor.controls().table(generated)
        directions = tuple(table.sources_exactly(padmap.target_mask(target))[0]
                           for target in ck.DIRECTION_TARGETS)
        self.assertIn(directions, ck.DIRECTION_BLOCKS)
        attacks = tuple(table.sources_exactly(padmap.target_mask(str(target)))[0]
                        for target in range(1, 5))
        self.assertIn(attacks, ck.ATTACK_BLOCKS)
        self.assertFalse(set(directions).intersection(attacks))
        sources = {source for source, _mask in table.binds}
        self.assertFalse(sources.intersection(FORBIDDEN))
        self.assertFalse(editor.shared_keyboard_keys())

    def test_builtin_classic_returns_after_each_other_setup_and_reopen(self):
        # Make routing explicit first so the test isolates layout restoration.
        for mode, player in (("one", 0), ("mixed", 0), ("mixed", 1), ("controllers", 0)):
            with self.subTest(mode=mode, keyboard_player=player):
                editor = ControlsEditor("; hand-written settings\n[extension]\nstrange = preserved\n")
                editor.apply_players("one")
                original = section(editor, padmap.KEYS1)
                expected = editor.controls().table(padmap.KEYS1).binds[:]
                editor.apply_players("keyboard")
                self.assertTrue(ck.has_restore(editor))
                self.assertIn(ck.BACKUP_PREFIX, editor.doc.render())
                self.assertEqual(editor.controls().table(padmap.KEYS1).mask_of("U"),
                                 padmap.target_mask("1"))
                with tempfile.TemporaryDirectory(dir=os.path.join(ROOT, "build")) as folder:
                    editor.save(os.path.join(folder, "controls.ini"))
                    editor = ControlsEditor.load(editor.path)
                    self.assertEqual(editor.detect_players(), ("keyboard", 0))
                    editor.apply_players(mode, player)
                self.assertEqual(section(editor, padmap.KEYS1), original)
                self.assertEqual(editor.controls().table(padmap.KEYS1).binds, expected)
                self.assertNotIn(ck.BACKUP_PREFIX, editor.doc.render())

    def test_existing_comments_unknown_lines_and_empty_preset_restore_exactly(self):
        originals = (
            "[ keys1 ] ; custom heading\r\n; keep this comment\r\nfuture = unchanged  ; unknown\r\n\r\n",
            "[keys1]\r\npreset = none ; cleared by owner\r\nSTART = ; intentionally empty\r\nunknown = yes\r\n",
        )
        for original in originals:
            with self.subTest(original=original):
                editor = ControlsEditor("[general]\r\nkeyboard=1\r\nkeyboard2=off\r\n" + original +
                                        "[extension]\r\nvalue = keep\r\n")
                editor.apply_players("keyboard")
                self.assertTrue(ck.has_restore(editor))
                editor = ControlsEditor(editor.doc.render())
                editor.apply_players("one")
                self.assertEqual(section(editor, padmap.KEYS1), original)

    def test_user_key_change_after_generating_is_kept_even_after_reopen(self):
        editor = ControlsEditor("")
        editor.apply_players("keyboard")
        editor.bind(DeviceRef(padmap.KEYS1, 0, 0, 0), SCOPE_KIND, "1", ["C"])
        changed = editor.controls().table(padmap.KEYS1).binds[:]
        editor = ControlsEditor(editor.doc.render())
        self.assertFalse(ck.has_restore(editor))
        editor.apply_players("one")
        self.assertEqual(editor.controls().table(padmap.KEYS1).binds, changed)
        self.assertNotIn(ck.BACKUP_PREFIX, editor.doc.render())

    def test_user_clearing_every_key_is_also_an_edit_to_keep(self):
        editor = ControlsEditor("")
        editor.apply_players("keyboard")
        editor.doc.remove_lines(editor._managed_indices(padmap.KEYS1))
        editor.doc.set_value(padmap.KEYS1, "preset", "none")
        editor._touch()
        editor = ControlsEditor(editor.doc.render())
        editor.apply_players("one")
        self.assertFalse(editor.controls().table(padmap.KEYS1).binds)
        self.assertEqual(editor.doc.get(padmap.KEYS1, "preset"), "none")
        self.assertNotIn(ck.BACKUP_PREFIX, editor.doc.render())

    def test_new_unknown_lines_survive_temporary_layout_restoration(self):
        editor = ControlsEditor("[keys1]\nfuture = original\n")
        editor.apply_players("keyboard")
        editor.doc.add_kv("keys1", "another_future", "keep me")
        editor.doc.lines.insert(editor.doc.find_section("keys1") + 1,
                                Line("comment", "; newly added comment", editor.doc.nl, "keys1"))
        editor._touch()
        editor.apply_players("one")
        self.assertIn("another_future = keep me", editor.doc.render())
        self.assertIn("future = original", editor.doc.render())
        self.assertIn("; newly added comment", editor.doc.render())
        self.assertEqual(editor.controls().table(padmap.KEYS1).mask_of("A"), padmap.target_mask("1"))

    def test_inline_comment_added_to_generated_preset_survives_restoration(self):
        editor = ControlsEditor("")
        editor.apply_players("keyboard")
        index = next(i for i in editor.doc.kv_indices(padmap.KEYS1)
                     if editor.doc.lines[i].key.lower() == "preset")
        editor.doc.lines[index].post = " ; keep this newly written comment"
        editor.doc.lines[index].rebuild()
        editor._touch()
        editor = ControlsEditor(editor.doc.render())
        editor.apply_players("one")
        self.assertIn("; keep this newly written comment", editor.doc.render())
        self.assertEqual(editor.controls().table(padmap.KEYS1).mask_of("A"), padmap.target_mask("1"))

    def test_classic_rebind_uses_whole_free_blocks_instead_of_function_keys(self):
        for kind in padmap.KEYS:
            with self.subTest(kind=kind):
                editor = ControlsEditor(f"[{kind}]\n1 = F ; single rebind\n")
                before = editor.controls().table(kind).binds[:]
                editor.apply_players("keyboard")
                other = padmap.KEYS2 if kind == padmap.KEYS1 else padmap.KEYS1
                self.assertEqual(editor.controls().table(kind).binds, before)
                self.assert_usable(editor, other)
                self.assertFalse(any(source.startswith("F") and source[1:].isdigit()
                                     for source, _mask in editor.controls().table(other).binds))

    def test_property_standard_layouts_random_rebind_both_players_and_roundtrip(self):
        rng = random.Random(126)
        for preset in padmap.KEY_PRESETS:
            for kind in padmap.KEYS:
                for target in ("1", "START", "L2", "UP"):
                    source = rng.choice(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["COMMA", "NUM7", "F5"])
                    with self.subTest(preset=preset, kept_player=kind, target=target, source=source):
                        text = f"[{kind}]\npreset = {preset}\n{target} = {source} ; random rebind\n"
                        editor = ControlsEditor(text)
                        editor.apply_players("one")
                        before = editor.controls().table(kind).binds[:]
                        original = section(editor, kind)
                        editor.apply_players("keyboard")
                        other = padmap.KEYS2 if kind == padmap.KEYS1 else padmap.KEYS1
                        self.assertEqual(editor.controls().table(kind).binds, before)
                        self.assert_usable(editor, other)
                        for mode in ("one", "mixed", "controllers"):
                            reopened = ControlsEditor(editor.doc.render())
                            reopened.apply_players(mode)
                            self.assertEqual(reopened.controls().table(kind).binds, before)
                            # No own line or comment is changed by routing.
                            self.assertIn(text.rstrip("\n"), reopened.doc.render())
                            if kind == padmap.KEYS1:
                                self.assertEqual(section(reopened, kind), original)

    def test_comment_backup_does_not_control_setup_detection(self):
        editor = ControlsEditor("")
        editor.apply_players("keyboard")
        editor.doc.lines = [line for line in editor.doc.lines if not line.text.startswith(ck.BACKUP_PREFIX)]
        editor._touch()
        self.assertEqual(editor.detect_players(), ("keyboard", 0))

    def test_reentering_keyboard_reuses_the_standard_pair_and_restores_again(self):
        editor = ControlsEditor("")
        for _visit in range(3):
            editor.apply_players("keyboard")
            self.assertFalse(editor.shared_keyboard_keys())
            self.assertEqual(editor.doc.get(padmap.KEYS1, "preset"), "tekken")
            self.assertEqual(editor.doc.get(padmap.KEYS2, "preset"), "numpad")
            self.assertTrue(ck.has_restore(editor))
            editor = ControlsEditor(editor.doc.render())
            editor.apply_players("one")
            self.assertEqual(editor.controls().table(padmap.KEYS1).mask_of("A"), padmap.target_mask("1"))
            self.assertIsNone(section(editor, padmap.KEYS1))

    def test_no_direction_block_fails_atomically(self):
        # Each supported movement block is occupied; never scatter directions or
        # bind them to function keys as a fallback.
        used = " ".join(block[0] for block in ck.DIRECTION_BLOCKS)
        editor = ControlsEditor(f"[keys1]\npreset=none\n1={used}\n")
        before = editor.doc.render()
        with self.assertRaisesRegex(ValueError, "direction block"):
            editor.apply_players("keyboard")
        self.assertEqual(editor.doc.render(), before)

    def test_function_keys_are_last_resort_and_only_the_allowed_six(self):
        # Leave exactly one movement and one attack block plus function keys.
        directions = ck.DIRECTION_BLOCKS[0]
        attacks = ck.ATTACK_BLOCKS[0]
        used = set(key for row in ck.LETTER_ROWS for key in row) | set(ck.NUMPAD_REST)
        used.difference_update(attacks)
        # Four nearby letters are needed as well: eight remaining bindings need
        # two ordinary keys and all six allowed function keys.
        used.difference_update(("Q", "E"))
        _preset, layout = ck.independent_layout(used)
        functions = [source for _target, source in layout if source.startswith("F") and source[1:].isdigit()]
        self.assertEqual(functions, list(ck.LAST_RESORT))
        self.assertEqual(tuple(source for _target, source in layout[:4]), directions)


if __name__ == "__main__":
    unittest.main()
