"""The Linux download of a release: the content of the finished Windows package as a tar.gz.

    python linux/linux_archive.py <Name>-v<version>-Windows-x64.zip [<folder for the result>]

The package is the same on both systems (play-on-linux.sh starts it), so the archive is made from the zip that was checked
and scanned, byte for byte. A tar.gz keeps the start script's execute bit in every file manager, and Linux players see a
file for them on the release page. Updates keep using the zip. The same input gives the same archive.

`extra` ({name: bytes}) is what only the archive has. OpenRecomp-FGC needs it for the start script itself: the updater of
its 0.1.12 and older refuses a zip with a new name beside run.cmd.
"""
import gzip
import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import play_on_linux  # noqa: E402

WINDOWS, LINUX = "-Windows-x64.zip", "-Linux-x64.tar.gz"
TIME = 1735689600           # one fixed time for every file: 2025-01-01


def name_for(windows):
    """The Linux file's name for a Windows package's name."""
    if windows.startswith(("OpenRecomp-v", "T5DR-Online-")) and windows.endswith(".zip") and not windows.endswith(WINDOWS):
        return windows.removesuffix(".zip") + LINUX
    if not windows.endswith(WINDOWS):
        raise ValueError(f"{windows} does not end in {WINDOWS}")
    return windows.removesuffix(WINDOWS) + LINUX


def _starts(name):
    """The start script in the package's own folder (not a copy deeper inside)."""
    return name.count("/") <= 1 and name.rsplit("/", 1)[-1] == play_on_linux.NAME


def make(package, out, extra=None):
    """Write `out` with the content of the zip `package`. Raises ValueError when the start script is not in it."""
    extra = extra or {}
    with zipfile.ZipFile(package) as z, open(out, "xb") as raw, \
            gzip.GzipFile(filename="", mode="wb", compresslevel=6, fileobj=raw, mtime=0) as packed, \
            tarfile.open(fileobj=packed, mode="w|", format=tarfile.PAX_FORMAT) as tar:
        started = 0
        for info in sorted([*z.infolist(), *map(zipfile.ZipInfo, extra)], key=lambda i: i.filename):
            entry = tarfile.TarInfo(info.filename.rstrip("/"))
            entry.mtime = TIME
            if info.is_dir():
                entry.type, entry.mode = tarfile.DIRTYPE, 0o755
                tar.addfile(entry)
                continue
            data = extra[info.filename] if info.filename in extra else z.read(info)
            start = _starts(info.filename)
            started += start
            entry.size, entry.mode = len(data), 0o755 if start else 0o644
            tar.addfile(entry, io.BytesIO(data))
    if started != 1:
        raise ValueError(f"{play_on_linux.NAME} is not in {Path(package).name}")


def check(package, archive, extra=None):
    """Raises ValueError unless `archive` holds exactly the zip's files, with a start script that can be run."""
    with zipfile.ZipFile(package) as z:
        want = {i.filename: hashlib.sha256(z.read(i)).digest() for i in z.infolist() if not i.is_dir()}
    if want.keys() & (extra or {}).keys():
        raise ValueError(f"{Path(package).name} already has {sorted(want.keys() & extra.keys())[0]}")
    want.update((name, hashlib.sha256(data).digest()) for name, data in (extra or {}).items())
    seen = {}
    try:
        with tarfile.open(archive, "r|gz") as tar:
            for entry in tar:
                if entry.isdir():
                    continue
                if not entry.isfile() or entry.name in seen:
                    raise ValueError(f"{Path(archive).name}: {entry.name} is not a plain file or is there twice.")
                seen[entry.name] = hashlib.sha256(tar.extractfile(entry).read()).digest()
                if _starts(entry.name) and not entry.mode & 0o100:
                    raise ValueError(f"{Path(archive).name}: {entry.name} cannot be run.")
    except (tarfile.TarError, EOFError, OSError) as error:
        raise ValueError(f"{Path(archive).name} is damaged.") from error
    if seen != want:
        other = sorted(set(want) ^ set(seen)) or sorted(n for n in want if want[n] != seen[n])
        raise ValueError(f"{Path(archive).name} is not the Windows package: {other[0]}")


def main(argv):
    package = Path(argv[0])
    out = (Path(argv[1]) if len(argv) > 1 else package.parent) / name_for(package.name)
    make(package, out)
    check(package, out)
    print(f"{out} {out.stat().st_size} bytes {hashlib.sha256(out.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
