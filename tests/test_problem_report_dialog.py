"""Known build stops and empty-note sending in the real Tk report dialog (no network)."""
import os
import sys
import types
import unittest
from unittest import mock

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
from test_problem_report import fake_context, put  # noqa: E402
from test_report_send import FakeSender  # noqa: E402

try:
    import tkinter as tk
    import problem_report_ui as report_ui
except ImportError:  # pragma: no cover
    tk = None


@unittest.skipIf(tk is None, "no tkinter")
class KnownStopWindow(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f"no display: {e}")
        self.root.withdraw()
        self.temp = __import__("tempfile").TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ctx = fake_context(self.temp.name, build_exit=0)
        self.mode = mock.patch.dict(os.environ, {"RECOMPLAUNCHER_DATA": ""})
        self.mode.start()
        self.addCleanup(self.mode.stop)

    def tearDown(self):
        self.root.destroy()
        self.root = None
        __import__("gc").collect()

    def dialog(self, sender=None):
        return report_ui.ReportDialog(self.root, lambda: self.ctx,
                                      os.path.join(self.temp.name, "reports"), sender=sender, visible=False)

    def stop(self, kind="missing_license", needs_note=True):
        return types.SimpleNamespace(kind=kind, headline="This is not a defect of T5DR Online.",
                                     messages=("Choose your license file (.rap) first.",),
                                     values={}, needs_note=needs_note)

    def test_real_missing_license_shows_box_above_note(self):
        put(os.path.join(self.ctx.out_dir, "build.log"),
            "# T5DR Online build log, 2026-12-29 11:20:00, Python 3.12.10\n# python build_game.py\n"
            "ERROR: Choose your license file (.rap) first.\n# exit code 1\n")
        dlg = self.dialog(FakeSender())
        self.assertEqual(dlg.known_stop.kind, "missing_license")
        self.assertEqual(dlg.hint_box.winfo_manager(), "grid")
        self.assertLess(int(dlg.hint_box.grid_info()["row"]), int(dlg.note.grid_info()["row"]))
        self.assertIn("This is not a defect", dlg.hint_box.winfo_children()[0].cget("text"))

    def test_no_known_stop_has_no_box(self):
        dlg = self.dialog(FakeSender())
        self.assertIsNone(dlg.known_stop)
        self.assertIsNone(dlg.hint_box)

    def test_missing_invalid_and_unsupported_require_note_on_every_press(self):
        for kind in ("missing_files", "missing_package", "missing_license", "invalid_license", "unsupported_game"):
            with self.subTest(kind=kind), mock.patch.object(report_ui.report, "known_stop", return_value=self.stop(kind)):
                dlg = self.dialog(FakeSender())
                dlg.note.insert("1.0", " \n ")
                with mock.patch.object(report_ui, "_send_work") as send, mock.patch.object(dlg.note, "focus_set") as focus:
                    dlg.send()
                    dlg.send()
                    send.assert_not_called()
                    self.assertEqual(focus.call_count, 2)
                    self.assertIn("Please describe what happened", dlg.status_var.get())
                    self.assertEqual(str(dlg.send_btn.cget("state")), "normal")
                dlg.close()

    def test_known_stop_sends_after_note(self):
        with mock.patch.object(report_ui.report, "known_stop", return_value=self.stop()):
            dlg = self.dialog(FakeSender())
        with mock.patch.object(report_ui.threading, "Thread") as thread:
            dlg.send()
            thread.assert_not_called()
            dlg.note.insert("1.0", "I selected my license, but the launcher still asks for it.")
            dlg.send()
            thread.assert_called_once()
            self.assertIn("I selected my license", thread.call_args.kwargs["args"][3])

    def test_unknown_stop_first_empty_press_prompts_second_sends(self):
        dlg = self.dialog(FakeSender())
        with mock.patch.object(report_ui.threading, "Thread") as thread, mock.patch.object(dlg.note, "focus_set") as focus:
            dlg.send()
            self.assertEqual(dlg.status_var.get(),
                             "Please write one sentence about what happened, in any language. "
                             "Press Send again to send it without.")
            thread.assert_not_called()
            focus.assert_called_once()
            dlg.send()
            thread.assert_called_once()
            self.assertEqual(thread.call_args.kwargs["args"][3], "")

    def test_unknown_stop_note_after_prompt_sends(self):
        dlg = self.dialog(FakeSender())
        with mock.patch.object(report_ui.threading, "Thread") as thread:
            dlg.send()
            dlg.note.insert("1.0", "Black screen after the intro.")
            dlg.send()
            thread.assert_called_once()

    def test_connection_stop_can_send_without_note(self):
        with mock.patch.object(report_ui.report, "known_stop", return_value=self.stop("key_download", False)):
            dlg = self.dialog(FakeSender())
        with mock.patch.object(report_ui.threading, "Thread") as thread:
            dlg.send()
            thread.assert_called_once()

    def test_saving_known_stop_never_needs_note(self):
        with mock.patch.object(report_ui.report, "known_stop", return_value=self.stop()):
            dlg = self.dialog(FakeSender())
        with mock.patch.object(report_ui.threading, "Thread") as thread:
            dlg.save()
            thread.assert_called_once()
            self.assertIs(thread.call_args.kwargs["target"], report_ui._work)
            self.assertEqual(thread.call_args.kwargs["args"][3], "")

    def test_without_sender_send_keeps_saving_without_note(self):
        with mock.patch.object(report_ui.report, "known_stop", return_value=self.stop()):
            dlg = self.dialog()
        self.assertFalse(dlg.send_btn.winfo_manager())
        with mock.patch.object(report_ui.threading, "Thread") as thread:
            dlg.send()
            thread.assert_called_once()
            self.assertIs(thread.call_args.kwargs["target"], report_ui._work)

    def test_recomplauncher_preserves_one_press_empty_send(self):
        with mock.patch.dict(os.environ, {"RECOMPLAUNCHER_DATA": self.temp.name}):
            dlg = self.dialog(FakeSender())
            self.assertIsNone(dlg.hint_box)
            with mock.patch.object(report_ui.threading, "Thread") as thread:
                dlg.send()
                thread.assert_called_once()

    def test_return_in_note_still_adds_newline(self):
        dlg = self.dialog(FakeSender())
        with mock.patch.object(dlg, "send") as send:
            self.assertIsNone(dlg._enter(types.SimpleNamespace(widget=dlg.note)))
            send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
