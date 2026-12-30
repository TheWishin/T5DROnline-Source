# Picture format and own window size (1.2.0, ps3recomp patch 0107)

Players with 16:10 and 3:2 screens (laptops, a Discord request) saw black bars above and below the picture and
could not pick a window size of their own. Two launcher settings now cover that:

- **Settings -> Display -> "Window, my own size"**: the inside of the game window (client area) in physical
  pixels, any shape, e.g. 2160 x 1440 on a 3:2 laptop or 1680 x 1050 on a 16:10 monitor. Whole numbers, width
  320-7680, height 240-4320 (`core.window_size`); anything else is refused in the field and the last valid size
  stays. A size larger than the monitor's work area is scaled down to fit with its shape kept (`core.fit_client`),
  like the fixed window presets. Borderless fullscreen still follows the monitor.
- **Settings -> Picture format** (`PS3_PICTURE`): how the game's 16:9 picture fills a window or screen of
  another shape.

| Picture format | `PS3_PICTURE` | What you see |
|---|---|---|
| Whole picture (default) | `fit` (unset) | the whole 16:9 picture, black bars where the window has another shape -- the present before 0107, to the pixel |
| Fill the screen | `fill` | no bars, the shape kept, the picture enlarged until it covers the window: on 16:10 5 % of the width is cut on each side, on 3:2 7.8 %, on 4:3 12.5 % (the outer ends of the life bars and names too) |
| Stretch to the screen | `stretch` | no bars, the whole picture pulled to the window's shape: on 16:10 everything is 11 % wider than it should be, on 3:2 19 % |
| 4:3 | `4:3` | the middle 960 x 720 of the picture in a 4:3 frame: the sides of the 16:9 picture are cut off (a wide screen shows black there); on a 4:3 screen it fills the screen |
| Arcade 4:3 (1.2.8) | `arcade` | a 4:3 picture like the arcade machine's: the life bars, timer, round marks, names and ranks at the edges of the 4:3 picture and larger, every other text and menu fitted into it; offline, online, in replays and when watching (below). It took the place of "True 4:3" |

Beside a 4:3 picture (`4:3` and `arcade`) a wider screen shows a dark, blurred copy of the picture or black:
**Settings -> Sides of the screen** (`PS3_PICTURE_SIDES=blur|black`, below).

Fill and Stretch are honest names for what a final-picture change can do: the game draws 16:9 or 4:3 only, so a
16:10 or 3:2 screen either gets bars, cuts the sides or widens everything. A real 16:10 / 3:2 picture with more of
the stage above and below would need the game to draw a taller 3D view and to place its HUD for it; it has no
such layout -- only 16:9 and 4:3 (below).

The 3D picture, the HUD and the menus all go the same way (they are one picture by then). The training overlay
is laid out in the 16:9 rectangle that fits inside what is visible, so it is never cut or stretched.

## Host pixels only

Both settings change only where the present (`libs/video/rsx_live_draw.c` `ld_present_copy`) and the overlay
(`libs/video/rsx_overlay.c` `ovl_viewport`) put the finished picture in the window. One pure function decides the
rectangles for both, `rsx_picture_rect()` in `libs/video/rsx_picture_rect.h`: the viewport the whole picture is
drawn into (it may reach past the window for Fill and past the visible part for 4:3; the scissor keeps the
visible part), the visible rectangle, and the overlay's 16:9 canvas. Nothing the game reads changes: no guest
memory, no command, no display mode, no timing. So the two players of an online match can choose differently,
and a replay plays back the same with any setting.

`fit` takes exactly the old code path: the same viewport, scissor and clear, and when the window has the
picture's size the plain copy (`tests/c/picture_rect_test.c` compares the new function with the old formula on
26 window shapes). Only a rectangle that covers the window with nothing cut may take the plain copy
(`rsx_picture_rect_whole`, patch 0109): before it, 4:3 in a window of the picture's own size (Native, the
default 1280 x 720 window) had a full-window viewport, the copy skipped the 160..1120 scissor and the window
showed the whole 16:9 picture. The game log says once which format is used:
`[display] picture fill (PS3_PICTURE): 1920x1200 window, picture 2133x1200 at -107,0, visible 0,0..1920,1200`.

Windows only: the macOS (Metal) present keeps its own letterbox.

## Arcade 4:3 (1.2.8, ps3recomp patches 0133, 0134 and 0136 to 0138)

`PS3_PICTURE=arcade` shows the middle 4:3 of the game's 16:9 picture, as `4:3` does, and lays the game's 2D out
for that 4:3 picture. The game keeps simulating and drawing its 16:9 screen: no guest byte, no command and no
timing changes, so it plays online against every other picture format, records and plays replays and works for
spectators like any other format. Three parts make the arcade picture:

1. the 3D view: the game's own 4:3 camera, enlarged by 1.084 (patch 0133, `src/netplay/arcade43.cpp`; its own
   section below).
2. the HUD and every other 2D draw, placed for the 4:3 picture (patch 0134, `libs/video/rsx_hud43.h`, the layout alone,
   plain C; `ld_h43_*` in `rsx_live_draw.c`).
3. the sides of a wider screen (patch 0134, `ld_sides_*`).

### How the 2D is placed

The renderer already knows which draws are screen-space quads (the "Always left" patch 0086 gave them a
per-draw viewport transform). In Arcade 4:3 every such quad gets an affine map in canvas pixels of the
1280 x 720 screen, `X = sx * x + tx`, `Y = sy * y + ty`, composed into that transform; the scissor of the draw
is mapped the same way. The quad is told apart by the size of the texture it shows and by where it is. A
right-hand quad gets the left-hand rule mirrored about x = 640. First match wins:

| What | Known by | Where it goes (left side) |
|---|---|---|
| a quad over the screen's whole width: backgrounds, the copy of the 3D picture, fades, movies, the soft focus and every other full-screen effect | x from <= 2 to >= 1278 | left as it is. The 4:3 cut shows its middle: in shape, not stretched, no gap. Its outer 160 px on each side are not shown |
| life bar: frame, fill, the dark lost part, the drain edge, the flashing low-life piece | texture 820 x 64, >= 300 px wide, y 25..105, and what is drawn over it | `sx 0.7721, tx 127.89, sy 1.1836, ty -19.70`: the bar's frame starts 10 px from the picture's edge, 18 % taller |
| timer digits, the sign for no time limit | texture 152 x 88 in the middle (or the timer's zone in a fight) | `sx 1.0460, tx -29.58, sy 1.0530, ty -18.21` (never mirrored) |
| round marks, lit or not (1 to 5 rounds) | texture 268 x 80 under the bar | `sx 0.9256, tx 43.10, ty -2.70` |
| name band | texture 636 x 60 | `sx 0.8889, tx 82.99, ty -7.00`: starts at the picture's edge |
| letters on the name band (lobby names, any script: they are one font texture) | a small quad on a name band of this or the last frame | `sx 0.8889, tx 124.04, ty -1.60` |
| rank plate | texture 192 x 96 | `sx 0.8889, tx 127.49, ty -9.70` |
| texts above the bars (STAGE and time, FREE PLAY, PRESS START, PRACTICE, CHAMPION / CHALLENGER) | bottom edge <= y 46 while bars are up | `sx 0.8889, tx 136.00, ty -11.90` |
| PLAYER DATA panel and its text (wins, losses, rate) | texture 868 x 108 below y 500; text on it | `sx 0.8889, tx 130.40`: where the game's own 4:3 mode puts it |
| WIN: n and its number | texture 200 x 60 at y 585..650, and small quads beside it | `sx 0.8889, tx 178.50`: where the game's own 4:3 mode puts it |
| everything else: ROUND n, READY, FIGHT, K.O., DOUBLE K.O., TIME UP, PERFECT, GREAT, YOU WIN / LOSE, combo and counter texts, damage and command displays of Practice, the pause menu, continue and game over, the versus screen's texts, the character select, the main menu and every sub-menu, the item shop and customisation, save messages, PRESS START over a movie | no rule above | scaled in x about the middle by the screen's factor ("fit"), y untouched |

On the versus screen the name band, rank plate and letters move in x only (`ty 0`).

**The fit.** A fight's 2D across the middle is drawn at 8/9 of its width, the width the game's own 4:3 mode
gives its 2D (ROUND 1 is 237 px wide in place of 267). What stands on one side of a fight (a Practice name
tag, a CPU fighter's name plate at the screen's edge) starts at 8/9 and is squeezed further when it would
otherwise be cut, down to 3/4, where the 16:9 screen's edge lands exactly on the picture's edge. The character
select starts at 0.82 (grid, cursors and the stage picture fit; 7 % narrower than the game's own 4:3 mode
would draw it). Any other screen starts at 1: a screen whose 2D lies inside the 4:3 picture (the title, the
main menu, the options) is not touched at all. From its start the factor only falls, and only as far as the
screen's 2D needs: when a quad stood still past it for 3 frames, or reached past it for 20 frames in a row
(then to what the least demanding of them asked for, so a text that slides in from the side does not squeeze
the screen). Not counted: sparks (64 x 64), what is mostly off the 16:9 screen, and big art (full height, or
wider than the picture): big art is scaled with its screen but may reach past the picture's edges, as it does
in the game's own 4:3 mode (the two fighters of the versus screen lose about 90 px at their outer edge). A
fade (two frames with nothing to fit) starts a screen again. A layout never pumps.

**Which screen is up.** The renderer tells it from the draws: a life bar or a PLAYER DATA panel says "fight"
(held for 600 frames after the HUD was last seen: intros, replays, win poses), the first cell of the character
grid (texture 144 x 144 at grid size in the lower half) says "select" before it is placed. That works in
every mode: Arcade, Practice, the attract demo, a replay. Where the game's mode manager is known (direct
fight: every online match, replays, watching) the game adds a hint for the screens without either
(`src/netplay/hud43.cpp` reads the mode number, nothing else, outside re-simulated frames and tells
`rsx_live_draw_set_hud43_scene`): the versus screen and the intros are then a fight from their first frame.

**Our own overlay** (training display, ping, replay controls, spectator texts) is not the game's 2D: it keeps
its own 16:9 canvas inside the visible part (patch 0107), whole and never stretched, at 3/4 of its 16:9 size.

Log: `[hud43] Arcade 4:3: ...` once, `[hud43] frame N: screen 1 (fight), 2D at 0.89 of its width` at every
screen change, a line when the fit falls (with the quad that asked for it), every 3,600 frames the draws
placed per rule and how many quads were cut at the picture's edge, the first cut of each kind by name.
`PS3_HUD43=0` shows the 4:3 cut without the layout; `RSX_HUD43_TRACE=gate:1` (with
`RSX_ALWAYS_LEFT_TRACE`) lists every placed quad of the frames a picture is taken of.

With "Always left" (patch 0086) the side swap comes first, in 16:9 places, and the arcade places are applied
to its result (`ld_al_resolve` keeps a copy of the layout state for the deferred draws).

### Sides of the screen

Beside a 4:3 picture a wider window used to be black. Now (`4:3` and `arcade`, default; launcher Settings ->
Sides of the screen: "Blurred picture" / "Black", `PS3_PICTURE_SIDES=blur|black`) the present fills what the
picture leaves free with a dark, strongly blurred, enlarged copy of the picture itself. Once per shown
picture, inside the present (`ld_sides_draw`, after the clear and before the picture):

1. the shown part of the picture is shrunk to 128 x 96 (4 x 4 taps) and to 32 x 24;
2. that is blurred 3 x 3 and mixed into a 32 x 24 half-float history, an eighth per picture: a hit flash or a
   cut does not flicker at the sides (a history older than a quarter of a second starts again);
3. the history is drawn enlarged so that it covers the window ("cover": the shape kept, cut where it is
   too wide), at 0.40 of its brightness with a dither of one level, only into the rectangles beside the
   picture: left and right on a wide screen, above and below on a 5:4 one. One texture read per pixel.

Nothing is drawn when the picture fills the window (a 4:3 screen), with `black`, or for the other formats.
Windows, borderless fullscreen and scaled Windows displays need nothing of their own: the rectangles come
from `rsx_picture_rect()` in window pixels. Each pass has its own small pixel shader (`PASS` 0 / 1 / 2).
Log: `[display] sides of the screen: blurred picture (PS3_PICTURE_SIDES)` and, at the first picture,
`[display] sides: blurred picture beside 240..1680 x 0..1080 in a 1920x1080 window`.

### Launcher

Settings -> Picture format offers "Arcade 4:3" where "True 4:3 (offline only)" was; a saved `true43` becomes
`arcade` by itself (`Settings.validate`). The help line under the formats is one sentence. "Sides of the
screen" sits next to it and is active only with `4:3` and Arcade 4:3. `PS3_PICTURE` and `PS3_PICTURE_SIDES`
go to every game the launcher starts: offline, online, replays, watching. The launcher no longer sends
`PS3_VIDEO_ASPECT`. Texts in all six catalogs.

### Results (2026-12-30, this PC, RTX 3090 and the 7950X's Radeon; other agents' games were running)

- **Places**: the life bars, timer, round marks, PLAYER DATA and ROUND 1 lie on the reference picture of the arcade
  layout with 0 to 1 px of shift at 960 x 720 (same stage, same moment).
- **Looked at**: title, main menu, options, the intro movie, character select, "Get ready", Practice with its pause
  menu, Arcade with throws, a KO, its replay, Continue and the score lists, at 1920 x 1080.
- **Graphics card** (Radeon of the 7950X, Native, 1920 x 1080): present 0.35-0.43 ms before; 0.22-0.23 ms for the
  picture and 0.15-0.16 ms for the sides after (the 4:3 picture covers less of the window and nothing is cleared).
  3440 x 1440: 0.63-0.67 ms before, 0.40-0.43 + 0.33-0.37 ms after.

## Arcade 4:3: the 3D view

The game's 4:3 mode does not cut its 16:9 picture: its camera stands elsewhere (closer: minimum distance 4200 in
place of 5000 / 5400, other limits), so the background moves against the fighters. The arcade picture is that camera's,
enlarged by 1.084. The simulation reads the camera (the fighters' screen x decides who counts as left), so the
game's own camera must stay the 16:9 one on every PC. With `PS3_PICTURE=arcade` there are therefore two cameras:

- **The game's**, untouched: camera logic `0x81D34` and apply `0x8220C` (the body of `0x821E8`).
- **A private one** (`src/netplay/arcade43.cpp`). After each of the two functions ran for the game, the hook runs it
  a second time: it puts the private camera's memory in place (`kRanges`: every byte the two functions write), with
  what the 4:3 mode has differently (minimum distance, aspect 4/3, the screen's shape factor) and the random
  generator as the game's pass found it, keeps the result, and puts back byte for byte what the game's own pass had
  left -- the ranges, the stack and the registers. Both functions only read and write guest memory (no system call,
  no call through a pointer). A word the fight wrote since the last pass (a cut, a new scene) takes the game's value, so
  a cut is a cut for the private camera too and has no old smoothing.
- **Rollback**: the private memory is kept per frame counter; a re-simulated frame goes on from the frame before it,
  never from one that was thrown away, and hands nothing to the renderer.

The renderer (patch 0133) gets one matrix per shown frame, `inverse(P169) * inverse(V169) * V43 * P43 * placement`, and
multiplies the clip position of every draw into the 3D target (the colour target larger than the screen) with it: exact
for every point of the world, whatever the vertex program does. Not touched: positions with `w == 1` (filters, fades,
glow put back), the shadow map, the glow buffers. The 3D copy is cut to the middle 4:3. The 3D target keeps its
resolution, so the picture is sharp at every internal resolution. A frame in which the fight's camera did not run
(menus, select screen, movies) gets the plain 4:3 scale.

**The 3D picture's copy** (patch 0137). The game draws the 3D picture enlarged and copies it to the screen; that draw is
kept to the middle 4:3. Stages 1, 33 and 37 leave the 3D picture bound on a unit the HUD does not read, and every HUD
draw was taken for the copy and cut there. Now only a draw whose fragment program reads that unit is the copy.

**Lines of letters across the middle** (patch 0138). The letters of one line keep one factor, so the letters at the
middle of the pause menu's help line no longer lie on each other.

**The connection line** of an online match stands below "WIN: n" in the two 4:3 formats.

**Texts at a hit** (patch 0136). Practice writes HIGH / MID / LOW on the hit. The game draws that quad 1000 units in front of
its 16:9 camera, on the ray through the hit, so that it always has the same size and nothing hides it. The private camera
stands much nearer to that spot than to the fighters, so the matrix alone made the text far too large and put it at the
top edge. A vertex exactly 1000 deep, in a blended draw of at most 16 vertices, therefore goes along its ray to the depth
of the fighters' middle first (`a43::text_row`, the fifth row behind the matrix) and keeps its own depth value.

**What differs from the game's own 4:3 mode.** What the game places with its camera outside these two functions
follows the 16:9 camera: the far background ring of the open stages (distant hills and sky) stands a little to the side,
and flat effects (sparks, dust, blood-red hit flashes) are turned to the 16:9 camera (the two directions differ by less
than a degree). Objects the game leaves out because its 16:9 camera does not see them stay out; the 4:3 view lies inside
the 16:9 one except above and below in some close shots; no gap was seen in the pictures looked at. The private camera
is for the US program (`t5game::us_only`): the European copy shows the 16:9 camera's picture scaled into the 4:3 frame,
with the same HUD and sides.

Developer switches: `T5_ARCADE43_CHECK=1` (after every private pass compare TLS, stack, data and bss with what the
game's pass left), `T5_ARCADE43_HASHLOG=file` (a hash of every 4 KB per frame, to compare two runs),
`T5_ARCADE43_CAMLOG=file`, `T5_ARCADE43_TRACE=1`, `T5_ARCADE43_CAMERA=0` (without the private camera),
`RSX_ARCADE43_TRACE=1`.

**Results** (2026-12-30, this PC, other games running beside):

- *Against the game's own 4:3 mode* at the same frame of the same replay (three fights, 60 pictures, intro to win pose):
  scale 1.0838..1.0844 in x and y in 59 of them (one fit slipped on a flat picture), shift up to 0.13 px of
  960 x 720. The error of the fit is 0.002-0.02 where the fighters fill the picture or the stage is closed, and 0.03-0.09
  on the open stages (the far ring and the effects, above).
- *Memory*: one three-fight replay played in 16:9 (twice) and in Arcade 4:3 (twice), a hash of every 4 KB of TLS, stack, data and
  bss per frame, 17,770 fight frames. The first Arcade run and a 16:9 run have the same fighter and camera pages
  (0x1008E000..0x100A5000) in every frame, but for two that also differ between the two 16:9 runs (0x1008F000 in 223
  frames, the disk reader's 0x1009F000 in about 30). The second Arcade run also differed in 0x10090000 / 0x10091000,
  where the pool pointers lie that differ between any two PCs (docs/ROLLBACK.md section 20). All four playbacks:
  297 recorded state hashes compared, 0 different, the same results.
- *Put back*: `T5_ARCADE43_CHECK=1` over a whole fight: 11,835 private passes, 91 GB compared, 0 bytes left behind.
- *Online*, 16:9 against Arcade 4:3, mashing, 3 % loss, two matches each: rollback RTT 60 ms (9,600
  frames, 906 / 1,236 rollbacks), rollback RTT 150 ms the other way round (7,200 frames, 2,095 / 2,116 rollbacks),
  lockstep RTT 60 ms (12,000 frames): 0 mismatching frames, the same result hashes on both PCs.
- *Time*: 25-33 us per private pass, two per frame (about 0.06 ms on the game thread); a re-simulated frame 3.83 ms with
  and 3.79 ms without in the same match.

## The game's own 4:3 mode ("True 4:3" until 1.2.7)

Until 1.2.7 the launcher offered this as "True 4:3 (offline only)". Arcade 4:3 took its place in 1.2.8; the
switches below still exist for research (Extra settings), and what was found stays here.

The game does have a 4:3 mode. At boot it asks the system for the display mode (`cellVideoOutGetState`) and keeps
"wide = aspect is not 4:3" in its display object (code at 0x25A34C: `+0x69 = (aspect ^ 1) != 0`). The display
object is read back by at least seven functions; the camera set-up (0x816D4) picks the 3D projection's aspect
from it -- 16/9 (0x469860) when wide, 4/3 (0x46985C) when not -- and stores it with the near/far planes
(100, 5,000,000) in the camera object.

`PS3_VIDEO_ASPECT=4:3` (patch 0107) makes `cellVideoOutGetState` report a 4:3 TV; the default report stays
16:9 (`s_report_aspect`). `PS3_VIDEO_RESOLUTION=480|576|720|1080` reports that resolution (the game then makes
display buffers of that size). Both are read once and logged (`[cellVideoOut] reported display mode: ...`).

What the game does with it (stage 5, Kazuya vs Raven, window pictures through `RSX_TEST_BB_SHOT`):

- **4:3 at 720p**: the 3D view gets the 4:3 projection (drawn squeezed into the 1280 x 720 buffer: the moon is an
  ellipse until the picture is shown as 4:3) and the HUD a 4:3 layout -- but off-centre: life bars, timer and
  names sit left of the middle and do not line up with each other. 720p with a 4:3 TV is not a combination a
  PS3 gives a game (HD output is 16:9), and the game was not made for it.
- **4:3 at 480 (SD)**, what a 4:3 TV gives the PS3: display buffers 720 x 480, the HUD centred and complete,
  the moon round once the picture is shown as 4:3. That is the game's real 4:3 picture: more of the stage above
  and below, less at the sides.
- 1080 lines with 4:3: the same off-centre HUD as 720p.

So **True 4:3** = `PS3_VIDEO_ASPECT=4:3`, which by itself reports 480 lines (unless `PS3_VIDEO_RESOLUTION` says
otherwise). The present then shows the display buffers as 4:3, whatever their pixel size
(`cellVideoOut_report_4_3`, `pic_w` in `ld_present_body`), so Whole picture gives a 4:3 picture with bars on a
wide screen and the other formats work from that shape; the training overlay keeps its own 16:9 canvas inside
the visible part (`ovl_viewport`), so its letters are never squeezed. Internal resolution counts from 720 lines
in this mode (`cellVideoOut_res_boost`: x1.5 at 480, x1.25 at 576): Native draws 720 lines, 1080p 1080 lines,
Lowest keeps 480-line display buffers with a smaller 3D pass; the log and the window title name the step
(`rsx_internal_res_label`). Checked: boot (rating screen, intro movie, attract), fights at Lowest / Native /
1080p in 1024 x 768, 1440 x 1080 and 1920 x 1080 windows.

**Offline only.** The 4:3 TV changes what the game simulates, so a 4:3 PC and a 16:9 PC cannot play each other
with it. The launcher does not send `PS3_VIDEO_ASPECT` any more (1.2.8); a game started for online play, a
replay or a spectator's game that finds it in the Extra settings or in an inherited Windows environment gets
the picture-only `4:3` choice instead and loses `PS3_VIDEO_ASPECT` / `PS3_VIDEO_RESOLUTION`
(`core.online_picture_env`). Every picture format the launcher offers (Whole picture, Fill, Stretch, 4:3,
Arcade 4:3, own window size, 3:2 and 16:10 screens) is host pixels only and plays online with any mix of
settings.

### True 4:3 online: what is in the way

Measured with lockstep pairs, one PC 16:9 and one True 4:3, every mismatching frame's compared state dumped on
both PCs (`T5_NET_DESYNC_DUMP`; `build/w120/picout/scripts/dsall.py` lists the words):

1. **The camera.** From the fight's first frame only camera words differ: eye and target (0x10099B10..), the
   camera matrix and its copies (0x100996E0.., 0x100A0990.., 0x100A3B10.., 0x100A3BB4.., 0x100A3CC4..), a
   camera-relative direction in each fighter block (+0x670/+0x678) and the fighters' screen x (+0x6C8). The
   camera set-up 0x816D4 gives the camera object *(0x46984C) the aspect 4/3 instead of 16/9 (+0x1E4) and the
   camera frames the fight for the narrower view -- further back, turned slightly.
2. **The side flags follow the camera.** +0x1C2/+0x1C3 of each fighter block (which fighter is on the left, so
   which way up/down sidesteps; written by 0x808D8 from the screen x) are game state and stay in the compared
   hash. In a 4-match run (stages 20, 27, 30, 34, mashing with motion inputs) they went apart at frame 1,783;
   from there the input history recorded the opposite up/down and the fighters moved differently. Leaving the
   camera words out of the hash would only hide this: the fights really are different.
3. **Keeping the camera at 16:9** (research switch `T5_ASPECT_CAMERA=16:9`, `src/directfight/df_aspect.cpp`,
   off by default): the camera aspect is put back to 16/9 right after 0x816D4 and the renderer shows the middle
   4:3 of the 16:9 3D picture under the game's 4:3 HUD (`rsx_live_draw_set_3d_crop`; the picture is right:
   round moon, centred HUD). The two PCs then stay identical for the first ~1,500 frames (first difference 224
   -> 1,762), but then the camera drifts apart again by a few millionths (another reader of the 4:3 mode, not
   found: the set-mode 0x80F10 is not it; candidates are the other readers of the display object's wide flag,
   0x56B30, 0x56CCC, 0x9C09C, 0x10941C, 0x13265C, 0x24FBF4, 0x24FCA8) and the side flags follow at ~3,100.
   Not shippable.

So for 1.2.0 to 1.2.7: True 4:3 offline; online the 4:3 choice (the middle of the 16:9 picture, bars left and right, the
outer ends of the life bars and names cut) is the safe option and works against every other setting. Two PCs
that are both on True 4:3 should simulate the same thing (not tested), but the setting is fixed when the game starts and the
persistent online game starts before an opponent is known, so it cannot be switched per match.

## Tests

- `tests/test_arcade_43.py`: builds and runs `tests/c/hud43_test.c` against the header inside the patch (the
  fight HUD's boxes against the arcade places within 4 px, the mirror, fills and overlays on a bar, the versus
  screen, panel text, the fit rules, which screen is up with and without the game's hint, the clip form, the
  scissor, the sides' cover rectangle, the rectangle of the format); the patch's files and switches, that it
  touches the presentation only; the game side (reads the mode, writes nothing, not in re-simulated frames, the
  state hash does not know it); the launcher (offered in place of True 4:3, the migration, the environment of
  offline, online and replay games, the settings window, the texts in every catalog).
- `tests/test_picture_format.py`: builds and runs `tests/c/picture_rect_test.c` (every format on 26 window
  shapes, fit = the old present, the overlay always 16:9 inside the visible part); the launcher's size parser
  and fit, the settings refusing junk, `PS3_PICTURE` reaching the game only for a non-default format, Extra
  settings naming it, the problem report's lines, the texts in all six catalogs; the patch's files and the
  documented switches.
- In the game: `RSX_TEST_CLIENT_SIZE=WxH` (swap chain as if the window had that size) + `RSX_TEST_BB_SHOT=<file>`
  (read back what the window shows) give the window picture of every format without taking the screen.

Results (2026-11-03, this PC, RTX 3090): window pictures of Whole picture at 1280 x 720 (the plain copy) and
1920 x 1200 (1920 x 1080 with 60 px bars above and below), Fill at 1920 x 1200 and 2160 x 1440, Stretch at
1920 x 1200, 4:3 at 1920 x 1200 and 1024 x 768, each with the training overlay on: as in the table, the overlay
whole inside the visible part. Online with different settings on the two PCs (host Fill in a 1920 x 1200 window,
joiner 4:3 in 1280 x 720; `fight_flow_test --flow persistent --matches 2 --mash`, stages 5 and 22): rollback
2/2 and lockstep 2/2 matches confirmed, 0 mismatching frames, the same hashes on both PCs; the 8 replays the
two pairs recorded played back identical with the default picture (`replay_play.py`).
