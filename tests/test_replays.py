"""Replays (docs/REPLAYS.md): the file the game writes for every online session and the launcher's side of it.

* launcher/replays.py reads the header line (the Replays list), decodes the binary part (tools, tests),
  lists one row per match, builds the playback environment and takes the players' names out for a problem
  report (strip_names) -- checked on files written by Python here and on files written by the game's own
  code.
* tests/c/replay_test.cpp is src/netplay/replay.cpp + replay_zlib.cpp on their own: it records a made-up
  session through the calls the netplay hooks make and plays files back the way the game does, so the two
  readers (C++ and Python) and the two writers (the game's and strip_names') are checked against each other:
  the same inputs on every frame, the same matches, sync points and names.
* The playback's frame numbering at a sync point that this game reaches later than the recording did
  (a fresh game loads a fight slower than one that has played).
* The problem report takes the newest replay without names; the launcher's settings give the game
  T5_REPLAY_DIR / T5_REPLAY_NAMES.

The C++ part needs a Windows C++ compiler and a ps3recomp tree (stb's zlib code, libs/codec); it is skipped
without them.
"""
import datetime
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import zlib

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import replays  # noqa: E402

NEUTRAL = (0, 128, 128, 128, 128)


def fnv_digest(frames):
    """FNV-1a over every input as the C++ harness digests it (buttons, then the four axes as one word)."""
    h = 1469598103934665603
    for pair in frames:
        for (b, lx, ly, rx, ry) in pair:
            for v in (b, lx | ly << 8 | rx << 16 | ry << 24):
                for i in range(4):
                    h ^= (v >> (8 * i)) & 0xFF
                    h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def make_file(path, inputs, matches, bars=(), hashes=(), rollback=True, slot=0, names=("A", "B"),
              build="b1", created="2026-10-19T12:00:00Z", version=2, delay=2, rb_delay=1, select_mix=0, unlocks_open=0):
    """A replay file written by Python (the same layout as replay.cpp's)."""
    n = len(inputs[0])
    b = bytearray(b"T5RP")
    flags = (1 if rollback else 0) | (select_mix << 1) | (unlocks_open << 2)
    b += struct.pack("<IIIIiIIII", version, flags, slot, delay, rb_delay, 7, 7, n, 60)
    if version >= 2:
        b += struct.pack("<I", max(0, n - 1))            # the last frame the recording game ran: all of them here
    b += struct.pack("<I", len(matches))
    for m in matches:
        b += struct.pack("<6I", m["start"], m["end"], m["end"] - m["start"], m["end"], 0,
                         (1 | 2 | 4) if m.get("winner") is not None else 0)
        b += struct.pack("<12i", m["p1"], m["p2"], 0, 0, 1, 2, m["stage"], 2, 0,
                         -1 if m.get("winner") is None else m["winner"], *m.get("score", (0, 0)))
        b += struct.pack("<Q", 0x1234)
        for nm in names:
            e = nm.encode()
            b += struct.pack("<H", len(e)) + e
        if version >= 3:
            b += struct.pack("<I", 0)                    # format 3: no custom costume blocks
        if version >= 5:
            b += struct.pack("<I", m.get("rules", 0))    # format 5: training/health; format 6: automatic skips too
    b += struct.pack("<I", len(bars))
    for x in bars:
        b += struct.pack("<5IQ3I", x["kind"], x["f"], x["nf"], x["seed"], 1, x["f"], 1, 2, 3)
    b += struct.pack("<I", len(hashes))
    for f, h in hashes:
        b += struct.pack("<IQ", f, h)
    for p in (0, 1):
        for c in range(6):
            prev = NEUTRAL[0] & 0xFF if c == 0 else 0 if c == 1 else 128
            for f in range(n):
                v = inputs[p][f]
                cur = (v[0] & 0xFF, v[0] >> 8, v[1], v[2], v[3], v[4])[c]
                b.append(cur ^ prev)
                prev = cur
    header = {"format": 1, "build": build, "created": created, "mode": "rollback" if rollback else "lockstep",
              "slot": slot, "frames": n, "matches": []}
    for k, m in enumerate(matches, 1):
        header["matches"].append({"n": k, "start": m["start"], "end": m["end"], "p1": m["p1"], "p2": m["p2"],
                                  "stage": m["stage"], "winner": m.get("winner"), "score": list(m.get("score", (0, 0))),
                                  "complete": m.get("winner") is not None, "started": m.get("started", created),
                                  "ended": m.get("ended"), "names": list(names)})
    with open(path, "wb") as f:
        f.write(replays.MAGIC + json.dumps(header).encode() + b"\n" + zlib.compress(bytes(b)))
    return header


def sample_inputs(n, seed=7):
    import random
    rnd = random.Random(seed)
    out = [[], []]
    cur = [list(NEUTRAL), list(NEUTRAL)]
    for _ in range(n):
        for p in (0, 1):
            if rnd.random() < 0.2:
                cur[p][0] = rnd.randrange(1 << 16)
            if rnd.random() < 0.1:
                cur[p][1], cur[p][2] = rnd.randrange(256), rnd.randrange(256)
            out[p].append(tuple(cur[p]))
    return out


class PythonSideTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="t5dr-replay")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_bounded_replay_file_and_inflate(self):
        path = os.path.join(self.tmp, "large" + replays.EXT)
        with open(path, "wb") as f:
            f.write(replays.MAGIC + b"{}\n" + zlib.compress(bytes(4096)))
        for limit in (16, 1024):
            with self.subTest(limit=limit), mock.patch.object(replays, "MAX_REPLAY_BYTES", limit):
                for reader in (replays.read_payload, replays.strip_names):
                    with self.assertRaisesRegex(replays.ReplayError, "too large|oversized"):
                        reader(path)
        with self.assertRaises(replays.ReplayError):
            replays._inflate(zlib.compress(b"test")[:-1])

    def test_input_count_checked_before_allocating_columns(self):
        path = os.path.join(self.tmp, "short" + replays.EXT)
        make_file(path, sample_inputs(2), [])
        head, payload = replays.split(path)
        data = bytearray(zlib.decompress(payload))
        struct.pack_into("<I", data, 32, 100)
        with open(path, "wb") as f:
            f.write(head + zlib.compress(data))
        with self.assertRaisesRegex(replays.ReplayError, "input table"):
            replays.read_payload(path)

    def test_payload_round_trip(self):
        ins = sample_inputs(500)
        p = os.path.join(self.tmp, "a" + replays.EXT)
        make_file(p, ins, [{"start": 0, "end": 300, "p1": 9, "p2": 33, "stage": 27, "winner": 1, "score": (0, 2)}],
                  bars=[{"kind": 2, "f": 190, "nf": 195, "seed": 99}], hashes=[(0, 5), (60, 6)])
        d = replays.read_payload(p)
        self.assertEqual(d["frames"], 500)
        self.assertEqual(d["inputs"][0], ins[0])
        self.assertEqual(d["inputs"][1], ins[1])
        self.assertEqual(d["sync_points"][0]["nf"], 195)
        self.assertEqual(d["hashes"], [(0, "%016x" % 5), (60, "%016x" % 6)])
        self.assertEqual(d["matches"][0]["names"], ["A", "B"])

    def test_list_one_row_per_match_from_this_players_side(self):
        ins = sample_inputs(100)
        make_file(os.path.join(self.tmp, "s1" + replays.EXT), ins,
                  [{"start": 0, "end": 40, "p1": 9, "p2": 33, "stage": 20, "winner": 1, "score": (1, 2),
                    "started": "2026-10-19T12:00:00Z"},
                   {"start": 50, "end": 90, "p1": 9, "p2": 33, "stage": 20, "winner": None,
                    "started": "2026-10-19T12:05:00Z"}], slot=1, names=("Host", "Me"))
        make_file(os.path.join(self.tmp, "s2" + replays.EXT), ins,
                  [{"start": 0, "end": 40, "p1": 0, "p2": 1, "stage": 27, "winner": 0, "score": (3, 1),
                    "started": "2026-10-19T13:00:00Z"}], slot=0, names=("Me", "Other"))
        with open(os.path.join(self.tmp, "junk" + replays.EXT), "wb") as f:
            f.write(b"not a replay")
        rows = replays.list_replays(self.tmp)
        self.assertEqual(len(rows), 3)
        newest = rows[0]
        self.assertEqual((newest.fighters, newest.won, newest.score, newest.opponent), ("Paul vs Law", True, (3, 1), "Other"))
        rematch, first = rows[1], rows[2]
        self.assertTrue(rematch.rematch)
        self.assertFalse(rematch.complete)
        self.assertEqual((first.fighters, first.won, first.score, first.opponent), ("Lili vs Jin", True, (2, 1), "Host"))
        self.assertEqual(replays.newest(self.tmp) is not None, True)

    def test_a_strange_header_skips_that_file_not_the_list(self):
        """review-112: list_replays() promised to skip files it cannot read, but a header line that is JSON and
        not what the game writes raised out of it (IndexError for a side of 2, AttributeError for a match that
        is no object, ValueError for a side that is no number, OSError on Windows for a date before 1970) -- and
        the Replays tab then showed nothing at all."""
        make_file(os.path.join(self.tmp, "good" + replays.EXT), sample_inputs(20),
                  [{"start": 0, "end": 10, "p1": 1, "p2": 2, "stage": 20, "winner": 0}])
        for name, header in (("side", {"slot": 2, "matches": [{"names": ["a", "b"], "score": [1, 2]}]}),
                             ("matchobj", {"slot": 0, "matches": [5]}),
                             ("sidetext", {"slot": "x", "matches": [{}]}),
                             ("names", {"slot": 0, "matches": [{"names": 7}]})):
            with open(os.path.join(self.tmp, name + replays.EXT), "wb") as f:
                f.write(replays.MAGIC + json.dumps(header).encode() + b"\n" + zlib.compress(b"x"))
        with open(os.path.join(self.tmp, "old" + replays.EXT), "wb") as f:     # listed, with an unknown date
            f.write(replays.MAGIC + json.dumps({"slot": 0, "matches": [{"started": "0001-01-01T00:00:00Z"}]}).encode()
                    + b"\n")
        rows = replays.list_replays(self.tmp)
        self.assertEqual(sorted(os.path.basename(e.path) for e in rows), ["good" + replays.EXT, "old" + replays.EXT])
        self.assertIsNone([e for e in rows if e.path.endswith("old" + replays.EXT)][0].when)

    def test_prune_and_newest_survive_a_file_that_goes_meanwhile(self):
        """review-112: prune() (run while the launcher starts) and newest() took each file's time after listing the
        folder; a file deleted in between (the Replays tab's Delete, a second launcher pruning at the same moment)
        raised FileNotFoundError -- and the launcher did not open."""
        for k in range(3):
            make_file(os.path.join(self.tmp, f"r{k}" + replays.EXT), sample_inputs(10),
                      [{"start": 0, "end": 5, "p1": 1, "p2": 2, "stage": 20, "winner": 0}])
            os.utime(os.path.join(self.tmp, f"r{k}" + replays.EXT), (1000 + k, 1000 + k))
        real = replays.glob.glob
        gone = os.path.join(self.tmp, "gone" + replays.EXT)
        with mock.patch.object(replays.glob, "glob", lambda pat: real(pat) + [gone]):
            self.assertEqual(os.path.basename(replays.newest(self.tmp)), "r2" + replays.EXT)
            self.assertEqual(replays.prune(self.tmp, keep=2), 1)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["r1" + replays.EXT, "r2" + replays.EXT])

    def test_playback_env(self):
        p = os.path.join(self.tmp, "a" + replays.EXT)
        make_file(p, sample_inputs(10), [{"start": 0, "end": 5, "p1": 1, "p2": 2, "stage": 20, "winner": 0}])
        env = replays.playback_env(p, 2, os.path.join(self.tmp, "v.json"), controls=False)
        self.assertEqual(env["T5_NET_MODE"], "replay")
        self.assertEqual(env["T5_REPLAY_MATCH"], "2")
        self.assertEqual(env["T5_REPLAY_CONTROLS"], "0")
        self.assertNotIn("T5_RB_MODE", env)               # the file decides rollback or lockstep, not the launcher
        bad = os.path.join(self.tmp, "bad" + replays.EXT)
        with open(bad, "wb") as f:
            f.write(b"T5REPLAY 1\n{nope\n")
        with self.assertRaises(replays.ReplayError):
            replays.playback_env(bad)

    def test_strip_names(self):
        p = os.path.join(self.tmp, "a" + replays.EXT)
        ins = sample_inputs(64)
        make_file(p, ins, [{"start": 0, "end": 5, "p1": 1, "p2": 2, "stage": 20, "winner": 0}], names=("Secret Sam", "Zoe"))
        data = replays.strip_names(p)
        self.assertNotIn(b"Secret Sam", data)
        self.assertNotIn(b"Zoe", zlib.decompress(data.split(b"\n", 2)[2]))
        q = os.path.join(self.tmp, "b" + replays.EXT)
        with open(q, "wb") as f:
            f.write(data)
        d = replays.read_payload(q)
        self.assertEqual(d["inputs"][0], ins[0])
        self.assertEqual(d["matches"][0]["names"], ["", ""])
        self.assertEqual(replays.read_header(q)["matches"][0]["names"], ["<player>", "<player>"])

    def test_prune_keeps_the_newest(self):
        for i in range(5):
            p = os.path.join(self.tmp, f"r{i}" + replays.EXT)
            make_file(p, sample_inputs(4), [{"start": 0, "end": 2, "p1": 1, "p2": 2, "stage": 20, "winner": 0}])
            os.utime(p, (1000 + i, 1000 + i))
        self.assertEqual(replays.prune(self.tmp, keep=2), 3)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["r3" + replays.EXT, "r4" + replays.EXT])


class LauncherSideTest(unittest.TestCase):
    def test_the_tab_ships_in_the_release(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import package_release
        import smoke_release
        for f in ("launcher/replays.py", "launcher/replays_ui.py"):
            self.assertIn(f, package_release.OUR_FILES)
            self.assertIn(f, smoke_release.REQUIRED)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, *f.split("/"))))

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="t5dr-replay")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_settings_record_by_default(self):
        import core
        p = os.path.join(self.tmp, "launcher.json")
        s = core.Settings(p)
        env = s.env_overrides()
        self.assertEqual(env["T5_REPLAY_DIR"], os.path.join(s.out_dir, "replays"))
        self.assertNotIn("T5_REPLAY_NAMES", env)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"replay_names": False}, f)
        self.assertEqual(core.Settings(p).env_overrides()["T5_REPLAY_NAMES"], "0")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"replays": False}, f)
        self.assertNotIn("T5_REPLAY_DIR", core.Settings(p).env_overrides())

    def test_problem_report_has_the_newest_replay_without_names(self):
        import problem_report as pr
        out = os.path.join(self.tmp, "native")
        os.makedirs(os.path.join(out, "replays"))
        old = os.path.join(out, "replays", "old" + replays.EXT)
        new = os.path.join(out, "replays", "new" + replays.EXT)
        for p, t in ((old, 1000), (new, 2000)):
            make_file(p, sample_inputs(32), [{"start": 0, "end": 5, "p1": 1, "p2": 2, "stage": 20, "winner": 0}],
                      names=("Nick Name", "Rival Person"))
            os.utime(p, (t, t))
        ctx = pr.Context(out, root=self.tmp, launcher_log=None)
        groups = pr.discover(ctx)
        g = [x for x in groups if x.key == "replay"]
        self.assertEqual(len(g), 1)
        self.assertEqual([i.arcname for i in g[0].items], ["replay/new" + replays.EXT])
        res = pr.build(ctx, self.tmp, groups=groups)
        with zipfile.ZipFile(res.path) as z:
            data = z.read("replay/new" + replays.EXT)
        self.assertNotIn(b"Nick Name", data)
        self.assertNotIn(b"Rival Person", zlib.decompress(data.split(b"\n", 2)[2]))
        q = os.path.join(self.tmp, "back" + replays.EXT)
        with open(q, "wb") as f:
            f.write(data)
        self.assertEqual(replays.read_payload(q)["frames"], 32)


class HistoryMatchTest(unittest.TestCase):
    """The Online tab's match history finds its replays (1.1.5): by the lobby's time, both fighters and the
    opponent's name."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="t5dr-hist")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    @staticmethod
    def ts(iso):
        return datetime.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()

    def test_found_by_time_fighters_and_name(self):
        make_file(os.path.join(self.tmp, "a" + replays.EXT), sample_inputs(50),
                  [{"start": 0, "end": 20, "p1": 9, "p2": 33, "stage": 27, "winner": 0, "score": (2, 1),
                    "started": "2026-10-19T12:00:00Z", "ended": "2026-10-19T12:03:00Z"},
                   {"start": 25, "end": 45, "p1": 9, "p2": 33, "stage": 27, "winner": 1, "score": (0, 2),
                    "started": "2026-10-19T12:04:00Z", "ended": "2026-10-19T12:07:00Z"}], slot=0, names=("Me", "Rival"))
        make_file(os.path.join(self.tmp, "b" + replays.EXT), sample_inputs(30),
                  [{"start": 0, "end": 20, "p1": 1, "p2": 9, "stage": 27, "winner": 0, "score": (3, 0),
                    "started": "2026-10-19T13:00:00Z", "ended": "2026-10-19T13:02:00Z"}], slot=1, names=("Other", "Me"))
        rows = replays.list_replays(self.tmp)
        f = replays.for_history
        e = f(rows, self.ts("2026-10-19T12:07:40Z"), 9, 33, "rival", [0, 2])          # the server's clock: 40 s off
        self.assertEqual((os.path.basename(e.path), e.index), ("a" + replays.EXT, 2))
        e = f(rows, self.ts("2026-10-19T12:03:05Z"), 9, 33, "Rival", [2, 1])
        self.assertEqual(e.index, 1)
        e = f(rows, self.ts("2026-10-19T13:02:00Z"), 9, 1, "Other", [0, 3])         # this PC was P2 there
        self.assertEqual(os.path.basename(e.path), "b" + replays.EXT)
        self.assertIsNone(f(rows, self.ts("2026-10-19T12:07:00Z"), 33, 9, "Rival"))     # the fighters the other way
        self.assertIsNone(f(rows, self.ts("2026-10-19T12:07:00Z"), 9, 33, "Somebody"))  # another opponent
        self.assertIsNone(f(rows, self.ts("2026-10-19T14:07:00Z"), 9, 33, "Rival"))     # an hour later: not it
        self.assertIsNone(f([], self.ts("2026-10-19T12:07:00Z"), 9, 33, "Rival"))
        # two matches minutes apart: the score decides before the closer time
        e = f(rows, self.ts("2026-10-19T12:05:00Z"), 9, 33, "Rival", [2, 1])
        self.assertEqual(e.index, 1)


class ReplaysTabTest(unittest.TestCase):
    """The launcher's Replays tab, built for real (not shown): the rows, Watch (the game's environment and the
    verdict it shows afterwards), Delete, in English and German."""

    def setUp(self):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import test_i18n as ti
        if ti.tk is None:
            self.skipTest("no tkinter")
        self.ti = ti
        self.base = ti.Base("setUp")
        self.base.setUp()                       # no dialogs, launcher.log in a temporary folder, sys.path restored
        self.addCleanup(self.base.doCleanups)
        self.dir = tempfile.mkdtemp(prefix="t5dr-replaytab")
        self.addCleanup(shutil.rmtree, self.dir, True)
        os.environ["T5_ONLINE_DIR"] = os.path.join(self.dir, "user")
        self.addCleanup(os.environ.pop, "T5_ONLINE_DIR", None)
        self.native = os.path.join(self.dir, "native")
        os.makedirs(os.path.join(self.native, "replays"))
        self.file = os.path.join(self.native, "replays", "T5R-test" + replays.EXT)
        make_file(self.file, sample_inputs(50),
                  [{"start": 0, "end": 20, "p1": 9, "p2": 33, "stage": 27, "winner": 0, "score": (2, 1),
                    "started": "2026-10-19T12:00:00Z"},
                   {"start": 25, "end": 45, "p1": 9, "p2": 33, "stage": 27, "winner": 1, "score": (0, 2),
                    "started": "2026-10-19T12:04:00Z"}], slot=0, names=("Me", "Rival"))

    def launcher(self, language):
        import core
        from t5lobby import i18n
        st = core.Settings(os.path.join(self.dir, "launcher.json"))
        st["language"] = language
        st["out"] = self.native
        mod = self.ti.load_launcher()
        try:
            app = mod.App(offscreen=False, settings=st)
        except self.ti.tk.TclError as e:
            self.skipTest(f"no display: {e}")
        app.withdraw()
        self.ti.cancel_timers(app)
        app.refresh_game_state = lambda: None

        def close():
            self.ti.cancel_timers(app)
            app.online.on_close()
            app.destroy()
            i18n.set_language("en")
        self.addCleanup(close)
        return app

    def test_rows_watch_and_verdict(self):
        app = self.launcher("en")
        app.nb.select(app.tabs["replays"])
        app.update()
        tab = app.replays
        rows = [tab.tv.item(i, "values") for i in tab.tv.get_children()]
        self.assertEqual(len(rows), 2)
        self.assertEqual(list(rows[0][1:]), ["Jin vs Lili", "lost 0-2", "Rival", "Rollback  ·  rematch"])
        self.assertEqual(list(rows[1][1:]), ["Jin vs Lili", "won 2-1", "Rival", "Rollback"])
        started = {}

        class FakeGame:
            def running(self):
                return False

            def stop(self):
                pass

        def start_game(env=None):
            started.update(env)
            with open(env["T5_REPLAY_RESULT"], "w", encoding="utf-8") as f:
                json.dump({"identical": True, "hashes_compared": 69, "matches": []}, f)
            return FakeGame()
        app.start_game = start_game
        app.game_state = lambda: {"ok": True}
        tab.tv.selection_set("0")
        app.update()
        tab.watch()
        self.assertEqual(started["T5_NET_MODE"], "replay")
        self.assertEqual(started["T5_REPLAY_MATCH"], "2")
        self.assertEqual(os.path.normcase(started["T5_REPLAY_FILE"]), os.path.normcase(os.path.abspath(self.file)))
        tab._poll()
        self.assertIn("identical to the live match (69 checks", tab.verdict.get())
        self.assertIsNone(tab.watching)

    def test_watch_from_the_match_history(self):
        app = self.launcher("en")
        started = {}

        class FakeGame:
            def running(self):
                return True

            def stop(self):
                pass

        app.start_game = lambda env=None: (started.update(env), FakeGame())[1]
        app.game_state = lambda: {"ok": True}
        tab = app.replays
        ts = HistoryMatchTest.ts("2026-10-19T12:04:30Z")
        h = {"time": ts, "you_char": "jin", "opp_char": "lili", "opponent": "Rival", "score": [0, 2]}
        e = tab.for_history(h, {"jin": 9, "lili": 33})
        self.assertIsNotNone(e)
        self.assertEqual(e.index, 2)
        self.assertIsNone(tab.for_history(dict(h, opp_char="law"), {"jin": 9, "lili": 33, "law": 1}))
        self.assertIsNone(tab.for_history({"time": "x"}, {}))                    # a damaged row: no replay, no error
        tab.watch_entry(e)
        self.assertEqual(app.nb.select(), str(app.tabs["replays"]))
        self.assertEqual(started["T5_REPLAY_MATCH"], "2")
        self.assertEqual(tab.tv.selection(), ("0",))
        tab.watching = None
        os.remove(self.file)
        tab.watch_entry(e)                                                       # gone meanwhile: says so
        self.assertIn("no longer", tab.verdict.get())

    def test_german(self):
        from t5lobby import i18n
        app = self.launcher("de")
        app.nb.select(app.tabs["replays"])
        app.update()
        texts = self.ti.all_texts(app.tabs["replays"])
        self.assertIn("ANSEHEN", texts)
        self.assertTrue(any("gewonnen 2-1" in str(v) for i in app.replays.tv.get_children()
                            for v in app.replays.tv.item(i, "values")))
        self.assertEqual(i18n.missing(), [])


def find_stb():
    cands = [os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")]
    try:
        r = subprocess.run(["git", "-C", ROOT, "rev-parse", "--git-common-dir"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            common = os.path.normpath(os.path.join(ROOT, r.stdout.strip()))
            cands.append(os.path.join(os.path.dirname(common), "deps", "ps3recomp"))
    except (OSError, subprocess.SubprocessError):
        pass
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "libs", "codec", "stb_image_write.h")):
            return os.path.join(c, "libs", "codec")
    return None


class GameCodeTest(unittest.TestCase):
    """src/netplay/replay.cpp itself (tests/c/replay_test.cpp)."""

    @classmethod
    def setUpClass(cls):
        if os.name != "nt":
            raise unittest.SkipTest("Windows only")
        stb = find_stb()
        if not stb:
            raise unittest.SkipTest("no ps3recomp tree (libs/codec/stb_image_write.h)")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from test_ps_hid import find_vcvars
        vcvars = find_vcvars()
        clang = shutil.which("clang-cl") or (r"C:\Program Files\LLVM\bin\clang-cl.exe"
                                             if os.path.isfile(r"C:\Program Files\LLVM\bin\clang-cl.exe") else None)
        if not vcvars or not clang:
            raise unittest.SkipTest("no clang-cl / Visual Studio build tools")
        cls.tmp = tempfile.mkdtemp(prefix="t5dr-replayc")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        exe = os.path.join(cls.tmp, "replay_test.exe")
        srcs = [os.path.join(ROOT, "tests", "c", "replay_test.cpp"), os.path.join(ROOT, "src", "netplay", "replay.cpp"),
                os.path.join(ROOT, "src", "netplay", "replay_zlib.cpp")]
        cmd = (f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /O1 /EHsc /std:c++17 /W0 /D_CRT_SECURE_NO_WARNINGS '
               f'/I "{stb}" ' + " ".join(f'"{s}"' for s in srcs) + f' /Fe:"{exe}" /Fo:"{cls.tmp}\\\\"')
        r = subprocess.run(f'cmd /s /c "{cmd}"', capture_output=True, text=True, timeout=600, cwd=cls.tmp)
        if not os.path.isfile(exe):
            raise AssertionError("could not build tests/c/replay_test.cpp: " + (r.stdout + r.stderr)[-2000:])
        cls.exe = exe
        state_exe = os.path.join(cls.tmp, "replay_state_test.exe")
        state_srcs = [os.path.join(ROOT, "tests", "c", "replay_state_test.cpp"),
                      os.path.join(ROOT, "src", "rollback", "rb_state.cpp")]
        state_cmd = (f'"{vcvars}" >nul 2>&1 && "{clang}" /nologo /O1 /EHsc /std:c++17 /W0 /D_CRT_SECURE_NO_WARNINGS '
                     + " ".join(f'"{s}"' for s in state_srcs) + f' /Fe:"{state_exe}" /Fo:"{cls.tmp}\\\\"')
        result = subprocess.run(f'cmd /s /c "{state_cmd}"', capture_output=True, text=True, timeout=120, cwd=cls.tmp)
        if not os.path.isfile(state_exe):
            raise AssertionError("could not build replay_state_test.cpp: " + (result.stdout + result.stderr)[-2000:])
        cls.state_exe = state_exe

    def run_exe(self, *args):
        r = subprocess.run([self.exe, *args], capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout

    def lines(self, out, tag):
        return [ln[len(tag) + 1:] for ln in out.splitlines() if ln.startswith(tag + " ")]

    def test_mixed_hash_policy_roundtrips_through_native_file_and_live_readers(self):
        with tempfile.TemporaryDirectory() as directory:
            live = os.path.join(directory, "mixed.live")
            with mock.patch.dict(os.environ, {"TEST_CROSS_HASH": "1"}):
                code, output = self.run_exe("write", directory, "400", "17", live)
            self.assertEqual(code, 0, output)
            path = self.lines(output, "FILE")[0]
            payload = replays.read_payload(path)
            self.assertEqual(payload["version"], 9)
            self.assertTrue(payload["cross_program_hash"])
            for candidate in (path, live):
                code, output = self.run_exe("read", candidate)
                self.assertEqual(code, 0, output)
                self.assertEqual(self.lines(output, "CROSSHASH"), ["1"])
            scrubbed = replays.strip_names(path)
            with open(path, "wb") as stream:
                stream.write(scrubbed)
            self.assertTrue(replays.read_payload(path)["cross_program_hash"])

    def test_full_state_checkpoint_preserves_live_bytes_and_rejects_invalid_pages(self):
        # Made-up ELF with the supported header identity and zero-initialized
        # data: the immutable-prefix guard must read a real reference fixture.
        elf = os.path.join(self.tmp, "state-reference.elf")
        header = bytearray(64)
        header[:6] = b"\x7fELF\x02\x02"
        struct.pack_into(">Q", header, 24, 0x447690)
        struct.pack_into(">Q", header, 32, 64)
        struct.pack_into(">HH", header, 54, 56, 1)
        ph = struct.pack(">II6Q", 1, 6, 120, 0x1008E000, 0, 0, 0xB80, 16)
        with open(elf, "wb") as stream:
            stream.write(header + ph)
            stream.truncate(5294536)
        result = subprocess.run([self.state_exe, elf], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS replay state checkpoint", result.stdout)
        layout = json.loads(self.lines(result.stdout, "LAYOUT")[0])
        self.assertEqual(layout["bytes"], 19572)
        self.assertEqual(layout["unresolved_state_items"], 0)
        offset = 0
        for region in layout["ranges"]:
            self.assertEqual(region["offset"], offset)
            offset += region["length"]
        self.assertEqual(offset, layout["bytes"])
        self.assertTrue(any(region.get("semantic") == "validated-crt" for region in layout["ranges"]))

    def synthetic_live(self, name, *, ended=False, buffered=False):
        """Only made-up format records; no game executable, input log or server."""
        def record(kind, payload):
            return struct.pack("<BI", kind, len(payload)) + payload

        def string(value):
            data = value.encode("utf-8")
            return struct.pack("<H", len(data)) + data

        data = bytearray(b"T5LIVE 1\n")
        if buffered:
            data += record(1, struct.pack("<8I", 1, 1, 0, 2, 1, 1234, 5678, 60)
                           + string("synthetic") + string("2026-10-31T00:00:00Z"))
            match = struct.pack("<I6I", 0, 0, 1, 1, 0, 0, 0)
            match += struct.pack("<12iQ", 9, 33, 0, 0, 1, 2, 27, 2, 0, -1, 0, 0, 0)
            match += string("A") + string("B") + struct.pack("<2I", 0, 0)
            data += record(5, match)
            # Two held frames: columns XOR the previous input; neutral axes stay zero.
            columns = bytes([0x20, 0]) + bytes(10) + bytes([0x40, 0]) + bytes(10)
            data += record(2, struct.pack("<2I", 0, 2) + columns)
            data += record(6, struct.pack("<IQ", 1, 0))
        if ended:
            data += record(7, string("synthetic end"))
        path = os.path.join(self.tmp, name + ".t5live")
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_live_end_before_the_first_fight_is_reported_without_advancing_frames(self):
        path = self.synthetic_live("end-before-fight", ended=True)
        code, out = self.run_exe("live-exit", path, "idle")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "IDLEEND"), ["synthetic end"])

    def test_live_stream_without_a_first_fight_or_end_keeps_waiting(self):
        path = self.synthetic_live("waiting-first-fight")
        code, out = self.run_exe("live-exit", path, "idle")
        self.assertEqual(code, 2, out)
        self.assertEqual(self.lines(out, "IDLEEND"), ["none"])

    def test_live_end_preserves_buffered_fight_then_ends_at_next_select(self):
        path = self.synthetic_live("buffered-end", ended=True, buffered=True)
        code, out = self.run_exe("live-exit", path, "buffered")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "BUFFERED_PENDING"), ["1"])
        self.assertEqual(self.lines(out, "BUFFERED_LINE"), ["9,33,27,2 buttons=0|0 names=A|B"])
        self.assertEqual(self.lines(out, "BUFFERED_INPUT"), ["32 64"])
        self.assertEqual(self.lines(out, "BUFFERED_FRAMES"), ["1 1 0"])
        self.assertEqual(self.lines(out, "IDLEEND"), ["synthetic end"])

    def test_live_input_and_sync_waits_poll_registered_local_cancellation(self):
        path = self.synthetic_live("cancel-empty-stream")
        for which in ("input-quit", "barrier-quit"):
            with self.subTest(which=which):
                code, out = self.run_exe("live-exit", path, which)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.lines(out, "QUITPOLLS"), ["1"])

    def test_native_replay_reader_preserves_legacy_reset_policy(self):
        inputs = [[NEUTRAL], [NEUTRAL]]
        matches = [{"start": 0, "end": 0, "p1": 9, "p2": 33, "stage": 20, "winner": None}]
        for version in range(1, 9):
            with self.subTest(version=version):
                path = os.path.join(self.tmp, "reset-policy-" + str(version) + replays.EXT)
                make_file(path, inputs, matches, version=version)
                code, output = self.run_exe("read", path)
                self.assertEqual(code, 0, output)
                self.assertEqual(self.lines(output, "SOFTRESET"), [str(int(version >= 7))])
                self.assertEqual(self.lines(output, "THROWBREAK"), [f"{int(version >= 8)} DELAY 1"])

    def test_native_throw_rule_uses_recorded_simulation_delay(self):
        inputs = [[NEUTRAL], [NEUTRAL]]
        matches = [{"start": 0, "end": 0, "p1": 9, "p2": 33, "stage": 20, "winner": None}]
        for rollback, rb_delay, expected in ((False, 2, 8), (True, 2, 2), (True, -1, 8)):
            with self.subTest(rollback=rollback, rb_delay=rb_delay):
                path = os.path.join(self.tmp, "simulation-delay" + replays.EXT)
                make_file(path, inputs, matches, version=8, delay=8, rb_delay=rb_delay, rollback=rollback)
                code, output = self.run_exe("read", path)
                self.assertEqual(code, 0, output)
                self.assertEqual(self.lines(output, "THROWBREAK"), [f"1 DELAY {expected}"])

    def test_start_capsule_round_index_and_wrong_build_fallback(self):
        folder = tempfile.mkdtemp(dir=self.tmp)
        code, output = self.run_exe("write", folder, "1000", "91")
        self.assertEqual(code, 0, output)
        path = self.lines(output, "FILE")[0]
        code, output = self.run_exe("capsule", path, "read")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.lines(output, "CAPSULE"), ["1 501 1024 165"])
        self.assertEqual(self.lines(output, "STARTMATCH"), ["2"])
        self.assertEqual(self.lines(output, "ROUND"), ["502"])
        code, output = self.run_exe("capsule", path, "wrong-build")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.lines(output, "CAPSULE"), ["0 0 0 0"])
        self.assertEqual(self.lines(output, "STARTMATCH"), ["1"])
        # A truncated zlib stream is ignored, leaving legacy playback available.
        with open(path + ".start2", "rb") as f:
            capsule = f.read()
        with open(path + ".start2", "wb") as f:
            f.write(capsule[:-8])
        code, output = self.run_exe("capsule", path, "read")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.lines(output, "CAPSULE"), ["0 0 0 0"])
        self.assertEqual(self.lines(output, "STARTMATCH"), ["1"])

    def test_playback_cursor_restores_mapping_and_keeps_takeover_unverified(self):
        folder = tempfile.mkdtemp(dir=self.tmp)
        code, output = self.run_exe("write", folder, "1000", "92")
        self.assertEqual(code, 0, output)
        path = self.lines(output, "FILE")[0]
        verdict = os.path.join(folder, "verdict.json")
        with mock.patch.dict(os.environ, {"T5_REPLAY_RESULT": verdict}):
            code, output = self.run_exe("capsule", path, "cursor")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.lines(output, "RESTORE"), ["1"])
        self.assertEqual(self.lines(output, "ACTUALLINE"), ["1"])
        self.assertEqual(self.lines(output, "CURSOR"), ["2 506 506"])
        self.assertEqual(self.lines(output, "BRANCHLOCAL"), ["1 1 0"])
        self.assertEqual(self.lines(output, "CORRUPTCURSOR"), ["0"])
        with open(verdict, encoding="utf-8") as f:
            result = json.load(f)
        self.assertFalse(result["identical"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["unverified_from"], 451)  # barrier introduced an offset of 100 before takeover
        self.assertEqual([m["n"] for m in result["matches"]], [2])

    def test_names_off_does_not_persist_raw_memory_capsules(self):
        folder = tempfile.mkdtemp(dir=self.tmp)
        with mock.patch.dict(os.environ, {"T5_REPLAY_NAMES": "0"}):
            code, output = self.run_exe("write", folder, "1000", "92")
        self.assertEqual(code, 0, output)
        path = self.lines(output, "FILE")[0]
        self.assertTrue(os.path.isfile(path))
        self.assertFalse(os.path.exists(path + ".start1"))
        self.assertFalse(os.path.exists(path + ".start2"))
        self.assertEqual(replays.read_payload(path)["matches"][0]["names"], ["", ""])

    def test_game_writes_what_python_reads_and_back(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        code, out = self.run_exe("write", d, "3000", "0x5eed")
        self.assertEqual(code, 0, out)
        path = self.lines(out, "FILE")[0]
        digest = int(self.lines(out, "DIGEST")[0], 16)
        p = replays.read_payload(path)
        self.assertEqual(p["frames"], 3000)
        self.assertEqual(fnv_digest(zip(p["inputs"][0], p["inputs"][1])), digest)
        self.assertTrue(p["rollback"])
        self.assertEqual((p["slot"], p["delay"], p["rb_delay"], p["seed"]), (1, 2, 1, 0x1234ABCD))
        self.assertEqual([b["kind"] for b in p["sync_points"]], [2, 4, 5])
        self.assertEqual(p["hash_every"], 30)
        self.assertEqual(len(p["hashes"]), 100)
        h = replays.read_header(path)
        m1, m2 = h["matches"]
        self.assertEqual((m1["p1"], m1["p2"], m1["b1"], m1["b2"], m1["stage"], m1["rounds"], m1["pick"]), (9, 33, 2, 4, 27, 2, 30))
        self.assertEqual((m1["winner"], m1["score"], m1["hash"], m1["complete"]), (1, [0, 2], "0123456789abcdef", True))
        self.assertEqual((m2["winner"], m2["score"], m2["desync"], m2["start"]), (0, [2, 1], 3, 1500))
        self.assertEqual(m1["names"], ["Alpha One", "B\u00e9ta"])
        self.assertEqual(h["build"], "test-build-id")
        self.assertEqual(m1["round_marks"], [2])
        self.assertEqual(m2["round_marks"], [1502])
        # the game reads it back: every frame's inputs, the lines, the sync points
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        frames = list(zip(p["inputs"][0], p["inputs"][1]))
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16), fnv_digest(frames))
        self.assertEqual(self.lines(out, "LINE"), ["1 9,33,27,2 buttons=2|4 pick=30 names=Alpha%20One|B%C3%A9ta",
                                                   "2 9,33,27,2 buttons=2|1 train=1 life=70|100 "
                                                   "names=Alpha%20One|B%C3%A9ta"])
        self.assertEqual(len(self.lines(out, "BARRIER")), 3)
        # format 3: match 1's custom costume blocks (P1 a pattern, P2 none), match 2 without any
        blocks = bytes((i * 13 + 1) & 0xFF for i in range(0x108)) + bytes(0x108)
        self.assertEqual(p["version"], 8)
        self.assertEqual(p["matches"][0]["costumes"], [blocks[:0x108].hex(), blocks[0x108:].hex()])
        # format 5: match 2 is a training fight with P1 at 70 % health (match 1: no rules)
        self.assertEqual((p["matches"][0]["training"], p["matches"][0]["life"]), (False, [100, 100]))
        self.assertEqual((p["matches"][1]["training"], p["matches"][1]["life"]), (True, [70, 100]))
        # Current recordings use format 8 even when automatic skipping stays off.
        self.assertFalse(any(m["auto_skip_after_round"] for m in p["matches"]))
        self.assertNotIn("training", m1)
        self.assertEqual((m2["training"], m2["life"]), (True, [70, 100]))
        # format 4: the select seed mixes the match number; a session without T5_NET_UNLOCKS is closed
        self.assertTrue(p["select_mix"])
        self.assertEqual(p["unlocks"], "closed")
        self.assertEqual(self.lines(out, "FLAGS"), ["select_mix 1 unlocks_open 0"])
        self.assertIsNone(p["matches"][1]["costumes"])
        fnv = 1469598103934665603
        for v in blocks:
            fnv = ((fnv ^ v) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
        self.assertEqual(self.lines(out, "COSTUMES"), [f"1 {fnv:016x}", "2 none"])
        # and a copy without names (problem report) still plays, with no names in its lines
        stripped = os.path.join(d, "stripped" + replays.EXT)
        with open(stripped, "wb") as f:
            f.write(replays.strip_names(path))
        code, out = self.run_exe("read", stripped)
        self.assertEqual(code, 0, out)
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16), fnv_digest(frames))
        self.assertEqual(self.lines(out, "LINE")[0], "1 9,33,27,2 buttons=2|4 pick=30")
        self.assertEqual(self.lines(out, "COSTUMES"), [f"1 {fnv:016x}", "2 none"], "the costumes stay in a copy")
        self.assertEqual(replays.read_payload(stripped)["matches"][0]["costumes"], p["matches"][0]["costumes"])
        self.assertEqual(self.lines(out, "LINE")[1], "2 9,33,27,2 buttons=2|1 train=1 life=70|100",
                         "the rules stay in a copy")

    def test_enabled_skip_keeps_guarded_file_and_live_rematch_together(self):
        """Current throw timing uses format 8 / SESSION4, rejecting old readers before any MATCH."""
        if os.path.join(ROOT, "lobby") not in sys.path:
            sys.path.append(os.path.join(ROOT, "lobby"))
        from t5lobby import spectate
        directory = tempfile.mkdtemp(dir=self.tmp)
        live = os.path.join(directory, "enabled.t5live")
        with mock.patch.dict(os.environ, {"T5_TEST_AUTO_SKIP": "1"}):
            os.environ.pop("T5_AUTO_SKIP_AFTER_ROUND", None)  # match 2 introduces automatic skip; SESSION3 guards both matches
            code, out = self.run_exe("write", directory, "1000", "0x77", live)
        self.assertEqual(code, 0, out)
        path = self.lines(out, "FILE")[0]
        payload, header = replays.read_payload(path), replays.read_header(path)
        self.assertEqual((payload["version"], header["format"]), (8, 8))
        self.assertFalse(payload["matches"][0]["auto_skip_after_round"])
        self.assertTrue(payload["matches"][1]["auto_skip_after_round"])
        self.assertTrue(header["matches"][1]["auto_skip_after_round"])
        with open(live, "rb") as source:
            raw = source.read()
        parser = spectate.LiveParser()
        self.assertEqual(parser.feed(raw), raw)
        self.assertTrue(parser.ready and parser.ended)
        self.assertEqual(parser.session["version"], 4)
        self.assertFalse(parser.matches[0]["auto_skip_after_round"])
        self.assertTrue(parser.matches[1]["auto_skip_after_round"])
        offset, match_indices = len(spectate.MAGIC), []
        while offset + 5 <= len(raw):
            kind, size = struct.unpack_from("<BI", raw, offset)
            if size > 1 << 24:   # the legacy native parser stops before any reset-filtered MATCH
                break
            if kind == spectate.R_MATCH:
                match_indices.append(struct.unpack_from("<I", raw, offset + 5)[0])
            offset += 5 + size
        self.assertEqual((kind, size), (spectate.R_RULES_GUARD, spectate.RULES_GUARD_SIZE))
        self.assertEqual(match_indices, [])
        next_kind, _ = struct.unpack_from("<BI", raw, offset + 5)
        self.assertEqual(next_kind, spectate.R_SESSION)
        self.assertEqual(struct.unpack_from("<I", raw, offset + 10)[0], 4)
        for source in (path, live):
            code, out = self.run_exe("read", source)
            self.assertEqual(code, 0, out)
            self.assertIn("auto_skip_after_round=1", "\n".join(self.lines(out, "LINE")))

    def test_live_stream_plays_like_the_file(self):
        """Spectating (docs/SPECTATE.md): the live stream written next to the replay holds the same session --
        Python's parser reads it whole, and the game's growing-file playback gives the same inputs, fight
        lines and sync points as the replay file."""
        if os.path.join(ROOT, "lobby") not in sys.path:
            sys.path.append(os.path.join(ROOT, "lobby"))     # (appended: lobby/run.py must not shadow tools/smoke/run.py)
        from t5lobby import spectate
        d = tempfile.mkdtemp(dir=self.tmp)
        live = os.path.join(d, "live.t5live")
        code, out = self.run_exe("write", d, "3000", "0x5eed", live)
        self.assertEqual(code, 0, out)
        path = self.lines(out, "FILE")[0]
        p = spectate.LiveParser()
        with open(live, "rb") as f:
            data = f.read()
        self.assertEqual(p.feed(data), data)                 # whole records only
        self.assertTrue(p.ready and p.ended)
        self.assertEqual((p.frames, len(p.matches), p.end_why), (3000, 2, "test end"))
        self.assertEqual((p.session["slot"], p.session["rollback"], p.session["hash_every"]), (1, True, 30))
        self.assertEqual((p.matches[0]["winner"], p.matches[1]["winner"], p.matches[1]["start"]), (1, 0, 1500))
        code1, out1 = self.run_exe("read", path)
        code2, out2 = self.run_exe("read", live)
        self.assertEqual((code1, code2), (0, 0), out2)
        for tag in ("DIGESTPLUS", "LINE", "BARRIER", "SLOT", "COSTUMES"):
            self.assertEqual(self.lines(out2, tag), self.lines(out1, tag), tag)
        self.assertIn("watching the live stream", out2)
        # custom costumes (format 3 matches in the MATCH records): a spectator's game writes the blocks the live
        # match fought in (match 1: P1's pattern, P2 none; match 2: none recorded)
        self.assertEqual(self.lines(out2, "COSTUMES")[1], "2 none")
        self.assertNotEqual(self.lines(out2, "COSTUMES")[0], "1 none")
        blocks = bytes((i * 13 + 1) & 0xFF for i in range(0x108)) + bytes(0x108)
        self.assertEqual(p.matches[0]["costumes"], [blocks[:0x108].hex(), blocks[0x108:].hex()])
        self.assertIsNone(p.matches[1]["costumes"])
        # cut short (the stream stopped in the middle of a record, no END): what is whole still plays
        cut = os.path.join(d, "cut.t5live")
        with open(cut, "wb") as f:
            f.write(data[:len(data) // 2] + spectate.end_record("stopped")[:3])
        os.environ["T5_REPLAY_LIVE_TIMEOUT"] = "5"           # (nothing more comes: it ends after 5 s)
        try:
            code, out = self.run_exe("read", cut)
        finally:
            del os.environ["T5_REPLAY_LIVE_TIMEOUT"]
        self.assertEqual(code, 0, out)
        self.assertIn("SLOT 1 DELAY 2 ROLLBACK 1", out)
        self.assertIn("nothing new for 5 s", out)

    def test_live_stream_of_a_restarted_session(self):
        """The relay fallback (docs/NETPLAY.md "When Windows Firewall blocks the game"): the match's first session
        never shook hands and ended; the same match's session started again on the same live file (the same stream
        id). The first leaves nothing but the magic -- no LAST, no END -- so the stream an uploader read on from there
        is the second session's, whole and in order."""
        if os.path.join(ROOT, "lobby") not in sys.path:
            sys.path.append(os.path.join(ROOT, "lobby"))
        from t5lobby import spectate
        d = tempfile.mkdtemp(dir=self.tmp)
        live = os.path.join(d, "live.t5live")
        code, out = self.run_exe("restart", d, "900", "0x77", live)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "SIZE1"), [str(len(spectate.MAGIC))])
        self.assertIn("ended before the handshake", out)
        with open(live, "rb") as f:
            data = f.read()
        p = spectate.LiveParser()
        self.assertEqual(p.feed(data), data)
        self.assertTrue(p.ready and p.ended and p.bad is None)
        self.assertEqual((p.frames, len(p.matches), p.end_why), (900, 2, "test end"))
        # what an uploader that had read the first session's magic sends on is exactly the rest
        self.assertEqual(data[:len(spectate.MAGIC)], spectate.MAGIC)
        code2, out2 = self.run_exe("read", live)
        self.assertEqual(code2, 0, out2)
        self.assertIn("watching the live stream", out2)

    def test_game_reads_a_python_file(self):
        ins = sample_inputs(777, seed=3)
        path = os.path.join(self.tmp, "py" + replays.EXT)
        make_file(path, ins, [{"start": 0, "end": 700, "p1": 17, "p2": 6, "stage": 27, "winner": 0, "score": (2, 0)}],
                  bars=[{"kind": 2, "f": 195, "nf": 195, "seed": 5}], slot=1)
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertIn("SLOT 1 DELAY 2 ROLLBACK 1", out)
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16),
                         fnv_digest(list(zip(ins[0], ins[1]))))

    def test_format_4_keeps_the_match_kind(self):
        """A casual session (T5_NET_UNLOCKS=open: Jinpachi and the random cell offered) plays back with the same
        grid; the JSON line says so."""
        d = tempfile.mkdtemp(dir=self.tmp)
        os.environ["T5_NET_UNLOCKS"] = "open"
        try:
            code, out = self.run_exe("write", d, "600", "0x77")
        finally:
            del os.environ["T5_NET_UNLOCKS"]
        self.assertEqual(code, 0, out)
        path = self.lines(out, "FILE")[0]
        p = replays.read_payload(path)
        self.assertEqual((p["version"], p["select_mix"], p["unlocks"]), (8, True, "open"))
        self.assertEqual(replays.read_header(path)["unlocks"], "open")
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "FLAGS"), ["select_mix 1 unlocks_open 1"])

    def test_format_4_files_have_no_rules(self):
        """1.1.4 files (format 4) have no rules word: no training, both at 100 % -- and they play as before."""
        ins = sample_inputs(400, seed=6)
        path = os.path.join(self.tmp, "v4" + replays.EXT)
        make_file(path, ins, [{"start": 0, "end": 300, "p1": 3, "p2": 4, "stage": 20, "winner": 0}], version=4)
        p = replays.read_payload(path)
        self.assertEqual((p["version"], p["matches"][0]["training"], p["matches"][0]["life"]), (4, False, [100, 100]))
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertNotIn("train=", self.lines(out, "LINE")[0])
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16), fnv_digest(list(zip(ins[0], ins[1]))))

    def test_format_5_rules_from_python(self):
        """A format 5 file with a handicap match: the game's line carries life=, and no train= without training."""
        ins = sample_inputs(300, seed=8)
        path = os.path.join(self.tmp, "v5" + replays.EXT)
        make_file(path, ins, [{"start": 0, "end": 250, "p1": 3, "p2": 4, "stage": 20, "winner": 1,
                               "rules": 50 << 8 | 90 << 16}], version=5)
        self.assertEqual(replays.read_payload(path)["matches"][0]["life"], [50, 90])
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertIn(" life=50|90", self.lines(out, "LINE")[0])
        self.assertNotIn("train=", self.lines(out, "LINE")[0])

    def test_format_3_files_play_as_recorded(self):
        """1.1.3 files (format 3): one select seed for the whole session (no match number mixed in) and the
        closed grid, as they were recorded -- and the same inputs as before."""
        ins = sample_inputs(400, seed=5)
        path = os.path.join(self.tmp, "v3" + replays.EXT)
        make_file(path, ins, [{"start": 0, "end": 300, "p1": 19, "p2": 19, "stage": 20, "winner": 1}], version=3)
        p = replays.read_payload(path)
        self.assertEqual((p["version"], p["select_mix"], p["unlocks"]), (3, False, "closed"))
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "FLAGS"), ["select_mix 0 unlocks_open 0"])
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16), fnv_digest(list(zip(ins[0], ins[1]))))

    def test_format_1_files_still_play(self):
        """Development files of format 1 had no last frame: the playback stops the input delay before the end
        of the inputs (the frames a game decides ahead and never ran)."""
        ins = sample_inputs(300, seed=4)
        path = os.path.join(self.tmp, "v1" + replays.EXT)
        make_file(path, ins, [{"start": 0, "end": 250, "p1": 1, "p2": 2, "stage": 20, "winner": 0}], version=1)
        self.assertEqual(replays.read_payload(path)["last_frame"], 300 - 1 - 1)     # rollback delay 1
        code, out = self.run_exe("read", path)
        self.assertEqual(code, 0, out)
        self.assertEqual(int(self.lines(out, "DIGESTPLUS")[0], 16), fnv_digest(list(zip(ins[0], ins[1]))[:299]))
        self.assertEqual(replays.read_payload(path)["inputs"][0], ins[0])
        stripped = os.path.join(self.tmp, "v1s" + replays.EXT)
        with open(stripped, "wb") as f:
            f.write(replays.strip_names(path))
        self.assertEqual(replays.read_payload(stripped)["matches"][0]["names"], ["", ""])

    def test_damaged_files_are_refused_with_a_reason(self):
        good = os.path.join(self.tmp, "g" + replays.EXT)
        make_file(good, sample_inputs(50), [{"start": 0, "end": 40, "p1": 1, "p2": 2, "stage": 20, "winner": 0}])
        with open(good, "rb") as f:
            data = f.read()
        cases = {"not a T5DR replay": b"hello", "no data after the header": replays.MAGIC + b"{}",
                 "the data is damaged": data[:-40] + b"x" * 40}
        for why, blob in cases.items():
            p = os.path.join(self.tmp, "bad" + replays.EXT)
            with open(p, "wb") as f:
                f.write(blob)
            code, out = self.run_exe("read", p)
            self.assertEqual(code, 2, out)
            self.assertIn("ERROR " + why, out)
        code, out = self.run_exe("read", os.path.join(self.tmp, "missing" + replays.EXT))
        self.assertIn("ERROR the file cannot be opened", out)

    def test_a_header_the_playback_cannot_use_is_refused(self):
        """review-112: a damaged or hand-made file with a player side other than 0/1, an input delay outside
        0..30, or a match with a character / stage id the game does not have must be refused with a reason --
        the playback indexes the two players by the side and fills its input ring up to the delay (memory
        outside both), and an unknown character left the playback waiting at the title for ever."""
        ins = sample_inputs(60)
        good = [{"start": 0, "end": 50, "p1": 1, "p2": 2, "stage": 20, "winner": 0}]
        cases = {"broken header (player side)": dict(slot=2),
                 "broken header (input delay)": dict(delay=31),
                 "broken header (input delay) ": dict(rb_delay=200),
                 "broken match table": dict(matches=[dict(good[0], p2=36)]),
                 "broken match table ": dict(matches=[dict(good[0], stage=35)]),
                 "broken match table  ": dict(matches=[dict(good[0], stage=38)])}
        for why, kw in cases.items():
            p = os.path.join(self.tmp, "hdr" + replays.EXT)
            make_file(p, ins, kw.pop("matches", good), **kw)
            code, out = self.run_exe("read", p)
            self.assertEqual(code, 2, (why, out))
            self.assertIn("ERROR " + why.strip(), out)
        # the edges still play: side 1, delay 30, rollback delay unknown (-1), random stage, the last character
        p = os.path.join(self.tmp, "edge" + replays.EXT)
        make_file(p, ins, [dict(good[0], p1=35, stage=-1)], slot=1, delay=30, rb_delay=-1)
        code, out = self.run_exe("read", p)
        self.assertEqual(code, 0, out)
        self.assertIn("SLOT 1 DELAY 30", out)
        # Inferno (37) is a stage of the game like 0..34
        make_file(p, ins, [dict(good[0], stage=37)])
        code, out = self.run_exe("read", p)
        self.assertEqual(code, 0, out)

    def test_a_slower_load_renumbers_the_frames(self):
        """A sync point this game reaches later than the recording continues at its own frame; the recorded
        frames are then found that many frames on (and an earlier arrival jumps to the recorded frame)."""
        path = os.path.join(self.tmp, "map" + replays.EXT)
        make_file(path, sample_inputs(400), [{"start": 0, "end": 300, "p1": 1, "p2": 2, "stage": 20, "winner": 0}],
                  bars=[{"kind": 2, "f": 190, "nf": 195, "seed": 5}, {"kind": 1, "f": 300, "nf": 300, "seed": 6}])
        code, out = self.run_exe("map", path, "0:199", "1:304")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.lines(out, "MAP"), ["0 199 199", "1 304 304"])     # 4 frames later: renumbered, then in step
        code, out = self.run_exe("map", path, "0:180", "1:300")
        self.assertEqual(self.lines(out, "MAP"), ["0 180 195", "1 300 300"])     # earlier: on to the recorded frame


if __name__ == "__main__":
    unittest.main()
