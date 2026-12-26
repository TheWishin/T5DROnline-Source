"""Keyboard layouts for local players, independent of device routing.

Only a layout supplied by the launcher may be replaced.  A temporary first-player
layout carries its original managed lines in an owned INI comment so saving and
reopening does not turn a temporary two-player choice into a permanent rebind.
"""
import base64
import json

from t5lobby import padmap


BACKUP_PREFIX = "; t5dr-launcher-keyboard-backup-v1 "
DIRECTION_TARGETS = ("UP", "LEFT", "DOWN", "RIGHT")
DIRECTION_BLOCKS = (
    ("UP", "LEFT", "DOWN", "RIGHT"),
    ("W", "A", "S", "D"),
    ("I", "J", "K", "L"),
    ("T", "F", "G", "H"),
    ("NUM8", "NUM4", "NUM5", "NUM6"),
)
ATTACK_BLOCKS = (
    ("U", "I", "J", "K"), ("O", "P", "L", "SEMICOLON"),
    ("Y", "U", "H", "J"), ("E", "R", "D", "F"),
    ("R", "T", "F", "G"), ("T", "Y", "G", "H"),
    ("Q", "W", "A", "S"), ("A", "S", "Z", "X"),
    ("D", "F", "C", "V"), ("F", "G", "V", "B"),
    ("G", "H", "B", "N"), ("H", "J", "N", "M"),
    ("J", "K", "M", "COMMA"), ("K", "L", "COMMA", "PERIOD"),
    ("NUM4", "NUM5", "NUM1", "NUM2"),
    ("NUM8", "NUM9", "NUM5", "NUM6"),
)
REST_TARGETS = ("1+2", "3+4", "L1", "R1", "L2", "R2", "START", "SELECT")
LETTER_ROWS = (
    tuple("QWERTYUIOP") + ("LBRACKET", "RBRACKET", "BACKSLASH"),
    tuple("ASDFGHJKL") + ("SEMICOLON", "APOSTROPHE"),
    tuple("ZXCVBNM") + ("COMMA", "PERIOD", "SLASH"),
)
NUMPAD_REST = tuple(f"NUM{n}" for n in (7, 8, 9, 4, 5, 6, 1, 2, 3, 0)) + (
    "NUMADD", "NUMSUB", "NUMMUL", "NUMDIV", "NUMDEC")
LAST_RESORT = ("F5", "F6", "F7", "F8", "F9", "F12")


def _managed(line):
    return line.kind == "kv" and (line.key.lower() in ("preset", "macros") or
                                  bool(padmap.target_mask(line.key)))


def _section(doc, kind):
    start = doc.find_section(kind)
    if start is None:
        return None
    return doc.lines[start:doc.section_end(start)]


def _text(lines):
    return None if lines is None else "".join(line.text + line.eol for line in lines)


def _signature(lines):
    return [[line.key.lower(), line.val] for line in lines or () if _managed(line)]


def _keyed(lines):
    counts = {}
    for line in lines:
        if _managed(line):
            key = line.key.lower()
            occurrence = counts.get(key, 0)
            counts[key] = occurrence + 1
            yield (key, occurrence), line


def _comment(post):
    positions = [post.index(char) for char in (";", "#") if char in post]
    return post[min(positions):] if positions else ""


def _backup(doc):
    for line in doc.lines:
        if line.kind != "comment" or not line.text.startswith(BACKUP_PREFIX):
            continue
        try:
            data = json.loads(base64.b64decode(line.text[len(BACKUP_PREFIX):],
                                              validate=True).decode("utf-8"))
            if (isinstance(data, dict) and set(data) == {"original", "generated", "signature"} and
                    (data["original"] is None or isinstance(data["original"], str)) and
                    isinstance(data["generated"], str) and isinstance(data["signature"], list)):
                return line, data
        except (ValueError, UnicodeError, TypeError):
            pass
    return None, None


def has_restore(editor):
    """Whether the unchanged first-player layout can still be restored."""
    _line, data = _backup(editor.doc)
    return bool(data and _signature(_section(editor.doc, padmap.KEYS1)) == data["signature"])


def _restore(editor, data):
    """Restore owned changes, preserving any new unknown lines and comments."""
    doc = editor.doc
    current = _section(doc, padmap.KEYS1)
    if _signature(current) != data["signature"]:
        return False                    # the person edited their keys: those are theirs now
    start = doc.find_section(padmap.KEYS1)
    if start is None:
        return False
    end = doc.section_end(start)
    if _text(current) == data["generated"]:
        replacement = type(doc)(data["original"] or "").lines
    else:
        # Only managed lines were ours. A comment or unknown setting added since
        # then survives, even though its surrounding keys are being restored.
        from controls_edit import Line
        old = type(doc)(data["original"] or "").lines
        generated = dict(_keyed(type(doc)(data["generated"]).lines))
        old_keys = dict(_keyed(old))
        changed_comments = {key: line.post for key, line in _keyed(current)
                            if key in generated and _comment(line.post) != _comment(generated[key].post)}
        for key, line in old_keys.items():
            if key in changed_comments:
                line.post = changed_comments[key]
                line.rebuild()
        anchors, count = [], 0
        for line in old:
            if _managed(line):
                anchors.append((count, line))
            else:
                count += 1
        current_keys = {id(line): key for key, line in _keyed(current)}
        nonmanaged = []
        for line in current:
            if not _managed(line):
                nonmanaged.append(line)
            elif current_keys[id(line)] not in old_keys and current_keys[id(line)] in changed_comments:
                comment = _comment(line.post)
                if comment:
                    nonmanaged.append(Line("comment", comment, line.eol, padmap.KEYS1))
        replacement, n = [], 0
        for count, line in enumerate(nonmanaged):
            while n < len(anchors) and anchors[n][0] <= count:
                replacement.append(anchors[n][1])
                n += 1
            replacement.append(line)
        replacement.extend(line for _anchor, line in anchors[n:])
        if data["original"] is None:
            from controls_edit import NOTE
            replacement = [line for line in replacement if line.kind != "comment" or line.text != NOTE]
            if not any(line.kind not in ("section", "blank") for line in replacement):
                replacement = []
    if not replacement and start and doc.lines[start - 1].kind == "blank":
        start -= 1                       # separator inserted by ensure_section
    doc.lines[start:end] = replacement
    return True


def prepare(editor, mode):
    """Call before routing edits. A backup never participates in setup detection."""
    editor.player_keys_generated = ()
    editor.player_keys_restored = False
    editor.player_keys_edited = False
    editor._players_keys1_before = _text(_section(editor.doc, padmap.KEYS1))
    if mode == "keyboard":
        return
    line, data = _backup(editor.doc)
    if data is not None:
        editor.player_keys_edited = _signature(_section(editor.doc, padmap.KEYS1)) != data["signature"]
        editor.player_keys_restored = _restore(editor, data)
        editor.doc.lines.remove(line)
        editor._touch()


def _nearby_keys(attack):
    coordinates = {key: (x + y * 0.25, y) for y, row in enumerate(LETTER_ROWS)
                   for x, key in enumerate(row)}
    points = [coordinates[key] for key in attack if key in coordinates]
    if points:
        cx = sum(x for x, _y in points) / len(points)
        cy = sum(y for _x, y in points) / len(points)
    else:
        cx, cy = 8, 1
    return sorted(coordinates, key=lambda key: (abs(coordinates[key][0] - cx) +
                                               abs(coordinates[key][1] - cy),
                                               coordinates[key][1], coordinates[key][0]))


def independent_layout(used):
    """Allocate whole movement/attack blocks; function keys are never directions."""
    used = set(used)
    directions = next((block for block in DIRECTION_BLOCKS if not used.intersection(block)), None)
    if directions is None:
        raise ValueError("No independent keyboard direction block available")
    used.update(directions)
    attacks = next((block for block in ATTACK_BLOCKS if not used.intersection(block)), None)
    if attacks is None:
        raise ValueError("No independent keyboard attack block available")
    used.update(attacks)
    layout = list(zip(DIRECTION_TARGETS, directions)) + list(zip(("1", "2", "3", "4"), attacks))
    pool = _nearby_keys(attacks) + list(NUMPAD_REST) + list(LAST_RESORT)
    for target in REST_TARGETS:
        source = next((key for key in pool if key not in used), None)
        if source is None:
            raise ValueError("No independent keyboard keys available")
        layout.append((target, source))
        used.add(source)
    return "none", layout


def _preset_layout(name):
    return [(line.split("=", 1)[0], line.split("=", 1)[1]) for line in padmap.KEY_PRESETS[name]]


def _write(editor, kind, preset, layout):
    editor.doc.set_value(kind, "preset", preset, keep_duplicates=True)
    editor._touch()
    for target, source in layout:
        mask = padmap.target_mask(target)
        if editor.controls().table(kind).sources_exactly(mask) != [source]:
            # Appending also overrides explicitly empty old lines without losing
            # their comments or any earlier duplicate entries.
            editor.doc.add_kv(kind, target, source)
            editor._touch()


def apply(editor, mode):
    """Call after routing edits; return translated notes for the setup action."""
    from controls_edit import Line, t
    notes, generated = [], []
    if mode != "keyboard":
        if (not editor.controls().table(padmap.KEYS1).binds and
                not getattr(editor, "player_keys_restored", False) and
                not getattr(editor, "player_keys_edited", False)):
            _write(editor, padmap.KEYS1, "classic", _preset_layout("classic"))
            generated.append(padmap.KEYS1)
        editor.player_keys_generated = tuple(generated)
        return notes
    kept = {kind for kind in padmap.KEYS
            if editor.has_content(kind) and editor.controls().table(kind).binds}
    used = {source for kind in kept for source, _mask in editor.controls().table(kind).binds}
    original = getattr(editor, "_players_keys1_before", _text(_section(editor.doc, padmap.KEYS1)))
    save_first = padmap.KEYS1 not in kept and not has_restore(editor)
    # The unmodified built-in first player may temporarily use the roomier pair.
    # Once either player supplied keys, those keys are never moved to make room.
    default_pair = not kept
    for kind in padmap.KEYS:
        if kind in kept:
            continue
        if default_pair:
            preset = "tekken" if kind == padmap.KEYS1 else "numpad"
            layout = _preset_layout(preset)
        else:
            preset, layout = independent_layout(used)
            # Reuse the familiar pair whenever its whole layout fits. This also
            # keeps a second visit to two-keyboard play on the same useful pair.
            familiar = "tekken" if kind == padmap.KEYS1 else "numpad"
            familiar_layout = _preset_layout(familiar)
            familiar_directions = {target: source for target, source in familiar_layout}
            if (not used.intersection(source for _target, source in familiar_layout) and
                    tuple(familiar_directions[target] for target in DIRECTION_TARGETS) ==
                    tuple(source for _target, source in layout[:4])):
                preset, layout = familiar, familiar_layout
        _write(editor, kind, preset, layout)
        generated.append(kind)
        used.update(source for source, _mask in editor.controls().table(kind).binds)
    if save_first:
        data = {"original": original, "generated": _text(_section(editor.doc, padmap.KEYS1)),
                "signature": _signature(_section(editor.doc, padmap.KEYS1))}
        payload = base64.b64encode(json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode("utf-8"))
        editor.doc.lines.insert(0, Line("comment", BACKUP_PREFIX + payload.decode("ascii"), editor.doc.nl))
        editor._touch()
    editor.player_keys_generated = tuple(generated)
    if has_restore(editor):
        notes.append(t("One player gives you your old keys back."))
    shared = editor.shared_keyboard_keys()
    if shared:
        notes.append(t("Your keyboard layouts share these keys: {keys}. Change them below.",
                       keys=", ".join(shared)))
    return notes
