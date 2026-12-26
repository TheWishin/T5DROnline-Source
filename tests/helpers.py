"""Shared bits for the tests: paths, importing tools/*.py, fake keys.

Nothing here is real key material. The fake keys are derived from hashes of
fixed labels at run time, so no key-shaped literal exists in the repository
(tools/check_no_game_data.py would rightly flag one).
"""
import hashlib
import importlib.util
import os
import sys
import tempfile
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
PY = sys.executable


class NativeTemporaryDirectory(tempfile.TemporaryDirectory):
    """A native harness may pass before Windows/AV releases its image file.

    Compilation and execution still have their ordinary assertions/deadlines.
    Only a Windows sharing/access denial during housekeeping is nonfatal: report
    the retained TEMP path for cleanup by the host's normal temporary-file policy.
    Do not retry a whole test, wait an arbitrary interval, or hide other IO errors.
    """

    def cleanup(self):
        try:
            super().cleanup()
        except PermissionError as e:
            if os.name != "nt" or getattr(e, "winerror", None) not in (5, 32, 33):
                raise
            warnings.warn(f"Windows still holds native test temporary files: {self.name} ({e})",
                          RuntimeWarning, stacklevel=2)


def load_tool(name):
    """Import tools/<name>.py as a module (the tools are scripts, not a package)."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fake_bytes(label, n=16):
    out = b""
    i = 0
    while len(out) < n:
        out += hashlib.sha256(f"t5dr-ci fake {label} {i}".encode()).digest()
        i += 1
    return out[:n]


def fake_keys(revision=1):
    """A complete key set in the shape tools/unself.py expects -- all fake."""
    pbox = bytes(sorted(range(16), key=lambda i: hashlib.sha256(f"pbox {i}".encode()).digest()))
    rev = f"NPDRM_{revision:04X}"
    return {
        "NP_KLIC_KEY": fake_bytes("klic"),
        "RAP_KEY": fake_bytes("rap"),
        "RAP_PBOX": pbox,
        "RAP_E1": fake_bytes("e1"),
        "RAP_E2": fake_bytes("e2"),
        rev + "_ERK": fake_bytes(f"erk {revision}", 32),
        rev + "_RIV": fake_bytes(f"riv {revision}"),
    }


def put(path, data):
    mode = "wb" if isinstance(data, (bytes, bytearray)) else "w"
    with open(path, mode) as f:
        f.write(data)


def get(path):
    with open(path, "rb") as f:
        return f.read()


def write_keys(path, keys):
    with open(path, "w") as f:
        f.write("# fake keys written by the tests\n")
        for name, val in keys.items():
            f.write(f"{name}={val.hex().upper()}\n")


def ps3recomp_series_problem(tree):
    """Why a ps3recomp tree is not this checkout's pinned commit + patches/ps3recomp series, or None. Read from the
    stamp tools/prepare_ps3recomp.py / build_game's deps step write (.git/t5dr-prepared.json), or a release's
    .t5dr-vendored.json. A tree without either is not trusted: the main checkout's deps/ps3recomp can be a series
    behind (1.1.7: test_controls_ui failed on a tree at patch 0053 while the series was at 0081)."""
    import json
    bg = load_tool("build_game")
    want = bg.patch_digest(os.path.join(ROOT, "patches", "ps3recomp"))
    stamp = bg.read_prepared_stamp(tree)
    if stamp is None:
        try:
            with open(os.path.join(tree, ".t5dr-vendored.json"), encoding="utf-8") as f:
                stamp = json.load(f)
        except (OSError, ValueError):
            return f"{tree} has no stamp of the patch series it was prepared with"
    if stamp.get("commit") != bg.PS3RECOMP_COMMIT or stamp.get("patches") != want:
        return f"{tree} was prepared with another commit or patch series than this checkout's"
    return None
