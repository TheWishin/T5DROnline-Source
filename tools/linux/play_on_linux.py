# SPDX-License-Identifier: MIT
"""Writes play-on-linux.sh for one program: the same script for all, only the lines at its top differ.

    Path(folder, NAME).write_bytes(text("tag1"))

In a zip the file needs the Unix execute bit: see zip_entry(). Another project copies this file and
play-on-linux.sh and calls text() with its own name in PROGRAMS.
"""
from pathlib import Path
import re

NAME = "play-on-linux.sh"
SOURCE = Path(__file__).resolve().with_name(NAME)
BEGIN, END = "# >>> program", "# <<< program"
NEEDS = ("vulkan", "opengl", "d3d12")


def _ps2(game, title, ident):
    return {"TITLE": title, "ID": ident, "PROGRAM": "python/pythonw.exe",
            "ARGUMENTS": ("-I", "-B", "@/launcher/ps2_launcher.pyw"), "VARIABLES": ("PS2L_GAME=" + game,),
            "RECOVER_IF": ".ps2-update/plan.json", "RECOVER_PROGRAM": ".ps2-update/python/pythonw.exe",
            "RECOVER_ARGUMENTS": ("-I", "-B", "@/.ps2-update/updater.py", "--recover"), "NEEDS": "vulkan",
            "LOGS": "logs/launcher", "SETTINGS": "launcher", "OPENED": "linux-opened",
            "ICON": "launcher/launcher.ico"}


# "@/" is the program's folder. SETTINGS "" keeps the choice of Proton in the player's home. OPENED is the file the
# launcher writes below LOGS when it has come up ("" for a launcher that does not do that yet).
PROGRAMS = {
    "tag1": _ps2("tag1", "Tekken Tag Rollback", "tekken-tag-rollback"),
    "t5ps2": _ps2("t5ps2", "Tekken 5 Rollback", "tekken-5-rollback"),
    "t4": {"TITLE": "Tekken 4 Online", "ID": "tekken-4-online", "PROGRAM": "python/pythonw.exe",
           "ARGUMENTS": ("-I", "@/launcher/t4_launcher.pyw"), "VARIABLES": (),
           "RECOVER_IF": ".t4-update/plan.json", "RECOVER_PROGRAM": ".t4-update/python/pythonw.exe",
           "RECOVER_ARGUMENTS": ("-I", "-B", "@/.t4-update/updater.py", "--recover"), "NEEDS": "opengl",
           "LOGS": "logs/launcher", "SETTINGS": "launcher", "OPENED": "linux-opened", "ICON": ""},
    "t5dr": {"TITLE": "T5DR Online", "ID": "t5dr-online", "PROGRAM": "python/pythonw.exe",
             "ARGUMENTS": ("@/launcher/t5dr_launcher.pyw",), "VARIABLES": (), "RECOVER_IF": "",
             "RECOVER_PROGRAM": "", "RECOVER_ARGUMENTS": (), "NEEDS": "d3d12", "LOGS": "logs", "SETTINGS": "",
             "OPENED": "linux-opened", "ICON": ""},
    "openrecomp": {"TITLE": "OpenRecomp-FGC", "ID": "openrecomp-fgc", "PROGRAM": "portable/pythonw.exe",
                   "ARGUMENTS": ("-B", "-m", "openrecomp"), "VARIABLES": (), "RECOVER_IF": "",
                   "RECOVER_PROGRAM": "", "RECOVER_ARGUMENTS": (), "NEEDS": "d3d12", "LOGS": "logs",
                   "SETTINGS": "", "OPENED": "linux-opened", "ICON": "openrecomp/ui/assets/icon.ico"},
}


def _word(value):
    # Only plain characters: nothing here needs escaping, in bash and in a .desktop file.
    if not re.fullmatch(r"[\w ./@=-]*", value, re.ASCII):
        raise ValueError(f"Not a plain value for {NAME}: {value!r}")
    return "'" + value + "'"


def lines(program):
    """The lines at the top of the script for one program."""
    values = PROGRAMS[program]
    if values["NEEDS"] not in NEEDS or not re.fullmatch(r"[a-z0-9-]+", values["ID"]):
        raise ValueError(f"Invalid program for {NAME}: {values['ID']}")
    return [f"{key}={_word(value)}" if isinstance(value, str) else f"{key}=({' '.join(map(_word, value))})"
            for key, value in values.items()]


def text(program):
    """The whole script as bytes, with Linux line ends whatever git made of the source."""
    source = SOURCE.read_text(encoding="utf-8").splitlines()
    first, = (i for i, line in enumerate(source) if line.startswith(BEGIN))
    last, = (i for i, line in enumerate(source) if line.startswith(END))
    own = lines(program)
    if [line.split("=")[0] for line in source[first + 1:last]] != [line.split("=")[0] for line in own]:
        raise ValueError(f"The lines at the top of {NAME} and of PROGRAMS differ")
    return ("\n".join(source[:first + 1] + own + source[last:]) + "\n").encode("utf-8")


def zip_entry(entry):
    """Mark a zipfile.ZipInfo as a program of Linux: every unzip then sets the execute bit."""
    entry.create_system = 3
    entry.external_attr = 0o100755 << 16
    return entry
