#!/usr/bin/env python3
"""Check the dummy's guard + wake-up in the game (1.2.4; docs/TRAINING.md "Guard and wake-up").

    python tools/practice_wakeup_check.py [--exe build/cmake/t5dr.exe] [--root DIR] [--out DIR] [--keep]

Starts the game through the smoke harness's menu driver (title -> PRACTICE -> the cursor's fighters -> the fight)
with the practice tools on (T5_PRACTICE=1, T5_PRACTICE_LOG), the dummy on "guards against all attacks" + "quick
roll (background)" from the launcher's variables, and then, in one fight, changes the two settings with the SELECT
combos (tap forward / back: the behaviour; d+3 / u+3: the wake-up) and knocks the dummy down for each combination:

    guard_all    + roll_back   a throw (it guards everything else), then low jabs after it stands
    crouch_guard + back_roll   df+2 (a mid: it hits a crouching guard), then low jabs
    block        + recovery    df+2 (the first hit), then low jabs right away
    block        + none        the same: no tech roll (the control)
    block        + game        the same, the wake-up as the game menu says: "blocks after the first hit" as before
    crouch       + roll_fore   a movement mode (CONTROLLER, down held): df+2, the roll on the floor, crouching after it
    guard_all    + none        a throw: no roll (the control for the first one)
    stand_guard  + recovery    a throw (it guards the mid launcher standing)

SELECT+3 between them puts the round's first state back. The practice log (practice.cpp note_knockdown) must show,
per combination, the TRAINING DUMMY value in effect while the dummy was down (its wake-up: 7, 9, 8, 6; none: the
guard; game: the game menu's), the guard again once it stood (4, 3, 4 / 0, CONTROLLER), how long it was down and
where it stood up, and whether the attacks after it were guarded or hit. The game runs muted and minimised; frames
of each knockdown are saved under <out>/shots with --keep. Exit 0 = PASS.
"""
import argparse
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "smoke"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import FRAMES, Game, find_game_root  # noqa: E402
import scenarios as sc  # noqa: E402

# the order SELECT + f / b and d+3 / u+3 walk through (practice_logic.h dummy_key / wake_key)
BEHAVIOURS = ["game", "block", "none", "stand_guard", "crouch_guard", "guard_all", "auto_guard", "crouch", "walk",
              "step", "dash", "backdash", "kbd", "wavedash"]
WAKEUPS = ["game", "none", "roll_fore", "roll_back", "recovery", "back_roll"]
WAKE_VALUE = {"roll_fore": 6, "roll_back": 7, "recovery": 8, "back_roll": 9}
GUARD_VALUE = {"none": 0, "stand_guard": 1, "crouch_guard": 3, "guard_all": 4, "auto_guard": 5, "crouch": 10, "walk": 10}
# (behaviour, wake-up, how the dummy is knocked down)
PLAN = [
    ("guard_all", "roll_back", "throw"),
    ("crouch_guard", "back_roll", "launcher"),
    ("block", "recovery", "launcher"),
    ("block", "none", "launcher"),
    ("block", "game", "launcher"),
    ("crouch", "roll_fore", "launcher"),
    ("guard_all", "none", "throw"),
    ("stand_guard", "recovery", "throw"),
]


def sel(g, *dirs, btn="CROSS"):
    """SELECT held, then the direction(s), then the button; let go in reverse order (as practice_check.py)"""
    g.hold("SELECT")
    g.wait(0.1)
    if dirs:
        g.hold("SELECT", *dirs)
        g.wait(0.1)
    if btn:
        g.hold("SELECT", *dirs, btn)
        g.wait(0.15)
        g.hold("SELECT", *dirs)
        g.wait(0.1)
    g.hold("SELECT")
    g.wait(0.1)
    g.release()
    g.wait(0.3)


def steps(cur, want, order):
    """taps forward (+) or back (-) from cur to want, the short way round"""
    n = len(order)
    d = (order.index(want) - order.index(cur)) % n
    return d if d <= n // 2 else d - n


def set_mode(g, cur, want):
    """the behaviour and the wake-up with the SELECT combos; returns the new pair"""
    k = steps(cur[0], want[0], BEHAVIOURS)
    for _ in range(abs(k)):
        sel(g, "RIGHT" if k > 0 else "LEFT", btn=None)   # P1 stands on the left at the round start: RIGHT = forward
    k = steps(cur[1], want[1], WAKEUPS)
    for _ in range(abs(k)):
        sel(g, "DOWN" if k > 0 else "UP")
    return want


def knock(g, how, name):
    """walk in, knock the dummy down, then attack it again once it may stand: low jabs (d+1), stepping in"""
    g.hold("RIGHT")
    g.wait(1.6 if how == "throw" else 1.4)
    g.release()
    g.wait(0.15)
    if how == "throw":
        g.press("SQUARE", "CROSS", ms=120, gap=100)                 # 1+3: a throw
    elif how == "sweep":
        g.hold("DOWN")
        g.wait(0.08)
        g.hold("DOWN", "CIRCLE")                                    # d+4: a low kick
        g.wait(0.12)
        g.release()
        g.wait(0.6)
        g.hold("DOWN", "RIGHT")
        g.wait(0.08)
        g.hold("DOWN", "RIGHT", "TRIANGLE")                         # then df+2, which a low-hit dummy takes
        g.wait(0.12)
        g.release()
    else:
        g.hold("DOWN", "RIGHT")
        g.wait(0.08)
        g.hold("DOWN", "RIGHT", "TRIANGLE")                         # df+2: a launcher for most of the cast
        g.wait(0.12)
        g.release()
    g.wait(0.5)
    g.shot(f"{name}-air", expect="any", settle=0.3)
    g.wait(0.3)
    g.shot(f"{name}-floor", expect="any", settle=0.3)
    g.wait(0.3)
    for i in range(10):                                             # step in, d+1: lows, in reach after any roll
        g.hold("RIGHT")
        g.wait(0.12)
        g.release()
        g.hold("DOWN")
        g.wait(0.05)
        g.hold("DOWN", "SQUARE")
        g.wait(0.08)
        g.release()
        g.wait(0.12)
        if i == 2:
            g.shot(f"{name}-after", expect="any", settle=0.3)
    g.wait(1.5)


def drive(g):
    g.wait(2)
    cur = ("guard_all", "roll_back")                                # from T5_PRACTICE_DUMMY / _WAKEUP
    for k, (beh, wake, how) in enumerate(PLAN):
        if k:
            sel(g)                                                  # SELECT+3: the round's first state again
            g.wait(1)
        cur = set_mode(g, cur, (beh, wake))
        g.wait(0.5)
        knock(g, how, f"{k + 1}-{beh}-{wake}")
        g.wait(0.5)


RE_MODE = re.compile(r"^(\d+) (dummy|wake-up) (\w+)$")
RE_DOWN = re.compile(r"^(\d+) dummy knocked down: .* wake-up (\w+), behaviour (\w+)$")
RE_EFFECT = re.compile(r"^(\d+) dummy down: training dummy (\d+) in effect$")
RE_UP = re.compile(r"^(\d+) dummy up again after (\d+) frames: moved (-?\d+) along \(\+ away from you\), (-?\d+) across; "
                   r"move (\w+) hips (-?\d+), training dummy (\d+), wake-up (\w+)$")
RE_REACT = re.compile(r"^(\d+) dummy (guarded|was hit): health (-?\d+) -> (-?\d+), training dummy (\d+)( \(knocked down\))?$")
RE_SETTING = re.compile(r"^(\d+) training dummy setting (\d+)")
RE_RESET = re.compile(r"^(\d+) reset \d+: the round's first state is back$")
RE_ANIM = re.compile(r"^\d+ dummy down \+(\d+): move (\w{4})\w{4} hips (-?\d+) act (\d), at (-?\d+) along (-?\d+) across$")


def knockdowns(lines):
    """every knockdown in a log: (frames down, along, across, [(frame, move, hips, along, across), ...])"""
    out, cur = [], None
    for ln in lines:
        if RE_DOWN.match(ln):
            cur = []
        m = RE_ANIM.match(ln)
        if m and cur is not None:
            cur.append((int(m.group(1)), m.group(2), int(m.group(3)), int(m.group(5)), int(m.group(6))))
        m = RE_UP.match(ln)
        if m and cur is not None:
            out.append((int(m.group(2)), int(m.group(3)), int(m.group(4)), cur))
            cur = None
    return out


def anim_text(seq):
    return " ".join(f"{mv}@{f}" for f, mv, *_ in seq)


def segments(lines):
    """the log cut at each SELECT+3 (the round's first state back): the combination's part of the fight"""
    parts, cur = [], []
    for ln in lines:
        if RE_RESET.match(ln):
            parts.append(cur)
            cur = []
        cur.append(ln)
    parts.append(cur)
    return parts


def check(lines):
    ok = True

    def good(cond, what):
        nonlocal ok
        ok &= bool(cond)
        print(f"  {'ok  ' if cond else 'FAIL'} {what}")
        return cond
    parts = segments(lines)
    good(len(parts) >= len(PLAN), f"{len(parts)} parts of the fight (want {len(PLAN)}: one per combination)")
    rows = []
    for k, (beh, wake, how) in enumerate(PLAN):
        part = parts[k] if k < len(parts) else []
        print(f"{k + 1}. {beh} + {wake} ({how})")
        downs = [m for m in (RE_DOWN.match(ln) for ln in part) if m]
        good(downs and downs[0].group(2) == wake and downs[0].group(3) == beh,
             "knocked down with the combination set" + (f" ({downs[0].group(3)} + {downs[0].group(2)})" if downs else
                                                         " -- no knockdown"))
        if not downs:
            rows.append((beh, wake, how, None, None, None, None, None, 0, 0))
            continue
        at = int(downs[0].group(1))
        effects = [int(m.group(2)) for m in (RE_EFFECT.match(ln) for ln in part) if m and int(m.group(1)) >= at]
        ups = [m for m in (RE_UP.match(ln) for ln in part) if m and int(m.group(1)) >= at]
        up = ups[0] if ups else None
        down_effects = effects[:]
        if wake in WAKE_VALUE:
            good(WAKE_VALUE[wake] in down_effects, f"on the floor: TRAINING DUMMY {WAKE_VALUE[wake]} ({wake}) in effect "
                                                   f"(seen {down_effects})")
        elif wake == "none":
            good(not set(down_effects) & set(WAKE_VALUE.values()) and Settings_cont(down_effects, beh),
                 f"on the floor: no roll value, the guard or 0 (seen {down_effects})")
        else:   # game: the game menu's value (0 here: the menu was never touched) -> the behaviour's own
            good(not set(down_effects) & set(WAKE_VALUE.values()), f"on the floor: no roll -- the game menu says stand "
                                                                  f"(seen {down_effects})")
        good(up, "stood up again" + (f" after {up.group(2)} frames, moved {up.group(3)} along / {up.group(4)} across"
                                     if up else ""))
        kd = knockdowns(part)
        if kd:
            print(f"  info the dummy's animations on the floor (move@frame): {anim_text(kd[0][3])}")
        after = [m for m in (RE_REACT.match(ln) for ln in part) if m and up and int(m.group(1)) > int(up.group(1))]
        guarded = sum(1 for m in after if m.group(2) == "guarded")
        hit = sum(1 for m in after if m.group(2) == "was hit")
        sets_after = [int(m.group(2)) for m in (RE_SETTING.match(ln) for ln in part)
                      if m and up and int(m.group(1)) >= int(up.group(1)) - 1]
        want_guard = 4 if beh == "block" else GUARD_VALUE.get(beh)
        if up is not None and want_guard is not None:
            good(want_guard in sets_after or (up and int(up.group(7)) == want_guard),
                 f"after it stood: TRAINING DUMMY {want_guard} again (settings written {sets_after[:4]})")
        if beh in ("guard_all", "crouch_guard", "block"):
            good(guarded >= 1, f"the attacks after it stood: {guarded} guarded, {hit} hit (want a guard)")
        else:
            print(f"  info the attacks after it stood: {guarded} guarded, {hit} hit")
        rows.append((beh, wake, how, int(up.group(2)) if up else None, int(up.group(3)) if up else None,
                     int(up.group(4)) if up else None, down_effects, sets_after[:3], guarded, hit))
    print("\n| behaviour | wake-up | knockdown | value on the floor | frames down | along | across | after: guarded / hit |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[6]} | {r[3]} | {r[4]} | {r[5]} | {r[8]} / {r[9]} |")
    # a roll is a roll: compared with no tech roll for the same behaviour
    by = {(r[0], r[1]): r for r in rows}
    for roll, ctrl in ((("block", "recovery"), ("block", "none")), (("guard_all", "roll_back"), ("guard_all", "none"))):
        a, b = by.get(roll), by.get(ctrl)
        if a and b and a[3] is not None and b[3] is not None:
            print(f"  info {roll[0]} + {roll[1]}: down {a[3]} frames, moved {a[4]}/{a[5]}; "
                  f"{ctrl[0]} + {ctrl[1]}: down {b[3]} frames, moved {b[4]}/{b[5]}")
    return ok


def Settings_cont(effects, beh):
    """none: on the floor the behaviour's guard stays (block: 4 after the hit; walk: 0 instead of CONTROLLER)"""
    want = {"block": {4}, "walk": {0}, "crouch": {0}}.get(beh, {GUARD_VALUE.get(beh, 0)})
    return set(effects) <= want | {0}


def baseline(exe, root, out, values):
    """the game's own dummy with one TRAINING DUMMY value all the time (as chosen in its menu), knocked down by df+2
    (or a throw: "N:throw") twice: what its wake-up looks like (frames down, where it stands up, its animations)"""
    for spec in values:
        v, _, how = spec.partition(":")
        how = how or "launcher"
        d = os.path.join(out, f"base{v}{'-' + how if how != 'launcher' else ''}")
        log = os.path.join(d, "practice.log")
        os.makedirs(d, exist_ok=True)
        env = {"T5_PRACTICE": "1", "T5_PRACTICE_LOG": log, "T5_PRACTICE_DUMMY": "game", "T5_PRACTICE_WAKEUP": "game",
               "T5_PRACTICE_TEST_SETTING": str(v), "T5_PRACTICE_DIR": "-", "PS3_AUDIO_MUTE": "1"}
        g = Game(d, exe=exe, root=root, env=env, dump_every=10)
        try:
            g.start()
            if sc.to_title(g):
                g.phase("practice-select", "menu")
                sc.pick_mode(g, sc.PRACTICE, wait=3.0)
                if sc.start_fight(g, skip=False) or not FRAMES:
                    g.wait(2)
                    for k in range(2):
                        if k:
                            sel(g)
                            g.wait(1)
                        knock(g, how, f"base{v}-{how}-{k + 1}")
        finally:
            g.stop()
        lines = open(log, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(log) else []
        for n, (frames, along, across, seq) in enumerate(knockdowns(lines)):
            print(f"TRAINING DUMMY {v} (the game's own, {how}), knockdown {n + 1}: down {frames} frames, moved {along} along / "
                  f"{across} across; {anim_text(seq)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", default=None, help="t5dr.exe (default: <root>/build/cmake/t5dr.exe)")
    ap.add_argument("--root", default=None, help="the build's output root with game/vfs (build_game.py --out)")
    ap.add_argument("--out", default="", help="working directory (default: a temporary one)")
    ap.add_argument("--keep", action="store_true", help="keep the working directory")
    ap.add_argument("--log", default="", help="only check this practice log (no game)")
    ap.add_argument("--baseline", default="", help="instead: the game's own TRAINING DUMMY values (e.g. 0,6,7,8,9; "
                                                   "7:throw = thrown instead of launched), one game each with "
                                                   "T5_PRACTICE_TEST_SETTING, two knockdowns each")
    a = ap.parse_args()
    if a.log:
        with open(a.log, encoding="utf-8", errors="replace") as f:
            ok = check(f.read().splitlines())
        print("PASS" if ok else "FAIL")
        sys.exit(0 if ok else 1)
    root = os.path.abspath(a.root) if a.root else find_game_root()
    exe = os.path.abspath(a.exe) if a.exe else os.path.join(root, "build", "cmake",
                                                            "t5dr.exe" if os.name == "nt" else "t5dr")
    out = os.path.abspath(a.out) if a.out else tempfile.mkdtemp(prefix="practice_wakeup_")
    if a.baseline:
        sys.exit(baseline(exe, root, out, a.baseline.split(",")))
    log = os.path.join(out, "practice.log")
    env = {"T5_PRACTICE": "1", "T5_PRACTICE_LOG": log, "T5_PRACTICE_DUMMY": "guard_all",
           "T5_PRACTICE_WAKEUP": "roll_back", "T5_PRACTICE_DIR": "-", "PS3_AUDIO_MUTE": "1"}
    g = Game(out, exe=exe, root=root, env=env, dump_every=10)
    ok = False
    try:
        g.start()
        if sc.to_title(g):
            g.phase("practice-select", "menu")
            sc.pick_mode(g, sc.PRACTICE, wait=3.0)
            if sc.start_fight(g, skip=False) or not FRAMES:
                drive(g)
    finally:
        g.stop()
    if os.path.exists(log):
        with open(log, encoding="utf-8", errors="replace") as f:
            ok = check(f.read().splitlines())
    else:
        print("no practice log: the game did not reach the fight, or T5_PRACTICE did not take")
    if not a.keep and not a.out:
        shutil.rmtree(out, ignore_errors=True)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
