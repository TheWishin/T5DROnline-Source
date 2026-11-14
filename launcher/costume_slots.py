"""Costume slots for online play (docs/PLAN_NEXT.md "Costume slots (online only)").

A slot is a copy of the offline save's system save (SYS-DATA, the customizations of every fighter, see
docs/DIRECTFIGHT.md "Custom costumes online"). The player keeps up to SLOTS looks and picks one for online
games. Offline play is unchanged: the game keeps working on its one save.

Layout, next to the game's output folder (<out>):
    costume-slots/slot1.bin .. slot3.bin   the copies (exactly SAVE_SIZE bytes)
    costume-slots/index.json               {"active": 1..3 or null, "names": {"1": "..."}}

Actions (nothing is ever deleted; a replaced copy goes to save-backups/ first):
    save_to_slot   offline save -> slot N (the whole save; the customization the player just made)
    load_slot      slot N's costume blocks -> offline save (only those bytes; the offline save is backed up first)
    set_active     the slot an online game uses (None = the offline save, as before this feature)

Online: online_costume_file() returns the active slot's file when it is a valid copy, else the given
fallback (the offline save). Pure stdlib; no tkinter, no game code.
"""
import datetime
import json
import os
import shutil
import tempfile

SLOTS = 3
SAVE_SIZE = 0x218C0          # SYS-DATA of NPUB30009 (docs/DIRECTFIGHT.md)
# the costumes inside SYS-DATA: character c's block at COSTUME_START + c * COSTUME_BLOCK, c < 35 (costume_logic.h).
# Load changes only this range; money, unlocks, controller setup and settings keep the offline values.
COSTUME_START = 0x820
COSTUME_BLOCK = 0x108
COSTUME_CHARACTERS = 35
COSTUME_END = COSTUME_START + COSTUME_BLOCK * COSTUME_CHARACTERS
INDEX = "index.json"


class SlotError(ValueError):
    """A slot action the player can be told about (a plain sentence, never a traceback)."""


def folder(out_dir):
    return os.path.join(out_dir, "costume-slots")


def check_number(n):
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= SLOTS:
        raise SlotError(f"slot must be 1 to {SLOTS}")
    return n


def slot_file(out_dir, n):
    return os.path.join(folder(out_dir), f"slot{check_number(n)}.bin")


def valid_copy(path):
    """A slot copy is usable when it exists and has the save's exact size (the game checks the blocks itself)."""
    try:
        return os.path.isfile(path) and os.path.getsize(path) == SAVE_SIZE
    except OSError:
        return False


def _write_atomic(path, data, binary=True):
    """Write through a temporary file in the same folder, then replace: a crash never leaves half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb" if binary else "w", **({} if binary else {"encoding": "utf-8"})) as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _copy_atomic(src, dst):
    with open(src, "rb") as f:
        data = f.read()
    if len(data) != SAVE_SIZE:
        raise SlotError("the save is not a valid customization file")
    _write_atomic(dst, data)


def read_index(out_dir, strict=False):
    """{"active": int or None, "names": {"1": str, ...}}; a missing or damaged index is an empty one.
    strict (the write paths): a file that exists but cannot be read raises SlotError, so a transient read
    fault never makes the next write drop the active slot and the names."""
    empty = {"active": None, "names": {}}
    try:
        with open(os.path.join(folder(out_dir), INDEX), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return empty
    except OSError as error:
        if strict:
            raise SlotError(f"the slot list cannot be read ({error.strerror or error}); nothing was changed")
        return empty
    except ValueError:
        return empty
    if not isinstance(data, dict):
        return empty
    active = data.get("active")
    if isinstance(active, bool) or not (active is None or (isinstance(active, int) and 1 <= active <= SLOTS)):
        active = None
    names = data.get("names") if isinstance(data.get("names"), dict) else {}
    names = {str(k): str(v)[:40] for k, v in names.items() if str(k) in {str(i) for i in range(1, SLOTS + 1)}}
    return {"active": active, "names": names}


def _write_index(out_dir, index):
    _write_atomic(os.path.join(folder(out_dir), INDEX),
                  json.dumps(index, indent=2, ensure_ascii=False) + "\n", binary=False)


def state(out_dir):
    """One row per slot: number, name, whether a valid copy is there, whether it is the active one."""
    index = read_index(out_dir)
    rows = []
    for n in range(1, SLOTS + 1):
        path = slot_file(out_dir, n)
        rows.append({"slot": n, "name": index["names"].get(str(n), ""), "saved": valid_copy(path),
                     "active": index["active"] == n})
    return rows


def set_active(out_dir, n):
    """The slot online games use; None = the offline save (the old behaviour). A slot without a valid copy
    is refused: an online game would otherwise silently wear the default costumes."""
    index = read_index(out_dir, strict=True)
    if n is None:
        index["active"] = None
    else:
        if not valid_copy(slot_file(out_dir, n)):
            raise SlotError(f"slot {check_number(n)} is empty: save a customization into it first")
        index["active"] = check_number(n)
    _write_index(out_dir, index)
    return index["active"]


def set_name(out_dir, n, name):
    index = read_index(out_dir, strict=True)
    name = " ".join(str(name or "").split())[:40]
    if name:
        index["names"][str(check_number(n))] = name
    else:
        index["names"].pop(str(check_number(n)), None)
    _write_index(out_dir, index)


def save_to_slot(out_dir, n, source):
    """Copy the offline save's system save into slot n. -> the slot file. A valid copy already in slot n is kept
    in save-backups/ first (the slot's old look is never lost by a save)."""
    path = slot_file(out_dir, n)
    if not os.path.isfile(source):
        raise SlotError("there is no saved customization yet: play offline and buy or equip something first")
    if valid_copy(path):
        backup_file(out_dir, path, f"costume-slot{check_number(n)}")
    _copy_atomic(source, path)
    return path


def backup_file(out_dir, source, label):
    """Copy a file to save-backups/<label>-<time>.bin before something overwrites it -> the path."""
    root = os.path.join(out_dir, "save-backups")
    os.makedirs(root, exist_ok=True)
    dst = os.path.join(root, f"{label}-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.bin")
    shutil.copyfile(source, dst)
    return dst


def backup_offline(out_dir, source):
    """Copy the offline save to save-backups/costume-slots-<time>.bin before a load overwrites it; -> the path,
    or None when there was nothing to back up."""
    if not os.path.isfile(source):
        return None
    root = os.path.join(out_dir, "save-backups")
    os.makedirs(root, exist_ok=True)
    dst = os.path.join(root, f"costume-slots-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.bin")
    shutil.copyfile(source, dst)
    return dst


def load_slot(out_dir, n, target):
    """Put slot n's costumes into the offline save: only the costume blocks change (SYS-DATA 0x820 to 0x2C38, the
    35 characters' blocks, costume_logic.h). Everything else in the offline save stays as it is: money, unlocks,
    the controller setup, the stage and option settings. The whole offline save is backed up first.
    -> the backup path (None only if there was no offline save, which is refused)."""
    path = slot_file(out_dir, n)
    if not valid_copy(path):
        raise SlotError(f"slot {check_number(n)} is empty")
    if not valid_copy(target):
        raise SlotError("there is no offline save to put the costumes into: play offline first")
    with open(path, "rb") as f:
        slot = f.read()
    with open(target, "rb") as f:
        current = f.read()
    merged = current[:COSTUME_START] + slot[COSTUME_START:COSTUME_END] + current[COSTUME_END:]
    backup = backup_offline(out_dir, target)
    _write_atomic(target, merged)
    return backup


def online_costume_file(out_dir, fallback):
    """The file an online game reads its customization from: the active slot when it is a valid copy, else the
    fallback (the offline save)."""
    index = read_index(out_dir)
    if index["active"] is not None and valid_copy(slot_file(out_dir, index["active"])):
        return slot_file(out_dir, index["active"])
    return fallback
