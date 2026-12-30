#!/usr/bin/env python3
"""What the two game runtimes of a release must look like as Windows programs, checked on the finished files.

    python tools/runtime_pe.py runtime/t5dr.exe [runtime/sse2/t5dr.exe] [--version 1.2.8] [--epoch SECONDS]
                               [--json FILE]

A release ships the runtime twice: runtime/t5dr.exe and runtime/sse2/t5dr.exe (for processors without SSE4.1,
docs/SSE2_BASELINE.md). Both are unsigned programs that players download, and virus scanners judge them by their
headers before anything else. This tool reads the files (standard library only, on any OS; it runs nothing and
uploads nothing) and names every point that is not as CMakeLists.txt builds it:

  header     a correct checksum (/RELEASE); a build time that is a real date (the time of the commit,
             T5DR_BUILD_EPOCH), not the moment of the link and not a hash; ASLR with 64-bit addresses and
             relocations, no-execute; Control Flow Guard as the release decided (off: RELEASING.md says why), and
             with its function table when on; no bytes after the last section
  sections   only the names the linker and Microsoft's static C runtime make, none writable and executable
  debug      no debug directory entry that carries a folder of the build PC
  resources  version information (company, product, description, version, original file name; the SSE2 file says
             that it is the SSE2 build), a manifest (asInvoker, Windows 10/11, DPI, UTF-8, long paths)
  imports    nothing the runtime does not need: no function that starts a program, writes into another process,
             downloads a file or changes the registry; the two runtimes import the same functions
  strings    no path of a build PC, nothing of the recording pipe that ps3recomp patch 0135 leaves out

tools/package_release.py runs problems() and pair_problems() on the files it packs; tests/test_runtime_pe.py checks
that every rule fails when its point is lost, and checks built files when it is given some (T5DR_RUNTIME_PE_DIR).
docs/RELEASING.md "The runtime programs" says why each point is there.
"""
import argparse
import json
import os
import re
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pe_features  # noqa: E402

RT_ICON, RT_GROUP_ICON, RT_VERSION, RT_MANIFEST = 3, 14, 16, 24
GUARD_CF_INSTRUMENTED, GUARD_CF_FUNCTION_TABLE_PRESENT = 0x100, 0x400

# Section names: the linker's own, and what Microsoft's static C runtime brings (.fptable and _RDATA since Visual
# Studio 2022 17.x, .ltfsmap with the build machines' newer one: runtime/t5dr.exe of 1.2.6 has all three).
LINKER_SECTIONS = frozenset({".text", ".rdata", ".data", ".pdata", ".rsrc", ".reloc", ".tls", ".didat"})
CRT_SECTIONS = frozenset({".fptable", "_RDATA", ".ltfsmap"})

# Windows functions the runtime has no use for. Each is one a scanner's model weighs; any of them in the import
# table means that something new was linked in (1.2.6 imported CreateProcessW and CreatePipe: the C library's
# _popen, for a developer's ffmpeg recording that no release uses -- ps3recomp patch 0135).
UNNEEDED_IMPORTS = {
    "starts a program": {"CreateProcessA", "CreateProcessW", "CreateProcessAsUserA", "CreateProcessAsUserW",
                         "WinExec", "ShellExecuteA", "ShellExecuteW", "ShellExecuteExA", "ShellExecuteExW",
                         "CreatePipe"},
    "reaches into another process": {"OpenProcess", "WriteProcessMemory", "ReadProcessMemory", "VirtualAllocEx",
                                     "VirtualProtectEx", "CreateRemoteThread", "CreateRemoteThreadEx",
                                     "QueueUserAPC", "SetWindowsHookExA", "SetWindowsHookExW"},
    "downloads": {"URLDownloadToFileA", "URLDownloadToFileW", "InternetOpenA", "InternetOpenW", "InternetOpenUrlA",
                  "InternetOpenUrlW", "WinHttpOpen", "HttpSendRequestA", "HttpSendRequestW"},
    "changes the registry or privileges": {"RegSetValueExA", "RegSetValueExW", "RegSetKeyValueA", "RegSetKeyValueW",
                                           "RegCreateKeyExA", "RegCreateKeyExW", "RegDeleteKeyA", "RegDeleteKeyW",
                                           "AdjustTokenPrivileges", "OpenProcessToken"},
}
UNNEEDED_DLLS = {"urlmon.dll", "wininet.dll", "winhttp.dll"}

# Text that must not be in the file: (what, pattern over the file's ASCII and UTF-16 strings)
UNWANTED_STRINGS = [
    ("a folder of a build PC", re.compile(r"(?:^|[^A-Za-z%])[A-Za-z]:[\\/][A-Za-z0-9_ .-]+[\\/]")),
    ("the ffmpeg recording pipe (ps3recomp patch 0135)", re.compile(r"\bffmpeg\b|^COMSPEC$|^cmd\.exe$", re.I)),
    ("another emulator's folder", re.compile(r"rpcs3", re.I)),
]
MANIFEST_NEEDS = {
    "the execution level asInvoker (it never asks for administrator rights)": r'requestedExecutionLevel\s+level="asInvoker"',
    "Windows 10/11 as supported system": r"8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a",
    "per-monitor DPI awareness": r"PerMonitorV2",
    "the UTF-8 code page": r">UTF-8</activeCodePage>",
    "long paths": r">true</longPathAware>",
}
VERSION_KEYS = ("CompanyName", "ProductName", "FileDescription", "FileVersion", "ProductVersion", "OriginalFilename",
                "InternalName", "LegalCopyright")
EARLIEST_BUILD = 1767225600        # 2026-01-01: older (or 0, or a hash) is no build time of this project


def _sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec, optsz = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    out = []
    for i in range(nsec):
        vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", data, pe + 24 + optsz + 40 * i + 8)
        out.append((vaddr, max(vsize, rawsize), rawptr))
    return pe, out


def _off(secs, rva):
    for vaddr, size, rawptr in secs:
        if vaddr <= rva < vaddr + size:
            return rva - vaddr + rawptr
    return None


def _data_dir(data, pe, index):
    opt = pe + 24
    plus = struct.unpack_from("<H", data, opt)[0] == 0x20B
    return struct.unpack_from("<II", data, opt + (112 if plus else 96) + 8 * index)


def resources(data):
    """{(type, name, language): bytes} of a PE file's resource tree (numeric ids; a named entry gets its string)."""
    pe, secs = _sections(data)
    rva, size = _data_dir(data, pe, 2)
    base = _off(secs, rva) if rva else None
    out = {}
    if base is None:
        return out

    def ident(v):
        if v & 0x80000000:
            p = base + (v & 0x7FFFFFFF)
            n = struct.unpack_from("<H", data, p)[0]
            return data[p + 2:p + 2 + 2 * n].decode("utf-16-le", "replace")
        return v

    def walk(pos, path):
        named, ids = struct.unpack_from("<HH", data, pos + 12)
        for i in range(named + ids):
            name, where = struct.unpack_from("<II", data, pos + 16 + 8 * i)
            if where & 0x80000000:
                if len(path) < 3:                       # type / name / language: nothing deeper in a PE file
                    walk(base + (where & 0x7FFFFFFF), path + (ident(name),))
            else:
                d_rva, d_size = struct.unpack_from("<II", data, base + where)
                o = _off(secs, d_rva)
                if o is not None:
                    out[path + (ident(name),)] = data[o:o + d_size]

    walk(base, ())
    return out


def version_info(blob):
    """({string name: value}, (file version 4-tuple, product version 4-tuple) or None) of an RT_VERSION resource."""
    strings, fixed = {}, None

    def node(pos, end, depth):
        nonlocal fixed
        while pos + 6 <= end:
            length, vlen, vtype = struct.unpack_from("<HHH", blob, pos)
            if length < 6:
                return
            k = pos + 6
            while k + 1 < pos + length and blob[k:k + 2] != b"\0\0":
                k += 2
            key = blob[pos + 6:k].decode("utf-16-le", "replace")
            val = (k + 2 + 3) & ~3
            if key == "VS_VERSION_INFO" and vlen >= 52 and struct.unpack_from("<I", blob, val)[0] == 0xFEEF04BD:
                fms, fls, pms, pls = struct.unpack_from("<IIII", blob, val + 8)
                fixed = ((fms >> 16, fms & 0xFFFF, fls >> 16, fls & 0xFFFF), (pms >> 16, pms & 0xFFFF, pls >> 16, pls & 0xFFFF))
            if depth == 3 and vtype == 1:               # a String: UTF-16 text up to its NUL (some resource
                e = val                                 # compilers count vlen in bytes, others in characters)
                while e + 1 < pos + length and blob[e:e + 2] != b"\0\0":
                    e += 2
                strings[key] = blob[val:e].decode("utf-16-le", "replace")
            else:
                child = (val + (vlen if vtype == 0 else 2 * vlen) + 3) & ~3
                node(child, pos + length, depth + 1)
            pos = (pos + length + 3) & ~3

    node(0, len(blob), 0)
    return strings, fixed


def load_config(data):
    """{'guard_flags', 'cf_functions'} from the load configuration directory (x64), {} when there is none."""
    pe, secs = _sections(data)
    rva, _ = _data_dir(data, pe, 10)
    o = _off(secs, rva) if rva else None
    if o is None:
        return {}
    size = struct.unpack_from("<I", data, o)[0]
    out = {"size": size}
    if size >= 0x94:
        out["cf_functions"] = struct.unpack_from("<Q", data, o + 0x88)[0]
        out["guard_flags"] = struct.unpack_from("<I", data, o + 0x90)[0]
    return out


def file_strings(data, least=5):
    out = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{%d,}" % least, data)]
    out += [m.group().decode("utf-16-le") for m in re.finditer(rb"(?:[\x20-\x7e]\x00){%d,}" % least, data)]
    return out


def facts(path):
    """Everything the rules look at: tools/pe_features.py's facts plus the resources, the load configuration, the
    header flags and the unwanted strings found."""
    f = pe_features.parse(path)
    if "error" in f:
        return f
    with open(path, "rb") as fh:
        data = fh.read()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    f["relocs_stripped"] = bool(struct.unpack_from("<H", data, pe + 22)[0] & 0x0001)
    f["has_relocations"] = bool(_data_dir(data, pe, 5)[0])
    res = resources(data)
    man = [v for (t, _, _), v in res.items() if t == RT_MANIFEST]
    f["manifest"] = man[0].decode("utf-8", "replace") if man else ""
    ver = [v for (t, _, _), v in res.items() if t == RT_VERSION]
    f["version_strings"], f["version_fixed"] = version_info(ver[0]) if ver else ({}, None)
    f["resource_types"] = sorted({t if isinstance(t, int) else str(t) for (t, _, _) in res}, key=str)
    f["load_config"] = load_config(data)
    found = []
    for s in file_strings(data):
        for what, pat in UNWANTED_STRINGS:
            if pat.search(s):
                found.append([what, s[:120]])
    f["unwanted_strings"] = found
    return f


def problems(f, baseline=False, version=None, epoch=None, now=None, name=None, guard_cf=None):
    """[sentence, ...]: every point of the list above that `f` (facts() of one runtime) does not meet.

    baseline  the file is runtime/sse2/t5dr.exe
    version   the release's version, when known: the version information must carry it
    epoch     the build time the release tool asked for (T5DR_BUILD_EPOCH), when known"""
    name = name or ("runtime\\sse2\\t5dr.exe" if baseline else "runtime\\t5dr.exe")
    if "error" in f:
        return [f"{name}: {f['error']}"]
    bad = []
    now = time.time() if now is None else now

    def no(text):
        bad.append(f"{name}: {text}")

    # header
    if not f["checksum_valid"]:
        no(f"the header checksum is {f['checksum']}, not the file's (link with /RELEASE)")
    stamp = f["timestamp"]
    if epoch is not None and stamp != int(epoch):
        no(f"the header's build time is {stamp}, not the {int(epoch)} the build was given (T5DR_BUILD_EPOCH)")
    elif not EARLIEST_BUILD <= stamp <= now + 86400:
        no(f"the header's build time ({f['timestamp_utc']} UTC) is no date this program can have been built on")
    chars = f["dll_characteristics"]
    for flag, what in (("DYNAMIC_BASE", "ASLR"), ("HIGH_ENTROPY_VA", "64-bit ASLR"), ("NX_COMPAT", "no-execute data")):
        if flag not in chars:
            no(f"{what} is off ({flag} missing in the header)")
    # guard_cf: what the build was asked for (CMake T5DR_GUARD_CF); None = either, as long as it is whole
    if guard_cf is True and "GUARD_CF" not in chars:
        no("Control Flow Guard is off (GUARD_CF missing in the header), the build was to have it")
    if guard_cf is False and "GUARD_CF" in chars:
        no("Control Flow Guard is on (GUARD_CF in the header), the build was to be without it: it costs the "
           "skinning threads time (docs/RELEASING.md \"The runtime programs\")")
    if f["relocs_stripped"] or not f["has_relocations"]:
        no("it has no relocations, so Windows cannot load it at another address (ASLR in name only)")
    lc = f["load_config"]
    flags = lc.get("guard_flags", 0)
    if "GUARD_CF" in chars and not (flags & GUARD_CF_INSTRUMENTED and flags & GUARD_CF_FUNCTION_TABLE_PRESENT
                                    and lc.get("cf_functions", 0) > 0):
        no("the header says Control Flow Guard, but the load configuration has no guard function table "
           "(compiled without /guard:cf?)")
    if f["overlay"]:
        no(f"{f['overlay']:,} bytes after the last section (an overlay)")
    if f["subsystem"] != "windows console":
        no(f"subsystem {f['subsystem']}: the runtime is a console program (its log is its standard output)")
    if f["entry_section"] != ".text":
        no(f"the entry point is in {f['entry_section']}, not in .text")
    # sections
    for s in f["sections"]:
        if s["name"] not in LINKER_SECTIONS and s["name"] not in CRT_SECTIONS:
            no(f"section {s['name']!r}: not one the linker or Microsoft's C runtime makes")
        if "W" in s["flags"] and "X" in s["flags"]:
            no(f"section {s['name']!r} is writable and executable")
        if not s["vsize"]:
            no(f"section {s['name']!r} is empty")
    # debug directory
    for d in f["debug_directory"]:
        pdb = d.get("pdb", "")
        if "\\" in pdb or "/" in pdb or ":" in pdb:
            no(f"the debug directory names a folder of the build PC ({pdb})")
    # resources
    vs = f["version_strings"]
    for key in VERSION_KEYS:
        if not vs.get(key, "").strip():
            no(f"version information: {key} is missing")
    if vs.get("OriginalFilename") not in (None, "", "t5dr.exe"):
        no(f"version information: OriginalFilename is {vs['OriginalFilename']!r}, the file is t5dr.exe")
    if vs.get("ProductName") not in (None, "", "T5DR Online"):
        no(f"version information: ProductName is {vs['ProductName']!r} (the signing service's artifact rule wants "
           "'T5DR Online')")
    desc = vs.get("FileDescription", "")
    if desc and baseline != ("SSE2" in desc):
        no(f"version information: FileDescription {desc!r} "
           + ("does not say that this is the SSE2 build" if baseline else "calls the normal runtime an SSE2 build"))
    if vs.get("FileVersion") and vs.get("ProductVersion") and vs["FileVersion"] != vs["ProductVersion"]:
        no(f"version information: FileVersion {vs['FileVersion']!r} and ProductVersion {vs['ProductVersion']!r} differ")
    if version is not None and vs.get("FileVersion") not in (None, "", version):
        no(f"version information: FileVersion is {vs['FileVersion']!r}, the release is {version}")
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", vs.get("FileVersion", ""))
    if f["version_fixed"] is None:
        no("version information: no fixed version numbers (VS_FIXEDFILEINFO)")
    elif m and f["version_fixed"][0][:3] != tuple(int(x) for x in m.groups()):
        no(f"version information: the numbers {'.'.join(map(str, f['version_fixed'][0]))} do not match the text "
           f"{vs['FileVersion']!r}")
    if not f["manifest"]:
        no("it has no manifest")
    else:
        for what, pat in MANIFEST_NEEDS.items():
            if not re.search(pat, f["manifest"]):
                no(f"the manifest lacks {what}")
        if re.search(r'requestedExecutionLevel\s+level="(?!asInvoker)', f["manifest"]):
            no("the manifest asks for more than the rights of the user who starts it")
    # imports
    for dll, funcs in f["imports"].items():
        if dll in UNNEEDED_DLLS:
            no(f"it imports {dll}, which the runtime does not need")
        for why, names in UNNEEDED_IMPORTS.items():
            for fn in sorted(set(funcs) & names):
                no(f"it imports {fn} ({dll}): the runtime needs nothing that {why}")
    for dll in f["delay_imports"]:
        if dll in UNNEEDED_DLLS:
            no(f"it delay-loads {dll}, which the runtime does not need")
    # strings
    for what, s in f["unwanted_strings"][:8]:
        no(f"the file contains {what}: {s!r}")
    return bad


def import_set(f):
    return {(dll, fn) for dll, funcs in f.get("imports", {}).items() for fn in funcs} | \
           {(dll, "(delay-loaded)") for dll in f.get("delay_imports", [])}


def pair_problems(normal, sse2):
    """What must be the same in the two runtimes of one release."""
    if "error" in normal or "error" in sse2:
        return []
    bad = []
    a, b = import_set(normal), import_set(sse2)
    if a != b:
        only = [f"{d}!{n} only in the {'normal' if (d, n) in a else 'SSE2'} runtime" for d, n in sorted(a ^ b)]
        bad.append("the two runtimes import different functions: " + "; ".join(only[:12])
                   + (f" (+{len(only) - 12})" if len(only) > 12 else ""))
    if normal["timestamp"] != sse2["timestamp"]:
        bad.append(f"the two runtimes carry different build times ({normal['timestamp_utc']} and "
                   f"{sse2['timestamp_utc']} UTC): both are built from one commit")
    for key in ("FileVersion", "ProductName", "CompanyName", "OriginalFilename"):
        if normal["version_strings"].get(key) != sse2["version_strings"].get(key):
            bad.append(f"version information: {key} differs between the two runtimes")
    if [s["name"] for s in normal["sections"]] != [s["name"] for s in sse2["sections"]]:
        bad.append("the two runtimes have different sections: " + " ".join(s["name"] for s in normal["sections"])
                   + " / " + " ".join(s["name"] for s in sse2["sections"]))
    if normal["dll_characteristics"] != sse2["dll_characteristics"]:
        bad.append("the two runtimes have different header flags")
    return bad


def check_files(normal, sse2=None, version=None, epoch=None, guard_cf=None):
    """([problem, ...], {'normal': facts, 'sse2': facts}) for a release's runtime files (sse2 may be None)."""
    out, fs = [], {"normal": facts(normal)}
    out += problems(fs["normal"], False, version, epoch, guard_cf=guard_cf)
    if sse2:
        fs["sse2"] = facts(sse2)
        out += problems(fs["sse2"], True, version, epoch, guard_cf=guard_cf)
        out += pair_problems(fs["normal"], fs["sse2"])
    return out, fs


def summary(f):
    if "error" in f:
        return f"{f['file']}: {f['error']}"
    lc = f["load_config"]
    return (f"{f['size']:,} bytes, built {f['timestamp_utc']} UTC, checksum {f['checksum']} "
            f"({'valid' if f['checksum_valid'] else 'WRONG'}), {', '.join(f['dll_characteristics'])}; "
            f"guard functions {lc.get('cf_functions', 0)}; sections {' '.join(s['name'] for s in f['sections'])}; "
            f"{f['import_count']} imports from {len(f['imports'])} DLLs; "
            f"description {f['version_strings'].get('FileDescription')!r}, version "
            f"{f['version_strings'].get('FileVersion')!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("normal", help="runtime/t5dr.exe")
    ap.add_argument("sse2", nargs="?", help="runtime/sse2/t5dr.exe")
    ap.add_argument("--version", help="the release's version: the version information must carry it")
    ap.add_argument("--epoch", type=int, help="the build time both files were given (T5DR_BUILD_EPOCH)")
    ap.add_argument("--guard-cf", choices=("on", "off"), help="what the build was asked for (CMake T5DR_GUARD_CF)")
    ap.add_argument("--json", help="write every fact here")
    a = ap.parse_args()
    bad, fs = check_files(a.normal, a.sse2, a.version, a.epoch,
                          guard_cf={"on": True, "off": False}.get(a.guard_cf))
    for which, f in fs.items():
        print(f"{which}: {summary(f)}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(fs, fh, indent=1)
    for p in bad:
        print("PROBLEM:", p)
    print("runtime programs OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
