"""Linux and Steam Deck (1.2.9): play-on-linux.sh of this launcher, what the launcher does under Proton, the update's
folder there, and the Linux download, which holds exactly the zip's files. No Linux needed."""
import ctypes
import os
import sys
import tarfile
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, *sub) for sub in (("tools", "linux"), ("tools",), ("lobby",), ("launcher",))]

import core  # noqa: E402
import linux_archive  # noqa: E402
import package_release  # noqa: E402
import play_on_linux  # noqa: E402
import problem_report  # noqa: E402
import release_notes  # noqa: E402
import updater  # noqa: E402
from t5lobby import i18n  # noqa: E402

WINE = {"version": "11.0", "build": "", "host": "", "proton": "", "dlls": {}}


class Script(unittest.TestCase):
    def test_it_starts_this_launcher(self):
        text = play_on_linux.text("t5dr")
        self.assertNotIn(b"\r", text)
        for line in ("TITLE='T5DR Online'", "PROGRAM='python/pythonw.exe'", "ARGUMENTS=('@/launcher/t5dr_launcher.pyw')",
                     "NEEDS='d3d12'", "LOGS='logs'", "OPENED='linux-opened'"):
            self.assertIn("\n" + line + "\n", text.decode())
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "launcher", "t5dr_launcher.pyw")))


class Launcher(unittest.TestCase):
    def start(self, root, wine=WINE, fonts=None):
        calls = []
        with mock.patch.object(core.run_game, "under_wine", lambda: wine), \
                mock.patch.object(core, "wine_fonts", side_effect=fonts), \
                mock.patch.object(core, "linux_path", lambda path: "/home/pläyer/" + os.path.basename(path)):
            done = core.linux_start(root, run=lambda command, **kw: calls.append((command, kw["cwd"])))
        return done, calls

    def test_mark_and_execute_bit(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.start(root), (True, []))              # started without the script
            self.assertTrue(os.path.isfile(os.path.join(root, "logs", "linux-opened")))
            open(os.path.join(root, play_on_linux.NAME), "w").close()
            done, calls = self.start(root, fonts=OSError("registry"))
            self.assertEqual((done, calls), (True, [(["start.exe", "/unix", "/bin/chmod", "755",
                                                      "/home/pläyer/" + play_on_linux.NAME], root)]))

    def test_nothing_on_windows_and_no_stop_in_a_folder_that_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.start(root, wine=None), (False, []))
            self.assertEqual(os.listdir(root), [])
            open(os.path.join(root, "logs"), "w").close()               # no folder can be made there
            self.assertEqual(self.start(root), (True, []))

    def test_the_linux_name_is_wines_answer(self):
        kept, asked = ctypes.create_string_buffer("/home/pläyer/x y.sh".encode()), []

        def ask(path):
            asked.append(path)
            return ctypes.addressof(kept) if path.endswith(".sh") else None
        kernel = mock.Mock(wine_get_unix_file_name=mock.Mock(side_effect=ask))
        self.assertEqual(core.linux_path(os.path.join("here", "x y.sh"), kernel), "/home/pläyer/x y.sh")
        self.assertEqual(asked, [os.path.abspath(os.path.join("here", "x y.sh"))])
        self.assertIsNone(core.linux_path("nothing", kernel))
        self.assertIsNone(core.linux_path("x.sh", object()), "Windows has no such function")

    def test_arial_stands_in_for_segoe_ui(self):
        with mock.patch.object(i18n, "under_wine", lambda: True):
            self.assertEqual(i18n.ui_family(), "Arial")
            self.assertEqual(i18n.ui_family("Consolas"), "Consolas")
        with mock.patch.object(i18n, "under_wine", lambda: False):
            self.assertEqual(i18n.ui_family(), "Segoe UI")

    def test_the_report_has_the_start_scripts_log(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "logs"))
            with open(os.path.join(root, "logs", "linux-start.log"), "w") as f:
                f.write("tool: GE-Proton\n")
            ctx = problem_report.Context(os.path.join(root, "native"), root=root,
                                         launcher_log=os.path.join(root, "launcher.log"))
            groups = {g.key: g for g in problem_report.discover(ctx)}
            self.assertEqual([i.arcname for i in groups["launcher"].items], ["linux-start.log"])


class UpdateFolder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(tmp.name, "T5DR")
        os.makedirs(self.root)
        self.beside, self.inside = updater.stage_roots(self.root)
        self.assertEqual(self.beside, self.root + ".update")

    def test_beside_the_folder_when_files_can_move_there(self):
        for wine in (False, True):
            with self.subTest(wine=wine), mock.patch.object(updater, "_under_wine", lambda: wine):
                self.assertEqual(updater._new_stage_root(self.root), self.beside)
                self.assertEqual((os.listdir(self.beside), os.listdir(self.root)), ([], []))

    def test_inside_when_steam_made_the_folder_a_drive_of_its_own(self):
        moved = os.rename

        def rename(a, b):
            if os.path.dirname(b) == self.beside:
                raise OSError(18, "Cross-device link")
            moved(a, b)
        with mock.patch.object(updater, "_under_wine", lambda: True), mock.patch.object(updater.os, "rename", rename):
            self.assertEqual(updater._new_stage_root(self.root), self.inside)
        self.assertFalse(os.path.exists(self.beside))
        self.assertEqual((os.listdir(self.root), os.listdir(self.inside)), ([".update"], []))

    def test_windows_is_not_asked(self):
        with mock.patch.object(updater.os, "rename", side_effect=AssertionError("asked")):
            self.assertTrue(updater._same_drive(self.root, self.beside, wine=False))

    def test_the_update_brings_the_script(self):
        self.assertIn(play_on_linux.NAME, updater.PROGRAM_ITEMS)


class Package(unittest.TestCase):
    def make(self, folder):
        stage = os.path.join(folder, "T5DR-Online-9.9.9")
        os.makedirs(os.path.join(stage, "tools", "linux"))
        package_release.add_linux_start(stage)
        for name in ("README.txt", "tools/linux/play-on-linux.sh"):
            with open(os.path.join(stage, *name.split("/")), "wb") as f:
                f.write(b"text\r\n")
        package = os.path.join(folder, "T5DR-Online-9.9.9.zip")
        package_release.write_zip(stage, package, "T5DR-Online-9.9.9")
        return package

    def test_the_zip_marks_only_the_start_script(self):
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(self.make(folder)) as z:
            modes = {i.filename: (i.create_system, i.external_attr >> 16 & 0o777) for i in z.infolist()}
            self.assertEqual(modes["T5DR-Online-9.9.9/" + play_on_linux.NAME], (3, 0o755))
            self.assertNotEqual(modes["T5DR-Online-9.9.9/README.txt"][1], 0o755)
            self.assertEqual(z.read("T5DR-Online-9.9.9/" + play_on_linux.NAME), play_on_linux.text("t5dr"))

    def test_the_linux_file_is_the_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            package = self.make(folder)
            name = linux_archive.name_for(os.path.basename(package))
            self.assertEqual(name, "T5DR-Online-9.9.9-Linux-x64.tar.gz")
            archive = os.path.join(folder, name)
            linux_archive.make(package, archive)
            linux_archive.check(package, archive)
            with tarfile.open(archive) as tar:
                modes = {m.name: m.mode for m in tar.getmembers() if m.isfile()}
            self.assertEqual([n for n, m in modes.items() if m & 0o100], ["T5DR-Online-9.9.9/" + play_on_linux.NAME])
            with open(archive, "rb") as f:
                data = bytearray(f.read())
            data[len(data) // 2] ^= 1
            with open(archive, "wb") as f:
                f.write(data)
            with self.assertRaises(ValueError):
                linux_archive.check(package, archive)

    def test_the_notes_name_the_linux_file_when_there_is_one(self):
        zip_line, linux_line = "a" * 64 + "  T5DR-Online-9.9.9.zip\n", "b" * 64 + "  T5DR-Online-9.9.9-Linux-x64.tar.gz\n"
        both = release_notes.footer("9.9.9", None, zip_line + linux_line, "", None)
        self.assertIn("play-on-linux.sh", both)
        self.assertIn("| SHA-256 | `" + "a" * 64 + "` |", both)
        self.assertIn("| SHA-256, Linux file | `" + "b" * 64 + "` |", both)
        self.assertNotIn("inux", release_notes.footer("9.9.9", None, zip_line, "", None))


if __name__ == "__main__":
    unittest.main()
