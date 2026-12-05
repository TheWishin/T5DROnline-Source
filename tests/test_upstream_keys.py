"""tools/upstream_keys.py: the upstream key constants derived at run time, the matcher, and that nothing of it
ever shows a value.

Always on: a synthetic "upstream tree" whose tables are fake_bytes() made on the spot, in the three syntaxes
upstream uses, with decoys (an S-box, a zero IV, a counting table, a test vector, a table in a skipped file).
With a ps3recomp clone that holds the pin (PS3RECOMP_DIR or deps/ps3recomp; the patch series of that tree does
not matter): the real derivation and a real value planted in a temporary folder. Without a clone these skip,
except under CI (GITHUB_ACTIONS / CI set), where they fail.

Rules (keys-out design 7): no value is ever written into this file, an assertion message or the output. Only
assertTrue / assertFalse with fixed messages that name identifiers.
"""
import os
import re
import tempfile
import unittest

from helpers import ROOT, TOOLS, fake_bytes, load_tool

uk = load_tool("upstream_keys")

EDAT = "libs/filesystem/edat.c"
SDATA = "runtime/ppu/sdata_decrypt.h"
JOBMODS = "tools/extract_jobmods.py"
PKG = "tools/pkg_extract.py"
KLIC_ROWS = ("NP_PSX_KEY", "NP_KLIC_FREE", "NP_PSP_KEY_1", "NP_PSP_KEY_2")


def fake(name):
    return fake_bytes(f"upstream keys test {name}")


def c_list(v, wrap=0, mixed=True):
    items = [("0x%02X" if mixed and i % 3 else "0x%02x") % x for i, x in enumerate(v)]
    if not wrap:
        return ",".join(items)
    return ",\n      ".join(",".join(items[i:i + wrap]) for i in range(0, len(items), wrap))


def c_table(name, v, wrap=0):
    return f"static const uint8_t {name}[{len(v)}] = {{{c_list(v, wrap)}}};\n"


SBOX = bytes((i * 7 + 99) & 0xFF for i in range(256))          # 256 bytes: too long to be a key
ZERO_IV = bytes(16)
COUNTING = bytes(range(16))
TEST_VECTOR = fake("public test vector")
NID_DECOY = fake("nid suffix decoy")
LOWER_DECOY = fake("table without a key name")


def synthetic_tree():
    """[(path, bytes)] shaped like the pinned upstream files, every value fake."""
    edat = "".join([
        "#include \"edat.h\"\n\n",
        c_table("AES_SBOX", SBOX, wrap=16),
        "\n",
        c_table("SBOX_KEY_TABLE", SBOX, wrap=16),
        "\n/* The ERK and RIV of the outer layer come from the keys file; the rest is fixed. */\n",
        c_table("EDAT_KEY_0", fake("EDAT_KEY_0")),
        "\n",
        c_table("EDAT_KEY_1", fake("EDAT_KEY_1")),
        "\nstatic const struct { const char *label; uint8_t key[16]; } KLIC_CANDIDATES[] = {\n",
        "".join(f"    {{ \"{n}\", {{ {c_list(fake(n), wrap=8)} }} }},\n" for n in KLIC_ROWS),
        "};\n\n",
        c_table("NP_OMAC_KEY_2", fake("NP_OMAC_KEY_2")),
        "\n",
        c_table("SDAT_KEY", fake("SDAT_KEY")),
        "\n",
        c_table("EDAT_IV", ZERO_IV),
        "\n",
        c_table("KEY_ORDER", COUNTING),
        "\n",
        c_table("mystery_table", LOWER_DECOY),
        "\nint edat_selftest(void) {\n    /* FIPS-197 style vector */\n",
        "    " + c_table("k", TEST_VECTOR),
        "    return 0;\n}\n",
    ])
    sdata = "".join([
        "static uint8_t* sdata_decrypt(const uint8_t* in, size_t n, size_t* out) {\n",
        "    " + c_table("SDAT_KEY", fake("SDAT_KEY")),
        "    " + c_table("EDAT_KEY_0", fake("EDAT_KEY_0")),
        "    return 0;\n}\n",
    ])
    jobmods = "".join([
        "import sys\n\n",
        "SDAT_KEY = bytes([" + c_list(fake("SDAT_KEY"), wrap=8, mixed=False) + "])\n",
        "EDAT_KEY_0 = bytes([" + c_list(fake("EDAT_KEY_0"), wrap=8, mixed=False) + "])\n",
    ])
    pkg = "".join([
        "import os\n\n",
        "# PS3 package key\n",
        "PS3_GPKG_KEY = bytes.fromhex(\"" + fake("PS3_GPKG_KEY").hex() + "\")\n\n",
        "# PSP package key\n",
        "PSP_PKG_KEY = bytes.fromhex(\"" + fake("PSP_PKG_KEY").hex().upper() + "\")\n",
    ])
    nid_h = c_table("PS3_NID_SUFFIX_KEY", NID_DECOY)
    nid_py = "NID_SUFFIX_KEY = bytes.fromhex(\"" + NID_DECOY.hex() + "\")\n"
    return [(EDAT, edat.encode()), (SDATA, sdata.encode()), (JOBMODS, jobmods.encode()), (PKG, pkg.encode()),
            ("include/ps3emu/nid.h", nid_h.encode()), ("tools/nid_database.py", nid_py.encode()),
            ("README.md", b"# a readme that names EDAT_KEY_0 and SDAT_KEY without values\n")]


DECOYS = (SBOX[:16], ZERO_IV, COUNTING, TEST_VECTOR, NID_DECOY, LOWER_DECOY)


def leaked(text, consts):
    """True when text holds any spelling of any value (text is never shown)."""
    data = text.encode("utf-8", "backslashreplace")
    low = data.lower()
    for c in consts:
        for s in uk.spellings(c.value).values():
            if s in data or s.lower() in low:
                return True
    return False


def plant(folder, label, spelling):
    """Write one spelling into a file the way it would sit in a release: raw bytes inside a fake program,
    everything else inside a source file. Returns (name, data read back)."""
    if label.startswith("raw"):
        name, data = "planted.exe", b"MZ\x90\x00" + bytes(200) + spelling + bytes(64)
    else:
        name, data = "planted.c", b"/* planted for the test */\nconst x =\n" + spelling + b";\n"
    path = os.path.join(folder, label.replace(" ", "_") + "_" + name)
    with open(path, "wb") as f:
        f.write(data)
    with open(path, "rb") as f:
        return name, f.read()


def check_no_leaks(case, objects, consts, what):
    for o in objects:
        case.assertFalse(leaked(repr(o), consts), f"repr of a {what} holds a spelling of a value")
        case.assertFalse(leaked(str(o), consts), f"str of a {what} holds a spelling of a value")
        for a in getattr(o, "args", ()):
            case.assertFalse(leaked(str(a), consts), f"an argument of a {what} holds a spelling of a value")


class Synthetic(unittest.TestCase):
    def setUp(self):
        self.files = synthetic_tree()
        self.consts = uk.from_files(self.files)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_parse_finds_the_named_tables_of_the_file(self):
        got = uk.parse(EDAT, dict(self.files)[EDAT])
        want = [fake(n) for n in ("EDAT_KEY_0", "EDAT_KEY_1", *KLIC_ROWS, "NP_OMAC_KEY_2", "SDAT_KEY")]
        self.assertTrue(all(any(c.value == w for c in got) for w in want), "parse missed a named table of edat.c")
        self.assertTrue(all(any(w == c.value for w in want) for c in got), "parse took a table that is no key")
        self.assertFalse(any(c.value == d for c in got for d in DECOYS), "parse took a decoy")

    def test_derivation_gives_every_required_identifier_once(self):
        self.assertTrue(len(self.consts) == uk.FLOOR, "synthetic derivation count")
        names = {(c.path, c.name) for c in self.consts}
        want = {(p, n) for p, ns in uk.REQUIRED.items() for n in ns}
        self.assertTrue(names == want, "synthetic derivation names are not the required identifiers")
        self.assertTrue(all(c.value == fake(c.name) for c in self.consts), "a value sits under the wrong name")
        self.assertTrue(all(c.size == 16 for c in self.consts), "synthetic sizes")
        self.assertTrue(uk.Matcher(self.consts).count == uk.FLOOR, "Matcher.count")

    def test_decoys_and_skipped_files_are_not_patterns(self):
        self.assertFalse(any(c.value == d for c in self.consts for d in DECOYS), "a decoy became a pattern")
        self.assertFalse(any(c.path in uk.SKIP_PATHS for c in self.consts), "a skipped file gave a pattern")

    def test_every_spelling_of_every_value_is_found(self):
        m = uk.Matcher(self.consts)
        for c in self.consts:
            for label, s in uk.spellings(c.value).items():
                name, data = plant(self.tmp.name, label, s)
                found = m.find(name, data)
                self.assertTrue(len(found) == 1 and found[0].name == c.name,
                                f"spelling '{label}' of {c.name} not found")

    def test_halves_only_count_in_programs(self):
        m = uk.Matcher(self.consts)
        for c in self.consts:
            halves = {k: v for k, v in uk.spellings(c.value).items() if k.startswith("raw ") and k != "raw"}
            for label, s in halves.items():
                found = m.find("planted.txt", b"text " + s + b" text")
                self.assertFalse(found, f"'{label}' of {c.name} counted outside a program")

    def test_hex_text_in_binary_and_big_files_is_found(self):
        # a compiled .pyc keeps a bytes.fromhex argument as ASCII hex between NUL bytes; a text of
        # TEXT_LIMIT bytes or more is no "text" either
        m = uk.Matcher(self.consts)
        for c in self.consts:
            for label in ("hex lower", "hex upper"):
                s = uk.spellings(c.value)[label]
                for name in ("x.pyc", "x.bin", "x.dll"):
                    found = m.find(name, b"\x00\x01\x02" + s + b"\x00" + bytes(64))
                    self.assertTrue(len(found) == 1 and found[0].name == c.name and found[0].view == uk.VIEW_HEX,
                                    f"'{label}' of {c.name} between NUL bytes in {name} not found as hex text")
        c = self.consts[0]
        big = b"a" * uk.TEXT_LIMIT + b"\n" + uk.spellings(c.value)["hex lower"] + b"\n"
        self.assertFalse(uk.is_text(big), "the big file is not past TEXT_LIMIT")
        found = m.find("big.txt", big)
        self.assertTrue(len(found) == 1 and found[0].name == c.name, f"hex text of {c.name} in a big file not found")
        for d in DECOYS:
            self.assertFalse(m.find("x.pyc", b"\x00" + d.hex().encode() + b"\x00"), "a decoy's hex text was reported")

    def test_lower_case_names_are_key_names(self):
        v = fake("lower case table")
        text = ("static const uint8_t np_klic_lower_key[16] = {" + c_list(v) + "};\n").encode()
        self.assertTrue(any(c.value == v for c in uk.parse("libs/x.c", text)), "a lower-case key name was not seen")

    def test_rule_was_checked_at_the_pin(self):
        self.assertTrue(uk.pin() == uk.RULE_CHECKED_AT,
                        "tools/build_game.py's ps3recomp pin moved away from upstream_keys.RULE_CHECKED_AT: sweep "
                        "the new tree for key-shaped tables under any name (NAME may miss a new name class or "
                        "shape), adapt NAME / REQUIRED / FLOOR if needed, then set RULE_CHECKED_AT to the new pin")

    def test_decoys_and_clean_files_give_no_finding(self):
        m = uk.Matcher(self.consts)
        for d in DECOYS:
            for label, s in uk.spellings(d).items():
                name, data = plant(self.tmp.name, "decoy_" + label, s)
                self.assertFalse(m.find(name, data), f"decoy spelling '{label}' was reported")
        self.assertFalse(m.find("README.md", dict(self.files)["README.md"]), "identifiers alone were reported")
        self.assertFalse(m.find("empty.bin", b""), "an empty file was reported")

    def test_missing_identifier_raises_with_names_only(self):
        files = [(p, d) for p, d in self.files if p != PKG]
        with self.assertRaises(uk.UpstreamKeysError) as cm:
            uk.from_files(files)
        msg = str(cm.exception)
        self.assertTrue("PS3_GPKG_KEY" in msg and "PSP_PKG_KEY" in msg, "the error does not name the missing ones")
        check_no_leaks(self, [cm.exception], self.consts, "missing-identifier error")

    def test_floor_raises(self):
        with self.assertRaises(uk.UpstreamKeysError) as cm:
            uk.from_files(self.files, required={}, floor=uk.FLOOR + 1)
        self.assertTrue("floor" in str(cm.exception), "the floor error does not say floor")
        check_no_leaks(self, [cm.exception], self.consts, "floor error")
        few = [(p, d) for p, d in self.files if p not in (PKG, JOBMODS)]
        with self.assertRaises(uk.UpstreamKeysError):
            uk.from_files(few, required={})

    def test_no_object_shows_a_value(self):
        m = uk.Matcher(self.consts)
        findings = []
        for c in self.consts:
            findings += m.find("planted.c", uk.spellings(c.value)["c list"])
        self.assertTrue(len(findings) == len(self.consts), "planted findings")
        errors = []
        for bad in (lambda: m.find("thing", object()), lambda: uk.Matcher(["not a Const"]),
                    lambda: uk.derive(self.tmp.name), lambda: uk.read_pin(self.tmp.name),
                    lambda: uk.from_files([("x.c", object())])):
            try:
                bad()
            except uk.UpstreamKeysError as e:
                errors.append(e)
        self.assertTrue(len(errors) == 5, "every bad call raises UpstreamKeysError")
        self.assertTrue(errors[0].__suppress_context__ and errors[4].__suppress_context__,
                        "unexpected errors keep their context")
        check_no_leaks(self, self.consts, self.consts, "Const")
        check_no_leaks(self, findings, self.consts, "Finding")
        check_no_leaks(self, [m, [m], self.consts, findings], self.consts, "Matcher or list")
        check_no_leaks(self, errors, self.consts, "error")
        self.assertTrue(all("bytes" in repr(c) and c.name in repr(c) for c in self.consts), "Const repr shape")

    def test_no_source_without_a_clone(self):
        self.assertFalse(uk.holds_pin(self.tmp.name), "a plain folder holds the pin")
        self.assertFalse(uk.holds_pin(os.path.join(self.tmp.name, "missing")), "a missing folder holds the pin")
        self.assertTrue(uk.pick_source([None, "", self.tmp.name]) is None, "pick_source found a source")

    def test_sources_hold_no_value_shaped_text(self):
        for path in (os.path.join(TOOLS, "upstream_keys.py"), os.path.abspath(__file__)):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertFalse(re.search(r"[0-9A-Fa-f]{32,}", text), "a hex run of 32+ digits in a source")
            self.assertFalse(len(re.findall(r"0x[0-9A-Fa-f]{2}\b", text)) >= 16, "16+ 0xNN literals in a source")
            # the one allowed copy: RULE_CHECKED_AT's assignment (test_rule_was_checked_at_the_pin compares it)
            text = text.replace(f'RULE_CHECKED_AT = "{uk.RULE_CHECKED_AT}"', "")
            self.assertFalse(uk.pin() in text, "the pin is written out in a source")


def real_source():
    return uk.pick_source([os.environ.get("PS3RECOMP_DIR"), os.path.join(ROOT, "deps", "ps3recomp")])


class RealClone(unittest.TestCase):
    """Needs a clone that holds the pin. Its patch series does not matter (only the pin's objects are read)."""

    @classmethod
    def setUpClass(cls):
        cls.src = real_source()
        cls.files = cls.consts = None
        if cls.src:
            cls.files = uk.read_pin(cls.src)
            cls.consts = uk.from_files(cls.files)

    def setUp(self):
        if not self.src:
            if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"):
                self.fail("no ps3recomp clone that holds the pin (PS3RECOMP_DIR or deps/ps3recomp) under CI")
            self.skipTest("no ps3recomp clone that holds the pin (set PS3RECOMP_DIR)")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_real_derivation(self):
        consts = uk.derive(self.src)
        self.assertTrue(len(consts) == 10, "the pin gives 10 upstream key values")
        names = {(c.path, c.name) for c in consts}
        want = {(p, n) for p, ns in uk.REQUIRED.items() for n in ns}
        self.assertTrue(names == want, "the pin's values are not named by the 10 required identifiers")
        self.assertTrue(uk.Matcher(consts).count == 10, "Matcher.count on the pin")
        self.assertTrue(all(16 <= c.size <= 64 for c in consts), "real sizes")

    def test_pristine_files_are_found(self):
        m = uk.Matcher(self.consts)
        files = dict(self.files)
        found = {f.name for f in m.find(EDAT, files[EDAT])}
        self.assertTrue(found == set(uk.REQUIRED[EDAT]), "the pristine edat.c does not show its 8 constants")
        found = {f.name for f in m.find(PKG, files[PKG])}
        self.assertTrue(found == set(uk.REQUIRED[PKG]), "the pristine pkg_extract.py does not show its 2 constants")
        self.assertFalse(m.find("include/ps3emu/nid.h", files["include/ps3emu/nid.h"]), "nid.h gave a finding")

    def test_a_real_value_planted_is_found_in_every_spelling(self):
        m = uk.Matcher(self.consts)
        c = next(x for x in self.consts if x.name == "EDAT_KEY_0")
        for label, s in uk.spellings(c.value).items():
            name, data = plant(self.tmp.name, label, s)
            found = m.find(name, data)
            self.assertTrue(len(found) == 1 and found[0].name == "EDAT_KEY_0",
                            f"real spelling '{label}' of EDAT_KEY_0 not found")
            check_no_leaks(self, found, self.consts, "real Finding")
        with open(os.path.join(TOOLS, "upstream_keys.py"), "rb") as f:
            self.assertFalse(m.find("upstream_keys.py", f.read()), "the module itself holds a constant")

    def test_real_objects_and_errors_show_no_value(self):
        m = uk.Matcher(self.consts)
        check_no_leaks(self, self.consts, self.consts, "real Const")
        check_no_leaks(self, [m, self.consts], self.consts, "real Matcher or list")
        errors = []
        for bad in (lambda: uk.from_files([(p, d) for p, d in self.files if p != PKG]),
                    lambda: uk.from_files(self.files, floor=99),
                    lambda: m.find("thing", object()),
                    lambda: uk.derive(self.tmp.name)):
            try:
                bad()
            except uk.UpstreamKeysError as e:
                errors.append(e)
        self.assertTrue(len(errors) == 4, "every forced error raises UpstreamKeysError")
        check_no_leaks(self, errors, self.consts, "real error")


if __name__ == "__main__":
    unittest.main()
