"""Launcher logic without any UI: settings, the build process, the game process.

The Tk front end (t5dr_launcher.pyw) and the online module (online.py) use
this; nothing here imports tkinter, so it can be tested from a console.
"""
import ctypes
import datetime
import glob
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
import build_game  # noqa: E402  (constants, pkg/sfo readers, code_id)
import prereqs     # noqa: E402
import run_game    # noqa: E402
import warmup      # noqa: E402
import gpu_error   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings_sync  # noqa: E402  (the settings T5DR's launcher and OpenRecomp share: docs/SETTINGS_SYNC.md)
import costume_slots  # noqa: E402  (costume slots for online play: docs/PLAN_NEXT.md)

# The player's language (lobby/t5lobby/i18n.py): t("English text", name=value) and N_("text") to mark a text that
# is translated where it is shown. The launcher chooses the language once, at start (apply_language).
sys.path.append(os.path.join(ROOT, "lobby"))      # (appended: lobby/run.py must not hide another run module)
try:
    from t5lobby import process_owner  # launcher-owned games die even if the launcher crashes
except ImportError:
    process_owner = None  # Keep incomplete-copy diagnostics usable; game starts fail closed.
try:
    from t5lobby import i18n  # noqa: E402
    from t5lobby.i18n import N_, t, translate_message  # noqa: E402,F401
    I18N = True
except ImportError:     # lobby/ is missing from this copy: the launcher stays usable, in English
    I18N = False

    def N_(text):
        return text

    def t(text, /, **values):
        return text.format(**values) if values else text

    def translate_message(msg):
        return msg

IS_WIN = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000   # inherited by every tool the build starts
SETTINGS_FILE = os.path.join(ROOT, "launcher.json")
LAUNCHER_LOG = os.path.join(ROOT, "launcher.log")     # what the launcher did; goes into the problem report
LAUNCHER_LOG_MAX = 512 * 1024                         # then it moves to launcher.log.1 (one old copy is kept)
ISSUES_URL = "https://github.com/TheWishin/T5DROnline/issues"
# The one Discord server of T5DR, T4 and the OpenRecomp-FGC launcher ("OpenRecomp-FGC"): the header button and the
# report window. The one place to change the invite (the OpenRecomp launcher has its own copy: openrecomp/community.py).
DISCORD_URL = "https://discord.gg/4DwDHAkk2x"
# The optional new launcher (Tekken 5 DR and Tekken 4 in one window): the header's "New launcher" (1.2.1)
OPENRECOMP_URL = "https://github.com/TheWishin/OpenRecomp-FGC/releases"
_log_lock = threading.Lock()


def recomp_data():
    """RecompLauncher owns this copy. Fall back inside the install even if its data path is missing."""
    if os.environ.get("RECOMPLAUNCHER") == "1":
        return os.path.abspath(os.environ.get("RECOMPLAUNCHER_DATA") or os.path.join(ROOT, "recompdata"))
    return None


# File and directory overrides opened for writing by the game, including the optional
# diagnostics. Relative paths belong to the game's working directory, not the launcher's.
_GAME_OUTPUT_PATHS = (
    "PS3_FRAMELOG", "PS3_LATENCY_LOG", "PS3_GAME_THREAD_LOG", "PS3_PAD_READ_LOG",
    "T5_NET_LOG", "RSX_SHADER_CACHE_DIR", "PS3_RUMBLE_TEST_LOG", "PS3_RUMBLE_REQUEST_LOG", "T5_RUMBLE_LOG", "T5_RB_LOG",
    "T5_TRAINING_LOG", "T5_TRAINING_TRACE", "T5_PRACTICE_LOG", "T5_THROW_BREAK_LOG",
    "T5_PERF_LOG", "T5_DF_LOG", "T5_DF_STATUS_FILE", "T5_NET_RESULT_FILE",
    "T5_REPLAY_LIVE", "T5_REPLAY_RESULT", "T5_REPLAY_STATUS", "T5_CTL_DIR", "T5_UI_DIR",
    "T5_REPLAY_DIR", "T5_RB_COST_FILE", "T5_PRACTICE_DIR", "PS3_SAVEDATA_DIR", "PS3_CLIPS_DIR",
    "AUDIO_WAV", "PS3_AUDIO_DEVICE_WAV", "PS3_ADEC_DUMP", "PS3_SYSUI_DUMP",
    "LD_DRAW_DUMP", "LD_FRAME_DUMP", "LD_SURF_DUMP", "RSX_FLASH_CHECK",
)


def _filter_managed_outputs(env, cwd):
    if recomp_data():
        for name in _GAME_OUTPUT_PATHS:
            if env.get(name) and not writable_location(os.path.join(cwd, env[name])):
                env.pop(name)


def configure_recomplauncher():
    """Call before Tk starts. Children inherit the same private paths, including after a language change."""
    data = recomp_data()
    if not data:
        return
    tmp = os.path.join(data, "cache", "tmp")
    os.makedirs(tmp, exist_ok=True)
    os.environ.update(RECOMPLAUNCHER_DATA=data, T5_SETTINGS_DIR=data, T5_ONLINE_DIR=data,
                      PS3_CONTROLS=os.path.join(ROOT, "native", "controls.ini"),
                      PS3_CLIPS_DIR=os.path.join(data, "clips"),
                      T5_UI_CACHE=os.path.join(data, "cache"), TEMP=tmp, TMP=tmp, TMPDIR=tmp)
    tempfile.tempdir = tmp
    os.environ.pop("T5DR_PLAYTIME_FILE", None)
    os.environ.pop("PS3_SAVEDATA_DIR", None)
    _filter_managed_outputs(os.environ, os.path.join(ROOT, "native"))


def log(msg, path=None):
    """Add one timestamped line to launcher.log. Never raises: a full disk must not stop the launcher."""
    path = path or LAUNCHER_LOG
    text = " | ".join(str(msg).rstrip().splitlines()) or "-"
    line = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {text}\n"
    with _log_lock:
        try:
            try:
                if os.path.getsize(path) > LAUNCHER_LOG_MAX:
                    os.replace(path, path + ".1")
            except OSError:
                pass
            with open(path, "a", encoding="utf-8", errors="replace") as f:
                f.write(line)
        except OSError:
            pass


def release_info():
    """{'version': ..} from release.json (written by package_release.py), or a dev marker."""
    p = os.path.join(ROOT, "release.json")
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return {"version": "dev", "name": "T5DR Online (development checkout)"}


# --------------------------------------------------------------------------- settings

DEFAULTS = {
    "pkg": "",
    "rap": "",
    "out": "",                 # empty: <package folder>/native
    "nickname": "",
    "display": "window",       # window | window1080 | window1440 | maximized | borderless | custom
    "window_w": 1920,          # display "custom": the window's inside (client area), physical pixels (WINDOW_SIZE)
    "window_h": 1200,
    "picture": "fit",          # picture format: fit | fill | stretch | 4:3 | arcade, PS3_PICTURE (PICTURE_FORMATS)
    "picture_sides": "blur",   # beside a 4:3 picture: blur | black, PS3_PICTURE_SIDES (PICTURE_SIDES)
    "internal_res": "native",  # internal resolution: lowest | lower | native | 1080p | 1440p | 4k | auto, PS3_INTERNAL_RES
    "internal_res_set": False, # ... picked by the player; until then Auto on integrated graphics (internal_res_choice)
    "clock_hint_shown": False, # the Play tab's "Your processor ran at X GHz" (clock_hint) was shown: once
    "controls_hint_shown": False,
    "gpu_build_warning": True, # local adapter-name advisory before starting the build
    "settings_version": 0,     # SETTINGS_VERSION once Settings migrated an older launcher.json
    "vsync": "on",             # on | off (PS3_VSYNC=0): only how pictures reach the screen; the game stays at 60 fps
    "stage_blur": "off",       # on | off (PS3_STAGE_BLUR=0): the blur / glow some stages put on the picture
    "shadows": "on",           # on | off (PS3_SHADOWS=0): the fighters' and the stage's shadows (GRAPHICS)
    "effects": "on",           # on | off (PS3_EFFECTS=0): hit sparks, flames, smoke, mist, waterfalls (GRAPHICS)
    "old_pc": "auto",          # auto: on an old PC with untouched graphics the Old PC settings are put in once (apply_old_pc) | done
    "input_delay": "auto",     # online input delay: auto (by ping) | 0 | 1 | 2 frames, T5_RB_NET_DELAY
    "online_feel": "balanced", # how Auto picks the delay: responsive | balanced | smooth, T5_RB_NET_FEEL (ONLINE_FEELS)
    "net_line": False,         # the connection line in online matches (ping, delay, rollbacks; F3 in the game), T5_NET_LINE
    "training": "frames",      # training overlay in Practice: off | inputs | frames (inputs + frame data), T5_TRAINING
    "training_all": False,     # ... also in the other offline modes (T5_TRAINING_ALL=1)
    "training_online": False,  # ... also online, this PC's own inputs only (T5_TRAINING_ONLINE=1)
    "training_pos": "top",     # where the training display sits: top | bottom (T5_TRAINING_POS)
    "vs_overlay": False,       # the input display in offline Versus, with the player's own button names (T5_VS_OVERLAY=1)
    "practice": True,          # practice tools in Practice (offline): SELECT combos, dummy, recordings, T5_PRACTICE
    "auto_skip_offline": False, # offline: the game skips replays and round endings itself (T5_AUTO_SKIP_OFFLINE)
    "practice_dummy": "game",  # the dummy's behaviour at the start (PRACTICE_DUMMY keys), T5_PRACTICE_DUMMY
    "practice_wakeup": "game", # what it does when knocked down (PRACTICE_WAKEUP keys), T5_PRACTICE_WAKEUP (1.2.4)
    "always_left": False,      # as P2 in a casual match this PC shows the fight mirrored, you on the left (T5_ALWAYS_LEFT=1)
    "screen_side": "dealt",    # dealt | left | right; old always_left settings migrate on load
    "router_ports": True,      # online: forward the game's port on the router for a match (PCP / NAT-PMP / UPnP)
    "language": "auto",        # auto (the Windows language) | en | de | es | ko | ja | pt-BR | fr -- applies at start
    "discord_presence": False, # online: show the lobby / search / match in Discord (Rich Presence, docs/ONLINE.md)
    "discord_app_id": "",      # ... with this Discord application instead of the release's (lobby data/discord.json)
    "mute": False,
    "controller_vibration": "auto",  # auto | off | weak | normal: Auto follows the game's native support
    "notify": True,            # online: a chime + the taskbar button flashes when a match is found / someone joins the room (lobby/t5lobby/notify.py)
    "notify_voice": True,      # (1.2.0 test builds; kept = notify_sound is "announcer", for an older launcher)
    "notify_sound_name": "",   # the file name the player chose for "custom" (shown in Settings; the copy: match_sound.wav)
    "notify_challenge_sound": "announcer",  # challenges and invites: announcer ("A new challenger!") | chime | custom | off
    "notify_challenge_sound_name": "",  # separate copy: challenge_sound.wav
    "notify_sound": "announcer",  # a found match or tournament set: announcer | beep | custom | off (notify.MATCH_SOUNDS;
                               # announcer = the game's own line, lobby/t5lobby/announcer.py; custom = match_sound.wav here)
    "background": False,       # start minimized without focus (testing)
    "extra_env": "",           # NAME=VALUE lines
    "low_priority": False,     # build at below-normal priority: the PC stays responsive, the build is slower
    "replays": True,           # online matches are saved as replays (T5_REPLAY_DIR, docs/REPLAYS.md)
    "replay_dir": "",          # empty: <out>/replays; otherwise an existing folder chosen in Settings
    "replay_names": True,      # ... with the players' lobby names in them (off: T5_REPLAY_NAMES=0)
    "profile_pic": True,       # a picture of the customized fighter on the own profile card, this PC only (docs/ONLINE.md)
    "spectators": True,        # online: friends and room visitors may watch this player's matches (docs/SPECTATE.md)
    "spectators_ranked": False,  # ... the ranked ones too (both players must allow it)
    "hud_records": True,       # online: both players' win records in the game's PLAYER DATA bar (lobby server/records.py)
    "auto_spectate": False,    # watch an available match while idle; always yield to this player's match
    "auto_watch_table": True,  # in a community room: watch the match at my table while I wait (docs/SPECTATE.md)
    "power_saving": "auto",    # auto | on | off: PS3_LAPTOP (POWER_SAVING)
    "clips": False,           # host-only rolling video/audio capture; disabled while power saving is active
    "unlock_stages": False,    # offline: the Tekken 5 stages without clearing Arcade (T5_UNLOCK_STAGES, docs/DIRECTFIGHT.md "Unlocks")
    "arcade_t5_stages": False, # offline Arcade: original Tekken 5 stages and their music
    "unlock_items": False,     # offline: every customization item free in the item shop (T5_UNLOCK_ITEMS)
    "unlock_jinpachi": False,  # offline: Jinpachi and the random cell on the select screen (T5_UNLOCK_JINPACHI)
}


# What the Settings box offers: Auto, then every language in its own name (those names are never translated).
LANGUAGE_CHOICES = [("auto", N_("Auto (Windows language)"))] + (list(i18n.LANGUAGES.items()) if I18N else [])


def clock(seconds):
    """m:ss for a number of seconds."""
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


def apply_language(settings):
    """Switch the texts to the language in the settings ('auto' = the Windows language). -> the language code."""
    return i18n.init(settings["language"]) if I18N else "en"


def ui_family(default="Segoe UI"):
    """The font family for texts in the launcher's language (Segoe UI; a Korean / Japanese font for those)."""
    return i18n.ui_family(default) if I18N else default


# launcher.json's settings_version. 1 (1.1.4): Stage blur / glow Off by default, Auto Internal resolution on
# integrated graphics unless the player chose a step. A launcher.json without it is migrated once (Settings).
SETTINGS_VERSION = 1
# This launcher reads and writes the per-user settings file OpenRecomp uses too (settings_sync). OpenRecomp looks for
# this name to know that it need not explain anything to this launcher.
SETTINGS_SYNC = settings_sync.VERSION
# Decided once, at import: a test runner is loaded before the code it tests, and a launcher running for a player
# must not turn into a "test run" because some module imports unittest later.
_TEST_RUN = "unittest" in sys.modules


# Set by the launcher's own start (t5dr_launcher.pyw main, declare_launcher): only a launcher a player started may
# use the player's settings file. Anything else that imports this module -- a tool, a test, a helper process, a
# launcher started with a testing option -- gets no shared file unless it names a folder of its own.
_PLAYER_LAUNCHER = False
# Variables test runs and tools set for the processes they start (any value but "" / "0" for the first group).
_TEST_ENV_ON = ("T5DR_TESTING", "CI", "GITHUB_ACTIONS", "PYTEST_CURRENT_TEST")
_TEST_ENV_OFF = ("T5_FW_CHECK", "T5DR_FW_CHECK")           # "0" = a test switched the firewall check off
_shared_refusal_logged = set()


def declare_launcher(testing=False):
    """Called once by the launcher's main(): this process is the launcher itself. testing: it was started with a
    testing option (--screenshots, --build-steps, ...), so it is a tool's launcher, not a player's."""
    global _PLAYER_LAUNCHER
    _PLAYER_LAUNCHER = not testing
    return _PLAYER_LAUNCHER


def _under(path, parent):
    try:
        path, parent = (os.path.normcase(os.path.realpath(x)) for x in (path, parent))
        return os.path.commonpath([path, parent]) == parent
    except (OSError, ValueError):
        return False


def writable_location(path):
    """Keep even custom output paths in the managed copy, before making a write probe."""
    data = recomp_data()
    return not data or _under(path, ROOT) or _under(path, data)


def shared_settings_refusal(environ=None):
    """Why this process must not use the player's own settings folder (%APPDATA%/T5DROnline), or None for a
    launcher a player started from an installed folder. A folder named by T5_SETTINGS_DIR / T5_ONLINE_DIR is never
    the player's and is not judged here."""
    env = os.environ if environ is None else environ
    if _TEST_RUN:
        return "a test run"
    if not _PLAYER_LAUNCHER:
        return "not the launcher itself (a tool or helper process, or a launcher started with a testing option)"
    for name in _TEST_ENV_ON:
        if env.get(name, "") not in ("", "0"):
            return f"{name} is set (a test or tool started this launcher)"
    for name in _TEST_ENV_OFF:
        if env.get(name) == "0":
            return f"{name}=0 (a test or tool started this launcher)"
    if os.path.exists(os.path.join(ROOT, ".git")) or os.path.isfile(os.path.join(ROOT, "tests", "ci_unittest.py")):
        return "a source tree, not an installed folder"
    import tempfile
    for tmp in {tempfile.gettempdir(), env.get("TEMP") or "", env.get("TMP") or ""} - {""}:
        if _under(ROOT, tmp):
            return "the folder is inside the temporary folder (an unpacked test copy)"
    return None


def shared_settings_dir():
    """The folder of the settings both launchers share, or None when this process must not use it: switched off
    (T5_SETTINGS_SHARED=0), or it is not a player's launcher and did not say where its own folder is
    (shared_settings_refusal: never the player's real file)."""
    if recomp_data():
        return recomp_data()
    if os.environ.get("T5_SETTINGS_SHARED") == "0":
        return None
    if not (os.environ.get("T5_SETTINGS_DIR") or os.environ.get("T5_ONLINE_DIR")):
        why = shared_settings_refusal()
        if why:
            if why not in _shared_refusal_logged and not _TEST_RUN:
                _shared_refusal_logged.add(why)
                log(f"settings: the shared settings file is not used: {why}; set T5_SETTINGS_DIR to name a folder")
            return None
    return settings_sync.shared_dir()


class Settings(dict):
    def __init__(self, path=None, shared=None):
        """path: launcher.json (default: this folder's). shared: the folder of the per-user settings.json both
        launchers use; None = the player's (shared_settings_dir) for this folder's own launcher.json, none at all
        for any other path (a tool or a test reading some launcher.json); False = none."""
        super().__init__(DEFAULTS)
        if shared is None and path is None:
            shared = shared_settings_dir()
        path = self.path = path or SETTINGS_FILE
        self._store = settings_sync.Store(shared, who="t5dr-launcher") if shared else None
        self._local = None            # launcher.json as it was read
        self._loaded = {}             # the shared settings as they were loaded: save() writes what differs
        self._had = ()                # the settings launcher.json or the shared file had
        saved = None
        try:
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            if not isinstance(saved, dict):
                raise ValueError("not a settings object")
            self._local = dict(saved)
            saved = self._sync_load(saved)
            self.update({k: v for k, v in saved.items() if k in DEFAULTS})
            # launcher.json of 0.1.8 .. 1.0.x: "3D resolution" (render_scale 1 / 0.75 / 0.5)
            if "internal_res" not in saved and "render_scale" in saved:
                self["internal_res"] = OLD_RENDER_SCALES.get(str(saved["render_scale"]), "native")
        except (OSError, ValueError, AttributeError):
            saved = self._sync_load(None)
            if saved is not None:         # a new folder: the player's settings are there from the first start
                self.update({k: v for k, v in saved.items() if k in DEFAULTS})
                if "internal_res" not in saved and "render_scale" in saved:
                    self["internal_res"] = OLD_RENDER_SCALES.get(str(saved["render_scale"]), "native")
        if self["internal_res"] not in INTERNAL_RES:
            self["internal_res"] = "native"
        version = saved.get("settings_version") if isinstance(saved, dict) else SETTINGS_VERSION
        if recomp_data():
            # RecompLauncher edits this flat file, including before the very first run.
            # It has no legacy version or internal_res_set flag. Honour even an explicit Native.
            if self._local and "internal_res" in self._local:
                self["internal_res_set"] = True
            self["out"] = ""
        elif not isinstance(version, int) or version < 1:
            # A launcher.json of 1.1.3 or older stores every default, so its "on" / "native" were not chosen:
            # Stage blur / glow goes Off once (On, chosen in Settings, stays from then on), and only a step
            # other than Native was the player's own choice (Auto on integrated graphics replaces the default).
            self["stage_blur"] = "off"
            self["internal_res_set"] = self["internal_res"] != "native"
        self["settings_version"] = SETTINGS_VERSION
        if not isinstance(self["internal_res_set"], bool):
            self["internal_res_set"] = False
        if not isinstance(self["clock_hint_shown"], bool):
            self["clock_hint_shown"] = False
        if not isinstance(self["controls_hint_shown"], bool):
            self["controls_hint_shown"] = False
        if not isinstance(self["gpu_build_warning"], bool):
            self["gpu_build_warning"] = True
        if isinstance(saved, dict) and "screen_side" not in saved:
            self["screen_side"] = "left" if saved.get("always_left") is True else "dealt"
        if not isinstance(self["screen_side"], str) or self["screen_side"] not in SCREEN_SIDES:
            self["screen_side"] = "dealt"
        # Keep the legacy setting useful to launchers predating the three-way choice.
        self["always_left"] = self["screen_side"] == "left"
        if not isinstance(self["auto_spectate"], bool):
            self["auto_spectate"] = False
        if not isinstance(self["auto_watch_table"], bool):
            self["auto_watch_table"] = True
        if not isinstance(self["vsync"], str) or self["vsync"] not in VSYNC_MODES:
            self["vsync"] = "on"
        if not isinstance(self["power_saving"], str) or self["power_saving"] not in POWER_SAVING:
            self["power_saving"] = "auto"
        if not isinstance(self["clips"], bool):
            self["clips"] = False
        if not isinstance(self["arcade_t5_stages"], bool):
            self["arcade_t5_stages"] = False
        if not isinstance(self["controller_vibration"], str) or self["controller_vibration"] not in VIBRATION_MODES:
            self["controller_vibration"] = "auto"
        if not isinstance(self["stage_blur"], str) or self["stage_blur"] not in STAGE_BLUR_MODES:
            self["stage_blur"] = "off"
        for key, (_name, _env, modes, default) in GRAPHICS.items():
            if not isinstance(self[key], str) or self[key] not in modes:
                self[key] = default
        if not isinstance(self["online_feel"], str) or self["online_feel"] not in ONLINE_FEELS:
            self["online_feel"] = "balanced"
        if not isinstance(self["net_line"], bool):
            self["net_line"] = False
        if not isinstance(self["training"], str) or self["training"] not in TRAINING_MODES:
            self["training"] = "frames"
        if not isinstance(self["training_pos"], str) or self["training_pos"] not in TRAINING_POS:
            self["training_pos"] = "top"
        if not isinstance(self["vs_overlay"], bool):
            self["vs_overlay"] = False
        if not isinstance(self["practice"], bool):
            self["practice"] = True
        if not isinstance(self["practice_dummy"], str) or self["practice_dummy"] not in PRACTICE_DUMMY:
            self["practice_dummy"] = "game"
        if not isinstance(self["practice_wakeup"], str) or self["practice_wakeup"] not in PRACTICE_WAKEUP:
            self["practice_wakeup"] = "game"
        if not isinstance(self["replay_dir"], str):
            self["replay_dir"] = ""
        if self["notify_sound"] not in MATCH_SOUNDS:
            self["notify_sound"] = "announcer"
        if isinstance(saved, dict) and "notify_sound" not in saved and saved.get("notify_voice") is False:
            self["notify_sound"] = "beep"          # a 1.2.0 test build's "announcer" box left unticked
        self["notify_voice"] = self["notify_sound"] == "announcer"
        if not isinstance(self["notify_sound_name"], str):
            self["notify_sound_name"] = ""
        if not isinstance(self["notify_challenge_sound"], str) or self["notify_challenge_sound"] not in CHALLENGE_SOUNDS:
            self["notify_challenge_sound"] = "announcer"
        if not isinstance(self["notify_challenge_sound_name"], str):
            self["notify_challenge_sound_name"] = ""
        if self["picture"] == TRUE_43:
            self["picture"] = ARCADE_43      # 1.2.8: "True 4:3" (offline only) became "Arcade 4:3" (everywhere)
        if not isinstance(self["picture"], str) or self["picture"] not in PICTURE_FORMATS:
            self["picture"] = "fit"
        if not isinstance(self["picture_sides"], str) or self["picture_sides"] not in PICTURE_SIDES:
            self["picture_sides"] = "blur"
        if not isinstance(self["display"], str) or self["display"] not in dict(DISPLAY_MODES):
            self["display"] = "window"
        size = window_size(self["window_w"], self["window_h"])
        self["window_w"], self["window_h"] = size or (DEFAULTS["window_w"], DEFAULTS["window_h"])
        # (a setting neither file had yet is not "loaded": the first save puts it into the shared file)
        if self._store is not None:
            self._loaded = {k: v for k, v in settings_sync.shared_part(self).items() if k in self._had}
            if not isinstance(version, int) or version < 1:
                for key in ("stage_blur", "internal_res_set", "settings_version"):
                    self._loaded.pop(key, None)  # what the step above decided is saved for both launchers

    @property
    def install_id(self):
        return settings_sync.install_id(os.path.dirname(os.path.abspath(self.path)))

    def _sync_load(self, saved):
        """launcher.json's object (None: there is none) with the shared settings as the per-user file has them."""
        store = self._store
        self._had = frozenset(saved or ())
        if store is None:
            return saved
        try:
            result = settings_sync.sync(store, self.install_id, saved, self.path)
        except Exception as e:  # noqa: BLE001 -- the shared file must never keep the launcher from starting
            log(f"settings: shared file not used ({type(e).__name__}: {e})")
            self._store = None
            return saved
        self._sync_log()
        if not result.values:
            return saved
        merged = dict(saved or {})
        merged.update({k: v for k, v in result.values.items() if k in DEFAULTS})
        self._had = frozenset(merged)
        if recomp_data() and saved:
            # A restore to a new install or two writes with the same timestamp must not
            # let an older mirror override the file RecompLauncher just edited.
            for key in ("internal_res", "display", "stage_blur", "power_saving", "language"):
                if key in saved and merged.get(key) != saved[key]:
                    merged[key] = saved[key]
                    self._had = self._had.difference((key,))
        return merged

    def _sync_log(self):
        notes, self._store.notes[:] = list(self._store.notes), []
        for note in notes:
            log(note)

    def _sync_save(self, written):
        """After launcher.json was written (or not): put what changed since the start into the shared file."""
        store = self._store
        now = settings_sync.shared_part(self)
        changes = {k: v for k, v in now.items() if k not in self._loaded or self._loaded[k] != v}
        try:
            if settings_sync.save(store, self.install_id, changes, self._local, self.path, now if written else None):
                self._loaded = now
            self._sync_log()
        except Exception as e:  # noqa: BLE001
            log(f"settings: shared file not written ({type(e).__name__}: {e})")

    def save(self):
        side = self.get("screen_side", "dealt")
        self["screen_side"] = side if isinstance(side, str) and side in SCREEN_SIDES else "dealt"
        self["always_left"] = self["screen_side"] == "left"
        self["notify_voice"] = self.get("notify_sound", "announcer") == "announcer"    # (for an older launcher)
        temporary = None
        written = False
        try:
            # Never truncate the only settings copy before its replacement is complete.
            # A sibling file keeps the final rename on the same filesystem.
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                             prefix=".launcher-settings-", suffix=".tmp",
                                             dir=os.path.dirname(os.path.abspath(self.path))) as f:
                temporary = f.name
                json.dump(dict(self), f, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, self.path)
            written = True
        except OSError:
            pass
        finally:
            if temporary is not None:
                try:
                    os.remove(temporary)
                except OSError:
                    pass
        if getattr(self, "_store", None) is not None:
            self._sync_save(written)

    @property
    def settings_dir(self):
        """The folder of launcher.json (the player's own match sound is copied here: notify.CUSTOM_WAV_NAME)."""
        return os.path.dirname(os.path.abspath(self.path))

    @property
    def out_dir(self):
        return os.path.abspath(self["out"] or os.path.join(ROOT, "native"))

    @property
    def default_replay_dir(self):
        return os.path.join(self.out_dir, "replays")

    def replay_dir_status(self):
        """(effective folder, warning), shared by recording, browsing, playback and reports.

        A disconnected drive must not be silently recreated. Keep the custom preference so reconnecting
        it restores that folder; only the default may be created. A real write probe catches Windows ACLs
        (os.access alone can claim a read-only folder is writable). No replay is touched here.
        """
        default = self.default_replay_dir
        selected = self.get("replay_dir") or ""
        warning = ""
        if selected:
            try:
                settings_folder = os.path.dirname(os.path.abspath(self.path))
                folder = os.path.abspath(os.path.join(settings_folder, selected))
                if writable_location(folder) and _replay_folder_writable(folder):
                    return folder, ""
            except (OSError, ValueError):
                pass
            warning = t("Replay folder {folder} is missing or is not writable. Using the default folder: {default}.",
                        folder=selected, default=default)
        try:
            os.makedirs(default, exist_ok=True)
            writable = _replay_folder_writable(default)
        except (OSError, ValueError):
            writable = False
        if not writable:
            warning = (warning + "\n" if warning else "") + t(
                "The default replay folder {folder} is not writable. Replays cannot be saved there.", folder=default)
        return default, warning

    @property
    def replay_dir(self):
        return self.replay_dir_status()[0]

    def internal_res_choice(self, integrated=None):
        """The Internal resolution the game gets: the step the player chose in Settings, else Auto on integrated
        graphics (integrated True / False; None: as the newest game log says, last_gpu) and Native elsewhere --
        a built-in GPU busy above Auto's step slows the processor too (igpu_res_better)."""
        if self["internal_res_set"]:
            return self["internal_res"]
        if integrated is None:
            gpu = last_gpu(self.out_dir)
            integrated = bool(gpu and gpu[1])
        return "auto" if integrated else "native"

    def env_overrides(self, program=None):
        env = {}
        if self["nickname"].strip():
            env["PS3_NICKNAME"] = self["nickname"].strip()[:16]
        if self["mute"]:
            env["PS3_NO_AUDIO"] = "1"
        if self["background"]:
            env["PS3_WINDOW_BACKGROUND"] = "1"
        res = self.internal_res_choice()
        if res in INTERNAL_RES and res != "native":
            env["PS3_INTERNAL_RES"] = res
        if self["vsync"] == "off":
            env["PS3_VSYNC"] = "0"
        # Auto goes to the game as PS3_LAPTOP=auto (the game decides): a PS3_LAPTOP left in Windows' environment
        # must not overrule the choice made here (1.1.2: a player's logs said "PS3_LAPTOP=0" with Auto chosen).
        # Extra settings still win over it (power_saving_override says so in Settings).
        env["PS3_LAPTOP"] = {"on": "1", "off": "0"}.get(self["power_saving"], "auto")
        if self["stage_blur"] == "off":
            env["PS3_STAGE_BLUR"] = "0"
        if self["picture"] in PICTURE_FORMATS and self["picture"] != "fit":
            env["PS3_PICTURE"] = self["picture"]
        if self["picture"] in PICTURE_43:
            # what fills a wider screen beside the 4:3 picture; always sent with a 4:3 format, so that a
            # PS3_PICTURE_SIDES left in Windows' environment does not overrule the choice made here
            env["PS3_PICTURE_SIDES"] = self["picture_sides"] if self["picture_sides"] in PICTURE_SIDES else "blur"
        for key, (_name, var, _modes, _default) in GRAPHICS.items():
            if self[key] == "off":
                env[var] = "0"
        if self["display"] == "borderless":
            # the game's own borderless fullscreen (Alt+Enter/F11 toggle it, Esc leaves it first,
            # it follows the monitor), not a restyled window from outside
            env["PS3_FULLSCREEN"] = "1"
        if self["input_delay"] in INPUT_DELAYS:
            env["T5_RB_NET_DELAY"] = self["input_delay"]
        env["T5_RB_NET_FEEL"] = self["online_feel"] if self["online_feel"] in ONLINE_FEELS else "balanced"
        if self["net_line"]:
            env["T5_NET_LINE"] = "1"
        # what a rollback costs on this PC, measured in its online matches and kept for the next game (the host adds
        # a frame of delay when the slower PC cannot re-simulate the expected depth: docs/NETPLAY.md "Online feel")
        env["T5_RB_COST_FILE"] = os.path.join(self.out_dir, "rb_cost.txt")
        if self["replays"]:
            # every online session is recorded (src/netplay/replay.cpp); offline games and a replay being
            # watched record nothing
            if not self["replay_names"]:
                env["T5_REPLAY_NAMES"] = "0"
        if self["training"] in TRAINING_MODES:
            env["T5_TRAINING"] = self["training"]
            if self["training"] != "off":
                if self["training_all"]:
                    env["T5_TRAINING_ALL"] = "1"
                if self["training_online"]:
                    env["T5_TRAINING_ONLINE"] = "1"
                env["T5_TRAINING_POS"] = self["training_pos"] if self["training_pos"] in TRAINING_POS else "top"
                env["T5_TRAINING_LANG"] = i18n.resolve(self["language"]) if I18N else "en"
        # The input display in offline Versus (docs/TRAINING.md "Offline Versus"): its own setting, off by
        # default; the game never shows it online, in a replay or while spectating, whatever this says.
        if self["vs_overlay"]:
            env["T5_VS_OVERLAY"] = "1"
            env.setdefault("T5_TRAINING_POS", self["training_pos"] if self["training_pos"] in TRAINING_POS else "top")
        # Practice tools (docs/TRAINING.md "Practice tools"): offline Practice only -- the game never uses
        # them online, in a replay or while spectating, whatever this says.
        env["T5_PRACTICE"] = "1" if self["practice"] else "0"
        if self["practice"]:
            env["T5_PRACTICE_DUMMY"] = self["practice_dummy"] if self["practice_dummy"] in PRACTICE_DUMMY else "game"
            env["T5_PRACTICE_WAKEUP"] = self["practice_wakeup"] if self["practice_wakeup"] in PRACTICE_WAKEUP else "game"
            # the practice menu's settings and the recordings per character (1.2.1)
            env["T5_PRACTICE_DIR"] = os.path.join(self.out_dir, "practice")
            env.setdefault("T5_TRAINING_LANG", i18n.resolve(self["language"]) if I18N else "en")
        # Explicit dealt also clears a previous side in the persistent online game.
        side = self.get("screen_side", "dealt")
        env["T5_SCREEN_SIDE"] = side if isinstance(side, str) and side in SCREEN_SIDES else "dealt"
        if side == "left":
            env["T5_ALWAYS_LEFT"] = "1"
        # Unlocks count offline only: a game started for online play answers as a fresh save does,
        # whatever it is given (both PCs must build the same select screens and stage lists); online, Jinpachi
        # and the random cell come with the match kind instead (T5_NET_UNLOCKS from the lobby's match event).
        # Offline only (the game reads it only without netplay; start() drops it for online games): START in the
        # after-round parts (src/netplay/no_pause.h OfflineSkip). Online the agreed match rule does it.
        if self["auto_skip_offline"]:
            env["T5_AUTO_SKIP_OFFLINE"] = "1"
        if self["unlock_stages"]:
            env["T5_UNLOCK_STAGES"] = "1"
        if self["arcade_t5_stages"]:
            env["T5_ARCADE_T5_STAGES"] = "1"
        if self["unlock_jinpachi"]:
            env["T5_UNLOCK_JINPACHI"] = "1"
        if self["unlock_items"]:
            env["T5_UNLOCK_ITEMS"] = "1"
        for line in self["extra_env"].splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_set(env, k.strip(), v.strip())
        if recomp_data():
            env["PS3_CONTROLS"] = os.path.join(self.out_dir, "controls.ini")
            env["PS3_CLIPS_DIR"] = os.path.join(recomp_data(), "clips")
            env["T5_PRACTICE_DIR"] = os.path.join(self.out_dir, "practice")
            env["T5_RB_COST_FILE"] = os.path.join(self.out_dir, "rb_cost.txt")
            for key in ("PS3_SAVEDATA_DIR", "PS3_HDD0_ROOT", "PS3_VFS_ROOT"):
                env.pop(key, None)  # run_game supplies the built game's own paths
            _filter_managed_outputs(env, self.out_dir)
        # One folder for recording, the Replays tab and problem reports. Extra settings cannot send
        # recordings somewhere the launcher cannot find; recording Off also removes an old override.
        if self["replays"]:
            env["T5_REPLAY_DIR"] = self.replay_dir
        else:
            env.pop("T5_REPLAY_DIR", None)
        # Capture is opt-in, including when an inherited environment enabled it. Resolve the final
        # power setting after Extra settings; the runtime also gates capture on its own power policy.
        laptop = env.get("PS3_LAPTOP", "auto")
        saving = laptop == "1" or (laptop not in ("0", "1") and self["clips"] and power_saving_auto()[0])
        env["PS3_CLIPS"] = "1" if self["clips"] and not saving else "0"
        env["PS3_CLIPS_SECONDS"] = "30"
        # The explicit choice wins over inherited variables and Extra settings, including Off.
        env_set(env, "PS3_CONTROLLER_VIBRATION", vibration_level(
            self.get("controller_vibration", "auto"), program if program is not None else game_program(self.out_dir)))
        return env


def _replay_folder_writable(folder):
    """Check an existing directory without leaving a probe or changing a replay file."""
    if not os.path.isdir(folder):
        return False
    try:
        fd, probe = tempfile.mkstemp(prefix=".t5-replay-write-", dir=folder)
        try:
            try:
                os.write(fd, b"1")
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            os.remove(probe)
        return True
    except (OSError, ValueError):
        return False


# --------------------------------------------------------------------------- input files

def describe_pkg(path, out_dir=None):
    """(ok, level, text) for the chosen package; level is 'ok', 'warn' or 'error'. `out_dir`: the launcher's output
    folder, whose keys/ps3.keys the look inside the package uses (make_peek_keys)."""
    if not path:
        return False, "error", t("No package chosen.")
    if not os.path.exists(path):
        return False, "error", t("File not found.")
    try:
        cid = build_game.pkg_content_id(path)
    except OSError as e:
        return False, "error", t("Cannot read the file: {error}", error=e)
    size = os.path.getsize(path)
    if cid is None:
        return False, "error", t("This is not a PS3 package (.pkg).")
    # What is inside (PARAM.SFO and the program's header, read from the package in well under a second): a v01.01
    # package names itself like the supported one would, and the build used to blame the .rap for it.
    facts = _package_facts(path, peek_keys_path(out_dir))
    # 1.1.9: the US release (NPUB30009) and the European one (NPEA00019), each version 01.00 (build_game.PROGRAMS)
    if facts and facts["title_id"] in build_game.TITLE_IDS:
        prog = facts["program"]
        # (by the program's own content ID first: NPEA00019 is the EU v01.00 game and the EU Online edition)
        want = build_game.program_of(content_id=prog, title_id=facts["title_id"])
        ver = facts["version"]
        if prog in build_game.OTHER_VERSIONS:
            ver = build_game.OTHER_VERSIONS[prog]
        elif facts.get("sfo") is not None and not build_game.sfo_matches(facts["sfo"], want):
            ver = facts["sfo"].get("VERSION", ver) if want.get("sfo") else ver
        else:
            ver = "?"
        if ver not in ("?", want["version"]):
            return False, "error", t("{id}  ({size} bytes) -- version {version} of the game. The port supports only "
                                     "version {supported}; the build will refuse this package.", id=cid,
                                     size=f"{size:,}", version=ver, supported=want["version"])
        if prog and prog not in want["content_ids"]:
            return True, "warn", t("{id}  ({size} bytes) -- its program has content ID {program}, not the supported "
                                   "one ({supported}). The build will most likely refuse it.", id=cid,
                                   size=f"{size:,}", program=prog, supported=want["content_ids"][0])
    prog = build_game.program_of(content_id=cid)
    if prog and prog["key"].startswith("eu_online"):
        return True, "ok", t("{id}  ({size} bytes) -- the European Online edition: it plays offline, and online "
                             "against US and European Online players (1.2.1 crossplay).", id=cid, size=f"{size:,}")
    if prog and not prog["online"]:
        return True, "ok", t("{id}  ({size} bytes) -- the European version 01.00: it plays offline only and cannot go "
                             "online (the European Online edition, version 02.00 or 02.01, can).",
                             id=cid, size=f"{size:,}")
    if prog:
        return True, "ok", t("{id}  ({size} bytes) -- the supported version", id=cid, size=f"{size:,}")
    want = next((p for p in build_game.PROGRAMS.values() if p["title_id"] in cid), None)
    if want:
        return True, "warn", t("{id}  ({size} bytes) -- Tekken 5 DR, but not the supported package ({supported}). "
                               "The build will most likely refuse it.", id=cid, size=f"{size:,}",
                               supported=want["content_ids"][0])
    return True, "warn", t("{id}  ({size} bytes) -- not Tekken 5 DR Online ({title_id}).", id=cid, size=f"{size:,}",
                           title_id=build_game.TITLE_ID)


_FACTS = {}


def _package_facts(path, keys=None):
    """build_game.package_facts(path), once per file (path, size, time) and key file: the Build tab asks on every
    change; a key file made since (make_peek_keys) reads it again."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    if cloud_only(path):
        return None                         # (reading inside it would download 600 MB)
    key = (os.path.abspath(path), st.st_size, st.st_mtime, build_game.peek_key_file(keys))
    if key not in _FACTS:
        try:
            _FACTS[key] = build_game.package_facts(path, keys=keys)
        except (Exception, SystemExit):   # noqa: BLE001 -- a line under the file chooser must never stop the launcher
            _FACTS[key] = None
    return _FACTS[key]


def peek_keys_path(out_dir):
    """<output folder>/keys/ps3.keys: where BUILD GAME's keys step writes the key file (build_game.Paths.keys)."""
    return os.path.join(os.path.abspath(out_dir), "keys", "ps3.keys") if out_dir else None


def peek_needs_keys(out_dir):
    """A release folder before the first build: the look inside the package (the v01.01 warning) needs the key
    file that BUILD GAME's keys step makes. 1.1.5/1.1.6 showed the warning only after that step (GitHub #20/#21)."""
    try:
        return build_game.peek_needs_keys(keys=peek_keys_path(out_dir))
    except Exception:       # noqa: BLE001 -- only a hint under the file chooser
        return False


def make_peek_keys(out_dir, timeout=90):
    """Make <output folder>/keys/ps3.keys the way BUILD GAME's keys step does (tools/make_keys.py: the public PS3
    key data from RPCS3's open-source key_vault.h / key_vault.cpp on github.com, a few KB; the same file the build
    makes and then reuses), so the Build tab can read the chosen package's version before the first build.
    Written to a temporary name and moved into place, so a build started meanwhile never reads half a file.
    -> (ok, detail). Runs in a thread (it waits for the download)."""
    dst = peek_keys_path(out_dir)
    if not dst:
        return False, "no output folder"
    if os.path.isfile(dst):
        return True, "already there"
    tmp = f"{dst}.{os.getpid()}.tmp"
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe") and os.path.exists(os.path.join(os.path.dirname(exe), "python.exe")):
        exe = os.path.join(os.path.dirname(exe), "python.exe")
    cmd = [exe, os.path.join(TOOLS, "make_keys.py"), "--out", tmp]
    src = os.environ.get("T5DR_KEYS_SOURCE")        # (tests: a local copy of the two source files, no download)
    if src:
        cmd += ["--source", src]
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           creationflags=CREATE_NO_WINDOW if IS_WIN else 0)
        if r.returncode != 0 or not os.path.isfile(tmp):
            return False, ((r.stderr or r.stdout or "").strip().splitlines() or [f"exit code {r.returncode}"])[-1]
        if not os.path.isfile(dst):
            os.replace(tmp, dst)
        return True, "made"
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def describe_rap(path, pkg=None):
    if not path:
        return False, "error", t("No license chosen. The .rap is the PSN license of your own purchase (UP0700-NPUB30009_00-...rap): from "
                         "your PS3's exdata folder or the tool you used to back up your own purchase. The game "
                         "cannot be built without your own license.")
    if not os.path.exists(path):
        return False, "error", t("File not found.")
    if os.path.getsize(path) != 16:
        return False, "error", t("Not a PS3 license: a .rap file is exactly 16 bytes.")
    name = os.path.basename(path)
    if any(c in name for c in build_game.ALL_CONTENT_IDS):
        return True, "ok", t("{name} -- matches the supported package", name=name)
    if pkg:
        try:
            cid = build_game.pkg_content_id(pkg)
        except OSError:
            cid = None
        if cid and cid in name:
            return True, "ok", t("{name} -- matches the package", name=name)
    return True, "warn", t("{name} -- the name does not match the package's content ID; it may be the wrong "
                           "license.", name=name)


# Known folders (SHGetKnownFolderPath): Downloads, Desktop and Documents are often not under
# %USERPROFILE% -- OneDrive moves Desktop/Documents to %OneDrive%\Desktop (\Dokumente on a German
# Windows), and anyone can relocate them (Properties > Location, e.g. to D:\).
KNOWN_FOLDERS = {
    "Downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "Desktop": "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}",
    "Documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",
}
# A file that only exists in the cloud (OneDrive "Files On-Demand"): reading it starts a download.
CLOUD_ONLY = 0x00001000 | 0x00040000 | 0x00400000   # OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS


def known_folder(guid):
    """Path of a Windows known folder, or None."""
    if not IS_WIN:
        return None

    class GUID(ctypes.Structure):
        _fields_ = [("d1", ctypes.c_uint32), ("d2", ctypes.c_uint16), ("d3", ctypes.c_uint16),
                    ("d4", ctypes.c_ubyte * 8)]
    g = GUID()
    try:
        if ctypes.oledll.ole32.CLSIDFromString(ctypes.c_wchar_p(guid), ctypes.byref(g)):
            return None
        out = ctypes.c_wchar_p()
        shell32 = ctypes.windll.shell32
        if shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(out)) != 0:
            return None
        try:
            return out.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(out)
    except (OSError, AttributeError):
        return None


def candidate_roots():
    """Where find_candidates() looks: the real Downloads/Desktop/Documents (known folders), the
    plain %USERPROFILE% ones, OneDrive's, and the release folder -- each once."""
    home = os.path.expanduser("~")
    roots = []
    for name, guid in KNOWN_FOLDERS.items():
        roots += [known_folder(guid), os.path.join(home, name)]
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        od = os.environ.get(var)
        if od:
            roots += [os.path.join(od, d) for d in ("Desktop", "Documents", "Dokumente", "Downloads")]
    roots += wine_host_dirs()
    roots.append(ROOT)
    seen, out = set(), []
    for r in roots:
        if r and os.path.isdir(r) and os.path.normcase(os.path.abspath(r)) not in seen:
            seen.add(os.path.normcase(os.path.abspath(r)))
            out.append(r)
    return out


def cloud_only(path):
    """True for a OneDrive (or other cloud) placeholder whose data is not on this PC."""
    try:
        return bool(getattr(os.stat(path), "st_file_attributes", 0) & CLOUD_ONLY)
    except OSError:
        return False


def find_candidates(roots=None):
    """Look in the usual places for a .pkg/.rap pair the player probably wants. Files that are only
    in the cloud are skipped: reading one would download it (a .pkg is 600 MB)."""
    pkgs, raps = [], []
    for r in (roots if roots is not None else candidate_roots()):
        for pat, lst in (("*.pkg", pkgs), ("*.rap", raps)):
            for depth in ("", "*", os.path.join("*", "*")):
                lst.extend(glob.glob(os.path.join(r, depth, pat)))
    # the US package first (it plays online); a European one when there is no US one, with its own license
    good = sorted((p for p in pkgs if not cloud_only(p) and _safe_cid(p) in build_game.ALL_CONTENT_IDS),
                  key=lambda p: _safe_cid(p) not in build_game.CONTENT_IDS)
    want = _safe_cid(good[0]) if good else build_game.CONTENT_ID
    want = (build_game.program_of(content_id=want) or build_game.US_PROGRAM)["content_ids"]
    rap = [r for r in raps if any(c in os.path.basename(r) for c in want) and not cloud_only(r)
           and os.path.getsize(r) == 16]
    return (good[0] if good else None), (rap[0] if rap else None)


# --------------------------------------------------------------------------- the install folder

# Deepest file the build and the game write below the release folder (native\gamedata\dev_hdd0\
# home\00000001\savedata\<folder>\<file>, the clang headers in toolchain\): about 100 characters.
# Windows' classic limit is 260 (MAX_PATH); parts of the runtime keep MAX_PATH buffers (UTF-8 bytes).
PATH_ROOM = 100
MAX_PATH = 260
EXAMPLE_DIR = r"C:\Games\T5DR"


def install_warnings(root=ROOT, out=None):
    """Plain sentences about folder choices that break or slow the build/game (Build tab)."""
    warn = []
    out = out or os.path.join(root, "native")
    for label, path in ((t("This folder"), root), (t("The output folder"), out)):
        n = len(os.path.abspath(path).encode("utf-8"))
        if n + PATH_ROOM > MAX_PATH:
            warn.append(t("{label} has a long path ({bytes} bytes). Windows allows only {max} characters for "
                          "a file path, and the build writes files about {room} characters deeper. Move the "
                          "folder to a short path, for example {example}.", label=label, bytes=n, max=MAX_PATH,
                          room=PATH_ROOM, example=EXAMPLE_DIR))
            break
    norm = os.path.normcase(os.path.abspath(root))
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        od = os.environ.get(var)
        if od and (norm + os.sep).startswith(os.path.normcase(os.path.abspath(od)) + os.sep):
            warn.append(t("This folder is inside OneDrive. OneDrive would upload about 1 GB of game data and can "
                          "lock files while the game is built. Move the folder out of OneDrive, for example to "
                          "{example}.", example=EXAMPLE_DIR))
            break
    pf = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")]
    if any(p and (norm + os.sep).startswith(os.path.normcase(p) + os.sep) for p in pf):
        warn.append(t("This folder is in Program Files, where Windows does not let programs write. "
                      "Move it to a folder of your own, for example {example}.", example=EXAMPLE_DIR))
    elif os.path.isdir(root) and not _writable(root):
        warn.append(t("Windows does not let the launcher write into this folder. Move it to a folder of your "
                      "own, for example {example}.", example=EXAMPLE_DIR))
    missing = prereqs.release_missing(root)
    if missing:
        warn.insert(0, t("This folder is incomplete ({folders} missing). Extract the release zip again with \"Extract "
                         "All\" into a short path such as {example}, then start T5DR Online.exe from there -- not from "
                         "inside the zip.", folders=", ".join(missing), example=prereqs.INCOMPLETE_EXAMPLE))
    if norm.startswith("\\"):
        warn.append(t("This folder is on a network share. Building and playing from there is slow and was "
                      "not tested; copy it to a local drive."))
    return warn


def _writable(d):
    try:
        import tempfile
        with tempfile.TemporaryFile(dir=d):
            pass
        return True
    except OSError:
        return False


def _safe_cid(p):
    try:
        return build_game.pkg_content_id(p)
    except OSError:
        return None


# --------------------------------------------------------------------------- build state

def game_exe(out):
    """The exact t5dr.exe GameRun starts for this build output (run_game.game_command): what a firewall rule
    names (the Online tab's firewall hint, t5lobby.fwcheck)."""
    return os.path.abspath(run_game.game_command(out)[0][0])


_THIS_PC_RUNTIME = []


def this_pc_runtime():
    """'sse41' or 'sse2': the prebuilt runtime BUILD GAME picks on this PC (build_game.runtime_for_this_pc; asked
    once per launcher: on a PC whose Windows does not know SSE4.1 it runs the bundled clang for a moment)."""
    if not _THIS_PC_RUNTIME:
        try:
            _THIS_PC_RUNTIME.append(build_game.runtime_for_this_pc(prereqs.portable_llvm())[0])
        except Exception:   # noqa: BLE001 -- never stop the Play tab over this
            _THIS_PC_RUNTIME.append("sse41")
    return _THIS_PC_RUNTIME[0]


def build_runtime(out):
    """The runtime the build under `out` uses, from its stamp: 'sse41', 'sse2' or None (no stamp / an older build)."""
    try:
        with open(os.path.join(out, "build", "t5dr_build.json")) as f:
            return json.load(f).get("runtime")
    except (OSError, ValueError, AttributeError):
        return None


def game_program(out):
    """The edition installed here; the ELF probe is cached by file version in build_game."""
    return build_game.built_program(os.path.join(out, "game", "EBOOT.elf"))


def vibration_level(choice, program):
    """Resolve Auto only after the game edition is known, preserving EU Online's native vibration."""
    if choice == "auto":
        return "normal" if (program or {}).get("key", "").startswith("eu_online") else "0"
    return {"weak": "weak", "normal": "normal"}.get(choice, "0") if isinstance(choice, str) else "0"


RUNTIME_LOG = {"sse41": "[launcher] runtime: normal (SSE4.1)",
               "sse2": "[launcher] runtime: SSE2 build for processors without SSE4.1 (runtime\\sse2)"}


def game_state(out):
    """What the Play tab shows: dict(built, ok, text, needs_rebuild, elf_sha1)."""
    exe = game_exe(out)     # t5dr.exe; t5dr on macOS
    elf = os.path.join(out, "game", "EBOOT.elf")
    stamp = os.path.join(out, "build", "t5dr_build.json")
    st = dict(built=False, ok=False, needs_rebuild=False, elf_sha1=None, text="")
    if not os.path.exists(exe):
        st["text"] = t("The game is not built yet. Open the Build tab, choose your .pkg and .rap, press BUILD GAME.")
        return st
    st["built"] = True
    if not os.path.exists(elf):
        st["text"] = t("t5dr.exe is there but the game data is missing. Build again.")
        return st
    h = build_game.sha1(elf)
    st["elf_sha1"] = h
    prog = build_game.PROGRAMS.get(h)          # 1.1.9: the US or the European program
    if prog is None:
        st["text"] = t("The decrypted program has SHA-1 {sha}..., not the supported version. "
                       "Build again from the supported package.", sha=h[:12])
        return st
    info = {}
    try:
        with open(stamp) as f:
            info = json.load(f)
    except (OSError, ValueError):
        pass
    if not os.path.exists(stamp):       # the build writes it last: the first build was stopped on the way
        st["needs_rebuild"] = True
        st["text"] = t("The last build was not finished. Click BUILD GAME: it continues with what is already there.")
        return st
    if info.get("code_id") != build_game.code_id():
        st["needs_rebuild"] = True
        st["text"] = t("Build the game once (about 2 minutes): this version of the launcher changes the game code. "
                       "Click BUILD GAME. Your unpacked game and saves are kept; only the code is translated and "
                       "compiled again.")
        return st
    want = this_pc_runtime() if build_game.prebuilt_host_sse2() else None
    if want and info.get("runtime", "sse41") != want:
        # the release carries two runtimes (build_game.choose_runtime); this build has the other one
        st["needs_rebuild"] = True
        st["text"] = (t("This processor has no SSE4.1, and the game here was built for one that has it. Click BUILD "
                        "GAME: it builds the version for this processor. Your saves are kept.") if want == "sse2" else
                      t("The game here was built for processors without SSE4.1; this one has it. Click BUILD GAME "
                        "for the faster version. Your saves are kept."))
        return st
    st["ok"] = True
    when = info.get("built", "?").replace("T", " ")
    st["text"] = t("Ready: {title_id} v{version}, program SHA-1 {sha}... verified, built {when}.",
                   title_id=prog["title_id"], version=prog["version"], sha=h[:12], when=when)
    return st


# --------------------------------------------------------------------------- build process

STEP_TITLES = {          # English; t(STEP_TITLES[step]) where it is shown
    "deps": N_("Recompiler"), "keys": N_("Key data"), "decrypt": N_("Check & decrypt"), "unpack": N_("Unpack"),
    "vfs": N_("Game files"), "lift": N_("Translate code"), "spu": N_("Sound core"), "compile": N_("Compile"),
    "shaders": N_("Shaders"),     # 1.1.5: tools/shader_warmup.py (build_game.py --warmup)
}
# Rough share of the total time per step (measured on a 16-core PC; see docs/RELEASE.md).
STEP_WEIGHT = {"deps": 1, "keys": 1, "decrypt": 2, "unpack": 12, "vfs": 1, "lift": 40, "spu": 8, "compile": 35,
               "shaders": 10}
RE_STEP = re.compile(r"^\[(\w+)\]\s*$")
RE_NINJA = re.compile(r"^\[(\d+)/(\d+)\]")
RE_FUNCS = re.compile(r"(\d+)/(\d+) functions")
RE_WARMUP = re.compile(r"^\[warmup\] fight (\d+) of (\d+)")
# The lift step printed nothing for this long: the Build tab says so. The lifter itself prints at least every ~30 s
# while it works (ps3recomp patch 0048: "... still lifting: 3 chunks left, elapsed 1.5m").
LIFT_QUIET_S = 180
# Any step that printed nothing for this long (seconds) gets a hint naming it and the program it started last (GitHub
# #27: a BUILD GAME seemed stuck all night). Generous: the compile step prints when a file is done, and the slowest
# file takes 1-2 minutes on a slow PC (tools/build_game_dll.py); the unpack prints every 64 MB (patch 0074).
QUIET_S = {"deps": 300, "keys": 120, "decrypt": 120, "unpack": 180, "vfs": 120, "lift": LIFT_QUIET_S, "spu": 300,
           "compile": 600, "shaders": 300}     # (the warm-up prints a line per fight, ~10 s each)
RE_TOKEN = re.compile(r'"[^"]*"|\S+')


def build_line_events(step, line):
    """What one line of build_game.py's output means for the Build tab: (the step it belongs to, [events])."""
    events = [("line", line)]
    m = RE_STEP.match(line)
    if m and m.group(1) in STEP_TITLES:
        step = m.group(1)
        events.append(("step", step))
    elif line.strip().startswith("already done") or "nothing to fetch" in line:
        events.append(("skip", step))
    elif line.startswith("ERROR:"):
        events.append(("error", line[6:].strip()))
    elif step == "compile" and RE_NINJA.match(line):
        n, d = map(int, RE_NINJA.match(line).groups())
        events.append(("sub", n / max(d, 1)))
    elif step == "shaders" and RE_WARMUP.match(line):
        n, d = map(int, RE_WARMUP.match(line).groups())
        events.append(("sub", (n - 1) / max(d, 1)))
    elif step == "lift" and RE_FUNCS.search(line):
        n, d = map(int, RE_FUNCS.search(line).groups())
        # the lifter reports twice (translate, then write): weight 70/30. Its other lines (the heartbeat, notices
        # about a stopped worker) never contain "<n>/<m> functions", so they leave the percentage alone.
        frac = n / max(d, 1)
        events.append(("sub", 0.7 * frac if "lifted" in line else 0.7 + 0.3 * frac))
    return step, events


def lift_quiet_hint(step, quiet_s):
    """The Build tab's hint once the translation step has printed nothing for LIFT_QUIET_S seconds, else None."""
    if step != "lift" or quiet_s < LIFT_QUIET_S:
        return None
    return t("The translation step has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
             "working. If nothing changes, close other programs, press Cancel and then BUILD GAME again; build.log "
             "has the details.", minutes=int(quiet_s // 60))


def started_tool(line):
    """The program a "  > <command>" line of build_game.py starts (the script for a Python tool), else None."""
    if not line.startswith("  > "):
        return None
    words = [w.strip('"') for w in RE_TOKEN.findall(line[4:])]
    for w in words:
        if w.lower().endswith((".py", ".pyw")):
            return os.path.basename(w)
    return os.path.basename(words[0]) if words else None


def step_title(step):
    """t(STEP_TITLES[step]) with the texts written out (tests/test_i18n.py keeps t(variable) out of this file)."""
    return {"deps": t("Recompiler"), "keys": t("Key data"), "decrypt": t("Check & decrypt"), "unpack": t("Unpack"),
            "vfs": t("Game files"), "lift": t("Translate code"), "spu": t("Sound core"),
            "compile": t("Compile"), "shaders": t("Shaders")}.get(step, step)


def step_quiet_hint(step, quiet_s, tool=None):
    """The Build tab's hint once a step has printed nothing for QUIET_S[step] seconds, else None. The translation
    step keeps its own words (lift_quiet_hint)."""
    if step == "lift":
        hint = lift_quiet_hint(step, quiet_s)
    elif step in QUIET_S and quiet_s >= QUIET_S[step]:
        hint = t("The step \"{title}\" has printed nothing for {minutes} minutes. On a slow or busy PC it may still be "
                 "working. If nothing changes, press Cancel and then BUILD GAME again; build.log has the details.",
                 title=step_title(step), minutes=int(quiet_s // 60))
    else:
        return None
    if hint and tool:
        hint += " " + t("Last program started: {tool}.", tool=tool)
    return hint


# The compile step's progress for the Build tab and the status bar (1.2.4: a player with 3-4 GB free memory saw only
# "Building..." for 5-6 minutes -- 24 files, 3 at a time, 18-51 s each -- and sent two problem reports thinking it was
# stuck). tools/build_game_dll.py prints "jobs: N -- <why>", "compiling N files with <compiler> (N jobs)" and one
# "[k/n] <file>: <seconds> s" line per finished file; the developer build (CMake + Ninja) prints only "[k/n] ...".
RE_COMPILE_START = re.compile(r"^compiling (\d+) files with .*\((\d+) jobs\)\s*$")
RE_JOBS_LOW = re.compile(r"^jobs: (\d+) -- .*\bonly (\d+(?:\.\d+)?) GB free memory")


def _log_line(msg):
    """launcher.log, for code where the name `log` is a build.log file."""
    log(msg)


def gb_text(value):
    """1 decimal, with the language's decimal mark (3.4 / 3,4)."""
    return i18n.num(value, 1) if I18N else f"{value:.1f}"


class CompileProgress:
    """Files compiled so far (k of n) and the time left, estimated from the files done so far. The estimate is made
    when a file finishes and then counts down; build_game_dll.py starts the biggest files first, so it errs long."""

    def __init__(self):
        self.total = 0
        self.done = 0
        self.t0 = None          # when compiling began (the "compiling N files" line, else the step's first line)
        self.t_last = None      # when the last file finished
        self.jobs = None
        self.free_gb = None     # set only when the number of compilers was cut by low free memory

    def feed(self, line, now=None):
        """One line of the compile step's output; True when it changed the progress."""
        now = time.monotonic() if now is None else now
        if self.t0 is None:
            self.t0 = now
        m = RE_JOBS_LOW.match(line)
        if m:
            self.jobs, self.free_gb = int(m.group(1)), float(m.group(2))
            return True
        m = RE_COMPILE_START.match(line)
        if m:
            self.total, self.done, self.t0, self.t_last = int(m.group(1)), 0, now, None
            self.jobs = int(m.group(2))
            return True
        m = RE_NINJA.match(line)
        if m:
            self.done, self.total = map(int, m.groups())
            self.t_last = now
            return True
        return False

    def seconds_left(self, now=None):
        """The estimate, or None before the first file is done."""
        if not self.done or not self.total or self.t_last is None:
            return None
        now = time.monotonic() if now is None else now
        at_last = (self.t_last - self.t0) / self.done * max(0, self.total - self.done)
        return max(0.0, at_last - (now - self.t_last))

    def text(self, now=None):
        """"Compiling: 5 of 24 files done, about 4 min left" (None before the step said how many files)."""
        if not self.total:
            return None
        left = self.seconds_left(now)
        if left is None or self.done >= self.total:
            return t("Compiling: {done} of {total} files done", done=self.done, total=self.total)
        if left < 60:
            return t("Compiling: {done} of {total} files done, less than a minute left", done=self.done,
                     total=self.total)
        return t("Compiling: {done} of {total} files done, about {minutes} min left", done=self.done,
                 total=self.total, minutes=max(1, int(round(left / 60))))

    def memory_note(self):
        """Why it compiles only a few files at a time, when free memory was the reason; else None."""
        if self.free_gb is None or not self.jobs:
            return None
        return t("Compiling {jobs} at a time because only {free} GB of memory are free; closing other programs "
                 "makes it faster.", jobs=self.jobs, free=gb_text(self.free_gb))


ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


def keep_awake(on):
    """While BUILD GAME runs, Windows does not go to sleep (the screen may still turn off): a build left alone on a PC
    that sleeps after 15-30 minutes stopped there until morning. Per thread: the build's reading thread asks."""
    if not IS_WIN:
        return
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))
    except (AttributeError, OSError):
        pass


class BuildRun:
    """Runs tools/build_game.py in the background; events go to `self.events` (a Queue):
       ('line', text) ('step', name) ('skip', name) ('sub', fraction) ('error', text) ('end', code)."""

    def __init__(self, pkg, rap, out, force=False, steps=None, low_priority=False):
        self.out = out
        self.low_priority = low_priority
        self.events = queue.Queue()
        self.proc = None
        self.cancelled = False
        os.makedirs(out, exist_ok=True)
        self.log_path = os.path.join(out, "build.log")
        # OpenRecomp-FGC imports this module using its own portable Python,
        # which does not ship pycryptodome. Build with this install's Python
        # (and its dependencies), falling back for a developer checkout.
        own_python = os.path.join(ROOT, "python", "python.exe")
        python = own_python if os.path.isfile(own_python) else sys.executable
        cmd = [python, os.path.join(TOOLS, "build_game.py"), "--out", out]
        if pkg:
            cmd += ["--pkg", pkg]
        if rap:
            cmd += ["--rap", rap]
        if force:
            cmd.append("--force")
        if steps:
            cmd += ["--steps"] + list(steps)
        # The launcher starts its bounded shader queue after this build has finished.
        self.cmd = cmd
        self.step = None                        # the step build_game.py is in
        self.tool = None                        # the program it started last ("  > ..." lines)
        self.last_output = time.monotonic()     # when it last printed a line
        self._quiet_noted = False               # the quiet hint went to the log view in this quiet stretch
        self._log = None                        # build.log while the build runs
        self._log_lock = threading.Lock()
        self.compile = CompileProgress()        # the compile step's files and time left (compile_text)

    def start(self):
        warmup.close_all(self.out)
        # PYTHONUTF8: the build's tools write their files in UTF-8 on any Windows code page (cp949 broke the lift)
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        if self.cmd[0].lower().endswith("pythonw.exe"):     # tools must not run windowless-python
            exe = os.path.join(os.path.dirname(self.cmd[0]), "python.exe")
            if os.path.exists(exe):
                self.cmd[0] = exe
        self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, env=env, cwd=self.out,
                                     creationflags=(CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP |
                                                    (BELOW_NORMAL_PRIORITY_CLASS if self.low_priority else 0))
                                     if IS_WIN else 0)
        self.last_output = time.monotonic()
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        keep_awake(True)
        try:
            self._read()
        finally:
            keep_awake(False)

    def _read(self):
        with open(self.log_path, "w", encoding="utf-8", errors="replace") as log:
            with self._log_lock:
                log.write(f"# T5DR Online build log, {datetime.datetime.now():%Y-%m-%d %H:%M:%S}, "
                          f"launcher {release_info().get('version')}\n# {' '.join(self.cmd)}\n")
                self._log = log
            for raw in iter(self.proc.stdout.readline, b""):
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                with self._log_lock:
                    log.write(line + "\n")
                    log.flush()
                    self.last_output = time.monotonic()
                    self._quiet_noted = False
                    step = self.step
                    self.step, events = build_line_events(self.step, line)
                    if self.step != step:
                        self.tool = None
                    self.tool = started_tool(line) or self.tool
                    if self.step == "compile":
                        had_note = self.compile.memory_note()
                        self.compile.feed(line)
                        note = self.compile.memory_note()
                        if note and not had_note:
                            # once, after the "jobs:" line: the log view, build.log and launcher.log
                            events.append(("line", "[launcher] " + note))
                            log.write("[launcher] " + note + "\n")
                            log.flush()
                            _log_line(f"build: compiling {self.compile.jobs} at a time, "
                                      f"{self.compile.free_gb:.1f} GB free memory")
                for ev in events:
                    self.events.put(ev)
            code = self.proc.wait()
            with self._log_lock:
                log.write(f"# exit code {code}\n")
                self._log = None
        self.events.put(("end", -1 if self.cancelled else code))

    def quiet_hint(self, now=None):
        """step_quiet_hint() for this build (the Build tab asks on every tick). The first time in a quiet stretch
        it also goes to the log view, build.log and launcher.log as a "[launcher] ..." line."""
        now = time.monotonic() if now is None else now
        with self._log_lock:
            hint = step_quiet_hint(self.step, now - self.last_output, self.tool)
            if hint and not self._quiet_noted:
                self._quiet_noted = True
                line = "[launcher] " + hint
                log(f"build: step {self.step} printed nothing for {round(now - self.last_output)} s"
                    + (f" ({self.tool})" if self.tool else ""))
                self.events.put(("line", line))
                if self._log is not None:
                    try:
                        self._log.write(line + "\n")
                        self._log.flush()
                    except (OSError, ValueError):
                        pass
        return hint

    def compile_text(self, now=None):
        """The compile step's progress and, when low free memory cut the compilers, why it is slow: (text or None,
        note or None). Only while the build is in the compile step."""
        with self._log_lock:
            if self.step != "compile":
                return None, None
            return self.compile.text(now), self.compile.memory_note()

    def cancel(self):
        if self.proc and self.proc.poll() is None:
            self.cancelled = True
            kill_tree(self.proc.pid)

    # tools/shader_warmup.py SKIP_FILE: the warm-up looks for it every quarter of a second
    WARMUP_SKIP = os.path.join("logs", "warmup.skip")

    def skip_warmup(self):
        """The Build tab's Skip warm-up: the shader warm-up ends at once, the build ends as built (exit code 0,
        a working game). True when asked."""
        if not (self.proc and self.proc.poll() is None):
            return False
        path = os.path.join(self.out, self.WARMUP_SKIP)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write("skip\n")
        except OSError:
            return False
        return True


def kill_tree(pid):
    if IS_WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True,
                       creationflags=CREATE_NO_WINDOW)
    else:
        os.kill(pid, 9)


# --------------------------------------------------------------------------- game process

def explain_exit(code, lines, dialogs=(), gpu_adapter=None):
    """One plain sentence for the Play tab when the game ended on its own; None when it closed normally. `dialogs`:
    the game's own message boxes (GameRun.dialogs); one after which the game stops explains the end."""
    text = "\n".join(lines[-80:])
    crashed = "[CRASH]" in text or "[STACKOVERFLOW]" in text
    if code == 7 and not crashed and "the game window was closed: this player leaves the session" in text:
        return None
    if code == 12 or any(gpu_error.device_lost(line) for line in lines):
        # The adapter is normally near the start, long before the bounded crash tail. GameRun keeps it.
        for line in lines:
            gpu_adapter = gpu_error.adapter_name(line) or gpu_adapter
        if gpu_error.is_hd4400(gpu_adapter):
            return t(gpu_error.HD4400_ADVICE, gpu=gpu_adapter)
        return t("The graphics card stopped working for the game (the driver crashed, was reset or updated). "
                 "Start the game again. If it happens again, update the graphics driver.")
    if (code == 13 or "Direct3D 12 not available" in text or "needs a graphics card with Direct3D 12" in text
            or "[rsx] live-draw init FAILED" in text):
        return t("This PC's graphics card or driver cannot run Direct3D 12. Install the newest graphics driver "
                 "from AMD, Intel or NVIDIA.")
    if "[cpu] FATAL" in text:
        if build_game.prebuilt_host_sse2():
            # the normal runtime on a processor without SSE4.1: a build made before, or on another PC
            return t("This processor lacks the SSE4.1 instructions, and the game here was built for one that has "
                     "them. Press BUILD GAME again: it builds the version for this processor.")
        return t("This processor is too old for the game: it lacks the SSE4.1 instructions (processors from "
                 "about 2008 on have them).")
    if code == 14 or "was built for -march=" in text:
        return t("The game was built on a PC with a newer processor (AVX2). Press BUILD GAME to build it again "
                 "for this PC; your saves are kept.")
    if "[game-dll] cannot load" in text:
        return t("t5dr_game.dll could not be loaded (missing or blocked). Press BUILD GAME again, and look in "
                 "the antivirus quarantine.")
    if code == 6 or "STUCK:" in text:
        # docs/DIRECTFIGHT.md "After a session ends": a persistent game that could not get back to
        # character select after a match ends itself; the next match starts a fresh one.
        return t("The game could not get back to character select after the last match and closed itself. "
                 "It starts again for your next match.")
    fatal = [d for d in dialogs if dialog_info(d)[0]]
    if fatal:
        return dialog_message(fatal[-1])
    if code == 0 and not crashed:
        return None
    if crashed:
        return t("The game stopped after a crash (exit code {code}). The game log has the details.", code=code)
    return t("The game stopped (exit code {code}). The game log has the details.", code=code)


# The game's own message boxes (cellMsgDialog). The runtime answers them by itself and only prints their text, between
# a line "[DIALOG] <first line>" and a line of "=" signs; the player saw nothing of it ("The installed game data is
# corrupted. Ending game." left a silent black screen). The launcher shows each one with what to do.
DIALOG_START = "[DIALOG] "
DIALOG_MAX_LINES = 8          # a longer one is cut there (another thread's output in between, a missing end line)


class DialogScan:
    """Feed it the game log line by line; feed() returns the text of a dialog when its last line has come, else None."""

    def __init__(self):
        self.lines = None

    def feed(self, line):
        line = line.rstrip("\r\n")
        if line.startswith(DIALOG_START):
            done = self.finish()                       # (an unfinished one before it ends here)
            self.lines = [line[len(DIALOG_START):]]
            return done
        if self.lines is None:
            return None
        if line.startswith("=====") or line.startswith("[cellMsgDialog]"):
            return self.finish()
        self.lines.append(line)
        return self.finish() if len(self.lines) >= DIALOG_MAX_LINES else None

    def finish(self):
        text = "\n".join(l.strip() for l in (self.lines or []) if l.strip())
        self.lines = None
        return text or None


def dialog_info(text):
    """(fatal: the game stops after it, the sentence for the player) for a dialog the game showed. The texts are the
    US game's own (English); the ones seen in game logs so far have their own advice."""
    low = " ".join((text or "").lower().split())
    if "game data is corrupted" in low:      # "The installed game data is corrupted. Ending game. ..."
        return True, t("Your built game data is probably damaged. Open the Build tab, tick \"Redo every step\" and "
                       "press BUILD GAME. If the message comes back, download the package again: it must be exactly "
                       "{size} bytes.", size=f"{build_game.PKG_SIZE:,}")
    if "unable to save" in low:              # "Unable to save Play Data. Cancel Play Data save?"
        return False, t("The game could not write its save, so progress may be lost. Check that the disk is not full "
                        "and that no antivirus blocks the folder native\\gamedata.")
    if "unable to load" in low:              # "Unable to load Play Data."
        return False, t("The game could not read its save. If it happens every time, click Report a problem.")
    return False, t("If the game does not go on, click Report a problem.")


def dialog_message(text):
    """The Play tab's sentence for a dialog: the game's own words (English, as the game has them) and what to do."""
    return t("The game shows: \"{text}\" {advice}", text=" ".join((text or "").split()), advice=dialog_info(text)[1])


def env_key(name):
    """The one spelling of an environment variable's name in our dicts. Windows' environment ignores the case of
    names (the game's getenv("PS3_VIDEO_ASPECT") also finds "ps3_video_aspect"), so there the name is upper case
    -- what os.environ gives too; elsewhere the case counts and the name stays as it is."""
    return name.upper() if IS_WIN else name


def env_set(env, name, value):
    """env[name] = value with every other spelling of `name` (env_key) taken out first: an Extra settings line
    "ps3_video_aspect=4:3" must be the same variable as PS3_VIDEO_ASPECT for every filter after it
    (review picture-120 P1: the online filter set PS3_VIDEO_ASPECT=None and the lower-case line reached the
    online game)."""
    key = env_key(name)
    if IS_WIN:
        for k in [k for k in env if k != key and k.upper() == key]:
            del env[k]
    env[key] = value
    return env


def canon_env(env):
    """`env` with every name in its env_key spelling; of two spellings of one name the later one wins (dict
    order: a later update() overrides). Changes env in place."""
    if IS_WIN:
        out = {}
        for k, v in env.items():
            out.pop(env_key(k), None)
            out[env_key(k)] = v
        env.clear()
        env.update(out)
    return env


UNLOCK_ENV = ("T5_UNLOCK_STAGES", "T5_UNLOCK_ITEMS", "T5_UNLOCK_JINPACHI")
OFFLINE_ONLY_ENV = ("T5_AUTO_SKIP_OFFLINE",)   # offline settings the game ignores online (dropped there too)
ONLINE_ENV = ("T5_CTL_DIR", "T5_NET_MODE", "T5_FIGHT", "T5_FIGHT_FILE")
ARCADE_BLOCK_ENV = ONLINE_ENV + ("T5_REPLAY_FILE", "T5_REPLAY_LIVE")


def arcade_stages_env(env):
    """Keep the Arcade stage switch out of online games, direct fights and replay viewers, including inherited
    Windows switches. None tells run_game to remove a value from the child's inherited environment."""
    if any(env.get(k, os.environ.get(k)) for k in ARCADE_BLOCK_ENV):
        env["T5_ARCADE_T5_STAGES"] = None
    return env


def is_online_env(env):
    """A game started for online play (the lobby's persistent game, netplay, direct fight)."""
    return any(env.get(k) for k in ONLINE_ENV)


def online_picture_env(env):
    """For a game started for online play (or a replay): the game's own 4:3 mode (PS3_VIDEO_ASPECT=4:3, which
    only Extra settings or Windows' environment can ask for since 1.2.8) changes what the game sets up (its
    display mode, ps3recomp patch 0107), so it is offline only -- online the picture is the middle of the 16:9
    one (picture only), like the "4:3" choice. The launcher's own formats, "Arcade 4:3" included, are picture
    only and go to an online game unchanged. None also takes the switches out of an inherited Windows
    environment (run_game drops None values). Changes env in place."""
    asked = env.get("PS3_VIDEO_ASPECT")
    env["PS3_VIDEO_ASPECT"] = env["PS3_VIDEO_RESOLUTION"] = None
    if asked and not env.get("PS3_PICTURE"):
        env["PS3_PICTURE"] = TRUE_43_ONLINE
    return env


def saves_dir(out_dir):
    """Where the game keeps its saves (the runtime's ./gamedata in the output folder)."""
    return os.path.join(out_dir, "gamedata", "dev_hdd0", "home", "00000001", "savedata")


def offline_costume_save(out_dir):
    """The offline save's system save: the customization of every fighter (SYS-DATA; costume_slots.py copies it)."""
    return os.path.join(saves_dir(out_dir), "NPUB30009-SYSNET", "SYS-DATA")


def online_saves_dir(out_dir):
    """The save folder of games started for online play (PS3_SAVEDATA_DIR; docs/NETPLAY.md "One save for online")."""
    return os.path.join(out_dir, "gamedata-online", "dev_hdd0", "home", "00000001", "savedata")


# patches/ps3recomp/0044 ignores a PS3_SAVEDATA_DIR of this many bytes or more -- and then the online game would read
# and write the player's offline save (./gamedata): its OPTIONS differ from the other PC's fresh save, every frame
# mismatches (docs/NETPLAY.md, run c2). The same folder relative to the game's working directory (the output folder:
# run_game.game_command) is never that long (security review 2).
SAVEDATA_DIR_MAX = 1024 - 64
ONLINE_SAVES_REL = "./gamedata-online/dev_hdd0/home/00000001/savedata"


def online_saves_env(out_dir):
    """The PS3_SAVEDATA_DIR value for an online game in `out_dir`: its absolute folder, or the relative one when the
    absolute one is too long for the runtime."""
    path = online_saves_dir(out_dir)
    return path if len(path.encode("utf-8")) < SAVEDATA_DIR_MAX else ONLINE_SAVES_REL


def backup_saves_once(out_dir, tag):
    """Copy the save folder to <out>/save-backups/<tag>-<time>/ the first time a feature that changes what the
    save keeps is used (free items: what is taken stays in the save). Copying it back undoes it. Only once per
    tag (a marker file); -> the backup folder, or None (nothing to copy, already done, or it failed)."""
    src = saves_dir(out_dir)
    root = os.path.join(out_dir, "save-backups")
    marker = os.path.join(root, f"{tag}.done")
    if os.path.exists(marker) or not os.path.isdir(src) or not os.listdir(src):
        return None
    dst = os.path.join(root, f"{tag}-{datetime.datetime.now():%Y%m%d-%H%M%S}")
    try:
        shutil.copytree(src, dst)
        with open(marker, "w", encoding="utf-8") as f:
            f.write(dst + "\n")
        return dst
    except OSError:
        return None


COSTUME_ONLINE_ENV = ("T5_CTL_DIR", "T5_NET_MODE")


def costume_env(out_dir, env_over):
    """Custom costumes online (docs/DIRECTFIGHT.md "Custom costumes online"): a game started for netplay sends
    its player's customization to the opponent -- the blocks of the player's own save (the system save the
    game loads offline, <out>/gamedata/.../NPUB30009-SYSNET/SYS-DATA), read by the game itself. An online game
    plays on a save of its own, so it is named here. T5_COSTUME_SAVE=0 in the extra environment sends none
    (the opponent then sees the default costumes, as before 1.1.3)."""
    if not any(env_over.get(k) for k in COSTUME_ONLINE_ENV) or "T5_COSTUME_SAVE" in env_over:
        return
    offline = offline_costume_save(out_dir)
    # costume slots (costume_slots.py): the active slot's copy when there is one, else the offline save as before
    env_over["T5_COSTUME_SAVE"] = costume_slots.online_costume_file(out_dir, offline)
    # the online controller setup (shoulder buttons, src/netplay/game_setup.cpp) reads T5_PAD_SETUP_SAVE, else
    # T5_COSTUME_SAVE: a slot's copy must not change it, so it stays on the offline save as before the slots
    if "T5_PAD_SETUP_SAVE" not in env_over:
        env_over["T5_PAD_SETUP_SAVE"] = offline


class GameRun:
    """The running game: its process, log file and the last fps line."""

    PLAYBACK_STOP_WAIT = 0.25

    def __init__(self, out, settings):
        self.out = out
        self.settings = settings
        self.proc = None
        self._playback = False
        self.log_path = None
        self.fps = None
        self.gpu_adapter = None     # selected adapter from this run, retained when it leaves last_lines
        self.last_lines = []
        self.dialogs = []          # the texts of the game's own message boxes, oldest first (DialogScan; the last 20)
        self.dialog_count = 0      # how many it showed in all
        self.started = None
        self._warmup_lease = None

    def start(self, extra_env=None, monitor_point=None):
        if process_owner is None:
            raise FileNotFoundError(2, os.strerror(2), os.path.join(ROOT, "lobby", "t5lobby", "process_owner.py"))
        self.gpu_adapter = None     # never diagnose a new run using the previous run's selected adapter
        self.last_lines = []
        env_over = self.settings.env_overrides()
        if monitor_point and "PS3_WINDOW_MONITOR" not in env_over:
            env_over["PS3_WINDOW_MONITOR"] = "%d,%d" % monitor_point   # open on the launcher's monitor
        env_over.update(extra_env or {})
        canon_env(env_over)    # one spelling per name before the online filters below look for them
        env_set(env_over, "PS3_CONTROLLER_VIBRATION", vibration_level(
            self.settings.get("controller_vibration", "auto"), game_program(self.out)))
        # Persistent online games and spectators can wait minimized before they
        # are shown. Keep their audio pipeline alive, but silence hidden windows.
        # Enforce this after extra settings, including inherited Windows values.
        env_over["PS3_AUDIO_MUTE_HIDDEN"] = "1"
        # run_game removes None values from the inherited environment. Otherwise an old Windows
        # T5_REPLAY_DIR would keep recording even when the launcher checkbox is Off.
        env_over["T5_REPLAY_DIR"] = self.settings.replay_dir if self.settings["replays"] else None
        if is_online_env(env_over):
            for k in UNLOCK_ENV + OFFLINE_ONLY_ENV:   # the game ignores them online anyway; keep its log and reports plain
                env_over.pop(k, None)
            online_picture_env(env_over)
            # An online game keeps a save of its own (patches/ps3recomp/0044): both PCs start from the same
            # fresh save -- the game copies its own OPTIONS (round time, difficulty, ...) and unlocks into the
            # match state -- and the player's offline save is never read or written by it.
            env_over.setdefault("PS3_SAVEDATA_DIR", online_saves_env(self.out))
        elif env_over.get("T5_UNLOCK_ITEMS"):
            backup_saves_once(self.out, "free-items")
        arcade_stages_env(env_over)
        costume_env(self.out, env_over)
        cmd, env, cwd = run_game.game_command(self.out, env_over)
        _filter_managed_outputs(env, cwd)  # also covers inherited values and late game-specific overrides
        # Exclusive DXGI fullscreen may minimize on any focus loss. Online games keep their window
        # across results/rematches, so use borderless even with an inherited exclusive override.
        if (env.get("T5_CTL_DIR") or str(env.get("T5_NET_MODE", "")).lower() in ("host", "join")) and \
                str(env.get("PS3_FULLSCREEN", "")).lower() in ("exclusive", "2"):
            env["PS3_FULLSCREEN"] = "1"
        self._playback = env.get("T5_NET_MODE") == "replay"
        if not os.path.exists(cmd[0]):
            raise FileNotFoundError(t("t5dr.exe is not built yet"))
        logs = os.path.join(self.out, "logs")
        os.makedirs(logs, exist_ok=True)
        for old in sorted(glob.glob(os.path.join(logs, "game-*.log")))[:-9]:
            try:
                os.remove(old)
            except OSError:
                pass
        self.log_path = os.path.join(logs, f"game-{datetime.datetime.now():%Y%m%d-%H%M%S}.log")
        logf = open(self.log_path, "w", encoding="utf-8", errors="replace")
        wine = run_game.under_wine()
        if wine:
            # first line of the game log (and launcher.log): Wine / Proton and the two defaults it gets there
            note = run_game.wine_note(wine, env)
            logf.write(note + "\n")
            logf.flush()
            log(note)
        rt = build_runtime(self.out)
        if rt in RUNTIME_LOG:
            # which prebuilt runtime runs; the SSE2 one also says so itself ("[cpu] runtime: ...")
            logf.write(RUNTIME_LOG[rt] + "\n")
            logf.flush()
        si = None
        if IS_WIN and env_over.get("PS3_WINDOW_BACKGROUND"):
            # Also ask for minimized through STARTUPINFO. On its own this does NOT keep the
            # live-draw window down (measured: it still took the foreground); the runtime
            # must honour PS3_WINDOW_BACKGROUND itself -- patches/ps3recomp/0021.
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 7   # SW_SHOWMINNOACTIVE
        try:
            # Stop the hidden worker and its game before the player's process can start.
            self._warmup_lease = warmup.pause_all(self.out)
            self.proc = process_owner.popen(cmd, env=env, cwd=cwd, stdout=logf, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, startupinfo=si,
                                         creationflags=CREATE_NO_WINDOW if IS_WIN else 0)
        except OSError:
            if self._warmup_lease is not None:
                warmup.resume_all(self._warmup_lease)
                self._warmup_lease = None
            raise
        finally:
            logf.close()
        self.started = time.time()
        threading.Thread(target=self._tail, daemon=True).start()
        if IS_WIN and not env_over.get("PS3_WINDOW_BACKGROUND") and \
                self.settings["display"] not in ("window", "borderless"):
            threading.Thread(target=self._place_window, daemon=True).start()
        return self.proc.pid

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if self.running():
            if self._playback:
                # A replay/spectator is the executable itself (game_command), not a build tree.
                # Kill the captured process handle: taskkill can block the UI indefinitely and
                # delay an incoming match. Keep the handle if the OS has not confirmed its exit.
                try:
                    self.proc.kill()
                    self.proc.wait(timeout=self.PLAYBACK_STOP_WAIT)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            else:
                if IS_WIN and getattr(self.proc, "_t5_job", None) is not None:
                    # Close the captured job rather than invoking taskkill on a
                    # PID; shutdown stays bounded even if the renderer is hung.
                    process_owner.release(self.proc)
                    try:
                        self.proc.wait(timeout=self.PLAYBACK_STOP_WAIT)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                else:
                    kill_tree(self.proc.pid)
        return not self.running()

    def _tail(self):
        try:
            self._read_tail()
        finally:
            # Never restart a hidden game while the real one still runs (including log read failures).
            if not self.running():
                process_owner.release(self.proc)
                warmup.resume_all(self._warmup_lease)
                self._warmup_lease = None

    def _read_tail(self):
        scan = DialogScan()
        with open(self.log_path, encoding="utf-8", errors="replace") as f:
            while True:
                line = f.readline()
                if not line:
                    if not self.running():
                        line = scan.finish()           # a dialog the game's end cut short
                        if line:
                            self.dialogs = (self.dialogs + [line])[-20:]
                            self.dialog_count += 1
                        break
                    time.sleep(0.25)
                    continue
                line = line.rstrip()
                self.gpu_adapter = gpu_error.adapter_name(line) or self.gpu_adapter
                dialog = scan.feed(line)
                if dialog:
                    self.dialogs = (self.dialogs + [dialog])[-20:]
                    self.dialog_count += 1
                if line.startswith("[fps]"):
                    try:
                        self.fps = float(line.split()[1])
                    except (IndexError, ValueError):
                        pass
                self.last_lines = (self.last_lines + [line])[-200:]

    def _place_window(self):
        hwnd = None
        for _ in range(120):                       # the window appears after the runtime boots
            if not self.running():
                return
            hwnd = find_game_window(self.proc.pid)
            if hwnd:
                break
            time.sleep(0.25)
        if hwnd:
            time.sleep(0.5)
            place_window(hwnd, self.settings["display"], (self.settings["window_w"], self.settings["window_h"]))


# --------------------------------------------------------------------------- windows (Win32)

# "Internal resolution", like an emulator's: the size the game draws at (PS3_INTERNAL_RES; the
# runtime's PS3_RES_SCALE and PS3_RENDER_SCALE are aliases). Native is the PS3's 1280 x 720; above
# it the whole picture is drawn larger (sharper on big screens, more work for the graphics card);
# below it only the 3D scene is smaller (the HUD stays sharp), for weak graphics cards. Only the
# picture changes, never the game, so the two players of an online match may choose differently.
# docs/RENDER_PERF.md "Internal resolution".
INTERNAL_RES = {          # key: (English label, t(label) where it is shown; factor)
    "lowest": (N_("Lowest (0.5x)"), 0.5),
    "lower": (N_("Lower (0.75x)"), 0.75),
    "native": (N_("Native (720p)"), 1.0),
    "1080p": (N_("1080p (1.5x)"), 1.5),
    "1440p": (N_("1440p (2x)"), 2.0),
    "4k": (N_("4K (3x)"), 3.0),
    # Patch 0063: the game picks the step that matches its screen, at most 1080p on integrated graphics
    # (PS3_INTERNAL_RES=auto). Since 1.1.4 the default on integrated graphics (Settings.internal_res_choice);
    # Native stays the default elsewhere.
    "auto": (N_("Auto (matches the screen)"), None),
}
INTERNAL_RES_LABELS = {k: v[0] for k, v in INTERNAL_RES.items()}
INTERNAL_RES_STEPS = [k for k, v in INTERNAL_RES.items() if v[1]]     # the fixed steps (not auto)
OLD_RENDER_SCALES = {"1": "native", "0.75": "lower", "0.5": "lowest"}

# Short hint per step: what it costs, in pixels the graphics card draws relative to Native (what
# decides on a weak card; a fast card also has a fixed cost per frame, so an RTX 3090 needs only
# ~1.3x / 1.7x / 3x Native's GPU time for 1080p / 1440p / 4K: docs/RENDER_PERF.md "Internal resolution").
INTERNAL_RES_HINTS = {   # English; t(hint) where it is shown
    "lowest": N_("The 3D scene at half size (a quarter of its pixels); HUD and text stay sharp. "
                 "For integrated graphics and old laptops."),
    "lower": N_("The 3D scene at 3/4 size (about half of its pixels); HUD and text stay sharp. "
                "For weak graphics cards."),
    "native": N_("The PS3's 1280 x 720. Light on any graphics card; the picture is scaled to your window."),
    "1080p": N_("1920 x 1080: 2.25x the pixels of Native. Sharp on Full HD screens. "
                "If fights drop below 60 fps, go one step down."),
    "1440p": N_("2560 x 1440: 4x the pixels of Native. For strong graphics cards. "
                "If fights drop below 60 fps, go one step down."),
    "4k": N_("3840 x 2160: 9x the pixels of Native. For very strong graphics cards "
             "(an RTX 3090 needs 1-2 ms of a 16.7 ms frame). If fights drop below 60 fps, go one step down."),
    "auto": N_("The game picks the step that matches your screen when it starts, at most 1080p on integrated "
               "graphics (they share the processor's memory and power)."),
}


# VSync: how a finished picture reaches the screen. On (default): at the monitor's next refresh,
# no tearing (on a 59/60 Hz monitor the game follows the monitor's refresh: the display lock).
# Off: PS3_VSYNC=0, shown at once (tearing allowed): the lowest latency. The game's speed never
# changes: its frames are started by the runtime's own 59.94 Hz vblank clock (QPC), never by the
# present, so Off cannot make it run faster than 60. There is no frame rate choice: the game's
# simulation is tied to 60 frames per second, like on the PS3. Only the picture changes, so the
# two players of an online match may choose differently. The game's clock: docs/TROUBLESHOOTING.md
# "High refresh rate"; the runtime's switch: rsx_live_draw.c "PC display" (PS3_VSYNC=0).
VSYNC_MODES = {          # English; t(label) where it is shown
    "on": N_("On (smooth, default)"),
    "off": N_("Off (lowest latency, may tear)"),
}

VIBRATION_MODES = {"auto": N_("Auto"), "off": N_("Off"), "weak": N_("Weak"), "normal": N_("Normal")}

# Power saving (PS3_LAPTOP, ps3recomp patch 0047, docs/RENDER_PERF.md "Laptops, handhelds and 8-core APUs"): the
# same game at the same 60 fps with less CPU around it -- no spinning waits, fewer worker threads --
# so a laptop's or handheld's processor stays under its heat and power limit and keeps its clock
# (on an APU the CPU and the graphics share one power budget). Auto: the game turns it on when the
# PC has a battery, battery saver or the "Power saver" plan is on, the processor is a mobile one,
# or it renders on integrated graphics. Only timing around the game changes, never the game, so
# the two players of an online match may choose differently.
POWER_SAVING = {         # English; t(label) where it is shown
    "auto": N_("Auto (laptops, handhelds, integrated graphics)"),
    "on": N_("On"),
    "off": N_("Off"),
}
# The same rule as the runtime's hs_mobile_cpu_name (host_sched.c): a model number with a mobile
# suffix (7840U, 6800H, 8845HS, 7945HX, 7700HQ, 1165G7, 1260P, 8100Y, Core Ultra 155H / 258V),
# Ryzen Z1/Z2 (handhelds) and Ryzen AI, N100-style parts.
MOBILE_CPU = re.compile(r"\b\d{3,5}(?:U|H|HS|HX|HQ|HK|HL|Y|P|V|G1|G4|G7)\b|Ryzen (?:Z\d|AI)\b|\bN\d{3,4}\b")
POWER_SAVER_PLAN = "a1841308-3541-4fab-bc81-f71556f20b4a"


def system_power_status():
    """(ac: True/False/None, battery_percent or None, has_battery, battery_saver) from Windows."""
    if not IS_WIN:
        return None, None, False, False

    class SPS(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    s = SPS()
    try:
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
            return None, None, False, False
    except (OSError, AttributeError):
        return None, None, False, False
    has = s.BatteryFlag not in (128, 255)
    ac = {0: False, 1: True}.get(s.ACLineStatus)
    return ac, (s.BatteryLifePercent if has and s.BatteryLifePercent <= 100 else None), has, bool(s.SystemStatusFlag & 1)


def active_power_plan():
    """The active power plan's GUID (lower case) from the registry, or ''."""
    if not IS_WIN:
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes") as k:
            return str(winreg.QueryValueEx(k, "ActivePowerScheme")[0]).lower()
    except OSError:
        return ""


def cpu_name():
    if not IS_WIN:
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return " ".join(str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).split())
    except OSError:
        return ""


def power_saving_auto(status=None, plan=None, cpu=None):
    """(on, reason) for 'Auto' on this PC, as far as the launcher can tell before the game runs (the
    game decides the same way and also turns it on when it finds integrated graphics). reason is an
    English text for t()."""
    ac, _pct, has_battery, saver = status if status is not None else system_power_status()
    if has_battery:
        return True, N_("this PC has a battery (laptop or handheld)")
    if saver:
        return True, N_("battery saver is on")
    if (plan if plan is not None else active_power_plan()) == POWER_SAVER_PLAN:
        return True, N_("the Power saver power plan is on")
    if MOBILE_CPU.search(cpu if cpu is not None else cpu_name()):
        return True, N_("a mobile processor")
    return False, None


# On battery with a power setting that holds the processor back, the sound core misses its 5.33 ms tick and the
# sound crackles. Said before Play and Build (t5dr_launcher.pyw battery_notice); the player can go on.
POWER_MODE_EFFICIENCY = "961cc777-2547-4f9d-8174-7d86181b8a7a"       # Windows' "Best power efficiency" power mode
BATTERY_WARNING = N_("Plug in the charger so the sound does not crackle.")


def battery_power_mode():
    """The power mode Windows uses on battery (the overlay scheme's GUID, lower case), or ''."""
    if not IS_WIN:
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes") as k:
            return str(winreg.QueryValueEx(k, "ActiveOverlayDcPowerScheme")[0]).lower()
    except OSError:
        return ""


def battery_warning(status=None, plan=None, mode=None):
    """BATTERY_WARNING (English, for t()) when this PC runs on battery and battery saver, the Power saver plan or
    the "Best power efficiency" power mode holds the processor back; None on AC, on a desktop or when unknown.
    status / plan / mode: a given power source instead of this PC's (tests)."""
    ac, _pct, has_battery, saver = status if status is not None else system_power_status()
    if ac is not False or not has_battery:
        return None
    if saver or (plan if plan is not None else active_power_plan()) == POWER_SAVER_PLAN \
            or (mode if mode is not None else battery_power_mode()) == POWER_MODE_EFFICIENCY:
        return BATTERY_WARNING
    return None


# Stage blur / glow: some stages filter the whole picture -- a soft focus on the misty swamp (stage
# 34) and stages 24, 26 and 28, a glow around the sun on stage 20. On: as the game draws it, at
# every internal resolution like at Native. Off (the default since 1.1.4): PS3_STAGE_BLUR=0, those
# stages sharp and without the glow; the HUD and every other stage stay as they are. Only the
# picture changes, so the two players of an online match may choose differently.
# docs/RENDER_PERF.md "Stage blur and glow".
STAGE_BLUR_MODES = {     # English; t(label) where it is shown
    "on": N_("On"),
    "off": N_("Off (default)"),
}


# Graphics settings for weak graphics cards (ps3recomp patch 0079, docs/RENDER_PERF.md "Graphics settings
# for weak graphics cards"): each switches one costly effect off -- the game still simulates every frame
# the same, only the picture changes, so the two players of an online match may choose differently.
# On is the game's own look and the default; Off sends the variable as 0.
#   Shadows (PS3_SHADOWS=0): the shadow map the game draws from the light each frame is not drawn and
#   not read: no shadows of the fighters and the stage objects; fewer draws to translate too.
#   Effects (PS3_EFFECTS=0): the see-through effects of the 3D scene are not drawn (blended draws that
#   test depth but do not write it): hit sparks, flames, smoke, mist, haze, glows and the waterfalls.
ON_OFF_MODES = {         # English; t(label) where it is shown
    "on": N_("On (default)"),
    "off": N_("Off"),
}
GRAPHICS = {             # setting: (English name, t(name) where it is shown; variable; choices; default)
    "shadows": (N_("Shadows"), "PS3_SHADOWS", ON_OFF_MODES, "on"),
    "effects": (N_("Effects"), "PS3_EFFECTS", ON_OFF_MODES, "on"),
}
GRAPHICS_HINTS = {       # English; t(hint) where it is shown
    "shadows": N_("Off: no shadows of the fighters and the stage. Saves graphics work and some processor time."),
    "effects": N_("Off: no hit sparks or other hit effects (also the EWGF lightning), flames, smoke, mist, glows "
                  "or waterfalls. Saves graphics work (the most on misty stages) and some processor time."),
}

# "Lowest" (Settings -> Graphics): what a weak or old graphics card can do without -- the 3D scene at half
# size, no stage blur / glow, no shadows. Effects stay ON (owner, 1.1.5): the hit sparks and the other hit
# effects show what happens in a fight; Lowest even switches them back on. "Default" puts these settings back:
# Internal resolution as the launcher picks it (Auto on integrated graphics, else Native), stage blur / glow Off
# (the default since 1.1.4), every effect on. The other settings (window, VSync, power saving) stay.
LOWEST_PRESET = {"internal_res": "lowest", "internal_res_set": True, "stage_blur": "off", "shadows": "off",
                 "effects": "on"}
DEFAULT_PRESET = dict({"internal_res": "native", "internal_res_set": False, "stage_blur": "off"},
                      **{key: spec[3] for key, spec in GRAPHICS.items()})


def apply_preset(settings, preset):
    """Put a preset's values into settings (a Settings or dict); -> the keys that changed."""
    changed = [k for k, v in preset.items() if settings.get(k) != v]
    settings.update(preset)
    return changed


def preset_in_use(settings):
    """'lowest', 'old_pc' or 'default' when the graphics settings are exactly that preset's, else None."""
    for name, preset in (("lowest", LOWEST_PRESET), ("old_pc", OLD_PC_PRESET), ("default", DEFAULT_PRESET)):
        if all(settings.get(k) == v for k, v in preset.items() if k != "internal_res_set") and \
                (name != "default" or not settings.get("internal_res_set")):
            return name
    return None


# Old PCs (1.2.1, owner: "weak PC means OLD PC"; docs/WEAK_PC.md "Old PCs"): a processor with 2 cores (an i3-2100 /
# i3-3240 / i5-4210M class: 2-core mode in the game) or a graphics card with D3D12 resource binding tier 1 (the Fermi
# GT 730 and alike, as the newest game log names it) gets the Old PC settings while the graphics are as the launcher
# ships them: the launcher puts the Old PC settings in once (apply_old_pc: at its start, and after a game, when the
# game log first names the card) and says so -- Internal resolution Lowest, no stage blur, no shadows and no effects
# (fewer draws for the processor to translate and for the card to draw; GitHub #12's PC: 24 -> 34 fps with shadows
# and effects off). Settings -> Graphics -> Default puts the normal look back, and it is never put in again
# (old_pc "done"). Picture only: online both players may differ.
OLD_PC_PRESET = {"internal_res": "lowest", "internal_res_set": True, "stage_blur": "off", "shadows": "off",
                 "effects": "off"}
GPU_TIER = re.compile(r"^\[gpu\] adapter: (.+?) \(vendor [0-9A-Fa-f]+, .*?resource binding tier (\d+)")


def physical_cores():
    """This PC's processor cores (not logical processors), or None (problem_report._physical_cores)."""
    try:
        import problem_report
        return problem_report._physical_cores()
    except Exception:       # noqa: BLE001 -- a fact we cannot read is a fact we do not use
        return None


def last_gpu_tier(out_dir, logs=None):
    """(adapter name, resource binding tier) from the newest game log that names them, or None."""
    paths = logs if logs is not None else sorted(glob.glob(os.path.join(out_dir, "logs", "game-*.log")),
                                                 reverse=True)[:5]
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for n, line in enumerate(f):
                    if n > 3000:
                        break
                    m = GPU_TIER.match(line)
                    if m:
                        return m.group(1), int(m.group(2))
        except OSError:
            continue
    return None


def old_pc_reasons(out_dir, cores=None, gpu=None):
    """[(N_ text, values)] why this PC counts as an old PC; [] when it does not. cores / gpu: for tests (gpu =
    (name, tier) or False for none)."""
    out = []
    cores = physical_cores() if cores is None else cores
    if cores and cores <= 2:
        out.append((N_("a processor with {cores} cores"), {"cores": cores}))
    gpu = last_gpu_tier(out_dir) if gpu is None else gpu
    if gpu and gpu[1] <= 1:
        out.append((N_("an old graphics card ({name}: resource binding tier 1)"), {"name": gpu[0]}))
    return out


def apply_old_pc(settings, reasons=None):
    """Once per launcher.json: on an old PC (old_pc_reasons) whose graphics settings are still the defaults, put the
    Old PC settings in (OLD_PC_PRESET). -> the reasons when it did (the caller says so and saves), else None. A PC
    that is not old stays undecided (a game log may name an old card later); graphics already changed: done."""
    if settings.get("old_pc") != "auto":
        return None
    if settings.get("internal_res_set") or preset_in_use(settings) != "default":
        settings["old_pc"] = "done"
        return None
    reasons = old_pc_reasons(settings.out_dir) if reasons is None else reasons
    if not reasons:
        return None
    apply_preset(settings, OLD_PC_PRESET)
    settings["old_pc"] = "done"
    return reasons


def old_pc_text(reasons):
    """The launcher's sentence when it put the Old PC settings in (Settings and the Play tab)."""
    why = ", ".join(t(text, **values) for text, values in reasons)
    return t("This PC looks like an old PC ({why}), so the launcher chose the Old PC settings: Internal resolution "
             "Lowest, no stage blur, no shadows and no effects. Settings -> Graphics -> Default puts the normal look "
             "back.", why=why)


# Training overlay (docs/TRAINING.md): the game draws, over its picture, the last inputs of each
# player with how many frames each was held, and after each exchange the startup of the move and
# the frame advantage (+3, -12). In Practice; the two options widen it to the other offline modes
# and to online matches (there only this PC's own inputs, no frame data). It only reads the game's
# memory, so it never changes a match. F2 in the game switches it for the session.
TRAINING_MODES = {       # English; t(label) where it is shown
    "off": N_("Off"),
    "inputs": N_("Inputs"),
    "frames": N_("Inputs + frame data"),
}
TRAINING_POS = {        # where the training display sits on the picture (T5_TRAINING_POS)
    "top": N_("Top"),
    "bottom": N_("Bottom"),
}

# Practice tools (docs/TRAINING.md "Practice tools"): in Practice, offline only, P1 holds SELECT and
# presses 3 for a position reset (with f / b / df / db: against a wall), 1 / 2 / 4 to record the
# dummy, play it once or in a loop (5 slots, tap up / down), and taps forward / back to change what
# the dummy does. The game type, netplay, replays and spectating are checked by the game itself.
PRACTICE_DUMMY = {       # English; t(label) where it is shown -- the dummy's behaviour at the start
    "game": N_("As set in the game's Practice menu"),
    "block": N_("Blocks after the first hit"),
    # 1.2.4: the game's own guards, so that a wake-up (PRACTICE_WAKEUP) can go with them
    "none": N_("Does not guard"),
    "stand_guard": N_("Guards standing"),
    "crouch_guard": N_("Guards crouching"),
    "guard_all": N_("Guards against all attacks"),
    "auto_guard": N_("Standard auto guard"),
    "crouch": N_("Crouches"),
    "walk": N_("Walks forward and back"),
    "step": N_("Sidesteps"),
    "dash": N_("Dashes in"),
    "backdash": N_("Backdashes"),
    "kbd": N_("Backdash cancels"),
    "wavedash": N_("Wavedashes"),
}
# (1.2.4) what the dummy does when it is knocked down (T5_PRACTICE_WAKEUP): the game's own tech rolls, on top of the
# behaviour above, which it goes back to once it stands (src/training/training_logic.h dummy_setting)
PRACTICE_WAKEUP = {
    "game": PRACTICE_DUMMY["game"],
    "none": N_("No tech roll"),
    "roll_fore": N_("Quick roll (foreground)"),
    "roll_back": N_("Quick roll (background)"),
    "recovery": N_("Quick recovery"),
    "back_roll": N_("Backward roll"),
}
# Settings "Sound when a match is found" (launcher.json "notify_sound"; the keys are t5lobby.notify.MATCH_SOUNDS):
# A found match or tournament set. Challenges and invites have their own choice; other events keep the chime.
MATCH_SOUNDS = {
    "announcer": N_("Announcer (\"Get ready for the next battle\")"),
    "beep": N_("Beep"),
    "custom": N_("Your own WAV file"),
    "off": N_("Off"),
}
MATCH_SOUND_HELP = N_(
    "For a found match or tournament set when you are in another window. The announcer is read "
    "from your own game (after BUILD GAME); without it the beep plays. Your own sound: a WAV file of at most "
    "5 seconds and 2 MB, copied into the launcher's folder.")
CHALLENGE_SOUNDS = {
    "announcer": N_("New challenger (default)"),
    "chime": N_("Chime"),
    "custom": MATCH_SOUNDS["custom"],
    "off": MATCH_SOUNDS["off"],
}
CHALLENGE_SOUND_HELP = N_(
    "For an incoming challenge or invite when you are in another window. The announcer is read "
    "from your own game (after BUILD GAME); without it the chime plays. Your own sound: a WAV file of at most "
    "5 seconds and 2 MB, copied into the launcher's folder.")
# why a chosen WAV file is not used (t5lobby.notify.WAV_*)
MATCH_SOUND_PROBLEMS = {
    "not_wav": N_("That file is not a WAV sound the launcher can play (plain PCM WAV only)."),
    "too_long": N_("That sound is longer than 5 seconds."),
    "too_big": N_("That file is larger than 2 MB."),
    "unreadable": N_("That file could not be read or copied."),
    "missing": N_("Your WAV file is gone."),
}

# Settings and Online share the same variable; this only changes this PC's presentation and local input.
SCREEN_SIDES = {"dealt": N_("As dealt"), "left": N_("Always left"), "right": N_("Always right")}
SCREEN_SIDE_HELP = N_(
    "Casual matches only: show your fighter on the chosen side and swap left/right controls when mirrored. "
    "The mirrored picture also swaps the fighters' arms and legs: a throw with the left arm looks like one with "
    "the right arm, but you still break it with 1. Ranked and Quick matches keep the dealt side. Offline "
    "nothing is mirrored.")
# Kept for older callers embedding the launcher.
ALWAYS_LEFT_HELP = N_(
    "Casual matches only (challenges, friends' invites, rooms): when you are P2, your screen shows the fight mirrored "
    "with you on the left, and your left and right are swapped. Your opponent sees the normal picture. Ranked and "
    "Quick matches stay as they are. Offline: Versus fights show the P2 side.")

PRACTICE_HELP = N_(
    "In Practice, START opens the practice menu: the dummy's behaviour, wake-up and counter-attack, recordings (8 "
    "slots per character, kept for next time), restart position, input delay. Hold SELECT and press: 3 restart; "
    "f+3 / b+3 the dummy against the wall in front of / behind you; df+3 / db+3 you against the wall; d+3 / u+3 "
    "the dummy's wake-up; START remembers the position. 1 records the dummy (you play it), 2 plays once, 4 in a "
    "loop; tap up / down for the slot, forward / back for the behaviour.")


def internal_res_for_screen(width, height):
    """The highest step whose picture fits a screen or window of width x height pixels
    (a suggestion for the player; the game never picks it by itself)."""
    best = "native"
    for key, (_label, f) in INTERNAL_RES.items():
        if f and f > 1.0 and 1280 * f <= width + 8 and 720 * f <= height + 8:
            best = key
    return best


def internal_res_auto(width, height, integrated):
    """The step PS3_INTERNAL_RES=auto picks (ps3recomp patch 0063): the one that matches the screen, at most
    1080p on integrated graphics."""
    step = internal_res_for_screen(width, height)
    if integrated and INTERNAL_RES[step][1] > 1.5:
        step = "1080p"
    return step


# The game log says which graphics chip the game rendered on ("[gpu] adapter: NAME (vendor ..., integrated)",
# patch 0047); the launcher cannot ask the driver itself before the game runs.
GPU_LINE = re.compile(r"^\[gpu\] adapter: (.+?) \(vendor [0-9A-Fa-f]+, .*?\b(integrated|dedicated)\)")


def last_gpu(out_dir, logs=None):
    """(adapter name, integrated) from the newest game log that names its graphics chip, or None."""
    paths = logs if logs is not None else sorted(glob.glob(os.path.join(out_dir, "logs", "game-*.log")),
                                                 reverse=True)[:5]
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for n, line in enumerate(f):
                    if n > 3000:
                        break
                    m = GPU_LINE.match(line)
                    if m:
                        return m.group(1), m.group(2) == "integrated"
        except OSError:
            continue
    return None


def igpu_res_better(key, screen, integrated):
    """On integrated graphics, a step larger than Auto's (the screen's, at most 1080p) keeps the GPU busy, and a
    busy built-in GPU slows the processor too: one power budget, one memory (docs/RENDER_PERF.md "4K on
    integrated graphics"; the 780M player's 4K fights: GPU busy 61 %, processors at 81 % of their clock, not
    GPU-bound). Auto's step to suggest instead (Settings, and the Play tab after every game: igpu_res_text), or
    None. screen None: Auto's at most 1080p."""
    if not integrated or key not in INTERNAL_RES or not INTERNAL_RES[key][1]:
        return None
    auto = internal_res_auto(screen[0], screen[1], True) if screen else "1080p"
    return auto if INTERNAL_RES[key][1] > INTERNAL_RES[auto][1] else None


def igpu_res_text(step, better):
    """The sentence for igpu_res_better's suggestion (Settings, in the warning colour; the Play tab after a game);
    step and better are the steps' labels, already translated (the launcher's t(INTERNAL_RES[key][0]))."""
    return t("{step} on integrated graphics: a busy built-in GPU slows the processor too (they share its power "
             "and memory). For 60 fps choose Auto in Settings -> Internal resolution: {better} here.",
             step=step, better=better)


# [slow-frames] (ps3recomp patches 0047, 0059, 0063) ends with a verdict when a 30 s window was GPU-bound, or the
# integrated graphics were busy enough to slow the processor as well. Patch 0075 made it honest: "GPU-bound: the
# graphics need" (a lower Internal resolution helps: the GPU near 100 % busy above Native, or integrated graphics)
# only then; "GPU-bound: the graphics card needs ... at <step>" (the card itself is the limit at Native or below),
# "CPU and GPU in turn" and "CPU-bound" otherwise -- an i3-3240 with an old GT 730 was told to lower a resolution
# that was already 0.5x (docs/RENDER_PERF.md "2-core mode and slow graphics cards").
SLOW_GPU_BOUND = re.compile(r"^\[slow-frames\].*\| GPU-bound: the graphics need ([0-9.]+) ms a frame")
SLOW_IGPU_BUSY = re.compile(r"^\[slow-frames\].*\| integrated graphics busy ([0-9]+) % of the time")
SLOW_CARD_BOUND = re.compile(r"^\[slow-frames\].*\| GPU-bound: the graphics card needs ([0-9.]+) ms a frame")
SLOW_CPU_BOUND = re.compile(r"^\[slow-frames\].*\| (?:CPU-bound|CPU and GPU in turn): the game needs ([0-9.]+) ms a "
                            r"frame and the render translation ([0-9.]+)")
# Patch 0123: the frames waited for the GPU while it was mostly idle (the driver or the display held them: an old
# GT 730 on a 75 Hz screen read "CPU-bound" before, docs/RENDER_PERF.md "1.2.3: held frames").
SLOW_GPU_HELD = re.compile(r"^\[slow-frames\].*\| GPU held: the frame waits ([0-9.]+) ms for the graphics card")


def speed_hint(lines):
    """One sentence for the Play tab after a game, from its [slow-frames] lines: what was the limit."""
    gpu = igpu = card = cpu = held = 0
    for line in lines:
        if SLOW_GPU_BOUND.match(line):
            gpu += 1
        elif SLOW_IGPU_BUSY.match(line):
            igpu += 1
        elif SLOW_CARD_BOUND.match(line):
            card += 1
        elif SLOW_CPU_BOUND.match(line):
            cpu += 1
        elif SLOW_GPU_HELD.match(line):
            held += 1
    if gpu:
        return t("Fights were slower than 60 fps because of the graphics (GPU-bound): choose a lower "
                 "Internal resolution in Settings.")
    if igpu:
        return t("Fights were slower than 60 fps: the integrated graphics were busy and slowed the processor "
                 "too. A lower Internal resolution in Settings helps.")
    if held and held >= card and held >= cpu:
        return t("Fights were slower than 60 fps: the graphics card waited for its driver or the screen and was mostly idle. Try VSync Off in Settings. A lower Internal resolution does not help.")
    if card and card >= cpu:
        return t("Fights were slower than 60 fps because of the graphics card: it is too slow for this game. "
                 "Internal resolution Lowest helps a little at most.")
    if cpu or card:
        return t("Fights were slower than 60 fps because of the processor: close other programs while you play. "
                 "A lower Internal resolution does not help.")
    return None


# The processors' real clock in a [slow-frames] line (patch 0063: PDH "% Processor Performance", 100 % = the
# processor's normal clock) and the power state after it (host_sched_power_text, the text of the [power] line).
SLOW_CLOCK = re.compile(r"^\[slow-frames\] last [0-9.]+ s: (\d+) frames, (\d+) slow .*?; processors at ([0-9.]+) GHz "
                        r"on average \((\d+) % of their [0-9.]+\) \| ([^|]*)")
CLOCK_HINT_PERCENT = 90       # "well under" the normal clock


def clock_hint(lines):
    """The Play tab's one-time note after a game (settings clock_hint_shown), from its [slow-frames] lines: in the
    30 s windows with late frames (10 or more, 5 % or more of the window over 20.9 ms) on AC power, the processors
    averaged under 90 % of their normal clock -- the 780M player's online fights: 2.26 GHz, 81 % of 2.79, on the
    Balanced plan. A sentence, or None. The launcher changes no Windows setting itself; the player does."""
    ghz = pct = n = 0
    for line in lines:
        m = SLOW_CLOCK.match(line)
        if not m:
            continue
        frames, slow = int(m.group(1)), int(m.group(2))
        if slow < 10 or slow * 20 < frames or not m.group(5).strip().startswith("on AC power"):
            continue
        ghz += float(m.group(3))
        pct += int(m.group(4))
        n += 1
    if not n or pct / n >= CLOCK_HINT_PERCENT:
        return None
    return t("Your processor ran at {ghz} GHz ({percent} % of its normal speed): set Windows power mode to "
             "Best performance.", ghz=i18n.num(ghz / n, 2) if I18N else f"{ghz / n:.2f}", percent=round(pct / n))


def slow_frame_lines(path, limit=64 * 1024 * 1024):
    """The [slow-frames] lines of a game log."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            read = 0
            for line in f:
                read += len(line)
                if read > limit:
                    break
                if line.startswith("[slow-frames]"):
                    out.append(line.rstrip())
    except OSError:
        pass
    return out


# Settings a line of Extra settings overrides (env_overrides applies them last).
SETTING_ENV = {"power_saving": "PS3_LAPTOP", "internal_res": "PS3_INTERNAL_RES", "vsync": "PS3_VSYNC",
               "stage_blur": "PS3_STAGE_BLUR", "picture": "PS3_PICTURE", "picture_sides": "PS3_PICTURE_SIDES", **{key: spec[1] for key, spec in GRAPHICS.items()}}


def extra_env_override(settings, key):
    """'NAME=VALUE' when Extra settings set the variable the setting `key` controls, else None."""
    name = SETTING_ENV.get(key)
    for line in (settings.get("extra_env") or "").splitlines():
        line = line.strip()
        if name and line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if env_key(k.strip()) == env_key(name):
                return f"{name}={v.strip()}"
    return None


def screen_size(point=None):
    """(width, height) in physical pixels of the monitor at point (x, y) -- the game opens on the
    launcher's monitor -- or of the primary monitor; None when unknown."""
    if not IS_WIN:
        return None

    class RECT(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("mon", RECT), ("work", RECT), ("flags", ctypes.c_ulong)]

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    try:
        with _PerMonitorDpi():
            u = ctypes.windll.user32
            u.MonitorFromPoint.restype = ctypes.c_void_p
            u.MonitorFromPoint.argtypes = [POINT, ctypes.c_ulong]
            mon = u.MonitorFromPoint(POINT(*(point or (0, 0))), 1)       # MONITOR_DEFAULTTOPRIMARY
            mi = MONITORINFO()
            mi.cb = ctypes.sizeof(mi)
            if not mon or not u.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi)):
                return None
            return mi.mon.r - mi.mon.l, mi.mon.b - mi.mon.t
    except (AttributeError, OSError):
        return None

# Online input delay (like Tekken 6 Native Online's): frames between a press and the frame it
# takes effect in, on both PCs. Auto follows the ping the game measures (1 frame up to ~60 ms,
# 2 above). A fixed value counts only when both players chose the same; ranked matches use the
# server's value. docs/NETPLAY.md "Input delay".
INPUT_DELAYS = {         # English; t(label) where it is shown
    "auto": N_("Auto (by ping)"),
    "0": "0",
    "1": "1",
    "2": "2",
}
# Online feel (docs/NETPLAY.md "Online feel and rollback capacity"): how Auto weighs input delay against rollbacks,
# T5_RB_NET_FEEL. Both players' choices meet in the middle (two different ones = Balanced).
ONLINE_FEELS = {         # English; t(label) where it is shown
    "responsive": N_("Responsive"),
    "balanced": N_("Balanced"),
    "smooth": N_("Smooth"),
}

DISPLAY_MODES = [        # English; t(label) where it is shown
    ("window", N_("Window, 1280 x 720 (native; larger with Windows display scaling)")),
    ("window1080", N_("Window, 1920 x 1080")),
    ("window1440", N_("Window, 2560 x 1440")),
    ("maximized", N_("Maximized window")),
    ("borderless", N_("Borderless fullscreen (Alt+Enter or F11 switches in the game)")),
    ("custom", N_("Window, my own size:")),
]

# Display "custom" (1.2.0): the size of the window's inside in physical pixels, any shape (a 3:2 or 16:10 laptop
# screen, a part of an ultrawide). Never bigger than the monitor's work area: a larger size is scaled down to fit,
# shape kept. Stored as two whole numbers; window_size() refuses anything else.
CUSTOM_DISPLAY = "custom"
WINDOW_SIZE_MIN = (320, 240)
WINDOW_SIZE_MAX = (7680, 4320)


def window_size(w, h):
    """(w, h) as whole numbers inside WINDOW_SIZE_MIN..MAX, or None for anything else (text, 0, negative,
    fractions, bool, too large). Text '1920' is taken; '1920.5', '', 'abc' are not."""
    out = []
    for v, lo, hi in ((w, WINDOW_SIZE_MIN[0], WINDOW_SIZE_MAX[0]), (h, WINDOW_SIZE_MIN[1], WINDOW_SIZE_MAX[1])):
        if isinstance(v, bool):
            return None
        if isinstance(v, str):
            v = v.strip()
            # ASCII digits only: str.isdigit() also takes a superscript two or Arabic-Indic digits,
            # which int() refuses (review picture-120 P3)
            if not (v.isascii() and v.isdigit()) or len(v) > 6:
                return None
            v = int(v)
        if not isinstance(v, int) or not lo <= v <= hi:
            return None
        out.append(v)
    return tuple(out)


# Picture format (ps3recomp patch 0107, PS3_PICTURE, docs/PICTURE_FORMAT.md): how the game's 16:9 picture fills a
# window of another shape: Whole picture with black bars (default), Fill (no bars, the shape kept, the edges cut
# off: 5 % on each side on 16:10, 8 % on 3:2, the HUD's ends too), Stretch (no bars, everything wider or taller)
# and 4:3 (the middle of the picture in a 4:3 frame, like a 4:3 TV in "zoom"). These change only the picture, so
# the two players of an online match may choose differently. The training overlay is always placed whole inside
# what is visible.
# Arcade 4:3 (ARCADE_43, ps3recomp patch 0134, PS3_PICTURE=arcade): the middle 4:3 of the picture with the game's
# 2D laid out for it -- the fight's life bars, timer, names and rank plates where the arcade machine's 4:3 screen
# has them, menus fitted. Picture only like the others: offline, online, replays and spectating, against any
# other format. It took the place of "True 4:3" (TRUE_43, the game's own 4:3 mode, offline only) in 1.2.8; a
# saved "true43" becomes "arcade" (Settings.validate). The game's own mode is still there for Extra settings
# (PS3_VIDEO_ASPECT=4:3); online_picture_env turns that into the middle-of-the-picture 4:3 (TRUE_43_ONLINE).
ARCADE_43 = "arcade"
TRUE_43 = "true43"        # the saved value before 1.2.8
TRUE_43_ONLINE = "4:3"
PICTURE_FORMATS = {      # English; t(label) where it is shown
    "fit": N_("Whole picture (16:9, black bars on other screens; default)"),
    "fill": N_("Fill the screen (no bars; cuts the left and right edges)"),
    "stretch": N_("Stretch to the screen (no bars; fighters look wider)"),
    "4:3": N_("4:3 (the middle of the picture; the sides are cut off)"),
    ARCADE_43: N_("Arcade 4:3 (like the arcade machine: a 4:3 picture, life bars at its edges)"),
}
PICTURE_43 = ("4:3", ARCADE_43)       # the formats that leave the sides of a wider screen free
# What fills those sides (PS3_PICTURE_SIDES): a dark, blurred, enlarged copy of the picture, or black.
PICTURE_SIDES = {
    "blur": N_("Blurred picture"),
    "black": N_("Black"),
}


def find_game_window(pid):
    if not IS_WIN:
        return None
    user32 = ctypes.windll.user32
    found = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, _):
        p = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(p))
        if p.value == pid:
            cls = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(ctypes.c_void_p(hwnd), cls, 64)
            if cls.value.startswith("ps3recomp"):
                found.append(hwnd)
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return found[0] if found else None


class _PerMonitorDpi:
    """Physical pixels on every monitor while placing windows: t5dr.exe is per-monitor DPI aware,
    the launcher only system aware (a monitor with another scale would get scaled coordinates)."""

    def __enter__(self):
        self.old = None
        try:
            f = ctypes.windll.user32.SetThreadDpiAwarenessContext     # Windows 10 1607+
            f.restype = ctypes.c_void_p
            f.argtypes = [ctypes.c_void_p]
            self.old = f(ctypes.c_void_p(-4))                          # PER_MONITOR_AWARE_V2
        except (AttributeError, OSError):
            pass
        return self

    def __exit__(self, *exc):
        if self.old:
            ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(self.old))


def window_center(hwnd):
    """(x, y) in physical pixels of a window's centre (the game opens on that monitor), or None."""
    if not IS_WIN or not hwnd:
        return None

    class RECT(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
    r = RECT()
    with _PerMonitorDpi():
        if not ctypes.windll.user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(r)):
            return None
    return (r.l + r.r) // 2, (r.t + r.b) // 2


def place_window(hwnd, mode, size=None):
    """Size the game window (in physical pixels: "1920 x 1080" is 1920 x 1080 pixels at any
    display scaling). The swap chain follows the client size and the present scales, so any
    size works. `size` = (w, h) of the client area for mode "custom"."""
    with _PerMonitorDpi():
        _place_window(hwnd, mode, size)


def fit_client(cw, ch, work_w, work_h, frame_w=16, frame_h=40):
    """(w, h): the client size cw x ch scaled down (shape kept) until the window with its frame fits the work
    area work_w x work_h; never scaled up."""
    scale = min(1.0, (work_w - frame_w) / cw, (work_h - frame_h) / ch)
    return max(1, int(cw * scale)), max(1, int(ch * scale))


def _place_window(hwnd, mode, size=None):
    user32 = ctypes.windll.user32
    h = ctypes.c_void_p(hwnd)

    class RECT(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("mon", RECT), ("work", RECT), ("flags", ctypes.c_ulong)]

    mi = MONITORINFO()
    mi.cb = ctypes.sizeof(mi)
    user32.GetMonitorInfoW(ctypes.c_void_p(user32.MonitorFromWindow(h, 2)), ctypes.byref(mi))
    GWL_STYLE, WS_OVERLAPPEDWINDOW, WS_POPUP, WS_VISIBLE = -16, 0x00CF0000, 0x80000000, 0x10000000
    SWP_NOZORDER, SWP_FRAMECHANGED = 0x0004, 0x0020
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
    if mode == "maximized":
        user32.ShowWindow(h, 3)                 # SW_MAXIMIZE
        return
    if mode == "borderless":
        m = mi.mon
        user32.SetWindowLongPtrW(h, GWL_STYLE, WS_POPUP | WS_VISIBLE)
        user32.SetWindowPos(h, None, m.l, m.t, m.r - m.l, m.b - m.t, SWP_NOZORDER | SWP_FRAMECHANGED)
        return
    cw, ch = {"window1080": (1920, 1080), "window1440": (2560, 1440)}.get(mode, (1280, 720))
    if mode == "custom":
        cw, ch = window_size(*(size or (None, None))) or (DEFAULTS["window_w"], DEFAULTS["window_h"])
    w = mi.work
    # never bigger than the screen's work area, keep the shape (16:9, or the player's own)
    cw, ch = fit_client(cw, ch, w.r - w.l, w.b - w.t)
    rc = RECT(0, 0, cw, ch)
    user32.AdjustWindowRect(ctypes.byref(rc), WS_OVERLAPPEDWINDOW, False)
    ww, wh = rc.r - rc.l, rc.b - rc.t
    x = w.l + max(0, (w.r - w.l - ww) // 2)
    y = w.t + max(0, (w.b - w.t - wh) // 2)
    user32.SetWindowPos(h, None, x, y, ww, wh, SWP_NOZORDER)


def open_path(path):
    if IS_WIN and os.path.exists(path):
        os.startfile(path)  # noqa: S606 -- the player's own file/folder


def reveal_file(path):
    """Open the file's folder in Explorer with the file selected (the finished report)."""
    if IS_WIN and os.path.exists(path):
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    elif os.path.isdir(os.path.dirname(path)):
        open_path(os.path.dirname(path))


def wine_host_dirs():
    """Under Wine / Proton: the Linux Downloads, Desktop and Documents and the Linux home (Windows paths through
    Wine's Z: drive), where a Linux player keeps the package; [] on Windows. Proton's own C:\\users\\steamuser
    folders are not where anybody saves anything."""
    if not run_game.under_wine():
        return []
    home = run_game.wine_home()
    if not home:
        return []
    dirs = run_game.wine_user_dirs(home)
    return [dirs[k] for k in ("DOWNLOAD", "DESKTOP", "DOCUMENTS") if k in dirs] + [home]


LINUX_START = "play-on-linux.sh"      # beside "T5DR Online.exe": finds Proton and starts this launcher (tools/linux)


def wine_fonts():
    """Under Proton "Segoe UI" is drawn as Times New Roman. Arial is as wide; the message boxes and the game's window
    use it from the next program start on (the launcher's own pages: lobby/t5lobby/theme.py)."""
    import winreg
    names = ("Segoe UI", "Segoe UI Semibold", "Segoe UI Light", "Segoe UI Semilight")
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Wine\Fonts\Replacements", 0, winreg.KEY_ALL_ACCESS) as key:
        for name in names:
            try:
                now = winreg.QueryValueEx(key, name)[0]
            except OSError:
                now = ""
            if now in ("", "Times New Roman"):
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, "Arial")


def linux_path(path, kernel=None):
    """The Linux name of a file: Wine's own answer, because its drive letters can lead anywhere. None without one."""
    ask = getattr(kernel or ctypes.WinDLL("kernel32"), "wine_get_unix_file_name", None)
    if ask is None:
        return None
    ask.argtypes, ask.restype = [ctypes.c_wchar_p], ctypes.c_void_p
    name = ask(os.path.abspath(path))
    return ctypes.string_at(name).decode("utf-8", "surrogateescape") if name else None


def linux_start(root=ROOT, run=subprocess.Popen):
    """Under Wine / Proton: tell play-on-linux.sh that the launcher came up (a file in its log folder), and give the
    script its execute bit, which a file written by an update lacks. On Windows: nothing. Nothing in here may keep the
    launcher from opening."""
    if not run_game.under_wine():
        return False
    script = os.path.join(root, LINUX_START)

    def mark():
        os.makedirs(os.path.join(root, "logs"), exist_ok=True)
        with open(os.path.join(root, "logs", "linux-opened"), "w"):
            pass

    def startable():
        if os.path.isfile(script):      # its Linux name: a Linux program does not get the folder of its caller
            run(["start.exe", "/unix", "/bin/chmod", "755", linux_path(script) or LINUX_START], cwd=root,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for step in (wine_fonts, mark, startable):
        try:
            step()
        except OSError:
            pass                        # only the look of a few texts, or a folder that cannot be written
    return True


def desktop_dir():
    """The Desktop folder (also when OneDrive or the player moved it), else the home folder. Under Wine / Proton
    the Linux Desktop (else the Linux home): the prefix's Desktop is hidden inside steamapps/compatdata."""
    if recomp_data():
        return os.path.join(recomp_data(), "reports")
    if run_game.under_wine():
        home = run_game.wine_home()
        if home:
            return run_game.wine_user_dirs(home).get("DESKTOP", home)
    d = known_folder(KNOWN_FOLDERS["Desktop"])
    if d and os.path.isdir(d):
        return d
    d = os.path.join(os.path.expanduser("~"), "Desktop")
    return d if os.path.isdir(d) else os.path.expanduser("~")


def file_sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
