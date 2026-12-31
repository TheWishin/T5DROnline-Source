# Changelog

All notable changes, newest first. The project is a test release. Short commit hashes are in parentheses. The state of each
part is in the README's status table.

## v1.2.9 (2026-12-31)

T5DR Online now has a start file for Linux and the Steam Deck.

On Windows nothing changes in the game: you do not have to press BUILD GAME again, and 1.2.9 plays online with 1.2.8.

### Linux and Steam Deck (new)
- **There is a download for Linux.** Take the file that ends in `Linux-x64.tar.gz`, extract it to your home folder and
  start `play-on-linux.sh`. It finds Proton on your PC and starts the launcher. If Proton is missing, it says so and offers
  to install it.
- **You can play online against Windows players.** It is the same program.
- The launcher's texts look right under Proton. They were drawn in a wrong font before.
- Updates come through the launcher.
- **This is new.** We tested the launcher, BUILD GAME, the picture, an update and an online fight against Windows in a
  virtual machine. Graphics cards, sound, controllers and the Steam Deck are not tested by us yet. Please tell us how it
  goes, also when it works. The guide is [docs/LINUX_STEAM_DECK.md](docs/LINUX_STEAM_DECK.md).

## v1.2.8 (2026-12-30)

Smoother online matches and a new picture format that looks like the arcade machine.

**After the update press BUILD GAME once** (about 2 minutes). Your unpacked game, your saves and your replays stay. Both
players need 1.2.8: it cannot play online with 1.2.7 and older.

### Online
- **Online matches run smoother when the connection makes the game jump back.** To correct a late button press the game
  goes back a few frames and plays them again. On our test PC that now takes about half the time or less: 1.7 ms
  instead of 2.9 for one frame, 4.3 instead of 9.1 for four, 7.7 instead of 17.9 for eight. Slower PCs gain the most.
  In a second test, with other programs running, four frames took 6.0 to 6.4 ms instead of 11.7 to 13.7.
- **Shouts and hit sounds no longer go missing in the K.O. replay of an online match.** When the game had jumped back
  before, the replay after the K.O. left out some of them.
- Part of this was meant to be in the game since 1.2.1, but it did not work.
- Only drawing work that nobody sees is left out. Matches and replays stay exactly the same.

### Picture
- **New picture format "Arcade 4:3".** The game looks like on the arcade machine: a 4:3 picture with the 4:3 camera and
  larger life bars at its edges. You find it in Settings -> Picture format.
- It works everywhere: offline, online, in replays and when you watch a match. Your opponent can use any other format.
- It takes the place of "True 4:3", which worked offline only. If you had chosen that, the launcher switches you over.
- **New setting "Sides of the screen".** Beside a 4:3 picture you now see a dark, blurred copy of the picture instead of
  black bars. You can switch back to black.
- The training display stays readable in a small 4:3 window. Its lines ran into each other there.
- With the European copy, Arcade 4:3 has the same life bars and texts, but the view of the fight stays the 16:9 camera's.

### Good to know
- **Screen side: a mirrored picture also swaps arms and legs.** With "Always left" or "Always right" a casual match
  can be shown mirrored. Then a throw with the left arm (break with 1) looks like a throw with the right arm (break
  with 2). The game does not change, so you still break it with 1. We had never told you this. The hint next to the
  setting says it now, in all seven languages, and so do the troubleshooting page ("A throw shows the other arm")
  and the FAQ of the README.
- The same hint no longer says that offline Versus shows the chosen side. Offline fights have not been mirrored since
  1.2.3.
- **Sidestep from crouch: the game has it, and our notes were wrong.** Tap up while you crouch and the fighter
  sidesteps into the background as fast as from standing (4 frames). Into the foreground there is no direct way: let
  go of down, tap down, and the fighter stands up first (14 frames). This is the original game, nothing changed; the
  screen side setting does not change it either. The measured frames are in docs/NETPLAY.md "Sidestep from crouch".
- **Old replays still play.** The launcher notes "Recorded with another version of the game" when you watch one. Replays
  from 1.2.6 played back exactly the same in our test.

### Technical
- The two draw-skip lists of a rollback were empty in 1.2.1 to 1.2.7, because their addresses were filled in after they
  were read. Addresses are constants now, the log says FAULT when a list is not installed, and tests catch the old
  kind. Four functions that draw random numbers or move an effect on are never skipped (docs/ROLLBACK.md, section 36).
- Arcade 4:3: ps3recomp patches 0133 (a private 4:3 camera beside the game's own; the game itself stays in 16:9), 0134
  (life bars, texts and the sides), 0136 (HIGH / MID / LOW at the hit in Practice, and the training display), 0137
  (stages 1, 33 and 37: the life bars are no longer cut at the sides) and 0138 (the letters of a line across the middle
  keep one width).
  Windows only, like the other picture formats. docs/PICTURE_FORMAT.md explains them.
- **Cleaner game programs.** Both runtime files have a correct checksum and a real build date, and the one for processors
  without SSE4.1 says so in its file details. An unused recording tool is gone, so the game program no longer contains
  code that starts other programs. The release tool checks this on the finished files (patch 0135, tools/runtime_pe.py).
- The release ships a new runtime, so the build ID changes. CODE_VERSION stays 13: what the game computes is the same,
  and test matches between 1.2.6 and 1.2.8 stayed in sync.

## v1.2.7 (2026-12-30)

A small release: only the starter changes. The game, online play and the launcher are the same as in 1.2.6. Players on
1.2.6 and 1.2.7 can play each other, and the game does not need to be built again.

### Fixed from your problem reports
- **Virus scanners took the starter for something bad.** Google, Ikarus and Microsoft guessed wrong about
  `T5DR Online.exe` in 1.2.6. The new starter has a plain icon instead of a compressed one and runs only the Python in
  its own folder. When we checked it on VirusTotal, no scanner flagged it (0 of 70). Later releases keep this same file.

### Launcher
- **RecompLauncher** starts the T5DR launcher directly, so it still sees when you stop playing.

### Technical
- The release tool ships the checked starter from `launcher/stub` instead of building a new one, and
  `release.json` lists its SHA-256 (`stub_sha256`).
- Nothing the runtime is built from changed since 1.2.6, so the release ships the runtime of 1.2.6, byte for byte. The
  build ID and CODE_VERSION stay the same.

## v1.2.6 (2026-12-29)

### Fixed from your problem reports
- **The European version 01.00 starts again.** Since 1.2.1 it closed right after PLAY OFFLINE. This edition plays
  offline only, as before.
- **European Online 02.00 can be built again.** In 1.2.1 to 1.2.5 a new install stopped while it decrypted the game.
  An older install gets the missing part by itself at the next BUILD GAME.
- **Redo every step** no longer downloads the key data again, so a short connection problem cannot stop a rebuild.
  When Windows cannot check the download server's certificate, the build now says so and what to try.
- BUILD GAME asks for both files when neither the package nor the license is chosen. It no longer blames the package
  size when the license or the key data does not fit.
- **BUILD GAME works in a folder with a percent sign in its name**, like "100% Tekken". It used to fail in the
  last step.
- **PLAY waits while BUILD GAME is running.** Starting the game in the middle of a rebuild ended in an error.
- **Report a problem** says when nothing is broken, for example when the license is missing, and asks for a sentence
  about what happened.
- Closing the game window during an online session is no longer called a crash.
- **Ranked** says which fighter and costume you play, because they come from the launcher and not from the game.
- The match line shows the input delay both games really use.
- Clearer advice for Intel graphics from 2013 to 2015 (HD 4200 to 5200) that lose the graphics device, and when
  Direct3D 12 cannot start.

### Play
- **Play Versus with a keyboard and a controller, two controllers or two people on one keyboard.**
  Open Settings -> Set up controllers -> **Players on this PC**, choose your setup, save and restart the game.
  With a keyboard and a controller you can swap who plays on which side. The usual one-player setup stays
  in place until you change it.
- **Classic stages in offline Arcade** (asked for by a player). In Settings -> Unlocks, turn on **Arcade Mode
  with the Tekken 5 stages**. Each opponent gets a stage picked for them and that stage's music. A continue
  keeps the stage, and Jinpachi fights on the Final Stage. The option starts off and leaves online matches,
  replays and fights against a second human alone.
- **Fewer pauses while watching replays.** The viewer used to stop every few seconds to compress a copy of
  the fight for rewinding. It now does that work in the background. A long jump back can still take time.

### Controls
- **Xbox controller vibration** in Settings -> Controls. **Auto** keeps the old behaviour after an update.
  European Online uses the game's own vibration at Normal strength. For the US game, choose **Weak** or
  **Normal** to feel hits, blocks and KOs. Online, only your own controller responds. Replays and spectators
  get no vibration. It stops when the game closes. Requires an XInput controller with motors.
- **The launcher could close when it looked for controllers** in the Online tab or during setup. It now
  reads arcade sticks and other DirectInput devices with DirectInput 8, as the game does.
- With the keyboard on player 1 and a controller on player 2, either can play online. The game follows
  the one you pressed last unless you chose a specific controller or port.

### Picture
- **The Poolside floor stays bright behind the rankings** (asked for by a player). The tiles could turn
  dark after the fighters left the screen.

### Launcher
- **Three-letter fighter names on small portraits** (asked for by a player). When the full name does
  not fit, Kazuya appears as KAZ. Point at the portrait to see the full name.
- **RecompLauncher Easy Setup** support in the Windows zip. Choose your own package and licence. Setup
  can reuse a completed build and resume after an interruption. RecompLauncher handles updates for
  installations it manages. The regular T5DR launcher still works on its own.

### macOS
- **A starter for Apple silicon in the source code.** This download is for Windows only. Built from the source
  (README, "Building on macOS"), `T5DR Online.command` checks for the Mac tools, sets up Python and opens the
  launcher, where you choose your own .pkg and .rap and press **BUILD GAME**. It still needs a test on a real
  Mac before it becomes a download. Mac and Windows players cannot join each other.

### Technical
- The replay viewer copies changed memory pages between checkpoints. On Windows with less than 1.5 GiB
  available, it keeps two checkpoints instead of eight. Recording allocates the large match-start buffer
  only when needed on these PCs.
- Runtime patches 0130 and 0132 move XInput output to a worker and keep a cleared shadow map available
  even when nothing draws into it. The build ID changes. CODE_VERSION stays at 13, with the same online
  simulation and network protocol.
- Lobby tests run in three groups. Each checks that every module is listed exactly once. A push to
  `main` runs the CI checks job only.

## v1.2.5 (2026-12-05)

### Online
- **Play by IP: play a friend with no lobby server** (owner request: two friends must be able to play even without
  the server). Online tab, logged out -> **Play by IP**. One player presses **Host**, the other types the host's
  address (like `203.0.113.5` or `203.0.113.5:7810`) and presses **Join**. No account, no login, nothing is sent to
  any server, nothing is counted; casual only. The match starts like a casual lobby match: the game's own character
  select, your custom costumes, rollback netcode, first to 3 rounds, a random stage. The host decides the match
  (stage, input delay from the measured ping, the game clock) and both games get the same values. After a match
  both windows show the same result; **Play again** (both players) continues in the same game, **Leave** ends it on
  both PCs, and closing the game or the window ends it with a text on the other side. If play again is not
  possible, press Host and Join again: the last address is remembered.
  - Only the host needs open ports: TCP 7810 and UDP 7811. The joiner needs none. With Settings -> "Open the game's
    port on my router during online matches" on, the launcher asks the router to open both ports while you host
    (TCP 7810 too) and shows the public address the router reports; otherwise the window says which ports to
    forward. It also shows the home network address and a line when Windows Firewall blocks the game or the
    launcher. Hosting ends by itself after 30 minutes without a friend.
  - Both players need the same version and game build; anything else is refused with a text. The setup connection
    is not encrypted, and anyone with the host's address and the same version can join while it hosts: give the
    address only to your friend. With no public IPv4 address of your own (DS-Lite, CGNAT) let your friend host.
  - Everything the other PC sends is checked before it is used; strangers and broken connections never end
    hosting. Details: docs/ONLINE.md "Play by IP"; problems: TROUBLESHOOTING.md "Play by IP: my friend cannot
    connect". In all launcher languages.

### Download
- **The zip carries only what building and playing need.** About 400 files that no player's PC ever opened are
  no longer in the download. BUILD GAME and the launcher never used them:
  - developer scripts of the recompiler that the build never ran (analysis and test scripts, helpers for other
    games and for firmware files);
  - the recompiler's own test programs;
  - the demo programs of the window toolkit (Tk);
  - compiler headers for processors other than x86-64 (ARM, PowerPC, RISC-V and others).
  After an update by the launcher the old files are gone. In a folder that was unzipped over an older one by hand
  they stay and are never read.
- **ps3recomp's unused EDAT / SDAT file support is no longer built or shipped.** Tekken 5 DR's data files are plain
  archives and never needed it. The game plays exactly as before, online included.
- The release checks now also look for the upstream library's key data before a zip is published; the build stops
  if any is found.
- Technical: ps3recomp patch 0129 (a stub in place of `edat.c`; plain-file opens unchanged, an EDAT / SDAT file is
  not decrypted and one log line says so), the release stage leaves out the unused upstream files, and the release
  scan, CI and the preflight check the pinned ps3recomp's constants, derived at run time. A new build id (new
  patch); game state and CODE_VERSION (13) unchanged.

## v1.2.4 (2026-12-03)

### Offline
- **Practice: the dummy guards and techs** (player request: "block after the first hit and tech roll, I can only
  choose one or the other"). The game's own TRAINING DUMMY setting holds one value, a guard or a wake-up. The
  practice tools now have two settings that go together freely: the **behaviour** while the dummy stands -- as set
  in the game menu, blocks after the first hit, and new: does not guard, guards standing, guards crouching, guards
  against all attacks, standard auto guard, or a movement loop -- and the **wake-up** when it is knocked down: as
  set in the game menu, no tech roll, quick roll (foreground), quick roll (background), quick recovery, backward
  roll. While the dummy is knocked down or in the air after a hit it uses the wake-up, and the guard again as soon
  as it stands; a movement loop (crouch, walk, dashes ...) rolls too and moves on after it, a playing recording
  keeps control. Launcher: Settings -> Practice tools -> "Wake-up"; in the game: SELECT + d+3 / u+3 (next /
  previous) or the practice menu's new WAKE-UP line. With "as set in the game menu" and a roll chosen there, that
  roll now also goes with "blocks after the first hit". Offline Practice only, as all practice tools.

### Launcher
- **BUILD GAME shows that it is still working while it compiles** (two problem reports from a PC with 3-4 GB free
  memory: the build compiled 3 files at a time, 24 files, 5-6 minutes, and the launcher said only "Building..."). The
  Build tab and the status bar now count the files ("Compiling: 13 of 24 files done, about 2 min left"; the time is
  estimated from the files done so far). When free memory is what keeps the build to a few files at a time, a line
  says so: "Compiling 3 at a time because only 4.1 GB of memory are free; closing other programs makes it faster."
  In all launcher languages.
- **Costume slots for online play** (player request: several looks, not one). Settings -> "Costume slots (online)"
  keeps up to three copies of your offline costumes. Pick a slot in the list: online games wear it from then on
  (Offline save = the old behaviour). "Save my costumes to this slot" copies the costumes you have now into the
  picked slot (it asks first when the slot holds costumes already; the old ones are kept in save-backups); "Load
  this slot into my save" copies only the costumes of a slot into your offline save: money, unlocks, the
  controller setup and the other settings stay as they are (the whole old save is backed up first in
  save-backups). Nothing is deleted. Offline play is unchanged: the game keeps its one save. An active slot whose
  copy is damaged falls back to the offline costumes. Online controller setup still comes from the offline save.
  Both players' costumes still come from their own saves as before. In all launcher languages.
- **Update download retries.** A connection problem while the launcher downloads an update (Windows error 10060, a
  reset connection, or a download cut short) is tried again up to three times, with a short wait; the window shows
  "Connection problem, trying again..." during the wait. A failed download never replaces the installed launcher,
  and a too-large file is refused at once with its own message. If all tries fail, the button reads "Try again".

### Online
- **Rematch question for ranked sets too.** After a finished ranked set's match the game asks both players
  "Rematch?" like after a casual match (both players must say yes; the question never starts a new set on its own).
  A ranked rematch is a new set, so the sides are drawn again, as the launcher already did. A game still inside a
  running set gets no question: its next game starts by itself. Needs the new lobby server.
- **Lobby chat keeps its focus.** After a send the text box keeps the cursor, so you can type the next line without
  clicking it. Enter or Send with the same text again while the first one is still on its way is ignored, so a line
  is never posted twice. Text typed meanwhile stays in the box. If a send times out or the connection drops, a note
  says the line may already be in the chat: send it again only if it is missing.

### Problem reports
- **More detail when the graphics card stops responding** (integrated graphics that hung at the start of a fight
  in 1.1.x): the game log now tells whether the card stopped while it showed a finished picture or while it drew
  the next one. The game state does not change; the game signals one extra fence per frame for this, and the
  line is printed only when a stop is seen, so it helps us find the cause from your log.
- **Report a problem asks what happened.** An optional note asks when it happened, online or offline, the fighter and
  the stage, what you expected and what happened. The report names the game package (title, title ID, version,
  content ID) and says whether that package is supported. Its time now carries the UTC offset.

## v1.2.3 (2026-11-10)

**Ranked matches start straight from the launcher's fighter and costume, win records show on the select and VS
screens online, the Practice reset really resets, offline Versus gets an input display, the launcher counts your
playtime and shares its settings between folders, old PCs and old graphics cards lose fewer frames, and processors
without SSE4.1 can start the game.** Both players need 1.2.3 (the lobby pairs equal versions only); the ranked
costume choice and the win records also need the new lobby server.

### Online
- **One stall no longer adds an input delay frame to the next matches**: the Balanced online feel adds a frame when
  a PC's measured rollback cost is too high. One rollback that met a stall (a pipeline built at first sight, another
  program) could triple a whole measurement, so later matches of a long session -- and the next game, through
  the saved measurement -- were played with one frame more input delay. The measurement now leaves out its few slowest and
  fastest frames, and one bad measurement can raise the kept cost by a quarter at most.
- **Ranked: fighter and costume from the launcher.** The character select grid in the Online tab has a "Costume
  (ranked)" row; the choice is remembered per fighter (also what you last picked on the game's select screen in a
  casual match). A ranked set then starts every game, the first too, with both players' fighters and costumes --
  no select screen in ranked. Your offline customization shows on the costume you chose. Casual matches keep the
  game's own select screen. Needs the new lobby server and both players on this version; otherwise game 1 is
  picked in the game as before.
- **Win records in online matches**: the game's own PLAYER DATA bar on the select and VS screens shows both
  players' wins, losses and win rate, as in the arcades (it always read 0 W 0 L online). A ranked match shows the
  ranked record, any other match all counted matches; guests have none. Settings -> "Show win records in online
  matches" (on by default); shown only when both players allow it and both are on this version, with the new lobby
  server.
- **Your own Controller Setup works in online matches** (report on 1.2.2: shortcuts on L1 R1 L2 R2 did nothing in a
  quick match). An online game plays on a fresh save of its own, where the game's Controller Setup has the shortcuts
  off. Your offline save's setup (shoulder-button shortcuts, face-button layout) is now applied to this PC's buttons
  before they are sent, so both games still simulate the same thing. `T5_PAD_SETUP_SAVE=0` turns it off.

### Speed
- **Old graphics cards that hold frames back are named, and the game reacts** (report YESB6Y: a GT 730 of the
  Fermi kind on a 75 Hz screen played menus at 37.5 and fights at 25 fps -- 75 / 2 and 75 / 3 -- while the card
  worked only 17 % of the time; the log called it "CPU-bound"). The game log now measures how long each frame
  waits before the graphics card starts it, and such a window reads "GPU held: ... the graphics driver or the
  display holds the frames back, not the processor"; the launcher's note after a game says to try VSync Off. On
  a screen faster than 60 Hz the game itself then presents without vsync (no tearing; `RSX_HOLD_VSYNC=0` keeps
  vsync). Not tried on a real Fermi card: the next log from one says whether that was the cause.
- **Fewer late frames when the game's command ring wraps** (about once a second; on the pool stage six times a second):
  the game's draw thread waited for the renderer with 1 ms sleeps; it is now woken as soon as the renderer is done
  (1.5-2.1 ms instead of 2.7-3.1 ms a wrap). On a 2-core stand-in the frames that took longer than 8.5 ms fell from
  0.5 % to 0.1 %. `PS3_GCM_RECYCLE_WAKE=0` puts the old wait back.
- **A picture that ended at the very end of the command ring is no longer shown late** (about one fight frame in a
  thousand, when the size of a frame changes, for example with the electric effect of Electric Wind God Fist): the
  frame had no draws, the next screen tick was held for a whole period and the game ran two frames for one picture
  (53-55 ms, one pad read lost). `PS3_GCM_RING_END=0` puts the old way back.
- **Less work for the render translation**: each draw copies only the transform constants its vertex program
  reads into the graphics card's upload memory (the 8 KB block was copied whole: ~4 MB a fight frame), and the
  per-draw timing clock runs only with the frame log on. The picture is the same (every program checked against
  the shader the game runs); `RSX_VP_CONST_RANGE=0` copies whole blocks.

### Old PCs
- **Processors without SSE4.1 can play** (Intel Core 2 before 2008 such as the E6000 and Q6600, AMD Phenom II,
  Athlon II, Athlon 64 X2; until now the game stopped at its start with "processor too old"). The release carries
  a second build of the game (`runtime\sse2`), and BUILD GAME picks it by itself on such a processor. It plays the
  same game as everyone else, online too, but needs about 1.3 times the processor time, and these processors are
  slow for this game anyway. Our estimates (no such PC has run it yet): Phenom II X4/X6 about 35-45 fps in fights,
  Core 2 Quad about 20-25, Core 2 Duo 10-15 with broken sound. Windows 11 24H2 and newer do not start on these
  processors at all; Windows 10 does. Every other PC keeps the normal build, unchanged. (186d3d64)
- **The launcher says which build fits this PC**: Check my problem tells you before a build that your processor
  gets the slower build and what speed to expect; a game built for the other kind of processor (built before this
  version, or on another PC) asks for BUILD GAME again on the Play tab -- your saves are kept. The game log names
  the build that runs, so a problem report shows it. Texts in all languages. (186d3d64)

### Offline
- **"Always see me on the left" no longer mirrors offline Versus** (report GMSUZH): with the setting on, a local
  Versus fight was shown from P2's side (P1 on the right, P1's left and right reversed). The setting now works in
  casual online matches only, as its text says; online it is unchanged.
- **Input display in offline Versus**: both players' inputs with how long each was held, as in Practice, without
  frame data. F2 shows and hides it in any offline Versus fight; Settings -> Training overlay -> "Input display in
  offline Versus" (off by default) only says how a fight starts. Never online, never in a replay.
- **A pad button for the overlay, and F2 with the overlay Off**: F2 now also cycles the training overlay in Practice
  when its setting is Off (it did nothing then). A pad button does what F2 does in offline fights -- R3 by default,
  `[overlay] toggle = ...` in controls.ini for another one or `off` (docs/TRAINING.md "Overlay button"). Never
  online; it only reads the game.
- **Your own button names in the input display**: a `[names]` section in `controls.ini` (`[names1]` / `[names2]` per
  player) renames 1 2 3 4 (`1 = LP`) and lists L1 R1 L2 R2 L3 R3 START SELECT once they have a name (`L1 = TAG`), in
  Practice and offline Versus. Text on the picture only; nothing in the game changes (docs/TRAINING.md).
- **The Practice reset puts the round's first state back** (SELECT+3, RESTART NOW and the wall resets): on 1.2.2
  the reset moved the fighters near the start instead of resetting, sometimes flipped the sides, and could leave
  them off the axis until the game was restarted. The game now keeps the state of the fight's first frame and puts
  it back; what you set in the game's pause menu since (mode, dummy, counter attack, command capture, attack data)
  is kept. Offline games only. `T5_PRACTICE_STATE=0` = the old reset. A button pressed as the round comes up is
  no longer part of that state (it was played again after every reset): the pads count from the round's first
  frame (`T5_PRACTICE_NEUTRAL_START=0` = as before).

### Launcher
- **Playtime on the Play tab**: the launcher counts the time the game it started runs (offline and online; not a
  replay or a watched match) and adds it up. It is kept through updates. A new folder starts at 0.
- **One settings file per user**: the launcher's settings are kept in
  one file next to the online login, so a second T5DR folder -- and OpenRecomp -- shows the same settings. What
  belongs to a folder (the package, the build) stays in that folder. A 1.2.2 launcher still reads its own file;
  its changes are taken over at the next start of this version.
- **Profile picture**: your own profile card in the Online tab shows a picture of your customized fighter. The
  launcher takes it by itself with a short hidden game when the customization changed. It stays on this PC:
  nothing is sent to the server and no other player sees it. Settings -> Profile picture turns it off.
- **Battery warning**: on battery with battery saver, the Power saver plan or Windows' "Best power efficiency"
  mode, Play and Build first say "Plug in the charger so the sound does not crackle." You can go on.

### Diagnostics
- **Flash check** (`RSX_FLASH_CHECK=<folder>` in Settings -> Extra settings): for players who see single black
  frames. The game measures every frame it shows, writes `flash.csv`, a `[flash-check] DARK ...` line in the game
  log and the picture of each dark frame into the folder. It can be left on while playing (a 1440p match kept 58.8 fps).
  Send the folder with a problem report.
- **Texture check for old graphics cards** (`RSX_FP_TEX_MASK_CHECK=1` in Settings -> Extra settings, for testers):
  on cards with resource binding tier 1 (the old Fermi GT 730) the game binds only the textures a shader reads.
  The switch checks every shader against that and writes a `-- WRONG` line into the game log if one would miss a
  texture. Nothing changes without it. Measured on the way: on these cards the texture binding is not what costs
  the frames. (821978f9)

### Known issues
- **Online, high ping: a fast double press can lose its second press.** Two quick presses of the same button
  (within a few frames) sometimes arrive as one when the ping is high. Open; not fixed in this version.
- **Single black frames on fast displays** (reports: 240 Hz and up to 500 Hz screens, online): not reproduced
  here -- about 89,000 measured frames in rollback matches at real 59 Hz and simulated 240 / 500 Hz had no dark
  frame, so the picture the game hands to Windows is whole. What happens on a real fast screen after that is not
  known yet. If you see it, turn the flash check on (above) and send the folder.
- **One frame (16.7 ms) of online input delay only up to 60 ms ping**: above that the Auto setting uses two
  frames, and more on relayed matches with a very high ping. Setting a lower delay by hand at a high ping makes
  the game roll back more and feel choppy.

## v1.2.2 (2026-11-07)

**A fix release for 1.2.1: the music no longer sticks on one stage's theme for a whole set, no more doubled
sounds under heavy rollback, a warning when a challenge's input delay is much lower than the ping needs, and clearer
build messages (European and Japanese editions, the .rap license file, the PS3 key download).** Both players need
1.2.2 (the lobby pairs equal versions only).

### Online
- **Music stuck on one stage's theme for a whole set** (rollback, mostly with input delay 0): when the stage's music
  started in the first frame of "Fight!" and a rollback ran that frame again, the game never changed the music again
  until it was closed. The first frames after the intro now wait for the opponent's input (no rollback can reach the
  music start). With input delay 2 or more there is nothing to wait for.
- **Sounds no longer start twice** when a rollback begins right where the previous one ended (frequent with input
  delay 0): the second rollback started every sound of its frames again.
- **A challenge with a very low input delay says so**: when the chosen delay is 2 or more frames below what Auto picks
  for the ping (at 65 ms: 0 instead of 2), the card and the chat line say "Low for 65 ms (Auto: 2): expect heavy
  rollback and slow loading screens."

### Launcher and help
- **The build messages now say what is true since 1.2.1.** The European Online edition (NPEA00019 version 02.00 /
  02.01) is online and offline and plays the US version; the European release 01.00 is offline only and cannot go
  online (no "later update" any more); the Japanese release (NPJB00001) has different game code and cannot be built
  (the build says so plainly). README, docs/EU.md and "Check my problem" match.
- **"Choose your license file (.rap) first"** now says what the .rap is (the PSN license of your own purchase,
  `UP0700-NPUB30009_00-...rap` or `EP...rap`), where it comes from (your PS3's exdata folder, or the tool you used
  to back up your own purchase) and that the game cannot be built without your own license. The Build tab's license
  line says the same.
- **A missing internet connection for the public PS3 key data** (a few KB from github.com, needed once) is retried
  3 times with a short wait before the build fails; the message asks you to check your internet or firewall.

## v1.2.1 (2026-11-04)

**A practice menu like in newer Tekken games, faster play on old PCs, an "online feel" for the input delay, a
connection line, search options, "Remove my data", one-click problem reports to the developer and better Linux /
Steam Deck support.** In offline Practice, START now opens a practice menu: the dummy dashes, backdashes, wavedashes
or counter-attacks after a block or hit, 8 recording slots per character are kept on disk, and you can restart at the
round start, a remembered place or at the walls. Old PCs (2-core processors such as an i3-2100 / i3-3240, graphics
cards from 2012-2013) get the new **Old PC** settings by themselves, and the game's sound and vector math cost less
processor time on every PC. Both players need 1.2.1 (the lobby pairs equal versions only). After the update press
**BUILD GAME** once, as the launcher asks. Search options, "Remove my data" and sending problem reports need the
updated lobby server; on an older server they simply do not appear.

### Practice
- **Practice menu.** In offline Practice, **START** opens a menu over the fight (the game's own pause menu is one item
  in it, GAME'S PAUSE MENU). Up / down choose a line, left / right change it, 3 does an action, 4 or START close it.
  - **Dummy:** besides the old choices it can **dash in, backdash, backdash cancel or wavedash** in a loop, and
    **counter-attack** after a block, after a hit or after either -- every time or every 2nd to 5th time -- with a
    recording slot you choose or a random recorded one.
  - **Recording:** **8 slots** per dummy character (5 before), **kept on disk** for the next session; play once, in a
    loop, or a random recorded slot each time.
  - **Restart:** at the round start, at a **remembered position** (SELECT + START remembers both fighters' places), or
    with the dummy or you at the wall ahead or behind; sides switched; the dummy back turned. SELECT + 3 goes there too.
  - **Settings:** a **simulated input delay** of 0-6 frames for you (to practise for online matches) and the training
    display (off / inputs / inputs + frame data).
  - Offline Practice only; online matches and other modes are unchanged. `T5_PRACTICE_MENU=0` gives START back to the
    game.

### Speed and old PCs
- **Sandy / Ivy Bridge PCs (AVX without AVX2) get their own build level.** BUILD GAME picks AVX instead of the plain
  x86-64 baseline there, with the fused multiply-add done in software exactly as before (the game state is the same on
  every CPU, so these PCs still play everybody online); the main thread needs about 5 % less processor time on an
  i3-3240. Newer PCs are unchanged (docs/BUILD_PERF.md, docs/PERF122_RUNS.md).
- **Old PC settings.** Settings -> Graphics has a new **Old PC** button: like Lowest, with the effects off too. On a
  2-core processor or an old graphics card (resource binding tier 1) the launcher chooses it by itself once, as long
  as you have not changed the graphics settings. "Lowest" itself is unchanged.
- **Less processor time on every PC.** The game's sound core and the fighters' skinning jobs keep their registers in
  the processor (about 7-10 % less time), and the game thread's vector math runs four values at a time (about 5 % less
  time in fights). The results are exactly the same as before, bit for bit, so a 1.2.1 game stays in sync with any
  other 1.2.1 game on any processor.
- **Check my problem** now says when a processor is too old for the game (no SSE4.1, e.g. Core 2 Quad Q6600, Phenom II)
  before you build.
- New minimum requirements in the README: a processor with SSE4.1, a DirectX 12 (feature level 11_0) graphics card and
  4 GB RAM; 60 fps in fights from a 4-core processor of about 2011 (Core i5-2500 + GeForce GT 730).

### Online
- **Rematch controls respond to short taps over a relay**, and the rematch prompt keeps pad and keyboard focus
  when the launcher updates the match state.
- **Completed set scores stay visible** when the game returns to the lobby, including the rating result.
- Round scores use the fighters' counters correctly after the edition-aware address conversion.
- **Online fullscreen uses borderless mode**, including when exclusive fullscreen was selected, so switching
  between the game and launcher does not interrupt the match.
- **Throw breaks work online**, including during rollback. Both players need the rebuilt 1.2.1 game;
  new recordings use replay format 8.
- **Practise while searching.** Start Practice while waiting for Quick or Ranked Match; when a challenger is ready,
  answer the ready check and move into the online match.
- **EU Online edition builds** no longer need an experimental opt-in.
- **US and EU Online PCs can play the same match** (rollback and lockstep): the two programs lay the game out
  differently, so a mixed session hashes the state in the US program's canonical layout (addresses and pointers are
  compared by what they point at), the EU game uses the US deadlines for the round timers, and its random streams are
  keyed by the US call sites. Same-edition sessions are unchanged (US/US and EU/EU hash exactly as before). Mixed
  recordings use replay format 9 and play back identically on either edition. In the lobby (Quick, Ranked, rooms,
  challenges) a US and an EU Online launcher of this release meet: each build declares the same crossplay group (its
  build stamp and release.json), the launcher sends it with its edition, and the server accepts it only for those
  programs. Anything else (EU v01.00, other releases, older launchers) still needs an identical build ID; the
  operator can switch it off (`T5L_CROSSPLAY=0`) or narrow it (`T5L_CROSSPLAY_GROUPS`), docs/COMPATIBILITY_GROUPS.md.
  The European Online edition can now log in to the lobby.
- **Online feel** (Settings -> Online input delay, for Auto): **Responsive** (the 1.2.0 pick), **Balanced** (default:
  one frame more when the slower PC cannot keep up with its rollbacks) or **Smooth** (more delay, fewer and smaller
  rollbacks). Each game measures how deep a rollback its PC can run inside a frame and remembers it for the next match.
  Different choices meet at Balanced. Fixed delays and ranked are unchanged.
- **Connection line** (Settings, off by default; **F3** in the game): one line at the bottom of an online match with
  the ping, the input delay, rollbacks per second and the deepest one, direct or relay, and your fps.
- **Search options** for Quick and Ranked match: the highest ping you accept, no opponents on Wi-Fi, only opponents
  whose PC keeps 60 fps; your area and language are shown in the lobby and on rooms. The more you choose, the longer
  the search can take. Needs the updated server.
- **Remove my data** (Online tab): removes your account on the server (profile, rating, friends, blocks, saved
  logins; your matches stay in other players' history as "deleted player") and, if you want, the online data on this
  PC. Nothing is removed before you confirm twice. Needs the updated server.

### Launcher and help
- **The lobby uses the launcher's Tk interface**, with pad navigation and match controls in the same window.
- **Replay viewer:** browse recordings, pause playback and seek through a match.
- Replay controls and the clip hotkey help display their translated characters correctly in all languages.
- **Clips:** keep a rolling video buffer and save the recent action during a match with the clip hotkey.
- **Hidden games stay silent.** A persistent game waiting behind the launcher no longer plays menu or game audio.
- **Shader warm-up starts correctly** after a build and keeps its background game silent.
- **Building from OpenRecomp-FGC uses T5DR's bundled Python**, including its decryption support, even when the
  launcher's portable interpreter has no pycryptodome installed.
- Closing the launcher while its first-start controls hint is open no longer tries to save destroyed widgets.
- **A challenge or an invite now plays the announcer's "A new challenger!"** (from your own game files; the chime when
  they are missing). A found match still plays "Get ready for the next battle!". New setting **Sound for a challenge**.
- The game edition is no longer shown as **[US]** after every player's name (players read it as where someone lives);
  only a player with another edition than yours is marked ("EU edition").
- **Beside the new launcher:** if the game is started from OpenRecomp-FGC while this launcher is searching, the search
  stops (you stay logged in); the Online tab says when OpenRecomp-FGC is open (you can be online in one launcher at a
  time), and the search line says how many other players are searching with a different build.
- **Report a problem sends the report straight to the developer** with one click (**Send to the developer**); you can
  still save the zip. Your logs are cleaned as before; no game files, keys or passwords are sent. Needs the updated
  server; on an older one only Save is offered.
- The Discord button is now **OpenRecomp-FGC Discord** (one server for T5DR, Tekken 4 and the new launcher), and a
  **New launcher** button opens the releases page of OpenRecomp-FGC, the optional launcher with Tekken 5 DR and
  Tekken 4 in one window. This launcher keeps working.

### Linux and Steam Deck (Proton, Wine)
- The launcher looks for the game package in your Linux Downloads, Desktop and Documents folders, and saves "Report a
  problem" on your Linux Desktop (your Linux user name is removed from it).
- **Check my problem** explains a dark blue game window (the game's graphics did not start, GitHub issue #26) and what
  to try.
- The game log's `[wine]` line says which Direct3D 12 and which shader compiler the Proton prefix has.
- New guide `docs/LINUX_STEAM_DECK.md` with a test checklist for Linux players.

## v1.2.0 (2026-11-04)

**Casual first-to sets, a rematch you answer with your pad inside the game, rooms with several tables that you watch
while you wait, input delay up to 8 frames, "always see me on the left / right" with the whole HUD mirrored, picture
formats, the fighters' intros skipped online, private chat, per-fighter ranked stats and a long list of fixes.**
Casual challenges, invites and rooms can now be played as a set (first to 1, 2, 3, 5 or 10 games), and a casual room
can run several matches at the same time. After a casual match the game itself asks "Rematch?" and you answer with
your pad. The challenger can pick the input delay from Auto up to 8 frames, which helps on long distances. Your
screen side can be "As dealt", "Always left" or "Always right", now with life bars and names that look like the normal
view. New picture formats (fill, stretch, 4:3) and your own window size. A found match plays the game's announcer
("Get ready for the next battle") or a sound you choose. The profile lists every fighter's ranked games, wins and win
rate. Lobby chat gets DEV badges, `@name` mentions with Tab completion, private messages and a mute list. Watching
automatically while idle in the lobby, a pacing mode for variable-refresh screens and an adaptive rollback delay are in
the game but **switched off by default** because nobody has played them in a real match yet. Both players need
1.2.0, because the game code changed. After the update press **BUILD GAME** once, as the launcher asks. The lobby
server must be updated for the new lobby features; on an older server they simply do not appear. The European release
still plays offline only; online play for it is not supported.

### Online
- **Casual sets.** When you challenge a player, send a friend's invite or create a casual room, you choose how many
  games it takes to win: **FT1** (one game, the default), **FT2, FT3, FT5 or FT10**. The score is shown on the offer
  and between games, the next game starts by itself after a short countdown (no rematch vote needed), and the set ends
  when someone reaches the target. A Rematch afterwards starts a new set. Each game still counts as a casual game as
  before; a set changes no rating. Quick Match is still one game, and Ranked keeps its own best-of rules. A draw or
  a game without a result is played again; if a player leaves, or the connection is lost between games, the set
  stops without a penalty. If either player has an older launcher, the two play single games.
- **Input delay from Auto up to 8 frames** for challenges. The box next to Challenge now offers Auto and 0 to 8
  frames. Auto picks the delay from the measured ping (1 frame up to 60 ms, then more, up to 8 above 350 ms) and
  both games get the same value; the box shows an estimate before the connection is measured. Your choice is kept
  for rematches. Ranked stays fixed by the server. Against an older launcher or server the old choices
  (Auto, 0, 1, 2) remain.
- **Screen side: As dealt, Always left or Always right** (Settings, and the casual row in the Online tab). It only
  changes your own picture and controls, in casual matches: your fighter is shown on the side you chose, and left and
  right are swapped for you when the picture is mirrored. The default is "As dealt" (nothing changes). The old
  "Always left" checkbox becomes the "Always left" choice. In a mirrored fight both life bars now show and drain like
  the normal ones, names and ranks sit at the outer edges, and the round intro's player strip follows its player
  (GitHub issue #31), also on the soft-focus stages. On Burning Temple and Industrial Complex the picture was not
  mirrored at all while left and right were already swapped; fixed. If you want a real side without a mirrored picture, use the
  P1 / P2 choice in the casual row. Known: some one-sided details (scars, writing) look reversed in a mirrored picture.
- **The fighters' intros are skipped online.** When both players have 1.2.0 and the server is updated, every online
  match (casual, ranked, tournaments) goes straight from the loading screen to READY / FIGHT; the round call and the
  fight itself are unchanged. The replays after a round are skipped too when both players tick "Skip replays after
  rounds" (off by default). Both PCs do the same, so the match stays in sync and its replay plays back the same.
- **An online game starts as in 1.1.9**: logos, movie, title and select screen as before. (The test builds' black
  "Connecting..." screen is off; `T5_ONLINE_FAST_BOOT=1` in Extra settings brings it back.)
- **START with SELECT no longer resets an online game.** The soft-reset chord is removed from both players' input
  online, also in replays. The START skips of intros and replays work as in 1.1.9.
- **White costume fixed.** When a custom costume was missing or refused, the game fell back to costume colour 0,
  which can look white. Now both PCs use a plain "nothing worn" costume instead. Valid custom costumes are unchanged,
  and old replays still play as they were recorded.
- **Blocked lobby port.** If the lobby's usual port is blocked on your network, the launcher can fall back to the
  server's TCP port 443 (same certificate checks). It works only when the server has that listener turned on; the
  game traffic itself still uses UDP.
- **Rematch inside the game.** After a casual match (Quick Match, challenge, invite, classic room) a panel in the game
  asks "Rematch?": accept or decline with your pad (the panel shows your own buttons, or the keyboard keys), with a
  10 second countdown and your opponent's answer. If both accept, the rematch starts in the running game without the
  launcher coming to the front; decline or time out and you are back in the lobby. Buttons mashed at the end of a
  match cannot answer it by accident. It needs both players on 1.2.0 and the updated server; otherwise the launcher's
  Rematch buttons work as before. Ranked sets, community rooms and training rooms keep their own flow.
- **Pacing for variable-refresh screens (off by default, experimental).** `PS3_VRR_PACING=1` or `2` in Extra settings
  tries to show frames at an even 59.94 Hz; `0` (the default) is the old behaviour. Nothing has been measured, so
  it is not known whether it helps. It does not change the game's timing, only when frames are shown.
- **Rollback delay from jitter (off by default, experimental).** `T5_RB_NET_ADAPTIVE_DELAY=1` adds a little input
  delay from the ping spread before a match. Not measured.

### Lobby and rooms
- **Rooms with several tables.** The host of a casual community room can choose "tables" instead of a single line:
  with 8 players, 4 matches run at once. The server pairs free players, the host can change a pair that has not
  started, "Sit out" keeps you in the room without being paired, and you can pick a table to watch. Each table plays
  its own first-to set. It needs a 1.2.0 server and a 1.2.0 launcher (an older launcher is told to update). Not yet
  played with real players.
- **Private messages and mute.** Write to a player privately. Messages go through the server only while both of you
  are online; there is no history, nothing is stored, and closing the launcher loses the conversation. Mute hides a
  player's chat, mentions and invites for you (a muted-players list has Unmute); Block works as before. Messages are
  not end-to-end encrypted. If you report a private line, only that line is kept for the moderators. Not yet used by
  real players.
- **DEV badges and mentions.** Developers get a DEV label in the player list and chat. Write `@name` in public chat
  and press Tab to complete a name; the player you name gets a highlight and, if the notification setting is on, the
  sound and taskbar flash.
- **Chat filter.** The server blocks chat lines and new player or room names that contain hate terms
  ("Message blocked: hate terms are not allowed."). Existing names are not changed. The server owner can turn it off.
- **Ranked per fighter.** Your profile now lists every fighter you played in counted ranked games with games, wins,
  losses, draws and win rate (before: only your top five fighters, ranked and casual together). Rating and rank are
  unchanged.
- **Rooms: watch your table while you wait.** In a community room you watch the match at your table automatically
  while you wait for your turn (on by default; "Automatically watch" in the room view and in Settings -> Spectators).
  When your turn or the ready check comes, the spectator game closes at once. Private rooms: members only. Known:
  after your first room match your game stays open for the next match, and auto-watch does not start again until it
  is closed.
- **Chat says why a line was refused.** A line the chat filter or a mute refuses now says why on the status line
  instead of vanishing.
- **Watch automatically while idle (off by default).** Settings -> Spectators -> "Automatically watch matches while
  idle": after 15 s idle in the lobby the launcher can watch your room, a friend, or a public room. Your own match,
  a queue search, a challenge or a ready check always comes first. Private or hidden rooms are never picked. Not yet
  checked in a long session.
- **Leaving a replay.** SELECT now always closes a replay or a live watch, also during the first loading and between
  fights, where it could do nothing.

### Picture and sound
- **Picture format** (Settings): Whole picture (default), Fill the screen (no bars, edges cut), Stretch, 4:3 (the
  middle of the picture) and True 4:3 (the game draws a real 4:3 picture; offline only, online you get the 4:3
  middle). For 16:10 and 3:2 laptop screens use Display -> "Window, my own size". Everything but True 4:3 changes only
  what you see, so the two players of a match can choose differently.
- **Moonlit Wilderness and the other soft-focus stages**: the thin dark lines at the bottom and right edge of the
  picture (with Stage blur / glow On) are fixed.
- **Sound when a match is found** (Settings): the game's announcer "Get ready for the next battle" (default; read from
  your own installed game on your PC), the old beep, your own short WAV file, or off, with a Play button. If the
  announcer line cannot be read, the beep plays.

### Training
- **Dummy recordings follow the dummy.** In Practice with the dummy on the right, LEFT in a recording is the dummy's
  forward (toward you) and RIGHT is its back, and playback keeps forward and back when the dummy crosses to the other
  side. Recordings still live only while the game runs. Please re-record old slots after the update.
- **Skip replays and round endings offline** (Settings -> Round endings, off by default): the between-round replays
  and animations go by themselves. In Versus both players' are skipped; in the one-player modes only yours, Arcade never
  opens "new challenger", and nothing is pressed while you hold SELECT.
- **Practice reset waits until you stand.** SELECT+3 used to reset while a fighter was still flying or lying down; now
  it waits until both fighters stand (at most about 4 seconds).
- **Frame data.** Contact tracking got small fixes. A second way to calculate advantage can write a text log for
  developers (`T5_TRAINING_ADV_COMPARE=1`); it shows nothing in the overlay and is off by default, and the numbers you
  see are calculated as in 1.1.9. The position reset in Practice still resets positions only, not a full "back to
  neutral".

### Launcher
- **The update check asks the lobby first**, then GitHub, with the same release checks and signed downloads as before.
  It keeps working when GitHub is slow or its limit is reached.
- **Replay folder.** Settings -> Replay folder lets you pick where replays are saved; the Replays list, "Open replays
  folder", the profile links and problem reports use the same folder. A missing or read-only folder is reported and
  the default folder is used until it is back. The launcher no longer deletes old replays when it starts; use the
  Replays tab.
- **Shader warm-up runs in the background.** BUILD GAME is done when the build is done. After it, a hidden, muted game
  plays six short fights (at most three minutes) at low priority to fill the shader cache, and stops when you start a
  real game. The old warm-up step inside the build is gone.
- **Warning before building on an old Intel GPU.** On an Intel HD 4400 or older the launcher asks before it starts
  BUILD GAME (Continue or Cancel); it is only a hint from the graphics card's name. You can turn it off with
  `gpu_build_warning` in launcher.json. If the graphics device is lost at start (exit code 12) on that card, the
  launcher names the case and links the fix.
- **Controller hint.** The first time you start the launcher it explains that its own button bindings and macros take
  priority over the game's Controller Setup; the Controls window keeps the reminder.
- **Settings are saved safely**: the file is written to a temporary copy first, so a crash cannot leave it empty.
- **Copy, paste, cut and select all** work in launcher fields with a non-Latin keyboard layout.
- **Texts** for all new items in English, German, Spanish, French, Japanese, Korean and Brazilian Portuguese.

### Lobby server (for operators)
- New optional settings, described in docs/DEPLOY_1.2.0.md: `T5L_TCP_FALLBACK_PORT` (443; default off),
  `T5L_INGAME_REMATCH` (default on, `T5L_INGAME_REMATCH_SECONDS` 10) and `T5L_CASUAL_REMATCH_POLICY`,
  `T5L_AUTO_SKIP_INTRO` (default on) and `T5L_AUTO_SKIP` (default on; still needs both players' box), `T5L_PRIVATE_CHAT` (default on),
  `T5L_CHAT_FILTER` and `T5L_CHAT_FILTER_PATH` (default on), `T5L_COMPAT_GROUPS` (empty: only identical builds play
  each other; no group is shipped).
- `t5lobby-admin badge NAME dev` gives or removes a DEV badge; there are admin commands for server-wide chat mutes
  and the chat filter. The database gets one small migration (badges): take a backup first.
- The server can hand the latest release information to launchers (`t5lobby-admin release X`).

### European release
- Unchanged: the European PSN release (NPEA00019) plays offline only, online play for it is not supported, and
  European and US builds are never matched. The only new thing is a private review tool for the owner; it changes
  nothing in the game.

### Fixed during integration
- `--search ranked` / `--search casual` on a built game always stopped at "Build the game first": it now waits for the
  launcher's game check before it starts the search.
- A rematch after a casual challenge or room game reconnected both games instead of going on in the running session
  (every casual game is a set since 1.2.0, and the decided set let the game go before the rematch window ended).
- The rematch after such a game ignored the players' stage and side wishes (it drew a random stage).
- "Host for friends" from the release zip refused to start ("Cannot load the chat filter").
- On a relayed connection the launcher answered every punch packet, also the answers, so two launchers could keep
  sending them to each other for the whole match.
- Extra settings written in another letter case (for example `ps3_vsync`) were not seen by the online checks.
- A taken-back accept could close the game of a rematch the lobby had already set up.

### Not in this release
- True 4:3 online is not possible yet (its camera changes the game state, so two PCs would drift apart).
- Sidestep from a crouch is not done.
- A cheaper lightning effect and sound-core speed-ups for slow PCs are not done. An experimental faster maths path for
  slow PCs is in the source but compiled out by default.
- Frame data for some moves can still be wrong.

## v1.1.9 (2026-10-29)

**Fair ranked sets, several challenges at once, frame data for every hit, "always see me on the left", the European
release offline, and a launcher crash fixed.** A crash or a lost connection between two games of a ranked set no
longer loses the set: you have 90 s to come back and the set goes on with the same score and sides; only the
**Leave set** button gives it up at once. The leaderboard counts ranked and casual games apart. In the lobby you can
send up to five challenges and cancel them, pick the input delay as the challenger, and sort the player list. The
training overlay shows every hit of a string on its own line, active frames like i13~14 and KND, at the top or the
bottom of the picture. Casual matches can show you on the left as P2. The European PSN release (NPEA00019) now
builds and plays offline. Also fixed: the launcher closing by itself now and then (Python's memory clean-up in the
wrong thread), a phantom DirectInput pad pressing buttons by itself, and HP bars flickering online with an unsteady
ping. Both players need 1.1.9. After the update press **BUILD GAME** once, as the launcher asks.

### Launcher
- Python's garbage collector runs on the Tk thread only (`launcher/tkgc.py`): closed windows' pictures, variables and
  fonts were freed in whatever thread allocated (the lobby client, workers), and a Tk interpreter freed there aborts
  the process (Tcl_AsyncDelete). Stress test of the real launcher: `tests/launcher_gc_stress.py` (also from a release folder).
- Several open challenges at once (up to five, to different players) with a Cancel button each; the first one accepted
  starts the match and the others are withdrawn on both sides; the lobby chat has a line for each step.
- The challenger chooses the input delay (Auto, 0, 1, 2) in a box left of Challenge; the challenged player sees it on the
  card; the match and its rematches use it (needs a 1.1.9 server).
- The player list sorts by player, rank, status or ping (click the heading, remembered); players you cannot play right
  now come below an "Unavailable" line.
- The leaderboard shows ranked and casual wins and losses in their own sortable columns (an older server: the Record column).
- Texts in all seven languages.

### Lobby server
- Leaving a ranked set is judged smartly (owner's decision). Only the **Leave set** button counts at once: the
  leaver loses the set, the other player wins it and gets the points. A crash, a closed launcher or a lost
  connection between two games (or before the next game's fight began) gives the player **90 s** to come back
  (`T5L_SET_AWAY_SECONDS`): the launcher reconnects, or the player starts it again and logs in, and the set goes on
  with the same score, sides and characters. The other player sees "Alice is reconnecting -- 60 s left". Not back
  in time: the leaver loses the set and the other player gets the points; both gone: the set does not count. 1.1.8
  scored a closed launcher as a lost set at once, even when the player was back 5 s later.
- The history says who left a set and how: "set won 0-1 (your opponent left the set)", "set lost 1-0 (you did not
  come back within 90 s)".
- The sides of a ranked set stay the same in all its games (owner's decision): the coin is thrown once, when the
  set begins. Best-of-3 sets already kept them in 1.1.7; now also a game played again after a player came back,
  and the ranked rematches of launchers without sets (they drew the sides again each time). Quick matches keep
  their coin per match.
- The leaderboard counts ranked and casual games apart: each row now has ranked wins/losses and casual wins/losses
  (games, as on the profile; every game of a ranked set counts). The old fields stay, so older launchers show the
  board as before; the columns appear with the 1.1.9 launcher.
- Up to five open challenges per player, 0.7 s apart; a second challenge to the same player is refused; accepting one
  withdraws the rest (`challenge_update` state `withdrawn`); the challenger's input delay is part of the challenge
  (feature `challenges2`).

### Practice
- Frame data: a string or juggle shows every hit on its own line (Devil Jin 1,2,3 was one line, or startup 0);
  moves with several active frames show them (Jin d/f+1 is i13~14); a knockdown reads KND at once; a tech roll
  or wake-up is no longer taken for the opponent's move (Nina d/f+2 showed HIT +24); a crouch is no knockdown.
- New launcher setting Settings -> Training overlay -> Position: Top (default) or Bottom of the picture.

### Game
- Phantom DirectInput pad (a second player pressing Up or buttons by itself, ports flipping): a DirectInput
  device gets a port only after it has read well for 1 s; one lost 3 times within 30 s, each time soon after
  it was found, is ignored until it has been gone for 5 s (one log line); a lost device is dropped before the
  rescan; buttons held when a device gets its port count only after they were released (ps3recomp patch 0087).
- Online: the HP bars no longer flicker when the ping is unsteady. After a hit, the orange part of a bar stalled
  and stepped back at every rollback, because the re-simulated frames skipped the pass that drains it (the draw cut,
  `src/rollback/rb_icall.cpp`). Now the bars look the same as in a match without rollbacks, frame for frame. This
  costs ~0.02 ms per re-simulated frame and does not change the netplay sync.
- `controls.ini`: a key given twice in a section, or a section given twice, is reported in the log with both
  line numbers (patch 0087).
- **Always see me on the left** (casual matches): as P2 in a challenge, a friend's invite or a room that is not
  ranked, your screen shows the fight mirrored with you on the left (HUD halves swapped, names and timer readable)
  and your left and right are swapped; your opponent sees the normal picture and the game simulates the same
  (ps3recomp patch 0086, `src/netplay/always_left.cpp`). Ranked, Quick and tournament matches stay as they are.
  Settings -> Screen side, and the same checkbox in the Online tab's casual row; offline, Versus fights show the
  P2 side. Known: one-sided details (scars, writing on clothes) appear the other way round.

### European release
- **The European PSN release builds and plays offline** (TEKKEN 5 DARK RESURRECTION, NPEA00019 v01.00, with its .rap): BUILD GAME takes it next to the US package; its Arcade, Ghost and VS battles, with sound and movies. It plays offline only for now -- online play for it comes in a later update (the Build tab, the Online tab and "Check my problem" say so); European and US games are never matched (other build ID). The US version is unchanged. docs/EU.md.

### macOS (test builds)
- The practice tools, training, stage unlock and direct fight are on by default in a Mac build (`--macos-offline`
  builds the game alone); online stays off. They work now: `src/` read the runtime's semaphores with the Windows
  layout. Windows is unchanged.
- The Metal renderer logs `[fps]` and real `[slow-frames]` times; a second scripted pad (`PS3_PAD_FILE2`); a
  compiler warning fixed (ps3recomp patches 0100-0102). The training overlay is not drawn on the Mac yet.

### Tests
- `tests/launcher_challenges_click.py`: four real launcher processes in a real Tk main loop against a local lobby
  server; clicks on rows, headings, buttons (challenge, cancel, accept, sort) and checks both sides.
- `lobby/tests/test_challenges.py`; `tests/i18n_layout.py` walks the open challenges, the sorted lists and the split board.
- `tests/test_pad_flap.py` (`tests/c/pad_flap_test.c`): a fake DirectInput with a real stick and a phantom
  that flaps, through the real hot-plug and sampler threads.
- `tools/hp_bar_check.py`: the HP bars of a rollback pair at RTT 120 +-20 ms against the same match without
  rollbacks, frame for frame (before: 116 of 1,196 frames differed; now 0).


## v1.1.8 (2026-10-28)

**Hotfix: the lobby chat's input field and Send button are back.** In 1.1.7 the chat card was built without its
input row, so players could read the chat but not write. Nothing else changed: the game code is the same as 1.1.7's,
so there is no BUILD GAME after this update, and 1.1.7 and 1.1.8 players play each other.

### Launcher
- The chat's input row is built again (`lobby/t5lobby/tk_views.py`: a method added in 1.1.7 had ended up in the
  middle of the chat card's build, and the lines after its `return` never ran).

### Tests
- A real launcher tab types a line, presses Send, and a second player receives it (`test_tk_tab.ChatInputTest`).
- No code after a `return`, `raise`, `continue` or `break` anywhere in the launcher, the lobby client and the tools
  (`tests/test_no_dead_code.py`).

## v1.1.7 (2026-10-28)

**Handicap up to 150 %, City at Sunset without black frames, the EWGF lightning on slow graphics cards, fighter
pictures in the character select, a fair coin for ranked sides, and an update that can never strand you again.**
Casual matches take a health handicap from 30 % up to 150 % (each player their own); City at Sunset no longer
drops single black frames on PCs below 24 threads; Kazuya's and Jin's lightning lasts as on the PS3 on slow
graphics cards; the ranked character select and your profile show the fighters' pictures; ranked and quick
matches draw P1 / P2 by a coin; the lobby chat shows clearly who wrote what; a Community Discord button. A new
launcher that closes by itself right after an update now gets the old one back automatically. This release also
contains everything of 1.1.5 (training rooms, side and stage choice, the real ping, practice tools, stats, graphics
settings for weak PCs -- see v1.1.5 below), which was withdrawn, and 1.1.6's fix. Both players need 1.1.7. After the
update press **BUILD GAME** once, as the launcher asks.


### Launcher
- Fighter pictures in the ranked character select and the profile's main-fighter portrait show again
  (`lobby/t5lobby/fighter_art.py`, `rank_art.py`): 1.1.5/1.1.6 read them from the game but called `after(func)`
  instead of `after(0, func)`, so no window heard of it; a second size asked meanwhile is made too. Checked in the
  real launcher of the release layout with a local lobby.
- The warning about an unsupported v01.01 package shows before the first build (GitHub #20/#21,
  `launcher/core.py` `make_peek_keys`, `tools/build_game.py`): a fresh release folder has no `keys/ps3.keys` until
  BUILD GAME's keys step, so the Build tab could not look inside the package. Choosing a package now makes that
  key file in the background with the keys step's own `tools/make_keys.py` (same public data, a few KB, written to
  the output folder where the build reuses it); the line under the package says it is checking, then turns red
  for v01.01. That line also wraps instead of being cut off (German).
- The launcher never closes because of its own helper code (`launcher/t5dr_launcher.pyw`): an error in a button,
  timer or startup step -- `SystemExit` included, which Tk lets through and which closed 1.1.5 -- goes into
  `launcher.log` and the window stays open; errors in the launcher's threads are logged too (they were printed
  nowhere under pythonw). Only the player's close ends it.
- An incomplete release folder (no `deps/ps3recomp`, `toolchain/llvm`, `runtime/` or `python/` -- the zip not fully
  extracted, or run from inside it) is called that (`tools/prereqs.py`, `launcher/core.py`, `tools/build_game.py`):
  the Build tab and BUILD GAME say to extract the zip again with "Extract All" into a short path such as `C:\T5DR`,
  and "Install missing..." no longer offers Git or Visual Studio for it (1.1.6 offered Git; installing it changed
  nothing). A developer's checkout still gets Git offered.
- Lobby chat: easier to see who wrote what (player feedback; `lobby/t5lobby/tk_tab.py`, `tk_views.py`, `theme.py`): the
  sender's name in bold in a colour of their own (from the name, the same on every PC, readable on the dark card),
  your own name in the accent colour, a name line with space above whenever another player writes, and the
  launcher's and server's lines muted.
- A "Community Discord" button in the launcher's header, beside "Check for updates": it opens the players'
  Discord (https://discord.gg/4DwDHAkk2x, `launcher/core.py` `DISCORD_URL`) in the browser; the report window
  names it for questions too.
- Updates are checked at every start and offered right away (`launcher/updater.py`): the launcher asks GitHub each
  time instead of reusing an answer up to an hour old (why some 1.1.4 launchers kept offering the withdrawn 1.1.5
  after 1.1.6 was out), conditionally with the cached ETag and Last-Modified so an unchanged answer is a 304 that
  does not use up GitHub's 60 requests an hour; "Update available" opens by itself after the start -- once per
  session, never during a build, a game or an online match (then when it ends). "Check for updates" stays.
- Without the launcher's fonts (Bahnschrift, Segoe UI: Wine / Proton, some older Windows 10) nothing is cut off any
  more (`lobby/t5lobby/theme.py` `width_factor`): a wider stand-in face is drawn smaller by how much wider it is
  (es / fr / pt-BR were cut off in 1 to 43 places). The cut-off walk no longer skips on such a PC, and
  `tests/i18n_layout.py --without-font NAME` checks it.
- Online tab: "Strict (ranked: +-150 rating)" and the side / stage choices no longer run into each other (German,
  Japanese at 100 % and 150 %): the choices move to a line of their own when both do not fit
  (`lobby/t5lobby/tk_views.py`). The cut-off walk (`tests/i18n_layout.py`) now also reports widgets of one grid
  row that overlap.
- The update window shows the release notes as flowing paragraphs (`launcher/updater.py` `notes_summary`): the
  CHANGELOG's line breaks at 120 characters made lines break in the middle; paragraphs and list items are one line
  each now, wrapped by the window, with the lists and headings kept. A cached answer of an older launcher is asked
  again once.
- Online tab: a challenge shows the challenger's ping before you answer (player feedback: "had no idea of this
  guy's ping until after I accepted"; `lobby/t5lobby/tk_tab.py`, `tk_views.py`). The card was drawn before it had
  read the challenge, so a first challenge showed no name and no ping, a later one the previous challenger's name
  and still no ping. The ping is the server's estimate, or the launcher's own (the lobby list's number) when the
  server has none or does not know it yet (`client.py` `ping_info`). The badge no longer stands apart from the
  name on challenge and invite cards with a ping.
- A challenge chimes and flashes the taskbar button like a found match or an invite (player feedback: "so I can
  have it minimized and know I got challenged"; `lobby/t5lobby/notify.py`, `tk_tab.py`): only while you look
  elsewhere, with the same setting, once per challenge and at most once a minute for the same challenger.
  The setting now says so: "Sound and taskbar flash when a match is found, I am challenged or invited, or
  someone joins my room" (all languages).
- The challenge and a friend's casual invite show the sender's side / stage wish on the card ("wants to be P2 on
  Aurora Australis"; `lobby/t5lobby/tk_views.py`, `tk_casual.py`): since the redesigned Online tab only the
  hidden bar text had it, so you saw it only after accepting.
- Tests: `test_controls_ui`'s runtime comparison failed on the main checkout's `deps/ps3recomp`, a patch series
  behind (0053; the series is at 0083); on a tree prepared fresh with `tools/prepare_ps3recomp.py` it passes, on
  a1bd816 and on this branch. A tree found on its own is now used only when its stamp names this series
  (`tests/helpers.py` `ps3recomp_series_problem`); otherwise the test skips and says why.

### Updates and releases
- An update keeps the new launcher only once it has run for 15 seconds or was closed by hand
  (`launcher/updater.py` `CONFIRM_AFTER_MS`, `App.on_close`): a new launcher that closes by itself before -- as
  1.1.5's did 2 s after its start -- gets the old files back and the old launcher starts again. The confirmation
  lives in the new launcher, so this guards the updates to 1.1.7 and later (the swap step of 1.1.4-1.1.6 already
  rolls back a launcher that ends unconfirmed; 1.1.5's confirmed after 0.3 s). The swap step's marker leaves the
  environment at the start, so nothing the launcher starts in those 15 s inherits it.
- The release smoke test starts the launcher from the zip with a package chosen (a stand-in .pkg header) and
  requires it alive after 15 s (`tools/smoke_release.py`); the preflight runs it with the GUI checks, the release
  workflow requires this starter check (it was informational). On a PC without a package around, the old check
  passed 1.1.5's zip; this one fails it and passes 1.1.6's.
- `tools/update_drill.py`: the update a player makes, for real, from an older release zip with a real package, to a
  release by its tag (a pre-release too) or to a local zip; `--close-after`, `--expect rollback`
  (docs/RELEASING.md "Update drill").
- The release order is mandatory (docs/RELEASING.md): PREFLIGHT OK with the GUI checks, CI green, tag, the draft
  published as a pre-release (the workflow now makes every draft one), update drills from the last two releases
  with a real package, then marked latest, then the lobby's release notice. Never a tag on a red or skipped check.

### Developer tools
- `tools/build_game.py`'s deps step no longer says "already done" for a ps3recomp checkout with an older patch series:
  `tools/prepare_ps3recomp.py` notes the series it applied (`.git/t5dr-prepared.json`), and a checkout whose series
  differs (or, unnoted, that a patch of the series still applies to) is prepared again; the old tree is kept aside
  unless it is exactly what was prepared. A release's vendored copy is never touched. The preflight's unit tests run
  against the tree the zip is built from.
- `tools/build_game.py` checks the Python version before any step: with Python older than 3.10 it stops at once with
  "T5DR needs Python 3.10 or newer; this is X.Y at <path>" and the macOS hint (brew install python@3.12, a venv made
  with python3.12). A Mac's system python3 3.9 used to get through keys, decrypt and unpack and fail only in the lift.
  `tools/prereqs.py`'s Python line says the same.
- CI, Monday "runtime" job: ps3recomp patch 0083 (test shims, `tests/sync_stress` only) lets `sync_stress` and
  `test_cond_semantics` link again (hooks of patches 0063 and later they do not link). Nothing built for players
  changes; the code ID does (it covers every patch), so 1.1.7 asks for one build anyway.
- CI, push job: `tests/ci_unittest.py` prints the time per module and why tests were skipped, annotates each failure
  at once, and runs the tests in a child process so a test process that dies is named (exit code, the running test).
  The launcher's cut-off walk skips its comparison, with the reason, on a PC without the launcher's fonts (Segoe UI,
  Bahnschrift): without Bahnschrift es/fr/pt-BR "cut off" where no player's Windows does. (The push job's red run did
  not reproduce here; docs/CI.md lists what was tried.)

### Lobby server
- Ranked: P1 and P2 are drawn by a fair coin for every set (queue, ranked rooms, a ranked rematch) instead of making
  the player with the lower ping to the lobby server P1; quick matches are drawn too. The games of a set keep their
  sides. Server-only: 1.1.6 launchers play the side they are given (docs/RANKED.md "Sides", docs/DEPLOY_1.1.7.md).
- **My health (casual) up to 150 %** (a player request: "my friends and I like to play at 120 %"): 150 % down to
  30 % in steps of 10 for quick matches, challenges, invites and rooms (training rooms too); ranked and tournaments
  stay 100 %. The game's own handicap takes it as it is (217.5 health at 150 %, the bar drawn against each fighter's
  own maximum, KO and results unchanged; `src/netplay/match_rules.h` limit 150). Only a 1.1.7 launcher whose game
  plays it may ask for more than 100 (cap `life150`, server feature `handicap150`); a launcher without it (1.1.6) is
  never sent a value above 100 (`server/matchrules.py`, `tk_rules.py`, docs/ONLINE.md, docs/NETPLAY.md "Above 100 %").
  Real pairs at 150/100 and 120/110: 0 mismatching frames, results counted, replays identical.

### Picture
- City at Sunset (the Tekken 5 stage, stage 4) no longer flashes black: with Stage blur / glow Off (the default) and
  one vertex worker (every PC with fewer than 24 logical processors, and power saving) single frames showed only the HUD
  on black, sometimes with a slanted sliver of the stage -- the "flicker" and "tearing" players saw, with VSync on
  or off. The skipped glow draw had queued its vertices into ring space the next draw (the picture's copy to the
  screen) then reused (ps3recomp patch 0082). Players need BUILD GAME once (the launcher asks).
- `tools/flicker_check.py`: counts such frames in a real fight (frames read back without stopping the GPU,
  `LD_FRAME_DUMP_ASYNC=1`).
- **Hit effects no longer vanish on slow graphics cards (GitHub #12: the EWGF's lightning).** On a card slower than
  the game (an old GT 730 at ~30 fps) the lightning of the Electric Wind God Fist and the other hit effects ended
  after a few frames (3-13 pictures instead of 60-70). The renderer read the game's commands before the game had
  finished the frame: it now waits for the game's own "frame finished" signal (its semaphore ACQUIRE), as the PS3's
  graphics chip does and as the Mac build already did (ps3recomp patch 0085). With a card slowed to ~29 fps on this PC
  the EWGF's lightning lasts 68-85 pictures again; frame rates unchanged (stages 17, 19 and 4; stage 4 also on 4 and
  8 logical processors).
  Online nothing changes for the game: the rollback keeps the frame counter behind that signal counting forward and
  the renderer takes it as a count (`src/rollback/rb_state.cpp`); e2e rollback and relay matches 0 mismatching frames,
  replays identical. `GCM_SEMA_ACQUIRE=0` under Extra settings goes back. Players need BUILD GAME once.
- `tools/effects_test.py`: scripted EWGFs with a slowed card in a real fight; PASS when every one shows its effect
  for 40+ pictures.

### Speed
- PCs without FMA3 (Intel up to Ivy Bridge and many Pentium / Celeron, GitHub #12's i3-3240; AMD before Piledriver): the game's fused
  multiply-adds run in software there; the common case now takes a double-precision path, 1.7x faster and bit for bit
  the same as the instruction (ps3recomp patch 0084). The main thread needs 3-6 % less processor time on a 2-core
  stand-in of that PC; nothing changes on CPUs with FMA3. Online unaffected (0 mismatching frames against a 1.1.7
  build without it).
- The SPU signal log flushed the game log on every signal (found by the Mac build's compiler); it now flushes only for
  the 24 lines it writes (patch 0084).
- `tools/perf_compare.py`: the release gate's speed check -- offline fights on all and on 2 cores, rollback pairs
  (pictures shown twice, mismatches, fps) and the e2e netcode and ranked scenarios, then a before/after table
  (docs/RENDER_PERF.md "1.1.7: before/after measurements").

## v1.1.6 (2026-10-27)

**Hotfix: the 1.1.5 launcher closed right after it started.** On a PC with the game's package (.pkg) chosen in the
Build tab, or one found in Downloads, the Desktop or Documents on the first start, the 1.1.5 launcher showed its
window for about two seconds and closed, also right after the update from 1.1.4. 1.1.5's new check of the package's
version read inside the package with ps3recomp's `pkg_extract.py`, which in the release zip ends the program when the
package key is not passed to it; the launcher now passes the key file when there is one and treats a missing key as
"cannot look inside" (the check then uses the package's header, as before 1.1.5). Nothing else changed.

**Stuck on 1.1.5?** Rename your .pkg file for a moment (for example add `.old` to its name), start the launcher, let
it update to 1.1.6, then give the file its name back. Or download `T5DR-Online-1.1.6.zip` and copy everything inside
its folder over your T5DR folder. After the update press **BUILD GAME** once, as the launcher asks.

### Launcher
- The package check never closes the launcher (`tools/build_game.py` `_pkg_tool`, `launcher/core.py`): the key file's
  path for `pkg_extract.py`, and its `SystemExit` caught. A test runs the check with the release's `pkg_extract.py`.

### Release workflow
- The publish job gets the zip through the Actions cache (the private repository's artifact storage was full).
- CI: the push job may take 30 minutes; the stub step builds `T5DR Online.exe` like the release.

## v1.1.5 (2026-10-27)

**Train online with a friend, choose your side and stage, see the real ping, and a faster game on weak PCs.**
Online training rooms with endless health, a health handicap and P1 / P2 and stage choices for casual matches; the
Ping column counts the regional relay servers, and far matches get more input delay so the rollback jumps less;
offline practice tools (position resets, dummy behaviours, 5 recording slots); a stats page and your match history
with its replays; graphics settings and a 2-core mode for weak PCs; signed updates; and the game builds on macOS
(Apple silicon, offline), thanks to n0madic. Both players need 1.1.5: training rooms and the handicap change what
the game simulates online, so 1.1.4 and 1.1.5 games are never paired. The launcher offers the update itself; after
it, press **BUILD GAME** once (a shader warm-up then plays every stage once; **Skip warm-up** ends it). The new
online features need the lobby server updated; 1.1.4 launchers keep working with it.

### Online
- **The Ping column reads right for players far from the lobby server.** Two friends in North America saw each other
  at about 200 ms: the list added both round trips to the lobby server in Germany. The list now also carries every
  player's round trips to the regional relay servers, and the launcher shows the shorter way, as the matchmaking
  already did (about 50 ms through the relay in Oregon for those two). Estimates keep their "~"; a player you played
  since the launcher started shows the ping measured in that match, without "~".
- **Matchmaking remembers the measured ping.** Quick and Ranked already looked for nearby opponents first and widened
  the search while you wait; two players who played each other in the last 7 days now count with the ping they really
  had (often much lower than the estimate), so neighbours far from every server find each other at once.
- **Ping and connection before you accept.** The found-match card, a challenge and a friend's invite show the ping
  (estimated, or measured in your last match together) and whether the match will most likely be a direct connection
  or go through a relay server. In all seven languages.
- **Fewer hitches in rollback fights.** When one game ran a little ahead, the correction that lets the other catch
  up used to freeze the picture for up to three refreshes -- or for none and then again a moment later; it now holds
  one picture for exactly one refresh, and only when needed (1-3 times a match instead of 5-16). While a rollback
  fight runs, frames also get 2 ms more room before the screen's refresh, so a frame that had to correct a prediction
  is less often late. On this PC at 60 / 120 / 180 ms ping: 50 / 67 / 62 pictures shown twice per player and match
  before, 38 / 40 / 36 now (most of the rest is first-time shader work, which the shader warm-up after BUILD GAME
  removes). Input to screen: ~1-2 ms more. Both games stay in step as before.
- **Smoother far matches.** Above 150 ms ping both games now get 3 frames of input delay (4 above 250 ms) instead of 2,
  so the rollback corrects less and the characters jump less. Ranked and casual alike; a server setting
  (`T5L_PING_DELAYS`).
- **A rematch after the relay tries the direct connection again.** When a match had to go through the relay server
  (for example because Windows Firewall blocked the game for a moment), every rematch of the session used to stay on
  the relay, with longer ping and more freezes, although a new match would have played direct. Now the next rematch
  connects anew and plays direct when that works. Only when it fails again do the rematches stay on the relay. Such a
  rematch takes a few seconds longer to start. In the lobby server: 1.1.4 launchers get it too.
- **The lag check counts the time the games stood still.** A match in which the games kept waiting for each other's
  inputs could still read "That is what the ping explains" (one match waited 92 s of about 4 minutes and ran at
  40 fps). Now such a match says, for example: "This match lagged: the games waited 92 s for each other's inputs. A
  wired connection and no uploads during matches help." In a ranked set, **Leave: too laggy** is offered after it,
  as after any laggy match. In all seven languages; in the lobby server, so a 1.1.4 launcher shows such a match as
  "more lag".
- **No 20 s wait after the last rematch.** When a set ended (rematch declined, the time ran out, a player left), both
  games kept the connection; when the way between them then closed (a relay after the rematch window), they stood
  waiting for each other for 20 s, and a new match found in those seconds made the launcher restart the game for every
  later match. The launcher now ends the game's connection as soon as the set is over, and gives a game that is still
  waiting for a lost opponent the time it needs before it counts as not answering.

### Training
- **Training rooms: practice with a friend online.** **Create room -> Training room**: you and a friend fight
  with endless health like in Tekken 8's practice lobby -- damage never KOs, no hit and no combo, health refills a
  second after the last hit, no round timer, and nothing is counted (no rating, record, history or penalty). Hold
  SELECT for a second to give up and end the fight: both games go back to the character select by themselves, so this
  is also how you pick other fighters. **Leave room** works at any time, during a fight too. Both players need 1.1.5;
  rollback, replays and spectating work as in any match. In all seven languages.
- **Practice tools** (Practice, offline only; Settings -> Practice tools, on by default): hold SELECT and press 3 to
  put both fighters back where the fight started, f+3 / b+3 to put the dummy against the wall in front of / behind
  you, df+3 / db+3 to put yourself against the wall in front of / behind you. SELECT+1 records the dummy (your pad
  plays it), SELECT+2 plays the recording once, SELECT+4 in a loop; 5 slots (tap up / down with SELECT). Tap
  forward / back with SELECT for what the dummy does: as set in the game's menu, blocks after the first hit,
  crouches, walks forward and back, sidesteps. Never in online matches, replays or spectating; online matches are
  unchanged. Player requests; docs/TRAINING.md "Practice tools".
- **Frame data: moves whose hit reaction looked free too early show the right number.** Bryan's d+4 showed -17 on
  hit; it is +3 (and -13 on block). Some hit reactions set the game's "idle" flag long before the defender can do
  anything; the overlay now waits for the end of the reaction there, as the game itself does (checked with the
  defender mashing a jab). Players' report; docs/TRAINING.md.
- **Frame data: moves with a wind-up show their real startup.** Bryan's f+1+2 (a wind-up, then the attack) showed
  i4; it is i22. A move made of several animations now counts from its first frame.
- **Frame data: Bryan's taunt (1+3+4) reads i28, hit, +14.** Its +14 was right, but the overlay called it a block
  and showed no startup (or the one of the move before): the taunt can be cancelled from its first frame, and its
  stun does no damage. Now it counts as a hit, guarded or not (it cannot be blocked), with its own startup (checked
  with Bryan and the defender mashing a jab).

### Casual
- **Choose your side and the stage.** For challenges, friends' invites and rooms you can now ask for P1, P2 or any
  side and for a stage (or Random), next to Strict on the Play online tab. A wish is granted when your opponent does
  not want the same; when you both want P1, a coin flip decides, and two different stages are decided by a coin flip
  too (a stage against Random: that stage or a random one). A challenge or an invite shows what the other player
  asked for, and the match card shows your side and the stage. Ranked and Quick keep choosing sides and a random
  stage for you. Players with a 1.1.4 launcher can still be challenged and invited as before. In all seven languages.
- **Rematch: swap sides.** After a challenge, an invite or a room's match, **Rematch: swap sides** (Y on a
  controller) plays the rematch with the sides the other way round; either player can ask for it.
- **Every stage has its name** (Western Gate, Ghetto Pit, Wolves' Den, ... and the Tekken 5 stages' own names),
  checked in a fight on each of them. The names stay English in every language, as players know them.
- **Health handicap.** **My health (casual)** on the Play online tab: 100 % down to 30 % in steps of 10, for quick
  matches, challenges, invites and rooms (ranked and tournament matches are always 100 %). Both players see both
  values before they accept and on the match card, and in the fight the name under the health bar says it
  ("Alice 70%"). Only between two 1.1.5 players. In all seven languages.

### Launcher
- **Check my problem** (Play offline tab; on the Build tab after a failed build): looks in this PC's logs and
  settings for the problems other players had and says how to fix each, in your language -- a package of another
  version, a damaged or incomplete package, unpacking that ran out of memory, Windows Firewall blocking the game, a
  2-core processor, an old graphics card, Wine / Proton. Nothing is changed or sent.
- **Stats page** on the Online tab, next to the Leaderboard: accounts, players (guests too), matches, ranked
  matches, the last 24 hours, and every fighter's matches, wins, win rate and share of the picks (All / Ranked /
  Casual). Needs the 1.1.5 lobby server.
- **Your record in the profile:** matches played, wins, losses and win rate (all, ranked, casual) and the win rate
  of each of your fighters. Needs the 1.1.5 lobby server (an older one shows the old Record line).
- **Match history with Watch replay:** in your own profile, a match that has a replay on this PC is marked and plays
  on the Replays tab with one click; wins and losses are coloured again.
- **A character select grid** in the Online tab: Random and every fighter, the chosen one lit, your main starred
  (arrow keys, Enter, Esc; Cross / A picks, Circle / B closes).
- **Start a search from a shortcut or Steam:** `T5DR Online.exe --search ranked` (or `--search casual` for a quick
  match) opens the Online tab, logs in with your saved login and starts the search (README "Start a search from a
  shortcut").
- **The game's own messages in the launcher.** When the game shows a message box of its own (for example "The
  installed game data is corrupted"), the launcher shows it on the Play offline tab and in the status bar, with what
  to do; the game window used to stay black or still.
- **A package of another version is named as such.** The launcher reads the package's own version when you choose
  it, and BUILD GAME checks again before it decrypts anything: version 01.01 now says "This package is version 01.01
  of the game" instead of the misleading "The license (.rap) does not belong to this package".
- **Unpacking needs far less memory.** The package is decrypted and written in 16 MB pieces (patch 0074): about
  220 MB at most instead of 6.7 GB, so PCs with little free memory no longer stop with a memory error; a package cut
  short is named as an incomplete download.
- **A build step that prints nothing for long says so**, naming the step and the program it started last, and the
  PC no longer goes to sleep during BUILD GAME (GitHub #27).
- **The Build, Play offline and Settings tabs in the Online tab's look:** rounded cards with their title inside.

### Speed and graphics
- **Minimum requirements** at the top of the README's Requirements: Windows 10/11, a 4-core CPU from about 2014 on
  (Intel Core i5/i7 4th gen, AMD Ryzen or newer; AVX2 recommended), a DirectX 12-capable graphics card, 8 GB RAM.
  The CPU matters most: one fast core.
- **Two frames in flight on a dedicated graphics card:** the game prepares the next frame while the card still draws
  the last one (integrated graphics keep one frame: there it was slower). On a test PC with a slowed graphics card
  fights ran 7-13 % faster; for an old card like the GT 730 we estimate about 28 fps instead of 20 (no such card here
  to measure). `RSX_FRAMES_IN_FLIGHT=1` goes back.
- **Settings -> Graphics (weak graphics cards):** Shadows and Effects, On (default) or Off. Effects Off also hides
  the hit sparks and other hit effects (the EWGF lightning too), flames, smoke, mist and waterfalls. **Lowest (old
  graphics cards)** sets Internal resolution Lowest and switches stage blur / glow and shadows off; effects stay on
  (the hit effects show what happens in a fight); **Default** puts them back. Online, each player can choose their
  own (patch 0079).
- **2-core mode** (found by itself on 2 physical cores, as on an i3-3240 or i5-4210M): the sound no longer prefers the
  game's processor core. `PS3_TWO_CORE_OWN=1` under Extra settings gives the game a core of its own to try
  (docs/WEAK_PC.md).
- **Shader warm-up after BUILD GAME:** the build plays every stage once, so the first fights on each stage no longer
  stutter while their shaders are made (0-4 new ones instead of up to 93 on the test PC; about 3.5 minutes there,
  longer on a slow PC). **Skip warm-up** on the Build tab ends it at once; the first fights then make the rest.
- **Faster intro and menus:** 32-bit A8R8G8B8 textures are converted in one quick pass instead of texel by
  texel (the intro movie's frame: 3.5 ms -> 0.7 ms).
- **An honest verdict in the game log** (`system.txt`, "How the game ran"): `GPU-bound` names the graphics card,
  `CPU-bound` the processor; a lower resolution is suggested only when it helps. Old graphics cards (Direct3D 12
  resource binding tier 1) log per-pass GPU times (`[gpu-pass]`) for us (patch 0075).
- **Hit effects vanishing (GitHub #12: the EWGF's lightning):** not caused by rollback, and the renderer drops
  nothing online (the odd dropped draw of the first rollback tests was gone before 1.1.0). The game itself ends its hit
  effects after a few frames when its frames take longer than a screen refresh: on a PC that runs it at 30 fps or
  less (an old graphics card) most of them, at 60 fps online only in a stretch of long frames. Still open; if you see
  it at 60 fps, send us a clip and the game log.
- **Old graphics cards (GeForce GT 4xx-7xx with the Fermi chip, resource binding tier 1):** less binding work per
  draw for the graphics driver, and the game log says how much per frame (for the next player log; patch 0081).

### Fixes
- **PS4 / PS5 controllers: L2 and R2 are no longer pressed all the time.** A released trigger counted as held when a
  button was bound to its resting end -- which the Controls window did by itself when you let go of a trigger while it
  waited for the next button. That button (L2, R2, a punch, a macro) was then held for good, in fights and on the
  character select (where a held button can pick the wrong costume, or Panda instead of Kuma). Now a DualShock 4,
  DualSense or DualSense Edge trigger counts only when you pull it (past half way for the RX+ / RY+ names), the game
  ignores such old bindings, and the Controls window never takes the end an axis rests at and cleans an old
  `controls.ini` when it opens (Save keeps it). Other controllers and Xbox pads work as before (patch 0070).
- **Setting a button with a trigger in the Controls window:** pulling L2 / R2 sets the trigger's own button (no more
  "several buttons at once"), and the next question waits until you let go.
- **Linux and Steam Deck (Wine, Proton):** the launcher detects Wine and starts the game with
  `RSX_VERTEX_THREADS=0` and `PS3_LWM_FAST=0`; a player on GE-Proton found that these stop the black stage flashes,
  the stage geometry jumping for about a second and the wrongly drawn fighters. Your own value under Extra settings
  wins. The jumping was not caused by 1.1.4's frame overlap (checked with a deliberately slowed renderer and a memory
  check); its root cause is still open. docs/TROUBLESHOOTING.md "Linux and Steam Deck".
- **Better logs for bug reports** (nothing the game does changes): a graphics card that hangs or resets leaves notes
  of what it was drawing (patch 0076); a draw of an unusual kind is named; the game says when a side keeps the fighter
  it loaded in the match before (the open question of white custom costumes online). `RSX_RING_GUARD=1` under Extra
  settings checks the renderer's memory reuse for one evening if you see models' vertices jump.

### macOS (Apple silicon), offline -- build from source (by n0madic, thank you)
- The game builds and plays on macOS 13+ (arm64): `python3 tools/build_game.py --pkg ... --rap ...` then
  `python3 tools/run_game.py` (README "Building on macOS"). Metal draws, SDL2 plays the sound and reads the keyboard,
  VideoToolbox plays the movies. The launcher and the release zip are Windows-only for now.
- **Online on a Mac: prepared, a test build, off by default.** `tools/build_game.py --macos-online` builds a Mac game
  with the online modules (netplay, rollback, direct fight, training). It stays a test build until a Mac-vs-PC match
  ends with 0 mismatching frames (docs/MACOS_ONLINE_TEST.md, the owner's step list); a Mac offers rollback only with
  `T5_MACOS_ROLLBACK=1`. Without the flag a Mac build is the game alone, offline, and the Online tab says so.
- `patches/ps3recomp/0071-macos-port.patch`: the guest runs on its own thread so AppKit has the main thread; Metal
  renderer fixes -- display buffers registered when the backend comes up later, vertex arrays in main memory resolved
  through the IO table (black/white flicker; the D3D12 build shares that function and has not been measured with
  it), one mip level for pitch-linear textures (banded floors), comparing depth-format shadow samplers (a cyan cast),
  one depth snapshot per depth target (black arenas from the second stage on), and the FIFO walker honouring the
  NV406E semaphore ACQUIRE (on by default on macOS, `GCM_SEMA_ACQUIRE=0` turns it off: limbs twitched every frame),
  without the deadlocks that dropped frames; `ps3_ms_now` has a clock off Windows.
- `0072-macos-audio.patch`: the Windows mixer schedule serves SDL2 too, paced on the clock (no more rasp), with thread
  QoS classes on Apple silicon; WASAPI unchanged. `0073-macos-video.patch`: movies decoded by VideoToolbox.
- `0078-macos-online.patch` and `src/platform`: `src/` reaches the host only through `src/platform` (BSD sockets,
  monotonic clocks, POSIX files on macOS; the same Win32 calls as before on Windows); the square root of a negative
  number gives a PC's NaN on Apple silicon; `--hook-slots` lets a Mac intercept the functions the rollback and the
  unlocks detour. Nothing changes for a PC's game: the same results, the same lifted code.
- The ps3recomp checkout uses `core.autocrlf=true` on every OS; `tools/build_game.py` stops early on macOS when
  glslang or spirv-cross is missing and explains Homebrew Python's refusal of `pip install`;
  `tests/test_macos_port.py` compiles every `src/` file for arm64 macOS on the Windows PC. More in docs/MACOS.md.

### Security
- **Updates are signed.** 1.1.5 is the first signed release: the launcher installs an update only when the release's
  checksums carry a valid signature by the project's release key (`SHA256SUMS.sig`, made by the release workflow). A
  release somebody else put on GitHub (a stolen token or login) is refused and nothing changes. Launchers up to 1.1.4
  have no key and update to 1.1.5 as before.

### Servers
- **Lobby 1.1.5** (docs/DEPLOY_1.1.5.md): the relay round trips in the lobby list, remembered pair pings
  (`T5L_PAIR_PING_DAYS`, 7 days, memory only), more input delay for far matches (`T5L_PING_DELAYS`, `150:3,250:4`),
  rematches that try the direct path again (`T5L_REMATCH_DIRECT`, on), the lag check's waiting share
  (`T5L_LAG_WAIT_SHARE`, 5 %), casual side and stage choices, the stats page (`stats`, computed at most every
  5 minutes), training rooms and the health handicap (`match_rules`), and 32 client capabilities read instead of 16.
- **No database change and no relay change:** 1.1.5 opens the 1.1.4 database as it is (training matches are never
  saved), and the relay node may stay as it is.

## v1.1.4 (2026-10-21)

**Jinpachi and Random in casual matches, Start skips the intros and replays online, a chime when a match is found, the game's own rank plates, and a faster game.** Both players need 1.1.4
(the lobby pairs equal game builds, and 1.1.4 changes the game: the skips, Jinpachi and Random online, a stricter
costume check, and ps3recomp patches 0066, 0067 and 0069). The launcher offers the update itself; after it, press
**BUILD GAME** once (the first build takes about 25 s longer than before). Jinpachi in casual matches, the protection
of password rooms, the spectator limits and Watch between a match and its rematch need the lobby server updated;
older launchers keep working with it.

### Online
- **Jinpachi and Random in casual matches.** In quick matches, rooms and friend invites the character select now has
  Jinpachi (top row, right end) and the game's random cell (top row, left end), for both players -- no Arcade
  clearing needed. Ranked matches and tournament sets stay without them, as before.
- **Mokujin and the random cell draw anew in every match.** In a rematch Mokujin used to copy the same fighter as in
  the match before (and every match of the session the same one). Now every match draws again, the same on both PCs
  and in the replay. Replays from 1.1.3 play back as they were recorded.
- **Skip the intros and the replay after a round: both players press Start.** Online they always played to the end:
  the fighters' intros (about 7 s) and the replay after every round (about 9 s). Now the intros before round 1, and
  after a round its slow motion, replay and the way to the next round, are skipped as soon as **both** players have
  pressed Start during them (not at the same moment). One player alone skips nothing, and Start still never pauses
  an online fight. Both games skip on the same frame; replays and spectators show the skips as they happened.
  Offline nothing changes.
- **A chime and a flashing taskbar button when the launcher has something for you:** a match found and waiting for
  your Accept, someone joins your room, your turn in a room, a friend's invite, your tournament set ready, your
  opponent asks for a rematch. A short chime (two soft bell tones, made by the launcher itself), and the taskbar
  button flashes until you come back; only when you are not looking at the Online tab, once for each of these.
  **Settings -> Sound and taskbar flash when a match is found or someone joins my room** switches it off.
- **Smoother matches through a relay server.** When two PCs cannot connect directly, the launcher passes the game's
  packets on to the relay. On a busy PC they waited for Windows to run the launcher (6 ms more round trip typically,
  up to 26 ms in our test) and arrived late and in bunches: deeper rollbacks and more hitches than the ping explains.
  Now the launcher forwards them the moment they arrive (0.2 ms typically, under 2 ms at worst). Tested at 60/120/200
  ms ping with loss and jitter: relayed matches play like direct ones at the same ping, every match in sync.
- **A room stays watchable between a match and its rematch.** The Rooms list used to take Watch away as soon as a
  match ended, although the spectators already watching went on into the rematch. Now the room keeps Watch in that
  pause: you join those spectators, from the session's start as always. Only when both players allow spectators;
  switching it off in the pause stops the spectators at once.

### Speed
- **Faster game code, the same game.** The PS3's registers now stay in the PC's registers between calls instead of
  going to memory and back. On 4 cores under load the main thread needs ~7 % less CPU per frame and the drawing
  thread ~18 % less (pool stage and stage 20: +3 to +13 % fps on a busy PC). Old and new builds played each other
  online frame for frame in sync.
- **Cheaper memory writes in the game code.** The check whether a helper processor of the PS3 watches the spot a write
  goes to is now one quick look instead of a detour: 5-7 % less CPU per frame on the main thread, 15-25 % less on the
  drawing thread, a frame's critical path 5-8 % shorter. More room for a locked 60 fps on 4-core laptops.
- **Weak PCs: the frame goes to the graphics card beside the game's next frame.** On a 4-core PC slowed to 40-50 fps a
  late frame comes about 1 ms sooner (pool stage: median frame 24.6 -> 23.5 ms; stage 20: 20.1 -> 19.1 ms) and 3-26 %
  fewer frames are slow; a PC that already runs at 60 only gains headroom. `RSX_XLAT_OVERLAP=0` (Extra settings)
  turns it off. Details of all three: docs/RENDER_PERF.md.

### Launcher
- **The game's own rank plates.** Next to every name on the Online tab (players, leaderboard, friends, your card, the
  found match, the result, profiles) the launcher shows the rank plate Tekken 5 DR itself uses: Beginner, 9th kyu ...
  Shihan ... Lone Wolf ... Tekken Lord. The plates are not in the download: after BUILD GAME the launcher reads them
  once from your own unpacked game (about a second, in the background) and keeps them in `native\cache\ranks`; until
  then it shows a tag in the plate's colour with the rank's name. The two highest ranks are now called Tekken Lord
  (Kouryu) and Tekken Lord (Kirin) (were Kouryu and Kirin). Ranks and ratings are unchanged.
- **Smoother window.** Resizing redrew the Online tab in about 0.34 s per step (Build tab 0.12 s); now about 0.14 s
  (Build 0.07 s). The Online tab opens the first time in 0.3 s instead of 0.7 s, the window is up in about 1 s
  instead of 1.5 s from the second start on, and the first-start search for the game's files no longer freezes it.
- **Lists that stay put.** The player, room, friend and leaderboard lists change only the rows that changed: no more
  jumping back to the top while you scroll, no flickering selection on every lobby update.
- **Clearer Online tab.** Empty lists say what to do (nobody online, no rooms, no ranked results yet); with the plates
  the RANK column only says what the plate does not (a placement, a provisional rank); a long status line ends in
  "..." instead of running under the output folder. All new texts are in the launcher's six other languages.

### Settings
- **Integrated graphics get Internal resolution Auto by default.** On a PC whose game runs on built-in graphics
  (laptops, mini PCs, handhelds; the launcher knows from the last game's log) the default is now **Auto**: the step of
  your screen, at most 1080p. A step you chose yourself stays; if it is larger than Auto's, Settings and the Play
  offline tab say so in orange. A busy built-in GPU also slows the processor (one power budget): a player's 780M mini
  PC at 4K had its GPU busy 61 % of the time and its processor at 81 % of its clock, with 6-10 % late frames.
- **"Your processor ran at 2.26 GHz (81 % of its normal speed)".** When fights had late frames and the processor ran
  well under its normal clock on AC power, the Play offline tab says so once and suggests Windows' power mode Best
  performance. The launcher changes no Windows setting.
- **Stage blur / glow is Off by default**: the misty swamp and three more stages are sharp, the scrapyard's sun has no
  glow (on integrated graphics at 4K the scrapyard needs ~10 % less GPU time a frame). Players of older versions get
  Off once too; whoever turns it back On keeps On. Online each player chooses for himself.

### Offline
- **Random is random at every start.** Mokujin's copied fighter and the random cell could come out the same after
  every start of the game. Now the game draws them anew from the start.
- **New setting: Unlock Jinpachi and Random select** (Settings -> Unlocks): Jinpachi and the random cell on the
  character select without clearing Arcade. Off by default; your save is not changed.

### Fixes
- **Set up controllers works again: the Controls window sees your pads.** Since 1.1.0 the window (Settings -> Set up
  controllers...) found no controller at all -- "not recognized", Xbox pads included. It now looks once it is on the
  screen; the Online tab's controller navigation had the same fault. Checked on a PC with an Xbox pad.
- **A place where the game deliberately stops stays stopped.** In one function the compiler turned the way into such
  an endless loop into a call through a pointer that may be empty. The game code is now compiled without that
  assumption. The speed profile of 1.1.3 still fits, so it is used as it is.

### Security
- **Friends with the right password always get into a private room.** Somebody guessing a room's password from many
  internet addresses (a home connection with IPv6 has 256 of them) could use up the room's guess budget, and friends
  with the right password were told "try again in N s". Now every network has its own few tries at a room (3, then
  one per 20 minutes), used before the room's shared budget, which guessers elsewhere cannot touch. Guessing stays as
  slow as before. The host of a password room sees how many wrong passwords came in the last 10 minutes (never who
  or from where), and **Room settings -> Turn away the guessers** refuses those networks from then on. The server
  part also protects rooms of 1.1.3 launchers; the host's count and button need 1.1.4.
- **Spectator places go to friends and room members first.** About 50 guest connections from a handful of addresses
  could take every match the server can show. Now one internet address watches at most 2 matches at once (an IPv6
  home network 4), guests hold at most half the places of a match and of the server, the last places are kept for
  friends of the players and members of the match's room or tournament, and at a full match a friend takes the place
  of the newest guest ("A friend of the players took your place").
- **Custom costumes are checked against the game's own item shop.** The opponent's costume check took any colour number
  up to 31 and a part in any place. Now both PCs read the item shop's own tables from the game's data and refuse
  anything else: that character fights in the default costume, on both PCs. Tested in rollback and lockstep with real
  customizations and a forged block from one side: both PCs showed the same costumes, 0 desyncs.

### Servers
- **Password rooms:** `T5L_ROOM_LANE_GUESSES` (default 3) and `T5L_ROOM_LANE_SECONDS` (1200) give every network (an
  IPv4 address, an IPv6 /48) its own lane at a room, spent before the room's shared budget; IPv6 guesses also count
  per /56 and /48 (4 and 8 times a player's budget). The host's view shows the wrong passwords of the last 10 minutes;
  the new message `room_bar` turns those networks away (docs/ONLINE.md "Rooms").
- **Spectator limits:** `T5L_SPEC_PER_ADDRESS` (2), `T5L_SPEC_PER_NET` (4 per IPv6 /56, twice that per /48; 0 = no
  limit), `T5L_SPEC_GUEST_SHARE` (0.5: the share of a match's places and of the streams guests may take) and
  `T5L_SPEC_RESERVED_STREAMS` (10 slots for friends and room or tournament members); `T5L_MAX_SPECTATORS` (8) and
  `T5L_MAX_STREAMS` (50) are unchanged (docs/SPECTATE.md "Limits and bounds").
- **Jinpachi and Watch:** a casual match's result may name Jinpachi (capability `boss_chars`; ranked matches and
  tournament sets still refuse him), and a room offers Watch between a match and its rematch.
- **No database change and no relay change:** 1.1.4 opens the 1.1.3 database as it is, and the relay node may stay on
  1.1.3.

## v1.1.3 (2026-10-20)

**Tournaments, private rooms, watching live matches, your custom costumes online, matches that connect through a blocking firewall, and more speed on slower PCs.** Both players need 1.1.3
(the lobby pairs equal game builds, and 1.1.3 changes the game: its netplay speaks protocol 4 for the costumes, and
ps3recomp patches 0051, 0059, 0061, 0062, 0063, 0064 and 0065, and the game is now compiled with a speed profile).
The launcher offers the update itself; after it, press **BUILD GAME** once. Tournaments, rooms, spectating and the
firewall fallback need the lobby server updated; older launchers keep working with it and see nothing new.

### Online
- **Tournaments** (accounts): the Online tab's new **Tournaments** page lists the server's tournaments. Tournament
  hosts create them: single or double elimination, sets of best of 3 or 5, a start time, a player limit of 8, 16, 32
  or 64, an optional check-in, seeding at random or by rating. **There are 20 host slots: if you want to host
  tournaments, DM wishin.** Sign up (and check in); when your set is
  ready the tab says "Your tournament set is ready": **Accept** within 5 minutes and the game starts by itself. Who
  does not accept in time is out. Sets play like casual sets with the in-game select, and leaving one loses it. The
  bracket fills in by itself; the organizer can correct a result, reset a set or disqualify a player. Tournament
  sets do not change your rating unless the server's owner turns that on.
- **Private and community rooms.** **Create room** asks how many players (2 to 8) and who can join: anybody, a
  **password** or an **invite code**; a room can also be hidden from the list. **Join room** asks for the password,
  or, with no room selected, takes an invite code. **Copy invite code** shows the code in a field to copy (the
  launcher never touches your clipboard itself). In a room for 3 or more you take turns, by **Winner stays** or
  **Everyone in turn**; **Sit out** skips your turns. The host's **Room settings...** changes the password or code,
  hides the room or removes a player. A friend you invite needs no password. Private and community rooms are
  casual; only their players can watch their matches.
- **Your custom costumes online.** What you bought and put on in ITEM SHOP & EQUIP (head, face, body, colours) in
  your own save now shows in online matches, for both players. Both PCs check it the same way: a damaged save shows
  the default costume, never something only one PC has. Replays and spectators show the costumes too.
- **Watch live matches.** **Watch** a friend's match (Friends page), any room's match (Rooms) or a tournament set
  (click it in the bracket). Your game shows it a few seconds behind, exactly as it is played and checked frame by
  frame; you always see the session from its start, since a rematch depends on the matches before it. The
  Spectating card says how far behind you are; **Stop watching** closes the game. **Settings -> Spectators**:
  friends and room visitors may watch your matches (on), ranked matches too (off); a match can be watched only when
  both players allow it, and the players see how many watch. Their games never wait for spectators.
- **Matches connect when a firewall blocks the game.** Clicked Cancel when Windows asked whether `t5dr.exe` may use
  the network? Matches still connect, some through the relay instead of directly. If a firewall drops everything
  (some antivirus firewalls do), the launcher moves the match onto the relay after 15 seconds of silence and both
  games start it again, about 20 seconds later, instead of giving up after a minute ("Your opponent's game could not
  be reached"). This also works in a tournament set, with custom costumes and with spectators watching. When
  Windows Firewall blocks the game or the launcher, the Online tab says so in one line with a **How to fix** link
  (the launcher only reads the firewall's rules, it never changes them).

### Speed and picture
- **Fights on 4-core laptops and on the pool stage run much faster.** The game's sound and the fighters' skinning
  (the PS3's SPU work) take about half the processor time they took, with exactly the same results: on a busy 4-core
  test PC fights went from about 39 to 56 fps, and on the pool stage with its crowd from 32 to 41. The game's main
  thread no longer waits for the skinning to finish.
- **The game's threads are placed for your processor.** On 4 cores without Hyper-Threading (laptops like the
  i5-7300HQ) fights run about 9 % faster, on the pool stage 22 %. On Intel processors with performance and
  efficiency cores (12th gen and newer, Core Ultra) the game stays on the performance cores; on Ryzen processors
  with two core groups (5900X, 7950X, ...) it stays in one group, the one with the bigger cache on an X3D. Online,
  the opponent's inputs are handled at once even when the game keeps every processor busy.
- **BUILD GAME compiles the game with a speed profile** (profile-guided optimisation): about 3-6 % less processor
  time per frame, also on the pool stage; the build is ~15 % faster and the game file 17 % smaller. Builds with and
  without the profile play each other in sync. The profile holds only function names and counts, no game data.
- **A PC a little too slow for 60 fps now runs fights at 45-55 instead of 30-45.** A frame that took a bit longer
  than one screen refresh waited for the next one; now it is shown as soon as it is ready. Test games went from 40
  to about 50 fps and from 30 to about 44, online (rollback) from 32 to 46. PCs that make 60 see no change, and the
  game never runs faster than 60. Why some PCs are slow, and what helps: docs/WEAK_PC.md.
- **Less processor time per fight frame.** The game's own work is about a quarter smaller (its locks no longer call
  Windows when nobody else wants them: 6.3 -> 4.6 ms a frame on 4 cores / 8 threads, online 9-11 -> 6-7 ms), and
  turning the PS3's drawing commands into D3D12 takes about a quarter less too (3.2 -> 2.5 ms). Same game and the
  same picture: PCs with and without it play each other in sync.
- **Less GPU work at 1080p, 1440p and 4K**, with exactly the same picture: on integrated graphics 17-40 % less GPU
  time around the 3D scene at 1440p and 4K.
- **Internal resolution "Auto (matches the screen)"**: the step that fits your screen, at most 1080p on integrated
  graphics (Native stays the default). At 4K a processor with built-in graphics slows down as a whole (one memory,
  one power budget): a test fight on integrated graphics ran 33-35 fps at 4K and 60 with Auto. On integrated
  graphics a step larger than the screen gets a hint, and after a fight the graphics held back the Play tab says so.
  Power saving **Auto** now always reaches the game (a `PS3_LAPTOP` left in Windows' environment no longer
  overrules it).
- **Report a problem says more about slow fights:** which frames came late and why (the game, its waits, the
  graphics, other programs), how fast the processor really ran, and Windows' Game Mode and GPU scheduling settings.

### Building the game
- **A failed "Compile" step gets a second try.** A file that fails is compiled once more at the end, on its own,
  and the build goes on if that works; fewer compilers run at once when little memory is free. A failure now shows
  the compiler's error lines in the log, and **Report a problem** adds its full output.
- **No false warning for the second PSN package name.** The same game also comes from PSN as
  `UP0700-NPUB30009_00-0000000000010000` (same size, same program); the Build tab showed it with a yellow "not the
  supported package" warning, although the build always worked with it. It is now a green check.

### Security (review 3)
- **The relay fallback cannot restart a match any more.** Asking for the relay ("my game hears nothing") starts
  the match's session again; within 90 seconds of its start a player losing the first round could ask for it and
  both games began the match anew. Once either game has played the fight for a while (ten seconds: frames that
  only run with the opponent's input), the lobby refuses.
- **Blocks hold in community rooms.** A friend's invite into a room for 3-8 players brought in a player whom
  another member had blocked (or who had blocked them), and the room's line could pair the two. The invite and its
  accept check every member, and the line never pairs two who blocked one another.
- **No game code in problem reports.** The compiler quoted the lifted source line under each of its messages, and
  a failed build's log and the report's copy of the compiler's output kept them. The game's code is now compiled
  with `-fno-caret-diagnostics` (the objects are byte for byte the same), and the report keeps only the compiler's
  message lines (`file(line,col): error: ...`) of the compile logs and of build.log -- also from builds made before.
- **A spectator's launcher takes only what it asked for**: a lobby server sending "watching" by itself no longer
  makes it unpack up to 64 MB into a new file, and a stream of state hashes far out of order (which kept the
  spectator's game busy for hours) ends the watch as damaged.

### Servers
- **Tournaments:** settings `T5L_TOUR_*` (who may organize, the no-show time, limits, rated or not) and read-only
  JSON of the brackets on the status port (`/tournaments`, `/tournaments/<id>`) for stream overlays
  (docs/TOURNAMENTS.md). Their tables are created at the first start. An organizer who plays does not decide their
  own sets (a `T5L_TOUR_ADMINS` account does); a player whose game crashes twice in one set loses the set;
  `admin drain` also holds the tournaments (no new set starts, no-show times stand still).
- **Tournament hosts from the console:** `t5lobby-admin tour-host add NAME [--admin]`, `tour-host remove NAME` and
  `tour-hosts` decide who may create tournaments (`T5L_TOUR_MAX_HOSTS` slots, default 20) and who runs every
  tournament, on top of `T5L_TOUR_ORGANIZERS` / `T5L_TOUR_ADMINS` and without a restart; an online player's launcher
  shows **Create** within seconds. `T5L_TOUR_HOST_HINT` is the line players who may not create see instead
  (docs/TOURNAMENTS.md "Who may create tournaments"). Lobby 1.1.2 still starts on the database.
- **Rooms and spectating:** `T5L_ROOM_MAX_SIZE` (8; 2 turns community rooms off), `T5L_ROOM_NEXT_SECONDS` and the
  password guess limits; a room password is kept only as a salted hash, in memory, and never logged.
  `T5L_MAX_SPECTATORS` (8 per match) and the `T5L_SPECTATE_*` stream limits (docs/SPECTATE.md).
- **Firewall fallback:** `T5L_GAME_FALLBACK` (90 s after a match's start in which a game that heard nothing is moved
  onto the relay); the relay gets 10 seconds to come up instead of 6 (`T5L_RELAY_TIMEOUT`).

## v1.1.2 (2026-10-20)

**Friends and invites, replays of every online match, opponents nearby first, a training overlay, five more languages, all stages and items unlocked offline, less CPU on laptops.** Both players need 1.1.2
(the lobby pairs equal game builds, and 1.1.2 changes the game: ps3recomp patches 0043, 0044, 0045, 0047, 0048,
0052 and 0053). The launcher offers the update itself; after it, press **BUILD GAME** once.

### Online
- **Match scores are the real round counts.** The game reported the winner right, but the
  score was made up: a 3-2 or 3-1 showed as 3-0, and now and then a 3-0 showed as 0-1. A
  drawn match (time-out with equal health, or a double KO, in the deciding round) was counted
  as Player 1's win. The game now reads the rounds each fighter won and reports draws as
  draws. This matters beyond the result card: when the opponent's connection broke after the
  last round, only a full score lets the lobby keep the win (a wrong score voided the match).
  docs/NETPLAY.md "Match result".
- **Invite buttons show the wait after a no.** When a friend declines your invite (or you take
  it back), the lobby holds the next invite to that friend back for 30 seconds. The invite
  buttons are now off for that friend during the wait, and the one you would use counts the
  seconds down ("Invite in 27 s"), for match and room invites alike. The seconds come from the
  server, which still has the last word.
- **Friends and invites** (accounts): add friends by account name on the Online tab's new **Friends** page. The
  list shows who is online, searching, in a match or offline, as it changes. **Invite** a friend to a casual match
  or into your room: one click on **Accept** (or A / Cross on a pad) starts it, no ready check (a ranked room keeps
  its ready check, which says it is ranked). Blocking a player ends the friendship. Limits against spam: 20 friend
  requests a day (60 per internet address), 100 friends, one invite at a time; after a no, the same player can
  invite or challenge you again only after 30 seconds, and a friend request taken back and sent again does not pop
  up again.
- **No accepting a question by accident:** a challenge or invite only takes a controller press made after it came
  up (the A for the search button could accept one that popped up in that same moment).
- **Opponents nearby first.** Quick and ranked search try opponents with a low ping first and widen the search
  while you wait (any ping after 30 s in quick, 60 s in ranked). The ping shown for a found match now counts the
  nearest relay server: two players in California see about 50 ms instead of about 300 ms through Germany.
- **Replays.** Every online match is saved (a few KB, in `native\replays`). The new **Replays** tab lists them;
  **Watch** plays a match again in the game exactly as it happened and checks it against the live match. START
  pauses, SELECT ends it. Recording and the players' names can be switched off there. A replay needs the game
  version that recorded it; a damaged or odd replay file is refused with a reason and leaves the rest of the list
  alone. **Report a problem** adds your newest replay, without names.
- **No pausing online.** START in an online fight opened the pause menu in both games, so one player could freeze
  the other in the middle of a combo. Now nobody can pause an online fight; START still skips the replay after a
  round, and offline it pauses as before. To leave a match, close the game (counts as a loss, as before).
- **No more frozen character select before the next match.** On a busy PC the select screen for a rematch or a
  new opponent could stay frozen while loading until the game was closed. Fixed; and should a select screen ever
  stop loading anyway, the game closes itself after 10 seconds and the launcher starts a fresh one for the match.
- **No more broken game after cancelled matches.** When four to eleven matches in a row ended at the character
  select without a fight (the opponent left during the pick, or the lobby cancelled), the open game broke. Now 60
  in a row are fine.
- **No more voided matches at the start of a fight on stage 27** (the crowd of fighters behind the ring): in about
  one match in 30 the desync check saw a value that only belongs to the picture (the box the shadows are drawn in)
  differ for a few frames, and the match was voided although the fight was the same on both PCs. That value is no
  longer compared; everything the fight depends on still is.
- **Different saves no longer desync.** Another round time or unlocks in one player's save could make a match go
  apart and be voided. Online games now use a fresh save of their own (`gamedata-online`), the same on both PCs.
  Your own save is never touched online; the game's own OPTIONS (button layout, round time) apply offline only, so
  set your buttons in the launcher.
- **You stay logged in when the lobby server restarts.** A saved login was forgotten whenever the server could not
  be reached (an update, an outage). Now the launcher keeps it and logs you in again by itself once the server is
  back (not during a fight, and not after you logged out).
- **A slow PC no longer desyncs the whole match.** Online, each frame waits until the game's
  loading threads are done, so a load finishes in the same frame on both PCs. That wait gave up
  after 2 seconds: on a PC with a slow disk or a very busy CPU the game then went on with its
  loads still running, the fight's intro ended a frame earlier or later than on the other PC,
  and every frame of the fight was apart (the match was voided). Now the frame waits as long as
  the loading takes, and the other game waits for it (it knows the opponent is loading, so it
  does not give up on it). A load that really hangs ends the match after 2 minutes with
  "Loading the fight took too long" instead of a desync. Three more places that gave up after a
  fixed time and could part the two games now wait or end the match cleanly: with rollback a game
  no longer runs ahead on guessed input beyond its limit while the opponent is slow, the step before the
  character select waits for the title's autosave however long it takes, and a pick that never
  comes from the opponent ends the match instead of a guessed fighter (docs/NETPLAY.md "Slow
  loading").

### Controllers
- **A pad that works offline now works online too.** Online, the game takes your input from the
  controller you press, whatever player port it has. Before, online play read player port 1 only, so
  a DualSense behind another controller -- a virtual Xbox pad from DS4Windows or DSX, a handheld's
  built-in pad, a second pad -- got port 2 and did nothing online, while it still played offline
  (player report: "my DualSense works only in offline mode"). A controller you don't press never
  takes over. If you set player 1's controller in `controls.ini` (`[port1] device = ...`), that one
  stays the only one. Both netcodes, in sync (docs/NETPLAY.md "Which controller plays online").
- **The launcher sees DualShock 4, DualSense and DualSense Edge** -- also over Bluetooth after Steam
  or DS4Windows used them, when it saw nothing from them before. The Online tab's A / B buttons work
  with them, and **Settings -> Set up controllers...** lists them, so you can set their buttons and
  which player they are. The launcher reads them like the game does, only while its window is in
  front, never sends anything to the pad and never keeps it from the game.
- **The game window comes forward when a match starts** after you clicked Accept or Rematch in the
  launcher, so the keyboard works without clicking into the game first (pads always worked).
- **Every button gets its own key or button, also on the keyboard** (Settings -> Set up controllers...):
  L1, R1, L2, R2, L3, R3, Start and Select, the four attack buttons and every Tekken combo (1+2, 3+4,
  1+3, 2+4, 1+2+3+4 ...), on a pad, a stick or the keyboard. The keyboard is now in that window like a
  controller (click its row): press the key for a button, start from a keyboard layout (arrows + A S Z
  X, WASD + U I J K, or the number pad), choose which player it is. A key or button that did something
  else is taken from there and the window says so; the game's own keys (Esc, F11, F2) are refused.
  Online the bound buttons arrive as what you set (owner: "R2 and L2 should have their own binds
  too").
- The Controls window no longer keeps the launcher busy while it is open (it kept re-selecting its
  controller row).

### Launcher
- **Five more languages:** Español, 한국어 (Korean), 日本語 (Japanese), Português (Brasil) and Français, besides
  English and Deutsch. **Settings -> Language**; Auto follows Windows. The new translations were made with machine
  help: corrections are welcome.
- **Unlocks** (**Settings -> Unlocks**, offline only, both off by default): **Unlock all stages** gives you the
  Tekken 5 stages without the roughly 50 fights they normally take; your save is not changed.
  **Unlock all customization items** makes everything in ITEM SHOP & EQUIP cost 0 Fight Money; what you take
  stays in your save, which the launcher backs up once first (`save-backups`).
- **The Settings tab scrolls** (mouse wheel, scrollbar), so every setting is reachable at 133 % display scaling
  and more.

### Game
- **Training overlay** (**Settings -> Training overlay**, on by default in Practice): your inputs with how long each
  was held, and the frame data of the last move: startup (`i10`) and who can act first on block, hit or counter hit
  (`+3`, `-12`). It can also show in the other offline modes, and online (your own inputs only). **F2** switches it
  in the game.
- **Stage blur and glow look right at every internal resolution.** At 1080p, 1440p and 4K the soft focus of the
  misty swamp and three other stages showed two or three sharp copies of every edge, and the sun's glow on the
  scrapyard was blotchy. New: **Settings -> Stage blur / glow** Off shows those stages sharp; online each player
  chooses for themselves.
- **Less CPU, and power saving for laptops and handhelds.** The game no longer busy-waits around its frames: on 8
  cores / 16 threads a fight needs about 30 % less CPU for the same 60 fps. **Settings -> Power saving** (Auto: on
  with a battery, a power-saving plan, a mobile processor or integrated graphics) also uses fewer helper threads,
  so the processor stays cooler and keeps its clock; the window title then says "power saving". Online, the other
  player does not need the same setting. Not tried on a real laptop or handheld yet.
- On a display whose timing is off, the game keeps its own clock, and it never runs faster than 60 fps.
- **The log and Report a problem say why frames are slow:** processor, graphics or showing the picture, with the
  power plan, clock limit and temperatures.
- **The build no longer stops at "Translate code".** When a helper process stopped (an antivirus or low memory can
  do that), the build waited forever at about 68 %. Now it translates that part itself and finishes with the same
  result; if the step stays silent for 3 minutes, the Build tab says what to do.
- **The intro movie no longer freezes on a white screen.** On a busy PC the video decoder sometimes never
  answered, and the intro stayed white with START doing nothing. The decoder now starts while the game boots; if
  it still does not answer within 5 seconds, the movie goes on in black with its sound (START skips it).

### Security
- **A lobby server has less say over your launcher:** a match name could make it write or delete files outside its
  folder, and a relay list could make it send pings anywhere and as often as the server liked. Match names and
  relay addresses are checked now.
- **Matches are harder to disturb:** a stranger who found your game's port can no longer end a match before it
  starts, and recorded match traffic can no longer send your game's packets elsewhere.
- When an account was last online is shown only to its friends; problem reports also remove lobby recovery codes.
- Prepared, not active yet: the launcher can check a signature on each update (`SHA256SUMS.sig`, made with the
  project's release key) and refuse a release somebody else put on GitHub, once that key is set up. 1.1.2 has no
  key yet, so updates are checked as before, against the release's SHA-256 checksums.

### Servers
- Friends, invites and the ping estimate need the updated lobby server; 1.1.0 and 1.1.1 launchers keep working
  with it and see nothing new. Its database gets numbered schema upgrades (the first adds the friends tables);
  going back to 1.1.1 or 1.1.0 still works (docs/HOSTING.md "Updates and restarts").
- **Tekken 5 stages online** (`T5L_OLD_STAGES`, off by default): matches between two 1.1.2 launchers may also be
  drawn on the 15 Tekken 5 stages (each played in sync in both netcode modes).
- Hardening: relay tokens are sealed on the way to regional relays, relay nodes refuse requests recorded before
  their restart, a flood of pings no longer blocks match setup, password changes are rate-limited, and the database
  is readable only by the server's user (docs/HOSTING.md).
- **Update notice:** `t5lobby-admin release 1.1.2` (only once the release is published) tells every launcher on an
  older release, in its status bar, that the new version is out.
- `t5lobby-admin drain --wait` also waits for ranked sets between two games: a restart no longer voids a set and
  the game already won. Friends entries left behind by accounts an older server deleted are dropped at start.
- A ranked queue with `T5L_PING_START=0` no longer stalls, and a relay node whose clock runs ahead of the lobby
  server's stays up after a restart.

## v1.1.1 (2026-10-19)

**Better connections, smoother rollback, PlayStation pads without Steam.** Both players need 1.1.1
(the lobby pairs equal game builds, and 1.1.1 changes the game: patches 0039 and 0042). The launcher
offers the update itself; after it, press **BUILD GAME** once.

### Online
- **Direct connections are much more reliable.** Before, whether two homes connected directly was
  partly luck (who started sending first); then the match fell back to the relay in Germany. Both
  sides now start at the same moment, try every address at once for longer, predict the ports of
  routers that change them, and open the game's port on the router (UPnP / NAT-PMP / PCP). In a
  network simulator, direct connections went from 926 to 1,130 of 1,400 router pairs, and a match
  that had to start on a relay switches to direct as soon as that works.
- **A relay server in the USA** (Oregon): players in America no longer detour through Germany when
  their routers can't connect directly (see Servers).
- **Smoother rollback at high ping:** a rollback costs 15% less; at 150 ms ping the slowest frames
  went from 23.1 to 21.4 ms and visible stutters per match from 56 to 37 (at 250 ms: 389 to 221).
- **No more desyncs on stage 27.** The fighters in the crowd at the back of the stage start their
  fights on timers that the stage set up from a timing-dependent random source, and their moves
  draw from the same random numbers as the two players. When the two PCs' crowds started a fight
  at different moments, the players' moves went apart too, minutes into a match, in lockstep and
  rollback alike (3 of 7 real games on stage 27 were voided). The stage now gets the same random
  numbers on both PCs, and the ambient sound no longer steps a random number the fight uses
  (docs/NETPLAY.md "Desync hunt 2").

### Controllers
- **DualShock 4 and DualSense work without Steam**, over USB and Bluetooth (DualSense Edge
  too). Over Bluetooth these pads switch to a fuller report once Steam ("PlayStation
  Controller Support"), DS4Windows or another game has used them, and keep it until they are
  turned off; Windows' DirectInput, which the game used, gets no input from that report, so
  the pad "only worked through Steam". The game now reads these pads itself in every report
  mode, with the same buttons and layouts as before, short taps included. It sends nothing to
  the pad, so other programs see it as before. Started through Steam with Steam Input on, the
  game uses Steam's virtual pad and leaves the real one alone (one pad, one player).
  `hid = 0` in `controls.ini` goes back to DirectInput. Not tried with a real pad yet: tested
  with reports of every mode built from the published formats (ps3recomp patch 0042).

### Launcher
- **VSync on/off** (Settings -> VSync): Off shows each picture at once (lowest latency, the
  picture may tear). The game still runs at 60 fps, like on the PS3; there is no frame rate
  setting. Online, both players can choose differently.

### Servers
- **Regional relays.** When two routers cannot connect directly, the match goes through a
  relay, and with one lobby server in Germany that meant Germany even for two players in
  California (300-400 ms ping). The lobby can now use small relay-only servers in other regions:
  each launcher measures its ping to every one of them, and a match that needs a relay goes
  through the one with the smallest sum of both players' pings (the lobby server's own relay
  included). Lobby, accounts and ranks stay on the one server. Both players need 1.1.1 (a
  future launcher-only update that pairs with older ones falls back to the lobby server's relay). A relayed match still
  switches to the direct connection when one opens up. For hosts: `install.sh --relay-only` now
  sets up such a relay server (docs/HOSTING.md "Adding a relay server"); the old option of that
  name, relaying every match, is `--force-relay`.

## v1.1.0 (2026-10-19)

**Online that holds up, a new launcher, ranked sets.** Both players need 1.1.0 (the lobby
pairs equal versions). After the update press **BUILD GAME** once. From this version on the
launcher updates itself: it offers every new release, one click.

### Online fixes
- **Matches no longer go out of sync after switching opponents.** The game has a second
  random generator (the camera uses it, and the camera decides which fighter stands on the
  left, so which way a sidestep goes). Netplay never reset it, so a game that had played
  someone else, or had just shown other effects, drifted apart from a freshly started one.
  It is now set the same on both PCs at every match start. Checked with 24 opponent
  switches, 240 Hz against 60 Hz, 4 against 16 cores, FMA against non-FMA CPUs, stalls and
  slow disks: all in sync. This also fixes Mokujin's pick and Devil Jin's third costume.
- **Rollback no longer crashes or hangs.** About one match in eight ended with the game
  closing (the game's file thread) when both players mashed; a rare freeze waited for a
  draw thread forever; a KO taken back by a rollback could leave no result at high ping.
  32 of 32 heavy-stutter matches and 12 of 12 KO matches at 250 ms ping ran clean.
- **Rematch works**, also after a new session and when a player changes character
  (moving from Bruce or Kuma to the top row used to loop). Closing the game window counts
  as leaving (a loss), not as an out-of-sync match.
- **No more frozen picture.** The graphics command ring overflowed on the first fight load
  on some PCs (6 and 8 cores) and froze the picture in the menus; fixed.

### In-game character select
- Online, you now pick your fighter and costume on the game's own select screen, like on the
  PS3: the confirm button picks the costume, Select picks at random, and after 30 seconds the
  character set in the launcher is taken. A rematch goes back to the select screen, so you can
  change fighter. In a ranked set you pick in game 1; games 2 and 3 keep both fighters and
  costumes.

### Offline fixes
- Sound needs 43% less processor time (crackles on weaker PCs), long sessions no longer use
  up the game's thread slots, and every background thread has its own memory again.

### New launcher
- Dark theme; **Play offline** and **Play online** tabs; the Online tab as clear cards
  (login, lobby, searching, match found with ping, in match, result).
- **German and English** (Settings: Auto / Deutsch / English).
- **Internal resolution** in Settings: Lowest, Lower, Native (720p), 1080p, 1440p, 4K. Both
  players can use different settings online.
- **Updates itself** from the published releases (checks the download, keeps your game
  and settings, goes back to the old version if anything fails).
- Launcher exe built with Microsoft's compiler (fewer virus-scanner false alarms).


### Ranked sets: best of 3, rated once
- A ranked match is now a set: the first player to win 2 games wins it (each game is still first to 3
  rounds). The rank moves once, at the end of the set. Between two games the next one starts by itself
  after a short countdown, with the same characters; the Online tab shows "Set 1-0 -- game 2 of 3", and
  the names in the fight show the games won ("Alice [1]").
- Leaving or quitting in the middle of a set loses it. A game that went out of sync is played again (at
  most twice per set). The daily limit of ranked results between the same two players counts sets.
- Needs the new launcher on both sides; against an older one every ranked game counts on its own, as
  before. docs/RANKED.md "Ranked sets".

### Controls screen
- New in the launcher: **Settings -> Set up controllers...**. Pads, arcade sticks and
  hitboxes get their buttons there instead of by editing `controls.ini`. It lists
  the controllers per player with a live "press a button" test, asks "Press the
  button for 1 (Left Punch)..." one button at a time (1 2 3 4, the macros 1+2, 3+4,
  1+2+3+4 and the others, Start, Select, directions) with Skip and Clear, and starts
  from a layout if you like: Xbox, PlayStation, Switch, arcade stick with 8 buttons
  (Vewlix), 6 buttons (Noir / Sega Astro), hitbox. It also sets which player a
  controller is, the left stick mode and the SOCD mode (left+right at once).
- Save writes the `controls.ini` the game reads, in the same format; your comments and
  other keys stay (the old file is kept once as `controls.ini.bak`). **Reset to
  defaults** takes a controller back. The controller itself works the screen once it
  is chosen (Up / Down, Cross, Triangle, Start, Circle).
- Checked against the game's own `controls.ini` parser (a test compiles the runtime's
  file reader and compares hundreds of generated files) and with simulated controllers;
  not yet tried with a real arcade stick by a person.

### Lobby server hardening (server only; 1.0.0 launchers work unchanged)
- Ranked results: a desync reported by one side only is no longer an instant void (the other
  game's clean report wins it, the claimant gets a strike); nobody is blamed for not reporting
  a match that may still be running (`T5L_MAX_MATCH_SECONDS`); a winner who reported and then
  logged out no longer loses; "disconnect" against a finished game counts the finished result;
  repeat disputers lose disputes (`T5L_DISPUTE_LIMIT`); two accounts on one address never play
  ranked against each other (`T5L_RANKED_SAME_IP`); a player behind in a ranked set who makes the next
  game's connection setup fail (blocked UDP, mute on the relay) loses the set (the server's evidence names
  the side; void only when it cannot tell).
- Abuse limits: TLS handshake only after the address checks (10 s), a cap on connections that
  have not logged in, rate limits for expensive and lobby-changing requests and for lobby-wide
  chat, at most 2 password hashes at once, parallel password guesses counted, look-alike and
  disguised reserved names refused, client text cleaned, IPv6 counted per /64, clients that
  stop reading dropped at once, the relay carries only game packets (per address and time
  limits).
- Durability: one database transaction per server step (a crash never leaves half a ranked
  result), matches running at a restart are voided cleanly, `admin drain` for restarts without
  voiding matches, crash-safe certificate and `host.json` writes, interrupted backups cleaned.
- Tools: `lobby/tools/soak_test.py` (simulated players and abusers, CPU, memory, threads,
  latency over time).

### Report a problem
- New launcher button **Report a problem...** (Play tab, Build tab, and the Online
  tab after a match). It makes one zip on the Desktop and opens its folder: the
  newest game logs, `build.log` when the build failed, the launcher's own log
  (`launcher.log`, new), the files of the last online match, `controls.ini`, desync
  dumps and `system.txt` (Windows, processor, graphics card and driver, memory,
  screens with refresh rate and scaling, release version and build id, the
  settings in use). A box "What happened?" is saved as `report.txt`.
- Private data is removed first: the Windows user name in paths (`<user>`), internet
  IP addresses (`<ip>`, local network addresses stay), passwords, tokens and match
  keys. The zip holds at most 20 MB; a huge log keeps its start and its end.

## v1.0.0 (2026-10-18)

**Tekken 5: Dark Resurrection Online 1.0.** Tekken 5: Dark Resurrection runs
natively on Windows -- recompiled, not emulated -- built on your PC from your own
copy (`.pkg` + `.rap`), with online play like Tekken 6 Native Online. First
online matches between two real PCs over the internet were played on 2026-10-18:
direct connection, 26 ms ping, 60 fps, rollback not noticeable.

Same game as 0.1.9-preview. Both players need 1.0.0 (the lobby pairs equal
versions). After the update press **BUILD GAME** once.

### Play
- All offline modes at 60 fps, music, sound effects and movies, saves.
- Keyboard, Xbox pads, PlayStation pads, arcade sticks and hitboxes; short taps
  are never lost (tried with an Xbox pad and an arcade stick).
- Runs on weaker PCs (60 fps fights on 4 threads), 3D resolution setting,
  any refresh rate, Windows 10/11 incl. N editions, any folder name.

### Online
- Launcher **Online** tab: account (username + password) or guest, quick and
  ranked matches, lobby rooms, the public server preselected.
- **Rollback netcode**, input delay by ping (launcher Settings: Auto/0/1/2;
  ranked fixed), 60 fps at 150 ms ping, one frame less input lag than before.
- The game starts **directly in the fight** and stays open for the next match
  (about 4 seconds to the next fight).
- Ranked: Glicko-2 rating with Tekken 5's rank names; names and ranks in the
  fight; block players, strict matchmaking, post-game lag check.
- Direct connection between the PCs, relay through the lobby server when routers
  don't allow it. Any two x64 PCs compute the same game (Intel/AMD, with or
  without AVX2).

### Fewer virus-scanner false alarms
- The zip carries **no script files** any more (0.1.8/0.1.9 were flagged as
  "Generic.BAT.Downloader" by 8 of 62 scanners because of helper scripts that
  never ran). The release build now refuses any script file.
- `T5DR Online.exe` is now an ordinary Windows application with an icon,
  version information and a manifest (the old 3.5 KB starter was flagged by 3 of
  71 machine-learning scanners). It is not code-signed, so Windows SmartScreen
  may still ask once: "More info" -> "Run anyway".

### Known issues (fixes planned for 1.0.1)
- **Closing the game with Alt+F4 during a match** voids the match instead of
  counting it as a loss, and the next one or two matches against the same
  opponent can be voided as "desync". Please end matches normally.
- With a very bad connection a rare crash can still happen after many matches;
  the launcher then starts the game again.
- The game's own **Online** menu entry and the Gallery need Sony's/Namco's old
  servers and show an error; use the launcher's Online tab.

## v0.1.9-preview (2026-10-18)

Same game as 0.1.8, with one file fewer in the zip.

- **Virus-scanner false alarm fixed.** 8 of 65 scanners on VirusTotal flagged
  0.1.8's zip as "Generic.BAT.Downloader". The cause was a one-line helper script
  for macOS developers that ships with every Python (`fetch_macholib.bat`, it
  calls `svn export` with a web address). Nothing ever ran it. It is no longer in
  the zip, and the release build now refuses any batch file in its Python.
- 0.1.8 and 0.1.9 can play each other only if both have the same version: please
  both update.

## v0.1.8-preview (2026-10-17)

Less input lag, steadier online. Both players need 0.1.8. After the update press
**BUILD GAME** once.

- **One frame less input lag** offline and online: the game reads the pad later
  and shows the frame as soon as it is ready.
- **Online input delay follows the ping**, like Tekken 6 Native Online: as low as
  possible for your connection. New launcher setting (Settings): Auto, 0, 1 or
  2 frames; both players' choice must allow it. Ranked uses a fixed delay.
- **Rollback holds 60 fps** at 150 ms ping (median; was about 50).
- **No more hang at the end of a match** with a bad connection: tested with a
  stuttering opponent, 13 matches without a hang (it hung at 3 of 4 before).
- The lobby server is updated for the fixed ranked input delay.

## v0.1.7-preview (2026-10-17)

More robust online play. Both players need 0.1.7. After the update press
**BUILD GAME** once.

- **After an aborted match** (opponent gone, connection lost) the open game is
  clean again and the next match starts normally. Tested: 10 of 10 cycles of
  "match -> abort -> next match" in one game, with rollback and with delay netcode.
- A button pressed in the very first frames of a fight no longer makes the game
  hang while loading (rollback).
- Some pairings (e.g. Asuka vs Law) no longer go out of sync against a freshly
  started game.
- If the game still gets stuck, it closes itself after 60 seconds and the
  launcher starts a new one.

Known: with a very bad connection (many corrections right at the final KO) the
game can still get stuck at the end of a match; it then recovers as above. A
fix is in progress.

## v0.1.6-preview (2026-10-17)

**Important online fix:** choosing Devil Jin online gave you Feng and the other
way round, and Kuma came out as Panda. Every character is now the one you pick
(checked for all 35 on the select screen). Both players need 0.1.6. After the
update press **BUILD GAME** once (about 2 minutes).

- **Delete Save Data** no longer deletes every save at once: a list shows your
  saves, you pick one and confirm.
- 18 system functions the game asks for now answer properly (e.g. Options ->
  Online Manual says "not available" instead of failing).
- The sound core's 13 effect functions (reverb, pitch, mix, ...) run as compiled
  code instead of an interpreter: less CPU work in fights.
- Checked: all 35 characters and 34 stages render; the background figures and
  the game's own Online menu (clean "network error", no crash) are fine.

## v0.1.5-preview (2026-10-17)

Faster on weaker PCs, and online stays in sync between any two PCs. Both players
need 0.1.5. After the update press **BUILD GAME** once (about 2 minutes).

### Performance
- **60 fps in fights on 4-thread PCs** (was about 32). Thread counts follow the
  CPUs the game may use; the main thread no longer spins while waiting.
- Rollback at 150 ms ping: about 50 fps on 4-8 threads (was about 30).
- **New: 3D resolution** (launcher -> Settings): Original, Lower or Lowest, for
  weak graphics cards. Players with different settings stay in sync.

### Online
- **Any two x64 PCs compute the same game**: Intel or AMD, with or without
  AVX2/FMA. The game code no longer uses math that differs between CPUs.
  Tested: 160,000 frames compared between different builds, 0 differences.
- **Fewer void ranked matches:** camera and cloth-motion values that could
  differ for a few frames at a KO (e.g. Bryan vs Steve) no longer count as a
  desync.

## v0.1.4-preview (2026-10-17)

Online feels like Tekken 6 Native Online now, and the game runs on more PCs.
Both players need 0.1.4. After the update press **BUILD GAME** once (the game
code changed; it takes about 2 minutes).

### Online
- **The game stays open for a new opponent**, not only for a rematch: 5-7
  seconds from Accept to the fight (was about 20).
- **Your lobby names and ranks show in the fight** instead of "Unknown".
- **Mashing buttons at the final KO** no longer starts a stray VS battle that
  blocked the next match.
- **Fewer void ranked matches:** camera values that differed for a moment
  between the two PCs no longer count as a desync.

### Runs on more PCs
- Folder and Windows user names with any characters (e.g. `Ł`, `東京`) work; the
  game did not start there before.
- Windows N editions work (movies need the Media Feature Pack; without it they
  stay black and the game runs on).
- TVs and monitors below 60 Hz (50 Hz, 30 Hz) no longer slow the game down;
  120/144/165 Hz monitors keep the exact game speed.
- Laptops with two graphics chips use the fast one.
- A graphics driver crash shows a message instead of a frozen window.
- The window has the right size with Windows scaling (125-200 %).
- The launcher finds OneDrive folders and warns if the game folder is inside one.

## v0.1.3-preview (2026-10-17)

**Rollback netcode is the online default, like Tekken 6 Native Online.** Both
players need 0.1.3 (the lobby pairs only equal versions).

- **Rollback:** your own inputs act after 2 frames, whatever the ping. When the
  opponent's input arrives late, the game corrects itself in the background.
  Tested at 0, 50 and 150 ms ping with 3 % packet loss and jitter: two matches
  plus a rematch in one game, in sync, no crash, no hang.
- **Sound with rollback:** a sound is never played twice and never cut; music
  runs on without gaps.
- **Fallback:** if a match stutters because a PC is too slow, one player can
  switch to the older delay netcode: launcher -> Settings -> "Advanced: extra settings",
  add the line `T5_RB_MODE=off`. The match then runs with delay netcode on both PCs.
- Players who don't offer rollback (older builds of the same version) get delay
  netcode automatically.

## v0.1.2-preview (2026-10-17)

**Use this version for online play.** 0.1.0 and 0.1.1 could not play online:
their zip lacked part of the online code, and match results were not counted.

- **Online works from the zip.** The prebuilt game program now contains netplay
  and the direct start into the fight. A new check in the release test fails if
  they are ever missing again.
- **Match results count.** The winner is read correctly, so quick and ranked
  matches are confirmed instead of void (14 of 14 test matches, both winners).
- **Windows Firewall:** `TROUBLESHOOTING.md` has a new "Online play" section:
  what to click, where the prompt hides, what the status messages mean.
- **Tried on real hardware** (2026-10-17): an Xbox pad and an arcade stick, every
  input came through, the game ran smoothly.
- Launcher: use it with a pad or stick (A / Cross accepts and searches, B / Circle
  declines and cancels), only while the launcher is in front.
- Sound comes back when a headset or speaker is plugged in later, unplugged or
  switched; the game's timing never changes.
- Host for friends no longer crashes on a German Windows (router lookup).

## v0.1.1-preview (2026-10-17)

The first release on this page. Same as 0.1.0-preview (built and tested the
same day), plus:

- **Music is read straight from the game's archive.** The music stream no longer
  depends on how the game feeds it. This was needed for rollback netcode and also
  makes the music more robust offline.
- **License**: the project's own code is MIT-licensed; the text is in the zip
  (`LICENSES\T5DR-Online-MIT.txt`).

Test build. Tekken 5: Dark Resurrection runs natively on Windows,
built on your PC from your own copy (`.pkg` + `.rap`). Online play between
friends works through the launcher, the same way as Tekken 6 Native Online.
Expect bugs, and please report them.

### Play
- All offline modes: Arcade, Ghost, Versus (two players on one PC), Survival,
  Practice. Music, sound effects and movies.
- 60 fps in menus and fights, also with other programs busy on the PC.
- Fighters and stages render correctly: faces and floor shadows fixed. Resizable
  window, borderless fullscreen (Alt+Enter or F11), higher render resolutions.
- Saving works. The in-game clock shows the real date. The old white-screen
  memory bug is fixed.

### Controls
- Keyboard, Xbox pads (XInput), PlayStation pads, arcade sticks and hitboxes
  (DirectInput), two local players, `controls.ini` for remapping.
- Short taps are never lost: the pads are read every millisecond, and a press
  between two game reads still reaches the game, also online.

### Online
- Launcher Online tab: log in or play as a guest on the public server (preselected).
- Quick and ranked matches, lobby rooms. A found match shows the ping; accept it
  within 15 seconds. The game starts directly in the fight, first to 3 rounds,
  and stays open for Rematch / Next game.
- Ranked: Glicko-2 rating shown with Tekken 5's rank names. Leaving or
  disconnecting counts as a loss, a desync voids the match. Block players,
  optional strict matchmaking, character locked for a ranked set, a post-game lag
  check (too laggy -> leave without penalty).
- Direct connection between the two PCs, with a relay through the lobby server
  when the routers don't allow it. Tested with packet loss, jitter and outages.
- Delay-based netcode (2-3 frames of input delay). Rollback is being finished
  and comes in a later update.
- Run your own server: Linux VPS, Docker, Mac, or **Host for friends** in the
  launcher (`docs/HOSTING.md`).

### Known limits
- Tested on one development PC. Not yet tried on a clean PC or between two real
  PCs over the internet. Weaker PCs are not measured yet.
- Real arcade sticks are not yet tried by a person.
- Some background figures may look flat white.
- The game's own **Online** menu entry crashes after the terms screen. Use the
  launcher's Online tab.
- The first time, Windows Firewall asks about the network: allow it for private
  networks.

## v0.1.0-preview (2026-10-17)

First public test build. Tekken 5: Dark Resurrection runs natively on Windows,
built on your PC from your own copy (`.pkg` + `.rap`). Online play between
friends works through the launcher, the same way as Tekken 6 Native Online.
Expect bugs, and please report them.

### Play
- All offline modes: Arcade, Ghost, Versus (two players on one PC), Survival,
  Practice. Music, sound effects and movies.
- 60 fps in menus and fights, also with other programs busy on the PC.
- Fighters and stages render correctly: faces and floor shadows fixed. Resizable
  window, borderless fullscreen (Alt+Enter or F11), higher render resolutions.
- Saving works. The in-game clock shows the real date. The old white-screen
  memory bug is fixed.

### Controls
- Keyboard, Xbox pads (XInput), PlayStation pads, arcade sticks and hitboxes
  (DirectInput), two local players, `controls.ini` for remapping.
- Short taps are never lost: the pads are read every millisecond, and a press
  between two game reads still reaches the game, also online.

### Online
- Launcher Online tab: log in or play as a guest on the public server (preselected).
- Quick and ranked matches, lobby rooms. A found match shows the ping; accept it
  within 15 seconds. The game starts directly in the fight, first to 3 rounds,
  and stays open for Rematch / Next game.
- Ranked: Glicko-2 rating shown with Tekken 5's rank names. Leaving or
  disconnecting counts as a loss, a desync voids the match. Block players,
  optional strict matchmaking, character locked for a ranked set, a post-game lag
  check (too laggy -> leave without penalty).
- Direct connection between the two PCs, with a relay through the lobby server
  when the routers don't allow it. Tested with packet loss, jitter and outages.
- Delay-based netcode (2-3 frames of input delay). Rollback is being finished
  and comes in a later update.
- Run your own server: Linux VPS, Docker, Mac, or **Host for friends** in the
  launcher (`docs/HOSTING.md`).

### Known limits
- Tested on one development PC. Not yet tried on a clean PC or between two real
  PCs over the internet. Weaker PCs are not measured yet.
- Real arcade sticks are not yet tried by a person.
- Some background figures may look flat white.
- The game's own **Online** menu entry crashes after the terms screen. Use the
  launcher's Online tab.
- The first time, Windows Firewall asks about the network: allow it for private
  networks.

## 2026-10-16 (day one)

Everything below landed on `main` in one day, except the player docs.

### Docs, controls and CI

- **Player docs** (branch `player-docs`, not on `main` yet). The README is
  rewritten for players. New: a German README (`docs/README.de.md`),
  `docs/TROUBLESHOOTING.md` and this changelog.
- **Controls** (`f158ee2`, patch 0009). DirectInput 8 next to XInput, so
  PlayStation pads, DualShock 4, DualSense, arcade sticks and hitboxes work, also
  while the window is unfocused. Two local players, hot-plug, and a `controls.ini`
  for remapping with presets and macros (`docs/controls.ini` documents every
  default). Not yet tried on real hardware by a person.
- **CI on GitHub** (`c8ee350`, `5c2bb02`, `b38da79`). Every push and pull request
  runs a guard that fails on anything game-derived, Python tests, the lobby tests
  and a build of the patched runtime. No game data is used, so CI cannot boot the
  game. See `docs/CI.md`.

### Launcher, release and lobby

- **Launcher** (`43fb9e3`). A Windows program with four tabs: Build, Play,
  Settings, Online. Pick your `.pkg` and `.rap`, click BUILD GAME, click PLAY. It
  shows progress, one plain red sentence when something fails, and keeps the last
  10 game logs. The Online tab was a placeholder at first.
- **Build for players** (`88325eb`). Everything goes under one folder (`native`).
  The version and license are checked **before** the 600 MB unpack, so a wrong
  copy is refused within seconds (1.6 s measured).
- **No Visual Studio needed** (`88325eb`, `1b35ec4`, patch 0020). The runtime is
  shipped precompiled. The player's PC compiles only the game code into
  `t5dr_game.dll` with a bundled clang-cl and lld-link. Measured from the packaged
  zip with a bare Windows PATH: BUILD GAME 90 s, game at 60 fps, 90 MB zip.
- **Release zip** (`e91f37c`). `tools/package_release.py` builds the zip and scans
  it, and again after zipping, for game files, lifted code and keys. It refuses to
  package on any hit. `docs/RELEASE.md` has the numbers.
- **Lobby** (`ff5e5ea`, `d6b9c18`, `213b52f`). A server and client in plain Python:
  guest and account logins, rooms, quick and ranked matches (Glicko-2), NAT hole
  punching with a relay fallback, build check, rate limits. Hardened later:
  only private LAN addresses as punch candidates, a guard against deeply nested
  JSON, a rate-limited relay. 55 tests. The Online tab for it (`02f78ad`) exists
  in the lobby code but is not wired into the launcher yet. `docs/ONLINE.md`
  documents it, including running your own server. Tested on one PC only.
- `docs/RELEASE.md` (`1938fa5`) has the numbers measured from the 0.1.0-rc1 zip.

### Game: it plays

- **Movies** (`ea5020a`, patch 0006). Intro and title movies play with sound. H.264
  is decoded with Windows Media Foundation, and the ATRAC3plus audio is decoded
  too. About 30 pictures per second.
- **Music** (`277d475`, patch 0003). The ATRAC streaming API works, so music plays.
  The choppy sound is fixed: silent mixed blocks fell from about 55 % to about
  0.1-1.6 % (measured under load).
- **Fighters render** (`eb7a5b2`, patches 0002 and 0007). The SPURS skinning jobs
  run, so the fighters are visible. Menus 60 fps, fights about 40-44 fps.
- **60 fps timing** (`c6ca38e`). Vblank now runs at 59.94 Hz on the performance
  counter. Before, the game ran 4 % fast.
- **Quiet window for tests** (`32b2339`, patch 0021). `PS3_WINDOW_BACKGROUND=1`
  opens the game window minimized, also with the live-draw renderer.

### Game: first boot

- **Sound core and graphics** (`9b0d7bc`, `fb45576`). The SPU sound core is
  translated and runs. The D3D12 live-draw renderer is on by default. Audio pacing
  is even (5.33 ms blocks) and a non-48 kHz sound device no longer silences the
  game. The log is quiet (`PS3_VERBOSE=0`), which lifted the game from about 34 to
  about 63 fps. The game reaches menus and fights.
- **Build pipeline and first boot** (`a18f995`). `tools/build_game.py` goes from the
  `.pkg` and `.rap` to a running `t5dr.exe`: unpack, decrypt, check the program's
  SHA-1, translate 23,059 functions, compile with clang-cl. The game boots, opens
  its D3D12 window and loads its data.

### Start of the port

- **Decryptor** (`a811497`). Our own `tools/unself.py` decrypts the game's
  `EBOOT.BIN` with your `.rap`. The keys are read from a local, git-ignored file.
  First findings: 16,856 functions found, 252 imports in 20 libraries, one SPU
  sound core, PSN calls that we will bypass.
- **Project start** (`9a5ebe0`). Ground rules, the plan, and a `.gitignore` that
  blocks everything game-derived. The repository is public: nothing from the game
  goes in.

## Known problems at the end of the day

See the status table in the README and `docs/TROUBLESHOOTING.md`. The main ones:
fights run at 30-45 fps, every fighter's face is dark, a memory bug can turn the
screen white after repeated visits to the title, saving is unreliable, and
online play is not playable yet.
