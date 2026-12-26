#!/usr/bin/env python3
"""Run one fixed lobby CI shard, checking that every module belongs to exactly one.

All shards validate the complete manifest before running. New, removed or renamed
test modules therefore require an explicit manifest edit, rather than silently
losing tests. Each module still runs in its own ci_unittest.py process.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests" / "lobby_shards.json"
TESTS = ROOT / "lobby" / "tests"
SHARD_IDS = ("1", "2", "3")


def validate(shards, modules):
    """Raise ValueError for an incomplete, stale, duplicate or malformed list."""
    if not isinstance(shards, dict) or set(shards) != set(SHARD_IDS):
        raise ValueError(f"expected exactly shards {', '.join(SHARD_IDS)}")
    assigned = []
    for shard, names in shards.items():
        if not isinstance(names, list) or not names or not all(
                isinstance(name, str) and name.startswith("test_") and name.isidentifier()
                for name in names):
            raise ValueError(f"shard {shard} must be a nonempty list of module basenames")
        assigned.extend(names)
    counts = Counter(assigned)
    missing = sorted(set(modules) - counts.keys())
    stale = sorted(counts.keys() - set(modules))
    duplicates = sorted(name for name, count in counts.items() if count != 1)
    problems = []
    for label, names in (("unassigned", missing), ("stale", stale), ("duplicate", duplicates)):
        if names:
            problems.append(f"{label}: {', '.join(names)}")
    if problems:
        raise ValueError("; ".join(problems))


def load_shards():
    with MANIFEST.open(encoding="utf-8") as source:
        shards = json.load(source)
    validate(shards, [path.stem for path in TESTS.glob("test_*.py")])
    return shards


def run_shard(names):
    failed = []
    for name in names:
        print(f"::group::{name}", flush=True)
        started = time.monotonic()
        rc = subprocess.call([sys.executable, str(ROOT / "tests" / "ci_unittest.py"), "-v", name],
                             cwd=TESTS)
        print(f"::endgroup::\nLOBBY_MODULE {name} exit={rc} seconds={time.monotonic() - started:.3f}", flush=True)
        if rc:
            failed.append(name)
            print(f"::error::lobby {name} failed (exit {rc})", flush=True)
    print(f"LOBBY_SHARD modules={len(names)} failed={len(failed)}: {', '.join(failed) or 'none'}", flush=True)
    return int(bool(failed))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", choices=SHARD_IDS)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--list", action="store_true", help="list selected modules without running them")
    args = parser.parse_args(argv)
    try:
        shards = load_shards()
    except (OSError, ValueError) as error:
        print(f"::error::invalid lobby shard manifest: {error}", file=sys.stderr, flush=True)
        return 1
    print("Lobby shard coverage OK: " + ", ".join(f"{key}={len(shards[key])}" for key in SHARD_IDS), flush=True)
    if args.validate_only:
        return 0
    if args.shard is None:
        parser.error("--shard is required unless --validate-only is used")
    if args.list:
        print("\n".join(shards[args.shard]))
        return 0
    return run_shard(shards[args.shard])


if __name__ == "__main__":
    sys.exit(main())
