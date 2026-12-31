"""T5DR Online launcher: build the game from your own copy, then play.

    pythonw launcher/t5dr_launcher.pyw            (the release starts it through "T5DR Online.exe")
    python  launcher/t5dr_launcher.pyw --screenshots DIR   (docs: save a PNG of every tab, then exit)

Tabs: Build (choose .pkg + .rap, check the build tools, BUILD GAME with live
progress and log), Play, Settings, Online (online.py), Replays (replays_ui.py).
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Every Python program the launcher starts (build tools, match driver, lobby helpers) reads and writes its
# files in UTF-8, not in Windows' code page: a Korean (cp949) Windows broke the build on a non-ASCII character.
os.environ["PYTHONUTF8"] = "1"
import core    # noqa: E402
import costume_slots  # noqa: E402  (Costume slots, online only: docs/PLAN_NEXT.md)
import online  # noqa: E402
try:
    import playtime  # noqa: E402  (time played, playtime.json next to launcher.json)
except ImportError:        # (a folder without the file: the launcher works, the line stays empty)
    playtime = None
from core import N_, t  # noqa: E402  (English text in, the player's language out; lobby/t5lobby/i18n.py)
import problem_report as report  # noqa: E402
import problem_report_ui as report_ui  # noqa: E402
import report_send  # noqa: E402

NEW_LAUNCHER_NOTE = N_("Optional launcher with Tekken 5 DR and Tekken 4 in one window; this launcher keeps working.")
import problem_check_ui  # noqa: E402
import tab_look  # noqa: E402
import tkgc  # noqa: E402
from scroll_area import VScroll  # noqa: E402
import profile_pic  # noqa: E402
import replays  # noqa: E402
import replays_ui  # noqa: E402
import updater  # noqa: E402
import first_start  # noqa: E402
import gpu_support  # noqa: E402
try:
    import controls_ui  # noqa: E402  (needs lobby/t5lobby; without it the Settings tab has no button for it)
except ImportError:
    controls_ui = None
try:
    from t5lobby import notify as lobby_notify  # noqa: E402  (Settings "Sound when a match is found")
except ImportError:
    lobby_notify = None

if core.I18N:
    from t5lobby import dialogs  # noqa: E402  (message boxes whose buttons follow the chosen language)
else:
    class dialogs:  # noqa: N801 -- lobby/ is missing from this copy: the system's own boxes, in English
        show_info = staticmethod(lambda title, msg, parent=None: messagebox.showinfo(title, msg, parent=parent))
        show_error = staticmethod(lambda title, msg, parent=None: messagebox.showerror(title, msg, parent=parent))
        ask_yes_no = staticmethod(lambda title, msg, parent=None: messagebox.askyesno(title, msg, parent=parent))

APP_TITLE = "T5DR Online"
COLORS = {"ok": "#1a7f37", "warn": "#9a6700", "error": "#cf222e", "muted": "#57606a",
          "accent": "#0b5cad", "accent_hover": "#094a8c", "log_bg": "#0d1117", "log_fg": "#c9d1d9"}
GLYPH = {"pending": "○", "running": "◔", "done": "✔", "skip": "✔", "failed": "✖"}

CONTROLS = [
    # action, PS3, keyboard, Xbox controller (English; t() where the table is shown)
    (N_("Left punch (1)"), N_("Square"), N_("A"), N_("X")),
    (N_("Right punch (2)"), N_("Triangle"), N_("S"), N_("Y")),
    (N_("Left kick (3)"), N_("Cross"), N_("Z"), N_("A")),
    (N_("Right kick (4)"), N_("Circle"), N_("X"), N_("B")),
    (N_("Move / menus"), N_("D-pad, left stick"), N_("Arrow keys"), N_("D-pad, left stick")),
    (N_("L1 / R1"), N_("L1 / R1"), N_("Q / W"), N_("LB / RB")),
    (N_("L2 / R2"), N_("L2 / R2"), N_("1 / 2"), N_("LT / RT")),
    (N_("Start / pause"), N_("START"), N_("Enter"), N_("Start")),
    (N_("Select"), N_("SELECT"), N_("Tab"), N_("Back")),
    (N_("Quit the game"), "", N_("Esc"), ""),
    (N_("Online tab: accept / decline"), N_("Cross / Circle"), N_("Mouse"), N_("A / B")),
]


def set_big_state(btn, enabled):
    if isinstance(btn, ttk.Button):          # the dark theme's big button (theme.py draws its states)
        btn.configure(state="normal" if enabled else "disabled", cursor="hand2" if enabled else "arrow")
        return
    btn.configure(state="normal" if enabled else "disabled",
                  bg=COLORS["accent"] if enabled else "#aab4c0", cursor="hand2" if enabled else "arrow")


def load_theme():
    """The dark theme shared with the Online tab (lobby/t5lobby/theme.py; online.py put lobby/ on the
    path). None in a copy without lobby/: the launcher then keeps the plain Windows look."""
    try:
        from t5lobby import theme
        return theme
    except ImportError:
        return None


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


class _GuardedCall(tk.CallWrapper):
    """Tk's CallWrapper lets SystemExit out of a button, timer or binding: mainloop() then ends and the launcher
    closes (1.1.5: a helper's SystemExit in the Build tab's package check closed it 2 s after its start). Here it is
    reported like any other error (App.report_callback_exception: launcher.log) and the window stays open; only the
    player's close ends the launcher. Installed by App (guard_tk_callbacks) for every callback made after it."""

    def __call__(self, *args):
        try:
            return super().__call__(*args)
        except SystemExit:
            try:
                self.widget._report_exception()
            except Exception:     # noqa: BLE001 -- reporting must not end the launcher either
                pass
            return None


def guard_tk_callbacks():
    if tk.CallWrapper is not _GuardedCall:
        tk.CallWrapper = _GuardedCall


def log_thread_errors():
    """An error in one of the launcher's threads (a check, a download, a picture reader) goes into launcher.log;
    under pythonw it was printed nowhere (1.1.5/1.1.6's fighter pictures failed that way unseen)."""
    import traceback

    def hook(args):
        if args.exc_type is SystemExit:
            return
        name = getattr(args.thread, "name", "?")
        core.log(f"error in the launcher's thread {name}:\n"
                 + "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
    threading.excepthook = hook


def run_mainloop(app):
    """app.mainloop() until the window is closed. Should anything still end the loop with an error while the window
    is there (a Tcl-level callback outside CallWrapper), it is logged and the loop goes on."""
    import traceback
    while True:
        try:
            app.mainloop()
            return
        except (Exception, SystemExit) as e:     # noqa: BLE001 -- (Ctrl+C in a console still ends it)
            core.log("error in the launcher's main loop (the window stays open):\n"
                     + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
            try:
                if not app.winfo_exists():
                    return
            except tk.TclError:
                return


class App(tk.Tk):
    def destroy(self):
        tkgc.uninstall(self)         # the collector back to Python (tkgc.py: the tests make one window after another)
        self._closing = True
        super().destroy()

    def __init__(self, offscreen=False, settings=None):
        guard_tk_callbacks()         # (before the first callback: a SystemExit in one must not close the window)
        super().__init__()
        tkgc.install(self)           # garbage (Tk objects among it) is freed on this thread only (tkgc.py)
        self.readonly = offscreen
        self.settings = settings if settings is not None else core.Settings()
        self.language = core.apply_language(self.settings)      # before the first text is built
        self.info = core.release_info()
        self.build = None
        self._pic_stop = threading.Event()     # ends a running profile-picture capture (profile_picture)
        self.game = None
        # Time played (playtime.py): counted while the game this launcher started runs; no setup, starts at 0.
        self.playtime_store = playtime.Store(playtime.default_path(
            self.settings.settings_dir, "T5DR_PLAYTIME_FILE")) if playtime else None
        self.playtime_session = None
        self._playtime_read = (0.0, 0.0)     # (when the file was read last, its seconds)
        self.restart_requested = False
        self.step_state = {s: "pending" for s in core.build_game.STEPS}
        self.step_t0 = None
        self.cur_step = None
        self._run_shown = False        # the Play tab shows "Running ..." (the game's end is explained once)
        self._dialogs_seen = 0         # the game's own message boxes already shown (GameRun.dialog_count)
        self._dialog_text = ""         # the Play tab's sentence about the last one
        self._dialog_box = False       # a message box about one came up for this game (once per game)
        self._search_waiting = None    # --search's mode until the game state is known
        self.sub = 0.0
        self._last_status = None
        if not offscreen:
            core.log(f"launcher {self.info.get('version', '?')} started, Python {sys.version.split()[0]}, "
                     f"output {self.settings.out_dir}")
            wine = core.run_game.under_wine()
            if wine:          # (Linux / Steam Deck: the game gets two defaults there, tools/run_game.py WINE_ENV)
                core.log(core.run_game.wine_note(wine))
            # Folder changes and optional imports must never delete the player's older recordings.
            # Replay files are removed only through the Replays tab's explicit Delete action.
        self.title(f"{APP_TITLE} {self.info.get('version', '')}".strip())
        self.minsize(900, 680)
        self.geometry("1000x780" + ("+60+60" if offscreen else ""))
        if offscreen:
            # docs screenshots: on screen (so Windows paints it) but fully transparent, and
            # every action disabled, so the person at the PC neither sees it nor can trigger it
            self.attributes("-alpha", 0.0)
            self.after(400, self._click_through)
        self._style()
        self._layout()
        if updater.managed():
            # Easy Setup already collected the files and prepared native/.
            self.nb.select(self.tabs["play"])
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(100, self._tick)
        self.after(200, self.refresh_inputs)
        self.after(300, self.refresh_prereqs)
        self.after(400, self.refresh_game_state)
        self.after(600, self.refresh_rank_art)
        if not self.readonly:
            self.after(800, self._controls_first_start)
            self.after(500, self._old_pc_check)

    def _old_pc_check(self, show=True):
        """1.2.1: on an old PC with untouched graphics settings, the Old PC settings once (core.apply_old_pc) -> the
        sentence that says so (also on the Play tab when show), or None."""
        if self.readonly:
            return None
        reasons = core.apply_old_pc(self.settings)
        if not reasons:
            return None
        text = core.old_pc_text(reasons)
        core.log("old PC settings chosen: " + "; ".join(r[0].format(**r[1]) for r in reasons))
        self._refresh_graphics_vars()
        self.save_settings()
        if show and hasattr(self, "run_var") and not (self.game and self.game.running()):
            self.run_var.set(text)
        return text

    def _refresh_graphics_vars(self):
        """Settings -> Graphics shows the settings as they are now (after a preset)."""
        if hasattr(self, "internal_res_var"):
            self.internal_res_var.set(self.settings.internal_res_choice())
        if hasattr(self, "stage_blur_var"):
            self.stage_blur_var.set(self.settings["stage_blur"])
        for key, var in getattr(self, "graphics_vars", {}).items():
            var.set(self.settings[key])
        if hasattr(self, "internal_res_warn"):
            self._internal_res_changed(save=False)

    def _controls_first_start(self):
        if getattr(self, "_closing", False):
            return

        def save_hint():
            # Closing the root inside the modal hint ends wait_window too.
            # on_close already saved the marker while its widgets were alive.
            if not getattr(self, "_closing", False):
                self.save_settings()

        first_start.show_controls_hint(
            self.settings, lambda text: dialogs.show_info(APP_TITLE, text, parent=self),
            save_hint, readonly=self.readonly)

    def report_callback_exception(self, exc, val, tb):
        """An error inside a button or timer: Tk would only print it (nowhere, under pythonw). It goes
        into launcher.log, so a problem report shows it."""
        import traceback
        if not self.readonly:
            core.log("error in the launcher (the window stays open):\n"
                     + "".join(traceback.format_exception(exc, val, tb)))
        try:
            super().report_callback_exception(exc, val, tb)
        except Exception:     # noqa: BLE001 -- (no stderr under pythonw)
            pass

    def open_discord(self):
        """The community Discord (core.DISCORD_URL) in the default browser."""
        self._open_url(core.DISCORD_URL)

    def open_new_launcher(self):
        """The OpenRecomp-FGC launcher's releases page (core.OPENRECOMP_URL): optional, this launcher keeps working."""
        self.status.set(t(NEW_LAUNCHER_NOTE))
        self._open_url(core.OPENRECOMP_URL)

    def _open_url(self, url):
        import webbrowser
        try:
            opened = webbrowser.open(url)
        except Exception as e:      # noqa: BLE001 -- no browser on this PC
            opened = False
            core.log(f"{url}: no browser ({e})")
        if not opened:
            self.status.set(t("Could not open a browser. The address: {url}", url=url))

    def _click_through(self):
        """WS_EX_TRANSPARENT on the (layered) frame: mouse clicks go to the windows below."""
        try:
            self.update_idletasks()
            u = ctypes.windll.user32
            u.GetWindowLongW.restype = ctypes.c_long
            hwnd = u.GetParent(self.winfo_id())
            u.SetWindowLongW(hwnd, -20, u.GetWindowLongW(hwnd, -20) | 0x20)

            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            x, y = self.winfo_rootx() + 200, self.winfo_rooty() + 200
            hit = u.WindowFromPoint(PT(x, y))
            if hit and u.GetAncestor(ctypes.c_void_p(hit), 2) == hwnd:   # GA_ROOT is still us
                print("click-through did not take effect; closing", file=sys.stderr)
                self.destroy()
        except (AttributeError, OSError):
            pass

    # ------------------------------------------------------------------ look
    def _style(self):
        self.theme = load_theme()
        if self.theme is not None:
            self._dark_style()
            return
        st = ttk.Style(self)
        if "vista" in st.theme_names():
            st.theme_use("vista")
        base = ("Segoe UI", 10)
        self.option_add("*Text.Font", ("Consolas", 9))
        st.configure(".", font=base)
        st.configure("H1.TLabel", font=("Segoe UI", 15, "bold"))
        st.configure("H2.TLabel", font=("Segoe UI", 11, "bold"))
        st.configure("Muted.TLabel", foreground=COLORS["muted"])
        for k in ("ok", "warn", "error"):
            st.configure(f"{k}.TLabel", foreground=COLORS[k])
        st.configure("Step.TLabel", font=("Segoe UI", 10), padding=(6, 2))
        st.configure("StepRun.TLabel", font=("Segoe UI", 10, "bold"), foreground=COLORS["accent"], padding=(6, 2))
        st.configure("StepDone.TLabel", foreground=COLORS["ok"], padding=(6, 2))
        st.configure("StepFail.TLabel", foreground=COLORS["error"], font=("Segoe UI", 10, "bold"), padding=(6, 2))
        st.configure("TNotebook.Tab", padding=(16, 6))

    def _dark_style(self):
        th = self.theme.apply(self)
        self.theme.bind_return_on_buttons(self)
        C = self.theme.C
        COLORS.update({"ok": C["ok"], "warn": C["warn"], "error": C["bad"], "muted": C["muted"],
                       "accent": C["accent"], "accent_hover": C["accent_hi"], "log_bg": C["surface"],
                       "log_fg": C["muted"], "text": C["text"], "step": C["info"]})
        if controls_ui is not None:          # the Controls window's colours on the dark background
            controls_ui.COLORS.update({"ok": C["ok"], "muted": C["muted"], "warn": C["warn"], "error": C["bad"],
                                       "live": self.theme.mix(C["ok"], C["surface"], 0.78)})
        st = th.style
        f = th.fonts
        px = th.px
        self.option_add("*Text.Font", f["mono"])
        # (5 px apart: the nine steps are the Build tab's widest row, in Spanish)
        st.configure("Step.TLabel", font=f["body"], foreground=C["faint"], padding=(px(5), px(2)))
        st.configure("StepRun.TLabel", font=f["bold"], foreground=C["accent_hi"], padding=(px(5), px(2)))
        st.configure("StepDone.TLabel", font=f["body"], foreground=C["ok"], padding=(px(5), px(2)))
        st.configure("StepFail.TLabel", font=f["bold"], foreground=C["bad"], padding=(px(5), px(2)))
        # the same window at any DPI (fonts grow with it), never larger than the screen
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.minsize(min(px(900), sw - 40), min(px(680), sh - 80))
        if not self.readonly:
            self.geometry(f"{min(px(1080), sw - 40)}x{min(px(840), sh - 80)}")
        else:
            self.geometry(f"{px(1080)}x{px(840)}+60+60")

    def px(self, v):
        """A size in pixels at this DPI (the dark theme's scale; 1:1 without it)."""
        theme = getattr(self, "theme", None)
        return theme.apply(self).px(v) if theme is not None else int(v)

    def wrap_style(self, cls, width):
        """A ttk style for check / radio buttons whose text wraps at `width` (pixels at 100 %): a long label in
        another language takes two lines instead of pushing the window wider."""
        name = f"W{width}.{cls}"
        ttk.Style(self).configure(name, wraplength=self.px(width))
        return name

    def big_button(self, parent, text, cmd):
        if getattr(self, "theme", None) is not None:
            return ttk.Button(parent, text=text, command=cmd, style="Hero.TButton", cursor="hand2")
        b = tk.Button(parent, text=text, command=cmd, font=("Segoe UI", 13, "bold"), fg="white",
                      bg=COLORS["accent"], activebackground=COLORS["accent_hover"], activeforeground="white",
                      relief="flat", padx=28, pady=8, cursor="hand2", disabledforeground="#c8d1dc")
        return b

    # ------------------------------------------------------------------ layout
    def _layout(self):
        dark = getattr(self, "theme", None) is not None
        name = "Tekken 5: Dark Resurrection Online"
        sub = t("native Windows build  ·  launcher {version}", version=self.info.get("version", "?"))
        if updater.managed():
            sub = self.info.get("version", "?")  # leave room for the update notice in every language
        if dark:
            # one slim bar: the mark, the name with "Online" in the accent colour, the build in small capitals, and
            # Check for updates on the right
            # a band drawn by the theme (a warm glow, the accent's slashes) with the name and the build on it
            px, th = self.px, self.theme.apply(self)
            head = self.theme.Band(self, height=52)
            head.pack(fill="x")
            head.pack_propagate(False)
            first, last = name.rsplit(" ", 1)
            h, x, m = px(52), px(18), px(26)
            self.theme.draw_mark(head, x, (h - m) / 2.0, m)
            x += m + px(10)
            for text, font, col in ((first + " ", th.fonts["brand"], self.theme.C["text"]),
                                    (last, th.fonts["brand"], self.theme.C["accent_hi"]),
                                    (sub.upper(), th.fonts["caps"], self.theme.C["muted"])):
                if font is th.fonts["caps"]:
                    x += px(16)
                head.create_text(x, h / 2.0 + (px(2) if font is th.fonts["caps"] else 0), text=text, anchor="w",
                                 fill=col, font=font)
                x += font.measure(text)
            head.configure(width=x + px(24))
        else:
            head = ttk.Frame(self, padding=(16, 12, 16, 4))
            head.pack(fill="x")
            ttk.Label(head, text=name, style="H1.TLabel").pack(side="left")
            ttk.Label(head, style="Muted.TLabel", text="   " + sub).pack(side="left")
        self.updater = updater.attach(self, head)     # "Check for updates", the offer, the update itself
        managed_note = None
        if updater.managed():
            managed_note = ttk.Label(head, style="Muted.TLabel", text=t(updater.MANAGED_NOTE))
            managed_note.pack(side="right", padx=(0, self.px(16)))
        if dark and getattr(self.updater, "button", None) is not None:
            self.updater.button.pack_configure(padx=(0, self.px(16)))
        # the players' community on Discord (1.1.7, the owner's wish): one click from every tab, left of the updates
        self.discord_btn = ttk.Button(head, text=t("OpenRecomp-FGC Discord"), command=self.open_discord, cursor="hand2")
        self.discord_btn.pack(side="right", padx=(0, self.px(8)))
        # the optional OpenRecomp-FGC launcher (1.2.1): its releases page; the status bar says what it is on hover
        self.new_launcher_btn = ttk.Button(head, text=t("New launcher"), command=self.open_new_launcher, cursor="hand2")
        self.new_launcher_btn.pack(side="right", padx=(0, self.px(8)))
        self.new_launcher_btn.bind("<Enter>", lambda _e: self.status.set(t(NEW_LAUNCHER_NOTE)), add="+")
        if dark:
            # the band asks for room for its texts and the buttons (the window is never narrower than that)
            buttons = sum(b.winfo_reqwidth() for b in (self.discord_btn, self.new_launcher_btn, managed_note,
                                                      getattr(self.updater, "button", None)) if b)
            head.configure(width=int(head.cget("width")) + buttons + self.px(8 + 8 + 16))
        self.nb = ttk.Notebook(self, style="Main.TNotebook") if dark else ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=12, pady=(4, 0))
        self.tabs = {}
        for key, label in (("build", t("Build")), ("play", t("Play offline")), ("settings", t("Settings")),
                           ("online", t("Play online")), ("replays", t("Replays"))):
            f = ttk.Frame(self.nb)
            self.nb.add(f, text=f"  {label}  ")
            self.tabs[key] = f
        self.tab_keys = list(self.tabs)
        self._build_tab(self.tabs["build"])
        self._play_tab(self.tabs["play"])
        self._settings_tab(self.tabs["settings"])
        self.online = online.OnlineTab(self.tabs["online"], self)
        self.replays_scroll = VScroll(self.tabs["replays"], self.px)
        self.replays = replays_ui.ReplaysTab(self.replays_scroll.inner, self)
        self.replays_scroll.adopt()
        tab_look.apply(self)                          # Build, Play offline, Settings: the Online tab's cards
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab)
        self.status = tk.StringVar(value="")
        self.status.trace_add("write", self._log_status)
        bar = ttk.Frame(self, padding=(16, 4))
        bar.pack(fill="x", side="bottom", before=self.nb)     # (stays visible when a tab is too tall)
        ttk.Label(bar, style="Muted.TLabel",
                  text=t("Output: {folder}", folder=self.settings.out_dir)).pack(side="right", padx=(12, 0))
        # one line: a long status (a lag check's explanation) ends in "..." instead of running under the output
        # folder and off the window; the whole text is in launcher.log
        self.status_shown = tk.StringVar(value="")
        self.status_label = ttk.Label(bar, textvariable=self.status_shown, style="Muted.TLabel")
        self.status_label.pack(side="left", fill="x", expand=True)
        self.status.trace_add("write", lambda *_: self._fit_status())
        self.status_label.bind("<Configure>", lambda _e: self._fit_status(), add="+")

    def _build_tab(self, tab):
        tab.columnconfigure(0, weight=1)
        # your files
        files = ttk.LabelFrame(tab, text="  " + t("Your game") + "  ", padding=(12, 6))
        files.grid(row=0, column=0, sticky="we", padx=8, pady=(8, 4))
        files.columnconfigure(1, weight=1)
        self.pkg_var = tk.StringVar(value=self.settings["pkg"])
        self.rap_var = tk.StringVar(value=self.settings["rap"])
        self.pkg_info, self.rap_info = tk.StringVar(), tk.StringVar()
        self.pkg_lbl = self.rap_lbl = None
        for row, (label, var, info, kind) in enumerate((
                (t("Package (.pkg)"), self.pkg_var, self.pkg_info, "pkg"),
                (t("License (.rap)"), self.rap_var, self.rap_info, "rap"))):
            ttk.Label(files, text=label).grid(row=row * 2, column=0, sticky="w", padx=(0, 8))
            e = ttk.Entry(files, textvariable=var)
            e.grid(row=row * 2, column=1, sticky="we")
            e.bind("<FocusOut>", lambda _e: self.refresh_inputs())
            ttk.Button(files, text=t("Browse…"), command=lambda k=kind: self.browse(k)).grid(
                row=row * 2, column=2, padx=(8, 0))
            lbl = ttk.Label(files, textvariable=info, style="Muted.TLabel", justify="left")
            lbl.grid(row=row * 2 + 1, column=1, columnspan=2, sticky="we", pady=(0, 4))
            # (wraps at its width: the v01.01 warning was cut off in German at 100 %)
            lbl.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(1, e.width - 4)))
            if kind == "pkg":
                self.pkg_lbl = lbl
            else:
                self.rap_lbl = lbl
        ttk.Label(files, style="Muted.TLabel", wraplength=820, justify="left", text=t(
            "Supported: Tekken 5: Dark Resurrection Online, PS3 PSN (US), NPUB30009 version 01.00 (online and offline); "
            "Tekken 5: Dark Resurrection Online, PS3 PSN (Europe), NPEA00019 version 02.00 or 02.01 (offline, and "
            "online against US and European Online players); TEKKEN 5 DARK RESURRECTION, PS3 PSN (Europe), NPEA00019 "
            "version 01.00 (offline only) -- the package file and the license (.rap) from your own account. "
            "Nothing leaves this PC.")).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(2, 0))
        warn = core.install_warnings(core.ROOT, self.settings.out_dir)
        if warn:
            ttk.Label(files, style="warn.TLabel", wraplength=820, justify="left",
                      text="\n".join("⚠ " + w for w in warn)).grid(row=5, column=0, columnspan=3, sticky="w",
                                                                    pady=(4, 0))

        # build tools
        tools = ttk.LabelFrame(tab, text="  " + t("Build tools on this PC") + "  ", padding=(12, 6))
        tools.grid(row=1, column=0, sticky="we", padx=8, pady=4)
        tools.columnconfigure(0, weight=1)
        self.tools_tv = ttk.Treeview(tools, columns=("state", "detail"), show="tree headings", height=7,
                                     selectmode="none")
        self.tools_tv.heading("#0", text=t("Needed"))
        self.tools_tv.heading("state", text="")
        self.tools_tv.heading("detail", text=t("Found"))
        self.tools_tv.column("#0", width=self.px(310), stretch=False)        # (wide enough for every language)
        self.tools_tv.column("state", width=self.px(110), stretch=False, anchor="center")
        self.tools_tv.column("detail", width=self.px(470))
        self.tools_tv.tag_configure("bad", foreground=COLORS["error"])
        self.tools_tv.tag_configure("good", foreground=COLORS.get("text", "#24292f"))
        self.tools_sum = tk.StringVar(value=t("Checking…"))
        self.tools_sum_lbl = ttk.Label(tools, textvariable=self.tools_sum)
        self.tools_sum_lbl.grid(row=0, column=0, sticky="w")
        btns = ttk.Frame(tools)
        btns.grid(row=0, column=1, sticky="e")
        self.details_btn = ttk.Button(btns, text=t("Details"), command=self.toggle_tools)
        self.details_btn.pack(side="left")
        ttk.Button(btns, text=t("Check again"), command=self.refresh_prereqs).pack(side="left", padx=(8, 0))
        self.install_btn = ttk.Button(btns, text=t("Install missing…"), command=self.install_missing)
        self.install_btn.pack(side="left", padx=(8, 0))
        self.tools_shown = False

        # build
        b = ttk.LabelFrame(tab, text="  " + t("Build") + "  ", padding=(12, 6))
        b.grid(row=2, column=0, sticky="we", padx=8, pady=4)
        b.columnconfigure(0, weight=1)
        strip = ttk.Frame(b)
        strip.grid(row=0, column=0, columnspan=3, sticky="w")
        self.step_lbls = {}
        for i, s in enumerate(core.build_game.STEPS):
            lbl = ttk.Label(strip, text=f"{GLYPH['pending']} {t(core.STEP_TITLES[s])}", style="Step.TLabel")
            lbl.grid(row=0, column=i)
            self.step_lbls[s] = lbl
        self.progress = ttk.Progressbar(b, maximum=1000)
        self.progress.grid(row=1, column=0, columnspan=3, sticky="we", pady=(6, 2))
        self.detail = tk.StringVar(value=t("Press BUILD GAME. It takes a few minutes; the game data stays in this folder."))
        ttk.Label(b, textvariable=self.detail, style="Muted.TLabel", wraplength=860,
                  justify="left").grid(row=2, column=0, columnspan=3, sticky="w")
        # while the shader warm-up runs (the last step): end it; the game is built and works without it
        self.skip_btn = ttk.Button(b, text=t("Skip warm-up"), command=self.skip_warmup)
        row = ttk.Frame(b)
        row.grid(row=3, column=0, columnspan=3, sticky="we", pady=(8, 2))
        self.build_btn = self.big_button(row, t("BUILD GAME"), self.build_clicked)
        self.build_btn.pack(side="left")
        self.cancel_btn = ttk.Button(row, text=t("Cancel"), command=self.cancel_build, state="disabled")
        self.cancel_btn.pack(side="left", padx=8)
        self.force_var = tk.BooleanVar(value=False)
        checks = ttk.Frame(row)             # (one above the other: the row stays narrow enough in every language)
        checks.pack(side="left", padx=8)
        ttk.Checkbutton(checks, text=t("Redo every step"), variable=self.force_var).pack(anchor="w")
        self.lowprio_var = tk.BooleanVar(value=self.settings["low_priority"])
        ttk.Checkbutton(checks, text=t("Keep the PC responsive (slower)"), variable=self.lowprio_var,
                        command=self.save_settings).pack(anchor="w")
        ttk.Button(row, text=t("Open build.log"),
                   command=lambda: core.open_path(os.path.join(self.settings.out_dir, "build.log"))).pack(side="right")
        ttk.Button(row, text=t("Report a problem..."), command=self.report_problem).pack(side="right", padx=8)
        self.error = tk.StringVar()
        self.error_lbl = tk.Label(b, textvariable=self.error, fg=COLORS["error"], wraplength=860, justify="left",
                                  font=(core.ui_family(), 10, "bold"))
        self.error_lbl.grid(row=4, column=0, columnspan=3, sticky="w")
        # after a failed build: 'Check my problem' (problem_check_ui.py) under the message
        self.check_btn = ttk.Button(b, text=t("Check my problem..."), command=self.check_problem)
        self.error.trace_add("write", lambda *_a: self._show_check_btn())

        # log
        tab.rowconfigure(3, weight=1)
        self.log = ScrolledText(tab, height=8, font=("Consolas", 9), bg=COLORS["log_bg"], fg=COLORS["log_fg"],
                                insertbackground=COLORS["log_fg"], relief="flat", state="disabled", wrap="none")
        self.log.grid(row=3, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.log.tag_configure("step", foreground=COLORS.get("step", "#58a6ff"))
        self.log.tag_configure("err", foreground="#ff7b72")
        if getattr(self, "theme", None) is not None:
            # the dark theme's thin scroll bar instead of the light Windows one
            self.log.configure(padx=8, pady=6, highlightthickness=0)
            self.log.vbar.pack_forget()
            sb = ttk.Scrollbar(self.log.frame, orient="vertical", command=self.log.yview)
            sb.pack(side="right", fill="y", before=self.log._w)   # (str(self.log) is its frame)
            self.log.configure(yscrollcommand=sb.set)
            self.log.frame.configure(bg=COLORS["log_bg"], highlightthickness=1,      # (framed like the cards)
                                     highlightbackground=self.theme.C["line"], highlightcolor=self.theme.C["line"])

    def _play_tab(self, tab):
        box = ttk.Frame(tab, padding=24)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text=t("Play offline"), style="H1.TLabel").pack(anchor="w")
        # what "offline" means, and the way to the Online tab (internet play)
        what = ttk.Frame(box)
        what.pack(anchor="w", pady=(2, 0))
        ttk.Label(what, style="Muted.TLabel", text=t(
            "Arcade, Versus, Practice and the other modes on this PC. To play against people over the "
            "internet, use the")).pack(side="left")
        self.to_online_btn = ttk.Button(what, text=t("Online tab"), style="Link.TButton", cursor="hand2",
                                        command=lambda: self.nb.select(self.tabs["online"]))
        self.to_online_btn.pack(side="left")
        self.state_var = tk.StringVar(value=t("Checking the build…"))
        self.state_lbl = ttk.Label(box, textvariable=self.state_var, wraplength=820, justify="left")
        self.state_lbl.pack(anchor="w", pady=(6, 14))
        nick = ttk.Frame(box)
        nick.pack(anchor="w", pady=(0, 14))
        ttk.Label(nick, text=t("Your name (shown in the game)")).pack(side="left")
        self.nick_var = tk.StringVar(value=self.settings["nickname"])
        ttk.Entry(nick, textvariable=self.nick_var, width=20).pack(side="left", padx=8)
        row = ttk.Frame(box)
        row.pack(anchor="w")
        self.play_btn = self.big_button(row, t("PLAY OFFLINE"), self.play)
        self.play_btn.pack(side="left")
        self.stop_btn = ttk.Button(row, text=t("Stop game"), command=self.stop_game, state="disabled")
        self.stop_btn.pack(side="left", padx=10)
        self.run_var = tk.StringVar(value="")
        ttk.Label(box, textvariable=self.run_var, style="H2.TLabel", wraplength=820, justify="left").pack(
            anchor="w", pady=(14, 4))   # wraps: an exit reason or the speed note (patch 0063) is a sentence
        self.playtime_var = tk.StringVar(value="")
        ttk.Label(box, textvariable=self.playtime_var, style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        self._playtime_show(force=True)
        links = ttk.Frame(box)
        links.pack(anchor="w", pady=(4, 0))
        ttk.Button(links, text=t("Open newest game log"), command=self.open_game_log).pack(side="left")
        ttk.Button(links, text=t("Open saves folder"),
                   command=lambda: core.open_path(os.path.join(self.settings.out_dir, "gamedata"))).pack(
            side="left", padx=8)
        ttk.Button(links, text=t("Report a problem..."), command=self.report_problem).pack(side="left")
        ttk.Button(links, text=t("Check my problem..."), command=self.check_problem).pack(side="left", padx=8)
        ttk.Label(box, style="Muted.TLabel", wraplength=820, justify="left", text=t(
            "The game opens in its own window (DirectX 12). Keyboard and Xbox-style controllers both work; "
            "see Settings for the keys. Esc closes the game. START skips the intro movie.")).pack(
            anchor="w", pady=(22, 0))

    def _settings_tab(self, tab):
        # taller than the window at 133 % display scaling and more: it scrolls (wheel, scrollbar, the focus)
        self.settings_scroll = VScroll(tab, self.px)
        box = ttk.Frame(self.settings_scroll.inner, padding=(24, 16))
        box.pack(fill="both", expand=True)
        left = ttk.Frame(box)
        left.grid(row=0, column=0, sticky="nwe", padx=(0, 12))
        disp = ttk.LabelFrame(left, text="  " + t("Display") + "  ", padding=(12, 6))
        disp.pack(fill="x")
        self.display_var = tk.StringVar(value=self.settings["display"])
        for key, label in core.DISPLAY_MODES:
            ttk.Radiobutton(disp, text=t(label), value=key, variable=self.display_var, style=self.wrap_style(
                "TRadiobutton", 400), command=self.save_settings).pack(anchor="w", pady=1)
        # Display "custom" (1.2.0): the window's inside in pixels, any shape (core.window_size checks it)
        size_row = ttk.Frame(disp)
        size_row.pack(anchor="w", padx=(24, 0))
        self.window_w_var = tk.StringVar(value=str(self.settings["window_w"]))
        self.window_h_var = tk.StringVar(value=str(self.settings["window_h"]))
        ttk.Entry(size_row, textvariable=self.window_w_var, width=6).pack(side="left")
        ttk.Label(size_row, text=" x ").pack(side="left")
        ttk.Entry(size_row, textvariable=self.window_h_var, width=6).pack(side="left")
        ttk.Label(size_row, text=" " + t("pixels")).pack(side="left")
        for var in (self.window_w_var, self.window_h_var):
            var.trace_add("write", lambda *_: self._window_size_changed())
        self.window_size_note = tk.StringVar(value="")
        ttk.Label(disp, style="Muted.TLabel", textvariable=self.window_size_note, wraplength=300,
                  justify="left").pack(anchor="w", padx=(24, 0))
        ttk.Label(disp, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "The picture is scaled to the window; how sharp it is depends on Internal resolution. "
            "You can also drag the window's edges. Alt+Enter or F11 switches borderless fullscreen "
            "in the game.")).pack(anchor="w", pady=(6, 0))

        # Picture format (PS3_PICTURE, core.PICTURE_FORMATS, ps3recomp patch 0107): how the 16:9 picture fills a
        # screen of another shape (16:10, 3:2, 4:3, ultrawide). Picture only, like VSync.
        pf = ttk.LabelFrame(left, text="  " + t("Picture format") + "  ", padding=(12, 6))
        pf.pack(fill="x", pady=(6, 0))
        self.picture_var = tk.StringVar(value=self.settings["picture"] if self.settings["picture"] in
                                        core.PICTURE_FORMATS else "fit")
        for key, label in core.PICTURE_FORMATS.items():
            ttk.Radiobutton(pf, text=t(label), value=key, variable=self.picture_var, style=self.wrap_style(
                "TRadiobutton", 400), command=self.picture_changed).pack(anchor="w", pady=1)
        ttk.Label(pf, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "For screens that are not 16:9, such as 16:10 and 3:2 laptops. The game draws 16:9, so Fill "
            "cuts a little off the sides and Stretch widens everything. Only your picture changes: online, "
            "both players can choose differently.")).pack(anchor="w", pady=(4, 0))
        ttk.Label(pf, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Arcade 4:3 shows the game like the arcade machine did: a 4:3 picture with larger life bars at "
            "its edges, offline and online.")).pack(anchor="w", pady=(4, 0))
        # Sides of the screen (PS3_PICTURE_SIDES, core.PICTURE_SIDES, ps3recomp patch 0134): what a wider
        # screen shows beside a 4:3 picture. Only the two 4:3 formats leave sides, so only then it can be set.
        sides = ttk.Frame(pf)
        sides.pack(anchor="w", fill="x", pady=(6, 0))
        ttk.Label(sides, text=t("Sides of the screen")).pack(side="left")
        self.picture_sides_var = tk.StringVar(value=self.settings["picture_sides"] if self.settings[
            "picture_sides"] in core.PICTURE_SIDES else "blur")
        self.picture_sides_buttons = []
        for key, label in core.PICTURE_SIDES.items():
            b = ttk.Radiobutton(sides, text=t(label), value=key, variable=self.picture_sides_var,
                                command=self.save_settings)
            b.pack(side="left", padx=(10, 0))
            self.picture_sides_buttons.append(b)
        self.picture_sides_note = ttk.Label(pf, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "What is shown beside a 4:3 picture on a wider screen."))
        self.picture_sides_note.pack(anchor="w", pady=(2, 0))
        self.picture_sides_state()

        # VSync (PS3_VSYNC=0 when off, core.VSYNC_MODES): only how pictures reach the screen. No frame
        # rate choice: the game's simulation is tied to 60 fps like on the PS3, with VSync on or off.
        vs = ttk.LabelFrame(left, text="  " + t("VSync") + "  ", padding=(12, 6))
        vs.pack(fill="x", pady=(6, 0))
        self.vsync_var = tk.StringVar(value=self.settings["vsync"] if self.settings["vsync"] in core.VSYNC_MODES
                                      else "on")
        for key, label in core.VSYNC_MODES.items():
            ttk.Radiobutton(vs, text=t(label), value=key, variable=self.vsync_var, style=self.wrap_style(
                "TRadiobutton", 400), command=self.save_settings).pack(anchor="w", pady=1)
        ttk.Label(vs, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "The game always runs at 60 fps, like on the PS3.")).pack(anchor="w", pady=(4, 0))
        if core.I18N:
            self._language_box(left)        # (the left column has the room; the right one is the taller)

        # Stage blur / glow (PS3_STAGE_BLUR=0 when off, core.STAGE_BLUR_MODES): the soft focus some
        # stages put on the picture and the sun's glow. Picture only, like VSync.
        sb = ttk.LabelFrame(left, text="  " + t("Stage blur / glow") + "  ", padding=(12, 6))
        sb.pack(fill="x", pady=(6, 0))
        self.stage_blur_var = tk.StringVar(value=self.settings["stage_blur"]
                                           if self.settings["stage_blur"] in core.STAGE_BLUR_MODES else "off")
        row = ttk.Frame(sb)
        row.pack(anchor="w")
        for key, label in core.STAGE_BLUR_MODES.items():
            ttk.Radiobutton(row, text=t(label), value=key, variable=self.stage_blur_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        ttk.Label(sb, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Some stages blur the picture (the misty swamp) or let the sun glow. Off shows them sharp, "
            "without the glow. Only your picture changes: online, both players can choose differently.")).pack(
            anchor="w", pady=(4, 0))

        # Graphics for weak graphics cards (core.GRAPHICS, ps3recomp patch 0079; docs/RENDER_PERF.md "Graphics
        # settings for weak graphics cards"): one costly effect each, On (the game's look) or Off, and the
        # "Lowest" preset (core.LOWEST_PRESET). Picture only, like VSync.
        gx = ttk.LabelFrame(left, text="  " + t("Graphics (weak graphics cards)") + "  ", padding=(12, 6))
        gx.pack(fill="x", pady=(6, 0))
        self.graphics_vars = {}
        for key, (name, _var, modes, default) in core.GRAPHICS.items():
            ttk.Label(gx, text=t(name)).pack(anchor="w")
            row = ttk.Frame(gx)
            row.pack(anchor="w")
            var = tk.StringVar(value=self.settings[key] if self.settings[key] in modes else default)
            self.graphics_vars[key] = var
            for value, label in modes.items():
                ttk.Radiobutton(row, text=t(label), value=value, variable=var,
                                command=self.save_settings).pack(side="left", padx=(0, 14))
            ttk.Label(gx, style="Muted.TLabel", wraplength=300, justify="left",
                      text=t(core.GRAPHICS_HINTS[key])).pack(anchor="w", pady=(0, 4))
        row = ttk.Frame(gx)
        row.pack(anchor="w", pady=(4, 0))
        ttk.Button(row, text=t("Lowest (old graphics cards)"),
                   command=lambda: self._graphics_preset(core.LOWEST_PRESET)).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=t("Default"),
                   command=lambda: self._graphics_preset(core.DEFAULT_PRESET)).pack(side="left")
        row = ttk.Frame(gx)          # (a row of its own: three buttons in one were too wide in some languages)
        row.pack(anchor="w", pady=(4, 0))
        ttk.Button(row, text=t("Old PC"),
                   command=lambda: self._graphics_preset(core.OLD_PC_PRESET)).pack(side="left")
        ttk.Label(gx, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Lowest: Internal resolution Lowest; stage blur / glow and shadows off. Effects stay on: the hit "
            "effects show what happens in a fight. Default puts them back. Only your picture changes: online, "
            "both players can choose differently.")).pack(
            anchor="w", pady=(4, 0))
        ttk.Label(gx, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Old PC: like Lowest, and the effects off too -- for a 2-core processor or a graphics card from before "
            "~2013. The launcher chooses it by itself once on such a PC, as long as you have not changed these "
            "settings.")).pack(anchor="w", pady=(4, 0))

        # Power saving (PS3_LAPTOP, core.POWER_SAVING; docs/RENDER_PERF.md "Laptops, handhelds and 8-core APUs"):
        # less CPU around the same game, so a laptop or handheld keeps its clock and its 60 fps.
        ps = ttk.LabelFrame(left, text="  " + t("Power saving (laptops, handhelds)") + "  ", padding=(12, 6))
        ps.pack(fill="x", pady=(6, 0))
        self.power_var = tk.StringVar(value=self.settings["power_saving"]
                                      if self.settings["power_saving"] in core.POWER_SAVING else "auto")
        for key, label in core.POWER_SAVING.items():
            ttk.Radiobutton(ps, text=t(label), value=key, variable=self.power_var,
                            command=self._power_saving_changed).pack(anchor="w", pady=1)
        self.power_hint = ttk.Label(ps, style="Muted.TLabel", wraplength=300, justify="left")
        self.power_hint.pack(anchor="w", pady=(4, 0))
        self._power_saving_changed(save=False)

        cp = ttk.LabelFrame(left, text="  " + t("Video clips") + "  ", padding=(12, 6))
        cp.pack(fill="x", pady=(6, 0))
        self.clips_var = tk.BooleanVar(value=self.settings["clips"])
        ttk.Checkbutton(cp, text=t("Keep the last 30 seconds"), variable=self.clips_var,
                        style=self.wrap_style("TCheckbutton", 300),
                        command=self.save_settings).pack(anchor="w")
        if core.recomp_data():
            clip_hint = t("Press Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 to {folder}. "
                          "Includes game sound only. Disabled while power saving is on. Windows only.",
                          folder=os.path.join(core.recomp_data(), "clips"))
        else:
            clip_hint = t("Ctrl+F10 or hold SELECT + R3 for 1 second to save an MP4 in Videos/T5DR Online. "
                          "Includes game sound only. Disabled while power saving is on. Windows only.")
        ttk.Label(cp, style="Muted.TLabel", wraplength=300, justify="left", text=clip_hint).pack(
            anchor="w", pady=(4, 0))

        # Training overlay (T5_TRAINING*, core.TRAINING_MODES, docs/TRAINING.md): inputs and frame data
        # drawn over the picture in Practice; it only reads the game, so it never changes a match.
        tr = ttk.LabelFrame(left, text="  " + t("Training overlay") + "  ", padding=(12, 6))
        tr.pack(fill="x", pady=(6, 0))
        self.training_var = tk.StringVar(value=self.settings["training"] if self.settings["training"] in
                                         core.TRAINING_MODES else "frames")
        row = ttk.Frame(tr)
        row.pack(anchor="w")
        for key, label in core.TRAINING_MODES.items():
            ttk.Radiobutton(row, text=t(label), value=key, variable=self.training_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        self.training_pos_var = tk.StringVar(value=self.settings["training_pos"] if self.settings["training_pos"] in
                                             core.TRAINING_POS else "top")
        prow = ttk.Frame(tr)
        prow.pack(anchor="w", pady=(4, 0))
        ttk.Label(prow, text=t("Position:")).pack(side="left", padx=(0, 10))
        for key, label in core.TRAINING_POS.items():
            ttk.Radiobutton(prow, text=t(label), value=key, variable=self.training_pos_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        self.training_all_var = tk.BooleanVar(value=bool(self.settings.get("training_all")))
        self.training_online_var = tk.BooleanVar(value=bool(self.settings.get("training_online")))
        ttk.Checkbutton(tr, text=t("Also in the other offline modes (Arcade, Versus, ...)"),
                        variable=self.training_all_var, command=self.save_settings).pack(anchor="w", pady=(4, 0))
        ttk.Checkbutton(tr, text=t("Also online (only your own inputs, no frame data)"),
                        variable=self.training_online_var, command=self.save_settings).pack(anchor="w")
        # its own setting, also with the training overlay Off (T5_VS_OVERLAY, docs/TRAINING.md "Offline Versus")
        self.vs_overlay_var = tk.BooleanVar(value=bool(self.settings.get("vs_overlay")))
        ttk.Checkbutton(tr, text=t("Input display in offline Versus"),
                        variable=self.vs_overlay_var, command=self.save_settings).pack(anchor="w")
        ttk.Label(tr, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "In Practice: your last inputs with how many frames each was held, and after each exchange the "
            "startup of the move and who can act first (+3, -12). F2 in the game switches it.")).pack(
            anchor="w", pady=(4, 0))
        ttk.Label(tr, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Offline Versus: both players' inputs, with your own button names from controls.ini ([names]). "
            "Never online. F2 in the game switches it.")).pack(anchor="w", pady=(4, 0))

        # Practice tools (T5_PRACTICE*, core.PRACTICE_DUMMY, docs/TRAINING.md): position resets, the
        # dummy's behaviour and 5 recording slots, with SELECT combos in Practice; offline only.
        pr = ttk.LabelFrame(left, text="  " + t("Practice tools") + "  ", padding=(12, 6))
        pr.pack(fill="x", pady=(6, 0))
        self.practice_var = tk.BooleanVar(value=bool(self.settings.get("practice", True)))
        ttk.Checkbutton(pr, text=t("SELECT combos in Practice (offline only)"), variable=self.practice_var,
                        command=self.save_settings).pack(anchor="w")
        drow = ttk.Frame(pr)
        drow.pack(anchor="w", pady=(4, 0))
        ttk.Label(drow, text=t("Dummy:")).pack(side="left", padx=(0, 6))
        self._practice_dummy_labels = {key: t(label) for key, label in core.PRACTICE_DUMMY.items()}
        cur = self.settings.get("practice_dummy", "game")
        self.practice_dummy_var = tk.StringVar(
            value=self._practice_dummy_labels.get(cur, self._practice_dummy_labels["game"]))
        dbox = ttk.Combobox(drow, state="readonly", width=34, textvariable=self.practice_dummy_var,
                            values=list(self._practice_dummy_labels.values()))
        dbox.pack(side="left")
        dbox.bind("<<ComboboxSelected>>", lambda _e: self.save_settings())
        # (1.2.4) what the dummy does when it is knocked down: its own choice, with any behaviour above
        wrow = ttk.Frame(pr)
        wrow.pack(anchor="w", pady=(4, 0))
        ttk.Label(wrow, text=t("Wake-up:")).pack(side="left", padx=(0, 6))
        self._practice_wakeup_labels = {key: t(label) for key, label in core.PRACTICE_WAKEUP.items()}
        cur = self.settings.get("practice_wakeup", "game")
        self.practice_wakeup_var = tk.StringVar(
            value=self._practice_wakeup_labels.get(cur, self._practice_wakeup_labels["game"]))
        # (width as the Dummy box: German "Wie im Practice-Menü des Spiels eingestellt" was cut at 32)
        wbox = ttk.Combobox(wrow, state="readonly", width=34, textvariable=self.practice_wakeup_var,
                            values=list(self._practice_wakeup_labels.values()))
        wbox.pack(side="left")
        wbox.bind("<<ComboboxSelected>>", lambda _e: self.save_settings())
        ttk.Label(pr, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Wake-up: what the dummy does when it is knocked down. Once it stands it guards or moves as chosen "
            "above.")).pack(anchor="w", pady=(4, 0))
        ttk.Label(pr, style="Muted.TLabel", wraplength=300, justify="left", text=t(core.PRACTICE_HELP)).pack(
            anchor="w", pady=(4, 0))

        # (1.2.0) offline: START pressed by the game itself in the after-round parts (T5_AUTO_SKIP_OFFLINE,
        # src/netplay/no_pause.h OfflineSkip); online both players agree in the Online tab's casual row
        sk = ttk.LabelFrame(left, text="  " + t("Round endings") + "  ", padding=(12, 6))
        sk.pack(fill="x", pady=(6, 0))
        self.auto_skip_var = tk.BooleanVar(value=bool(self.settings.get("auto_skip_offline", False)))
        ttk.Checkbutton(sk, text=t("Skip replays and round endings automatically (offline)"),
                        variable=self.auto_skip_var, style=self.wrap_style("TCheckbutton", 300),
                        command=self.save_settings).pack(anchor="w")
        ttk.Label(sk, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Online the skip counts only when both players tick \"Auto-skip replays and round endings\" in the "
            "Online tab (casual matches; never ranked).")).pack(anchor="w", pady=(4, 0))

        # Settings and the Online casual row share the three-way screen-side choice.
        sd = ttk.LabelFrame(left, text="  " + t("Screen side") + "  ", padding=(12, 6))
        sd.pack(fill="x", pady=(6, 0))
        self.screen_side_var = tk.StringVar(value=self.settings.get("screen_side", "dealt"))
        for key, label in core.SCREEN_SIDES.items():
            ttk.Radiobutton(sd, text=t(label), variable=self.screen_side_var, value=key,
                            command=self.save_settings).pack(anchor="w")
        ttk.Label(sd, style="Muted.TLabel", wraplength=300, justify="left", text=t(core.SCREEN_SIDE_HELP)).pack(
            anchor="w", pady=(4, 0))

        right = ttk.Frame(box)
        right.grid(row=0, column=1, sticky="nwe")
        other = ttk.LabelFrame(right, text="  " + t("Sound and start") + "  ", padding=(12, 6))
        other.pack(fill="x")
        self.mute_var = tk.BooleanVar(value=self.settings["mute"])
        self.bg_var = tk.BooleanVar(value=self.settings["background"])
        ttk.Checkbutton(other, text=t("Mute sound"), variable=self.mute_var, command=self.save_settings).pack(anchor="w")
        # The Online tab's chime and flashing taskbar button (lobby/t5lobby/notify.py): a match to accept, someone in the room
        self.notify_var = tk.BooleanVar(value=bool(self.settings.get("notify", True)))
        # (1.1.7: challenges ring too; the label names them and invites)
        ttk.Checkbutton(other, text=t(
            "Sound and taskbar flash for lobby notifications"),
                        variable=self.notify_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w", pady=(4, 0))
        # (1.2.0) a match or tournament set: "Get ready for the next battle!"; a challenge or invite:
        # "A new challenger!" (from the unpacked game, lobby/t5lobby/announcer.py), a chime, own WAV or nothing
        # (lobby/t5lobby/notify.py "the sound for a found match"); radio buttons and buttons: Tab / arrows / Space
        if lobby_notify is not None:
            self._match_sound_box(other)
            self._match_sound_box(other, challenge=True)
        ttk.Checkbutton(other, text=t("Start minimized, without taking focus (for testing)"), variable=self.bg_var,
                        style=self.wrap_style("TCheckbutton", 440), command=self.save_settings).pack(anchor="w",
                                                                                                    pady=(4, 0))
        ttk.Label(other, text=t("Advanced: extra settings, one NAME=VALUE per line"), wraplength=self.px(440),
                  justify="left").pack(anchor="w", pady=(10, 2))
        self.env_text = tk.Text(other, height=3, width=44, font=("Consolas", 9))
        self.env_text.insert("1.0", self.settings["extra_env"])
        self.env_text.pack(anchor="w", fill="x")
        self.env_text.bind("<FocusOut>", lambda _e: (self.save_settings(), self._power_saving_changed(save=False)))

        replay_box = ttk.LabelFrame(right, text="  " + t("Replay folder") + "  ", padding=(12, 6))
        replay_box.pack(fill="x", pady=(6, 0))
        ttk.Label(replay_box, text=t(
            "Choose an existing folder for new replays. Leave this empty to use the default. "
            "Old replays stay where they are unless you choose to move them."),
            wraplength=self.px(390), justify="left", style="Muted.TLabel").pack(anchor="w")
        self.replay_dir_var = tk.StringVar(value=self.settings["replay_dir"])
        replay_entry = ttk.Entry(replay_box, textvariable=self.replay_dir_var, width=38)
        replay_entry.pack(fill="x", pady=(6, 4))
        replay_entry.bind("<Return>", lambda _e: self._apply_replay_folder())
        row = ttk.Frame(replay_box)
        row.pack(fill="x")
        ttk.Button(row, text=t("Browse..."), command=self._browse_replay_folder).pack(side="left")
        ttk.Button(row, text=t("Apply folder"), command=self._apply_replay_folder).pack(
            side="left", padx=(6, 0))
        ttk.Button(replay_box, text=t("Use default folder"), command=self._default_replay_folder).pack(
            anchor="w", pady=(4, 0))
        self.replay_dir_hint = ttk.Label(replay_box, wraplength=self.px(390), justify="left")
        self.replay_dir_hint.pack(anchor="w", pady=(4, 0))
        self._replay_folder_status()

        # One "Internal resolution" like an emulator's (PS3_INTERNAL_RES, docs/RENDER_PERF.md
        # "Internal resolution"): below Native for weak graphics cards, above for big screens.
        gfx = ttk.LabelFrame(right, text="  " + t("Internal resolution") + "  ", padding=(12, 6))
        gfx.pack(fill="x", pady=(6, 0))
        # (Auto on integrated graphics until the player picks a step: core.Settings.internal_res_choice)
        self.internal_res_var = tk.StringVar(value=self.settings.internal_res_choice())
        keys = list(core.INTERNAL_RES)
        for part in (keys[:3], keys[3:6], keys[6:]):      # Lowest..Native / 1080p..4K / Auto
            row = ttk.Frame(gfx)
            row.pack(anchor="w")
            for key in part:
                ttk.Radiobutton(row, text=t(core.INTERNAL_RES[key][0]), value=key, variable=self.internal_res_var,
                                command=self._internal_res_changed).pack(side="left", padx=(0, 14))
        self.internal_res_hint = ttk.Label(gfx, style="Muted.TLabel", wraplength=390, justify="left")
        self.internal_res_hint.pack(anchor="w", pady=(4, 0))
        # above Auto's step on integrated graphics: in the warning colour, not in the muted hint (core.igpu_res_text)
        self.internal_res_warn = ttk.Label(gfx, style="warn.TLabel", wraplength=390, justify="left")
        self._internal_res_changed(save=False)

        # Like Tekken 6 Native Online's input delay option (T5_RB_NET_DELAY, docs/NETPLAY.md
        # "Input delay"): Auto follows the ping; a fixed value counts when both players chose it.
        net = ttk.LabelFrame(right, text="  " + t("Online input delay") + "  ", padding=(12, 6))
        net.pack(fill="x", pady=(6, 0))
        self.input_delay_var = tk.StringVar(value=self.settings["input_delay"]
                                            if self.settings["input_delay"] in core.INPUT_DELAYS else "auto")
        row = ttk.Frame(net)
        row.pack(anchor="w")
        for key, label in core.INPUT_DELAYS.items():
            ttk.Radiobutton(row, text=t(label), value=key, variable=self.input_delay_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        ttk.Label(net, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Frames. Auto: 1 up to about 60 ms ping, 2 above. 0/1/2 count only when your opponent "
            "picked the same, otherwise Auto. Ranked matches always use 2.")).pack(anchor="w", pady=(4, 0))
        # Online feel (T5_RB_NET_FEEL, docs/NETPLAY.md "Online feel and rollback capacity"): how Auto picks
        self.online_feel_var = tk.StringVar(value=self.settings["online_feel"]
                                            if self.settings["online_feel"] in core.ONLINE_FEELS else "balanced")
        row = ttk.Frame(net)
        row.pack(anchor="w", pady=(8, 0))
        ttk.Label(row, text=t("Online feel:")).pack(side="left", padx=(0, 10))
        for key, label in core.ONLINE_FEELS.items():
            ttk.Radiobutton(row, text=t(label), value=key, variable=self.online_feel_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        ttk.Label(net, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "For Auto. Responsive: the least delay. Balanced: one frame more when a PC cannot keep up with its "
            "rollbacks. Smooth: more delay, fewer and smaller rollbacks. Different choices meet at Balanced.")).pack(
            anchor="w", pady=(2, 0))
        self.net_line_var = tk.BooleanVar(value=bool(self.settings.get("net_line", False)))
        ttk.Checkbutton(net, text=t("Show the connection line in online matches (ping, delay, rollbacks; F3 in "
                                    "the game)"), variable=self.net_line_var,
                        style=self.wrap_style("TCheckbutton", 500), command=self.save_settings).pack(
            anchor="w", pady=(8, 0))
        # Win records (lobby/t5lobby/server/records.py, docs/ONLINE.md "Win records in the match"): the game's own
        # PLAYER DATA bar, like an arcade cabinet's; both players must allow it (the two games write the same)
        self.hud_records_var = tk.BooleanVar(value=self.settings.get("hud_records", True) is not False)
        ttk.Checkbutton(net, text=t("Show win records in online matches (wins, losses and win rate on the select and "
                                    "VS screens)"), variable=self.hud_records_var,
                        style=self.wrap_style("TCheckbutton", 500), command=self.save_settings).pack(
            anchor="w", pady=(8, 0))
        ttk.Label(net, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Ranked matches show the ranked record, other matches the record of all matches. Off: neither "
            "player's record is shown in your matches.")).pack(anchor="w", pady=(2, 0))
        # docs/NETPLAY.md "Getting a direct connection": a forwarded game port lets the opponent's punches in
        self.router_ports_var = tk.BooleanVar(value=bool(self.settings.get("router_ports", True)))
        ttk.Checkbutton(net, text=t("Open the game's port on my router during online matches (UPnP / NAT-PMP / PCP)"),
                        variable=self.router_ports_var, style=self.wrap_style("TCheckbutton", 500),
                        command=self.save_settings).pack(anchor="w", pady=(8, 0))
        ttk.Label(net, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Helps the direct connection when your opponent's router is strict. The port is open only while "
            "you play and is closed again afterwards.")).pack(anchor="w", pady=(2, 0))

        # Discord Rich Presence (lobby/t5lobby/discord_rpc.py, docs/ONLINE.md): off unless the player turns it on.
        # Only offered when this copy has a Discord application id: without one it could do nothing (no dead setting).
        if self._discord_ready():
            dc = ttk.LabelFrame(right, text="  " + t("Discord") + "  ", padding=(12, 6))
            dc.pack(fill="x", pady=(6, 0))
            self.discord_var = tk.BooleanVar(value=bool(self.settings.get("discord_presence", False)))
            ttk.Checkbutton(dc, text=t("Show what I play in my Discord status (Rich Presence)"),
                            variable=self.discord_var, command=self.save_settings).pack(anchor="w")
            ttk.Label(dc, style="Muted.TLabel", wraplength=300, justify="left", text=t(
                "\"In lobby\", \"Searching ranked\" or your match (fighters, ranked set score) with a timer, through "
                "the Discord app on this PC. Without Discord running nothing happens.")).pack(anchor="w", pady=(2, 0))

        # Profile picture (docs/ONLINE.md "Profile picture"): the customized fighter on the own profile card, this PC only
        ppc = ttk.LabelFrame(right, text="  " + t("Profile picture") + "  ", padding=(12, 6))
        ppc.pack(fill="x", pady=(6, 0))
        self.profile_pic_var = tk.BooleanVar(value=bool(self.settings.get("profile_pic", True)))
        ttk.Checkbutton(ppc, text=t("Show a picture of my customized fighter on my own profile card"),
                        variable=self.profile_pic_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w")
        ttk.Label(ppc, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "The launcher takes it by itself with a short hidden game when your fighter's customization changed. "
            "It stays on this PC: nothing is sent to the server and no other player sees it.")).pack(
            anchor="w", pady=(4, 0))

        # Spectators (docs/SPECTATE.md): who may watch this player's online matches, live, a few seconds late
        spc = ttk.LabelFrame(right, text="  " + t("Spectators") + "  ", padding=(12, 6))
        spc.pack(fill="x", pady=(6, 0))
        self.spectators_var = tk.BooleanVar(value=bool(self.settings.get("spectators", True)))
        self.spectators_ranked_var = tk.BooleanVar(value=bool(self.settings.get("spectators_ranked", False)))
        self.auto_spectate_var = tk.BooleanVar(value=self.settings.get("auto_spectate", False) is True)
        self.auto_watch_table_var = tk.BooleanVar(value=self.settings.get("auto_watch_table", True) is not False)
        ttk.Checkbutton(spc, text=t("Friends and room visitors may watch my online matches"),
                        variable=self.spectators_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w")
        ttk.Checkbutton(spc, text=t("Also my ranked matches"), variable=self.spectators_ranked_var,
                        style=self.wrap_style("TCheckbutton", 440), command=self.save_settings).pack(anchor="w",
                                                                                                    pady=(4, 0))
        ttk.Label(spc, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "They see the match a few seconds late, in their own game. Only when both players allow it; a ranked "
            "match only when both allow ranked too.")).pack(anchor="w", pady=(4, 0))
        # the room's table (docs/SPECTATE.md "Automatically watch your room's table"; on by default; the Online
        # tab's room row has the same box)
        ttk.Checkbutton(spc, text=t("Automatically watch the match at my room's table while I wait for my turn"),
                        variable=self.auto_watch_table_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w", pady=(4, 0))
        ttk.Checkbutton(spc, text=t("Automatically watch matches while idle"), variable=self.auto_spectate_var,
                        style=self.wrap_style("TCheckbutton", 440), command=self.save_settings).pack(anchor="w",
                                                                                                    pady=(4, 0))

        # Unlocks (T5_UNLOCK_STAGES / T5_UNLOCK_ITEMS / T5_UNLOCK_JINPACHI, docs/DIRECTFIGHT.md "Unlocks"): offline
        # only; the game never changes the save for them. An online game answers as a fresh save does, on both PCs
        # (Jinpachi and Random: by the match kind, casual yes, ranked no -- T5_NET_UNLOCKS from the lobby).
        unl = ttk.LabelFrame(right, text="  " + t("Unlocks") + "  ", padding=(12, 6))
        unl.pack(fill="x", pady=(6, 0))
        self.unlock_stages_var = tk.BooleanVar(value=bool(self.settings.get("unlock_stages")))
        self.arcade_t5_stages_var = tk.BooleanVar(value=bool(self.settings.get("arcade_t5_stages", False)))
        self.unlock_items_var = tk.BooleanVar(value=bool(self.settings.get("unlock_items")))
        self.unlock_jinpachi_var = tk.BooleanVar(value=bool(self.settings.get("unlock_jinpachi")))
        ttk.Checkbutton(unl, text=t("Unlock all stages (the Tekken 5 stages, without clearing Arcade)"),
                        variable=self.unlock_stages_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w")
        ttk.Checkbutton(unl, text=t("Arcade Mode with the Tekken 5 stages"),
                        variable=self.arcade_t5_stages_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w", pady=(4, 0))
        ttk.Checkbutton(unl, text=t("Unlock Jinpachi and Random select (without clearing Arcade)"),
                        variable=self.unlock_jinpachi_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w", pady=(4, 0))
        ttk.Checkbutton(unl, text=t("Unlock all customization items (free in the item shop)"),
                        variable=self.unlock_items_var, style=self.wrap_style("TCheckbutton", 440),
                        command=self.save_settings).pack(anchor="w", pady=(4, 0))
        ttk.Label(unl, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Offline only (Arcade, VS, Practice and the rest). Your save is not changed; items you take for free "
            "stay yours (the save is backed up first, in save-backups). Online, both players always get the "
            "same stages; Jinpachi and Random are there in casual matches and rooms, not in ranked.")).pack(
            anchor="w", pady=(4, 0))

        # Costume slots (online only; launcher/costume_slots.py, docs/PLAN_NEXT.md): up to three saved looks. The one
        # picked here is what online games wear; the offline game and its save are not changed by picking.
        cslots = ttk.LabelFrame(right, text="  " + t("Costume slots (online)") + "  ", padding=(12, 6))
        cslots.pack(fill="x", pady=(6, 0))
        self.costume_slot_var = tk.StringVar(value=self.costume_slot_label())
        self.costume_slot_combo = ttk.Combobox(cslots, state="readonly", textvariable=self.costume_slot_var,
                                               values=self.costume_slot_choices(), width=34)
        self.costume_slot_combo.pack(anchor="w")
        self.costume_slot_combo.bind("<<ComboboxSelected>>", lambda _e: self.pick_costume_slot())
        # (stacked, not side by side: the window's width is the widest screen's, and German labels are long)
        ttk.Button(cslots, text=t("Save my costumes to this slot"), command=self.save_costume_slot).pack(
            anchor="w", pady=(6, 0))
        ttk.Button(cslots, text=t("Load this slot into my save"), command=self.load_costume_slot).pack(
            anchor="w", pady=(4, 0))
        self.costume_slot_note = ttk.Label(cslots, style="Muted.TLabel", wraplength=300, justify="left", text=t(
            "Pick the look online games use. Save copies your current offline costumes into the slot; load copies "
            "a slot into your offline save (the old save is backed up first). Offline play is not affected."))
        self.costume_slot_note.pack(anchor="w", pady=(4, 0))

        ctl = ttk.LabelFrame(box, text="  " + t("Controls") + "  ", padding=(12, 6))
        ctl.grid(row=1, column=0, columnspan=2, sticky="nwe", pady=(14, 0))
        # Set the buttons of pads, arcade sticks and hitboxes here instead of editing controls.ini (controls_ui.py)
        cbar = ttk.Frame(ctl)
        cbar.pack(fill="x", pady=(0, 6))
        self.controls_btn = ttk.Button(cbar, text=t("Set up controllers…"), command=self.open_controls,
                                       state="normal" if controls_ui else "disabled")
        self.controls_btn.pack(side="left")
        ttk.Label(cbar, style="Muted.TLabel", wraplength=self.px(640), justify="left", text="  " + (
            t("Pick a pad, stick or hitbox, press the buttons you want for 1 2 3 4 and the rest, "
              "or start from a layout.") if controls_ui else t("(needs the lobby files, which are missing)"))).pack(
            side="left")
        vibration = ttk.LabelFrame(ctl, text="  " + t("Controller vibration") + "  ", padding=(10, 4))
        vibration.pack(anchor="w", pady=(0, 8))
        self.vibration_var = tk.StringVar(value=self.settings["controller_vibration"])
        row = ttk.Frame(vibration)
        row.pack(anchor="w")
        for value, label in core.VIBRATION_MODES.items():
            ttk.Radiobutton(row, text=t(label), value=value, variable=self.vibration_var,
                            command=self.save_settings).pack(side="left", padx=(0, 14))
        ttk.Label(vibration, style="Muted.TLabel", wraplength=self.px(860), justify="left", text=t(
            "Auto: as the game does it (the European version vibrates, the US version does not). Xbox controllers only."
        )).pack(anchor="w", pady=(2, 0))
        tv = ttk.Treeview(ctl, columns=("ps3", "kb", "pad"), show="tree headings", height=len(CONTROLS),
                          selectmode="none")
        tv.heading("#0", text=t("Action (Tekken default)"))
        tv.heading("ps3", text=t("PS3 button"))
        tv.heading("kb", text=t("Keyboard"))
        tv.heading("pad", text=t("Xbox controller"))
        tv.column("#0", width=self.px(260), stretch=False)        # (wide enough for every language)
        for c in ("ps3", "kb", "pad"):
            tv.column(c, width=self.px(190))
        for a, p, k, x in CONTROLS:
            tv.insert("", "end", text=t(a), values=(t(p), t(k), t(x)))
        tv.pack(fill="x")
        ttk.Label(ctl, style="Muted.TLabel", wraplength=860, justify="left", text=t(
            "Keyboard and the first XInput controller both drive player 1 (they are combined). The keyboard "
            "only counts while the game window has focus. The game's own Options menu can change the button "
            "layout for offline play; online games use the launcher's buttons only.")).pack(anchor="w", pady=(6, 0))
        ttk.Label(ctl, style="Muted.TLabel", wraplength=860, justify="left", text=t(
            "In this window, on the Online tab, a controller or arcade stick works without mouse or keyboard: "
            "Cross / A accepts a match or rematch and starts a search, Circle / B declines, leaves or stops the "
            "search. It only counts while this window is in front, and only after the button was let go for a "
            "moment. Which stick button is Cross follows your controls.ini.")).pack(anchor="w", pady=(4, 0))
        box.columnconfigure(0, weight=1)
        box.columnconfigure(1, weight=1)
        self.settings_scroll.adopt()        # (the Restart now button too: it is made already, shown later)

    def _language_box(self, parent):
        """Auto, then every language in its own name (English, Deutsch, Español, 한국어, ...): someone who cannot
        read the current language still finds theirs. The texts are built once, so a change applies after a
        restart."""
        lang = ttk.LabelFrame(parent, text="  " + t("Language") + "  ", padding=(12, 6))
        lang.pack(fill="x", pady=(6, 0))
        self.language_choice = core.i18n.canonical(self.settings["language"]) or "auto"   # what this run started with
        self.language_var = tk.StringVar(value=self.language_choice)
        grid = ttk.Frame(lang)
        grid.pack(anchor="w")
        per_row = 4
        for i, (key, label) in enumerate(core.LANGUAGE_CHOICES):
            text = t(label) if key == "auto" else label          # (a language's own name stays as it is)
            style = "TRadiobutton"
            family = core.i18n.font_of(key)                     # 한국어 / 日本語 in a font made for them
            if family:
                style = f"Lang{key}.TRadiobutton"
                ttk.Style(self).configure(style, font=(family, 10))
            rb = ttk.Radiobutton(grid, text=text, value=key, variable=self.language_var, style=style,
                                 command=self.language_changed)
            if key == "auto":
                rb.grid(row=0, column=0, columnspan=per_row, sticky="w")
            else:
                rb.grid(row=1 + (i - 1) // per_row, column=(i - 1) % per_row, sticky="w", padx=(0, 14))
        self.lang_note = tk.StringVar(value="")
        note = ttk.Frame(lang)
        note.pack(anchor="w", fill="x")
        ttk.Label(note, textvariable=self.lang_note, style="Muted.TLabel", wraplength=300, justify="left").pack(
            side="left")
        self.restart_btn = ttk.Button(note, text=t("Restart now"), command=self.restart_launcher)

    def language_changed(self):
        self.save_settings()
        if self.language_var.get() == self.language_choice:
            self.lang_note.set("")
            self.restart_btn.pack_forget()
        else:
            self.lang_note.set(t("The language changes when the launcher starts again."))
            self.restart_btn.pack(side="left", padx=(8, 0))

    def restart_launcher(self):
        """Close this launcher and start a new one (the new language applies from the first window on)."""
        if self.readonly:
            return
        if self.build:
            dialogs.show_info(APP_TITLE, t("A build is running. Stop it first, or restart the launcher by hand "
                                           "when it is done."), parent=self)
            return
        if self.game and self.game.running():
            dialogs.show_info(APP_TITLE, t("Close the game first."), parent=self)
            return
        self.restart_requested = True
        self.on_close()

    # ------------------------------------------------------------------ inputs
    def browse(self, kind):
        if kind == "pkg":
            p = filedialog.askopenfilename(title=t("Choose your Tekken 5 DR Online package"),
                                           filetypes=[(t("PS3 package"), "*.pkg"), (t("All files"), "*.*")])
            if p:
                self.pkg_var.set(os.path.normpath(p))
                # the .rap usually sits next to the package
                if not self.rap_var.get():
                    d = os.path.dirname(p)
                    raps = [f for f in os.listdir(d) if f.lower().endswith(".rap")]
                    match = [f for f in raps if core.build_game.CONTENT_ID in f] or raps
                    if match:
                        self.rap_var.set(os.path.join(os.path.normpath(d), match[0]))
        else:
            p = filedialog.askopenfilename(title=t("Choose your license (.rap)"),
                                           filetypes=[(t("PS3 license"), "*.rap"), (t("All files"), "*.*")])
            if p:
                self.rap_var.set(os.path.normpath(p))
        self.refresh_inputs()

    def refresh_inputs(self):
        if self.readonly:
            self.settings.save = lambda: None      # screenshots never write settings
        pkg, rap = self.pkg_var.get().strip().strip('"'), self.rap_var.get().strip().strip('"')
        if (not updater.managed() and not pkg and not rap and not self.settings["pkg"]
                and not getattr(self, "_searched", False)):
            # the first start: look for the game's files in Downloads, the Desktop ... -- in a thread (a large
            # or cloud-synced folder took seconds, with the window frozen)
            self._searched = True

            def work():
                found = core.find_candidates()

                def show():
                    fp, fr = found
                    if not self.pkg_var.get().strip() and fp:
                        self.pkg_var.set(fp)
                    if not self.rap_var.get().strip() and fr:
                        self.rap_var.set(fr)
                    self.refresh_inputs()
                try:
                    self.after(0, show)
                except (RuntimeError, tk.TclError):
                    pass
            threading.Thread(target=work, name="find-game-files", daemon=True).start()
        _ok, lvl, txt = core.describe_pkg(pkg, self.settings.out_dir)
        if pkg and lvl != "error" and self._peek_keys():
            txt += "  ·  " + t("checking the game version inside the package…")
        self.pkg_info.set(("✔ " if lvl == "ok" else "⚠ " if lvl == "warn" else "") + txt)
        self.pkg_lbl.configure(style=f"{lvl}.TLabel" if pkg else "Muted.TLabel")
        _ok, lvl, txt = core.describe_rap(rap, pkg)
        self.rap_info.set(("✔ " if lvl == "ok" else "⚠ " if lvl == "warn" else "") + txt)
        self.rap_lbl.configure(style=f"{lvl}.TLabel" if rap else "Muted.TLabel")
        self.settings["pkg"], self.settings["rap"] = pkg, rap
        self.settings.save()

    def _peek_keys(self):
        """A release folder before its first build has no keys/ps3.keys, so the Build tab could not look inside the
        chosen package and a v01.01 package showed no warning until the build failed (1.1.5/1.1.6, GitHub #20/#21).
        Make the key file in the background, as BUILD GAME's keys step would (core.make_peek_keys), then check the
        package again. Once per output folder; True while it runs."""
        out = self.settings.out_dir
        job = getattr(self, "_peek_job", None)
        if job is not None and job["out"] == out:
            return job["running"]
        if self.readonly or updater.managed() or not core.peek_needs_keys(out):
            return False
        job = self._peek_job = {"out": out, "running": True}

        def work():
            ok, detail = core.make_peek_keys(out)
            core.log(f"package check: key file {'made' if ok else 'NOT made'} before the build ({detail})")

            def done():
                job["running"] = False
                self.refresh_inputs()
            try:
                self.after(0, done)
            except (RuntimeError, tk.TclError):
                pass
        threading.Thread(target=work, name="peek-keys", daemon=True).start()
        return True

    # ------------------------------------------------------------------ prerequisites
    def refresh_prereqs(self):
        self.status.set(t("Checking build tools…"))

        def work():
            items = core.prereqs.check()
            self.after(0, lambda: self._show_prereqs(items))
        threading.Thread(target=work, daemon=True).start()

    def _show_prereqs(self, items):
        self.prereq_items = items
        self.tools_tv.delete(*self.tools_tv.get_children())
        for it in items:
            self.tools_tv.insert("", "end", text=core.translate_message(it["name"]),
                                 values=("✔ " + t("ok") if it["ok"] else "✖ " + t("missing"),
                                         core.translate_message(it["detail"])),
                                 tags=("good" if it["ok"] else "bad",))
        missing = [it for it in items if not it["ok"]]
        self.install_btn.configure(state="normal" if any(it["install"] for it in missing) else "disabled")
        if missing:
            self.tools_sum.set("✖ " + t("Missing: {names}", names=", ".join(
                core.translate_message(it["name"]) for it in missing)))
            self.tools_sum_lbl.configure(style="error.TLabel")
            self.toggle_tools(True)
        else:
            self.tools_sum.set("✔ " + t("Everything the build needs is installed."))
            self.tools_sum_lbl.configure(style="ok.TLabel")
        if missing and not any(it["install"] for it in missing) and core.prereqs.release_missing():
            # (a release folder lacking parts of the zip: nothing to install -- the Build tab says to extract again)
            self.status.set(t("This folder is incomplete: extract the release zip again (see the Build tab)."))
            return
        self.status.set(t("All build tools found.") if not missing else
                        t("{count} build tool(s) missing -- click 'Install missing…'.", count=len(missing)))

    def toggle_tools(self, show=None):
        self.tools_shown = (not self.tools_shown) if show is None else show
        if self.tools_shown:
            self.tools_tv.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
            self.details_btn.configure(text=t("Hide details"))
        else:
            self.tools_tv.grid_remove()
            self.details_btn.configure(text=t("Details"))

    def install_missing(self):
        if self.readonly:
            return
        ids = []
        for it in getattr(self, "prereq_items", []):
            if not it["ok"] and it["install"] and it["install"] not in ids:
                ids.append(it["install"])
        if not ids:
            return
        lines = []
        for i in ids:
            if i == "Microsoft.VisualStudio.2022.BuildTools":
                lines.append("• " + t("Microsoft Visual Studio 2022 Build Tools: the C++ compiler parts only "
                                         "(MSVC x64, Windows SDK, CMake, Clang). Download about 2.5 GB, about 7 GB "
                                         "on disk, 10-20 minutes. You accept Microsoft's license terms for the Build "
                                         "Tools (visualstudio.microsoft.com/license-terms)."))
            elif i == "Git.Git":
                lines.append("• " + t("Git for Windows (about 70 MB download)."))
            else:
                lines.append(f"• {i}")
        if not dialogs.ask_yes_no(
                t("Install build tools"),
                t("The build needs these free tools from their makers, installed with Windows' own installer "
                  "(winget):\n\n{tools}\n\nWindows will ask for administrator permission. A console window shows "
                  "the progress.\n\nInstall now?", tools="\n\n".join(lines)), parent=self):
            return
        cmds = [core.prereqs.install_command(i) for i in ids]

        def work():
            for c in cmds:
                try:
                    import subprocess
                    subprocess.run(c, creationflags=0x00000010)   # CREATE_NEW_CONSOLE: the player sees it
                except OSError as e:
                    self.after(0, lambda e=e: dialogs.show_error(
                        t("Install failed"), t("Could not start the installer:\n{error}\n\nIs winget (App "
                                               "Installer) available? On Windows 10 install 'App Installer' from "
                                               "the Microsoft Store.", error=e), parent=self))
                    return
            self.after(0, self.refresh_prereqs)
        threading.Thread(target=work, daemon=True).start()
        self.status.set(t("Installer running in its own window…"))

    # ------------------------------------------------------------------ build
    def start_build(self, steps=None, force_allowed=False):
        if self.build or (self.readonly and not force_allowed):
            return
        if self.game and self.game.running():
            dialogs.show_info(APP_TITLE, t("Close the game first."), parent=self)
            return
        if self.settings.get("gpu_build_warning", True):
            warning = gpu_support.build_warning()
            if warning and not dialogs.ask_yes_no(t(warning["title"]),
                                                  t(warning["message"], **warning["values"]), parent=self):
                return
        self.refresh_inputs()
        self.error.set("")
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        scheduled = steps or core.build_game.DEFAULT_STEPS
        for s in self.step_state:
            self.step_state[s] = "pending" if s in scheduled else "skip"
            self._paint_step(s)
        self.progress["value"] = 0
        self.build = core.BuildRun(self.settings["pkg"], self.settings["rap"], self.settings.out_dir,
                                   force=self.force_var.get(), steps=steps, low_priority=self.lowprio_var.get())
        self._update_play_buttons()
        try:
            self.build.start()
        except OSError as e:
            self.build = None
            self._update_play_buttons()
            self.error.set(t("Could not start the build: {error}", error=e))
            return
        self.build_t0 = time.time()
        core.log(f"build started: steps {' '.join(steps) if steps else 'all'}, redo {self.force_var.get()}, "
                 f"low priority {self.lowprio_var.get()}, output {self.settings.out_dir}")
        set_big_state(self.build_btn, False)
        self.cancel_btn.configure(state="normal")
        self.status.set(t("Building…"))
        self._compile_status = False

    def cancel_build(self):
        if self.build:
            self.build.cancel()

    def skip_warmup(self):
        """Skip warm-up (the Shaders step): tools/shader_warmup.py ends, the build finishes as built."""
        skipped = False
        if self.build and self.cur_step == "shaders":
            skipped = self.build.skip_warmup()
        elif getattr(self, "_warmup_out", None):
            skipped = core.warmup.controller(self._warmup_out).skip()
        if skipped:
            self.skip_btn.configure(state="disabled", text=t("Skipping…"))
            core.log("build: shader warm-up skipped by the player")

    def _poll_warmup(self):
        out = getattr(self, "_warmup_out", None)
        if out is None:
            out = core.warmup.running_out()
            if out is None:
                return
            self._warmup_out = out
            if not self.build:
                self._show_skip_btn(True)
        if core.warmup.controller(out).running():
            self.status.set(t("Preparing shaders... (Skip)"))
        else:
            self._warmup_out = None
            if not self.build:
                self._show_skip_btn(False)
                self.status.set(t("Build finished."))

    def _show_skip_btn(self, show):
        try:
            if show:
                self.skip_btn.configure(state="normal", text=t("Skip warm-up"))
                self.skip_btn.grid(row=2, column=2, sticky="e")
            else:
                self.skip_btn.grid_remove()
        except tk.TclError:
            pass

    def _paint_step(self, s):
        st = self.step_state[s]
        style = {"running": "StepRun.TLabel", "done": "StepDone.TLabel", "skip": "StepDone.TLabel",
                 "failed": "StepFail.TLabel"}.get(st, "Step.TLabel")
        self.step_lbls[s].configure(text=f"{GLYPH[st]} {t(core.STEP_TITLES[s])}", style=style)

    def _overall(self):
        total = sum(core.STEP_WEIGHT.values())
        done = sum(core.STEP_WEIGHT[s] for s, st in self.step_state.items() if st in ("done", "skip"))
        if self.cur_step and self.step_state.get(self.cur_step) == "running":
            done += core.STEP_WEIGHT[self.cur_step] * min(self.sub, 0.98)
        return done / total

    def _append_log(self, line, tag=None):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n", tag or ())
        n = int(self.log.index("end-1c").split(".")[0])
        if n > 3000:
            self.log.delete("1.0", f"{n - 3000}.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _drain_build(self):
        b = self.build
        ended = None
        for _ in range(400):
            try:
                ev, val = b.events.get_nowait()
            except Exception:
                break
            if ev == "line":
                tag = "step" if core.RE_STEP.match(val) else "err" if val.startswith("ERROR:") else None
                self._append_log(val, tag)
            elif ev == "step":
                if self.cur_step and self.step_state[self.cur_step] == "running":
                    self.step_state[self.cur_step] = "done"
                    self._paint_step(self.cur_step)
                self.cur_step, self.sub, self.step_t0 = val, 0.0, time.time()
                self.step_state[val] = "running"
                self._paint_step(val)
                self._show_skip_btn(val == "shaders")
            elif ev == "skip" and val:
                self.step_state[val] = "skip"
                self._paint_step(val)
                if val == "shaders":
                    self._show_skip_btn(False)            # (already warmed for this build)
            elif ev == "sub":
                self.sub = val
            elif ev == "error":
                self.error.set(core.translate_message(val))
                core.log(f"build error: {val}")
            elif ev == "end":
                ended = val
        if self.cur_step and self.step_state.get(self.cur_step) == "running":
            n = core.build_game.STEPS.index(self.cur_step) + 1
            el = int(time.time() - self.step_t0)
            # a translation step that printed nothing for minutes gets a second line saying so (and what to do)
            hint = b.quiet_hint()
            # the compile step: files done, time left, and why only a few run at once (1.2.4, low free memory)
            files, note = b.compile_text()
            extra = [x for x in (files, note, hint) if x]
            self.detail.set(t("Step {n} of {total}: {title}  —  {elapsed}", n=n, total=len(core.build_game.STEPS),
                              title=t(core.STEP_TITLES[self.cur_step]), elapsed=core.clock(el))
                            + (f"  ({int(self.sub * 100)}%)" if self.sub else "") + "".join("\n" + x for x in extra))
            if files:
                self.status.set(files)                  # the status bar too: "Building…" alone looked stuck
                self._compile_status = True
            elif getattr(self, "_compile_status", False):
                self.status.set(t("Building…"))
                self._compile_status = False
        self.progress["value"] = int(self._overall() * 1000)
        if ended is not None:
            self._build_finished(ended)

    def _build_finished(self, code):
        el = int(time.time() - self.build_t0)
        core.log(f"build ended: exit code {code} after {el} s" + (f", {self.error.get()}" if self.error.get() else ""))
        if code == 0:
            for s, st in self.step_state.items():
                if st == "running":
                    self.step_state[s] = "done"
                self._paint_step(s)
            self.progress["value"] = 1000
            self.detail.set(t("Done in {elapsed}. Open the Play tab.", elapsed=core.clock(el)))
            self.status.set(t("Build finished."))
            if core.warmup.start(self.build.out):
                self._warmup_out = self.build.out
            self.refresh_rank_art()          # (the game is unpacked now: its rank plates for the Online tab)
        else:
            if self.cur_step and self.step_state.get(self.cur_step) == "running":
                self.step_state[self.cur_step] = "failed"
                self._paint_step(self.cur_step)
            if code == -1:
                self.detail.set(t("Cancelled. BUILD GAME continues where it stopped."))
                self.error.set("")
            else:
                self.detail.set(t("The build stopped. The message below says why; build.log has the details."))
                if not self.error.get():
                    self.error.set(t("The build failed. See the log above and build.log."))
            self.status.set(t("Build stopped."))
        self.build = None
        self._update_play_buttons()
        self.cur_step = None
        self._compile_status = False
        set_big_state(self.build_btn, True)
        self.cancel_btn.configure(state="disabled")
        self._show_skip_btn(False)
        if getattr(self, "_warmup_out", None):
            self._show_skip_btn(True)
            self._poll_warmup()
        self.refresh_game_state()

    # ------------------------------------------------------------------ play
    def game_state(self):
        return getattr(self, "_game_state", {"ok": False, "text": ""})

    def refresh_rank_art(self):
        """The game's rank plates for the Online tab (lobby/t5lobby/rank_art.py): read once from the unpacked game
        into <output>\\cache\\ranks, made at this display's sizes; all in a thread. Nothing when the game is not
        unpacked yet (the tab draws its own badges)."""
        theme = getattr(self, "theme", None)
        if theme is None:
            return
        from t5lobby import rank_art
        out = self.settings.out_dir
        rank_art.ART.set_folder(rank_art.folder_for(out))
        rank_art.ART.prepare(theme.plate_heights(theme.apply(self)), out_dir=out, after=self.after,
                             log=None if self.readonly else core.log)

    def profile_picture(self, fighter, fighter_id, opponent_id):
        """The Online tab asks for this player's profile pictures of `fighter` (docs/ONLINE.md "Profile picture";
        launcher/profile_pic.py). Called on a worker thread: no Tk here. -> profile_pic.refresh's result, or None
        when this is not the moment (a game, a build or the shader warm-up runs, the game is not built). Starts the
        short hidden capture game only when the cache has no picture for the save's customization; a game the
        player starts ends it at once (start_game)."""
        if self.readonly or self.build or (self.game and self.game.running()) or not self.game_state().get("ok"):
            return None
        out = self.settings.out_dir
        try:
            if core.warmup.running_out():
                return None
        except Exception:       # noqa: BLE001
            return None
        save = os.path.join(core.saves_dir(out), "NPUB30009-SYSNET", "SYS-DATA")
        if not os.path.isfile(save):
            return {"state": "none", "pics": [], "ran": 0}        # no offline save: nothing customized
        self._pic_stop.clear()
        extra = {k: v for k, v in self.settings.env_overrides().items() if k.upper().startswith("RSX_ADAPTER")}
        return profile_pic.refresh(out, fighter, fighter_id, opponent_id, save, stop=self._pic_stop, log=core.log,
                                   extra_env=extra)

    def game_exe(self):
        """The t5dr.exe start_game() runs (the Online tab's firewall hint checks the rules for exactly this path)."""
        return core.game_exe(self.settings.out_dir)

    def refresh_game_state(self):
        def work():
            try:
                st = core.game_state(self.settings.out_dir)
            except Exception:       # noqa: BLE001 -- launcher.log has it (log_thread_errors)
                self.after(0, self._start_waiting_search)      # (no state will come: the tab's hint, not silence)
                raise
            self.after(0, lambda: self._show_game_state(st))
        threading.Thread(target=work, daemon=True).start()

    def _show_game_state(self, st):
        self._game_state = st
        self.state_var.set(("✔ " if st["ok"] else "⚠ ") + st["text"])
        self.state_lbl.configure(style="ok.TLabel" if st["ok"] else "warn.TLabel")
        self._update_play_buttons()
        self._start_waiting_search()

    def _update_play_buttons(self):
        running = bool(self.game and self.game.running())
        if self.game_state().get("needs_rebuild"):
            # after an update that changes the game code: "Build the game once" (core.game_state)
            self.play_btn.configure(text=t("BUILD GAME"), command=self.build_from_play)
            set_big_state(self.play_btn, not running and not self.build)
        else:
            self.play_btn.configure(text=t("PLAY OFFLINE"), command=self.play)
            set_big_state(self.play_btn, self.game_state().get("ok") and not running and not self.build)
        self.stop_btn.configure(state="normal" if running else "disabled")

    def build_from_play(self):
        self.nb.select(self.tabs["build"])
        self.build_clicked()

    def build_clicked(self):
        self.battery_notice()
        self.start_build()

    def battery_notice(self):
        """Before Play or Build: on battery with a power setting that holds the processor back, say so
        (core.battery_warning). Only a hint: the player goes on with OK. -> True when it was shown."""
        try:
            warning = core.battery_warning()
        except Exception:       # noqa: BLE001 -- a hint must never stop a game or a build
            warning = None
        if not warning:
            return False
        dialogs.show_info(APP_TITLE, t(warning), parent=self)
        return True

    def open_controls(self):
        """Settings -> Set up controllers...: the Controls window (controls_ui.py)."""
        if controls_ui and not self.readonly:
            controls_ui.open_dialog(self)

    def _internal_res_changed(self, save=True):
        key = self.internal_res_var.get()
        if save:                                        # (a click: the player's own step from now on)
            self.settings["internal_res_set"] = True
        text = t(core.INTERNAL_RES_HINTS.get(key, ""))
        size = core.screen_size(core.window_center(self._hwnd()))
        gpu = core.last_gpu(self.settings.out_dir)      # (name, integrated) from the last game log, or None
        if key == "auto" and gpu and gpu[1] and not self.settings["internal_res_set"]:
            text += "\n" + t("Auto is the default on integrated graphics.")
        if size:
            match = core.internal_res_for_screen(*size)
            text += "\n" + t("Your screen: {width} x {height}. In fullscreen, {step} matches it.",
                             width=size[0], height=size[1], step=t(core.INTERNAL_RES[match][0]))
            if key == "auto" and gpu:
                text += "\n" + t("On this PC: {step}.", step=t(core.INTERNAL_RES[core.internal_res_auto(
                    size[0], size[1], gpu[1])][0]))
        self.internal_res_hint.configure(text=text)
        better = core.igpu_res_better(key, size, bool(gpu and gpu[1]))
        self.internal_res_warn.configure(text=core.igpu_res_text(t(core.INTERNAL_RES[key][0]),
                                                                 t(core.INTERNAL_RES[better][0])) if better else "")
        if better:
            self.internal_res_warn.pack(anchor="w", pady=(4, 0))
        else:
            self.internal_res_warn.pack_forget()
        if save:
            self.save_settings()

    def _graphics_preset(self, preset):
        """Settings -> Graphics: Lowest / Default (core.LOWEST_PRESET, core.DEFAULT_PRESET) into the boxes, saved."""
        if self.readonly:
            return
        core.apply_preset(self.settings, preset)
        self.settings["old_pc"] = "done"     # a preset chosen by hand: the Old PC settings never come by themselves
        self._refresh_graphics_vars()
        self.save_settings()

    def _discord_ready(self):
        """True when this copy has a Discord application id: the release's (lobby/t5lobby/data/discord.json) or a
        developer's own (settings "discord_app_id", T5_DISCORD_APP_ID). Settings shows the Discord box only then."""
        try:
            from t5lobby import discord_rpc
            return bool(discord_rpc.load_config(self.settings).get("application_id"))
        except ImportError:
            return False

    def power_saving_text(self):
        """What power saving does on this PC with the chosen setting (Settings hint, status line)."""
        key = self.power_var.get() if hasattr(self, "power_var") else self.settings["power_saving"]
        if key == "on":
            return True, t("On for this PC.")
        if key == "off":
            return False, t("Off.")
        on, why = core.power_saving_auto()
        if on:
            return True, t("Auto: on for this PC -- {reason}.", reason=t(why))
        return False, t("Auto: off for this PC (no battery, no mobile processor); the game turns it on "
                        "by itself if it runs on integrated graphics.")

    def _power_saving_changed(self, save=True):
        _on, text = self.power_saving_text()
        over = core.extra_env_override(self.settings, "power_saving")
        if over:      # Extra settings are applied last: they decide, whatever is chosen here
            text += "\n" + t("Extra settings below set {setting}: that wins over this choice.", setting=over)
        self.power_hint.configure(text=t(
            "No busy waiting and fewer worker threads: the processor stays cooler and keeps its speed, "
            "so the game holds 60 fps longer. The game itself is the same, online too.") + "\n" + text)
        if save:
            self.save_settings()

    def _replay_folder_status(self):
        folder, warning = self.settings.replay_dir_status()
        self.replay_dir_hint.configure(
            text=warning or t("Using replay folder: {folder}", folder=folder),
            style="warn.TLabel" if warning else "Muted.TLabel")
        return folder, warning

    # ------------------------------------------------------------------ Sound when a match is found
    def _match_sound_box(self, parent, challenge=False):
        snd = ttk.Frame(parent)
        snd.pack(anchor="w", fill="x", pady=(4, 0), padx=(18, 0))
        ttk.Label(snd, text=t("Sound for a challenge:") if challenge else t("Sound when a match is found:")).pack(anchor="w")
        prefix = "challenge_sound" if challenge else "match_sound"
        setting = "notify_challenge_sound" if challenge else "notify_sound"
        var = tk.StringVar(value=self.settings[setting])
        setattr(self, prefix + "_var", var)
        setattr(self, "_" + prefix + "_last", self.settings[setting])
        for key, label in (core.CHALLENGE_SOUNDS if challenge else core.MATCH_SOUNDS).items():
            ttk.Radiobutton(snd, text=t(label), value=key, variable=var,
                            style=self.wrap_style("TRadiobutton", 420),
                            command=lambda: self._match_sound_changed(challenge)).pack(anchor="w")
        row = ttk.Frame(snd)
        row.pack(anchor="w", pady=(4, 0))
        ttk.Button(row, text=t("Choose WAV file…"), command=lambda: self._choose_match_sound(challenge)).pack(side="left")
        play = ttk.Button(row, text=t("Play"), command=lambda: self._preview_match_sound(challenge))
        play.pack(side="left", padx=(6, 0))
        setattr(self, prefix + "_play", play)
        hint = ttk.Label(snd, wraplength=self.px(420), justify="left")
        hint.pack(anchor="w", pady=(4, 0))
        setattr(self, prefix + "_hint", hint)
        ttk.Label(snd, style="Muted.TLabel", wraplength=self.px(420), justify="left",
                  text=t(core.CHALLENGE_SOUND_HELP if challenge else core.MATCH_SOUND_HELP)).pack(anchor="w", pady=(2, 0))
        self._match_sound_status(challenge=challenge)

    def _match_sound_folder(self):
        return self.settings.settings_dir

    def _match_sound_problem(self, problem, challenge=False):
        template = N_("{problem} The chime is used instead.") if challenge else N_("{problem} The beep is used instead.")
        return t(template,
                 problem=t(core.MATCH_SOUND_PROBLEMS.get(problem, core.MATCH_SOUND_PROBLEMS["unreadable"])))

    def _match_sound_status(self, note=None, challenge=False):
        """The line under the choice: the player's WAV (or why the beep stands in), the announcer without a game."""
        prefix = "challenge_sound" if challenge else "match_sound"
        setting = "notify_challenge_sound" if challenge else "notify_sound"
        choice = getattr(self, prefix + "_var").get()
        text = ""
        if choice == "custom":
            _wav, problem = lobby_notify.custom_wav(self._match_sound_folder(), challenge=challenge)
            text = self._match_sound_problem(problem, challenge) if problem else t(
                "Your sound: {name}", name=self.settings.get(setting + "_name") or (
                    lobby_notify.CHALLENGE_WAV_NAME if challenge else lobby_notify.CUSTOM_WAV_NAME))
        elif choice == "announcer" and note == "no_game":
            text = (t("The announcer needs your built game (BUILD GAME): until then the chime plays.") if challenge
                    else t("The announcer needs your built game (BUILD GAME): until then the beep plays."))
        if note and note not in ("", "no_game") and choice == "custom":
            text = self._match_sound_problem(note, challenge)
        getattr(self, prefix + "_hint").configure(text=text)
        getattr(self, prefix + "_play").configure(state="disabled" if choice == "off" else "normal")

    def _match_sound_set(self, choice, challenge=False):
        prefix = "challenge_sound" if challenge else "match_sound"
        getattr(self, prefix + "_var").set(choice)
        setattr(self, "_" + prefix + "_last", choice)
        self.settings["notify_challenge_sound" if challenge else "notify_sound"] = choice
        self.save_settings()

    def _match_sound_changed(self, challenge=False):
        """A radio button: Your own WAV without a usable copy yet opens the file dialog first."""
        choice = getattr(self, "challenge_sound_var" if challenge else "match_sound_var").get()
        if self.readonly:
            return
        if choice == "custom" and lobby_notify.custom_wav(self._match_sound_folder(), challenge=challenge)[0] is None:
            if not self._choose_match_sound(challenge):
                return
        else:
            self._match_sound_set(choice, challenge)
        self._match_sound_status(challenge=challenge)

    def _choose_match_sound(self, challenge=False):
        """Choose WAV file...: the Windows file dialog; a WAV that fits is copied next to launcher.json and becomes
        the sound; one that does not -> the beep and why. Cancel keeps what was chosen. -> True when it was taken."""
        if self.readonly:
            return False
        path = filedialog.askopenfilename(parent=self, title=t("Choose a WAV sound"),
                                          filetypes=[(t("WAV sound"), "*.wav")])
        if not path:
            prefix = "challenge_sound" if challenge else "match_sound"
            getattr(self, prefix + "_var").set(getattr(self, "_" + prefix + "_last"))
            self._match_sound_status(challenge=challenge)
            return False
        problem = lobby_notify.install_custom_wav(path, self._match_sound_folder(), challenge=challenge)
        if problem:
            core.log(f"match sound: {os.path.basename(path)} refused ({problem})")
            self._match_sound_set("chime" if challenge else "beep", challenge)
            self._match_sound_status(challenge=challenge)
            getattr(self, "challenge_sound_hint" if challenge else "match_sound_hint").configure(
                text=self._match_sound_problem(problem, challenge))
            return False
        self.settings["notify_challenge_sound_name" if challenge else "notify_sound_name"] = os.path.basename(path)[:120]
        self._match_sound_set("custom", challenge)
        self._match_sound_status(challenge=challenge)
        return True

    def _preview_match_sound(self, challenge=False):
        """Play: the sound a found match would ring now (the beep where it would stand in)."""
        choice = getattr(self, "challenge_sound_var" if challenge else "match_sound_var").get()
        note = lobby_notify.preview_match_sound(choice, self.settings.out_dir, self._match_sound_folder(), challenge=challenge)
        self._match_sound_status(note, challenge)

    def _browse_replay_folder(self):
        if self.readonly:
            return
        folder = filedialog.askdirectory(parent=self, title=t("Replay folder"),
                                         initialdir=self.settings.replay_dir, mustexist=True)
        if folder:
            self.replay_dir_var.set(folder)

    def _default_replay_folder(self):
        if not self.readonly:
            self.replay_dir_var.set("")
            self._apply_replay_folder()

    def _apply_replay_folder(self):
        if self.readonly:
            return
        if self.game and self.game.running():
            dialogs.show_info(t("Replay folder"), t(
                "Close the running game before changing the replay folder."), parent=self)
            return
        source = self.settings.replay_dir
        self.settings["replay_dir"] = self.replay_dir_var.get()
        destination, warning = self._replay_folder_status()
        self.settings.save()
        same = os.path.normcase(os.path.realpath(source)) == os.path.normcase(os.path.realpath(destination))
        if warning:
            dialogs.show_info(t("Replay folder"), warning, parent=self)
        elif not same and os.path.isdir(source):
            try:
                with os.scandir(source) as entries:
                    have_replays = any(e.is_file() and e.name.endswith(replays.EXT) for e in entries)
                if have_replays and dialogs.ask_yes_no(t("Replay folder"), t(
                        "Move existing replays from {source} to {destination}? Choose No to leave them where they are.",
                        source=source, destination=destination), parent=self):
                    moved, retained = replays.move_replays(source, destination)
                    dialogs.show_info(t("Replay folder"), t(
                        "Moved {moved} replay file(s). {retained} file(s) remain in {source}; existing files were not replaced.",
                        moved=moved, retained=retained, source=source), parent=self)
            except OSError as error:
                dialogs.show_error(t("Replay folder"), t(
                    "Could not move replays: {error}. The original files have been kept.", error=error), parent=self)
        if hasattr(self, "replays"):
            self.replays.refresh()

    def _window_size_changed(self):
        """Display "custom": a valid size is saved (and the custom display picked); anything else is said, and the
        last valid size stays."""
        size = core.window_size(self.window_w_var.get(), self.window_h_var.get())
        if size:
            self.window_size_note.set("")
            if self.display_var.get() != core.CUSTOM_DISPLAY:
                self.display_var.set(core.CUSTOM_DISPLAY)
            self.save_settings()
        else:
            self.window_size_note.set(t(
                "Width {wmin}-{wmax} and height {hmin}-{hmax}, whole numbers. Until then the game uses "
                "{w} x {h}.", wmin=core.WINDOW_SIZE_MIN[0], wmax=core.WINDOW_SIZE_MAX[0],
                hmin=core.WINDOW_SIZE_MIN[1], hmax=core.WINDOW_SIZE_MAX[1], w=self.settings["window_w"],
                h=self.settings["window_h"]))

    def costume_slot_choices(self):
        """The Costume slots list: the offline save first (= no slot), then slots 1 to 3 with name and empty mark."""
        out = [t("Offline save (default)")]
        for row in costume_slots.state(self.settings.out_dir):
            name = f" · {row['name']}" if row["name"] else ""
            empty = "" if row["saved"] else " (" + t("empty") + ")"
            out.append(t("Slot {n}", n=row["slot"]) + name + empty)
        return out

    def costume_slot_label(self):
        active = costume_slots.read_index(self.settings.out_dir)["active"]
        return self.costume_slot_choices()[0 if active is None else active]

    def refresh_costume_slots(self):
        choices = self.costume_slot_choices()
        self.costume_slot_combo.configure(values=choices)
        self.costume_slot_var.set(self.costume_slot_label())

    def costume_slot_failed(self, error=None):
        if error is not None:
            core.log(f"costume slots: {error}")   # the reason goes to launcher.log; the player sees the sentence
        self.costume_slot_note.configure(text=t("That did not work: the slot is empty, or the save is missing or damaged."))

    def pick_costume_slot(self):
        index = self.costume_slot_combo.current()
        try:
            costume_slots.set_active(self.settings.out_dir, None if index <= 0 else index)
            self.costume_slot_note.configure(text=t("Online games now wear this look."))
            self.refresh_costume_slots()
        except (costume_slots.SlotError, OSError) as error:
            # keep the picked row: an empty slot must stay selected so that Save can fill it
            self.costume_slot_failed(error)
            self.costume_slot_combo.configure(values=self.costume_slot_choices())

    def save_costume_slot(self):
        index = self.costume_slot_combo.current()
        if index <= 0:
            self.costume_slot_note.configure(text=t("Pick slot 1 to 3 first; the offline save is not a slot."))
            return
        try:
            path = costume_slots.slot_file(self.settings.out_dir, index)
            if costume_slots.valid_copy(path) and not messagebox.askyesno(t("Costume slots (online)"), t(
                    "Replace the costumes in slot {n} with your current offline costumes? The slot's old costumes "
                    "are kept in save-backups first.", n=index)):
                return
            costume_slots.save_to_slot(self.settings.out_dir, index, core.offline_costume_save(self.settings.out_dir))
            self.costume_slot_note.configure(text=t("Your current costumes are saved in slot {n}.", n=index))
        except (costume_slots.SlotError, OSError) as error:
            self.costume_slot_failed(error)
        self.refresh_costume_slots()

    def load_costume_slot(self):
        index = self.costume_slot_combo.current()
        if index <= 0:
            self.costume_slot_note.configure(text=t("Pick slot 1 to 3 first; the offline save is not a slot."))
            return
        if not messagebox.askyesno(t("Load slot"), t(
                "Copy slot {n} over your offline costumes? Close the offline game first. The current costumes are "
                "backed up first.", n=index)):
            return
        try:
            costume_slots.load_slot(self.settings.out_dir, index, core.offline_costume_save(self.settings.out_dir))
            self.costume_slot_note.configure(text=t("Slot {n} is now your offline costumes.", n=index))
        except (costume_slots.SlotError, OSError) as error:
            self.costume_slot_failed(error)
        self.refresh_costume_slots()

    def picture_sides_state(self):
        """Sides of the screen can be set only with a format that leaves sides (4:3, Arcade 4:3)."""
        state = "normal" if self.picture_var.get() in core.PICTURE_43 else "disabled"
        for b in self.picture_sides_buttons:
            b.configure(state=state)

    def picture_changed(self):
        self.picture_sides_state()
        self.save_settings()

    def save_settings(self):
        if self.readonly:
            return
        self.settings["display"] = self.display_var.get()
        if hasattr(self, "window_w_var"):
            size = core.window_size(self.window_w_var.get(), self.window_h_var.get())
            if size:
                self.settings["window_w"], self.settings["window_h"] = size
        if hasattr(self, "picture_var"):
            self.settings["picture"] = self.picture_var.get()
            self.settings["picture_sides"] = self.picture_sides_var.get()
        if hasattr(self, "power_var"):
            self.settings["power_saving"] = self.power_var.get()
        if hasattr(self, "clips_var"):
            self.settings["clips"] = bool(self.clips_var.get())
        if hasattr(self, "vibration_var"):
            self.settings["controller_vibration"] = self.vibration_var.get()
        self.settings["internal_res"] = self.internal_res_var.get()
        self.settings["vsync"] = self.vsync_var.get()
        if hasattr(self, "stage_blur_var"):
            self.settings["stage_blur"] = self.stage_blur_var.get()
        for key, var in getattr(self, "graphics_vars", {}).items():
            self.settings[key] = var.get()
        self.settings["input_delay"] = self.input_delay_var.get()
        if hasattr(self, "training_var"):
            self.settings["training"] = self.training_var.get()
            self.settings["training_pos"] = self.training_pos_var.get()
            self.settings["training_all"] = bool(self.training_all_var.get())
            self.settings["training_online"] = bool(self.training_online_var.get())
            self.settings["vs_overlay"] = bool(self.vs_overlay_var.get())
        if hasattr(self, "practice_var"):
            self.settings["practice"] = bool(self.practice_var.get())
            label = self.practice_dummy_var.get()
            self.settings["practice_dummy"] = next(
                (k for k, v in self._practice_dummy_labels.items() if v == label), "game")
            label = self.practice_wakeup_var.get()
            self.settings["practice_wakeup"] = next(
                (k for k, v in self._practice_wakeup_labels.items() if v == label), "game")
        if hasattr(self, "auto_skip_var"):
            self.settings["auto_skip_offline"] = bool(self.auto_skip_var.get())
        if hasattr(self, "router_ports_var"):
            self.settings["router_ports"] = bool(self.router_ports_var.get())
        if hasattr(self, "online_feel_var"):
            self.settings["online_feel"] = self.online_feel_var.get()
            self.settings["net_line"] = bool(self.net_line_var.get())
        if hasattr(self, "hud_records_var"):
            self.settings["hud_records"] = bool(self.hud_records_var.get())
        if hasattr(self, "screen_side_var"):
            self.settings["screen_side"] = self.screen_side_var.get()
            self.settings["always_left"] = self.settings["screen_side"] == "left"
        if hasattr(self, "discord_var"):
            self.settings["discord_presence"] = bool(self.discord_var.get())
        if hasattr(self, "profile_pic_var"):
            self.settings["profile_pic"] = bool(self.profile_pic_var.get())
        if hasattr(self, "spectators_var"):
            self.settings["spectators"] = bool(self.spectators_var.get())
            self.settings["spectators_ranked"] = bool(self.spectators_ranked_var.get())
        if hasattr(self, "auto_spectate_var"):
            self.settings["auto_spectate"] = bool(self.auto_spectate_var.get())
        if hasattr(self, "auto_watch_table_var"):
            self.settings["auto_watch_table"] = bool(self.auto_watch_table_var.get())
        self.settings["mute"] = bool(self.mute_var.get())
        if hasattr(self, "notify_var"):
            self.settings["notify"] = bool(self.notify_var.get())
        if hasattr(self, "match_sound_var"):
            choice = self.match_sound_var.get()
            self.settings["notify_sound"] = choice if choice in core.MATCH_SOUNDS else "announcer"
        if hasattr(self, "challenge_sound_var"):
            choice = self.challenge_sound_var.get()
            self.settings["notify_challenge_sound"] = choice if choice in core.CHALLENGE_SOUNDS else "announcer"
        self.settings["background"] = bool(self.bg_var.get())
        self.settings["extra_env"] = self.env_text.get("1.0", "end").strip()
        self.settings["nickname"] = self.nick_var.get().strip()
        self.settings["low_priority"] = bool(self.lowprio_var.get())
        if hasattr(self, "unlock_stages_var"):
            self.settings["unlock_stages"] = bool(self.unlock_stages_var.get())
            self.settings["unlock_items"] = bool(self.unlock_items_var.get())
            self.settings["unlock_jinpachi"] = bool(self.unlock_jinpachi_var.get())
        if hasattr(self, "arcade_t5_stages_var"):
            self.settings["arcade_t5_stages"] = bool(self.arcade_t5_stages_var.get())
        if hasattr(self, "language_var"):
            self.settings["language"] = self.language_var.get()
        self.settings.save()

    def start_game(self, env=None):
        if self.readonly:
            return None
        if self.build:
            self.status.set(t("A build is running. Wait until it has finished, then start the game."))
            return None
        self.save_settings()
        if not self.game_state().get("ok"):
            return None
        if self.game and self.game.running():
            return self.game
        self._pic_stop.set()               # a hidden profile-picture game ends now (profile_picture)
        _folder, warning = self._replay_folder_status()
        if warning:
            dialogs.show_info(t("Replay folder"), warning, parent=self)
        g = core.GameRun(self.settings.out_dir, self.settings)
        try:
            pid = g.start(env, monitor_point=core.window_center(self._hwnd()))
        except OSError as e:
            dialogs.show_error(APP_TITLE, t("Could not start the game:\n{error}", error=e), parent=self)
            return None
        self.game = g
        self._playtime_start(g)
        self._dialogs_seen, self._dialog_text, self._dialog_box = 0, "", False
        core.log(f"game started: process {pid}, log {os.path.basename(g.log_path)}, settings give "
                 f"{', '.join(f'{k}={v}' for k, v in sorted(self.settings.env_overrides().items())) or 'nothing'}, "
                 f"asked for by the launcher: {', '.join(sorted(env or {})) or 'nothing'}")
        status = t("Game started (process {pid}). Log: {log}", pid=pid,
                   log="native\\logs\\" + os.path.basename(g.log_path))
        try:
            if self.power_saving_text()[0]:
                status += "  " + t("Power saving is on.")
        except Exception:       # noqa: BLE001 -- a status hint must never stop a game start
            pass
        self.status.set(status)
        self._update_play_buttons()
        return g

    def play(self):
        self.battery_notice()
        self.start_game()

    PLAYTIME_GAME = "t5dr"

    def _playtime_start(self, game):
        """Count the time this game runs, from its process handle (not a replay or a match being watched)."""
        if self.playtime_store is None or getattr(game, "_playback", False) or \
                getattr(game, "proc", None) is None:
            return
        try:
            self.playtime_session = playtime.track(game.proc, self.playtime_store, self.PLAYTIME_GAME)
        except Exception as e:      # noqa: BLE001 -- the count must never stop a game
            core.log(f"playtime: not counted ({e})")

    def playtime_seconds(self, force=False):
        """Seconds played in all: the file (read again every few seconds) + what the running game added since
        its last save."""
        if self.playtime_store is None:
            return None
        session = self.playtime_session
        live = session is not None and session.running()
        now = time.monotonic()
        if force or now - self._playtime_read[0] >= (5 if live else 30) or (session is not None and not live):
            self._playtime_read = (now, self.playtime_store.seconds(self.PLAYTIME_GAME))
            if session is not None and not live:
                self.playtime_session = None        # ended: its time is in the file
        return self._playtime_read[1] + (session.unsaved() if live else 0.0)

    def _playtime_show(self, force=False):
        if not hasattr(self, "playtime_var"):
            return
        try:
            seconds = self.playtime_seconds(force)
        except Exception:           # noqa: BLE001 -- a line of the Play tab must never stop the launcher
            seconds = None
        if seconds is None:
            return
        hours, minutes = playtime.split(seconds)
        text = t("Playtime: {hours} h {minutes} min", hours=hours, minutes=minutes)
        if text != self.playtime_var.get():
            self.playtime_var.set(text)

    def search_on_start(self, mode):
        """--search ranked|casual: the Online tab, logged in with the saved login, searching (README "Start a search
        from a shortcut"). Without a saved login the tab only says what to do. Starts once the game state is known
        (refresh_game_state is a thread; until it is done game_state() says "not ok" and the tab "Build the game")."""
        if self.readonly:
            return
        core.log(f"command line: --search {mode}")
        self._search_waiting = mode
        if hasattr(self, "_game_state"):
            self._start_waiting_search()

    def _start_waiting_search(self):
        mode, self._search_waiting = self._search_waiting, None
        if not mode:
            return
        start = getattr(self.online, "search_on_start", None)
        if start is not None:
            start(mode)                     # before the tab is shown: showing it logs in with the saved login
        self.nb.select(self.tabs["online"])

    def _hwnd(self):
        try:
            return ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
        except (AttributeError, OSError):
            return None

    def stop_game(self):
        if self.game:
            self.game.stop()

    def open_game_log(self):
        logs = os.path.join(self.settings.out_dir, "logs")
        files = sorted(f for f in os.listdir(logs) if f.endswith(".log")) if os.path.isdir(logs) else []
        if files:
            core.open_path(os.path.join(logs, files[-1]))

    def set_status(self, text):
        self.status.set(text)

    def _fit_status(self):
        text = self.status.get()
        try:
            avail = self.status_label.winfo_width()
            if avail <= 1:
                self.status_shown.set(text)
                return
            name = ttk.Style(self).lookup("Muted.TLabel", "font") or "TkDefaultFont"
            font = tkfont.Font(root=self, font=name)
            if font.measure(text) <= avail:
                self.status_shown.set(text)
                return
            lo, hi = 0, len(text)
            while lo < hi:                         # the longest start that fits with the "..."
                mid = (lo + hi + 1) // 2
                if font.measure(text[:mid].rstrip() + "…") <= avail:
                    lo = mid
                else:
                    hi = mid - 1
            self.status_shown.set(text[:lo].rstrip() + "…")
        except tk.TclError:
            pass

    def _log_status(self, *_):
        t = self.status.get()
        if t and t != self._last_status and not self.readonly:
            self._last_status = t
            core.log("status: " + t)

    # ------------------------------------------------------------------ report a problem
    def _show_check_btn(self):
        try:
            if self.error.get():
                self.check_btn.grid(row=5, column=0, sticky="w", pady=(4, 0))
            else:
                self.check_btn.grid_remove()
        except tk.TclError:
            pass

    def check_problem(self):
        """The 'Check my problem' window (problem_check_ui.py): the known cases in this PC's logs, with the fix."""
        if self.readonly:
            return None
        return problem_check_ui.open_for(self)

    def report_problem(self):
        """Open the 'Report a problem' window (Build and Play tab, and the Online tab after a match).
        Everything the zip needs from the launcher is read here, on the Tk thread; the window's worker
        thread only gets plain values."""
        if self.readonly:
            return None
        dlg = getattr(self, "_report_dlg", None)
        try:
            if dlg is not None and dlg.top.winfo_exists():
                dlg.top.lift()
                return dlg
        except tk.TclError:
            pass
        out = self.settings.out_dir
        replay_dir = self.settings.replay_dir
        package_path = self.pkg_var.get().strip().strip('"')
        labels = {"display": dict(core.DISPLAY_MODES), "internal_res": core.INTERNAL_RES_LABELS,
                  "picture": core.PICTURE_FORMATS, "picture_sides": core.PICTURE_SIDES, "vsync": core.VSYNC_MODES, "stage_blur": core.STAGE_BLUR_MODES,
                  "input_delay": core.INPUT_DELAYS, "power_saving": core.POWER_SAVING,
                  "controller_vibration": core.VIBRATION_MODES,
                  **{key: spec[2] for key, spec in core.GRAPHICS.items()}}
        program = core.game_program(out)
        lines = report.settings_lines(self.settings, labels, self.settings.env_overrides(program), out,
                                      vibration_game=program)
        info = self.info
        build_problem = True if self.error.get() else None
        try:
            online_info = self.online.report_info()
        except Exception as e:      # noqa: BLE001 -- the report goes on without the lobby part
            online_info = f"(the Online tab could not say: {e})"
        online_dir = getattr(self.online, "user_dir", None)

        def make_context():
            return report.Context(out, root=core.ROOT, launcher_log=core.LAUNCHER_LOG, settings_lines=lines,
                                  release=info, build_info=lambda: report.build_info_for(out, info, core.ROOT),
                                  online_dir=online_dir, online_info=online_info, build_problem=build_problem,
                                  replay_dir=replay_dir, package_path=package_path)
        try:        # "Send to the developer": the project's lobby server (report_send.py); None -> Save only
            name, kind = self.online.report_identity()
        except Exception:      # noqa: BLE001 -- an older Online tab, or none: sent without a name
            name, kind = "", ""
        sender = report_send.make_sender(release=info, build_info=lambda: report.build_info_for(out, info, core.ROOT),
                                         name=name, name_kind=kind, language=self.language or "")
        core.log("report window opened" + ("" if sender else " (no server to send to: save only)"))
        self._report_dlg = report_ui.ReportDialog(self, make_context, core.desktop_dir(), reveal=core.reveal_file,
                                                  issues_url=core.ISSUES_URL, log=core.log,
                                                  discord_url=core.DISCORD_URL, sender=sender)
        return self._report_dlg

    def _speed_notes(self):
        """The Play tab's speed sentences after a game, from its log, or None: on integrated graphics a step above
        Auto's after every game (a busy built-in GPU slows the processor too, GPU-bound or not), else the
        [slow-frames] verdicts (patch 0063); then, once, a processor well under its normal clock on AC power."""
        path = self.game.log_path
        if not path:
            return None
        lines = core.slow_frame_lines(path)
        gpu = core.last_gpu(None, logs=[path])          # the adapter this game rendered on
        notes = []
        if gpu and gpu[1]:
            key = self.settings.internal_res_choice(True)
            better = core.igpu_res_better(key, core.screen_size(core.window_center(self._hwnd())), True)
            if better:
                notes.append(core.igpu_res_text(t(core.INTERNAL_RES[key][0]), t(core.INTERNAL_RES[better][0])))
        if not notes:
            speed = core.speed_hint(lines)
            if speed:
                notes.append(speed)
        old_pc = self._old_pc_check(show=False)     # the game log may name an old graphics card now
        if old_pc:
            notes.append(old_pc)
        if not self.settings["clock_hint_shown"]:
            clock = core.clock_hint(lines)
            if clock:
                notes.append(clock)
                self.settings["clock_hint_shown"] = True
                self.save_settings()
        return " ".join(notes) or None

    # ------------------------------------------------------------------ loop
    def _tick(self):
        self._poll_warmup()
        self._playtime_show()
        if self.build:
            self._drain_build()
        if self.game:
            self._game_dialogs()
            if self.game.running():
                el = int(time.time() - self.game.started)
                fps = f"{self.game.fps:.0f} fps" if self.game.fps else t("starting…")
                self.run_var.set(t("Running — {elapsed} — {fps}", elapsed=core.clock(el), fps=fps)
                                 + ("\n" + self._dialog_text if self._dialog_text else ""))
                self._run_shown = True
            elif self._run_shown:
                self._run_shown = False
                why = core.explain_exit(self.game.proc.returncode, self.game.last_lines,
                                        getattr(self.game, "dialogs", ()),
                                        getattr(self.game, "gpu_adapter", None))
                # patch 0063: the game log's [slow-frames] verdicts -- the graphics were the limit
                speed = self._speed_notes()
                core.log(f"game ended: exit code {self.game.proc.returncode}" + (", explained to the player"
                                                                               if why else "")
                         + (", speed hint shown" if speed else ""))
                self.run_var.set((why + " " + t("Click Report a problem.")) if why else
                                 (t("The game closed.") + (" " + speed if speed else "")))
                self._update_play_buttons()
        self.after(150, self._tick)

    def _game_dialogs(self):
        """The game's own message boxes (core.DialogScan): the runtime answers them by itself, so the player would see
        nothing but a still or black screen. Each new one goes to the Play tab, the status line and launcher.log; one
        after which the game stops ("The installed game data is corrupted. Ending game.") also brings the launcher
        forward with a message box once the game has stopped."""
        g = self.game
        count, shown = getattr(g, "dialog_count", 0), getattr(g, "dialogs", ())    # (tests' stand-in games: none)
        if count <= self._dialogs_seen or not shown:
            return
        self._dialogs_seen = count
        text = shown[-1]
        fatal, _advice = core.dialog_info(text)
        self._dialog_text = core.dialog_message(text)
        core.log("game dialog: " + " | ".join(text.splitlines()) + (" (the game stops after it)" if fatal else ""))
        self.status.set(self._dialog_text)
        if fatal and not self.readonly and not self._dialog_box:
            self._dialog_box = True
            def show(msg=self._dialog_text):
                # The log can report a fatal dialog before the game's window closes. Check when this
                # callback runs too: a newly started game must not lose focus to an older game's error.
                if g.running() or (self.game is not None and self.game.running()):
                    self.after(150, show)
                    return
                try:
                    from t5lobby import winfront
                    winfront.raise_window(self)
                except Exception:      # noqa: BLE001 -- the box comes anyway
                    pass
                dialogs.show_error(APP_TITLE, msg, parent=self)
            self.after(0, show)

    def _selected_tab(self):
        """Key of the selected tab ('build', 'play', 'settings', 'online', 'replays'), or None when no tab is selected: Tk
        sends <<NotebookTabChanged>> again while the window is taken apart, with nothing selected."""
        try:
            sel = self.nb.select()
            return self.tab_keys[self.nb.index(sel)] if sel else None
        except (tk.TclError, IndexError):
            return None

    def _on_tab(self, _e=None):
        tab = self._selected_tab()
        if tab is None:
            return
        if tab == "play":
            self.refresh_game_state()
        elif tab == "online":
            self.online.on_show()
        elif tab == "replays":
            self.replays.on_show()
        self.save_settings()

    def on_close(self):
        if self.build and not dialogs.ask_yes_no(APP_TITLE, t("A build is running. Stop it and quit?"), parent=self):
            return
        if controls_ui and not controls_ui.close_for_app(self):
            return                              # unsaved button changes: the person chose to stay
        if self.build:
            self.build.cancel()
        core.warmup.close_all()
        self._pic_stop.set()
        updater.confirm_started()          # closed by hand (or restarting): it did start, the update stays
        self.save_settings()
        self.nb.unbind("<<NotebookTabChanged>>")          # (destroying the tabs would fire it with none selected)
        self.online.on_close()
        if self.game:
            self.game.stop()
        self.destroy()


App.set_big_state = staticmethod(set_big_state)     # (the Replays tab greys its WATCH button the same way)


# ---------------------------------------------------------------------- docs screenshots

def capture_window(widget, path):
    """PNG of the launcher window via PrintWindow (the window must be on screen; it may be transparent)."""
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    widget.update()
    hwnd = user32.GetParent(widget.winfo_id()) or widget.winfo_id()

    class RECT(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.r - r.l, r.b - r.t
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)              # PW_RENDERFULLCONTENT

    class BMI(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("w", ctypes.c_int32), ("h", ctypes.c_int32),
                    ("planes", ctypes.c_uint16), ("bits", ctypes.c_uint16), ("comp", ctypes.c_uint32),
                    ("img", ctypes.c_uint32), ("xppm", ctypes.c_int32), ("yppm", ctypes.c_int32),
                    ("used", ctypes.c_uint32), ("imp", ctypes.c_uint32)]
    bmi = BMI(ctypes.sizeof(BMI), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    write_png(path, w, h, buf.raw)


def write_png(path, w, h, bgra):
    """Minimal PNG writer (the release's Python has no Pillow)."""
    import struct
    import zlib
    rows = bytearray()
    for y in range(h):
        row = bgra[y * w * 4:(y + 1) * w * 4]
        rgb = bytearray(w * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = row[2::4], row[1::4], row[0::4]
        rows += b"\x00" + rgb

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))


def screenshots(app, outdir, prefix="launcher", build_steps=None, play_seconds=0):
    """Docs/test mode (the window is invisible, see App.__init__).
    No options: one PNG per tab. build_steps: run that build, capture the Build tab whenever a
    step starts and at the end. play_seconds: start the game minimized (no focus), capture the
    Play tab while it runs, stop it."""
    os.makedirs(outdir, exist_ok=True)
    app.after(30 * 60 * 1000, app.destroy)            # never outlive a test run

    def cap(name):
        try:
            capture_window(app, os.path.join(outdir, f"{prefix}_{name}.png"))
        except Exception as e:                           # a failed capture must not keep the app open
            print(f"capture {name} failed: {e}", file=sys.stderr)

    def finish_with_play():
        if not play_seconds:
            app.destroy()
            return
        app.nb.select(1)
        app.settings["background"] = True
        app.readonly = False
        g = app.start_game()
        app.readonly = True
        if not g:
            cap("play_failed")
            app.after(1000, app.destroy)
            return
        app.after(play_seconds * 1000, lambda: cap("play_running"))
        app.after(play_seconds * 1000 + 500, lambda: app.stop_game())
        app.after(play_seconds * 1000 + 3500, lambda: (cap("play_stopped"), app.destroy()))

    if not build_steps:
        seq = [(key, index) for index, key in enumerate(app.tab_keys)]

        def shot(i=0):
            if i >= len(seq):
                with open(os.path.join(outdir, "tabs.json"), "w", encoding="utf-8") as f:
                    json.dump({"tabs": [key for key, _ in seq]}, f)
                finish_with_play()
                return
            name, idx = seq[i]
            app.nb.select(idx)
            app.after(1500, lambda: (cap(name), shot(i + 1)))
        app.after(2500, shot)
        return

    seen = set()

    def watch():
        if app.cur_step and app.cur_step not in seen:
            seen.add(app.cur_step)
            app.after(2500, lambda s=app.cur_step: cap(f"build_{s}"))
        if app.build is None and getattr(app, "build_t0", None):
            app.after(1000, lambda: cap("build_end"))
            app.after(2000, lambda: app.nb.select(1))
            app.after(4500, lambda: (cap("play_after_build"), finish_with_play()))
            return
        app.after(200, watch)
    app.after(1500, lambda: (app.start_build(build_steps, force_allowed=True), watch()))


def main():
    if updater.managed() and any(arg.split("=", 1)[0] == "--update" for arg in sys.argv[1:]):
        print(t(updater.MANAGED_NOTE))
        return
    core.configure_recomplauncher()
    ap = argparse.ArgumentParser()
    ap.add_argument("--screenshots", metavar="DIR", help="save a PNG of each tab into DIR and exit")
    ap.add_argument("--prefix", default="launcher")
    ap.add_argument("--build-steps", nargs="+", help="(testing) start a build of these steps right away")
    ap.add_argument("--low-priority", action="store_true", help="(testing) build at below-normal priority")
    ap.add_argument("--play-seconds", type=int, default=0, help="(testing, with --screenshots) run the game this long")
    ap.add_argument("--force", action="store_true", help="(testing) tick 'Redo every step'")
    ap.add_argument("--search", metavar="ranked|casual",
                    help="open the Online tab, log in with the saved login and start searching: ranked, or casual "
                         "(Quick match). Without a saved login the tab opens with a hint")
    a, unknown = ap.parse_known_args()      # (an unknown option from an old shortcut must not stop the launcher)
    if updater.managed() and a.screenshots:
        if not core.writable_location(a.screenshots) or os.path.basename(a.prefix) != a.prefix:
            ap.error(t("outside the folder {folder}", folder=core.ROOT))
    # (a launcher with a testing option is a tool's, never a player's: it must not touch the player's settings)
    core.declare_launcher(testing=bool(a.screenshots or a.build_steps or a.low_priority or a.play_seconds
                                       or a.force))
    enable_dpi_awareness()
    if not a.screenshots:
        log_thread_errors()
        core.linux_start()
    try:
        app = App(offscreen=bool(a.screenshots))
    except (Exception, SystemExit) as e:     # noqa: BLE001 -- no window to keep: launcher.log at least says why
        import traceback
        core.log("the launcher could not start:\n" + "".join(traceback.format_exception(type(e), e, e.__traceback__)))
        raise
    if a.low_priority:
        app.lowprio_var.set(True)
    if a.force:
        app.force_var.set(True)
    if a.screenshots:
        screenshots(app, a.screenshots, a.prefix, a.build_steps, a.play_seconds)
    elif a.build_steps:
        app.after(800, lambda: app.start_build(a.build_steps))
    if unknown:
        core.log(f"command line: ignored {' '.join(unknown)}")
    if a.search and not a.screenshots:
        if a.search.strip().lower() in ("ranked", "casual"):
            app.after(300, lambda: app.search_on_start(a.search.strip().lower()))
        else:
            core.log(f"command line: --search {a.search} is neither ranked nor casual, ignored")
    run_mainloop(app)
    if app.restart_requested:
        # (without --search: a restart after an update or a language change must not start searching again)
        restart = subprocess.Popen([sys.executable] + without_search(sys.argv), cwd=os.getcwd())
        if updater.managed():
            sys.exit(restart.wait())


def without_search(argv):
    """argv without "--search X" / "--search=X"."""
    out, skip = [], False
    for x in argv:
        if skip:
            skip = False
        elif x == "--search":
            skip = True
        elif not x.startswith("--search="):
            out.append(x)
    return out


if __name__ == "__main__":
    main()
