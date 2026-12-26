"""Player-facing regression cases from the local two-player review."""
import unittest

import test_controls_ui as tc
from t5lobby import padmap, padnav


class ControlsReview(tc.DialogBase):
    def keyboard(self):
        return padnav.KeyboardSource(get_state=lambda vk: 0)

    def select_setup(self, mode):
        self.dlg.players_var.set(dict(tc.ce.PLAYER_SETUPS)[mode])
        self.dlg._on_players()

    def test_empty_rows_never_describe_the_selected_controller(self):
        d = self.open(tc.xpad())
        d._live({'xinput:0': frozenset({'A'})})
        for iid, key in d._rows.items():
            if key is None:
                self.assertEqual(d.tv_players.set(iid, 'state'), '')
                self.assertEqual(d.tv_players.set(iid, 'lamp'), '')

    def test_keyboard_hint_tracks_setup_immediately_without_waiting_for_scan(self):
        d = self.open(self.keyboard())
        self.assertEqual(d.pad_note.cget('text'), '')
        self.assertNotIn('missing:keys2', d._rows)
        self.select_setup('mixed')
        self.assertIn('Second keyboard player:', d.pad_note.cget('text'))
        self.select_setup('keyboard')
        self.assertEqual(d.pad_note.cget('text'), '')
        self.assertNotIn('missing:keys2', d._rows)
        self.run_for(2)
        self.assertEqual(d.pad_note.cget('text'), '')
        self.select_setup('one')
        self.assertEqual(d.pad_note.cget('text'), '')

    def test_keyboard_setup_describes_actual_tables_and_restore(self):
        d = self.open(self.keyboard())
        self.select_setup('keyboard')
        text = d.players_text.get()
        for phrase in ('W A S D', 'U I J K', 'arrow keys', 'number pad 4 5 1 2',
                       'Num Lock on', 'One player gives you your old keys back.',
                       'Controllers are not used', 'Online only one of you can play',
                       'Leave the other one alone during an online match.'):
            self.assertIn(phrase, text)
        self.assertNotIn('T5_NET_PADPORT', text)
        dev = tc.ce.DeviceRef(padmap.KEYS1, 0, 0, 0)
        d.editor.bind(dev, tc.ce.SCOPE_KIND, '1', ['F'])
        d._refresh_all()
        self.assertIn('F I J K', d.players_text.get())
        self.assertNotIn('U I J K', d.players_text.get())

    def test_unused_controllers_include_extra_players_and_held_buttons(self):
        pad = tc.xpad()
        d = self.open(pad, self.keyboard())
        self.select_setup('keyboard')
        self.run_for(2)
        self.assertEqual(d.portmap.port[pad.key], 2)
        d._live({pad.key: frozenset({'A'})})
        row = next(iid for iid, key in d._rows.items() if key == pad.key)
        self.assertEqual(d.tv_players.set(row, 'state'), 'not used in this setup')

    def test_disabled_providers_are_explained_and_do_not_change_setup(self):
        d = self.open(self.keyboard(), ini='[general]\nxinput = 0\ndinput = 0\nhid = 0\n')
        self.assertEqual(d.players_var.get(), 'One player')
        for phrase in ('Xbox controllers', 'DirectInput controllers', 'PlayStation controllers read directly',
                       'xinput = 1 in controls.ini', 'dinput = 1 in controls.ini', 'hid = 1 in controls.ini'):
            self.assertIn(phrase, d.players_text.get())
        self.select_setup('mixed')
        self.assertIn('Online only one of you can play', d.players_text.get())
        self.assertFalse(d.editor.controls().use_xinput)

    def test_player_text_and_keyboard_rows_have_no_internal_section_names(self):
        d = self.open(self.keyboard())
        for mode, _ in tc.ce.PLAYER_SETUPS:
            self.select_setup(mode)
            self.run_for(2)
            for text in [d.players_text.get(), d.pad_note.cget('text')] + [
                    d.tv_players.set(iid, 'device') for iid in d._rows]:
                self.assertNotRegex(text, r'\[keys[12]\]|\[general\]|\bport\b')
        self.assertEqual(d._device_text(tc.FakePad(kind='keys1', key='keys1')), 'Keyboard')

    def test_no_free_direction_group_keeps_file_and_selection_with_help(self):
        d = self.open(self.keyboard(), ini='[keys1]\n1 = W\n2 = I\n3 = T\n4 = NUM8\n')
        before = d.editor.doc.render()
        self.select_setup('keyboard')
        self.assertEqual(d.editor.doc.render(), before)
        self.assertEqual(d.players_var.get(), 'One player')
        self.assertIn('There is no free group of keyboard keys.', d.status_var.get())

    def test_generated_keycaps_and_restored_layout_have_plain_names(self):
        d = self.open(self.keyboard())
        self.select_setup('keyboard')
        text = d.players_text.get()
        self.assertIn('number pad +', text)
        self.assertIn('number pad -', text)
        self.assertNotIn('NUMADD', text)
        self.assertNotIn('NUMSUB', text)
        self.assertEqual(d._key_names(['SEMICOLON', 'LBRACKET']), '; [')
        self.select_setup('one')
        self.assertIn('arrow keys and A S Z X', d.players_text.get())


if __name__ == '__main__':
    unittest.main()
