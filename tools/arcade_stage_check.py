#!/usr/bin/env python3
"""Drive offline Arcade with scripted input and save stage/music evidence.

Use the runtime built by this checkout. Each invocation runs one process with
private saves, application directories and HDD files. The process stays muted,
in the background and at BelowNormal priority. Acquire the project's heavy
slot before invoking this tool. No network session or launcher is used.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "smoke"))
from game import Abort, Game  # noqa: E402
from scenarios import ARCADE, pick_mode, start_fight, to_title  # noqa: E402

WATCH_STAGE = re.compile(r"frame (\d+): \[0x10053A08\] 0x[0-9A-F]+ -> 0x([0-9A-F]+)")
WATCH_MUSIC = re.compile(r"arcade-t5:[^\r\n]*(?:music|bgm)[^\r\n]*", re.I)
MUSIC = re.compile(r"arcade-t5: music stage (\d+) -> id (\d+)")
STREAM = re.compile(r"arcade-t5: music stream channel 2 id (\d+) stage (\d+) expected (\d+) match (\d+)")
SELECTION = re.compile(r"arcade-t5: selection (\d+) run 0x([0-9A-Fa-f]+) position (\d+) opponent (-?\d+) "
                       r"model (\d+) picked (\d+) -> stage (\d+) previous (-?\d+) retry (\d+) enabled (\d+)")


def native_vm_rva(text):
    preferred = re.search(r"Preferred load address is\s+([0-9A-Fa-f]+)", text)
    symbol = re.search(r"^\s*[0-9A-Fa-f]+:[0-9A-Fa-f]+\s+_?vm_base\s+([0-9A-Fa-f]+)\b", text, re.M)
    if not preferred or not symbol:
        raise ValueError("native linker map has no preferred base/vm_base symbol")
    rva = int(symbol.group(1), 16) - int(preferred.group(1), 16)
    if not 0 <= rva < 0x100000000:
        raise ValueError("vm_base is outside the native executable")
    return rva


class ChildHealth:
    """Documented health pokes, bounded to the process launched by this tool."""
    def __init__(self, process, exe):
        from ctypes import wintypes as w
        self.handle = int(process._handle)
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.POINTER(ctypes.c_size_t)]
        self.k32.WriteProcessMemory.argtypes = self.k32.ReadProcessMemory.argtypes
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.EnumProcessModules.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
        modules = (ctypes.c_void_p * 1024)()
        needed = w.DWORD()
        if not psapi.EnumProcessModules(self.handle, modules, ctypes.sizeof(modules), ctypes.byref(needed)) or not modules[0]:
            raise OSError(ctypes.get_last_error(), "EnumProcessModules(child)")
        linker_map = Path(exe).resolve().with_suffix(".map")
        rva = native_vm_rva(linker_map.read_text(encoding="utf-8", errors="replace"))
        self.vm = int.from_bytes(self.read(int(modules[0]) + rva, 8), "little")
        if not self.vm:
            raise OSError("child guest memory is not initialized")

    def read(self, address, size):
        buf = ctypes.create_string_buffer(size)
        done = ctypes.c_size_t()
        if not self.k32.ReadProcessMemory(self.handle, address, buf, size, ctypes.byref(done)) or done.value != size:
            raise OSError(ctypes.get_last_error(), "ReadProcessMemory(child)")
        return buf.raw

    def health(self, side, value):
        if side not in (0, 1) or not 0 <= value <= 145:
            raise ValueError("only P1/P2 current health, 0..145, may be poked")
        address = self.vm + (0x100906EC if side == 0 else 0x10090FBC)
        data = value.to_bytes(2, "big")
        buffer = ctypes.create_string_buffer(data)
        done = ctypes.c_size_t()
        if not self.k32.WriteProcessMemory(self.handle, address, buffer, 2, ctypes.byref(done)) or done.value != 2:
            raise OSError(ctypes.get_last_error(), "WriteProcessMemory(child health)")


class ArcadeGame(Game):
    def command(self):
        argv, env, cwd = super().command()
        argv[1] = str(Path(env["PS3_VFS_ROOT"]) / "PS3_GAME" / "USRDIR" / "EBOOT.elf")
        return argv, env, cwd


def private_environment(out, vfs, enabled, seconds, health_pokes=True):
    """Explicit isolation wins over every inherited game/session setting."""
    out, vfs = Path(out), Path(vfs)
    private = out / "vfs" / "dev_hdd0" / "game" / "NPUB30009" / "USRDIR"
    private.mkdir(parents=True, exist_ok=True)
    source = vfs / "dev_hdd0" / "game" / "NPUB30009" / "USRDIR"
    for src in source.iterdir():
        if not src.is_file():
            continue
        dst = private / src.name
        if not dst.exists():
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
    env = {k: None for k in os.environ if k.upper().startswith(("T5_", "PS3_PAD_"))}
    for name in ("OPENRECOMP_HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "PS3_SAVEDATA_DIR"):
        p = out / "private" / name.lower()
        p.mkdir(parents=True, exist_ok=True)
        env[name] = str(p)
    # These are test-only health pokes documented in DIRECTFIGHT. The
    # low half of 16.16 health stays untouched, so 1 health still needs a hit.
    end_frame = min(30000, int(seconds * 65) + 6000)
    pokes = []
    for f in range(900, end_frame, 120):
        pokes.extend((f"{f}:10090FBC:2:1", f"{f}:100906EC:2:91"))
    env.update({
        "PS3_VFS_ROOT": str(vfs), "PS3_HDD0_ROOT": str(out / "vfs" / "dev_hdd0"),
        "PS3_AUDIO_MUTE": "1", "PS3_WINDOW_BACKGROUND": "1", "PS3_NET_BIND": "127.0.0.1",
        "T5_ARCADE_T5_STAGES": "1" if enabled else "0", "T5_ARCADE_T5_TRACE": "1",
        "T5_DF_PROBE": "1", "T5_DF_LOG": str(out / "df_frames.log"),
        "T5_DF_WATCH": "1008EBAC,1008F074,1008F088,10053A08,1008EBD8,100906EC,10090FBC",
        "T5_DF_POKE": ",".join(pokes) if health_pokes else None, "PS3_PAD_LOG": "1",
        "RSX_SHADER_CACHE_DIR": str(ROOT / "build" / "arcade-shader-cache"),
    })
    return env


def stage_events(text):
    return [{"frame": int(f), "stage": int(s, 16)} for f, s in WATCH_STAGE.findall(text)
            if 0 <= int(s, 16) <= 34]


def selections(text):
    result = []
    for serial, run, position, opponent, model, picked, stage, previous, retry, enabled in SELECTION.findall(text):
        result.append({"selection": int(serial), "run": run, "position": int(position), "opponent": int(opponent),
                       "model": int(model), "picked": int(picked), "stage": int(stage), "previous": int(previous),
                       "retry": bool(int(retry)), "enabled": bool(int(enabled))})
    return result


def selection_key(selection):
    return selection["run"], selection["position"], selection["model"]


def confirmed_stream_ids(records, stage):
    return sorted({stream["id"] for stream in records if stream["stage"] == stage and stream["match"] and
                   stream["id"] == stream["expected"]})


def save_snapshot(save_root):
    result = []
    for p in sorted(Path(save_root).rglob("SYS-DATA")):
        data = p.read_bytes()
        result.append({"file": str(p.relative_to(save_root)), "bytes": len(data),
                       "sha256": hashlib.sha256(data).hexdigest(),
                       "unlock_byte": data[0x4A] if len(data) > 0x4A else None,
                       "fight_counter": int.from_bytes(data[0x4C:0x50], "big") if len(data) >= 0x50 else None})
    return result


def selected_opponent(memory, selection):
    side = memory.read(memory.vm + int(selection["run"], 16) + 0x27, 1)[0]
    if side > 1:
        raise ValueError("loaded CPU side is outside P1/P2")
    model = int.from_bytes(memory.read(memory.vm + 0x10093F50 + side * 4, 4), "big")
    return {"cpu_side": side, "native_selected_model": model}


def save_evidence(g, shots, label):
    shot = g.shot(label, expect="fight", settle=4)
    if shot.get("file"):
        shots.mkdir(parents=True, exist_ok=True)
        src = Path(shot["file"])
        if not src.is_absolute():
            src = Path(g.dir) / src
        dst = shots / (label + src.suffix)
        shutil.copy2(src, dst)
        return str(dst)
    return None


def run(opts):
    out = Path(opts.out).resolve()
    shot_prefix = out.name
    out.mkdir(parents=True, exist_ok=True)
    env = private_environment(out, opts.vfs, opts.enabled, opts.seconds,
                              health_pokes=not (opts.continue_once or opts.complete))
    g = ArcadeGame(str(out), exe=opts.exe, root=str(ROOT), env=env, dump_every=30,
                   abort_hang=30, boot_timeout=90,
                   creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 0)
    summary = {"enabled": opts.enabled, "requested_fights": opts.fights, "fights": [], "error": None,
               "continued": False, "completed": False}
    try:
        g.start()
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        if not k32.SetPriorityClass(int(g.proc._handle), 0x4000):
            raise OSError(ctypes.get_last_error(), "SetPriorityClass(BelowNormal)")
        if not to_title(g):
            raise Abort("title not reached")
        pick_mode(g, ARCADE, wait=3)
        if not start_fight(g):
            raise Abort("first Arcade fight not reached")
        memory = ChildHealth(g.proc, opts.exe)
        health = memory if opts.continue_once or opts.complete else None
        g.phase("arcade-fight-1", "fight")
        text = g.log_bytes().decode("utf-8", "replace")
        events = stage_events(text)
        if not events:
            raise Abort("no loaded-stage watch evidence")
        first = selections(text)
        if not first:
            raise Abort("no Arcade setup trace; cannot distinguish ladder fights from stage reloads")
        current = first[-1]
        current.update(selected_opponent(memory, current))
        if current["stage"] != events[-1]["stage"]:
            raise Abort("selected stage disagrees with loaded stage at first fight")
        summary["initial_save"] = save_snapshot(env["PS3_SAVEDATA_DIR"])
        summary["fights"].append(dict(current, loaded=events[-1], shot=save_evidence(g, Path(opts.shots), f"{shot_prefix}-1")))
        seen_selection = selection_key(current)
        seen_frame = events[-1]["frame"]
        deadline = g.now() + opts.seconds
        k = 0
        while (opts.complete or len(summary["fights"]) < opts.fights) and g.now() < deadline:
            if (out / "stop-requested").exists():
                raise Abort("stopped by driver request after fight evidence")
            losing = opts.continue_once and not summary["continued"]
            if health:
                health.health(0, 1 if losing else 145)
                health.health(1, 145 if losing else 1)
            g.hold(*(("RIGHT",) if losing else ("RIGHT", "SQUARE")))
            g.wait(0.4)
            g.release()
            if not losing:
                g.press("TRIANGLE", gap=160)
                g.press("CIRCLE", gap=160)
            if k % 4 == 0:
                # START skips the next VS/intros; it is never held. Do not
                # press it during a visible fight, where it would pause.
                latest = g.latest_frame() or {}
                if not latest.get("fight", {}).get("is_fight"):
                    g.press("START", gap=250)
                    g.press("CROSS", gap=250)
            k += 1
            text = g.log_bytes().decode("utf-8", "replace")
            selected = selections(text)
            if losing and selected and selected[-1]["retry"] and selection_key(selected[-1]) == seen_selection:
                summary["continued"] = True
                summary["continue_selection"] = selected[-1]
                if selected[-1]["stage"] != summary["fights"][0]["stage"]:
                    raise Abort("continue changed the current encounter's stage")
                g.event("continued", "same opponent/ladder position and stage after forced loss")
            modes = re.findall(r"frame (\d+): mode cur=(\d+)", text)
            if opts.complete and any(f["opponent"] == 35 for f in summary["fights"]) and modes and modes[-1][1] == "1":
                summary["completed"] = True
                g.wait(3)
                break
            if not selected or selection_key(selected[-1]) == seen_selection:
                continue
            current = selected[-1]
            load_deadline = g.now() + 35
            while g.now() < load_deadline:
                loaded = stage_events(g.log_bytes().decode("utf-8", "replace"))
                if loaded and loaded[-1]["frame"] > seen_frame and loaded[-1]["stage"] == current["stage"]:
                    break
                g.wait(0.25)
            else:
                raise Abort("next selected stage was not loaded")
            if not g.wait_frame(lambda f: f.get("fight", {}).get("is_fight"), timeout=35):
                continue
            # Loading may briefly clear the stage word. Keep the final value
            # seen by the time the fight HUD appears, not that transient zero.
            event = stage_events(g.log_bytes().decode("utf-8", "replace"))[-1]
            seen_frame = event["frame"]
            if event["stage"] != current["stage"]:
                raise Abort("selected stage disagrees with loaded stage at fight HUD")
            current.update(selected_opponent(memory, current))
            seen_selection = selection_key(current)
            n = len(summary["fights"]) + 1
            g.phase(f"arcade-fight-{n}", "fight")
            summary["fights"].append(dict(current, loaded=event, shot=save_evidence(g, Path(opts.shots), f"{shot_prefix}-{n}")))
        summary["music_log"] = WATCH_MUSIC.findall(g.log_bytes().decode("utf-8", "replace"))
        summary["music"] = [{"stage": int(stage), "id": int(mid)}
                            for stage, mid in MUSIC.findall(g.log_bytes().decode("utf-8", "replace"))]
        summary["streams"] = [{"id": int(mid), "stage": int(stage), "expected": int(expected), "match": bool(int(match))}
                              for mid, stage, expected, match in STREAM.findall(g.log_bytes().decode("utf-8", "replace"))]
        summary["selection_log"] = [line for line in g.log_bytes().decode("utf-8", "replace").splitlines()
                                    if "arcade-t5:" in line]
        summary["pass"] = len(summary["fights"]) >= opts.fights
        if opts.continue_once:
            summary["pass"] &= summary["continued"]
        if opts.complete:
            summary["pass"] &= summary["completed"]
            save_root = Path(env["PS3_SAVEDATA_DIR"])
            summary["save_files"] = [{"file": str(p.relative_to(save_root)), "bytes": p.stat().st_size}
                                     for p in save_root.rglob("*") if p.is_file()]
            summary["pass"] &= bool(summary["save_files"])
            summary["final_save"] = save_snapshot(save_root)
            before = {s["file"]: s for s in summary["initial_save"]}
            summary["initial_save_missing"] = not bool(before)
            summary["save_advanced"] = any(
                s["fight_counter"] is not None and
                ((s["file"] in before and s["sha256"] != before[s["file"]]["sha256"] and
                  s["fight_counter"] > before[s["file"]]["fight_counter"]) or
                 (s["file"] not in before and s["fight_counter"] > 0))
                for s in summary["final_save"])
            summary["pass"] &= summary["save_advanced"]
        for event in summary["fights"]:
            event["music_ids"] = sorted({music["id"] for music in summary["music"] if music["stage"] == event["stage"]})
            event["stream_ids"] = confirmed_stream_ids(summary["streams"], event["stage"])
            summary["pass"] &= bool(event["music_ids"]) and bool(event["shot"])
            summary["pass"] &= bool(event["stream_ids"])
        if opts.enabled:
            stages = [e["stage"] for e in summary["fights"]]
            summary["pass"] &= all(s in (*range(14), 15) for s in stages)
            summary["pass"] &= all(a != b for a, b in zip(stages, stages[1:]))
        else:
            summary["pass"] &= all(e["stage"] == e["picked"] for e in summary["fights"])
        if not summary["pass"]:
            summary["error"] = "requested consecutive fights, stage music, pictures or stage policy not verified"
    except (Abort, OSError, ValueError) as e:
        summary["pass"] = False
        summary["error"] = str(e)
    finally:
        result = g.stop()
        summary["crashes"] = result.get("crashes", [])
        summary["pass"] = summary.get("pass", False) and not summary["crashes"]
        (out / "run.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        (out / "result.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if summary["pass"] else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", required=True)
    p.add_argument("--vfs", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--enabled", action="store_true")
    p.add_argument("--fights", type=int, default=3)
    p.add_argument("--seconds", type=float, default=360)
    p.add_argument("--continue-once", action="store_true", help="force a first-encounter loss, then confirm continue")
    p.add_argument("--complete", action="store_true", help="beat the final encounter and wait for title/save")
    p.add_argument("--shots", default=str(ROOT / "build" / "shots"))
    opts = p.parse_args()
    if os.name != "nt":
        p.error("the real-game check currently uses the Windows runtime")
    return run(opts)


if __name__ == "__main__":
    sys.exit(main())
