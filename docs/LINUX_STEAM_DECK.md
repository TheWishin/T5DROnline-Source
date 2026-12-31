# T5DR Online on Linux and the Steam Deck

Since 1.2.9 the release has a start file for Linux, `play-on-linux.sh`. It finds Proton on your PC and starts the same
launcher and the same game as on Windows. You can play online against Windows players.

This is new. We tested it in a virtual machine, with proton-cachyos and GE-Proton: the launcher, **BUILD GAME** (2 minutes
there), the intro movie, the menus, a fight and an update, and an online fight against the Windows version with the same
game state on both sides. The virtual machine has no graphics card, no sound and no controller, so these and the Steam Deck
are not tested by us yet. Players have run T5DR on Linux before, and what they found is below. Please tell us how it goes,
also when it works: **Report a problem** in the launcher packs the logs for you.

- [Quick start](#quick-start)
- [Steam Deck and Steam](#steam-deck-and-steam)
- [Another Proton](#another-proton)
- [Known problems and what to try](#known-problems-and-what-to-try)
- [Plain Wine, Lutris, Bottles](#plain-wine-lutris-bottles)
- [What the launcher does by itself](#what-the-launcher-does-by-itself)
- [Which log to send](#which-log-to-send)
- [For developers](#for-developers)

## Quick start

You need Proton, which Steam installs for free. GE-Proton and proton-cachyos work, too. If Proton is missing, the start
file says so and offers to install it. You also need a graphics card with a Vulkan driver.

1. Download the file that ends in `Linux-x64.tar.gz` and extract it to a folder in your home folder. The Windows zip has
   the same content and works as well.
2. Put your own package (`.pkg`) and license (`.rap`) into `~/Downloads`. The launcher looks there by itself, also in your
   Desktop and Documents.
3. Start `play-on-linux.sh`: right-click it and choose "Run as a program", or type `bash play-on-linux.sh` in a terminal in
   that folder. The first start takes a minute.
4. Click **BUILD GAME** once. It needs about 10 GB of free space and a few minutes. Then play.

For a menu entry, type `bash play-on-linux.sh --shortcut`.

## Steam Deck and Steam

In desktop mode, choose "Add a Non-Steam Game" in Steam and pick `play-on-linux.sh`. **Do not set a compatibility tool** for
it: the start file does that itself. The Deck's own controls are an Xbox pad for the game.

If you added `T5DR Online.exe` to Steam earlier, with a compatibility tool, that still works. The update from 1.2.8 can fail
there. The launcher then says so and keeps the old version. In that case get 1.2.9 by hand once: extract it to a new folder
and copy your old `native` folder into it.

## Another Proton

If it does not start, or the picture is wrong, try another Proton:

| Command | What it does |
|---|---|
| `bash play-on-linux.sh --list` | shows every Proton it found |
| `bash play-on-linux.sh --use NAME` | takes this one from now on |
| `bash play-on-linux.sh --use auto` | chooses by itself again |
| `bash play-on-linux.sh --reset` | sets up Proton's folder again |
| `bash play-on-linux.sh --stop` | ends the program if it hangs |

One player with CachyOS got a dark blue window with an older GE-Proton and played with proton-cachyos (GitHub #26). With
GE-Proton 11-20 we got the right picture.

## Known problems and what to try

- **Dark blue window, but sound.** The dark blue is the empty game window: the game's Direct3D 12 picture did not start.
  1. Try another Proton (above).
  2. **Check my problem** in the launcher reads the game log and says what it found.
  3. Install Microsoft's shader compiler into Proton's folder. The game compiles its shaders while it runs, and Proton's own
     compiler may not know everything the game needs. With [protontricks](https://github.com/Matoking/protontricks) this
     works for a game that you added to Steam: `protontricks -l` lists the ids, then `protontricks <id> d3dcompiler_47`.
     We have not tested this.
- **Black intro movies with sound.** Valve's Proton may lack the video decoder. Press START to skip. GE-Proton has it.
- **Small stutter now and then.** Try Settings -> "Advanced: extra settings" -> `PS3_DISPLAY_LOCK=0`.
- **Online fights run slower than offline fights.** Tell us, with a report. The online code watches which memory each frame
  changes, and that costs more on Linux.
- **The game window hides behind the launcher in the Deck's game mode.** Use desktop mode for the first build, and tell us.
- **Online matches never connect directly.** Check your Linux firewall: the game's UDP port must be allowed out and back in.

## Plain Wine, Lutris, Bottles

`play-on-linux.sh` also takes a normal Wine if vkd3d-proton is installed in it. In Lutris and Bottles, start `T5DR Online.exe`
and switch VKD3D on: Wine's own Direct3D 12 does not have what the game needs. Use Wine 9 or newer.

## What the launcher does by itself

- The game gets `RSX_VERTEX_THREADS=0` and `PS3_LWM_FAST=0`. A player found that stages flashed black and fighters were drawn
  wrong without them. A value that you set in the extra settings wins.
- The first line of every game log says what was found, for example `[wine] Wine 10.0 Proton: GE-Proton10-11 on Linux 6.17`.
  Only the name of the Proton folder goes into the logs, never its path.
- It looks for your package in your Linux Downloads, Desktop and Documents and in your home folder.
- **Report a problem** saves its file on your Linux Desktop and removes your Linux user name from it.
- Updates come through the launcher, as on Windows.

## Which log to send

Use **Report a problem** in the launcher and attach the file to an issue at https://github.com/TheWishin/T5DROnline/issues.
Say which Linux and which Proton you use, which graphics card you have and what you saw.

If the launcher does not even open, send `logs/linux-start.log` from the game's folder. It has no user name in it.

## For developers

| Area | Windows | Wine / Proton |
|---|---|---|
| Window | null backend window, GDI-painted `RGB(0,0,64)` until the D3D12 renderer takes over (`rsx_null_backend.c`) | a renderer that fails to start leaves that dark blue |
| Direct3D 12 | the driver | Proton: vkd3d-proton; plain Wine: Wine's vkd3d (not enough) |
| HLSL compiler (`D3DCompile` at run time; the release does not ship `d3dcompiler_47.dll`) | Windows' own | Wine's own (vkd3d-shader) unless Microsoft's is installed |
| Display lock (`PS3_DISPLAY_LOCK`, `DwmGetCompositionTimingInfo`) | real vblank clock | a synthetic clock; the lock follows it (no gain) |
| Movies (Media Foundation H.264) | Windows' decoder | Valve Proton: maybe none (black movie, sound, START skips: the 0053 fallback); GE-Proton: gstreamer with codecs |
| Sound (WASAPI) | | winepulse (PipeWire/PulseAudio); device-change notifications may not come, the 1 s poll covers it |
| CPU sets, EcoQoS, ideal processors, thread priorities (`host_sched.c`) | used | mostly ignored: thread placement does nothing |
| Rollback snapshots (`MEM_WRITE_WATCH` / `GetWriteWatch`) | kernel dirty bits | page protection + one fault per first write to a page per frame: more CPU per online frame |
| Controllers | XInput, DirectInput, direct HID for PlayStation pads | Steam Input: a virtual Xbox pad on port 1; Steam-listed PS pads are left to Steam |
| Fonts | Segoe UI | Proton draws "Segoe UI" as Times New Roman; the launcher takes Arial there |
| Folders | | Steam makes the "Start in" folder and `STEAM_COMPAT_INSTALL_PATH` mounts of their own: no rename from there to a folder beside it. `play-on-linux.sh` names the folder above; the updater tries it and stages inside its folder otherwise |
| Known folders (Desktop, Downloads) | the user's | Proton: `C:\users\steamuser\...` deep in compatdata, so the launcher asks for the Linux folders (WINEHOMEDIR, user-dirs.dirs) |
| Router address for UPnP / NAT-PMP | `route print` | `Z:\proc\net\route` |
| Lobby TLS | pinned fingerprint | the same; the updater uses Wine's root store (from the Linux certificates) |
