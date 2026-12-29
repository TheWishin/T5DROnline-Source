"""The actual Controls window keeps its options reachable at each display scale."""
import unittest
from unittest import mock

import test_controls_ui as tc
from t5lobby import theme


class ControlsScroll(tc.DialogBase):
    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        pass

    def setUp(self):
        super().setUp()
        self.root = tc.tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        original_scaling = self.root.tk.call("tk", "scaling")
        self.addCleanup(lambda: self.root.tk.call("tk", "scaling", original_scaling))

    def check_scale(self, scale):
        self.root.tk.call("tk", "scaling", 96 / 72 * scale / 100)
        theme.apply(self.root)
        keyboard = tc.FakePad(kind="keys1", key="keys1", name="Keyboard", vid=0, pid=0)
        d = self.open(tc.FakePad(), keyboard)
        d.editor.apply_players("keyboard")
        d._players_changed()
        d._choose("keys1")
        # Map at its real default dimensions, transparently, to test actual allocation rather than
        # requested label widths. A withdrawn transient parent otherwise keeps the dialog unmapped.
        d.top.transient("")
        self.root.attributes("-alpha", 0.0)
        self.root.deiconify()
        d.top.attributes("-alpha", 0.0)
        d.top.deiconify()
        d.top.update()
        d.top.update_idletasks()
        area = d.options_scroll
        area.refresh()
        self.assertGreater(area.canvas.winfo_height(), 1)
        self.assertIn(area.tag, d.socd_box.bindtags())
        self.assertIn(area.tag, d.directions_help.bindtags())
        area.scroll_to(10 ** 6)
        d.top.update_idletasks()
        self.assertAlmostEqual(area.canvas.yview()[1], 1.0)
        bottom = area.canvas.winfo_rooty() + area.canvas.winfo_height()
        help_bottom = d.directions_help.winfo_rooty() + d.directions_help.winfo_height()
        self.assertLessEqual(help_bottom, bottom + 1)
        hidden = area.canvas.winfo_rooty() - d.directions_help.winfo_rooty()
        if d.directions_help.winfo_height() > area.canvas.winfo_height():
            # A small screen at a large scale (1024x768 at 150 %: a GitHub runner) shows less than the whole text:
            # its first line must be one scroll away.
            area.scroll_to(area.canvas.canvasy(0) - hidden)
            d.top.update_idletasks()
            hidden = area.canvas.winfo_rooty() - d.directions_help.winfo_rooty()
            self.assertGreaterEqual(hidden, -area.canvas.winfo_height() // 2)
        self.assertLessEqual(hidden, 1)
        self.assertGreaterEqual(d.btn_save.winfo_rooty(), bottom)
        # The wheel reaches the same bottom from a nested label, and Tab focus reveals a control.
        area.scroll_to(0)
        d.directions_help.event_generate("<MouseWheel>", delta=-120 * 100)
        self.assertAlmostEqual(area.canvas.yview()[1], 1.0)
        area.scroll_to(0)
        d.socd_box.event_generate("<FocusIn>")
        d.top.update_idletasks()
        self.assertGreaterEqual(d.socd_box.winfo_rooty(), area.canvas.winfo_rooty())
        self.assertLessEqual(d.socd_box.winfo_rooty() + d.socd_box.winfo_height(), bottom)
        d.top.withdraw()

    def test_options_are_reachable_on_a_small_screen(self):
        for scale in (100, 125, 150):
            with self.subTest(scale=scale), \
                    mock.patch.object(tc.tk.Misc, "winfo_screenwidth", lambda widget: 1024), \
                    mock.patch.object(tc.tk.Misc, "winfo_screenheight", lambda widget: 768):
                self.check_scale(scale)

    def test_wheel_does_not_select_a_setup_or_change_any_non_scrolling_combobox(self):
        d = self.open(tc.FakePad())
        d.top.transient("")
        d.top.attributes("-alpha", 0.0)
        d.top.deiconify()
        d.top.update()
        before = d.editor.doc.render()
        setup = d.players_var.get()
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        for widget in descendants(d.top):
            if widget.winfo_class() != "TCombobox" or d.options_scroll.tag in widget.bindtags():
                continue
            value = widget.get()
            for delta in (-120, 120):
                widget.event_generate("<MouseWheel>", delta=delta)
                d.top.update()
                self.assertEqual(widget.get(), value)
                self.assertEqual(d.editor.doc.render(), before)
                self.assertEqual(d.players_var.get(), setup)


for _scale in (100, 125, 150):
    setattr(ControlsScroll, f"test_options_are_reachable_at_{_scale}",
            lambda self, scale=_scale: self.check_scale(scale))


if __name__ == "__main__":
    unittest.main()
