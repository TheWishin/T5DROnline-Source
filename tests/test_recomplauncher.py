"""Offline RecompLauncher protocol drill. For a packaged Windows run, set
T5_RECL_OLD_ZIP and T5_RECL_NEW_ZIP to local release archives. T5_RECL_SCHEMA
selects the local format-1 schema (jsonschema). No game or account required.
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
import zipfile

from helpers import ROOT, fake_bytes, load_tool

sys.path.insert(0, os.path.join(ROOT, "lobby"))
sys.path.insert(0, os.path.join(ROOT, "launcher"))
import core  # noqa: E402
import controls_edit  # noqa: E402
import problem_report  # noqa: E402
from t5lobby import process_owner  # noqa: E402

SOURCE = Path(ROOT)
MANIFEST = "recomplauncher.json"
OLD, NEW = (os.environ.get(f"T5_RECL_{side}_ZIP") for side in ("OLD", "NEW"))
US = "UP0700-NPUB30009_00-UPDATE0000010000"
EU = "EP9000-NPEA00019_00-TEKKENRETAIL0000"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def put(path, value=b"sample"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value)
    return path


def header(content_id):
    return b"\x7fPKG\x80\0\0\1".ljust(48, b"\0") + content_id.encode().ljust(144, b"\0")


def overlay(archive, root, previous=()):
    # Remove obsolete release files, never the player's whole tree.
    with zipfile.ZipFile(archive) as z:
        names = {name.split("/", 1)[1]: name for name in z.namelist() if not name.endswith("/")}
        for obsolete in set(previous) - names.keys():
            (root / obsolete).unlink(missing_ok=True)
        for rel, name in names.items():
            target = (root / rel).resolve()
            if not target.is_relative_to(root):
                raise ValueError(rel)
            put(target, z.read(name))
        return names


# Keep the real parser, step journal, VFS links, build ID and launcher detection.
STAND_IN = r'''
from pathlib import Path
PROGRAMS[hashlib.sha1(b"fixture").hexdigest()] = US_PROGRAM

def package_facts(path, **kwargs):
    return dict(title_id=TITLE_ID, program=CONTENT_ID, header=b"\x7fELF",
                sfo={"VERSION": "01.01" if Path(path).stem == "old" else "01.00"})

def write(path, value=b"fixture"):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(value)

def step_keys(a):
    write(P.keys)

def step_decrypt(a):
    write(P.elf)

def step_unpack(a):
    pkg = Path(P.pkg_dir)
    assert not (pkg / "partial").exists(), "interrupted output was reused"
    if os.environ.get("TEST_CANCEL"):
        write(pkg / "partial")
        time.sleep(90)
        raise AssertionError("not cancelled")
    write(pkg / "PARAM.SFO")
    for i in (0, 1):
        write(pkg / "USRDIR" / ("T55DATA%d.BIN" % i))
    write(P.unpacked_stamp)

def step_compile(a):
    write(P.exe)
    write(Path(P.cmake) / "t5dr_game.dll")
    write(P.stamp, json.dumps({"code_id": code_id(), "runtime": runtime_for_this_pc()[0],
                              "elf_sha1": sha1(P.elf)}).encode())

step_lift = step_spu = step_deps = lambda a: None
'''


class Protocol(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base = Path(d.name).resolve()
        self.root = self.base / "T5 Ü 東京"
        self.data = self.base / "Daten 日本"
        self.out = self.root / "native"
        self.profile = self.base / "isolated"
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("T5", "PS3_", "RECOMPLAUNCHER", "PYTHON", "TCL_", "TK_"))}
        for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "OPENRECOMP_HOME", "T5_ONLINE_DIR",
                    "T5_SETTINGS_DIR", "TEMP", "TMP", "TMPDIR"):
            folder = self.profile / key
            folder.mkdir(parents=True)
            self.env[key] = str(folder)
        self.data.mkdir()
        self.env.update(OPENRECOMP_TESTING="1", RECOMPLAUNCHER="1", RECOMPLAUNCHER_DATA=str(self.data),
                        PATH=os.path.join(os.environ["SystemRoot"], "System32") if os.name == "nt" else "",
                        T5_PAD_NAV="0", T5_COEXIST_CHECK="0", T5_FW_CHECK="0", T5_NOTIFY="0", T5_DISCORD="0",
                        T5_PORTMAP="0", PS3_AUDIO_MUTE="1", PS3_WINDOW_BACKGROUND="1")
        self.pkg = put(self.base / "game.pkg", header(US))
        self.rap = put(self.base / (US + ".rap"), fake_bytes("test licence"))
        self.old = put(self.profile / "APPDATA/T5DROnline/online.json", json.dumps({
            "server": "localhost", "sessions": {"localhost": {"name": "Test", "token": "test-only"}}}).encode())
        self.before = self.snapshot()

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None
                for p in self.profile.rglob("*")}

    def source_fixture(self):
        for name in ("launcher", "tools", "lobby/t5lobby"):
            for file in (SOURCE / name).glob("*.py"):
                put(self.root / name / file.name, file.read_bytes())
        for name in ("CMakeLists.txt", "tools/eu_mixed_live_immediates.json", MANIFEST):
            put(self.root / name, (SOURCE / name).read_bytes())
        (self.root / "patches/ps3recomp").mkdir(parents=True)
        (self.root / "python").mkdir()

    def stand_in(self):
        path = self.root / "tools/build_game.py"
        text, main = path.read_text(encoding="utf-8").rsplit('if __name__ == "__main__":', 1)
        path.write_text(text + STAND_IN + '\nif __name__ == "__main__":' + main, encoding="utf-8")

    def expand(self, text):
        return text.replace("{install}", str(self.root)).replace("{data}", str(self.data))

    def start_command(self):
        start = self.manifest["start"]
        return [self.root / start["program"][0], *(self.expand(arg) for arg in start["args"])]

    def test_play_tracks_the_launcher_process_and_exit_status(self):
        self.manifest = read(SOURCE / MANIFEST)
        exe, *args = self.start_command()
        self.assertEqual(exe, self.root / "python/pythonw.exe")
        exe.parent.mkdir(parents=True)
        # In a source checkout use the test interpreter with a tiny launcher.
        # The packaged drill below uses the bundled pythonw and the real script.
        put(self.root / "launcher/t5dr_launcher.pyw", b"""
import json, os, sys
from pathlib import Path
assert os.environ["RECOMPLAUNCHER"] == "1"
data = Path(os.environ["RECOMPLAUNCHER_DATA"])
(data / "seen.json").write_text(json.dumps([os.getpid(), sys.argv[1:]]))
sys.exit(37)
""")
        extra = ["--screenshots", str(self.data / "test shots"), ""]
        # A Windows venv's python.exe is itself a launcher with its own PID.
        python = getattr(sys, "_base_executable", sys.executable)
        with subprocess.Popen([python, *args, *extra], env=self.env, cwd=exe.parent) as p:
            try:
                self.assertEqual(p.wait(timeout=30), 37)
            finally:
                if p.poll() is None:
                    p.kill()
            self.assertEqual(read(self.data / "seen.json"), [p.pid, extra])
        self.assertEqual(self.snapshot(), self.before)

    def test_release_checks_the_managed_entry_point(self):
        smoke = load_tool("smoke_release")
        self.root.mkdir()
        load_tool("package_release").add_recomplauncher(self.root, "9.9.9")
        with mock.patch.object(smoke, "results", []), mock.patch("builtins.print"):
            smoke.check_recomplauncher(self.root, "9.9.9")
            self.assertIn(("RecompLauncher: Play", True), smoke.results)
            self.assertTrue(all(ok for _, ok in smoke.results), smoke.results)
            manifest = read(self.root / MANIFEST)
            manifest["start"] = {"program": ["T5DR Online.exe"], "opens": "launcher"}
            put(self.root / MANIFEST, json.dumps(manifest).encode())
            smoke.check_recomplauncher(self.root, "9.9.9")
            self.assertIn(("RecompLauncher: Play", False), smoke.results)

    def start_prepare(self, cancel=False, retained=False):
        step = self.manifest["prepare"]
        args = [self.expand(arg).replace("{input:game}", str(self.pkg)).replace("{input:rap}", str(self.rap))
                for arg in step["args"] if not (retained and "{input:" in arg)]
        prog = self.root / step["program"][0]
        tmp = self.root / ".recomplauncher-tmp"
        tmp.mkdir(exist_ok=True)
        env = dict(self.env, TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))
        if cancel:
            env["TEST_CANCEL"] = "1"
        spawn = process_owner.popen if cancel else subprocess.Popen
        return spawn([prog if NEW else sys.executable, *args], cwd=prog.parent, env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                     start_new_session=os.name != "nt")

    def prepare(self, rc=0, **kwargs):
        with self.start_prepare(**kwargs) as p:
            text = p.communicate(timeout=90)[0].strip()
            self.assertEqual(p.returncode, rc, text)
            if NEW:
                print(text, flush=True)
            return text

    def cancel(self):
        with self.start_prepare(cancel=True) as p:
            try:
                until = time.monotonic() + 45
                while p.poll() is None and not (self.out / "game/pkg/partial").exists() and time.monotonic() < until:
                    time.sleep(.05)
            finally:
                if p.poll() is None:
                    if os.name == "nt":
                        process_owner.release(p)
                    else:
                        os.killpg(p.pid, signal.SIGKILL)
                text = p.communicate(timeout=15)[0]
            self.assertNotIn("progress 1 Built", text)
            self.assertEqual((self.out / ".prepare-step").read_text(), "unpack")
            self.assertTrue((self.out / "game/pkg/partial").exists(), text)
            self.assertIn("progress ", text)

    def test_manifest_settings_default_to_the_launcher_values(self):
        for setting in read(SOURCE / MANIFEST)["settings"]:
            with self.subTest(setting=setting["id"]):
                self.assertIn(setting["id"], setting["defaults"])
                for key, default in setting["defaults"].items():
                    self.assertIs(type(default), type(core.DEFAULTS[key]))
                    self.assertEqual(default, core.DEFAULTS[key])

    def test_managed_game_outputs_and_controls_stay_private(self):
        decoy = put(self.profile / "controls.ini")
        put(self.out / "build/cmake/controls.ini")
        ctx = mock.Mock(out_dir=str(self.out))
        sources = ("T5_NET_LOG", "RSX_SHADER_CACHE_DIR", "PS3_RUMBLE_TEST_LOG", "PS3_RUMBLE_REQUEST_LOG", "T5_RUMBLE_LOG",
                   "T5_RB_LOG", "T5_REPLAY_RESULT", "T5_PRACTICE_LOG", "T5_THROW_BREAK_LOG")
        outside = str(self.profile / "outside.log")
        self.env.update(dict.fromkeys(sources, outside), PS3_CONTROLS=str(decoy))
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(core, "ROOT", str(self.root)), \
                mock.patch.object(tempfile, "tempdir", tempfile.tempdir):
            self.assertIsNone(problem_report._controls_ini(ctx))
            core.configure_recomplauncher()
            self.assertFalse(set(sources).intersection(os.environ))
            settings = core.Settings(str(self.root / "launcher.json"))
            settings.update(clips=True, power_saving="off", arcade_t5_stages=True, controller_vibration="weak",
                            extra_env="\n".join([f"{key}={outside}" for key in sources] + [
                                "T5_PERF_LOG=../../outside.log", "T5_TRAINING_LOG=logs/local.log",
                                f"PS3_CONTROLS={decoy}", f"PS3_CLIPS_DIR={self.profile}"]))
            env = settings.env_overrides({"key": "us"})
            self.assertFalse(set(sources).intersection(env))
            self.assertNotIn("T5_PERF_LOG", env)
            self.assertEqual(env["T5_TRAINING_LOG"], "logs/local.log")
            self.assertEqual(env["PS3_CONTROLLER_VIBRATION"], "weak")
            self.assertEqual(env["T5_ARCADE_T5_STAGES"], "1")
            self.assertEqual(env["PS3_CLIPS"], "1")
            self.assertEqual(Path(env["PS3_CLIPS_DIR"]), self.data / "clips")
            path = controls_edit.controls_path(settings.out_dir, env)
            self.assertEqual(Path(path), self.out / "controls.ini")
            editor = controls_edit.ControlsEditor.load(path)
            editor.apply_players("mixed")
            editor.save()
            self.assertEqual(problem_report._controls_ini(ctx), path)
            self.assertEqual(controls_edit.ControlsEditor.load(path).detect_players(), ("mixed", 0))
            self.assertEqual(decoy.read_bytes(), b"sample")

    def test_managed_report_cli_keeps_both_choices_and_checks_destination(self):
        put(self.root / "launcher.json", b'{"controller_vibration":"normal","arcade_t5_stages":true}')
        args = ["--out", str(self.out), "--root", str(self.root)]
        result = mock.Mock(path="test.zip", zip_size=0, members=[], skipped=[])
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(core, "ROOT", str(self.root)), \
                mock.patch.object(problem_report, "build", return_value=result) as build, \
                mock.patch.object(problem_report, "build_info_for", return_value={}), \
                mock.patch.object(core, "game_program", return_value={"key": "us"}), mock.patch("builtins.print"):
            self.assertEqual(problem_report.main(args), 0)
            ctx, destination = build.call_args.args[:2]
            self.assertEqual(Path(destination), self.data / "reports")
            self.assertIn("Controller vibration: Normal [normal]; normal for US Online", ctx.settings_lines)
            self.assertIn("Arcade Mode with the Tekken 5 stages (offline): yes", ctx.settings_lines)
            with self.assertRaises(SystemExit):
                problem_report.main(args + ["--dest-dir", str(self.profile)])
            build.assert_called_once()

    def test_inputs_and_space(self):
        prep = load_tool("recomp_prepare")
        for program in prep.bg.PROGRAMS.values():
            cid = program["content_ids"][0]
            licence = None if program["key"] == "eu_online200" else put(self.base / (cid + ".rap"), self.rap.read_bytes())
            self.assertEqual(prep.check_files(put(self.pkg, header(cid)), licence), program)
        put(self.pkg, header(US))
        with mock.patch.object(prep.shutil, "disk_usage", return_value=mock.Mock(free=1)), \
                mock.patch.object(prep, "run_steps") as build:
            with self.assertRaisesRegex(prep.bg.BuildError, "disk space"):
                prep.prepare(self.pkg, self.rap, self.out)
            build.assert_not_called()
        for bad in (None, put(self.base / "empty.rap", b""), self.pkg):
            with self.assertRaisesRegex(prep.WrongInput, "^wrong-input rap "):
                prep.check_files(self.pkg, bad)

    def test_easy_setup(self):
        if NEW:
            overlay(NEW, self.root)
        else:
            self.source_fixture()
        self.manifest = m = read(self.root / MANIFEST)
        self.assertEqual(m["format"], 1)
        self.assertEqual(m["start"]["opens"], "launcher")
        self.assertEqual({i["id"]: (i["role"], i["formats"][0]["extensions"]) for i in m["inputs"]},
                         {"game": ("game", ["pkg"]), "rap": ("key", ["rap"])})
        self.assertEqual(set(m["inputs"][0]["check"]["ids"]), {"NPUB30009", "NPEA00019"})
        if os.environ.get("T5_RECL_SCHEMA"):
            import jsonschema
            jsonschema.validate(m, read(Path(os.environ["T5_RECL_SCHEMA"])))
        self.assertIsNone(shutil.which("python", path=self.env["PATH"]))
        for cid, part in [("UP0700-NPUB30009_00-0000000000000000", "01.01"),
                          ("JP9000-NPJA00001_00-0000000000000000", "Japanese"), ("invalid", "package")]:
            put(self.pkg, header(cid))
            self.assertRegex(self.prepare(20), rf"^wrong-input game .*{part}.*$")
        put(self.pkg, header(US))
        with mock.patch.object(self, "rap", put(self.base / (EU + ".rap"), self.rap.read_bytes())):
            self.assertRegex(self.prepare(20), "^wrong-input rap [^\n]+$")
        self.assertFalse((self.out / "game").exists())
        self.stand_in()
        put(self.out / "keys/ps3.keys")
        with mock.patch.object(self, "pkg", put(self.base / "old.pkg", header(US))):
            self.assertIn("01.01", self.prepare(20))
        self.assertFalse((self.out / "game").exists())
        self.cancel()
        lines = self.prepare().splitlines()
        progress = [float(line.split()[1]) for line in lines if line.startswith("progress ")]
        self.assertEqual(progress, sorted(progress))
        self.assertGreaterEqual(len(progress), 7)
        self.assertEqual(progress[-1], 1)
        self.assertFalse((self.out / ".prepare-step").exists())
        for name in m["prepare"]["done"]:
            self.assertTrue(Path(self.expand(name)).is_file(), name)
        log = self.out / "build.log"
        when = log.stat().st_mtime_ns
        self.assertEqual(self.prepare(), "progress 1 Already built")
        self.assertEqual(when, log.stat().st_mtime_ns)
        self.check_settings()
        self.check_saves()
        if NEW:
            self.check_start()
        self.assertTrue(m["prepare"]["keeps_copy"])
        with (self.root / "CMakeLists.txt").open("ab") as f:
            f.write(b"\n# changed game build\n")
        self.prepare(retained=True)
        self.assertNotIn("[unpack]", log.read_text(encoding="utf-8"))
        self.assertIn("[compile]", log.read_text(encoding="utf-8"))
        self.assertEqual(self.prepare(retained=True), "progress 1 Already built")
        self.assertEqual(self.snapshot(), self.before)

    def check_settings(self):
        config, = self.manifest["config"]
        path = Path(self.expand(config["file"][0]["path"]))
        picks = {"display": "borderless", "stage_blur": "on", "internal_res": "1080p",
                 "language": "de", "power_saving": "on"}
        values = {}
        for setting in self.manifest["settings"]:
            key = setting["id"]
            values.update(next(c["set"] for c in setting["choices"] if c["set"][key] == picks[key]))
        self.assertEqual(values, picks)
        put(path, json.dumps(values).encode())
        probe = r'''
import sys, os
from pathlib import Path
sys.path.insert(0, "launcher")
import core, updater
core.configure_recomplauncher()
data = Path(os.environ["RECOMPLAUNCHER_DATA"])
s = core.Settings()
assert Path(s.out_dir) == Path.cwd() / "native"
assert core.game_state(s.out_dir)["ok"]
assert core.apply_language(s) == "de"
cmd, env, cwd = core.run_game.game_command(s.out_dir, s.env_overrides())
assert env["PS3_INTERNAL_RES"] == "1080p" and env["PS3_FULLSCREEN"] == "1"
assert env["PS3_LAPTOP"] == "1" and env.get("PS3_STAGE_BLUR") != "0"
assert env["T5_TRAINING_LANG"] == "de"
assert Path(env["PS3_CLIPS_DIR"]).is_relative_to(data)
assert Path(core.desktop_dir()) == data / "reports"
s.save()
assert (data / "settings.json").exists()
assert updater.attach(None) is None
def offline(*args, **kwargs):
    raise AssertionError("update check tried to contact a server")
assert updater.check_latest(None, force=True, opener=offline, lobby_fetcher=offline)[0] is None
assert updater.main(["--apply", "missing"]) == updater.main(["--check"]) == 0
assert updater.apply_plan("no-plan") != 0
try:
    updater.prepare_update({})
except updater.UpdateError:
    pass
else:
    raise AssertionError("managed update allowed")
'''
        python = self.root / "python/python.exe" if NEW else sys.executable
        p = subprocess.run([python, "-B", "-X", "utf8", "-c", probe], cwd=self.root, env=self.env,
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def check_saves(self):
        backed_up = {}
        for name in self.manifest["saves"]:
            path = Path(self.expand(name))
            self.assertTrue(path.is_relative_to(self.root) or path.is_relative_to(self.data))
            if not path.suffix:
                path /= "sample.t5replay" if path.name == "replays" else "sample.bin"
            if not path.exists():
                put(path)
            backed_up[path] = path.read_bytes()
            path.unlink()
        for path, data in backed_up.items():
            self.assertEqual(put(path, data).read_bytes(), data)
        self.assertEqual(len(backed_up), 7)
        self.assertNotIn(self.data / "online.json", backed_up)
        self.assertIn(self.out / "controls.ini", backed_up)
        self.assertIn(self.out / "replays/sample.t5replay", backed_up)
        for prefix in ("gamedata", "gamedata-online"):
            self.assertIn(self.out / prefix / "dev_hdd0/home/00000001/savedata/sample.bin", backed_up)
        self.assertIn(self.out / "costume-slots/sample.bin", backed_up)
        if OLD and NEW:
            self.check_update(backed_up)

    def check_update(self, files):
        # Install 1.2.5 without the manifest and give it this player's build.
        before = self.base / "Previous ü 日本"
        names = overlay(OLD, before)
        self.assertNotIn(MANIFEST, names)
        self.assertEqual(read(before / "release.json")["version"], "1.2.5")
        shutil.copytree(self.out, before / "native")
        shutil.copyfile(self.root / "launcher.json", before / "launcher.json")
        login = put(self.data / "online.json", self.old.read_bytes())
        files[login] = login.read_bytes()
        for name in self.manifest["prepare"]["done"]:
            path = Path(self.expand(name))
            files[path] = path.read_bytes()
        overlay(NEW, before, names)
        for path, value in files.items():
            target = before / path.relative_to(self.root) if path.is_relative_to(self.root) else path
            self.assertEqual(target.read_bytes(), value)
        with mock.patch.object(self, "root", before):
            self.stand_in()
            self.assertEqual(self.prepare(retained=True), "progress 1 Already built")

    def check_start(self):
        cmd = self.start_command()
        shots = self.data / "shots"
        for args in (["--update"], ["--screenshots", shots]):
            p = subprocess.run([*cmd, *args], env=self.env, cwd=cmd[0].parent, timeout=180)
            self.assertEqual(p.returncode, 0)
        self.assertIn("play", read(shots / "tabs.json")["tabs"])
        self.assertTrue((shots / "launcher_play.png").is_file())

    def test_existing_login_requires_consent(self):
        try:
            from t5lobby import tk_tab, theme
            from t5lobby.server import host
        except ImportError as exc:
            if exc.name not in ("tkinter", "_tkinter"):
                raise
            self.skipTest(str(exc))
        with mock.patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(Path(tk_tab.online_dir()), self.data)
            self.assertEqual(Path(theme.cache_dir()), self.data / "cache")
            self.assertEqual(Path(host.default_data_dir()), self.data / "lobby-host")
            tab = tk_tab.OnlineTab.__new__(tk_tab.OnlineTab)
            tab.cfg, tab.client, tab.parent = {}, None, None
            tab._cfg_removed = tab._closed = tab._login_busy = False
            tab.app = mock.Mock(readonly=False)
            tab.ask_yes_no = mock.Mock(side_effect=[False, True])
            login = self.data / "online.json"
            tab.cfg_path = str(login)
            tab._char_key = lambda: ""

            class Var:
                value = ""

                def get(self):
                    return self.value

                def set(self, value):
                    self.value = value

            for name in ("name", "server", "fp", "remember", "strict", "pad", "life"):
                setattr(tab, name + "_var", Var())
            tab._offer_pc_login()
            self.assertFalse(login.exists())
            tab._offer_pc_login()
            saved = read(login)["sessions"]["localhost"]
            self.assertEqual((saved["name"], saved["token"]), ("Test", "test-only"))
            tab._offer_pc_login()
            self.assertEqual(tab.ask_yes_no.call_count, 2)
            self.assertEqual(self.snapshot(), self.before)

