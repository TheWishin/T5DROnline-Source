#!/usr/bin/env python3
"""The whole test suite in several processes at the same time.

    python tests/parallel_unittest.py [--jobs N] [--timeout SECONDS] [--logs DIR] [-s DIR]

The same tests as `python -m unittest discover -s tests`, which takes more than an hour on a busy PC: every test
module gets a process of its own (tests/ci_unittest.py: a deadline, and its whole process tree ends with it), the
slowest ones start first, and the window suites in SPLIT run in several parts. A module therefore never sees what
another one left behind; CI still runs them one after the other in one process.

Nothing is retried. The run fails when a test fails, when a process dies or runs into its deadline, and when the
number of tests that ran is not the number unittest discovers: no test gets lost in the splitting.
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

# module: parts. The suites that walk through the launcher's windows, minutes each. The parts are made of whole tests.
SPLIT = {"test_layout_lobby_entry": 11, "test_i18n": 8, "test_font_fallback": 3}
# Slow in one piece: they start early, so that they do not run alone at the end.
SLOW = ("test_layout_overlap", "test_search_cli", "test_settings_scroll", "test_online_ui_walk", "test_updater",
        "test_replays", "test_compile_robust", "test_tk_gc", "test_controls_players_layout", "test_report_send")
TAIL = 60               # lines of a failed part's log shown at the end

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
    mods[mod] = {"ids": [t.id() for t in tests],
                 "named": all(t.id().startswith(mod + ".") for t in tests)}
json.dump({"whole": whole, "modules": mods}, open(sys.argv[2], "w", encoding="utf-8"))
'''


def discover(start):
    """{"whole": tests unittest finds, "modules": {module: {"ids": [...], "named": bool, "skipped": reason}}}"""
    with tempfile.TemporaryDirectory(prefix="t5dr_suite_") as d:
        out = os.path.join(d, "tests.json")
        r = subprocess.run([sys.executable, "-B", "-c", DISCOVER, start, out], cwd=ROOT, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not os.path.exists(out):
            sys.exit("the test modules could not be listed:\n" + r.stdout[-4000:])
        with open(out, encoding="utf-8") as f:
            return json.load(f)


def make_parts(modules, split):
    """[(title, module, names for ci_unittest.py, number of tests)], the slowest first."""
    parts = []
    for mod, m in modules.items():
        if m.get("skipped") is not None:
            continue
        n = min(split.get(mod, 1), len(m["ids"]) or 1)
        if n > 1 and m["named"]:
            for i in range(n):
                ids = m["ids"][i::n]
                parts.append((f"{mod} ({i + 1}/{n})", mod, ids, len(ids)))
        else:
            parts.append((mod, mod, [mod], len(m["ids"])))
    order = {mod: i for i, mod in enumerate(list(split) + list(SLOW))}
    return sorted(parts, key=lambda p: order.get(p[1], len(order)))


def run_part(part, start, timeout, logs):
    title, _mod, names, expected = part
    log = os.path.join(logs, re.sub(r"[^\w.-]+", "_", title).strip("_") + ".log")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.setdefault("T5_LAYOUT_JOBS", "3")            # test_layout_lobby_entry: three windows at a time
    env["PYTHONPATH"] = os.pathsep.join([start] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    t0 = time.monotonic()
    with open(log, "wb") as f:
        rc = subprocess.run([sys.executable, "-B", RUNNER, "--timeout", f"{timeout:g}"] + names, cwd=ROOT, env=env,
                            stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    ran = re.findall(r"^Ran (\d+) tests? in ", text, re.M)
    ran = int(ran[-1]) if ran else 0
    why = ""
    if rc:
        why = "deadline" if rc == 124 else f"exit {rc}"
    elif ran != expected:
        why = f"{ran} tests ran, {expected} are in it"
    return {"title": title, "ran": ran, "why": why, "secs": time.monotonic() - t0, "log": log, "text": text}


def main(argv=None):
    cpus = os.cpu_count() or 2
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=max(1, min(10, cpus // 3)),
                    help="processes at the same time (default: a third of the logical processors, at most 10)")
    ap.add_argument("--timeout", type=float, default=2400.0, help="deadline of one part in seconds (default 2400)")
    ap.add_argument("--logs", help="keep one log per part in this folder")
    ap.add_argument("-s", "--start-directory", default=HERE, help="where the test*.py are (default: this folder)")
    a = ap.parse_args(argv)
    if a.jobs < 1:
        ap.error("--jobs must be at least 1")
    start = os.path.abspath(a.start_directory)
    t0 = time.monotonic()
    found = discover(start)
    parts = make_parts(found["modules"], SPLIT)
    skipped = {m: v["skipped"] for m, v in found["modules"].items() if v.get("skipped") is not None}
    print(f"{found['whole']} tests in {len(found['modules'])} modules, {len(parts)} parts, {a.jobs} at the same time",
          flush=True)
    for mod, why in sorted(skipped.items()):
        print(f"   skipped as a whole: {mod} ({why})", flush=True)
    with tempfile.TemporaryDirectory(prefix="t5dr_suite_") as tmp:
        logs = os.path.abspath(a.logs) if a.logs else tmp
        os.makedirs(logs, exist_ok=True)
        done = []
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
            for f in concurrent.futures.as_completed([pool.submit(run_part, p, start, a.timeout, logs)
                                                      for p in parts]):
                r = f.result()
                done.append(r)
                print(f"[{len(done):3d}/{len(parts)}] {'FAIL' if r['why'] else 'ok  '} {r['title']}: "
                      f"{r['ran']} tests, {r['secs']:.0f} s{' -- ' + r['why'] if r['why'] else ''}", flush=True)
    bad = sorted((r for r in done if r["why"]), key=lambda r: r["title"])
    for r in bad:
        print(f"\n== {r['title']}: {r['why']}\n" + "\n".join(r["text"].rstrip().splitlines()[-TAIL:]), flush=True)
    ran = sum(r["ran"] for r in done) + len(skipped)
    slow = ", ".join(f"{r['title']} {r['secs']:.0f} s" for r in sorted(done, key=lambda r: -r["secs"])[:6])
    print(f"\nRan {ran} of {found['whole']} tests in {time.monotonic() - t0:.0f} s; slowest: {slow}")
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
