"""The key constants of the pinned upstream ps3recomp, derived at run time, and a search for them.

ps3recomp carries Sony key constants in a few of its files (its EDAT / SDAT decryptor and its package
extractor). T5DR does not ship them: patch 0129 keeps the decryptor out of the runtime, the release stage
leaves those files out, and the release scan and the guard search for the constants. This module is the
one place that knows how to find them:

- derive(clone) reads the pinned commit of a local ps3recomp clone with `git archive` into memory (never
  the working tree, so no patch can change what it sees) and picks the values by name: an identifier or
  quoted row label of the key-name classes followed by a byte table or a quoted hex string. No value is
  stored anywhere; only the identifiers that must be found and a floor on the count are.
- Matcher(consts).find(name, data) searches one file in five views (raw bytes, 8-byte halves inside
  programs, 0xNN literals, \\xNN escapes, hex text).

Nothing here ever shows a value: Const, Finding, Matcher and UpstreamKeysError print identifiers,
paths, line numbers and counts only, and unexpected errors are re-raised without their context.

Standard library only. Used by tools/package_release.py, tools/check_no_game_data.py and the tests.
"""
import io
import os
import re
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))

# Never a pattern (coordinator decision CD2): the NID suffix the runtime and the build need to name imports.
SKIP_PATHS = ("include/ps3emu/nid.h", "tools/nid_database.py")

# The identifiers a derivation at the pin must find, per file. Names only: the values are read at run time.
REQUIRED = {
    "libs/filesystem/edat.c": ("EDAT_KEY_0", "EDAT_KEY_1", "NP_PSX_KEY", "NP_KLIC_FREE", "NP_PSP_KEY_1",
                               "NP_PSP_KEY_2", "NP_OMAC_KEY_2", "SDAT_KEY"),
    "tools/pkg_extract.py": ("PS3_GPKG_KEY", "PSP_PKG_KEY"),
}
# Fewer distinct values than this = the upstream layout changed: fail loudly instead of searching for nothing.
FLOOR = 10

# Case-insensitive: upstream also names constant tables in lower case. The classes stay as they are.
NAME = re.compile(rb"(?i)\b\w*(?:KEY|KLIC|OMAC|ERK|RIV|RAP_|NPDRM|IDPS|_IV)\w*\b")
# The ps3recomp commit this rule (NAME, REQUIRED, FLOOR) was checked against with a name-agnostic sweep of the
# whole tree. tests/test_upstream_keys.py fails when tools/build_game.py's pin moves away from it: sweep the new
# tree for key-shaped tables under any name first, then move this.
RULE_CHECKED_AT = "f17bcd3"
HEXSTR = re.compile(rb"[\"']([0-9A-Fa-f]{32,128})[\"']")
GROUP = re.compile(rb"[\{\[]([^{}\[\]]*)[\}\]]")
HEXLIT = re.compile(rb"0[xX]([0-9A-Fa-f]{2})\b")
ESCAPE = re.compile(rb"\\x([0-9A-Fa-f]{2})")
DECODE = re.compile(rb"\\(x[0-9A-Fa-f]{2}|[\\'\"tnr])")
BLANK = re.compile(rb"\n[ \t]*\r?\n")
WINDOW = 400
MIN_LITERALS = 16
TEXT_LIMIT = 8_000_000
PACK_DROP = b" \t\r\n:-,\"'+\\"
PE_SUFFIXES = (".exe", ".dll", ".lib", ".obj", ".pyd")
COFF_MACHINES = (b"\x64\x86", b"\x4c\x01", b"\x64\xaa")

VIEW_RAW = "raw bytes"
VIEW_HALF = "raw 8-byte half"
VIEW_LITS = "0xNN literals"
VIEW_ESC = "\\xNN escapes"
VIEW_HEX = "hex text"


class UpstreamKeysError(Exception):
    """A derivation or search problem. Its text names identifiers, paths and counts, never a value."""


class Const:
    """One upstream key constant. repr / str show where it is and its size, never the bytes."""
    __slots__ = ("path", "line", "name", "size", "value", "gap")

    def __init__(self, path, line, name, value, gap=0):
        self.path = path
        self.line = line
        self.name = name
        self.value = bytes(value)
        self.size = len(self.value)
        self.gap = gap          # characters between the identifier and its value (the closer, the better)

    @property
    def where(self):
        return f"{self.path}:{self.line}"

    def __repr__(self):
        return f"<Const {self.where} {self.name}, {self.size} bytes>"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("Const objects are not pickled")


class Finding:
    """One constant found in one file: identifier, upstream path:line and the view that saw it. No value."""
    __slots__ = ("name", "where", "view")

    def __init__(self, name, where, view):
        self.name = name
        self.where = where
        self.view = view

    def __repr__(self):
        return f"<Finding {self.name} ({self.where}) as {self.view}>"

    def __str__(self):
        return f"upstream key constant {self.name} ({self.where}), as {self.view}"


def pin():
    """The pinned ps3recomp commit (tools/build_game.py's PS3RECOMP_COMMIT, imported, never copied)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import build_game
    return build_game.PS3RECOMP_COMMIT


def _is_repo(d):
    return (os.path.exists(os.path.join(d, ".git"))
            or (os.path.isfile(os.path.join(d, "HEAD")) and os.path.isdir(os.path.join(d, "objects"))))


def holds_pin(d):
    """True when d is a git clone (its own, not a parent folder's repository) that has the pinned commit.
    That is the only condition on a source: its working tree and patch series do not matter."""
    try:
        if not d or not os.path.isdir(d) or not _is_repo(d):
            return False
        r = subprocess.run(["git", "-C", d, "cat-file", "-e", pin() + "^{commit}"], capture_output=True)
        return r.returncode == 0
    except (OSError, ValueError):
        return False


def pick_source(candidates):
    """The first candidate folder that holds the pin, as an absolute path, or None."""
    for c in candidates:
        if c and holds_pin(c):
            return os.path.abspath(c)
    return None


def is_text(data):
    return b"\0" not in data[:8192] and len(data) < TEXT_LIMIT


def is_key_like(v):
    """16-64 bytes, at least 8 distinct byte values, not a counting pattern. Leaves out S-boxes, round
    constants, zero IVs and counting tables."""
    if not 16 <= len(v) <= 64 or len(set(v)) < 8:
        return False
    return len({(b - a) & 0xFF for a, b in zip(v, v[1:])}) > 2


def _lits(data):
    return bytes.fromhex(b"".join(HEXLIT.findall(data)).decode("ascii"))


def parse(path, text):
    """Every name-anchored key-like value of one file, as Const objects (duplicates included). Pure.

    Rule: an identifier or quoted label of the key-name classes, then within WINDOW characters (cut at a
    blank line) the first brace / bracket group with at least 16 0xNN literals or a quoted hex string of
    32-128 digits, whichever comes first."""
    if isinstance(text, str):
        text = text.encode("utf-8", "surrogateescape")
    out = []
    for nm in NAME.finditer(text):
        win = text[nm.end():nm.end() + WINDOW]
        blank = BLANK.search(win)
        if blank:
            win = win[:blank.start()]
        best = None
        for g in GROUP.finditer(win):
            lits = HEXLIT.findall(g.group(1))
            if len(lits) >= MIN_LITERALS:
                best = (g.start(), bytes.fromhex(b"".join(lits).decode("ascii")))
                break
        hs = HEXSTR.search(win)
        if hs and (best is None or hs.start() < best[0]):
            best = (hs.start(), bytes.fromhex(hs.group(1).decode("ascii")))
        if best is None or not is_key_like(best[1]):
            continue
        line = text.count(b"\n", 0, nm.start()) + 1
        out.append(Const(path, line, nm.group(0).decode("ascii"), best[1], gap=best[0]))
    return out


def from_files(files, required=None, floor=FLOOR):
    """The distinct constants of [(path, bytes)]: skipped paths and binary files left out, one Const per
    value, named by a required identifier when one names it, else by the closest name. Raises
    UpstreamKeysError when a required identifier is missing or there are fewer than `floor` values."""
    required = REQUIRED if required is None else required
    try:
        hits = []
        for path, data in files:
            if path in SKIP_PATHS or not is_text(data):
                continue
            hits.extend(parse(path, data))
        groups = []                          # [[Const, ...]] with one value each (no dict keyed by a value)
        for c in hits:
            for g in groups:
                if g[0].value == c.value:
                    g.append(c)
                    break
            else:
                groups.append([c])

        def rank(c):
            return (0 if c.name in required.get(c.path, ()) else 1, c.gap, c.path, c.line)

        chosen = [min(g, key=rank) for g in groups]
        seen = {(c.path, c.name) for c in hits}
        missing = [f"{p} {n}" for p, names in required.items() for n in names if (p, n) not in seen]
    except UpstreamKeysError:
        raise
    except Exception as e:
        raise UpstreamKeysError(f"upstream key derivation failed unexpectedly ({type(e).__name__})") from None
    if missing:
        raise UpstreamKeysError(f"upstream key derivation: {len(missing)} required identifier(s) not found: "
                                + ", ".join(missing) + " -- the upstream layout changed, look again")
    if len(chosen) < floor:
        raise UpstreamKeysError(f"upstream key derivation found {len(chosen)} distinct value(s), fewer than "
                                f"the floor of {floor} -- the upstream layout changed, look again")
    return sorted(chosen, key=lambda c: (c.path, c.line))


def read_pin(clone):
    """[(path, bytes)] of every file of the pinned commit, read with `git archive` into memory."""
    if not holds_pin(clone):
        raise UpstreamKeysError(f"{clone} is not a ps3recomp clone that holds the pinned commit {pin()}")
    try:
        r = subprocess.run(["git", "-C", clone, "archive", "--format=tar", pin()], capture_output=True)
    except OSError as e:
        raise UpstreamKeysError(f"git archive could not run in {clone} ({type(e).__name__})") from None
    if r.returncode != 0:
        raise UpstreamKeysError(f"git archive of the pinned commit failed in {clone} (exit {r.returncode})")
    try:
        files = []
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
            for m in tf:
                if m.isfile():
                    files.append((m.name, tf.extractfile(m).read()))
        return files
    except Exception as e:
        raise UpstreamKeysError(f"reading the archive of the pinned commit failed ({type(e).__name__})") from None


def derive(clone):
    """The upstream key constants of the pinned commit in `clone` (FLOOR or more, every REQUIRED name)."""
    return from_files(read_pin(clone))


class _Pattern:
    __slots__ = ("name", "where", "value", "hex", "halves")

    def __init__(self, c):
        self.name = c.name
        self.where = c.where
        self.value = c.value
        self.hex = c.value.hex().encode("ascii")
        self.halves = tuple(h for h in (c.value[:8], c.value[-8:]) if len(set(h)) >= 6)

    def __repr__(self):
        return f"<pattern {self.name}>"


def _is_program(name, data):
    return (str(name).lower().endswith(PE_SUFFIXES) or data[:2] == b"MZ" or data[:8] == b"!<arch>\n"
            or data[:2] in COFF_MACHINES or data[:4] == b"\x00\x00\xff\xff")


def _decode(m):
    s = m.group(1)
    if s[:1] == b"x":
        return bytes([int(s[1:], 16)])
    return {b"t": b"\t", b"n": b"\n", b"r": b"\r"}.get(s, s)


class Matcher:
    """Searches files for a set of constants. Matcher.count = how many distinct values it looks for."""
    __slots__ = ("_pats",)

    def __init__(self, consts):
        pats = []
        try:
            for c in consts:
                if not isinstance(c, Const):
                    raise UpstreamKeysError("Matcher takes Const objects only")
                if not any(p.value == c.value for p in pats):
                    pats.append(_Pattern(c))
        except UpstreamKeysError:
            raise
        except Exception as e:
            raise UpstreamKeysError(f"building the matcher failed ({type(e).__name__})") from None
        self._pats = tuple(pats)

    @property
    def count(self):
        return len(self._pats)

    def __repr__(self):
        return f"<Matcher {len(self._pats)} values>"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("Matcher objects are not pickled")

    def find(self, name, data):
        """[Finding] for the constants in `data` (the contents of the file `name`), one per constant, with
        the first view that saw it."""
        try:
            if not isinstance(data, bytes):
                data = bytes(memoryview(data))
            program = _is_program(name, data)
            text = is_text(data)
            if text:
                lits = _lits(data)
                esc = bytes.fromhex(b"".join(ESCAPE.findall(data)).decode("ascii"))
                decoded = DECODE.sub(_decode, data)
                packed = data.translate(None, PACK_DROP).lower()
            out = []
            for p in self._pats:
                view = None
                if p.value in data:
                    view = VIEW_RAW
                elif program and any(h in data for h in p.halves):
                    view = VIEW_HALF
                elif text:
                    if p.value in lits:
                        view = VIEW_LITS
                    elif p.value in esc or p.value in decoded:
                        view = VIEW_ESC
                    elif p.hex in packed:
                        view = VIEW_HEX
                elif p.hex in data or p.hex.upper() in data:
                    # ASCII hex between NUL bytes or in a text of TEXT_LIMIT or more (a .pyc keeps a
                    # bytes.fromhex argument this way): two searches, no copy.
                    view = VIEW_HEX
                if view:
                    out.append(Finding(p.name, p.where, view))
            return out
        except UpstreamKeysError:
            raise
        except Exception as e:
            raise UpstreamKeysError(f"searching {name} for upstream key constants failed "
                                    f"({type(e).__name__})") from None


def spellings(value):
    """Every spelling of a value the matcher must find, built at call time: {label: bytes}. A test helper
    (plant each one, and check output for leaks). Never print the result."""
    v = bytes(value)
    h = v.hex()
    lo = ["0x%02x" % x for x in v]
    up = ["0x%02X" % x for x in v]
    s = {
        "raw": v,
        "hex lower": h,
        "hex upper": h.upper(),
        "hex spaced": " ".join(h[i:i + 2] for i in range(0, len(h), 2)),
        "hex colons": ":".join(h[i:i + 2].upper() for i in range(0, len(h), 2)),
        "hex split strings": '"' + h[:len(h) // 2] + '"\n    "' + h[len(h) // 2:] + '"',
        "py fromhex": 'bytes.fromhex("' + h + '")',
        "c list": ",".join(lo),
        "c list spaced upper": ", ".join(up),
        "c list mixed case": ",".join(a if i % 2 else b for i, (a, b) in enumerate(zip(lo, up))),
        "c list tabs": "\t".join(lo),
        "c list one per line": ",\n".join("    " + x for x in lo),
        "c list wrapped": ",\n    ".join(", ".join(lo[i:i + 8]) for i in range(0, len(lo), 8)),
        "py bytes list": "bytes([" + ", ".join(lo) + "])",
        "py escapes lower": 'b"' + "".join("\\x%02x" % x for x in v) + '"',
        "py escapes upper": "".join("\\x%02X" % x for x in v),
        "c string split": '"' + "".join("\\x%02x" % x for x in v[:7]) + '"\n  "'
                          + "".join("\\x%02x" % x for x in v[7:]) + '"',
        "py repr": repr(v),
    }
    out = {k: (x if isinstance(x, bytes) else x.encode("ascii")) for k, x in s.items()}
    if len(set(v[:8])) >= 6:
        out["raw first half"] = v[:8]
    if len(set(v[-8:])) >= 6:
        out["raw last half"] = v[-8:]
    return out
