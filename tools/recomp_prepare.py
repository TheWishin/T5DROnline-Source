"""RecompLauncher Easy Setup for a Windows release. Use BUILD GAME's tools and build stamps."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys

# The release's embedded Python ignores PYTHONPATH and starts in python/.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "launcher"))
import core  # noqa: E402
import build_game as bg  # noqa: E402


class WrongInput(Exception):
    def __init__(self, field, reason):
        super().__init__(f"wrong-input {field} {reason}")


BAD_GAME = "Choose a complete US 01.00 or European 01.00, 02.00 or 02.01 PS3 game package."
BAD_RAP = "Choose the .rap license from the same purchase as this package."
US_101 = "Choose US 01.00 because the US 01.01 package cannot be built here."
JAPANESE = "Choose a US or European package because the Japanese edition cannot be built here."
DATA_FILES = ("T55DATA0.BIN", "T55DATA1.BIN")


def edition(cid):
    if cid in bg.OTHER_VERSIONS:
        raise WrongInput("game", US_101)
    if bg.is_japanese((cid or "").partition("-")[2]):
        raise WrongInput("game", JAPANESE)
    program = bg.program_of(content_id=cid)
    if not program:
        raise WrongInput("game", BAD_GAME)
    return program


def check_files(pkg, rap):
    try:
        if Path(pkg).suffix.lower() != ".pkg":
            raise WrongInput("game", BAD_GAME)
        program = edition(bg.pkg_content_id(pkg))
    except OSError:
        raise WrongInput("game", BAD_GAME) from None
    if not rap and program["key"] == "eu_online200":
        return program
    try:
        if not rap or Path(rap).suffix.lower() != ".rap" or os.path.getsize(rap) != 16:
            raise WrongInput("rap", "Choose your PS3 license file (.rap), which is exactly 16 bytes.")
    except OSError:
        raise WrongInput("rap", BAD_RAP) from None
    # An original PSN filename can rule out a different region before even the key-data step.
    name = re.search(r"[A-Z]{2}\d{4}-[A-Z]{4}\d{5}_\d{2}-[A-Z0-9]{16}", Path(rap).stem.upper())
    if name and name.group() not in program["content_ids"]:
        raise WrongInput("rap", BAD_RAP)
    return program


def check_contents(pkg, rap, keys, program):
    # A US 01.01 package can have exactly the 01.00 package ID. Check the program and
    # PARAM.SFO inside it; the program header also identifies a renamed, wrong license.
    try:
        facts = bg.package_facts(pkg, keys=keys, include_header=True)
        if not facts:
            raise WrongInput("game", BAD_GAME)
        if bg.is_japanese(facts["title_id"]):
            raise WrongInput("game", JAPANESE)
        if facts["program"] and edition(facts["program"]) != program:
            raise WrongInput("game", BAD_GAME)
        if facts["title_id"] != program["title_id"] or not bg.sfo_matches(facts["sfo"], program):
            if bg.sfo_version(facts["sfo"]) == "01.01":
                raise WrongInput("game", US_101)
            raise WrongInput("game", BAD_GAME)
        header = facts["header"]
        if header.startswith(b"SCE\0"):
            import unself
            if not rap and bg.self_license_type(header) != 3:
                raise WrongInput("rap", BAD_RAP)
            unself.unpack(header, rap, keys)
        elif not header.startswith(b"\x7fELF"):
            raise WrongInput("game", BAD_GAME)
    except SystemExit as exc:
        if "wrong .rap" in str(exc):
            raise WrongInput("rap", BAD_RAP) from None
        if "NP_KLIC_FREE" in str(exc):
            raise bg.BuildError("The public key data is missing the entry for European 02.00.") from None
        raise WrongInput("game", BAD_GAME) from None
    except (ValueError, struct.error, IndexError, OverflowError):
        raise WrongInput("game", BAD_GAME) from None


def run_steps(paths, pkg, rap, steps, force=False):
    run = core.BuildRun(pkg, rap, paths.out, steps=steps, force=force)
    run.start()
    start = 0
    error = ""
    step = None
    for event, value in iter(run.events.get, None):
        if event == "step":
            step = value
            start = sum(core.STEP_WEIGHT[s] for s in bg.DEFAULT_STEPS[:bg.DEFAULT_STEPS.index(step)])
        elif event == "error":
            error = value
        elif event == "end":
            if value == 3:
                raise KeyboardInterrupt
            if value:
                if "license (.rap) does not belong" in error:
                    raise WrongInput("rap", BAD_RAP)
                if step in ("decrypt", "unpack") and ("package is " in error or "program is not one" in error):
                    raise WrongInput("game", BAD_GAME)
                raise bg.BuildError(error or "Setup stopped, please check native/build.log.")
            break
        elif event != "sub":
            continue
        fraction = value if event == "sub" else 0
        percent = min(99, start + fraction * core.STEP_WEIGHT[step])
        print(f"progress {percent / 100:.3f} {core.STEP_TITLES[step]}", flush=True)
    (Path(paths.out) / ".prepare-step").unlink(missing_ok=True)


def recover(paths):
    """A killed build cannot run a finally block. Discard just the interrupted step's output."""
    marker = Path(paths.out) / ".prepare-step"
    (Path(paths.out) / ".prepare-step.tmp").unlink(missing_ok=True)
    if not marker.is_file():
        return
    step = marker.read_text(encoding="ascii")
    if step == "keys":
        Path(paths.keys).unlink(missing_ok=True)
    if step in ("decrypt", "unpack"):
        Path(paths.elf).unlink(missing_ok=True)
    if step == "vfs":
        # An interrupted copy may already have created every destination name.
        (Path(paths.usrdir) / "EBOOT.elf").unlink(missing_ok=True)
    if step == "compile":
        (Path(paths.cmake) / "t5dr_game.dll").unlink(missing_ok=True)
    # Never remove native/game/vfs (it also holds player data), logs or settings.
    partial = {"decrypt": paths.pkg_dir, "unpack": paths.pkg_dir, "lift": paths.recomp,
               "spu": paths.spu, "compile": os.path.join(paths.build, "gamedll_obj")}.get(step)
    if partial and os.path.isdir(partial):
        shutil.rmtree(partial)
    marker.unlink()


def data_sizes(folder):
    try:
        return [p.stat().st_size for p in (Path(folder) / name for name in DATA_FILES)]
    except OSError:
        return []


def vfs_ready(paths, program):
    data = data_sizes(paths.hdd0_usrdir_of(program["title_id"]))
    source = data_sizes(Path(paths.pkg_dir) / "USRDIR")
    return (data and all(data) and (not source or source == data)
            and (Path(paths.usrdir) / "EBOOT.elf").is_file())


def ready(paths, program):
    if not program or not vfs_ready(paths, program) or not (Path(paths.cmake) / "t5dr_game.dll").is_file():
        return False
    try:
        stamp = json.loads(Path(paths.stamp).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (isinstance(stamp, dict) and bg.PROGRAMS.get(stamp.get("elf_sha1")) == program
            and core.game_state(paths.out)["ok"])


def check_space(fresh):
    # README's full-build allowance. An update can reuse the 600 MB unpack.
    if shutil.disk_usage(ROOT).free < (1536 if fresh else 900) * 1024**2:
        raise bg.BuildError("Not enough disk space. Free 1.5 GB on the game's drive and try again.")


def prepare(pkg, rap, out):
    paths = bg.Paths(out)
    selected = check_files(pkg, rap) if pkg else None
    recover(paths)
    previous = bg.built_program(paths.elf)
    if pkg:
        have_keys = os.path.isfile(paths.keys)
        if not have_keys or (selected["key"] == "eu_online200"
                             and b"NP_KLIC_FREE=" not in Path(paths.keys).read_bytes()):
            check_space(True)
            run_steps(paths, pkg, rap, ["deps", "keys"], force=have_keys)
        check_contents(pkg, rap, paths.keys, selected)
    elif not previous:
        raise WrongInput("game", BAD_GAME)

    same = previous and (not selected or selected == previous)
    if same and ready(paths, previous):
        print("progress 1 Already built")
        return
    data = data_sizes(Path(paths.pkg_dir) / "USRDIR")
    reuse = same and os.path.isfile(paths.unpacked_stamp) and data and all(data)
    if not reuse and not pkg:
        raise WrongInput("game", BAD_GAME)
    check_space(not reuse)
    Path(paths.stamp).unlink(missing_ok=True)
    # Reuse both lifts and the object cache where their own BUILD GAME stamps permit.
    # A different edition can share the same title ID, so force fresh extraction then.
    steps = ["lift", "spu", "compile"]
    if not reuse:
        steps[:0] = ["decrypt", "unpack", "vfs"]
    elif not vfs_ready(paths, previous):
        steps.insert(0, "vfs")
    run_steps(paths, pkg, rap, steps, force=not reuse)
    if not ready(paths, selected or previous):
        raise bg.BuildError("The build did not finish, please check native/build.log.")
    print("progress 1 Built")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game")
    parser.add_argument("--rap")
    parser.add_argument("--out", type=Path, default=ROOT / "native")
    args = parser.parse_args()
    if args.out.resolve() != (ROOT / "native").resolve():
        parser.error("Use this installation's native folder.")
    os.environ["T5_RECOMP_PREPARE"] = "1"
    try:
        prepare(args.game, args.rap, args.out)
    except WrongInput as exc:
        print(exc)
        return 20
    except KeyboardInterrupt:
        return 4
    except (bg.BuildError, OSError, KeyError, ValueError) as exc:
        print(f"Setup failed: {exc}")
        return 21
    return 0


if __name__ == "__main__":
    sys.exit(main())
