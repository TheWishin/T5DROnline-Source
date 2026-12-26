#!/usr/bin/env python3
"""Check the Controls editor's local-player setups against real offline pad reads.

Runs one muted, background, BelowNormal offline versus game per setup (including
the mixed setup swapped). No lobby/account/network is used. Each run owns an
atomic HEAVY.lock and a private HDD/save/application/temp tree beneath --out.
The input hooks use the runtime's keyboard, HID and scripted-pad readers.
controls.ini is the exact editor output. runtime-controls.ini only disables
real XInput/DirectInput enumeration so an owner's connected pad cannot claim a
test port; all routing and bindings are identical. The fake HID path stays on.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "launcher"), str(ROOT / "lobby"), str(ROOT / "tools")]
import controls_edit as ce
from tap_latch_test import HidWriter


def write(path, text):
    # The runtime opens these files with sharing enabled; truncate in place.
    path.write_text(text, encoding="ascii")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def private_hdd(vfs, out):
    target = out / "dev_hdd0"
    if target.exists():
        raise ValueError("use a fresh output folder")
    for source in (vfs / "dev_hdd0").rglob("*"):
        dest = target / source.relative_to(vfs / "dev_hdd0")
        if source.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Runtime data archives are read-only; mutable metadata is copied.
            if source.suffix.lower() == ".bin":
                try:
                    os.link(source, dest)
                    continue
                except OSError:
                    pass
            shutil.copyfile(source, dest)
    return target


def reads(path, start, end, mask):
    counts = {}
    for line in path.read_text(encoding="ascii", errors="replace").splitlines():
        parts = line.split()
        if len(parts) != 5 or parts[-1] != "G":
            continue
        stamp, port, buttons = int(parts[0]), int(parts[1]), int(parts[2], 16)
        if start <= stamp <= end and buttons & mask == mask:
            counts[port] = counts.get(port, 0) + 1
    return counts


def run(args, mode, swapped=False, scripted=False):
    name = mode + ("-swapped" if swapped else "") + ("-scripted" if scripted else "")
    out = args.out / name
    out.mkdir(parents=True, exist_ok=False)
    hdd = private_hdd(args.vfs, out)
    controls = out / "controls.ini"
    ed = ce.ControlsEditor.load(str(controls))
    ed.apply_players(mode, keyboard_player=int(swapped))
    ed.save()
    isolated = ce.ControlsEditor(controls.read_text(encoding="latin-1"))
    isolated.doc.set_value("general", "xinput", "0")
    isolated.doc.set_value("general", "dinput", "0")
    isolated.doc.set_value("general", "hid", "1")
    runtime_controls = out / "runtime-controls.ini"
    runtime_controls.write_text(isolated.doc.render(), encoding="latin-1")
    kb_port = 2 if swapped else 1
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("T5_", "PS3_", "RSX_", "PAD_", "OPENRECOMP_"))}
    for key in ("OPENRECOMP_HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        path = out / "isolation" / key.lower()
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    keys, hid, pad1, pad2 = (out / f for f in ("keys.txt", "hid.txt", "pad1.txt", "pad2.txt"))
    for path in (keys, pad1, pad2):
        write(path, "")
    hw = HidWriter("dualsense", "bt-ext")
    hw.write(str(hid), None, "release", new=True)
    env.update({"PS3_VFS_ROOT": args.vfs.as_posix(), "PS3_HDD0_ROOT": hdd.as_posix(),
                "PS3_SAVEDATA_DIR": str(out / "savedata"), "PS3_AUDIO_MUTE": "1",
                "PS3_WINDOW_BACKGROUND": "1", "PS3_GCM_TICKER_PUMP": "1", "RSX_LIVE_DRAW": "1",
                "PS3_VERBOSE": "0", "PS3_CONTROLS": str(runtime_controls), "PS3_KEYS_FAKE": str(keys),
                "PS3_PAD_HID_FAKE": f"dualsense,bt,{hid}", "PS3_PAD_LOG": "2",
                "PS3_PAD_READ_LOG": str(out / "reads.log"), "T5_FIGHT": "lil,ask,20,3",
                "T5_DF_STATUS_FILE": str(out / "status.json"), "T5_NET_BIND": "127.0.0.1"})
    if mode == "controllers":
        # A scripted second pad reserves P2; the fake HID pad takes the first
        # auto slot just as a real first controller does. The second run also
        # exercises both direct port-file hooks independently of HID.
        env.update({"PS3_PAD_FILE2": str(pad2), "PS3_PAD_DEVICES": "1"})
        if scripted:
            env.update({"PS3_PAD_FILE": str(pad1), "PS3_PAD_DEVICES": "0"})
    rows = []
    lock = args.lock
    deadline = time.monotonic() + args.lock_timeout
    while True:
        try:
            with lock.open("x", encoding="ascii") as handle:
                handle.write(f"controls2p runtime_docs {time.strftime('%Y-%m-%d %H:%M:%S')} {name}\n")
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise RuntimeError("HEAVY slot did not become available")
            time.sleep(2)
    try:
        with (out / "game.log").open("wb") as log:
            proc = subprocess.Popen([str(args.exe), str(args.vfs / "PS3_GAME/USRDIR/EBOOT.elf")],
                                    cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=0x00004000 if os.name == "nt" else 0)
            try:
                deadline = time.monotonic() + args.timeout
                while read_json(out / "status.json").get("state") != "fight":
                    if proc.poll() is not None:
                        raise RuntimeError(f"game exited {proc.returncode} before fight")
                    if time.monotonic() > deadline:
                        raise RuntimeError("no offline versus fight before timeout")
                    time.sleep(.2)
                # FIGHT START precedes the first render/shader work. Match the
                # existing tap-latch probe's settle period before timing input.
                time.sleep(args.settle)

                def probe(label, press, release, mask, expected):
                    time.sleep(.3)
                    start = time.perf_counter_ns()
                    for _ in range(3):
                        press()
                        time.sleep(.18)
                        release()
                        time.sleep(.1)
                    end = time.perf_counter_ns()
                    release()
                    time.sleep(.3)
                    counts = reads(out / "reads.log", start, end, mask)
                    samples = reads(out / "reads.log", start, end, 0)
                    row = {"input": label, "mask": f"{mask:04X}", "expected": expected,
                           "start_ns": start, "end_ns": end, "total_port_reads": samples,
                           "port_reads": counts, "ok": set(counts) == set(expected) and
                           all(counts.get(p, 0) >= 2 for p in expected)}
                    rows.append(row)
                    print(name, row, flush=True)

                if mode != "controllers":
                    table = ed.controls().table(ce.KEYS1)
                    source = next(s for s, m in table.binds if m == 0x8000)
                    probe("keyboard1 square", lambda: write(keys, source), lambda: write(keys, ""),
                          0x8000, [kb_port])
                if mode == "keyboard":
                    table = ed.controls().table(ce.KEYS2)
                    source = next(s for s, m in table.binds if m == 0x8000)
                    probe("keyboard2 square", lambda: write(keys, source), lambda: write(keys, ""),
                          0x8000, [2])
                    # Start and Select are distinct across the two generated key sets.
                    for label, mask in (("select", 1), ("start", 8)):
                        for kind, port in ((ce.KEYS1, 1), (ce.KEYS2, 2)):
                            source = next(s for s, m in ed.controls().table(kind).binds if m == mask)
                            probe(kind + " " + label, lambda: write(keys, source),
                                  lambda: write(keys, ""), mask, [port])
                elif not scripted:
                    expected = [2 if mode == "mixed" and not swapped else 1]
                    probe("HID square", lambda: hw.write(str(hid), "SQUARE", "press"),
                          lambda: hw.write(str(hid), None, "release"), 0x8000, expected)
                if mode == "controllers":
                    if scripted:
                        probe("pad file1 triangle", lambda: write(pad1, "TRIANGLE"),
                              lambda: write(pad1, ""), 0x1000, [1])
                    probe("pad file2 circle", lambda: write(pad2, "CIRCLE"),
                          lambda: write(pad2, ""), 0x2000, [2])
                    source = next(s for s, m in ed.controls().table(ce.KEYS1).binds if m == 0x8000)
                    probe("keyboard P1 fallback", lambda: write(keys, source),
                          lambda: write(keys, ""), 0x8000, [1])
            finally:
                proc.kill() if proc.poll() is None else None
                proc.wait(timeout=10)
    finally:
        lock.unlink()
        result = {"setup": name, "controls": str(controls), "runtime_controls": str(runtime_controls),
                  "provider_isolation": "real XInput/DirectInput off; fake HID on; routing/bindings unchanged",
                  "checks": rows, "ok": bool(rows) and all(r["ok"] for r in rows)}
        (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("exe", "vfs", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--lock", type=Path, default=Path("C:/T5DROnline/build/int115/HEAVY.lock"))
    parser.add_argument("--timeout", type=float, default=150)
    parser.add_argument("--settle", type=float, default=12)
    parser.add_argument("--lock-timeout", type=float, default=900)
    parser.add_argument("--only", choices=("one", "mixed", "mixed-swapped", "keyboard", "controllers", "controllers-scripted"))
    args = parser.parse_args()
    args.exe, args.vfs, args.out = (p.resolve() for p in (args.exe, args.vfs, args.out))
    args.out.mkdir(parents=True, exist_ok=True)
    result = []
    for name in ("one", "mixed", "mixed-swapped", "keyboard", "controllers", "controllers-scripted"):
        if args.only and name != args.only:
            continue
        result.append(run(args, name.split("-")[0], name.endswith("swapped"), name.endswith("scripted")))
    (args.out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0 if result and all(r["ok"] for r in result) else 1


if __name__ == "__main__":
    raise SystemExit(main())
