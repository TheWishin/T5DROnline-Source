#!/usr/bin/env python3
"""The whole test suite in several processes at the same time.

    python tests/parallel_unittest.py [--jobs N] [--windows N] [--timeout SECONDS] [--logs DIR] [-s DIR]

The same tests as `python -m unittest discover -s tests`, which takes more than an hour on a busy PC: every test
module gets a process of its own (tests/ci_unittest.py: a deadline, and its whole process tree ends with it). A
module therefore never sees what another one left behind; CI still runs them one after the other in one process.

The suites in WINDOWS walk through every window of the launcher. They have a lane of their own, one at a time:
Windows lets one program at a time lay out text, so four walks at once take four times as long each (measured:
10 s alone, 42 s with three others), and with thirty of them text came out wider than it had been measured.

Nothing is retried. The run fails when a test fails, when a process dies or runs into its deadline, and when the
number of tests that ran is not the number unittest discovers: no test gets lost.
"""
import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RUNNER = os.path.join(HERE, "ci_unittest.py")

# The suites that walk through the launcher's windows, minutes each; the longest first.
WINDOWS = ("test_layout_lobby_entry", "test_i18n", "test_font_fallback", "test_layout_overlap")
# The slowest of the others: they start first, so that they do not run alone at the end.
SLOW = ("test_search_cli", "test_settings_scroll", "test_online_ui_walk", "test_updater", "test_replays",
        "test_compile_robust", "test_tk_gc", "test_controls_players_layout", "test_report_send")
TAIL = 60               # lines of a failed module's log shown at the end

# Per module file what unittest finds in it (in a process of its own: discovery imports every module).
DISCOVER = r'''
import json, os, sys, unittest
start = sys.argv[1]
loader = unittest.TestLoader()
whole = loader.discover(start).countTestCases()
def flat(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flat(t)
        else:
            yield t
mods = {}
for name in sorted(os.listdir(start)):
    if not (name.startswith("test") and name.endswith(".py")):
        continue
    mod = name[:-3]
    try:
        tests = list(flat(loader.loadTestsFromName(mod)))
    except unittest.SkipTest as e:
        mods[mod] = {"skipped": str(e), "ids": []}
        continue
    mods[mod] = {"ids": [t.id() for t in tests]}
json.dump({"whole": whole, "modules": mods}, open(sys.argv[2], "w", encoding="utf-8"))
'''


def discover(start):
    """{"whole": tests unittest finds, "modules": {module: {"ids": [...], "skipped": reason when it is}}}"""
    with tempfile.TemporaryDirectory(prefix="t5dr_suite_") as d:
        out = os.path.join(d, "tests.json")
        r = subprocess.run([sys.executable, "-B", "-c", DISCOVER, start, out], cwd=ROOT, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not os.path.exists(out):
            sys.exit("the test modules could not be listed:\n" + r.stdout[-4000:])
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def make_parts(modules):
    """[(module, ids of its tests)] for the modules that are not skipped as a whole, the slowest first."""
    order = {mod: i for i, mod in enumerate(WINDOWS + SLOW)}
    return sorted(((mod, m["ids"]) for mod, m in modules.items() if m.get("skipped") is None),
                  key=lambda p: order.get(p[0], len(order)))


def run_part(part, start, timeout, logs):
    mod, ids = part
    log = os.path.join(logs, mod + ".log")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env["PYTHONPATH"] = os.pathsep.join([start] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    t0 = time.monotonic()
    with open(log, "wb") as f:
        rc = subprocess.run([sys.executable, "-B", RUNNER, "--timeout", f"{timeout:g}", mod], cwd=ROOT, env=env,
                            stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    ran = re.findall(r"^Ran (\d+) tests? in ", text, re.M)
    ran = int(ran[-1]) if ran else 0
    whole = [name + "." for line in re.findall(r"^== skipped as a whole: (.+)$", text, re.M)
             for name in line.split(", ")]
    off = sum(i.startswith(tuple(whole)) for i in ids) if whole else 0      # setUpClass skipped their class
    skips = re.search(r"^== why tests were skipped.*\n((?: +\d+ x .+\n?)+)", text, re.M)
    why = ""
    if rc:
        why = "deadline" if rc == 124 else f"exit {rc}"
    elif ran + off != len(ids):
        why = f"{ran} tests ran and {off} were skipped with their class, {len(ids)} are in it"
    return {"title": mod, "ran": ran, "off": off, "skips": skips.group(1).splitlines() if skips else [],
            "why": why, "secs": time.monotonic() - t0, "log": log, "text": text}


def main(argv=None):
    cpus = os.cpu_count() or 2
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=max(1, min(10, cpus // 3)),
                    help="processes at the same time (default: a third of the logical processors, at most 10)")
    ap.add_argument("--windows", type=int, default=1, help="window suites at the same time beside them (default 1)")
    ap.add_argument("--timeout", type=float, default=7200.0, help="deadline of one module in seconds (default 7200)")
    ap.add_argument("--logs", help="keep one log per module in this folder")
    ap.add_argument("-s", "--start-directory", default=HERE, help="where the test*.py are (default: this folder)")
    a = ap.parse_args(argv)
    if a.jobs < 1 or a.windows < 1:
        ap.error("--jobs and --windows must be at least 1")
    start = os.path.abspath(a.start_directory)
    t0 = time.monotonic()
    found = discover(start)
    parts = make_parts(found["modules"])
    skipped = {m: v["skipped"] for m, v in found["modules"].items() if v.get("skipped") is not None}
    print(f"{found['whole']} tests in {len(found['modules'])} modules, {a.jobs} modules at the same time, the window "
          f"suites {a.windows} at a time beside them", flush=True)
    for mod, why in sorted(skipped.items()):
        print(f"   skipped as a whole: {mod} ({why})", flush=True)
    with tempfile.TemporaryDirectory(prefix="t5dr_suite_") as tmp:
        logs = os.path.abspath(a.logs) if a.logs else tmp
        os.makedirs(logs, exist_ok=True)
        done = []
        pool = concurrent.futures.ThreadPoolExecutor
        with pool(a.windows) as windows, pool(a.jobs) as others:
            for f in concurrent.futures.as_completed(
                    [(windows if p[0] in WINDOWS else others).submit(run_part, p, start, a.timeout, logs)
                     for p in parts]):
                r = f.result()
                done.append(r)
                print(f"[{len(done):3d}/{len(parts)}] {'FAIL' if r['why'] else 'ok  '} {r['title']}: "
                      f"{r['ran']} tests{', %d skipped with their class' % r['off'] if r['off'] else ''}, "
                      f"{r['secs']:.0f} s{' -- ' + r['why'] if r['why'] else ''}", flush=True)
    if any(r["skips"] for r in done):
        print("\n== why tests were skipped")
        for r in sorted(done, key=lambda r: r["title"]):
            for line in r["skips"]:
                print(line)
    bad = sorted((r for r in done if r["why"]), key=lambda r: r["title"])
    for r in bad:
        print(f"\n== {r['title']}: {r['why']}\n" + "\n".join(r["text"].rstrip().splitlines()[-TAIL:]), flush=True)
    off = sum(r["off"] for r in done) + len(skipped)
    ran = sum(r["ran"] for r in done) + off
    slow = ", ".join(f"{r['title']} {r['secs']:.0f} s" for r in sorted(done, key=lambda r: -r["secs"])[:6])
    print(f"\nRan {ran} of {found['whole']} tests in {time.monotonic() - t0:.0f} s"
          f"{', %d of them skipped with their class or module' % off if off else ''}; slowest: {slow}")
    if ran != found["whole"]:
        print("FAILED: not every test ran")
        return 1
    if bad:
        print("FAILED: " + ", ".join(r["title"] for r in bad))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
