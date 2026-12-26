"""Narrow fighter labels stay identifiable, with the full name available on hover."""
import os
from itertools import product
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lobby"))

from t5lobby import fighters, i18n

try:
    import tkinter as tk
    from t5lobby import theme
except ImportError:
    tk = None


class DisplayCodes(unittest.TestCase):
    def test_codes_do_not_change_asset_identifiers(self):
        table = fighters.Table()
        before = {row["key"]: row["code"] for row in table.fighters}
        for row in table.fighters:
            code = table.fighter_display_code(row["key"])
            self.assertEqual(len(code), 3, row["key"])
            self.assertEqual(code, code.upper(), row["key"])
            self.assertEqual(code, "CHR" if row["key"] == "christie" else row["code"].upper())
        self.assertEqual(before, {row["key"]: row["code"] for row in table.fighters})
        self.assertEqual(table.fighter("christie")["code"], "cha")

    def test_random_and_unknown_are_words(self):
        table = fighters.Table()
        self.addCleanup(i18n.set_language, "en")
        for lang in ("en", "de", "es", "fr", "pt-BR", "ja", "ko"):
            i18n.set_language(lang)
            self.assertEqual(table.fighter_display_code("random"), i18n.t("Random"))
        self.assertEqual(table.fighter_display_code("future_fighter"), "future_fighter")

    def test_virtual_desktop_uses_windows_bounds_and_tk_fallback(self):
        if tk is None:
            self.skipTest("no tkinter")
        widget = mock.Mock()
        for name, value in (("x", -1000), ("y", -500), ("width", 5000), ("height", 2500)):
            getattr(widget, "winfo_vroot" + name).return_value = value
        with mock.patch.object(theme.os, "name", "nt"), \
                mock.patch.object(theme.ctypes, "windll", create=True) as windll:
            windll.user32.GetSystemMetrics.side_effect = (-1920, -1080, 5760, 3240)
            self.assertEqual(theme._virtual_desktop(widget), (-1920, -1080, 5760, 3240))
            windll.user32.GetSystemMetrics.side_effect = (0, 0, 0, 0)
            self.assertEqual(theme._virtual_desktop(widget), (-1000, -500, 5000, 2500))


@unittest.skipIf(tk is None, "no tkinter")
class PortraitNames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = mock.patch.dict(os.environ, {"T5_UI_CACHE": "0", "T5_ONLINE_DIR": self.tmp.name,
                                               "OPENRECOMP_HOME": self.tmp.name,
                                               "APPDATA": self.tmp.name, "LOCALAPPDATA": self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(i18n.set_language, "en")
        self.roots = []
        self.addCleanup(self.close_roots)

    def close_roots(self):
        for root in reversed(self.roots):
            root.destroy()

    def portrait(self, language="en", scale=100, side=80):
        i18n.set_language(language)
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.roots.append(root)
        root.withdraw()
        root.tk.call("tk", "scaling", (96 / 72) * scale / 100)
        portrait = theme.Portrait(root, side=side)
        portrait.pack()
        root.update_idletasks()
        return root, portrait

    def test_all_fighters_and_random_in_seven_languages_at_three_scales(self):
        table = fighters.Table()
        for lang in ("en", "de", "es", "fr", "pt-BR", "ja", "ko"):
            for scale in (100, 125, 150):
                root, portrait = self.portrait(lang, scale)
                small = theme.Portrait(root, side=56)
                small.pack()
                portraits = (portrait, small)
                rows = table.fighters + [{"key": "random", "name": i18n.t("Random")}]
                for row, portrait in product(rows, portraits):
                    with self.subTest(language=lang, scale=scale, fighter=row["key"], side=portrait.side):
                        portrait.set(row["key"], row["name"])
                        root.update_idletasks()
                        label = portrait.find_withtag("name")
                        self.assertEqual(len(label), 1)
                        text = portrait.itemcget(label[0], "text")
                        original = row["name"].upper()
                        expected = original if theme.apply(root).fonts["caps"].measure(original) <= \
                            portrait.w - portrait.th.px(12) else table.fighter_display_code(row["key"])
                        if row["key"] == "random":
                            expected = original
                        self.assertEqual(text, expected)
                        self.assertNotIn("…", text)
                        self.assertNotIn("???", text)
                        self.assertEqual(portrait.full_name, row["name"])
                        left, top, right, bottom = portrait.bbox(label[0])
                        self.assertGreaterEqual(left, 0)
                        self.assertLessEqual(right, portrait.w)
                        self.assertGreaterEqual(top, portrait.side)
                        self.assertLessEqual(bottom, portrait.h)
                root.destroy()
                self.roots.remove(root)

    def test_full_name_tooltip_updates_and_closes(self):
        root, portrait = self.portrait()
        portrait.set("kazuya", "Kazuya")
        portrait._tooltip_show()
        self.assertIsNotNone(portrait._tooltip)
        label = portrait._tooltip.winfo_children()[0]
        self.assertEqual(label.cget("text"), "Kazuya")
        portrait.set("devil_jin", "Devil Jin")
        self.assertIsNone(portrait._tooltip)
        portrait._tooltip_schedule()
        self.assertIsNotNone(portrait._tooltip_after)
        portrait._tooltip_hide()
        self.assertIsNone(portrait._tooltip_after)
        portrait._tooltip_show()
        self.assertEqual(portrait._tooltip.winfo_children()[0].cget("text"), "Devil Jin")
        portrait.destroy()
        root.update_idletasks()
        self.assertIsNone(portrait._tooltip)

    def test_same_name_redraw_preserves_open_tooltip(self):
        root, portrait = self.portrait()
        portrait.set("kazuya", "Kazuya")
        portrait._tooltip_show()
        tooltip = portrait._tooltip
        portrait.set("kazuya", "Kazuya")
        root.update_idletasks()
        self.assertIs(portrait._tooltip, tooltip)
        self.assertTrue(tooltip.winfo_exists())

    def test_same_name_redraw_preserves_pending_tooltip(self):
        root, portrait = self.portrait()
        portrait.set("kazuya", "Kazuya")
        portrait._tooltip_schedule()
        pending = portrait._tooltip_after
        portrait.set("kazuya", "Kazuya")
        self.assertEqual(portrait._tooltip_after, pending)
        self.assertIn(pending, root.tk.call("after", "info"))
        portrait.set("jin", "Jin")
        self.assertIsNone(portrait._tooltip_after)
        self.assertNotIn(pending, root.tk.call("after", "info"))

    def test_tooltip_uses_virtual_desktop_including_negative_coordinates(self):
        root, portrait = self.portrait()
        portrait.set("kazuya", "Kazuya")
        desktop = (-1920, -1080, 5760, 3240)
        for x, y in ((2500, 300), (-1500, 300), (400, -700), (400, 300),
                     (3830, 2150), (-2000, -1200)):
            with self.subTest(x=x, y=y), \
                    mock.patch.object(theme, "_virtual_desktop", return_value=desktop), \
                    mock.patch.object(portrait, "winfo_rootx", return_value=x), \
                    mock.patch.object(portrait, "winfo_rooty", return_value=y):
                portrait._tooltip_show()
                root.update_idletasks()
                tip = portrait._tooltip
                expected_x = max(-1920, min(x, 3840 - tip.winfo_reqwidth()))
                expected_y = y + portrait.h + portrait.th.px(4)
                if expected_y + tip.winfo_reqheight() > 2160:
                    expected_y = y - tip.winfo_reqheight() - portrait.th.px(4)
                expected_y = max(-1080, min(expected_y, 2160 - tip.winfo_reqheight()))
                self.assertEqual(tip.winfo_rootx(), expected_x)
                self.assertEqual(tip.winfo_rooty(), expected_y)
                portrait._tooltip_hide()
if __name__ == "__main__":
    unittest.main()
