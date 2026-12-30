"""tools/runtime_pe.py: what the two runtime programs of a release (runtime/t5dr.exe, runtime/sse2/t5dr.exe) must
look like as Windows programs -- header checksum, build time, ASLR / no-execute, Control Flow Guard as decided, sections,
debug directory, version information, manifest, imports, strings (docs/RELEASING.md "The runtime programs").

Three parts:
  * the rules, on made-up facts: every point that is lost is named (and nothing else is);
  * the readers, on a small program image made here (resources, version information, load configuration);
  * finished files, when it is given some: T5DR_RUNTIME_PE_DIR=<folder with t5dr.exe and sse2/t5dr.exe>
    (T5DR_RUNTIME_PE_VERSION and T5DR_RUNTIME_PE_EPOCH: what they were built with). Skipped otherwise (a checkout
    has no built runtime); tools/package_release.py runs the same rules on the files it builds and packs.
"""
import copy
import importlib.util
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rp = load_tool("runtime_pe")
NOW = 1798600000            # a moment after EPOCH, for the build-time rule
EPOCH = 1798590821
MANIFEST = """<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<trustInfo><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/>
</requestedPrivileges></security></trustInfo>
<supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
<dpiAwareness>PerMonitorV2, PerMonitor</dpiAwareness><longPathAware>true</longPathAware>
<activeCodePage>UTF-8</activeCodePage></assembly>"""


def good(baseline=False):
    """Facts of a runtime that meets every rule (the keys problems() reads)."""
    sec = [{"name": n, "vsize": 0x1000, "flags": fl} for n, fl in
           ((".text", ["code", "X", "R"]), (".rdata", ["idata", "R"]), (".data", ["idata", "R", "W"]),
            (".pdata", ["idata", "R"]), (".fptable", ["idata", "R", "W"]), (".tls", ["idata", "R", "W"]),
            ("_RDATA", ["idata", "R"]), (".rsrc", ["idata", "R"]), (".reloc", ["idata", "R"]))]
    desc = "T5DR Online game runtime" + (" (SSE2 build for processors without SSE4.1)" if baseline else "")
    return {
        "file": "t5dr.exe", "size": 4_500_000, "checksum": "0x4527a3", "checksum_valid": True,
        "timestamp": EPOCH, "timestamp_utc": "2026-12-30 00:33:41",
        "dll_characteristics": ["HIGH_ENTROPY_VA", "DYNAMIC_BASE", "NX_COMPAT", "TERMINAL_SERVER_AWARE"],
        "relocs_stripped": False, "has_relocations": True,
        "load_config": {"size": 0x140, "guard_flags": 0, "cf_functions": 0},
        "overlay": 0, "signed": False, "subsystem": "windows console", "entry_section": ".text",
        "sections": sec, "debug_directory": [],
        "version_strings": {"CompanyName": "T5DR Online", "ProductName": "T5DR Online", "FileDescription": desc,
                            "FileVersion": "1.2.8", "ProductVersion": "1.2.8", "OriginalFilename": "t5dr.exe",
                            "InternalName": "t5dr", "LegalCopyright": "MIT License - T5DR Online contributors"},
        "version_fixed": ((1, 2, 8, 0), (1, 2, 8, 0)), "manifest": MANIFEST,
        "imports": {"kernel32.dll": ["CreateFileW", "VirtualAlloc", "VirtualProtect", "CreateThread"],
                    "user32.dll": ["CreateWindowExW"], "advapi32.dll": ["RegGetValueW"]},
        "delay_imports": ["mfplat.dll", "mfreadwrite.dll"], "import_count": 6, "unwanted_strings": [],
    }


def with_guard(f):
    """The same runtime built with -DT5DR_GUARD_CF=ON."""
    f["dll_characteristics"].append("GUARD_CF")
    f["load_config"].update(guard_flags=0x10500, cf_functions=4391)
    return f


def check(f, baseline=False, version="1.2.8", epoch=EPOCH, guard_cf=False):
    return rp.problems(f, baseline, version, epoch, now=NOW, guard_cf=guard_cf)


class Rules(unittest.TestCase):
    def test_a_good_runtime_has_no_problem(self):
        self.assertEqual(check(good()), [])
        self.assertEqual(check(good(True), baseline=True), [])
        self.assertEqual(rp.pair_problems(good(), good(True)), [])
        # without the release's facts (a folder that is only checked): the same files pass
        self.assertEqual(rp.problems(good(), now=NOW), [])

    def lost(self, change, needle, baseline=False, **kw):
        f = good(baseline)
        change(f)
        bad = check(f, baseline, **kw)
        self.assertTrue(any(needle in p for p in bad), f"{needle!r} not named in {bad}")
        return bad

    def test_header(self):
        self.lost(lambda f: f.update(checksum_valid=False, checksum="0x0"), "checksum")
        self.lost(lambda f: f.update(timestamp=EPOCH + 60), "build time")                 # the moment of the link
        self.lost(lambda f: f.update(timestamp=0xD3B07384), "no date", epoch=None)        # a hash (/Brepro)
        self.lost(lambda f: f.update(timestamp=0), "no date", epoch=None)
        self.lost(lambda f: f.update(timestamp=NOW + 3 * 86400), "no date", epoch=None)   # the future
        for flag in ("DYNAMIC_BASE", "HIGH_ENTROPY_VA", "NX_COMPAT"):
            self.lost(lambda f, flag=flag: f["dll_characteristics"].remove(flag), flag)
        self.lost(lambda f: f.update(relocs_stripped=True), "relocations")
        self.lost(lambda f: f.update(has_relocations=False), "relocations")
        self.lost(lambda f: f.update(dll_characteristics=[]), "ASLR")

    def test_control_flow_guard_is_what_the_build_was_asked_for(self):
        self.lost(with_guard, "the build was to be without it")                           # the release: off
        self.lost(lambda f: None, "the build was to have it", guard_cf=True)
        self.assertEqual(check(with_guard(good()), guard_cf=True), [])
        self.assertEqual(check(with_guard(good()), guard_cf=None), [])
        self.assertEqual(check(good(), guard_cf=None), [])
        # the flag alone is no guard
        for kw in ({"guard_cf": True}, {"guard_cf": None}):
            self.lost(lambda f: with_guard(f).update(load_config={}), "guard function table", **kw)
            self.lost(lambda f: with_guard(f)["load_config"].update(cf_functions=0), "guard function table", **kw)
        self.lost(lambda f: f.update(overlay=4096), "overlay")
        self.lost(lambda f: f.update(subsystem="windows GUI"), "console program")
        self.lost(lambda f: f.update(entry_section=".data"), "entry point")

    def test_a_signed_file_keeps_its_certificate(self):
        f = good()
        f.update(signed=True, overlay=0)        # pe_features counts the certificate table out of the overlay
        self.assertEqual(check(f), [])

    def test_sections(self):
        self.lost(lambda f: f["sections"].append({"name": "UPX0", "vsize": 1, "flags": ["R"]}), "'UPX0'")
        self.lost(lambda f: f["sections"].append({"name": "", "vsize": 1, "flags": ["R"]}), "section ''")
        self.lost(lambda f: f["sections"][0]["flags"].append("W"), "writable and executable")
        self.lost(lambda f: f["sections"][4].update(vsize=0), "is empty")
        f = good()
        f["sections"].append({"name": ".ltfsmap", "vsize": 0x400, "flags": ["R"]})   # the build machines' C runtime
        self.assertEqual(check(f), [])

    def test_debug_directory(self):
        self.lost(lambda f: f["debug_directory"].append({"type": "CODEVIEW", "size": 80,
                                                         "pdb": r"D:\a\T5DROnline\build\t5dr.pdb"}), "folder of the build PC")
        f = good()
        f["debug_directory"] += [{"type": "CODEVIEW", "size": 40, "pdb": "t5dr.pdb"}, {"type": "POGO", "size": 9}]
        self.assertEqual(check(f), [])          # a file name alone tells nothing

    def test_version_information(self):
        for key in rp.VERSION_KEYS:
            self.lost(lambda f, key=key: f["version_strings"].pop(key), key)
            self.lost(lambda f, key=key: f["version_strings"].update({key: " "}), key)
        self.lost(lambda f: f["version_strings"].update(OriginalFilename="t5dr_sse2.exe"), "OriginalFilename")
        self.lost(lambda f: f["version_strings"].update(ProductName="t5dr"), "ProductName")
        self.lost(lambda f: f["version_strings"].update(ProductVersion="1.2.7"), "differ")
        self.lost(lambda f: f.update(version_fixed=None), "fixed version numbers")
        self.lost(lambda f: f.update(version_fixed=((1, 2, 6, 0), (1, 2, 6, 0))), "do not match")
        # the release it is built for
        self.assertTrue(any("the release is 1.2.9" in p for p in check(good(), version="1.2.9")))
        # which of the two it is
        self.lost(lambda f: f["version_strings"].update(FileDescription="T5DR Online game runtime"),
                  "does not say that this is the SSE2 build", baseline=True)
        self.lost(lambda f: f["version_strings"].update(FileDescription="T5DR Online game runtime (SSE2)"),
                  "calls the normal runtime an SSE2 build")

    def test_manifest(self):
        self.lost(lambda f: f.update(manifest=""), "no manifest")
        for what, text in (("asInvoker", 'level="asInvoker"'), ("Windows 10/11", "8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a"),
                           ("DPI", "PerMonitorV2"), ("UTF-8", ">UTF-8</activeCodePage>"),
                           ("long paths", ">true</longPathAware>")):
            self.lost(lambda f, text=text: f.update(manifest=f["manifest"].replace(text, "x")), what)
        self.lost(lambda f: f.update(manifest=f["manifest"].replace("asInvoker", "requireAdministrator")),
                  "more than the rights")

    def test_imports(self):
        for dll, fn, why in (("kernel32.dll", "CreateProcessW", "starts a program"),
                             ("kernel32.dll", "CreatePipe", "starts a program"),
                             ("shell32.dll", "ShellExecuteW", "starts a program"),
                             ("kernel32.dll", "WriteProcessMemory", "another process"),
                             ("kernel32.dll", "OpenProcess", "another process"),
                             ("urlmon.dll", "URLDownloadToFileW", "downloads"),
                             ("advapi32.dll", "RegSetValueExW", "registry")):
            self.lost(lambda f, dll=dll, fn=fn: f["imports"].setdefault(dll, []).append(fn), f"{fn} ({dll})")
            self.lost(lambda f, dll=dll, fn=fn: f["imports"].setdefault(dll, []).append(fn), why)
        self.lost(lambda f: f["imports"].update({"wininet.dll": ["InternetReadFile"]}), "wininet.dll")
        self.lost(lambda f: f["delay_imports"].append("winhttp.dll"), "delay-loads winhttp.dll")

    def test_strings(self):
        self.lost(lambda f: f["unwanted_strings"].append(["a folder of a build PC", r"C:\Users\x\t5dr\a.cpp"]),
                  "a folder of a build PC")

    def test_unwanted_string_patterns(self):
        hit = lambda s: [what for what, pat in rp.UNWANTED_STRINGS if pat.search(s)]   # noqa: E731
        self.assertTrue(hit(r"C:\Users\someone\src\a.cpp"))
        self.assertTrue(hit("D:/recomp/tools/rpcs3/dev_flash"))
        self.assertTrue(hit(r"D:\a\T5DROnline\T5DROnline\src\x.cpp"))
        self.assertTrue(hit("ffmpeg -loglevel error -y -f image2pipe"))
        self.assertTrue(hit("COMSPEC") and hit("cmd.exe"))
        self.assertTrue(hit(r"E:\build\t5dr_host_x1\generic_recomp\ppu_recomp.h"))
        for ordinary in ("/dev_hdd0/game/%s/USRDIR", "%s://%s:%u%s", "[record] %s", "T5_NET_BIND", "dev_flash",
                         r"minkernel\crts\ucrt\inc\corecrt_internal_strtox.h", "x:%d y:%d", "RGB:A8"):
            self.assertEqual(hit(ordinary), [], ordinary)

    def test_pair(self):
        a, b = good(), good(True)
        b["imports"]["kernel32.dll"].append("GetVersionExW")
        self.assertTrue(any("import different functions" in p and "only in the SSE2" in p for p in rp.pair_problems(a, b)))
        a, b = good(), good(True)
        b["timestamp"] += 175
        self.assertTrue(any("different build times" in p for p in rp.pair_problems(a, b)))
        a, b = good(), good(True)
        b["version_strings"]["FileVersion"] = "1.2.7"
        self.assertTrue(any("FileVersion differs" in p for p in rp.pair_problems(a, b)))
        a, b = good(), good(True)
        b["sections"].pop(4)
        self.assertTrue(any("different sections" in p for p in rp.pair_problems(a, b)))
        a, b = good(), good(True)
        with_guard(b)
        self.assertTrue(any("different header flags" in p for p in rp.pair_problems(a, b)))

    def test_no_rule_reads_a_fact_the_reader_does_not_give(self):
        """good() has the keys of facts(); a rule that reads another one would only work in this test."""
        image = small_image()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t5dr.exe")
            with open(p, "wb") as f:
                f.write(image)
            real = rp.facts(p)
        self.assertEqual(set(good()) - set(real), set())
        self.assertEqual(set(good()["sections"][0]) - set(real["sections"][0]), set())


# --- a small program image, made here ---------------------------------------------------------------------------------

def u16(s):
    return s.encode("utf-16-le")


def ver_node(key, value=b"", vtype=1, vlen=None, children=b""):
    head = u16(key) + b"\0\0"
    head += b"\0" * (-(6 + len(head)) % 4)              # the value starts on a 32-bit boundary, the children too
    body = value + b"\0" * (-len(value) % 4) + children
    if vlen is None:
        vlen = len(value) // 2 if vtype == 1 else len(value)
    return struct.pack("<HHH", 6 + len(head) + len(body), vlen, vtype) + head + body


def version_blob(strings, numbers=(1, 2, 8, 0)):
    ms, ls = numbers[0] << 16 | numbers[1], numbers[2] << 16 | numbers[3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, ms, ls, ms, ls, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    table = b""
    for k, v in strings.items():
        n = ver_node(k, u16(v) + b"\0\0")
        table += n + b"\0" * (-len(n) % 4)
    sfi = ver_node("StringFileInfo", children=ver_node("040904b0", children=table))
    var = ver_node("VarFileInfo", children=ver_node("Translation", struct.pack("<HH", 0x409, 1200), vtype=0))
    return ver_node("VS_VERSION_INFO", fixed, vtype=0, children=sfi + b"\0" * (-len(sfi) % 4) + var)


def rsrc_section(items, rva):
    """A resource section with one entry per (type id, bytes): type -> name 1 -> language 0x409."""
    n = len(items)
    dirs = 16 + 8 * n + n * (16 + 8) * 2                 # root, then per type a name and a language directory
    entries = dirs
    data = entries + 16 * n
    out = bytearray(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, n))
    blobs, pos = b"", data
    tail = b""
    for i, (rtype, blob) in enumerate(sorted(items)):
        name_dir = 16 + 8 * n + i * 48
        out += struct.pack("<II", rtype, 0x80000000 | name_dir)
        tail += struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1) + struct.pack("<II", 1, 0x80000000 | (name_dir + 24))
        tail += struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1) + struct.pack("<II", 0x409, entries + 16 * i)
        blobs += blob + b"\0" * (-len(blob) % 4)
    out += tail
    for rtype, blob in sorted(items):
        out += struct.pack("<IIII", rva + pos, len(blob), 0, 0)
        pos += len(blob) + (-len(blob) % 4)
    return bytes(out) + blobs


def small_image(guard=False, strings=None, text=b"", description="T5DR Online game runtime"):
    """A PE32+ image with .text, .rdata (load configuration), .rsrc (manifest + version) and .reloc: enough for
    tools/pe_features.py and tools/runtime_pe.py to read, not a program that runs."""
    strings = strings or {"CompanyName": "T5DR Online", "ProductName": "T5DR Online", "FileDescription": description,
                          "FileVersion": "1.2.8", "ProductVersion": "1.2.8", "OriginalFilename": "t5dr.exe",
                          "InternalName": "t5dr", "LegalCopyright": "MIT License - T5DR Online contributors"}
    lc = bytearray(0x140)
    struct.pack_into("<I", lc, 0, 0x140)
    if guard:
        struct.pack_into("<Q", lc, 0x88, 7)
        struct.pack_into("<I", lc, 0x90, 0x10500)
    bodies = [(b".text", (b"\xC3" + text).ljust(0x200, b"\xCC"), 0x60000020),
              (b".rdata", bytes(lc).ljust(0x200, b"\0"), 0x40000040),
              (b".rsrc", None, 0x40000040), (b".reloc", b"\0" * 0x200, 0x42000040)]
    rva, raw, secs = 0x1000, 0x400, []
    for name, body, chars in bodies:
        if body is None:
            body = rsrc_section([(24, MANIFEST.encode()), (16, version_blob(strings))], rva)
            body += b"\0" * (-len(body) % 0x200)
        secs.append((name, rva, raw, body, chars))
        rva += (len(body) + 0xFFF) & ~0xFFF
        raw += len(body)
    dos = b"MZ" + b"\0" * 58 + struct.pack("<I", 0x80) + b"\0" * 0x40
    coff = struct.pack("<HHIIIHH", 0x8664, len(secs), EPOCH, 0, 0, 240, 0x22)
    opt = bytearray(240)
    struct.pack_into("<H", opt, 0, 0x20B)
    opt[2], opt[3] = 14, 0
    struct.pack_into("<I", opt, 16, 0x1000)                                  # entry point: in .text
    struct.pack_into("<HH", opt, 40, 6, 0)
    struct.pack_into("<HH", opt, 48, 6, 0)
    struct.pack_into("<HH", opt, 68, 3, 0x0020 | 0x0040 | 0x0100 | (0x4000 if guard else 0))
    struct.pack_into("<I", opt, 108, 16)
    by = {s[0]: s for s in secs}
    for index, (name, size) in ((2, (b".rsrc", None)), (5, (b".reloc", 12)), (10, (b".rdata", 0x140))):
        struct.pack_into("<II", opt, 112 + 8 * index, by[name][1], size or len(by[name][3]))
    table = b"".join(struct.pack("<8sIIIIIIHHI", n, len(b), r, len(b), p, 0, 0, 0, 0, c) for n, r, p, b, c in secs)
    image = bytearray((dos + b"PE\0\0" + coff + bytes(opt) + table).ljust(0x400, b"\0") + b"".join(s[3] for s in secs))
    pe_features = load_tool("pe_features")
    off = 0x80 + 24 + 64
    struct.pack_into("<I", image, off, pe_features.pe_checksum(bytes(image), off))
    return bytes(image)


class Readers(unittest.TestCase):
    def facts(self, image):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t5dr.exe")
            with open(p, "wb") as f:
                f.write(image)
            return rp.facts(p)

    def test_the_small_image_meets_every_rule(self):
        f = self.facts(small_image())
        self.assertEqual(rp.problems(f, False, "1.2.8", EPOCH, now=NOW), [])
        self.assertEqual(f["version_fixed"][0], (1, 2, 8, 0))
        self.assertEqual(f["version_strings"]["OriginalFilename"], "t5dr.exe")
        self.assertIn("asInvoker", f["manifest"])
        self.assertEqual(f["resource_types"], [16, 24])
        g = self.facts(small_image(guard=True))
        self.assertIn("GUARD_CF", g["dll_characteristics"])
        self.assertEqual(g["load_config"]["cf_functions"], 7)
        self.assertEqual(rp.problems(g, False, "1.2.8", EPOCH, now=NOW, guard_cf=True), [])

    def test_what_the_readers_see(self):
        bad = rp.problems(self.facts(small_image(guard=True)), False, "1.2.8", EPOCH, now=NOW, guard_cf=False)
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("Control Flow Guard is on", bad[0])
        image = bytearray(small_image())
        image[0x80 + 24 + 64] ^= 1                                           # one bit of the checksum
        self.assertTrue(any("checksum" in p for p in rp.problems(self.facts(bytes(image)), now=NOW)))
        image = small_image() + b"appended"
        self.assertTrue(any("overlay" in p for p in rp.problems(self.facts(image), now=NOW)))
        image = small_image(text=b"\0D:/recomp/tools/rpcs3/dev_flash\0")
        self.assertTrue(any("build PC" in p for p in rp.problems(self.facts(image), now=NOW)))
        image = small_image(text=b"\0" + "C:\\Users\\builder\\t5dr\\x.cpp".encode("utf-16-le") + b"\0\0")
        self.assertTrue(any("build PC" in p for p in rp.problems(self.facts(image), now=NOW)))
        sse2 = self.facts(small_image(description="T5DR Online game runtime (SSE2 build for processors without SSE4.1)"))
        self.assertEqual(rp.problems(sse2, True, "1.2.8", EPOCH, now=NOW), [])
        self.assertTrue(rp.problems(sse2, False, "1.2.8", EPOCH, now=NOW))

    def test_version_strings_counted_in_bytes(self):
        """Some resource compilers write a string's length in bytes, not characters: the text ends at its NUL."""
        blob = ver_node("VS_VERSION_INFO", b"\0" * 52, vtype=0, children=ver_node(
            "StringFileInfo", children=ver_node("040904b0", children=ver_node(
                "ProductName", u16("T5DR Online") + b"\0\0", vlen=24))))
        self.assertEqual(rp.version_info(blob)[0], {"ProductName": "T5DR Online"})

    def test_not_a_program(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t5dr.exe")
            with open(p, "wb") as f:
                f.write(b"not a program")
            bad, _ = rp.check_files(p)
        self.assertEqual(len(bad), 1)
        self.assertIn("not a PE file", bad[0])


class BuildSetup(unittest.TestCase):
    """The build asks for what the rules check (a rule that the build cannot meet would stop every release)."""

    def read(self, *rel):
        with open(os.path.join(ROOT, *rel), encoding="utf-8") as f:
            return f.read()

    def test_cmake(self):
        cm = self.read("CMakeLists.txt")
        self.assertIn("target_link_options(t5dr PRIVATE /RELEASE)", cm)
        self.assertIn('"/TIMESTAMP:${T5DR_BUILD_EPOCH}"', cm)
        # Control Flow Guard: an option that works (patch 0135 keeps the unwinding halt jump under it), off by default
        self.assertIn("target_link_options(t5dr PRIVATE /guard:cf)", cm)
        self.assertIn("target_compile_options(ps3recomp_runtime PRIVATE /guard:cf)", cm)
        self.assertIn("target_compile_options(t5dr PRIVATE /guard:cf)", cm)
        self.assertTrue(cm.split("option(T5DR_GUARD_CF", 1)[1].split("\n", 1)[0].rstrip().endswith(" OFF)"))
        self.assertIn("gpmp(GetCurrentProcess(), 7, &flags, sizeof flags)",
                      self.read("patches", "ps3recomp", "0135-release-hygiene.patch"))
        self.assertIn('set(T5DR_FILE_DESCRIPTION "T5DR Online game runtime (SSE2 build for processors without SSE4.1)")', cm)
        self.assertIn('VALUE "FileDescription", "@T5DR_FILE_DESCRIPTION@"', self.read("src", "platform", "t5dr.rc.in"))
        self.assertNotIn("/Brepro", cm)          # a hash in the place of the build time is no date
        self.assertNotIn("/DEBUG", cm.upper().replace("CMAKE_BUILD_TYPE", ""))

    def test_recording_pipe_is_left_out(self):
        patch = self.read("patches", "ps3recomp", "0135-release-hygiene.patch")
        self.assertIn("+#ifdef PS3_RECORD_PIPE", patch)
        self.assertIn('-        if (!fw || !*fw) fw = "D:/recomp/tools/rpcs3/dev_flash";', patch)
        self.assertNotIn("PS3_RECORD_PIPE", self.read("CMakeLists.txt"))    # no build of ours switches it on

    def test_release_tool(self):
        src = self.read("tools", "package_release.py")
        self.assertIn('args.append(f"-DT5DR_BUILD_EPOCH={int(epoch)}")', src)
        self.assertIn("bad = runtime_pe.problems(facts, baseline, version, epoch, guard_cf=RUNTIME_GUARD_CF)", src)
        self.assertIn("""args.append(f"-DT5DR_GUARD_CF={'ON' if RUNTIME_GUARD_CF else 'OFF'}")""", src)
        self.assertIn("bad = runtime_pe.pair_problems(*facts)", src)
        self.assertIn("bad = runtime_header_problems(stage)", src.split("def check_stage(", 1)[1].split("\ndef ", 1)[0])


class ReleaseTool(unittest.TestCase):
    def setUp(self):
        self.package = load_tool("package_release")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.stage = self.tmp.name
        os.makedirs(os.path.join(self.stage, "runtime", "sse2"))
        self.log = mock.patch.object(self.package, "log").start()
        self.addCleanup(mock.patch.stopall)

    def put(self, rel, image):
        with open(os.path.join(self.stage, *rel.split("/")), "wb") as f:
            f.write(image)

    def test_packed_files_are_checked(self):
        sse2 = "T5DR Online game runtime (SSE2 build for processors without SSE4.1)"
        self.put("runtime/t5dr.exe", small_image())
        self.put("runtime/sse2/t5dr.exe", small_image(description=sse2))
        self.assertEqual(self.package.runtime_header_problems(self.stage), [])
        self.assertFalse(self.package.RUNTIME_GUARD_CF)
        self.put("runtime/sse2/t5dr.exe", small_image(guard=True, description=sse2))
        bad = self.package.runtime_header_problems(self.stage)
        self.assertTrue(any("sse2" in p and "Control Flow Guard is on" in p for p in bad), bad)
        self.assertTrue(any("different header flags" in p for p in bad), bad)
        self.put("runtime/sse2/t5dr.exe", small_image())                     # the normal runtime in the SSE2 place
        self.assertTrue(any("does not say that this is the SSE2 build" in p
                            for p in self.package.runtime_header_problems(self.stage)))

    def test_no_runtime_no_check(self):
        os.rmdir(os.path.join(self.stage, "runtime", "sse2"))
        os.rmdir(os.path.join(self.stage, "runtime"))
        self.assertEqual(self.package.runtime_header_problems(self.stage), [])          # the macOS source package

    def test_kept_files_from_before_the_rules_are_named_not_checked(self):
        image = small_image(guard=True)
        self.put("runtime/t5dr.exe", image)
        kept = copy.deepcopy(self.package.KEPT_RUNTIME)
        kept["files"]["runtime/t5dr.exe"] = __import__("hashlib").sha256(image).hexdigest()
        with mock.patch.object(self.package, "KEPT_RUNTIME", dict(kept, header_rules=False)):
            self.assertEqual(self.package.runtime_header_problems(self.stage), [])
            self.assertIn("not checked", self.log.call_args[0][0])
        with mock.patch.object(self.package, "KEPT_RUNTIME", dict(kept, header_rules=True)):
            self.assertTrue(self.package.runtime_header_problems(self.stage))
        # both states are right: 1.2.6 without the rules, and what docs/RELEASING.md "Keeping the runtime" sets after 1.2.8
        self.assertEqual(self.package.KEPT_RUNTIME["header_rules"],
                         tuple(map(int, self.package.KEPT_RUNTIME["version"].split("."))) >= (1, 2, 8),
                         "set header_rules when KEPT_RUNTIME names a release from 1.2.8 on -- and only then")

    def test_build_time(self):
        with mock.patch.dict(os.environ, {"SOURCE_DATE_EPOCH": "1700000000"}):
            self.assertEqual(self.package.link_epoch(), 1700000000)
        env = {k: v for k, v in os.environ.items() if k != "SOURCE_DATE_EPOCH"}
        with mock.patch.dict(os.environ, env, clear=True):
            done = mock.Mock(stdout="1798590821\n")
            with mock.patch.object(self.package, "git", return_value=done) as git:
                self.assertEqual(self.package.link_epoch(), 1798590821)
                self.assertEqual(git.call_args[0][:3], ("log", "-1", "--format=%ct"))
            with mock.patch.object(self.package, "git", side_effect=OSError("no git")):
                self.assertIsNone(self.package.link_epoch())


def built_files():
    """(normal, sse2 or None) of finished runtimes to check, or None."""
    d = os.environ.get("T5DR_RUNTIME_PE_DIR")
    if d and os.path.exists(os.path.join(d, "t5dr.exe")):
        sse2 = os.path.join(d, "sse2", "t5dr.exe")
        return os.path.join(d, "t5dr.exe"), sse2 if os.path.exists(sse2) else None
    return None


@unittest.skipUnless(built_files(), "no built runtime here (T5DR_RUNTIME_PE_DIR=<folder with t5dr.exe and sse2/t5dr.exe>)")
class BuiltFiles(unittest.TestCase):
    def test_the_finished_runtimes(self):
        normal, sse2 = built_files()
        self.assertTrue(sse2, "T5DR_RUNTIME_PE_DIR has no sse2/t5dr.exe")
        epoch = os.environ.get("T5DR_RUNTIME_PE_EPOCH")
        bad, _ = rp.check_files(normal, sse2, os.environ.get("T5DR_RUNTIME_PE_VERSION"),
                                int(epoch) if epoch else None, guard_cf=load_tool("package_release").RUNTIME_GUARD_CF)
        self.assertEqual(bad, [], "\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
