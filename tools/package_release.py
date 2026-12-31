#!/usr/bin/env python3
"""Assemble the player release (folder + zip) and prove it holds nothing of the game.

    python tools/package_release.py --release --version 0.1.0-preview --llvm DIR
                                    [--ps3recomp SRC] [--out DIR] [--jobs N]
                                    [--keys FILE] [--game-dir DIR ...]
    python tools/package_release.py [--version V] [--bundle-python] [--llvm DIR] [--prebuilt-host] [--zip] ...
    python tools/package_release.py --scan-only PATH      (a folder or a zip)
    python tools/package_release.py --macos --version V --zip [--macos-no-online]   (the macOS package, 1.2.6)
    python tools/package_release.py --release ... --stub-compiler msvc|clang
    python tools/package_release.py --release ... --sign-stage prepare       (code signing, 1st half)
    python tools/package_release.py --release ... --sign-stage finish --signed-dir DIR   (2nd half)

--release is the published layout (= --bundle-python --prebuilt-host --zip, and
--llvm is required). The same command runs on a developer PC and in
.github/workflows/release.yml; see docs/RELEASING.md. Nothing here depends on
where things are installed: Visual Studio is found with vswhere (or the MSVC
environment of the calling shell is used when it has one), LLVM comes from
--llvm, Python is the interpreter running this script.

Output: <out>/T5DR-Online-<version>/ and, with --zip, <out>/T5DR-Online-<version>.zip
plus <out>/SHA256SUMS. <out> defaults to dist/ in the repository.

--version (MAJOR.MINOR.PATCH with an optional -suffix, e.g. 0.1.0-preview) is
stamped into README.txt, into release.json (the launcher shows it in its title
bar and header) and into the folder/zip name.

What goes in:
  T5DR Online.exe          small native starter (launcher/stub), built here with MSVC cl.exe + link.exe
                           (--stub-compiler msvc, the default) or with clang-cl (--stub-compiler clang)
  launcher/                the launcher (Python/tkinter)
  lobby/                   the lobby client, and the server for "Host for friends" (run.py, deploy/windows)
  tools/                   build_game.py, run_game.py, make_keys.py, unself.py, prereqs.py, ...
  patches/, CMakeLists.txt the port's own sources
  docs/, CHANGELOG.md      player docs (troubleshooting, German README, controls.ini, online)
  deps/ps3recomp/          ps3recomp (MIT) at the pinned commit with our patches applied
                           (tools/prepare_ps3recomp.py), only what the build uses -- no
                           fw_spu/ (Sony firmware), no tests, and pkg_extract.py with its
                           package keys taken out (it reads them from keys/ps3.keys, which
                           make_keys.py writes on the player's PC)
  python/                  (--bundle-python) a private copy of this CPython with tkinter and
                           pycryptodome, isolated by a ._pth file, self-tested after copying
  toolchain/llvm/          (--llvm) clang-cl + lld-link + clang's headers: the player's PC
                           compiles the game DLL with these (tools/build_game_dll.py)
  runtime/                 (--prebuilt-host) t5dr.exe + t5dr.lib, the runtime without game code
  LICENSES/, README.txt, release.json, recomplauncher.json (Windows)
  (left out of deps/ps3recomp, python/tcl and toolchain/llvm: whatever trim_reason names -- TRIM_RULES, TRIM_ALWAYS)

Code signing (docs/RELEASING.md "Code signing"): the release workflow signs T5DR Online.exe and
runtime/t5dr.exe with a signing service when its secrets exist. A service works on files, so the run
is split in two: `--sign-stage prepare` builds and stages everything and copies the files to sign to
<out>/to-sign/ (same relative paths); after the service has signed them into a folder,
`--sign-stage finish --signed-dir DIR` puts the signed copies in, checks that each is the built file
plus a valid signature, recomputes the code ID (it hashes runtime/t5dr.exe) and writes the zip. Without
--sign-stage nothing changes: one run, unsigned.

What must never go in -- checked on the folder and again on the zip, the run
fails if any check fails:
  * game files by name (.pkg .rap .rif .edat .sdat .self .sprx .prx .elf EBOOT PARAM.SFO
    T55DATA, lifted ppu_recomp*/spu_recomp*, keys/, game/, native/, build/, logs, launcher.json)
  * game files by content (PPC64/SPU ELF, SELF "SCE\\0", PKG, PARAM.SFO magic)
  * any decryption key from --keys (raw bytes, hex in either case, C array form)
  * the key constants of the pinned ps3recomp (tools/upstream_keys.py derives them from a local clone
    at run time: --ps3recomp, deps/ps3recomp, or the clone a staging run prepares); no source = failure
  * with --game-dir: any file byte-identical to a file in those folders
"""
import argparse
import datetime
import fnmatch
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_game  # noqa: E402
import check_binaries  # noqa: E402
import runtime_pe  # noqa: E402 -- what the two runtime programs must look like (header, resources, imports)
import profile_check  # noqa: E402
import code_signing  # noqa: E402
import prereqs     # noqa: E402
import upstream_keys  # noqa: E402 -- the pinned ps3recomp's key constants, derived at run time (never stored)
sys.path.insert(0, os.path.join(ROOT, "tools", "linux"))
import linux_archive  # noqa: E402 -- the Linux download: the zip's content as a tar.gz
import play_on_linux  # noqa: E402 -- the start script in it

OUR_FILES = [
    "CMakeLists.txt",
    "tools/build_game.py", "tools/run_game.py", "tools/make_keys.py", "tools/unself.py", "tools/prereqs.py",
    "tools/eu_mixed_live_immediates.json",  # exact opt-in sites required by build_game.py and code_id()
    "tools/build_game_dll.py", "tools/lift_spu_jobs.py", "tools/gamedll/t5dr_game_dll.c", "tools/gamedll/t5dr_host.def",
    "tools/gamedll/ucrt_min.def", "tools/gamedll/t5dr_lifted.proftext", "tools/profile_check.py",
    "tools/shader_warmup.py",      # 1.1.5: build_game.py --warmup (the launcher's BUILD GAME)
    "launcher/t5dr_launcher.pyw", "launcher/core.py", "launcher/online.py", "launcher/updater.py",
    "launcher/release_sig.py",
    "launcher/settings_sync.py",   # the settings T5DR's launcher and OpenRecomp share (docs/SETTINGS_SYNC.md)
    "launcher/costume_slots.py",   # costume slots for online play (docs/PLAN_NEXT.md); the launcher imports it
    "launcher/warmup.py", "launcher/first_start.py", "launcher/gpu_support.py",
    "launcher/problem_report.py", "launcher/problem_report_ui.py", "launcher/report_send.py",
    "launcher/problem_check.py", "launcher/problem_check_ui.py", "launcher/tab_look.py",
    "launcher/controls_ui.py", "launcher/controls_edit.py", "launcher/controls_keyboard.py", "launcher/scroll_area.py", "launcher/stub/t5dr_stub.c",
    "launcher/replays.py", "launcher/replays_ui.py", "launcher/replay_library.py",
    "launcher/tkgc.py",            # 1.1.9: garbage freed on the Tk thread only (t5dr_launcher.pyw imports it)
    "launcher/gpu_error.py",       # selected-adapter evidence and HD 4400 device-loss advice
    "launcher/playtime.py",        # time played on the Play tab (playtime.json next to launcher.json)
    "launcher/profile_pic.py",     # the profile picture of the customized fighter (docs/ONLINE.md "Profile picture")
    "docs/RELEASE.md",
    # online: "Host for friends" entry point (works with the bundled, isolated Python) and the server list
    "lobby/run.py", "lobby/servers.json",
]
# Shipped when present (player docs; the players' README section links them).
# (every doc the READMEs link: tools/make_public_repo.py calls them "in the release zip", so they ship --
# tests/test_release_tools.py ZipDocs; README.de.md's developer list links CI.md and RELEASE.md too)
OUR_OPTIONAL_FILES = ["CHANGELOG.md", "docs/TROUBLESHOOTING.md", "docs/README.de.md", "docs/ONLINE.md",
                      "docs/RANKED.md", "docs/controls.ini", "docs/HOSTING.md", "docs/TRAINING.md", "docs/REPLAYS.md",
                      "docs/SPECTATE.md", "docs/TOURNAMENTS.md", "docs/WEAK_PC.md", "docs/RELEASE.md", "docs/CI.md",
                      "docs/LINUX_STEAM_DECK.md", "docs/CLIPS.md", "docs/CONTROLS.md", "docs/MACOS_ONLINE_TEST.md"]
# lobby/t5lobby/*.py is the client side (Online tab, match driver). lobby/t5lobby/server/ ships too:
# the Online tab's "Host for friends" runs a lobby server from the zip (lobby/run.py host); the
# Windows deploy scripts stay in the repository: script files in a game download get flagged
# (docs/HOSTING.md). The Linux/Docker packaging stays in the repository.
# src/ is the runtime's own code (netplay, direct fight, rollback, perf): CMakeLists.txt globs it,
# so a staged tree without it builds a runtime with no online play at all (the host build does not fail).
OUR_GLOBS = ["patches/ps3recomp/*.patch", "tools/gamedll/include/*.h", "lobby/t5lobby/*.py",
             "lobby/t5lobby/data/*.json", "lobby/t5lobby/server/*.py",
             # freely licensed fonts the launcher loads for itself (theme.load_fonts), each with its licence file
             "lobby/t5lobby/fonts/*.ttf", "lobby/t5lobby/fonts/*.otf", "lobby/t5lobby/fonts/*.txt",
             "src/*/*.cpp", "src/*/*.h", "src/*/*.inc", "src/*/*.c", "src/*/*.manifest", "src/*/*.rc.in", "src/*/*/*.c"]

# ps3recomp: only what tools/build_game.py and CMakeLists.txt use.
PS3_KEEP_DIRS = ["include", "libs", "runtime", "third_party"]
PS3_KEEP_FILES = ["CMakeLists.txt", "LICENSE", "CONTRIBUTORS.md", "requirements.txt"]
PS3_TOOLS_GLOBS = ["tools/*.py", "tools/*.json"]
PS3_SKIP = ["*/__pycache__/*", "*.pyc", "*.prx", "*.sprx", "*.elf", "*.self", "*/spu_recomp.c", "*/spu_recomp.h",
            "*.m", "*.mm",
            # ps3recomp's job-module scripts: T5DR does not use them, and extract_jobmods.py carries key constants
            "tools/extract_jobmods.py", "tools/lift_jobmods.py"]

FORBIDDEN_NAMES = ["*.pkg", "*.rap", "*.rif", "*.edat", "*.sdat", "*.self", "*.sprx", "*.prx", "*.elf",
                   "eboot.bin", "eboot.elf", "param.sfo", "t55data*", "*.keys", "ppu_recomp*", "spu_recomp*",
                   "*.t5replay", "*.t5replay.*",  # player matches, including interrupted/backup writes
                   "spu_workloads.c", "launcher.json", "*.log", "t5dr.map", "*.dmp", "t5dr_game.dll", "t5dr_game.lib",
                   ".launcher-settings-*.tmp",  # failed atomic-save cleanup may retain private settings
                   # the game's rank plates, read by the launcher from the player's own game (lobby/t5lobby/
                   # rank_art.py) into native/cache/ranks: never in a release
                   "rank_[0-9][0-9].png", "rank_[0-9][0-9]_h*.png"]
# A player's own t5dr.exe holds the lifted code (~40 MB, a function table full of
# func_XXXXXXXX names) and is caught by the content checks; the prebuilt runtime
# t5dr.exe (--prebuilt-host, ~1.5 MB) holds none and may ship. Big binaries are
# only expected in toolchain/llvm.
BIG_BINARY = 20_000_000
RE_LIFTED = re.compile(rb"func_[0-9A-Fa-f]{8}")   # lifted code: ~1.5 per KB; ps3recomp's own files: < 40 in total
FORBIDDEN_DIRS = ["keys", "game", "native", "build", "gamedata", "scratch", "logs", "fw_spu",
                  "replays", "saves", "savedata", "screenshots"]

# MAJOR.MINOR.PATCH with an optional SemVer pre-release suffix: 0.1.0, 0.1.0-preview, 0.2.0-rc.1
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*)?$")

# The LLVM license, for toolchain/llvm when the LLVM folder has none (the official
# Windows installer installs no license file). Text of llvm/LICENSE.TXT at llvmorg-23.1.3.
LLVM_LICENSE_COPY = os.path.join(ROOT, "tools", "licenses", "LLVM-LICENSE.TXT")

# Modules the bundled Python must have: the launcher (tkinter, ctypes), the build
# (pycryptodome, zlib, hashlib, multiprocessing for the lifter) and the lobby client
# (asyncio, ssl; sqlite3 for "Host for friends").
PY_SELFTEST = (
    "import sys, json, ssl, sqlite3, ctypes, zlib, hashlib, asyncio, multiprocessing, tkinter\n"
    "from Crypto.Cipher import AES\n"
    "assert AES.new(bytes(16), AES.MODE_ECB).encrypt(bytes(16)).hex() == '66e94bd4ef8a2c3b884cfa59ca342b2e'\n"
    # the updater's release signature check (launcher/release_sig.py) works with this Python: RFC 8032 test 2
    "sys.path.insert(0, 'launcher'); import release_sig; sys.path.pop(0)\n"
    "pk = bytes.fromhex('3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c')\n"
    "sg = bytes.fromhex('92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da'\n"
    "                   '085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00')\n"
    "assert release_sig.verify(pk, b'\\x72', sg) and not release_sig.verify(pk, b'\\x73', sg)\n"
    "print(json.dumps({'version': sys.version.split()[0], 'tcl': tkinter.Tcl().eval('info patchlevel'),\n"
    "                  'prefix': sys.prefix, 'path': sys.path}))\n")


# --------------------------------------------------------------------------- helpers

def log(msg):
    print(msg, flush=True)


def warn(msg):
    log(f"WARNING: {msg}")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning::{msg.splitlines()[0]}", flush=True)


def fail(msg):
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error::{msg.splitlines()[0]}", flush=True)
    sys.exit(msg)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def git(*args, cwd=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True)


def dir_size(d):
    return sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(d) for f in fs)


def mb(n):
    return f"{n / 1e6:,.1f} MB"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parse_version(s):
    """'0.1.0-preview' (a leading 'v' as in the tag is dropped); exits on anything else."""
    v = s[1:] if s[:1] in ("v", "V") and s[1:2].isdigit() else s
    if not VERSION_RE.match(v):
        fail(f"--version {s!r}: expected MAJOR.MINOR.PATCH with an optional -suffix "
             "(0.1.0, 0.1.0-preview, 0.2.0-rc.1)")
    return v


def msvc_prefix():
    """What a cmd.exe command needs in front to have the MSVC x64 environment: '' when this
    process already has it (CI's ilammy/msvc-dev-cmd, a Developer Command Prompt), else a
    call of vcvars64.bat found with vswhere, None when there is neither. (Calling vcvars a
    second time in an already set-up shell can overflow cmd's 8191-character line.)"""
    if (os.environ.get("VCINSTALLDIR") and os.environ.get("INCLUDE") and os.environ.get("LIB")
            and os.environ.get("VSCMD_ARG_TGT_ARCH", "x64").lower() == "x64"):
        return ""
    bat = prereqs.vcvars()
    return f'call "{bat}" >nul && ' if bat else None


def find_clang(llvm):
    """(clang-cl.exe, 'X.Y.Z') -- from --llvm when given, so the runtime, the stub and the
    player's game DLL are all compiled by the clang the zip ships; else prereqs' choice."""
    if llvm:
        exe = os.path.join(llvm, "bin", "clang-cl.exe")
        if not os.path.exists(exe):
            fail(f"--llvm {llvm}: no bin\\clang-cl.exe there")
    else:
        found = prereqs.clang_cl()
        if not found:
            return None, None
        exe = found[0]
    r = subprocess.run([exe, "--version"], capture_output=True, text=True)
    m = re.search(r"clang version (\d+\.\d+\.\d+)", r.stdout)
    return exe, (m.group(1) if m else "unknown")


def source_commit():
    """Commit of this checkout (with '-dirty' when tracked files differ from it)."""
    try:
        sha = git("rev-parse", "HEAD", cwd=ROOT).stdout.strip()
        dirty = git("status", "--porcelain", "--untracked-files=no", cwd=ROOT).stdout.strip()
        return sha + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return os.environ.get("GITHUB_SHA", "unknown")


def build_time():
    """UTC build time; SOURCE_DATE_EPOCH (reproducible-builds convention) wins when set."""
    sde = os.environ.get("SOURCE_DATE_EPOCH")
    t = (datetime.datetime.fromtimestamp(int(sde), datetime.timezone.utc) if sde
         else datetime.datetime.now(datetime.timezone.utc))
    return t.isoformat(timespec="seconds")


def link_epoch():
    """The build time the runtime's header gets (CMake T5DR_BUILD_EPOCH, seconds since 1970): SOURCE_DATE_EPOCH when
    set, else the time of the commit that is built -- a real date, and the same for every build of that commit, so
    two builds of one commit, staged in the same folder (docs/RELEASING.md "The runtime programs": the source
    files' paths reach the file), are the same file and carry the same build ID. None when this is no git checkout:
    the linker then writes the time of the link, as it did up to 1.2.7."""
    sde = os.environ.get("SOURCE_DATE_EPOCH")
    if sde and sde.isdigit():
        return int(sde)
    try:
        return int(git("log", "-1", "--format=%ct", cwd=ROOT).stdout.strip())
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def windows_only_env():
    """Environment with PATH reduced to Windows' own folders and no PYTHON* variables:
    what a player's PC without Python/LLVM/Visual Studio looks like to a child process."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    sysroot = os.environ.get("SystemRoot", r"C:\Windows")
    env["PATH"] = os.pathsep.join([os.path.join(sysroot, "System32"), sysroot,
                                   os.path.join(sysroot, "System32", "Wbem")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


# --------------------------------------------------------------------------- parts

def add_our_files(stage):
    for rel in OUR_FILES:
        src = os.path.join(ROOT, rel)
        if not os.path.exists(src):
            fail(f"missing {rel}")
        copy(src, os.path.join(stage, rel))
    for rel in OUR_OPTIONAL_FILES:
        src = os.path.join(ROOT, rel)
        if os.path.exists(src):
            copy(src, os.path.join(stage, rel))
        else:
            log(f"  (no {rel} in this checkout, not shipped)")
    for g in OUR_GLOBS:
        for src in sorted(glob.glob(os.path.join(ROOT, g))):
            copy(src, os.path.join(stage, os.path.relpath(src, ROOT)))


def add_recomplauncher(stage, version):
    """Easy Setup for the Windows zip. Format 1 has a display name but no version field."""
    with open(os.path.join(ROOT, "recomplauncher.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    manifest["name"] += f" {version}"
    with open(os.path.join(stage, "recomplauncher.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    copy(os.path.join(ROOT, "tools", "recomp_prepare.py"), os.path.join(stage, "tools", "recomp_prepare.py"))


def strip_pkg_keys(path):
    """ps3recomp's pkg_extract.py carries the PS3/PSP package keys as literals. The release
    may not contain keys, so swap them for a lookup in the player's keys file."""
    s = open(path, encoding="utf-8").read()
    helper = (
        "def _t5dr_key(name):\n"
        "    # T5DR release: the package keys are not shipped. tools/make_keys.py writes them to\n"
        "    # keys/ps3.keys on the player's PC; build_game.py passes its path in T5DR_KEYS.\n"
        "    path = os.environ.get(\"T5DR_KEYS\", \"\")\n"
        "    try:\n"
        "        for line in open(path):\n"
        "            if line.split(\"=\", 1)[0].strip() == name:\n"
        "                return bytes.fromhex(line.split(\"=\", 1)[1].strip())\n"
        "    except OSError:\n"
        "        pass\n"
        "    raise SystemExit(f\"package key {name} not found in T5DR_KEYS={path!r} -- run tools/make_keys.py\")\n\n")
    n_total = 0
    for var, name in (("PS3_GPKG_KEY", "PKG_AES_KEY"), ("PSP_PKG_KEY", "PKG_AES_KEY2")):
        s, n = re.subn(r'^(%s\s*=\s*)bytes\.fromhex\("[0-9a-fA-F]{32}"\)' % var,
                       lambda m, name=name: m.group(1) + f'_t5dr_key("{name}")', s, flags=re.M)
        n_total += n
    if n_total != 2:
        fail("pkg_extract.py changed upstream: could not take its keys out -- update strip_pkg_keys()")
    i = s.index("PS3_GPKG_KEY =")
    s = s[:i] + helper + s[i:]
    open(path, "w", encoding="utf-8", newline="\n").write(s)


# The upstream files patch 0129 makes unused: its stubs (libs/filesystem/edat_stub.c, runtime/ppu/sdata_stub.h)
# are compiled instead. They hold ps3recomp's EDAT / SDAT decryptor and its key constants, so they never ship.
PS3_EDAT_FILES = ["libs/filesystem/edat.c", "runtime/ppu/sdata_decrypt.h"]


def drop_edat_files(dst):
    """Remove PS3_EDAT_FILES from the staged ps3recomp tree before the runtimes are compiled from it. Both must
    be there: a missing one means the upstream layout changed (look again, as strip_pkg_keys does).
    Returns how many were removed."""
    missing = [rel for rel in PS3_EDAT_FILES if not os.path.isfile(os.path.join(dst, *rel.split("/")))]
    if missing:
        fail("ps3recomp changed upstream: " + ", ".join(missing) + " not in the staged tree -- "
             "update PS3_EDAT_FILES / drop_edat_files() and patch 0129")
    for rel in PS3_EDAT_FILES:
        os.remove(os.path.join(dst, *rel.split("/")))
    return len(PS3_EDAT_FILES)


def add_ps3recomp(stage, src, on_tree=None, macos=False):
    """ps3recomp at the pin with patches/ps3recomp/*.patch applied in name order -- by
    tools/prepare_ps3recomp.py, the same code CI and build_game.py's users rely on.
    on_tree(tree), when given, is called with the prepared clone before it is removed (the release run
    derives the upstream key constants there when it has no other source)."""
    tmp = tempfile.mkdtemp(prefix="t5dr_ps3recomp_")
    try:
        tree = os.path.join(tmp, "ps3recomp")
        if os.path.exists(src):
            src = os.path.abspath(src)
        log(f"  ps3recomp {build_game.PS3RECOMP_COMMIT} + patches, from {src}")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "prepare_ps3recomp.py"),
                            "--dest", tree, "--source", src], capture_output=True, text=True)
        if r.returncode:
            fail("ps3recomp could not be prepared:\n" + (r.stdout + r.stderr)[-4000:])
        for line in r.stdout.splitlines():
            if line.startswith("applied "):
                log(f"  {line}")
        if on_tree:
            on_tree(tree)
        dst = os.path.join(stage, "deps", "ps3recomp")
        picked = []
        for d in PS3_KEEP_DIRS:
            for dp, dns, fns in os.walk(os.path.join(tree, d)):
                dns[:] = sorted(x for x in dns if x != "__pycache__")
                picked += [os.path.join(dp, f) for f in sorted(fns)]
        picked += [os.path.join(tree, f) for f in PS3_KEEP_FILES if os.path.exists(os.path.join(tree, f))]
        for g in PS3_TOOLS_GLOBS:
            picked += sorted(glob.glob(os.path.join(tree, g)))
        # (the macOS package keeps the Objective-C sources: the Metal backend, rsx_metal_backend.m)
        skip = [p for p in PS3_SKIP if not (macos and p in ("*.m", "*.mm"))]
        n = 0
        for f in picked:
            rel = os.path.relpath(f, tree).replace("\\", "/")
            if any(fnmatch.fnmatch("/" + rel, pat) or fnmatch.fnmatch(rel, pat) for pat in skip):
                continue
            copy(f, os.path.join(dst, rel))
            n += 1
        strip_pkg_keys(os.path.join(dst, "tools", "pkg_extract.py"))
        n -= drop_edat_files(dst)
        patches = sorted(p for p in os.listdir(os.path.join(ROOT, "patches", "ps3recomp")) if p.endswith(".patch"))
        with open(os.path.join(dst, ".t5dr-vendored.json"), "w") as f:
            json.dump({"commit": build_game.PS3RECOMP_COMMIT, "patches": build_game.patch_digest(),
                       "patch_files": patches,
                       "source": f"{build_game.PS3RECOMP_URL} (branch {build_game.PS3RECOMP_BRANCH})"},
                      f, indent=1)
        log(f"  ps3recomp: {n} files, {mb(dir_size(dst))}")
        return patches
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def add_python(stage):
    """A private copy of the running CPython: interpreter, stdlib without tests/IDLE,
    tkinter with Tcl/Tk, pycryptodome. python3XY._pth keeps it away from any other Python.
    (python.org's "embeddable" zip has no tkinter, so it cannot run the launcher.)"""
    base = sys.base_prefix
    dst = os.path.join(stage, "python")
    ver = f"{sys.version_info.major}{sys.version_info.minor}"
    if not os.path.exists(os.path.join(base, "DLLs", "_tkinter.pyd")) or not os.path.isdir(os.path.join(base, "tcl")):
        fail(f"--bundle-python: the Python at {base} has no tkinter/Tcl -- use a python.org CPython with Tcl/Tk")
    for f in sorted(os.listdir(base)):
        p = os.path.join(base, f)
        if os.path.isfile(p) and (f.lower().endswith((".exe", ".dll")) or f.upper().startswith("LICENSE")):
            if f.lower() in ("python.exe", "pythonw.exe") or f.lower().endswith(".dll") or f.upper().startswith("LICENSE"):
                copy(p, os.path.join(dst, f))
    skip_lib = {"test", "idlelib", "ensurepip", "lib2to3", "turtledemo", "pydoc_data", "site-packages", "venv",
                "__pycache__", "tkinter/test", "unittest/test", "distutils/tests"}
    # macOS-only helper scripts. fetch_macholib.bat is one line ("svn export http://...") that
    # virus scanners flag as a downloader (Generic.BAT.Downloader, 8/65 on VirusTotal for
    # 0.1.8-preview); nothing ever runs it, so it stays out of the zip.
    skip_files = {"ctypes/macholib/fetch_macholib", "ctypes/macholib/fetch_macholib.bat"}
    for dp, dns, fns in os.walk(os.path.join(base, "Lib")):
        rel = os.path.relpath(dp, os.path.join(base, "Lib")).replace("\\", "/")
        dns[:] = sorted(d for d in dns if (d if rel == "." else f"{rel}/{d}") not in skip_lib and d != "__pycache__"
                        and not d.startswith("test"))
        for f in fns:
            if not f.endswith((".pyc",)) and (f if rel == "." else f"{rel}/{f}") not in skip_files:
                copy(os.path.join(dp, f), os.path.join(dst, "Lib", "" if rel == "." else rel, f))
    for dp, dns, fns in os.walk(dst):     # no batch files in the bundled Python at all
        bats = [f for f in fns if f.lower().endswith((".bat", ".cmd"))]
        if bats:
            fail(f"batch file(s) in the bundled Python (virus scanners flag them): {dp}: {bats}")
    for dp, dns, fns in os.walk(os.path.join(base, "DLLs")):
        for f in fns:
            if not f.startswith(("_test", "_ctypes_test", "_testcapi")):
                copy(os.path.join(dp, f), os.path.join(dst, "DLLs", os.path.relpath(os.path.join(dp, f),
                                                                                     os.path.join(base, "DLLs"))))
    for dp, dns, fns in os.walk(os.path.join(base, "tcl")):
        # tix8.4.3 (tkinter.tix, nothing here uses it) holds tix84.dll, the only unsigned DLL of python.org's Tcl/Tk
        dns[:] = [d for d in dns if (d not in ("demos", "tzdata", "msgs", "encoding") or "tk" in dp.lower())
                  and d != "nmake" and not d.lower().startswith("tix")]
        for f in fns:
            rel = os.path.relpath(os.path.join(dp, f), base)
            copy(os.path.join(dp, f), os.path.join(dst, rel))
    # Tcl needs its encoding tables; keep the ones a Western/CJK Windows uses.
    for d in os.listdir(os.path.join(base, "tcl")):
        if d.startswith("tcl8") and os.path.isdir(os.path.join(base, "tcl", d, "encoding")):
            enc_src = os.path.join(base, "tcl", d, "encoding")
            for f in os.listdir(enc_src):
                if f.startswith(("ascii", "cp125", "cp437", "cp850", "iso8859-1", "utf", "unicode", "cp932",
                                 "cp936", "cp949", "cp950", "identity")):
                    copy(os.path.join(enc_src, f), os.path.join(dst, "tcl", d, "encoding", f))
    # pycryptodome only (no pip, no other packages)
    try:
        import Crypto
    except ImportError:
        fail("--bundle-python needs pycryptodome in this Python (pip install -r tools/release-requirements.txt)")
    cdir = os.path.dirname(Crypto.__file__)
    for dp, dns, fns in os.walk(cdir):
        dns[:] = [d for d in dns if d not in ("__pycache__", "SelfTest")]
        for f in fns:
            if not f.endswith(".pyc"):
                copy(os.path.join(dp, f), os.path.join(dst, "Lib", "site-packages", "Crypto",
                                                       os.path.relpath(os.path.join(dp, f), cdir)))
    # No "import site": with it, site.py adds the player's own user site-packages
    # (%APPDATA%\Python\Python3XY\site-packages) to sys.path. Lib\site-packages is listed
    # here directly, which is all site would add for us (python.org's embeddable zip
    # ships its ._pth the same way).
    with open(os.path.join(dst, f"python{ver}._pth"), "w") as f:
        f.write("Lib\nDLLs\nLib\\site-packages\n.\n")
    add_pycryptodome_license(stage)
    info = check_python(stage)
    log(f"  python: {mb(dir_size(dst))}, CPython {info['version']}, Tcl/Tk {info['tcl']}, pycryptodome "
        f"{getattr(Crypto, '__version__', '?')} (self-test passed)")
    return info["version"]


def add_pycryptodome_license(stage):
    try:
        from importlib import metadata
        dist = metadata.distribution("pycryptodome")
        for f in dist.files or []:
            if os.path.basename(str(f)).upper().startswith(("LICENSE", "COPYING")):
                copy(str(dist.locate_file(f)), os.path.join(stage, "LICENSES", "pycryptodome-" + os.path.basename(str(f))))
                return
    except Exception as e:      # metadata missing: say so, the release still needs the file
        log(f"  pycryptodome license lookup failed: {e}")
    fail("no license file found for pycryptodome (its dist-info has none?)")


def check_python(stage):
    """Run the bundled interpreter with a Windows-only PATH and no PYTHON* variables: it
    must import what the launcher, the build and the lobby need, and see only its own
    folder on sys.path."""
    pydir = os.path.join(stage, "python")
    r = subprocess.run([os.path.join(pydir, "python.exe"), "-B", "-c", PY_SELFTEST], capture_output=True,
                       text=True, env=windows_only_env(), cwd=stage)
    if r.returncode:
        fail("the bundled Python failed its self-test:\n" + r.stdout + r.stderr)
    info = json.loads(r.stdout.strip().splitlines()[-1])
    pyabs = os.path.normcase(os.path.abspath(pydir))
    outside = [p for p in info["path"] if p and not os.path.normcase(os.path.abspath(p)).startswith(pyabs)]
    if outside:
        fail(f"the bundled Python is not isolated; sys.path has {outside}")
    return info


def add_llvm(stage, llvm):
    dst = os.path.join(stage, "toolchain", "llvm")
    # llvm-profdata.exe turns the shipped PGO profile (text) into the form clang reads (build_game_dll.py)
    for exe in ("clang-cl.exe", "lld-link.exe", "llvm-profdata.exe"):
        src = os.path.join(llvm, "bin", exe)
        if not os.path.exists(src):
            fail(f"--llvm {llvm}: no bin\\{exe}")
        copy(src, os.path.join(dst, "bin", exe))
    inc_root = os.path.join(llvm, "lib", "clang")
    ver = sorted(os.listdir(inc_root), key=lambda v: [int(x) if x.isdigit() else x for x in re.split(r"[.]", v)])[-1]
    shutil.copytree(os.path.join(inc_root, ver, "include"), os.path.join(dst, "lib", "clang", ver, "include"))
    lic = [c for c in (os.path.join(llvm, "LICENSE.TXT"), os.path.join(llvm, "share", "doc", "LLVM", "LICENSE.TXT"),
                       LLVM_LICENSE_COPY) if os.path.exists(c)]
    if not lic:
        fail("no LLVM license text to ship with toolchain/llvm")
    copy(lic[0], os.path.join(stage, "LICENSES", "LLVM-LICENSE.TXT"))
    log(f"  llvm: {mb(dir_size(dst))} (clang resource headers {ver})")


# The runtime of a published release, for the releases after it that change nothing it is built from. A rebuilt
# t5dr.exe is another file, so it means another build ID: every player has to run BUILD GAME again and cannot play
# with anyone on the release before (docs/RELEASING.md "Keeping the runtime").
KEPT_RUNTIME = {
    "version": "1.2.8",
    "url": "https://github.com/TheWishin/T5DROnline/releases/download/v1.2.8/T5DR-Online-1.2.8.zip",
    "inputs": "25990b6f814665495c79d6a013fa95eaeec35024903bd65e08c9d7a368477dad",
    "code_id": "9fd3d28e3605beaf",
    # True: built with the header rules of 1.2.8, so the kept files must pass tools/runtime_pe.py too.
    "header_rules": True,
    "files": {
        "runtime/t5dr.exe": "7af6bc52bc011171b15f1f4d4876818a7be852873e348a27cb960e6135880bb9",
        "runtime/t5dr.lib": "88317aef73637ff674c06e3ccbfd92d75a66345d284c617f7846f53f2311d4d7",
        "runtime/sse2/t5dr.exe": "92653c1c75871854d44b71336bd818f6f59c34ee67a0fba1a66e9a8b0e16bc49",
        "runtime/sse2/t5dr.lib": "88317aef73637ff674c06e3ccbfd92d75a66345d284c617f7846f53f2311d4d7",
    },
}


def runtime_inputs(stage):
    """A hash of every file the runtime is compiled from, line endings aside: the same for the folder being staged and
    for an unzipped release. What trim_stage() removes is left out; it cannot change unnoticed, because
    deps/ps3recomp/.t5dr-vendored.json names the pinned commit and the digest of the patch series."""
    files = [os.path.join(stage, "CMakeLists.txt")]
    for top in ("src", os.path.join("deps", "ps3recomp")):
        for folder, _, names in os.walk(os.path.join(stage, top)):
            files += [os.path.join(folder, n) for n in names if not n.endswith(".pyc")]
    h = hashlib.sha256()
    for rel, path in sorted((os.path.relpath(f, stage).replace(os.sep, "/"), f) for f in files):
        if trim_reason(rel):
            continue
        with open(path, "rb") as f:
            h.update(f"{rel}\0{hashlib.sha256(f.read().replace(bytes((13, 10)), bytes((10,)))).hexdigest()}\n".encode())
    return h.hexdigest()


class WebFile(io.RawIOBase):
    """A file on a web server that answers range requests, so that zipfile reads only what it needs."""

    def __init__(self, url, opener=urllib.request.urlopen):
        self.open, self.pos = opener, 0
        with self.open(urllib.request.Request(url, headers={"Range": "bytes=0-0"}), timeout=60) as r:
            self.url, self.size = r.geturl(), int(r.headers["Content-Range"].rsplit("/", 1)[1])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, buf):
        n = min(len(buf), self.size - self.pos)
        if n <= 0:
            return 0
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
        with self.open(req, timeout=120) as r:
            data = r.read(n)
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def keep_runtime(stage, source=None):
    """Put the runtime of KEPT_RUNTIME["version"] into the stage, read from its published zip (or from `source`, a
    local copy; environment variable T5DR_RUNTIME_ZIP). Every file must have its pinned SHA-256."""
    kept, source = KEPT_RUNTIME, source or os.environ.get("T5DR_RUNTIME_ZIP")
    root = f"T5DR-Online-{kept['version']}/"
    data = {}
    try:
        with zipfile.ZipFile(source or io.BufferedReader(WebFile(kept["url"]), 1 << 20)) as z:
            for rel in kept["files"]:
                data[rel] = z.read(root + rel)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        fail(f"cannot read the runtime of {kept['version']} from {source or kept['url']}: {e}")
    for rel, want in kept["files"].items():
        if hashlib.sha256(data[rel]).hexdigest() != want:
            fail(f"{rel} from {source or kept['url']} is not the published file (another SHA-256)")
        path = os.path.join(stage, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data[rel])
    log(f"  runtime/: the files of {kept['version']} (nothing they are built from has changed; same build ID)")


# Control Flow Guard in the runtime programs (CMake T5DR_GUARD_CF): off. With it the C library's longjmp refuses the
# jump buffer of the SPU halt jump that skips the unwind (ps3recomp patch 0064), so every SPURS job -- about 400 a fight
# frame -- pays the unwind again; and the normal runtime of 1.2.6, built without it, is clean at every scanner
# (docs/RELEASING.md "The runtime programs"). The build is asked for exactly this and the finished files are checked.
RUNTIME_GUARD_CF = False


def add_prebuilt_host(stage, clang, jobs, version="0.0.0-dev", sse2=True, rebuild=False):
    """runtime/t5dr.exe + t5dr.lib: ps3recomp's runtime without any game code (CMake
    -DT5DR_GAME_DLL=ON), built from exactly the sources staged above, static C runtime
    (no Visual C++ redistributable needed). The player's PC then compiles only the
    lifted code, into t5dr_game.dll (tools/build_game_dll.py).

    sse2 (docs/SSE2_BASELINE.md "Shipping it"): also runtime/sse2/t5dr.exe + t5dr.lib, the same runtime built with
    -DT5DR_X86_BASELINE=ON for processors without SSE4.1; BUILD GAME picks it there (build_game.choose_runtime).
    Same file name: the game DLL imports from "t5dr.exe". The normal runtime is built exactly as without it.

    When nothing it is built from has changed since KEPT_RUNTIME's release, that release's files are used instead."""
    if sse2 and not rebuild and runtime_inputs(stage) == KEPT_RUNTIME["inputs"]:
        return keep_runtime(stage)
    epoch = link_epoch()
    if epoch is None:
        warn("no commit time for the runtime's build time (no git checkout, no SOURCE_DATE_EPOCH): the linker writes "
             "the time of the link, so this build is a file of its own with its own build ID")
    facts = [build_host(stage, clang, jobs, version, baseline=False, epoch=epoch)]
    if sse2:
        facts.append(build_host(stage, clang, jobs, version, baseline=True, epoch=epoch))
        bad = runtime_pe.pair_problems(*facts)
        if bad:
            fail("the two runtimes do not belong together (tools/runtime_pe.py):\n  " + "\n  ".join(bad))


def build_host(stage, clang, jobs, version, baseline, epoch=None):
    """Builds one runtime into the stage and returns runtime_pe.facts() of the finished program, which must pass
    runtime_pe.problems() (header, version information, manifest, imports: docs/RELEASING.md "The runtime programs")."""
    pre = msvc_prefix()
    cm, nj = prereqs.cmake_ninja()
    if pre is None or not (clang[0] and cm and nj):
        fail("--prebuilt-host needs Visual Studio Build Tools (or an MSVC environment), clang-cl, CMake and Ninja")
    tmp = tempfile.mkdtemp(prefix="t5dr_host_sse2_" if baseline else "t5dr_host_")
    rel = "runtime/sse2/t5dr.exe" if baseline else "runtime/t5dr.exe"
    try:
        args = [f'"{cm}"', "-S", f'"{stage}"', "-B", f'"{tmp}"', "-G", "Ninja", f'-DCMAKE_MAKE_PROGRAM="{nj}"',
                "-DCMAKE_BUILD_TYPE=Release", "-DT5DR_GAME_DLL=ON", "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded",
                f'-DT5DR_VERSION="{version}"',
                f'-DPS3RECOMP_DIR="{os.path.join(stage, "deps", "ps3recomp")}"', f'-DSPU_DIR="{tmp}"',
                f'-DPython3_EXECUTABLE="{sys.executable}"',
                f'-DCMAKE_C_COMPILER="{clang[0]}"', f'-DCMAKE_CXX_COMPILER="{clang[0]}"']
        if baseline:
            args.append("-DT5DR_X86_BASELINE=ON")
        if epoch is not None:
            args.append(f"-DT5DR_BUILD_EPOCH={int(epoch)}")
        args.append(f"-DT5DR_GUARD_CF={'ON' if RUNTIME_GUARD_CF else 'OFF'}")
        build = f'"{cm}" --build "{tmp}"' + (f" -j {jobs}" if jobs else "")
        cmd = f'{pre}{" ".join(args)} && {build}'
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")   # no __pycache__ in the staged tools
        t0 = time.time()
        log(f"  building the runtime host{' for processors without SSE4.1 (T5DR_X86_BASELINE)' if baseline else ''}"
            f" (clang-cl {clang[1]}{', -j %d' % jobs if jobs else ''}) ...")
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)
        if r.returncode:
            fail("host build failed:\n" + (r.stdout + r.stderr)[-4000:])
        dst = os.path.join(stage, "runtime", "sse2") if baseline else os.path.join(stage, "runtime")
        for n in ("t5dr.exe", "t5dr.lib"):
            copy(os.path.join(tmp, n), os.path.join(dst, n))
        log(f"  {rel}: {os.path.getsize(os.path.join(dst, 't5dr.exe')):,} bytes, built in {time.time() - t0:.0f} s")
        facts = runtime_pe.facts(os.path.join(dst, "t5dr.exe"))
        bad = runtime_pe.problems(facts, baseline, version, epoch, guard_cf=RUNTIME_GUARD_CF)
        if bad:
            fail(f"{rel} is not the program a release ships (tools/runtime_pe.py):\n  " + "\n  ".join(bad))
        log(f"  {rel}: {runtime_pe.summary(facts)}")
        objdump = os.path.join(os.path.dirname(clang[0]), "llvm-objdump.exe")
        mapf = os.path.join(tmp, "t5dr.map")
        if not (os.path.exists(objdump) and os.path.exists(mapf)):
            log("  (no llvm-objdump next to clang-cl or no linker map: instruction-set check skipped)")
        elif baseline:
            # Nothing above SSE2 outside the C library's CPUID dispatch and the guarded ppu_fma_hw (tools/isa_audit.py)
            r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "isa_audit.py"), os.path.join(dst, "t5dr.exe"),
                                "--map", mapf, "--objdump", objdump,
                                "--fail-on", "sse3,ssse3,sse4.1,sse4.2,popcnt,lzcnt,bmi,movbe,avx,aes"],
                               capture_output=True, text=True, errors="replace")
            if r.returncode:
                fail(f"{rel} uses instructions beyond SSE2 outside the C library (it would crash on the processors "
                     "it is for):\n" + r.stdout[-4000:])
            log(f"  {rel}: nothing beyond SSE2 outside the C library's CPUID dispatch")
        else:
            # It must run on any x64 CPU with SSE4.1: AVX & co. only inside the C library's CPUID dispatch.
            dis = subprocess.run([objdump, "-d", "--no-show-raw-insn", os.path.join(dst, "t5dr.exe")],
                                 capture_output=True, text=True, errors="replace").stdout
            bad = check_binaries.isa_findings(dis, check_binaries.read_map(mapf))
            if bad:
                fail("runtime/t5dr.exe uses instructions beyond SSE4.1 outside the C library (it would crash on "
                     "older CPUs):\n" + "\n".join(f"  {dict(c)} in {w}" for w, c in sorted(bad.items())[:20]))
            log("  runtime/t5dr.exe: nothing beyond SSE4.1 outside the C library's CPUID dispatch")
        return facts
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def runtime_header_problems(stage):
    """tools/runtime_pe.py on the runtime programs in the staged folder, whoever put them there (built just now,
    installed after signing, or kept from an earlier release). The kept files of a release from before these rules
    (KEPT_RUNTIME["header_rules"] False) are shipped as they were published and only named."""
    normal = os.path.join(stage, "runtime", "t5dr.exe")
    sse2 = os.path.join(stage, "runtime", "sse2", "t5dr.exe")
    if not os.path.exists(normal):
        return []
    if not KEPT_RUNTIME.get("header_rules") and sha256_file(normal) == KEPT_RUNTIME["files"]["runtime/t5dr.exe"]:
        log(f"  runtime/: the files of {KEPT_RUNTIME['version']}, built before the header rules "
            "(tools/runtime_pe.py): not checked")
        return []
    bad, facts = runtime_pe.check_files(normal, sse2 if os.path.exists(sse2) else None, guard_cf=RUNTIME_GUARD_CF)
    for which, f in facts.items():
        log(f"  runtime ({which}): {runtime_pe.summary(f)}")
    return bad


def staged_crossplay_group(stage):
    """The crossplay group builds made from this folder declare in their stamp (build_game.crossplay_group(); release.json
    "crossplay" -- the release's own declaration, for its notes and the operator), computed from the staged copy for the
    same reason as the code ID. The lobby accepts it only for the US and EU Online programs (lobby/t5lobby/compatibility.py)."""
    code = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
            "import build_game; print(build_game.crossplay_group())")
    r = subprocess.run([sys.executable, "-B", "-c", code, os.path.join(stage, "tools")],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if r.returncode or not r.stdout.strip():
        fail("could not compute the crossplay group of the staged folder:\n" + (r.stdout + r.stderr)[-1500:])
    return r.stdout.strip().splitlines()[-1]


def staged_code_id(stage):
    """The code ID that builds made from this folder will carry (t5dr_build.json, and what the
    launcher compares to ask for a rebuild). build_game.code_id() also hashes runtime/t5dr.exe and
    tools/gamedll next to the script that runs it, so it has to run from the staged copy -- from this
    checkout it hashes something else (and the zip's release.json named an ID no build ever had)."""
    code = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
            "import build_game; print(build_game.code_id())")
    r = subprocess.run([sys.executable, "-B", "-c", code, os.path.join(stage, "tools")],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if r.returncode or not r.stdout.strip():
        fail("could not compute the code ID of the staged folder:\n" + (r.stdout + r.stderr)[-1500:])
    return r.stdout.strip().splitlines()[-1]


STUB_RC = """#include <windows.h>
1 ICON "{ico}"
1 24 "{manifest}"
1 VERSIONINFO
 FILEVERSION {v1},{v2},{v3},0
 PRODUCTVERSION {v1},{v2},{v3},0
 FILEFLAGSMASK 0x3fL
 FILEFLAGS 0x0L
 FILEOS 0x40004L
 FILETYPE 0x1L
 FILESUBTYPE 0x0L
BEGIN
  BLOCK "StringFileInfo"
  BEGIN
    BLOCK "040904b0"
    BEGIN
      VALUE "CompanyName", "T5DR Online"
      VALUE "FileDescription", "T5DR Online launcher"
      VALUE "FileVersion", "{version}"
      VALUE "InternalName", "T5DR Online"
      VALUE "LegalCopyright", "MIT License - T5DR Online contributors"
      VALUE "OriginalFilename", "T5DR Online.exe"
      VALUE "ProductName", "T5DR Online"
      VALUE "ProductVersion", "{version}"
    END
  END
  BLOCK "VarFileInfo"
  BEGIN
    VALUE "Translation", 0x409, 1200
  END
END
"""


STUB_COMPILERS = ("msvc", "clang")


def default_stub_compiler():
    """--stub-compiler's default: the T5DR_STUB_COMPILER environment variable (the release workflow
    sets it from the repository variable of that name), else msvc."""
    v = os.environ.get("T5DR_STUB_COMPILER", "").strip().lower()
    return v if v in STUB_COMPILERS else "msvc"


# Launcher stub variants for the antivirus experiments (docs/RELEASING.md "The launcher stub"). The default,
# 'checked', is not built: it is launcher/stub/T5DR Online.exe, one 'current' build that no scanner on VirusTotal
# flags. Every release ships that same file, so it stays known and cleared. Any new build is a new, unknown file
# that a scanner's model may guess wrong about. The others are built from source, for comparing:
#   current    runs only the Python in its own folder, an icon of uncompressed bitmaps (a PNG icon makes the
#              resource section look like packed code)
#   classic    the default up to 1.2.6: a PNG icon, and a pythonw.exe from PATH when the folder has none
#   plain      current + a CodeView debug entry (PDB name only, like ordinary programs)
#   dynamic    plain + the dynamic C runtime (imports like pythonw.exe; vcruntime140.dll ships beside the exe)
#   inprocess  plain + no child process: python312.dll is loaded into the stub and Py_Main is called, as
#              pythonw.exe does itself (needs the import library of the CPython that is bundled)
STUB_VARIANTS = {
    "checked": {"icon": "t5dr_bmp.ico", "defines": ["T5DR_STUB_NO_PATH_FALLBACK"], "crt": "/MT", "debug": False,
                "python": False, "vcruntime": False},
    "current": {"icon": "t5dr_bmp.ico", "defines": ["T5DR_STUB_NO_PATH_FALLBACK"], "crt": "/MT", "debug": False,
                "python": False, "vcruntime": False},
    "classic": {"icon": "t5dr.ico", "defines": [], "crt": "/MT", "debug": False, "python": False,
                "vcruntime": False},
    "plain": {"icon": "t5dr_bmp.ico", "defines": ["T5DR_STUB_NO_PATH_FALLBACK"], "crt": "/MT", "debug": True,
              "python": False, "vcruntime": False},
    "dynamic": {"icon": "t5dr_bmp.ico", "defines": ["T5DR_STUB_NO_PATH_FALLBACK"], "crt": "/MD", "debug": True,
                "python": False, "vcruntime": True},
    "inprocess": {"icon": "t5dr_bmp.ico", "defines": ["T5DR_STUB_INPROCESS"], "crt": "/MT", "debug": True,
                  "python": True, "vcruntime": False},
}


def default_stub_variant():
    """--stub-variant's default: the environment variable T5DR_STUB_VARIANT, else checked."""
    v = os.environ.get("T5DR_STUB_VARIANT", "").strip().lower()
    return v if v in STUB_VARIANTS else "checked"



def find_msvc_tools(pre):
    """(cl.exe, link.exe, rc.exe, toolset version) of the MSVC environment `pre` sets up (see
    msvc_prefix), or None when it has no cl.exe/link.exe/rc.exe. Paths come from VCToolsInstallDir and
    the Windows SDK's folder, not from a PATH search: Git for Windows has its own link.exe (coreutils)."""
    # `set VCTools` lists VCToolsInstallDir=... and VCToolsVersion=... (an `echo %VAR%` on the same line
    # as the vcvars call would be expanded before vcvars ran).
    r = subprocess.run(f"{pre}set VCTools&& where rc.exe", shell=True, capture_output=True, text=True,
                       errors="replace")
    env = dict(l.strip().split("=", 1) for l in r.stdout.splitlines() if l.startswith("VCTools") and "=" in l)
    rcs = [l.strip() for l in r.stdout.splitlines() if l.strip().lower().endswith("rc.exe")]
    tools_dir, ver = env.get("VCToolsInstallDir", ""), env.get("VCToolsVersion", "?")
    if r.returncode or not tools_dir or not rcs:
        return None
    rc = rcs[0]
    cl = os.path.join(tools_dir, "bin", "Hostx64", "x64", "cl.exe")
    link = os.path.join(tools_dir, "bin", "Hostx64", "x64", "link.exe")
    if not (os.path.exists(cl) and os.path.exists(link) and os.path.exists(rc)):
        return None
    return cl, link, rc, ver


# The starter in every release: a 'current' build of 2026-12-29 (MSVC 14.44.35207), 0 of 70 scanners on VirusTotal.
# To change it, see docs/RELEASING.md "The checked starter".
CHECKED_STUB = os.path.join(ROOT, "launcher", "stub", "T5DR Online.exe")
CHECKED_STUB_SHA256 = "54ce0701cc146a7610aeb56a1e6752bb725d64cc5dea21637aada61509d7dfda"
CHECKED_STUB_SOURCE = "d44ab5d10d02f8e5756a457b5e69eef2cad1fc31f8c6c15e1acd146aba33dd8d"      # stub_source() when it was built


def stub_source(variant="checked"):
    """A hash of what the starter is made from: source, manifest, icon, properties and options."""
    spec, h = STUB_VARIANTS[variant], hashlib.sha256()
    for name in ("t5dr_stub.c", "t5dr_stub.manifest", spec["icon"]):
        with open(os.path.join(ROOT, "launcher", "stub", name), "rb") as f:
            data = f.read()
        h.update(data if name.endswith(".ico") else data.replace(b"\r\n", b"\n"))
    h.update((STUB_RC + json.dumps(spec, sort_keys=True)).encode("utf-8"))
    return h.hexdigest()


def checked_stub_problem():
    """Why launcher/stub/T5DR Online.exe must not be shipped, or None."""
    if not os.path.isfile(CHECKED_STUB):
        return f"{CHECKED_STUB} is missing"
    if sha256_file(CHECKED_STUB) != CHECKED_STUB_SHA256:
        return f"{CHECKED_STUB} is not the checked file (another SHA-256)"
    if stub_source() != CHECKED_STUB_SOURCE:
        return "the starter's source, icon, manifest or properties changed after the checked file was built"
    return None


def stub_facts(stage):
    """What release.json says about the unsigned starter: its SHA-256, to look it up on VirusTotal."""
    exe = os.path.join(stage, "T5DR Online.exe")
    return {"stub_sha256": sha256_file(exe) if os.path.isfile(exe) else None}


def build_stub(stage, clang, version="0.0.0", compiler=None, variant=None):
    """T5DR Online.exe from launcher/stub/t5dr_stub.c: an ordinary Windows application (static
    C runtime, version information, icon, manifest).

    compiler 'msvc' (the default): cl.exe + link.exe + rc.exe of the MSVC environment, with
    /O2 /MT /GS /guard:cf and /DYNAMICBASE /NXCOMPAT /GUARD:CF /RELEASE -- what Microsoft's own tools
    emit, which some machine-learning scanners like better. Falls back to clang-cl (with a warning)
    when this PC has no cl.exe/link.exe. 'clang': clang-cl, as before 1.0.1.
    variant (msvc only; STUB_VARIANTS): 'current' is the default build; the others are the antivirus
    experiments described at STUB_VARIANTS.
    Without either compiler, a .cmd starter stands in (developer zips only; --release fails).
    Returns a text naming the compiler that was used ('MSVC 14.44.35207 ...'), or None for the .cmd."""
    compiler = compiler or default_stub_compiler()
    variant = variant or default_stub_variant()
    spec = STUB_VARIANTS[variant]
    src = os.path.join(ROOT, "launcher", "stub", "t5dr_stub.c")
    out = os.path.join(stage, "T5DR Online.exe")
    if variant == "checked":
        problem = checked_stub_problem()
        if problem:
            fail(f"T5DR Online.exe: {problem}. See docs/RELEASING.md, \"The checked starter\".")
        shutil.copyfile(CHECKED_STUB, out)
        log(f"  T5DR Online.exe: {os.path.getsize(out):,} bytes, the checked file (SHA-256 {CHECKED_STUB_SHA256})")
        return "the checked file"
    pre = msvc_prefix()
    used = None
    if pre is not None:
        tools = find_msvc_tools(pre) if compiler == "msvc" else None
        if compiler == "msvc" and not tools:
            if clang[0]:
                warn("T5DR Online.exe: no cl.exe/link.exe/rc.exe in the MSVC environment, building it with clang-cl "
                     "instead (--stub-compiler clang)")
            else:
                warn("T5DR Online.exe: no cl.exe/link.exe/rc.exe in the MSVC environment and no clang-cl")
        if variant != "current" and not tools:
            fail(f"--stub-variant {variant} needs the MSVC tools (cl.exe, link.exe)")
        if tools or clang[0]:
            tmp = tempfile.mkdtemp(prefix="t5dr_stub_")
            try:
                nums = (re.findall(r"\d+", str(version).split("-")[0]) + ["0", "0", "0"])[:3]
                rc = os.path.join(tmp, "stub.rc")
                stub_dir = os.path.join(ROOT, "launcher", "stub")
                # The manifest with LF line endings whatever git's autocrlf did to the checkout: the same
                # sources give the same T5DR Online.exe on every PC.
                manifest = os.path.join(tmp, "t5dr_stub.manifest")
                with open(os.path.join(stub_dir, "t5dr_stub.manifest"), "rb") as f:
                    xml = f.read().replace(b"\r\n", b"\n")
                with open(manifest, "wb") as f:
                    f.write(xml)
                with open(rc, "w", encoding="utf-8") as f:
                    f.write(STUB_RC.format(ico=os.path.join(stub_dir, spec["icon"]).replace("\\", "/"),
                                           manifest=manifest.replace("\\", "/"),
                                           v1=nums[0], v2=nums[1], v3=nums[2], version=version))
                res = os.path.join(tmp, "stub.res")
                obj = os.path.join(tmp, "stub.obj")
                built = os.path.join(tmp, "stub.exe")     # linked in the short temp path, copied to `out` after
                if tools:
                    cl, link, rcexe, ver = tools
                    defs = "".join(f" /D{d}" for d in spec["defines"])
                    libs = ""
                    if spec["python"]:
                        if sys.version_info[:2] != (3, 12):
                            fail("--stub-variant inprocess is written for python312.dll (the pinned CPython 3.12)")
                        pylib = os.path.join(sys.base_prefix, "libs", "python312.lib")
                        if not os.path.exists(pylib):
                            fail(f"--stub-variant inprocess needs {pylib} (the import library of this Python)")
                        libs = f' /DELAYLOAD:python312.dll delayimp.lib "{pylib}"'
                    dbg = " /DEBUG /PDBALTPATH:t5dr_stub.pdb /OPT:REF /OPT:ICF" if spec["debug"] else ""
                    cmd = (f'{pre}"{rcexe}" /nologo /c65001 /l 0x409 /fo "{res}" "{rc}" && '
                           f'"{cl}" /nologo /c /O2 {spec["crt"]} /GS /guard:cf /W3{defs} "{src}" /Fo"{obj}" && '
                           f'"{link}" /nologo /OUT:"{built}" /SUBSYSTEM:WINDOWS /MANIFEST:NO /INCREMENTAL:NO '
                           f'/DYNAMICBASE /NXCOMPAT /GUARD:CF /RELEASE{dbg} "{obj}" "{res}" kernel32.lib user32.lib{libs}')
                    used = f"MSVC {ver} (cl.exe + link.exe)" + ("" if variant == "current" else f", variant {variant}")
                else:
                    llvm_rc = os.path.join(os.path.dirname(clang[0]), "llvm-rc.exe")
                    rcexe = f'"{llvm_rc}"' if os.path.exists(llvm_rc) else "rc.exe"
                    cmd = (f'{pre}{rcexe} /nologo /fo "{res}" "{rc}" && '
                           f'"{clang[0]}" /nologo /O2 /MT "{src}" /Fo"{obj}" /Fe"{built}" '
                           f'/link /SUBSYSTEM:WINDOWS /MANIFEST:NO "{res}" kernel32.lib user32.lib')
                    used = f"clang-cl {clang[1]}"
                r = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="replace")
                if r.returncode == 0 and os.path.exists(built):
                    shutil.copy2(built, out)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            if r.returncode == 0 and os.path.exists(out):
                if spec["vcruntime"]:     # the dynamic C runtime: Microsoft's own DLL beside the exe
                    for cand in (os.path.join(stage, "python", "vcruntime140.dll"),
                                 os.path.join(sys.base_prefix, "vcruntime140.dll")):
                        if os.path.exists(cand):
                            copy(cand, os.path.join(os.path.dirname(out), "vcruntime140.dll"))
                            break
                    else:
                        fail("--stub-variant dynamic needs vcruntime140.dll (from the bundled or the running Python)")
                log(f"  T5DR Online.exe: {os.path.getsize(out):,} bytes, built with {used}")
                return used
            fail("launcher stub build failed:\n" + r.stdout + r.stderr)
    log("  no MSVC/clang-cl here: using a .cmd starter instead of T5DR Online.exe")
    with open(os.path.join(stage, "T5DR Online.cmd"), "w") as f:
        f.write('@echo off\r\ncd /d "%~dp0"\r\nif exist python\\pythonw.exe (start "" python\\pythonw.exe '
                'launcher\\t5dr_launcher.pyw) else (start "" pythonw launcher\\t5dr_launcher.pyw)\r\n')
    return None


# --------------------------------------------------------------------------- the macOS package (1.2.6)
# A source package: no bundled Python, no prebuilt runtime, no LLVM -- the player's Mac builds everything with its own
# compiler (Xcode command line tools) and Homebrew's CMake, Ninja, SDL2, glslang and spirv-cross; the launcher's
# BUILD GAME runs tools/build_game.py, whose compile step on macOS is compile_unix(). It can be made on any OS (no
# compiler is used here), so the Windows release run can produce it too.
MACOS_FILES = ["src/rollback/hook_slots.txt",   # the hook slots the lift needs for the src/ modules on a Mac
               "tools/release-requirements.txt"]   # the pycryptodome version the Windows zip ships (the starter reads it)
MACOS_STARTER = "T5DR Online.command"
MACOS_STARTER_TEXT = """#!/bin/bash
# T5DR Online for macOS (Apple silicon): double-click to start the launcher (README.txt, "macOS").
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"   # a double-clicked .command gets a bare login PATH
cd "$(dirname "$0")" || exit 1
fail() { echo; echo "$1"; echo; [ -t 0 ] && { read -n 1 -s -r -p "Press any key to close."; echo; }; exit 1; }
xcode-select -p >/dev/null 2>&1 || fail "T5DR Online needs Apple's command line tools: xcode-select --install"
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  p=$(command -v "$c" 2>/dev/null) || continue
  "$p" -c 'import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null && { PY="$p"; break; }
done
[ -n "$PY" ] || fail "T5DR Online needs Python 3.10 or newer with Tk: brew install python@3.12 python-tk@3.12"
missing=""
for t in cmake ninja glslangValidator spirv-cross; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
sdl=""; for f in /opt/homebrew/lib/libSDL2*.dylib /usr/local/lib/libSDL2*.dylib; do [ -e "$f" ] && sdl=1; done
[ -n "$sdl" ] || missing="$missing sdl2"
[ -z "$missing" ] || fail "Missing:$missing -- install them with: brew install cmake ninja sdl2 glslang spirv-cross"
# a .venv whose Python is gone (Homebrew upgraded it) or whose pip never finished is made again
if [ -e .venv ] && ! .venv/bin/python -c 'import Crypto, tkinter' >/dev/null 2>&1; then rm -rf .venv; fi
if [ ! -x .venv/bin/python ]; then
  pin=$(sed -n 's/^pycryptodome==\\([0-9][0-9.]*\\).*/\\1/p' tools/release-requirements.txt 2>/dev/null)
  echo "First start: setting up Python in .venv (pycryptodome ${pin:-latest}) ..."
  "$PY" -m venv .venv && .venv/bin/python -m pip install -q --disable-pip-version-check "pycryptodome${pin:+==$pin}" || {
    rm -rf .venv; fail "Could not set up .venv (python -m venv, pip install pycryptodome)."; }
fi
[ -n "$T5DR_STARTER_CHECK" ] && { echo "starter: ok ($(.venv/bin/python --version))"; exit 0; }
nohup .venv/bin/python launcher/t5dr_launcher.pyw > launcher-start.log 2>&1 &
"""
MACOS_README = """T5DR Online {version} for macOS (Apple silicon)
=====================================================

1. Once: Apple's command line tools and Homebrew's packages (https://brew.sh), in Terminal:
       xcode-select --install
       brew install python@3.12 python-tk@3.12 cmake ninja sdl2 glslang spirv-cross
2. Double-click "T5DR Online.command". The first time macOS refuses it (it is not signed): open System
   Settings > Privacy & Security, press "Open Anyway" next to T5DR Online.command, and double-click it again
   (macOS 14 and older: right-click it > Open > Open). The first start sets up Python in .venv (a minute);
   launcher-start.log in this folder says why, if the launcher does not open.
3. In the launcher: pick your own .pkg and .rap (Tekken 5: Dark Resurrection Online, PS3 PSN, NPUB30009
   v01.00) and press BUILD GAME. It builds the game on this Mac (about 2-3 minutes); nothing of the game
   leaves this folder.
4. Play offline from the launcher, or online from its Online tab.

Online on a Mac: {online}
Keyboard: arrow keys (d-pad), Space (cross), Q (circle), E (square), R (triangle), U/O (L1/R1), Return
(start), Tab (select); a controller works too. The training overlay (input display, frame data) is not drawn on
the Mac yet; the practice tools work. Updates: download the next ...-macOS.zip from the releases page (a Mac
package does not update itself).

"""
MACOS_ONLINE_ON = ("matches with other Macs of the same version. Matches with Windows players need a PC that built "
                   "the same version from source (docs/MACOS_ONLINE_TEST.md); the Windows release zip is another build. "
                   "A Mac plays in lockstep (no rollback yet).")
MACOS_ONLINE_OFF = "off in this package (offline play only)."


def add_macos_files(stage):
    for rel in MACOS_FILES:
        src = os.path.join(ROOT, rel)
        if not os.path.isfile(src):
            fail(f"--macos: {rel} is missing from this checkout")
        copy(src, os.path.join(stage, rel))
    with open(os.path.join(stage, MACOS_STARTER), "w", newline="\n") as f:
        f.write(MACOS_STARTER_TEXT)
    os.chmod(os.path.join(stage, MACOS_STARTER), 0o755)


def add_macos_docs(stage, version, online):
    """The macOS steps in front of README.txt's player section (add_docs wrote it)."""
    path = os.path.join(stage, "README.txt")
    body = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    text = MACOS_README.format(version=version, online=MACOS_ONLINE_ON if online else MACOS_ONLINE_OFF)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + body.replace("\r\n", "\n"))


def add_docs(stage, version):
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    m = re.search(r"<!-- players:start -->(.*?)<!-- players:end -->", readme, re.S)
    body = m.group(1).strip() if m else readme
    with open(os.path.join(stage, "README.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(f"Tekken 5: Dark Resurrection Online -- native Windows build, release {version}\n\n{body}\n")
    lic = os.path.join(stage, "LICENSES")
    os.makedirs(lic, exist_ok=True)
    copy(os.path.join(ROOT, "LICENSE"), os.path.join(lic, "T5DR-Online-MIT.txt"))
    copy(os.path.join(stage, "deps", "ps3recomp", "LICENSE"), os.path.join(lic, "ps3recomp-MIT.txt"))
    at3 = os.path.join(stage, "deps", "ps3recomp", "third_party", "at3_standalone", "COPYING.LGPLv2.1")
    if os.path.exists(at3):
        copy(at3, os.path.join(lic, "at3_standalone-LGPL-2.1.txt"))
    py_lic = os.path.join(stage, "python", "LICENSE.txt")
    if os.path.exists(py_lic):
        copy(py_lic, os.path.join(lic, "Python-PSF.txt"))


# ---- the trim
# Files that are staged by the copy steps above but that no part of the player's PC ever reads: ps3recomp's
# test programs and developer scripts, Tk's demos, clang's headers for other processors. trim_stage() takes
# them out after the runtime was compiled from the staged tree, so the trim cannot change the runtime.
# Dropping a rule = deleting its id from TRIM_RULES (docs/RELEASE.md says which rule removes what).

# The import closure of the ps3recomp tools our build names (tools/build_game.py, tools/lift_spu_jobs.py,
# tools/build_game_dll.py, CMakeLists.txt); tests/test_zip_trim.py checks it against the real tree.
PS3_TOOLS_KEEP = frozenset({
    "build_spu_workloads.py", "elf_parser.py", "extract_spu_images.py", "find_functions.py",
    "find_spu_functions.py", "gen_hle_nids.py", "nid_database.py", "nid_from_protos.json", "pkg_extract.py",
    "ppu_disasm.py", "ppu_lifter.py", "ppu_loader.py", "spu_disasm.py", "spu_lifter.py", "spu_regpromo.py",
})
PS3_TESTS_KEEP = frozenset({
    "deps/ps3recomp/runtime/ppu/tests/boot_main.cpp",     # the runtime's main (CMakeLists.txt)
    "deps/ps3recomp/runtime/spu/tests/spu_selfcheck.h",   # included by spu_helpers.h under SPU_SELFCHECK
})
# A job-module extractor (with EDAT/SDAT constants) and the lifter for its output: nothing reads them.
PS3_JOBMODS = frozenset({
    "deps/ps3recomp/tools/extract_jobmods.py",
    "deps/ps3recomp/tools/lift_jobmods.py",
})
CLANG_FOREIGN_DIRS = frozenset({
    "cuda_wrappers", "llvm_libc_wrappers", "llvm_offload_wrappers", "openmp_wrappers", "ppc_wrappers",
    "zos_wrappers", "fuzzer", "sanitizer", "xray",
})
CLANG_FOREIGN_FILES = (
    "__clang_cuda_*", "__clang_hip_*", "__clang_gpu_*", "__clang_spirv_*", "amdgpuintrin.h", "amdhsa_abi.h",
    "gpuintrin.h", "nvptxintrin.h", "spirvintrin.h", "altivec.h", "amo.h", "htmintrin.h", "htmxlintrin.h",
    "arm*.h", "riscv_*.h", "sifive_vector.h", "andes_vector.h", "hexagon_*.h", "hvx_hexagon_protos.h", "hlsl*",
    "larchintrin.h", "lasxintrin.h", "lsxintrin.h", "msa.h", "s390intrin.h", "vecintrin.h", "velintrin*.h",
    "wasm_simd128.h", "opencl-c*.h", "omp*.h",
)
TRIM_RULES = ("ps3-tests", "ps3-tools", "tk-demos", "clang-foreign")
TRIM_ALWAYS = ("ps3-jobmods",)
# The macOS package configures ps3recomp's own CMakeLists.txt (no prebuilt runtime), which on APPLE also adds test
# programs (libs/video/tests/test_shader_msl.c, runtime/ppu/tests/smoke/...): it keeps ps3recomp's tests.
MACOS_TRIM_RULES = tuple(r for r in TRIM_RULES if r != "ps3-tests")              # never switched off: the zip's key scan relies on it
TOOL_IMPORTS_OK = frozenset({"Crypto"})     # what a kept tool may import besides the standard library and its neighbours
TRIM_ROOTS = (("deps", "ps3recomp"), ("python", "tcl"), ("toolchain", "llvm", "lib", "clang"))


def trim_reason(rel, rules=TRIM_RULES):
    """rel: a path inside the release folder, forward slashes. The id of the rule that removes it, or None.
    The rules of TRIM_ALWAYS match whatever `rules` holds."""
    rel = rel.replace("\\", "/").strip("/")
    p = rel.split("/")
    if rel in PS3_JOBMODS:
        return "ps3-jobmods"
    if p[:2] == ["deps", "ps3recomp"]:
        if "ps3-tests" in rules and "tests" in p[2:-1] and rel not in PS3_TESTS_KEEP:
            return "ps3-tests"
        if "ps3-tools" in rules and len(p) == 4 and p[2] == "tools" and p[3] not in PS3_TOOLS_KEEP:
            return "ps3-tools"
    if ("tk-demos" in rules and len(p) > 4 and p[:2] == ["python", "tcl"] and p[2].lower().startswith("tk")
            and p[3] == "demos"):
        return "tk-demos"
    if ("clang-foreign" in rules and len(p) >= 7 and p[:4] == ["toolchain", "llvm", "lib", "clang"]
            and p[5] == "include"):
        if len(p) > 7 and p[6] in CLANG_FOREIGN_DIRS:
            return "clang-foreign"
        if len(p) == 7 and any(fnmatch.fnmatchcase(p[6], pat) for pat in CLANG_FOREIGN_FILES):
            return "clang-foreign"
    return None


def stage_names(root):
    """Every file below root as a sorted list of relative paths with forward slashes."""
    out = []
    for dp, _, fns in os.walk(root):
        for f in fns:
            out.append(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
    return sorted(out)


def trim_leftovers(names, rules=TRIM_RULES):
    """[(rel, rule)] for every name that still has a trim_reason."""
    out = []
    for n in names:
        r = trim_reason(n, rules)
        if r:
            out.append((n, r))
    return out


def trim_stage(stage, rules=TRIM_RULES):
    """Remove every file with a trim_reason, then the folders that became empty. Returns {rule: (files, bytes)}."""
    if not os.path.isfile(os.path.join(stage, "deps", "ps3recomp", ".t5dr-vendored.json")):
        fail(f"trim: {stage} is not a staged release folder (no deps/ps3recomp/.t5dr-vendored.json)")
    if os.path.exists(os.path.join(stage, ".git")):
        fail(f"trim: {stage} is a git checkout, not a staged release folder")
    counts = {r: (0, 0) for r in TRIM_ALWAYS + tuple(rules)}
    for parts in TRIM_ROOTS:
        top = os.path.join(stage, *parts)
        if not os.path.isdir(top):
            continue
        for dp, _, fns in os.walk(top):
            for f in fns:
                p = os.path.join(dp, f)
                rule = trim_reason(os.path.relpath(p, stage).replace(os.sep, "/"), rules)
                if rule:
                    n, size = counts.get(rule, (0, 0))
                    counts[rule] = (n + 1, size + os.path.getsize(p))
                    os.remove(p)
        for dp, dns, fns in os.walk(top, topdown=False):
            if dp != top and not os.listdir(dp):
                os.rmdir(dp)
    for rule, (n, size) in counts.items():
        log(f"  trim: {rule} {n} files, {mb(size)}")
    return counts


def py_imports(text):
    """The top-level module names of every import statement of a Python source, at any depth (AST)."""
    import ast
    out = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            out.add(node.module.split(".")[0])
    return out


def _py_strings(text):
    import ast
    return {n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def tools_closure(seeds, files):
    """files: {file name: source text} of one tools folder. The names reachable from seeds through imports
    (<module>.py in files) and through string literals that equal a name in files."""
    seen, todo = set(), [s for s in seeds if s in files]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        if not f.endswith(".py"):
            continue
        nxt = {m + ".py" for m in py_imports(files[f])} | _py_strings(files[f])
        todo += [x for x in nxt if x in files and x not in seen]
    return seen


def tools_import_gaps(files, check=None, ok=TOOL_IMPORTS_OK):
    """[(file, module)]: imports of the .py files in `check` (default: all of files) that are neither a
    standard-library module (sys.stdlib_module_names), nor in `ok`, nor <module>.py in files."""
    gaps = []
    for f in sorted(files if check is None else check):
        if not f.endswith(".py") or f not in files:
            continue
        for m in sorted(py_imports(files[f])):
            if m not in sys.stdlib_module_names and m not in ok and m + ".py" not in files:
                gaps.append((f, m))
    return gaps


def check_trimmed(stage, rules=TRIM_RULES):
    """Fail the run unless the staged folder is trimmed and complete: no trim leftover; every PS3_TOOLS_KEEP
    name and both PS3_TESTS_KEEP paths exist; tools_import_gaps of the kept tools is empty."""
    names = stage_names(stage)
    left = trim_leftovers(names, rules)
    if left:
        fail("files the trim removes are still staged:\n  " + "\n  ".join(f"{n} ({r})" for n, r in left[:20]))
    tools = os.path.join(stage, "deps", "ps3recomp", "tools")
    have = set(names)
    missing = sorted({"deps/ps3recomp/tools/" + n for n in PS3_TOOLS_KEEP} | PS3_TESTS_KEEP)
    missing = [m for m in missing if m not in have]
    if missing:
        fail("build inputs missing from the staged folder:\n  " + "\n  ".join(missing))
    files = {}
    for f in os.listdir(tools):
        if os.path.isfile(os.path.join(tools, f)) and f.endswith((".py", ".json")):
            with open(os.path.join(tools, f), encoding="utf-8", errors="replace") as fh:
                files[f] = fh.read() if f.endswith(".py") else ""
    try:
        gaps = tools_import_gaps(files, check=PS3_TOOLS_KEEP)
    except SyntaxError as e:
        fail(f"a kept ps3recomp tool does not parse: {e}")
    if gaps:
        fail("kept ps3recomp tools import modules the release does not ship:\n  "
             + "\n  ".join(f"{f}: {m}" for f, m in gaps))
    log(f"  trim check: no leftovers, {len(PS3_TOOLS_KEEP)} build tools complete")


def sweep_pycache(stage):
    for dp, dns, _ in os.walk(stage):
        for d in [d for d in dns if d == "__pycache__"]:
            shutil.rmtree(os.path.join(dp, d), ignore_errors=True)
        dns[:] = [d for d in dns if d != "__pycache__"]


def add_linux_start(stage):
    """play-on-linux.sh beside T5DR Online.exe: finds Proton and starts the same launcher (docs/LINUX_STEAM_DECK.md)."""
    with open(os.path.join(stage, play_on_linux.NAME), "wb") as f:
        f.write(play_on_linux.text("t5dr"))


def write_zip(stage, zpath, name):
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for dp, dns, fns in os.walk(stage):
            dns.sort()
            for f in sorted(fns):
                p = os.path.join(dp, f)
                arc = os.path.join(name, os.path.relpath(p, stage))
                if f == MACOS_STARTER or (f == play_on_linux.NAME and dp == stage):    # must stay executable after unzip
                    zi = zipfile.ZipInfo.from_file(p, arc)
                    zi.create_system = 3          # Unix: Info-ZIP unzip ignores the mode of an MS-DOS entry
                    zi.external_attr = (0o100755 & 0xFFFF) << 16
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    with open(p, "rb") as fh:
                        zf.writestr(zi, fh.read())
                    continue
                zf.write(p, arc)


# --------------------------------------------------------------------------- the scan

def load_key_patterns(keys_file):
    pats = []
    if not keys_file or not os.path.exists(keys_file):
        return pats
    for line in open(keys_file):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, val = line.split("=", 1)
        try:
            b = bytes.fromhex(val.strip())
        except ValueError:
            continue
        if len(b) < 8:
            continue
        h = b.hex()
        forms = [b, h.encode(), h.upper().encode(),
                 ", ".join("0x%02x" % x for x in b[:8]).encode(), ", ".join("0x%02X" % x for x in b[:8]).encode(),
                 ",".join("0x%02x" % x for x in b[:8]).encode(), ",".join("0x%02X" % x for x in b[:8]).encode()]
        pats.append((name.strip(), forms))
    return pats


def classify(name, data):
    """Reasons this file looks game-derived (empty list: fine)."""
    why = []
    # ZIP names can use either separator, independent of the scanner's host OS.
    path_parts = [p.lower() for p in re.split(r"[\\/]", name)]
    base = path_parts[-1]
    parts = path_parts[:-1]
    for pat in FORBIDDEN_NAMES:
        if fnmatch.fnmatch(base, pat):
            why.append(f"name matches {pat}")
    for d in FORBIDDEN_DIRS:
        if d in parts:
            why.append(f"inside a '{d}' folder")
    if data[:4] == b"\x7fELF" and len(data) > 0x14:
        mach = int.from_bytes(data[0x12:0x14], "big" if data[5] == 2 else "little")
        if mach in (0x15, 0x17):
            why.append("PS3 PPU/SPU ELF")
    if len(data) > BIG_BINARY and base.endswith((".exe", ".dll")) and "toolchain/llvm/" not in name.replace("\\", "/"):
        why.append(f"unexpectedly big binary ({len(data) / 1e6:.0f} MB) outside toolchain/llvm")
    if data[:4] == b"SCE\0":
        why.append("SELF/SCE container")
    if data[:4] == b"\x7fPKG":
        why.append("PS3 package")
    if data[:4] == b"\0PSF":
        why.append("PARAM.SFO")
    # Custom replay folders and renamed files must not hide match data. These
    # are the on-disk and decompressed payload signatures in netplay/replay.cpp.
    if data.startswith((b"T5REPLAY ", b"T5LIVE ", b"T5RP")):
        why.append("player replay or live spectator stream")
    # lifted code under any name or cut into pieces: it names guest functions func_XXXXXXXX
    # everywhere (a 100 KB piece has ~150); the most any ps3recomp source has is 38.
    if is_profile_path(name):
        # the lifted code's PGO profile names 7,000+ lifted functions by design: accepted at its one path
        # only when it holds nothing but function names, structural hashes and execution counts
        why += ["PGO profile: " + p for p in profile_check.check(data)]
        return why
    n = len(RE_LIFTED.findall(data))
    if n >= 100:
        why.append(f"looks like lifted game code ({n} func_XXXXXXXX names)")
    return why


def is_profile_path(name):
    """tools/gamedll/t5dr_lifted.proftext in the staged folder, or one folder down in the zip."""
    n = name.replace("\\", "/")
    return n == profile_check.PROFILE_PATH or (n.endswith("/" + profile_check.PROFILE_PATH)
                                               and n.count("/") == profile_check.PROFILE_PATH.count("/") + 1)


# The only way to run a scan without the upstream key constants: tests of other checks. No path of this tool
# passes it (tests/test_keys_out_release.py reads the calls with ast).
NO_UPSTREAM = object()


def upstream_source(ps3recomp):
    """Where the upstream key constants come from, in this order: --ps3recomp when it is a local clone that
    holds the pin, then deps/ps3recomp of this checkout. None when neither does (a staging run then uses the
    clone it prepares; --scan-only and --sign-stage finish fail)."""
    cands = []
    if ps3recomp and os.path.isdir(ps3recomp):
        cands.append(ps3recomp)
    cands.append(os.path.join(ROOT, "deps", "ps3recomp"))
    return upstream_keys.pick_source(cands)


def load_upstream(clone):
    """The matcher for the upstream key constants of the pin in `clone`; the run stops when the derivation
    fails or finds fewer than upstream_keys.FLOOR values. Nothing of a value is ever printed."""
    try:
        m = upstream_keys.Matcher(upstream_keys.derive(clone))
    except upstream_keys.UpstreamKeysError as e:
        fail(f"upstream key constants: {e} -- pass --ps3recomp <a local ps3recomp clone that holds the pin>")
    log(f"upstream key constants: {m.count} values from {clone} at {upstream_keys.pin()[:7]}")
    return m


def scan_files(items, key_pats, game_index, upstream):
    """items: iterable of (relative name, bytes). Returns (list of (name, reason), file count, bytes).
    upstream: the upstream_keys.Matcher searched on every file (required; NO_UPSTREAM only in tests)."""
    if upstream is not NO_UPSTREAM and not isinstance(upstream, upstream_keys.Matcher):
        fail("scan_files needs the upstream key matcher (upstream_keys.Matcher)")
    bad = []
    count = size = 0
    for name, data in items:
        count += 1
        size += len(data)
        for r in classify(name, data):
            bad.append((name, r))
        for kname, forms in key_pats:
            if any(f in data for f in forms):
                bad.append((name, f"contains key {kname}"))
        if game_index and len(data) in game_index:
            h = hashlib.sha1(data).hexdigest()
            if h in game_index[len(data)]:
                bad.append((name, f"identical to game-derived file {game_index[len(data)][h]}"))
        if upstream is not NO_UPSTREAM:
            try:
                found = upstream.find(name, data)
            except upstream_keys.UpstreamKeysError as e:
                fail(f"{name}: {e}")
            for f in found:
                bad.append((name, str(f)))
    return bad, count, size


def scan_zip(zpath, key_pats, game_index, upstream, label="zip"):
    """Scan every entry of a zip (scan_files) and report it. True when nothing was found."""
    return report(label, *scan_files(iter_zip(zpath), key_pats, game_index, upstream), upstream,
                  local_keys=bool(key_pats))


def iter_dir(d):
    for dp, _, fns in os.walk(d):
        for f in fns:
            p = os.path.join(dp, f)
            with open(p, "rb") as fh:
                yield os.path.relpath(p, d).replace("\\", "/"), fh.read()


def iter_zip(z):
    with zipfile.ZipFile(z) as zf:
        for info in zf.infolist():
            if not info.is_dir():
                yield info.filename, zf.read(info)


def index_game(dirs):
    idx = {}
    for d in dirs or []:
        for dp, _, fns in os.walk(d):
            for f in fns:
                p = os.path.join(dp, f)
                try:
                    n = os.path.getsize(p)
                    if n < 64:
                        continue
                    h = hashlib.sha1()
                    with open(p, "rb") as fh:
                        for b in iter(lambda: fh.read(1 << 20), b""):
                            h.update(b)
                    idx.setdefault(n, {})[h.hexdigest()] = p
                except OSError:
                    pass
    return idx


def report(label, bad, count, size, upstream, local_keys=False):
    if bad:
        log(f"\nSCAN FAILED ({label}): {len(bad)} problem(s)")
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::error::game-data scan failed on {label}: {len(bad)} problem(s), first: {bad[0][0]}: {bad[0][1]}")
        for n, r in bad[:50]:
            log(f"  {n}: {r}")
        return False
    searched = ("upstream key constants: NOT searched" if upstream is NO_UPSTREAM
                else f"{upstream.count} upstream key constants searched")
    log(f"scan OK ({label}): {count} files, {mb(size)} -- no game files, no lifted code, no keys "
        f"({searched}; local keys file: {'searched' if local_keys else 'not present'})")
    return True


# --------------------------------------------------------------------------- code signing

def export_to_sign(stage, dest):
    """Copy the files we sign (tools/code_signing.py signable_files) to `dest`, keeping their relative
    paths: what the signing service gets. Nothing else leaves the folder."""
    files = code_signing.signable_files(stage)
    if not files:
        fail("--sign-stage prepare: no program to sign in the staged folder")
    if os.path.exists(dest):
        shutil.rmtree(dest)
    for rel in files:
        target = os.path.join(dest, *rel.split("/"))
        copy(os.path.join(stage, *rel.split("/")), target)
        log(f"  to sign: {rel} ({os.path.getsize(target):,} bytes, sha256 {sha256_file(target)[:16]}...)")
    return files


def install_signed(stage, signed_dir, accept_untrusted=False):
    """Put the signed copies from `signed_dir` over the built files. Each one must exist, carry a
    signature that Windows reports as Valid, and be the built file plus that signature -- a signing
    service may add a certificate to our program and change nothing else. Returns the list."""
    files = code_signing.signable_files(stage)
    if not files:
        fail("--sign-stage finish: no program to sign in the staged folder")
    done = []
    for rel in files:
        built = os.path.join(stage, *rel.split("/"))
        signed = os.path.join(signed_dir, *rel.split("/"))
        if not os.path.isfile(signed):
            fail(f"{rel}: the signing service returned no signed copy (expected {signed})")
        with open(built, "rb") as f:
            built_bytes = f.read()
        with open(signed, "rb") as f:
            signed_bytes = f.read()
        try:
            has_sig = code_signing.certificate_table(signed_bytes)[1] > 0
            same = code_signing.same_program(built_bytes, signed_bytes)
        except ValueError as e:
            fail(f"{rel}: {e}")
        if not has_sig:
            fail(f"{rel}: the returned file has no signature")
        if not same:
            fail(f"{rel}: the signed file is not the file built in this run (more than a signature differs)")
        status, subject = code_signing.authenticode_status(signed)
        if status != "Valid" and not (accept_untrusted and status in ("UnknownError", "NotTrusted")):
            fail(f"{rel}: Windows reports the signature as {status} (signer: {subject or 'none'})")
        shutil.copy2(signed, built)
        log(f"  signed: {rel} -- {status}, {subject}")
        done.append(rel)
    return done


def check_stage(stage, clang, release, key_pats, game_index, upstream, rules=TRIM_RULES):
    """The checks on the staged folder before it becomes a zip (or before it is sent to be signed)."""
    sweep_pycache(stage)
    check_trimmed(stage, rules)
    llvm_bin = os.path.dirname(clang[0]) if clang[0] else None
    if llvm_bin and os.path.exists(os.path.join(llvm_bin, "llvm-readobj.exe")):
        log("checking the binaries for a clean Windows 10/11 (tools/check_binaries.py)")
        problems, _ = check_binaries.check_release(stage, llvm_bin, log=log)
        if problems:
            fail("binaries that would not run on every Windows 10/11 PC:\n  " + "\n  ".join(problems))
    else:
        log("  (no llvm-readobj next to clang-cl: import check skipped)")
    bad = runtime_header_problems(stage)
    if bad:
        fail("the runtime programs are not what a release ships (tools/runtime_pe.py):\n  " + "\n  ".join(bad))

    # Script files in a game download are what virus scanners flag first: 0.1.8/0.1.9-preview got
    # "Generic.BAT.Downloader" from 8 of 62-65 scanners. The zip carries none.
    scripts = [os.path.relpath(os.path.join(dp, f), stage) for dp, _, fns in os.walk(stage) for f in fns
               if f.lower().endswith((".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".hta"))]
    if scripts and release:
        fail("script files in the release (virus scanners flag them): " + ", ".join(sorted(scripts)[:20]))
    ok = report("folder", *scan_files(iter_dir(stage), key_pats, game_index, upstream), upstream,
                local_keys=bool(key_pats))
    if not ok:
        fail("refusing to package: see the scan above")
    log(f"folder: {mb(dir_size(stage))}")


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="0.0.0-dev",
                    help="release version, MAJOR.MINOR.PATCH[-suffix]; a leading v is dropped (default 0.0.0-dev)")
    ap.add_argument("--release", action="store_true",
                    help="the published layout: --bundle-python --prebuilt-host --zip (needs --llvm)")
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    ap.add_argument("--ps3recomp", default=build_game.PS3RECOMP_URL,
                    help="git URL or local clone to take ps3recomp from (default: the pinned upstream)")
    ap.add_argument("--bundle-python", action="store_true", help="ship a private copy of this Python")
    ap.add_argument("--llvm", help="LLVM folder (bin/clang-cl.exe, bin/lld-link.exe, lib/clang/N/include) to ship "
                                   "in toolchain/llvm and to compile the runtime and the stub with "
                                   "(tools/fetch_llvm.py gets the pinned one)")
    ap.add_argument("--rebuild-runtime", action="store_true",
                    help="compile the runtime even when an earlier release's can be kept (new build ID: every player "
                         "has to run BUILD GAME again)")
    ap.add_argument("--prebuilt-host", action="store_true",
                    help="ship the runtime precompiled (runtime/t5dr.exe); players then need no Visual Studio "
                         "(use together with --llvm)")
    ap.add_argument("--jobs", type=int, help="parallel compile jobs for the runtime host (default: all cores)")
    ap.add_argument("--keys", default=os.path.join(ROOT, "keys", "ps3.keys"),
                    help="key file whose keys must not appear anywhere (default keys/ps3.keys)")
    ap.add_argument("--game-dir", action="append", help="folder of game-derived files to cross-check (repeatable)")
    ap.add_argument("--zip", action="store_true", help="also write the zip and SHA256SUMS")
    ap.add_argument("--macos", action="store_true",
                    help="the macOS package (1.2.6): T5DR-Online-<version>-macOS, a source package the player's Mac "
                         "builds (no bundled Python, runtime or LLVM); SHA256SUMS-macOS instead of SHA256SUMS. Runs "
                         "on any OS")
    ap.add_argument("--macos-no-online", action="store_true",
                    help="with --macos: builds made from the package stay offline (release.json macos_online false)")
    ap.add_argument("--scan-only", metavar="PATH", help="only scan this folder or zip")
    ap.add_argument("--stub-compiler", choices=STUB_COMPILERS, default=default_stub_compiler(),
                    help="what builds T5DR Online.exe: msvc = cl.exe + link.exe (default; falls back to clang-cl "
                         "with a warning when this PC has no MSVC tools), clang = clang-cl. Default: the "
                         "environment variable T5DR_STUB_COMPILER, else msvc")
    ap.add_argument("--stub-variant", choices=sorted(STUB_VARIANTS), default=default_stub_variant(),
                    help="T5DR Online.exe (see STUB_VARIANTS in this file and docs/RELEASING.md): checked (default: the "
                         "file no scanner flags), or built from source for comparing: current, classic, plain, "
                         "dynamic, inprocess. Default: the environment variable T5DR_STUB_VARIANT, else checked")
    ap.add_argument("--sign-stage", choices=("prepare", "finish"),
                    help="code signing in two halves: 'prepare' builds and stages, runs the checks and copies the "
                         "files to sign to <out>/to-sign/ (no zip); 'finish' (needs --signed-dir) installs the "
                         "signed copies and writes the zip. Without it: one run, nothing signed")
    ap.add_argument("--signed-dir", metavar="DIR",
                    help="with --sign-stage finish: the folder the signing service filled, same relative paths "
                         "as <out>/to-sign/")
    ap.add_argument("--accept-untrusted-signature", action="store_true",
                    help="testing only: accept a signature Windows does not trust (a self-signed test certificate)")
    a = ap.parse_args()

    key_pats = load_key_patterns(a.keys)
    if not key_pats:
        log(f"note: no key file at {a.keys}; the scan for the local keys file's keys is skipped (pass --keys on a "
            "PC that has one). The upstream key constants are searched on every run.")
    game_index = index_game(a.game_dir)

    # The upstream key constants are searched on every path: --scan-only and --sign-stage finish need a local
    # clone that holds the pin; a staging run may take them from the clone it prepares (add_ps3recomp).
    src = upstream_source(a.ps3recomp)
    upstream = load_upstream(src) if src else None
    if upstream is None and (a.scan_only or a.sign_stage == "finish"):
        fail("no source for the upstream key constants: pass --ps3recomp <a local ps3recomp clone that holds the "
             f"pinned commit {build_game.PS3RECOMP_COMMIT[:7]}> (deps/ps3recomp of this checkout does not hold it)")

    if a.scan_only:
        if a.scan_only.lower().endswith(".zip"):
            ok = scan_zip(a.scan_only, key_pats, game_index, upstream, label=a.scan_only)
        else:
            ok = report(a.scan_only, *scan_files(iter_dir(a.scan_only), key_pats, game_index, upstream), upstream,
                        local_keys=bool(key_pats))
        sys.exit(0 if ok else 1)

    version = parse_version(a.version)
    if a.macos_no_online and not a.macos:
        fail("--macos-no-online belongs to --macos")
    if a.macos and (a.release or a.bundle_python or a.prebuilt_host or a.llvm or a.sign_stage):
        fail("--macos is a source package: no --release, --bundle-python, --prebuilt-host, --llvm or --sign-stage")
    if a.release:
        if not a.llvm:
            fail("--release needs --llvm (python tools/fetch_llvm.py --dest DIR gets the pinned LLVM)")
        a.bundle_python = a.prebuilt_host = a.zip = True
    if a.sign_stage == "finish" and not a.signed_dir:
        fail("--sign-stage finish needs --signed-dir (the folder with the signed copies)")
    if a.signed_dir and a.sign_stage != "finish":
        fail("--signed-dir belongs to --sign-stage finish")
    clang = find_clang(a.llvm)

    out = os.path.abspath(a.out)
    name = f"T5DR-Online-{version}" + ("-macOS" if a.macos else "")
    stage = os.path.join(out, name)
    release_json = os.path.join(stage, "release.json")

    if a.sign_stage == "finish":
        if not os.path.isfile(release_json):
            fail(f"--sign-stage finish: no staged folder at {stage} (run --sign-stage prepare first)")
        with open(release_json) as f:
            info = json.load(f)
        info["signed"] = install_signed(stage, os.path.abspath(a.signed_dir), a.accept_untrusted_signature)
        info["code_id"] = staged_code_id(stage)      # hashes runtime/t5dr.exe, which now carries a signature
        info["crossplay"] = {"group": staged_crossplay_group(stage), "editions": ["US", "EU-Online"]}
        with open(release_json, "w") as f:
            json.dump(info, f, indent=1)
    else:
        if os.path.exists(stage):
            shutil.rmtree(stage)
        os.makedirs(stage)
        log(f"staging {stage}")
        add_our_files(stage)
        derived = []
        patches = add_ps3recomp(stage, a.ps3recomp,
                                on_tree=None if upstream else (lambda tree: derived.append(load_upstream(tree))),
                                macos=a.macos)
        upstream = upstream or (derived[0] if derived else None)
        if upstream is None:
            fail("no source for the upstream key constants (the prepared ps3recomp clone gave none)")
        py_ver = add_python(stage) if a.bundle_python else None
        if a.llvm:
            add_llvm(stage, a.llvm)
        if a.prebuilt_host:
            add_prebuilt_host(stage, clang, a.jobs, version, rebuild=a.rebuild_runtime)
        if a.macos:
            add_macos_files(stage)                 # hook slots + T5DR Online.command (no Windows starter)
            stub = None
        else:
            add_recomplauncher(stage, version)
            add_linux_start(stage)
            stub = build_stub(stage, clang, version, a.stub_compiler, a.stub_variant)
        if not stub and a.release:
            fail("--release needs the native starter T5DR Online.exe (MSVC or clang-cl)")
        add_docs(stage, version)
        if a.macos:
            add_macos_docs(stage, version, not a.macos_no_online)
        trim_stage(stage, MACOS_TRIM_RULES if a.macos else TRIM_RULES)
        info = {"name": "T5DR Online", "version": version, "code_id": staged_code_id(stage),
                "crossplay": {"group": staged_crossplay_group(stage), "editions": ["US", "EU-Online"]},
                "ps3recomp": build_game.PS3RECOMP_COMMIT, "patches": patches, "game": build_game.GAME_NAME,
                "commit": source_commit(), "built": build_time(),
                "llvm": clang[1] if a.llvm else None, "python": py_ver, "prebuilt_host": bool(a.prebuilt_host),
                "stub_compiler": stub, "stub_variant": a.stub_variant, **stub_facts(stage), "signed": []}
        if info["code_id"] == KEPT_RUNTIME["code_id"]:
            log(f"  the build ID is the one of {KEPT_RUNTIME['version']}: nobody has to run BUILD GAME again")
        if a.macos:   # build_game.mac_package_online() reads macos_online (the launcher passes no --macos-online)
            info.update(platform="macos", macos_online=not a.macos_no_online, stub_variant=None)
        with open(release_json, "w") as f:
            json.dump(info, f, indent=1)

    check_stage(stage, clang, a.release, key_pats, game_index, upstream,
                MACOS_TRIM_RULES if a.macos else TRIM_RULES)
    if a.sign_stage == "prepare":
        export_to_sign(stage, os.path.join(out, "to-sign"))
        log("prepare done: sign the files in to-sign/, then run again with --sign-stage finish --signed-dir DIR")
        return
    if a.zip:
        zpath = os.path.join(out, name + ".zip")
        write_zip(stage, zpath, name)
        if not scan_zip(zpath, key_pats, game_index, upstream):
            os.remove(zpath)
            fail("zip removed: see the scan above")
        digest = sha256_file(zpath)
        sums = f"{digest}  {name}.zip\n"
        if not a.macos:                  # the same files once more, for Linux players: made from the checked zip
            linux = os.path.join(out, linux_archive.name_for(name + ".zip"))
            if os.path.exists(linux):
                os.remove(linux)
            linux_archive.make(zpath, linux)
            linux_archive.check(zpath, linux)
            sums += f"{sha256_file(linux)}  {os.path.basename(linux)}\n"
            log(f"Linux: {linux} ({mb(os.path.getsize(linux))})")
        # (the macOS package has its own file: SHA256SUMS is that of the Windows and Linux files, and the release signs it)
        with open(os.path.join(out, "SHA256SUMS-macOS" if a.macos else "SHA256SUMS"), "w", newline="\n") as f:
            f.write(sums)
        log(f"zip: {zpath} ({mb(os.path.getsize(zpath))})")
        log(f"sha256: {digest}")


if __name__ == "__main__":
    main()
