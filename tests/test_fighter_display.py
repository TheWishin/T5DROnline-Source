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


if __name__ == "__main__":
    unittest.main()
