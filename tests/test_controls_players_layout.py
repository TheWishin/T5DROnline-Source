"""Local-player choices in every launcher language at 100/125/150 percent scale."""
import gc
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import test_controls_ui as tc
import i18n_layout
from t5lobby import i18n, theme, padmap


class PlayersLayout(unittest.TestCase):
    def check_screen(self, language, scale):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {
                'OPENRECOMP_HOME': folder, 'APPDATA': folder, 'LOCALAPPDATA': folder,
                'T5_ONLINE_DIR': folder, 'T5_UI_CACHE': '0'}):
            i18n.set_language(language)
            i18n.clear_missing()
            try:
                root = tc.tk.Tk()
            except tc.tk.TclError as error:
                self.skipTest(str(error))
            root.withdraw()
            original_scaling = root.tk.call('tk', 'scaling')
            root.tk.call('tk', 'scaling', 96 / 72 * scale / 100)
            theme.apply(root)
            pads = [tc.xpad(), tc.FakePad(padmap.XINPUT, 'xinput:1', 'Pad 2', 0, 0, 1),
                    tc.FakePad(kind='keys1', key='keys1', name=i18n.t('Keyboard'), vid=0, pid=0),
                    tc.FakePad(kind='keys2', key='keys2', name=i18n.t('Keyboard, second player'), vid=0, pid=0)]
            dialog = None
            try:
                dialog = tc.cu.ControlsDialog(root, tc.FakeSettings(folder), sources=pads,
                    foreground=lambda: True, clock=tc.Clock(), thread=False, ask=lambda *a: True)
                dialog.top.withdraw()
                dialog.poller.step(dialog.poller.clock())
                dialog.pump()
                for mode, title in tc.ce.PLAYER_SETUPS:
                    with self.subTest(mode=mode):
                        before = dialog.editor.doc.render()
                        dialog.editor.saved_text = before
                        dialog.players_var.set(i18n.t(title))
                        dialog._on_players()
                        self.assertEqual(dialog.editor.detect_players(), (mode, 0))
                        self.assertEqual(dialog.players_var.get(), i18n.t(title))
                        self.assertNotRegex(dialog.players_text.get(), r'\[keys[12]\]|\[general\]|\bport\b')
                        if mode in ('one', 'keyboard'):
                            self.assertEqual(dialog.pad_note.cget('text'), '')
                        if mode == 'keyboard':
                            self.assertIn('W A S D', dialog.players_text.get())
                            self.assertIn(i18n.t('arrow keys'), dialog.players_text.get())
                            self.assertIn(i18n.t('Controllers are not used in this setup.'), dialog.players_text.get())
                        dialog.top.update_idletasks()
                        cuts = i18n_layout.problems(dialog.top)
                        self.assertEqual(cuts, [], (language, scale, mode, cuts))
                        self.assertEqual(i18n_layout.scroll_problems(dialog.options_scroll), [])
                        dialog.options_scroll.scroll_to(10 ** 6)
                        self.assertGreaterEqual(dialog.options_scroll.canvas.yview()[1], .999)
                        dialog.options_scroll.scroll_to(0)
                        self.assertLessEqual(dialog.top.winfo_reqwidth(), dialog.px(1040))
                        # Each row corresponds to the effective routing, including disabled devices.
                        for row, key in dialog._rows.items():
                            if key is None:
                                continue
                            port = dialog.portmap.port.get(key, -1)
                            shown = dialog.tv_players.item(row, 'values')[1]
                            self.assertEqual(shown, i18n.t('Player {n}', n=port + 1) if port >= 0 else '-')
                        if mode == 'mixed':
                            dialog._swap_players()
                            self.assertEqual(dialog.editor.detect_players(), ('mixed', 1))
                            dialog.top.update_idletasks()
                            self.assertEqual(i18n_layout.problems(dialog.top), [])
                        dialog.editor.revert()
                        dialog._players_changed()
                        self.assertEqual(dialog.editor.doc.render(), before)
                # A nonstandard file stays Custom until the player explicitly chooses a setup.
                dialog.editor.assign_keyboard('keys1', 3)
                dialog._players_changed()
                self.assertEqual(dialog.players_var.get(), i18n.t('Custom'))
                self.assertEqual(str(dialog.btn_swap.cget('state')), 'disabled')
                self.assertEqual(i18n.missing(), [])
            finally:
                if dialog is not None:
                    dialog.editor.saved_text = dialog.editor.doc.render()
                    dialog.close()
                root.tk.call('tk', 'scaling', original_scaling)
                root.destroy()
                dialog = root = None
                gc.collect()
                i18n.set_language('en')


def make_case(language, scale):
    def case(self):
        self.check_screen(language, scale)
    return case


for language in i18n.LANGUAGES:
    for scale in (100, 125, 150):
        setattr(PlayersLayout, 'test_' + language.replace('-', '_') + '_' + str(scale), make_case(language, scale))


if __name__ == '__main__':
    unittest.main()
