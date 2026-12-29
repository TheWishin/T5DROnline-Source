#!/usr/bin/env python3
"""Unpack a release zip into a fresh folder and check that it works as a player gets it.

    python tools/smoke_release.py dist/T5DR-Online-0.1.0-preview.zip --version 0.1.0-preview
                                  [--work DIR] [--no-gui]

Checks (each one is printed; exit 1 if any fails):
  layout     the zip has one top folder T5DR-Online-<version> with the starter, launcher,
             tools, the vendored ps3recomp, python/, toolchain/llvm/, runtime/, LICENSES/;
             the build inputs the zip trim keeps are there (the ps3recomp tools BUILD GAME runs or
             imports, the two kept tests/ files, clang's x86 and C headers), nothing the trim
             removes is there, and the kept tools import only the standard library, Crypto and
             each other (tools/package_release.py: PS3_TOOLS_KEEP, trim_reason, tools_import_gaps)
  stamp      release.json, recomplauncher.json and README.txt carry --version
  python     the bundled Python runs with a PATH of Windows folders only and no PYTHON*
             variables, imports tkinter/ssl/pycryptodome, and sees only its own folder
  prereqs    tools/prereqs.py, run by the bundled Python, finds everything the build needs
             inside the folder (precompiled runtime, clang-cl + lld-link)
  toolchain  toolchain/llvm's clang-cl is the version release.json names
  imports    runtime/t5dr.exe and T5DR Online.exe import only DLLs that are part of Windows
             (static C runtime: no Visual C++ redistributable needed)
  signature  (when release.json lists signed files) Windows reports every signature as Valid
  launcher   (GUI) the launcher renders every tab offscreen and exits (--screenshots mode)
  starter    (GUI) T5DR Online.exe starts the launcher from the bundled Python, with a package
             chosen (a stand-in .pkg header in launcher.json: the Build tab reads it at once); it is
             still running after --starter-seconds (15), and is then closed. 1.1.5's launcher closed
             2 s after its start with a package chosen -- this check had run without one, for 6 s
Nothing here needs the game. --no-gui skips the two GUI checks; --gui-checks starter runs only the
starter check (the release workflow requires it: it needs Tk to start, not a desktop to paint on).
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import code_signing  # noqa: E402
from package_release import (PS3_TESTS_KEEP, PS3_TOOLS_KEEP, PY_SELFTEST, stage_names,  # noqa: E402
                             tools_import_gaps, trim_leftovers, windows_only_env)

REQUIRED = [
    "T5DR Online.exe", "README.txt", "release.json", "recomplauncher.json", "CMakeLists.txt",
    "launcher/t5dr_launcher.pyw", "launcher/core.py", "launcher/problem_report.py", "launcher/problem_report_ui.py",
    "launcher/report_send.py",
    "launcher/updater.py", "launcher/release_sig.py", "launcher/controls_ui.py", "launcher/controls_edit.py",
    "launcher/controls_keyboard.py", "launcher/scroll_area.py",
    "lobby/t5lobby/client.py",
    "launcher/replays.py", "launcher/replays_ui.py", "launcher/replay_library.py",
    "tools/build_game.py", "tools/build_game_dll.py", "tools/prereqs.py", "tools/make_keys.py", "tools/recomp_prepare.py",
    "deps/ps3recomp/.t5dr-vendored.json", "deps/ps3recomp/tools/ppu_lifter.py",
    "python/python.exe", "python/pythonw.exe",
    "toolchain/llvm/bin/clang-cl.exe", "toolchain/llvm/bin/lld-link.exe", "toolchain/llvm/bin/llvm-profdata.exe",
    "tools/gamedll/t5dr_lifted.proftext", "tools/profile_check.py",
    "runtime/t5dr.exe", "runtime/t5dr.lib", "runtime/sse2/t5dr.exe", "runtime/sse2/t5dr.lib",
    "LICENSES/ps3recomp-MIT.txt", "LICENSES/Python-PSF.txt", "LICENSES/LLVM-LICENSE.TXT",
]
# What BUILD GAME needs from the parts the zip trim works on (package_release.trim_reason): the kept ps3recomp
# tools and tests/ files come from package_release; these are the rest.
SPU_DISPATCH = "deps/ps3recomp/runtime/spu/spu_dispatch_mt.c"
CLANG_HEADERS = ("immintrin.h", "emmintrin.h", "smmintrin.h", "intrin.h", "stdint.h", "stddef.h", "stdarg.h",
                 "stdbool.h", "stdatomic.h")
CLANG_INCLUDE = "toolchain/llvm/lib/clang/*/include"
DETAIL_PATHS = 10
REDIST = ("vcruntime", "msvcp", "concrt", "vcomp", "ucrtbased", "msvcr", "libomp", "python3")

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ""), flush=True)
    if not ok and os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error::release smoke test '{name}' failed: {detail.splitlines()[0] if detail else ''}", flush=True)
    return ok


def few(paths, n=DETAIL_PATHS):
    """At most n paths for a check's detail line, then how many more."""
    paths = list(paths)
    more = f" ... and {len(paths) - n} more" if len(paths) > n else ""
    return ", ".join(paths[:n]) + more


def missing_build_inputs(names):
    """names: the files of a release folder relative to its top, forward slashes. Every build input the zip trim
    must keep that is not among them: the PS3_TOOLS_KEEP tools, the PS3_TESTS_KEEP files, the SPU dispatcher, and
    CLANG_HEADERS in the one folder toolchain/llvm/lib/clang/<version>/include."""
    have = {n.replace("\\", "/").strip("/") for n in names}
    want = sorted({"deps/ps3recomp/tools/" + n for n in PS3_TOOLS_KEEP} | set(PS3_TESTS_KEEP) | {SPU_DISPATCH})
    missing = [w for w in want if w not in have]
    incs = sorted({"/".join(p[:6]) for p in (n.split("/") for n in have)
                   if len(p) >= 7 and p[:4] == ["toolchain", "llvm", "lib", "clang"] and p[5] == "include"})
    if len(incs) > 1:
        missing.append(f"{CLANG_INCLUDE} (one folder expected, found {len(incs)}: {', '.join(incs)})")
    inc = incs[0] if len(incs) == 1 else CLANG_INCLUDE
    missing += [f"{inc}/{h}" for h in CLANG_HEADERS if f"{inc}/{h}" not in have]
    return missing


def read_tools(root):
    """{file name: text} of deps/ps3recomp/tools in a release folder: the source of every .py file, an empty
    text for the other files (tools_import_gaps needs only their names). {} when there is no such folder."""
    folder = os.path.join(root, "deps", "ps3recomp", "tools")
    files = {}
    if not os.path.isdir(folder):
        return files
    for f in sorted(os.listdir(folder)):
        path = os.path.join(folder, f)
        if not os.path.isfile(path):
            continue
        if f.endswith(".py"):
            with open(path, encoding="utf-8", errors="replace") as fh:
                files[f] = fh.read()
        else:
            files[f] = ""
    return files


def trim_layout_checks(root):
    """The three layout checks of the zip trim on an unpacked release folder."""
    names = stage_names(root) if os.path.isdir(root) else []
    gone = missing_build_inputs(names)
    check("layout: build inputs", not gone, f"missing {few(gone)}" if gone else
          f"{len(PS3_TOOLS_KEEP)} tools, {len(PS3_TESTS_KEEP)} tests/ files, SPU dispatcher, "
          f"{len(CLANG_HEADERS)} clang headers")
    left = trim_leftovers(names)
    check("layout: nothing the trim removes", not left,
          f"still there: {few(f'{n} ({r})' for n, r in left)}" if left else f"{len(names)} files checked")
    try:
        gaps = tools_import_gaps(read_tools(root), check=PS3_TOOLS_KEEP)
        detail = f"not shipped: {few(f'{f}: {m}' for f, m in gaps)}" if gaps else ""
    except (SyntaxError, ValueError) as e:
        gaps, detail = [e], f"a kept tool does not parse: {e}"
    check("layout: build tools import only what ships", not gaps, detail)


def pe_imports(path):
    """Lower-case names of the DLLs a PE file imports (normal and delay-load)."""
    with open(path, "rb") as f:
        data = f.read()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("not a PE file")
    nsec, = struct.unpack_from("<H", data, pe + 6)
    optsz, = struct.unpack_from("<H", data, pe + 20)
    opt = pe + 24
    magic, = struct.unpack_from("<H", data, opt)
    ddir = opt + (112 if magic == 0x20B else 96)
    secs = opt + optsz

    def off(rva):
        for i in range(nsec):
            vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", data, secs + 40 * i + 8)
            if vaddr <= rva < vaddr + max(vsize, rawsize):
                return rva - vaddr + rawptr
        raise ValueError(f"RVA {rva:#x} in no section")

    def cstr(rva):
        o = off(rva)
        return data[o:data.index(b"\0", o)].decode("ascii", "replace").lower()

    names = []
    imp_rva, _ = struct.unpack_from("<II", data, ddir + 8 * 1)
    if imp_rva:
        o = off(imp_rva)
        while True:
            name_rva = struct.unpack_from("<5I", data, o)[3]
            if not name_rva:
                break
            names.append(cstr(name_rva))
            o += 20
    dly_rva, _ = struct.unpack_from("<II", data, ddir + 8 * 13)
    if dly_rva:
        o = off(dly_rva)
        while True:
            name_rva = struct.unpack_from("<8I", data, o)[1]
            if not name_rva:
                break
            names.append(cstr(name_rva))
            o += 32
    return names


def windows_dll(name):
    sysdir = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    if name.startswith(REDIST):
        return False
    return name.startswith(("api-ms-win-", "ext-ms-win-")) or os.path.exists(os.path.join(sysdir, name))


def run(cmd, timeout=120, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        return -1, f"timed out after {timeout} s\n{e.stdout or ''}{e.stderr or ''}"


def _log_tail(root, n=15):
    """The end of the unpacked folder's launcher.log (why a launcher closed)."""
    try:
        with open(os.path.join(root, "launcher.log"), encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-n:]).rstrip()
    except OSError:
        return "(no launcher.log)"


def launcher_processes(folder):
    """PIDs of pythonw.exe processes started from this folder's python/."""
    exe = os.path.join(folder, "python", "pythonw.exe").replace("'", "''")
    # Reading our own process images needs no WMI/CIM permissions. Restricted
    # desktops can deny Win32_Process even while the launcher is running.
    ps = ("Get-Process -Name pythonw -ErrorAction SilentlyContinue | "
          f"Where-Object {{ $_.Path -eq '{exe}' }} | ForEach-Object {{ $_.Id }}")
    rc, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=60)
    return [int(x) for x in out.split() if x.strip().isdigit()]


def close_launchers(folder, pids, timeout=10):
    """Close only this smoke run's launcher PIDs, without WMI tree access."""
    def remaining():
        return sorted(set(pids).intersection(launcher_processes(folder)))
    for pid in remaining():
        run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
             f"$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
             "if ($p) { [void]$p.CloseMainWindow() }"], timeout=30)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        left = remaining()
        if not left:
            return []
        time.sleep(.2)
    for pid in remaining():
        run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
             f"Stop-Process -Id {pid} -Force -ErrorAction SilentlyContinue"], timeout=30)
    return remaining()


def tab_images_ready(shots):
    """Require every real notebook tab, including Replays, to have rendered."""
    try:
        with open(os.path.join(shots, "tabs.json"), encoding="utf-8") as f:
            tabs = json.load(f)["tabs"]
        required = {"build", "play", "settings", "online", "replays"}
        if not isinstance(tabs, list) or not all(isinstance(t, str) and t.isidentifier() for t in tabs):
            return False, "invalid tab manifest"
        if len(tabs) != len(set(tabs)) or not required.issubset(tabs):
            return False, "tab manifest omits a required launcher tab"
        missing = []
        for tab in tabs:
            with open(os.path.join(shots, f"launcher_{tab}.png"), "rb") as f:
                if f.read(8) != b"\x89PNG\r\n\x1a\n":
                    missing.append(tab)
        if missing:
            return False, "invalid tab images: " + ", ".join(missing)
        return True, f"all {len(tabs)} tabs rendered"
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return False, f"tab images or manifest missing: {exc}"


def check_recomplauncher(root, version):
    """Verify the Windows entry points, version and separation of shipped files from player data."""
    try:
        with open(os.path.join(root, "recomplauncher.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        prepare = manifest["prepare"]
        check("RecompLauncher: release", manifest["format"] == 1 and manifest["repo"] == "TheWishin/T5DROnline"
              and manifest["name"] == f"T5DR Online {version}", manifest["name"])
        check("RecompLauncher: Easy Setup", prepare["program"] == ["python/python.exe"]
              and {"{install}/tools/recomp_prepare.py", "--game={input:game}", "--rap={input:rap}",
                   "--out={install}/native"}.issubset(prepare["args"]))
        # Play must own the launcher's process and exit code. The desktop starter exits immediately.
        start = manifest["start"]
        check("RecompLauncher: Play", start["program"] == ["python/pythonw.exe"]
              and start["args"] == ["-B", "-X", "utf8", "{install}/launcher/t5dr_launcher.pyw"]
              and start["opens"] == "launcher")
        paths = manifest["saves"] + prepare["done"] + [p["path"] for cfg in manifest["config"] for p in cfg["file"]]
        shipped = [p for p in paths if os.path.exists(p.format(install=root, data=os.path.join(root, "recompdata")))]
        check("RecompLauncher: no player files in zip", not shipped, ", ".join(shipped))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        check("RecompLauncher: manifest", False, str(exc))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("zip")
    ap.add_argument("--version", required=True)
    ap.add_argument("--work", help="folder to unpack into (emptied first; default: next to the zip)")
    ap.add_argument("--no-gui", action="store_true", help="skip the launcher and starter checks")
    ap.add_argument("--keys", help="local keys file to seed the private smoke folder; avoids the first package preview downloading keys")
    ap.add_argument("--gui-checks", choices=("all", "starter", "launcher"), default="all",
                    help="which GUI checks run (default all; --no-gui: none)")
    ap.add_argument("--starter-seconds", type=int, default=15)
    a = ap.parse_args()
    version = a.version[1:] if a.version[:1] in ("v", "V") else a.version
    name = f"T5DR-Online-{version}"
    work = os.path.abspath(a.work or os.path.join(os.path.dirname(os.path.abspath(a.zip)), "smoke"))
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)

    with zipfile.ZipFile(a.zip) as zf:
        tops = {n.split("/", 1)[0] for n in zf.namelist()}
        check("layout: one top folder", tops == {name}, f"{sorted(tops)}")
        zf.extractall(work)
    root = os.path.join(work, name)
    missing = [p for p in REQUIRED if not os.path.exists(os.path.join(root, *p.split("/")))]
    check("layout: required files", not missing, f"missing {missing}" if missing else f"{len(REQUIRED)} present")
    trim_layout_checks(root)

    info = {}
    try:
        with open(os.path.join(root, "release.json")) as f:
            info = json.load(f)
    except (OSError, ValueError) as e:
        check("stamp: release.json", False, str(e))
    check("stamp: release.json version", info.get("version") == version, f"{info.get('version')!r}")
    try:
        with open(os.path.join(root, "README.txt"), encoding="utf-8") as f:
            first = f.readline().strip()
    except OSError:
        first = ""
    check("stamp: README.txt", first.endswith(f"release {version}"), first)
    check_recomplauncher(root, version)

    env = windows_only_env()
    py, pyw = os.path.join(root, "python", "python.exe"), os.path.join(root, "python", "pythonw.exe")
    rc, out = run([py, "-B", "-c", PY_SELFTEST], env=env, cwd=root)
    if check("python: imports with a bare PATH", rc == 0, out.strip()[-300:] if rc else ""):
        pinfo = json.loads(out.strip().splitlines()[-1])
        pdir = os.path.normcase(os.path.join(root, "python"))
        outside = [p for p in pinfo["path"] if p and not os.path.normcase(os.path.abspath(p)).startswith(pdir)]
        check("python: isolated sys.path", not outside, f"{outside}" if outside else
              f"CPython {pinfo['version']}, Tcl/Tk {pinfo['tcl']}")

    rc, out = run([py, "-B", os.path.join(root, "tools", "prereqs.py"), "--json"], env=env, cwd=root)
    try:
        items = json.loads(out[out.index("["):])
        bad = [f"{i['name']}: {i['detail']}" for i in items if not i["ok"]]
        ids = {i["id"] for i in items}
        check("prereqs: all found inside the folder", rc == 0 and not bad and {"runtime", "llvm"} <= ids,
              "; ".join(bad) if bad else ", ".join(f"{i['id']}={i['detail']}" for i in items if i["id"] in
                                                   ("runtime", "llvm", "ps3recomp")))
    except (ValueError, KeyError) as e:
        check("prereqs: all found inside the folder", False, f"{e}\n{out[-500:]}")

    rc, out = run([os.path.join(root, "toolchain", "llvm", "bin", "clang-cl.exe"), "--version"], env=env)
    want = info.get("llvm") or "?"
    check("toolchain: clang-cl version", rc == 0 and f"clang version {want}" in out,
          out.splitlines()[0] if out else f"exit {rc}")

    for rel in ("runtime/t5dr.exe", "runtime/sse2/t5dr.exe", "T5DR Online.exe"):
        try:
            dlls = pe_imports(os.path.join(root, *rel.split("/")))
            bad = [d for d in dlls if not windows_dll(d)]
            check(f"imports: {rel}", dlls and not bad, f"not part of Windows: {bad}" if bad else ", ".join(dlls))
        except (OSError, ValueError, struct.error) as e:
            check(f"imports: {rel}", False, str(e))

    # A code-signed release (docs/RELEASING.md "Code signing"): Windows must accept every signature.
    signed = info.get("signed") or []
    for rel in signed:
        status, subject = code_signing.authenticode_status(os.path.join(root, *rel.split("/")))
        check(f"signature: {rel}", status == "Valid", f"{status}, {subject}")
    if not signed:
        print("[--] signature: this zip is not code-signed (no signing service set up)", flush=True)

    # The host build globs src/ (netplay, direct fight, rollback); a zip staged without it still
    # builds, just a runtime with no online play. The strings are the env variables the lobby sets.
    try:
        with open(os.path.join(root, "runtime", "t5dr.exe"), "rb") as f:
            blob = f.read()
        want = (b"T5_NET_MODE", b"T5_FIGHT", b"T5_FIGHT_FILE", b"T5_NET_RESULT_FILE")
        miss = [w.decode() for w in want if w not in blob]
        check("runtime: netplay and direct fight compiled in", not miss,
              f"missing in runtime/t5dr.exe: {miss} (is src/ staged?)" if miss else ", ".join(w.decode() for w in want))
    except OSError as e:
        check("runtime: netplay and direct fight compiled in", False, str(e))

    if not a.no_gui:
        # The launchers started here neither ask GitHub for an update (an offer window, a network that may be
        # down) nor read this PC's online login (%APPDATA%\T5DROnline): what they check is the start itself.
        env = dict(env, T5DR_NO_UPDATE_CHECK="1", T5_ONLINE_DIR=os.path.join(work, "online"))
    if not a.no_gui and a.gui_checks in ("all", "launcher"):
        shots = os.path.join(work, "shots")
        t0 = time.time()
        rc, out = run([pyw, "-B", os.path.join(root, "launcher", "t5dr_launcher.pyw"), "--screenshots", shots],
                      env=env, cwd=root, timeout=180)
        pngs = sorted(f for f in os.listdir(shots) if f.endswith(".png")) if os.path.isdir(shots) else []
        tabs_ok, tabs_detail = tab_images_ready(shots)
        check("launcher: renders offscreen and exits", rc == 0 and tabs_ok,
              f"exit {rc} after {time.time() - t0:.0f} s, {len(pngs)} tab image(s) in {shots}"
              + f"; {tabs_detail}"
              + (f"\n{out.strip()[-500:]}" if rc else ""))

    if not a.no_gui and a.gui_checks in ("all", "starter"):
        # A package chosen, as every player has one: a retail .pkg header (no content) with the supported
        # content ID. The launcher's Build tab reads it right away (its header, then a peek inside with
        # ps3recomp's pkg_extract.py, which in the zip has no keys).
        fake_pkg = os.path.join(work, "stand-in", "UP0700-NPUB30009_00-UPDATE0000010000.pkg")
        os.makedirs(os.path.dirname(fake_pkg), exist_ok=True)
        hdr = bytearray(0xC0)
        hdr[0:4] = b"\x7fPKG"
        struct.pack_into(">HH", hdr, 4, 0x8000, 1)               # finalized (retail), PS3
        hdr[0x30:0x30 + 36] = b"UP0700-NPUB30009_00-UPDATE0000010000"
        with open(fake_pkg, "wb") as f:
            f.write(bytes(hdr))
        with open(os.path.join(root, "launcher.json"), "w", encoding="utf-8") as f:
            json.dump({"pkg": fake_pkg, "rap": ""}, f)
        if a.keys:
            keydir = os.path.join(root, "native", "keys")
            os.makedirs(keydir, exist_ok=True)
            shutil.copyfile(a.keys, os.path.join(keydir, "ps3.keys"))
        before = set(launcher_processes(root))
        p = subprocess.Popen([os.path.join(root, "T5DR Online.exe")], cwd=root, env=env)
        try:
            rc = p.wait(30)
        except subprocess.TimeoutExpired:
            p.kill()
            rc = "hung"
        time.sleep(a.starter_seconds)
        pids = [x for x in launcher_processes(root) if x not in before]
        check("starter: launcher running (a package chosen)", rc == 0 and pids,
              f"starter exit {rc}, launcher pid(s) {pids} alive after {a.starter_seconds} s"
              + ("" if pids else chr(10) + _log_tail(root)))
        left = close_launchers(root, pids)
        check("starter: launcher closed", not left, f"still running: {left}" if left else "")

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed" + (f"; FAILED: {failed}" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
