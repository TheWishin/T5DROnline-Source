# Render translation performance (patch 0023)

Tekken 5 DR builds a whole frame of RSX commands (~750 KB, ~840 draws in a
fight), flushes it once, and then waits for the flip -- i.e. until our live
D3D12 engine (`libs/video/rsx_live_draw.c`) has walked and translated every
command. Game CPU and translation are therefore serialised, and the frame
fits in a vblank only when `game CPU + translation + present` stays under
16.7 ms. Patch 0023 cuts the translation and removes the first-fight hitch.
Every change has a switch; all are on by default.

(Compiler settings for the game's own CPU per frame -- profile-guided
optimisation of the lifted code, and what else was tried: docs/BUILD_PERF.md.)

## What changed

| Change | Switch (default on) | Effect per fight frame |
|---|---|---|
| Block walk: a run of plain 3D-engine words goes to the engine in one call; the vertex-program and constant upload windows (~70% of all words: the game re-uploads its vertex program for every draw) are stored without the per-word dispatch | `PS3_GCM_BLOCK_WALK=0` | walk 1.9 -> ~1.0 ms |
| Asynchronous vertex fetch: the walker reserves upper-bound space in the upload rings, records the draw, and 3 worker threads read indices, de-duplicate and decode vertices; every flush drains them; a 2D-engine guest write drains first | `RSX_VERTEX_ASYNC=0`, `RSX_VERTEX_THREADS=n` | fetch+upload 1.8 -> 0.3 ms (on the walker) |
| Vertex-program memo (size, hash, inputs, TXL units) keyed on the program actually changing; fragment-program memo (size, structural hash, constants) checked by memcmp | `RSX_VP_MEMO=0`, `RSX_FP_MEMO=0` | layout+PSO lookup 1.1 -> 0.35 ms |
| `rsx_fp_collect_constants` no longer memsets its 32 KB block per draw; word-wise structural hash; one pass over enabled texture units; 4-lane texture mutation hash | -- | ~0.5 ms |
| Present after the flip completes: the flip/vblank handlers run before the D3D submit + DXGI Present, so the game starts its next frame ~0.3-0.5 ms earlier | `PS3_PRESENT_LATE=0` | |
| Fence polls kick the walker only when there is something to walk (they woke it ~22,000 times a second) | `PS3_GCM_KICK_ALWAYS=1` restores | CPU |
| Texture pool: placed resources in 64 MB heaps with same-size block reuse (`CreateCommittedResource` cost 0.5-0.7 ms per texture, up to 20 ms under load) | `RSX_TEX_POOL=0` | fight load: ~90-130 ms of texture work -> ~20 ms |
| PSO disk cache (`ID3D12PipelineLibrary`, `pso_library.bin`) + prewarm: every pipeline is recorded (`pso_prewarm.bin`: key, shader blobs, state) and re-created on a background thread at start-up | `RSX_PSO_LIBRARY=0`, `RSX_PSO_PREWARM=0` | fight load: ~50 PSO builds (25-50 ms) -> 0-1 |

Both cache files live in the shader cache directory
(`scratch\rsx_shader_cache_v2\`, or `RSX_SHADER_CACHE_DIR`). The prewarm file
is tied to the executable's build (PE time stamp + image size) and is
discarded by any other build; a library from another driver/GPU is replaced.

## Measuring

`PS3_FRAMELOG=<csv>` gained columns: `xlat_us` (guest's last flush -> walker
reached the flip: the translation the game waits for), `fifo_cpu_us` (walker
thread CPU time, immune to preemption), and the per-draw phases `ph_layout`,
`ph_fetch`, `ph_upload`, `ph_pso`, `ph_const`, `ph_texbind`, `texhash`,
`clear`. `RSX_HITCH_LOG=1` prints slow texture decodes, every PSO miss with
its split, and a `[render-stats]` line every 600 frames.

Scripted runs open the window minimised (`PS3_WINDOW_BACKGROUND=1`). Windows 11
then ignores `timeBeginPeriod(1)` unless the process opts out (patch 0015
does): without it every 1-4 ms wait rounds to 15.6 ms, the vblank fires up to
14 ms late, and a fight measured minimised loses ~13 fps that a visible
window would not. Compare builds only with the opt-out in place.

## Results

Direct fight `T5_FIGHT=lil,ask,20,3` with scripted P1 input, window minimised,
RTX 3090 / Ryzen 9 7950X. Each configuration ran twice, interleaved with the
others; steady state = fight start +24..42 s (~1,040 frames), fight load =
fight start -2..+22 s. "base" is main's build (0001-0022 + 0015) without
0023; the other rows are 0023 with the named switches.

Quiet machine:

| config | fps | p99 ms | translation mean / p99 ms | fight load: worst translation / PSO / textures ms |
|---|---|---|---|---|
| base | 59.94 | 16.91 | 4.53 / 5.21 | 30.9 / 17.8 / 97.7 |
| 0023 all on | 59.94 | 16.91 | **2.39 / 3.08** | **5.8 / 0.0 / 12.1** |
| all switches off | 59.94 | 16.92 | 4.16 / 4.69 | 28.9 / 17.1 / 93.9 |
| `RSX_VERTEX_ASYNC=0` | 59.94 | 17.00 | 3.44 / 3.89 | 7.2 / 0.0 / 12.3 |
| `PS3_GCM_BLOCK_WALK=0` | 59.94* | 17.0* | 2.98 / 4.04 | 6.2 / 0.0 / 11.8 |
| `RSX_VP_MEMO=0 RSX_FP_MEMO=0` | 59.94 | 17.03 | 2.73 / 3.46 | 6.3 / 0.0 / 12.1 |
| `PS3_PRESENT_LATE=0` | 59.94 | 17.01 | 2.46 / 3.15 | 6.0 / 0.0 / 12.7 |
| `PS3_GCM_KICK_ALWAYS=1` | 59.94 | 17.03 | 2.40 / 2.83 | 5.8 / 0.0 / 11.8 |
| `RSX_TEX_POOL=0 RSX_PSO_PREWARM=0 RSX_PSO_LIBRARY=0` | 59.94 | 17.09 | 2.60 / 3.52 | 29.8 / 17.9 / 100.9 |

\* one of the two runs had a single 1.36 s present stall from outside the
process; the other run: 59.94 fps.

Loaded (16 busy-loop processes on the 32 logical CPUs), frames over 17.5 ms
in the ~16 s steady window:

| config | fps | p99 ms | frames > 17.5 ms | translation mean / p99 ms | fight load: worst / PSO / textures ms |
|---|---|---|---|---|---|
| base | 43.16 | 33.67 | 292 | 7.08 / 9.59 | 41.0 / 23.5 / 127.4 |
| 0023 all on | **59.83** | **17.14** | **2** | **3.98 / 5.38** | **11.6 / 0.0 / 18.8** |
| all switches off | 53.03 | 33.50 | 124 | 6.19 / 8.47 | 42.7 / 24.2 / 133.7 |
| `RSX_VERTEX_ASYNC=0` | 58.59 | 33.38 | 24 | 5.41 / 6.76 | 10.4 / 3.2 / 16.5 |
| no pool/library/prewarm | 59.50 | 17.20 | 8 | 4.05 / 5.10 | 43.6 / 25.5 / 137.6 |

The game's own CPU time per frame is ~5.4 ms quiet and ~8 ms loaded; with
the translation at 2.4-4 ms the frame keeps 4+ ms of slack. The remaining
100-230 ms frames at fight start are the game loading the stage (translation
is small in them). The prewarm needs one earlier session with the same
build; the very first one after a (re)build still builds its pipelines.

Steady-state counters (`RSX_HITCH_LOG=1`, quiet): 0 failed vertex jobs,
0 2D-engine barrier drains, vertex-program memo 94.6% hits, fragment-program
memo 99.7%, every texture placed in the pool (1 heap). Frame dumps of 66
consecutive fight frames: no frame differs from the previous one by more
than 3.9% of its pixels (the fighters moving; median 1.5%), fighters,
stage, reflections, effects, shadows and HUD present in all of them.

## Is the handover wait necessary? (option 4)

Not removable cheaply. Letting the game start frame N+1 as soon as frame N's
command words are copied would keep the commands safe, but not the data they
point at: the SPURS skinning jobs rewrite the fighters' vertex buffers early
in the next frame (on the PS3 that is safe because the RSX has finished by
the time the flip completes), the fragment programs and dynamic textures
live in guest memory, and labels/fences must still be written in command
order. Releasing early therefore needs a snapshot of every buffer the frame
reads, which is the vertex fetch itself. With translation at ~3 ms the
serialisation costs less than the vblank slack, so the wait stays; what was
taken off it is the D3D present (`PS3_PRESENT_LATE`) and the vertex fetch
(now drained only at the flush). Overlapping translation with the game's
*own* frame was tried by the pacing work and fails: the game rewrites and
rewinds commands before its single flush.

## Weaker PCs (patch 0027)

Fights hold 60 fps on the development PC (Ryzen 9 7950X, 32 logical
processors, RTX 3090). Friends will play on 4-8 core PCs with mid-range or
integrated graphics, and online both games run at the slower PC's speed.
Patch 0027 makes the runtime size itself to the processors it may use and
cuts the per-frame CPU work; for weak graphics the launcher had a **3D
resolution** setting (`PS3_RENDER_SCALE`), since patch 0038 the Lower and
Lowest steps of **Internal resolution** (see [Internal
resolution](#internal-resolution-patch-0038-branch-internal-res)).

### What limited a fight at 4-6 logical processors

The game held to N logical processors (affinity mask, below), traced with
`PS3_SCHED_TRACE`:

- **The skinning job list is on the frame's critical path.** Once per fight
  frame the main thread kicks one SPURS job list of ~380 vertex skinning
  jobs and waits for it before it flushes its commands. The jobs are lifted
  SPU code whose float math went through the exact SPU emulation (widen to
  double, truncate, range checks, TwoSum for every multiply-add): ~20 ms of
  CPU per frame. 12 threads finish that in 2.4 ms; the 2 threads a 4-thread
  PC gets needed 10.9 ms (trace median), the flush came after the vblank and
  every frame took 33 ms.
- **The kick itself**: the chain walker ran `VirtualQuery` over the
  384-descriptor list twice per kick -- 1.6 ms from the kick to the first
  job at 4 processors.
- **The SPU sound core** costs ~0.85 of a core whatever the frame rate (a
  5.33 ms audio tick at HIGHEST priority) -- a fifth of a 2-core/4-thread PC.
- **Pools sized from the machine, not the process.** `GetSystemInfo`
  reports every processor, so under an affinity mask (or a job object) the
  SPURS pool started 11 workers on 4 processors; the 3 vertex-fetch workers
  of 0023 were fixed.
- **Busy waiting.** The main thread polls the flip with `usleep(100)` for
  the rest of every frame, and sub-millisecond sleeps were a `SwitchToThread`
  spin: one processor busy all frame (~0.45 of a core). Idle vertex workers
  spin 2,000 `PAUSE`s before they sleep.
- **Per-job overhead**: every job cleared a whole 256 KB local store (~1 ms
  of CPU a frame for 384 jobs) and read three debug variables with `getenv`
  (the CRT's environment lock, taken by every worker for every job).

Not a limit: the translation (3.5-4 ms on the walker), the game's main
thread (7-8 ms busy), the GPU (below).

### What changed

| Change | Switch | Effect |
|---|---|---|
| The render-only skinning images (skin1x/skin4x) are compiled with `SPU_FAST_FLOAT`: host IEEE single-precision ops instead of the exact SPU emulation (fa/fs/fm within 1 ulp, the multiply-adds within 2: `runtime/spu/tests/test_spu_fast_float.c`, 4.6 M lanes). Their output is only drawn: no netplay hash, no rollback state, no game decision reads it; the sound core and every other image stay exact. Screenshots identical to the eye | CMake `-DT5DR_SPU_FAST_SKIN=OFF` | job list at 4 processors 10.9 -> 4.7 ms (trace medians); job workers at 32 processors 0.9 -> 0.5 cores |
| Lifted SPU C gets the lifted PPU code's `-march` (x86-64-v3 when the PC has AVX2) and `-ffp-contract=off`; the exact float path is unchanged (the SPU float/helper/numeric tests pass compiled that way) | `T5DR_LIFTED_ARCH` | sound core ~7 % less CPU (paired runs on two 8-processor halves) |
| Committed-range answers for job lists cached (guest memory is never decommitted) | -- | kick -> first job 1.6 ms -> 0.03 ms |
| CPU budget = the process's affinity mask (`host_sched_cpus()`, printed as `[sched] CPU budget`) | `PS3_CPUS=n` | pools below |
| SPURS job threads: half the budget, max 12 (was half the machine) | `SPURS_JOB_THREADS` | 32: 12 as before; 8: 4; 4: 2 |
| Vertex-fetch workers: 3 from 12 processors, 2 from 8, else 1; idle spin 300 `PAUSE`s below 12 | `RSX_VERTEX_THREADS` | 0 (synchronous) was clearly worse at 4 (37 vs 52 fps) |
| Sub-ms `usleep` on the high-resolution timer below 12 processors | `PS3_SCHED_SUBMS=spin\|pause\|timer` | ~0.45 core less; fps the same within the noise |
| Job local store: only the job's own regions and the context block are cleared (the real job manager clears nothing) | `SPURS_JOB_ZERO_LS=1` | ~1 ms CPU a frame |
| Per-job debug `getenv`s read once | -- | |
| `PS3_RENDER_SCALE=0.25..1` (or 540/360): every live render target below the guest size; multiplies `PS3_RES_SCALE` (patch 0038: an alias of `PS3_INTERNAL_RES`, and below native only the 3D target shrinks) | launcher **3D resolution** (now Internal resolution) | GPU, below |
| GPU time per frame from D3D12 timestamp queries: frame log column `gpu_us`; `RSX_GPU_TIME=1` prints `[gpu-time]` every 600 frames | `RSX_GPU_TIME` | |

From 12 logical processors up every pool default is what it was; the
development PC only gets the cheaper skinning and job overhead.

### How it was measured

The setup, packaged as `tools/fight_bench.py --cpus N`: direct fight
`T5_FIGHT=lil,ask,20,3`, P1 pressing buttons, window minimised, window fight
start +24..42 s (~1,000 frames), fps from the presents, p99 frame time,
per-thread CPU time. The CPU limit is an affinity
mask set on the wrapper right before `CreateProcess`, so the game inherits
it before its pools size themselves: logical processors 0..N-1. On the
7950X processors 2k and 2k+1 are the two threads of one core, so **4 =
2 cores / 4 threads**, 6 = 3c/6t, 8 = 4c/8t; **4c** = processors 0,2,4,6
(4 cores, no SMT). These cores run at ~5 GHz: a PC with the same thread
count and older cores has less headroom than these numbers show.

"Before" is main 0b85c10 (series 0001-0026, 0028, 0029); "after" adds 0027.
(0031 came later: 0027 applies before it unchanged and the series builds;
not re-measured with it.)
Before ran with `SPURS_JOB_THREADS` = N/2, what its `GetSystemInfo` sizing
gives on a real N-thread PC (under the mask it would start 11 workers).
The PC was shared with other agents' builds and games: each run waited for
fewer than 12 busy processors, two rounds interleaved; "other load" is what
other programs used during the window. Under heavy load (25-30 of 32
processors busy) the limited runs of both builds lose 20-25 fps; earlier
runs on the 0024 series under that load are in the commit message, not here.

### Results: single fight

| logical processors | before fps / p99 ms | after fps / p99 ms | frames > 17.5 ms per 1000, before -> after | game CPU (cores), before -> after | other load |
|---|---|---|---|---|---|
| 4 (2c/4t) | 31.8 / 33.6 (33.6, 30.0) | **59.8 / 16.9** (59.8, 59.9) | 891 -> 2 | 2.71 -> 2.45 | 10-13 |
| 4c (4c/4t) | 56.9 / 33.4 (58.8, 54.9) | **59.2 / 25.1** (58.4, 59.9) | 57 -> 13 | 2.82 -> 2.10 | 8-10 |
| 6 (3c/6t) | 59.3 / 25.1 | **59.9 / 16.9** | 10 -> 2 | 3.73 -> 2.27 | 7-8 |
| 8 (4c/8t) | 59.9 / 16.8 | 59.7 / 17.0 | 1 -> 5 | 3.66 -> 2.46 | 6-8 |
| 32 | 59.2 / 25.3 | **59.9 / 16.9** | 12 -> 1 | 3.62 -> 3.15 | 6-7 |

The main thread's wait for the skinning jobs per frame: 4 processors 6.4-9.4
-> 0.7 ms, 6: 4.6 -> 0.4 ms, 32: 0.2 -> 0 ms. At 32 processors the 11 job
workers use 0.9 -> 0.5 of a core and the sound core 0.72 -> 0.66.

### Results: rollback pair at RTT 150 (online default)

`tools/rollback_net_test.py --fight 26,33,20,2 --rtt 150 --jitter 5
--loss 3 --delay 6 --mode1 default --mode2 default --matches 1`: two
instances on this PC through the harness's proxy, the default
configuration (no `T5_RB_MODE`: rollback, input delay 2), one match of two
rounds with the attack scripts, each instance on N logical processors of
its own (the second CCD: 16.. for the host, 24.. for the joiner). fps =
the rollback loop's frames per second over the match, host / joiner.

| logical processors per instance | before fps | after fps | after: rollbacks (re-simulated frames), host / joiner | sync |
|---|---|---|---|---|
| 4 (2c/4t) | 32.7 / 33.1 | **50.1 / 51.0** | 528 / 497 (1,412 / 1,397 of 4,400) | 0 mismatching frames, same result hash both sides |
| 6 (3c/6t) | 31.0 / 31.5 | **48.7 / 49.4** | 516 / 488 (1,401 / 1,350) | same |
| 8 (4c/8t) | 28.7 / 29.0 | **48.4 / 49.2** | 531 / 499 (1,442 / 1,337) | same, host at 3D resolution 0.5 |

The 4- and 8-processor pairs ran with ~20 of the 32 processors busy with
other programs; the 6-processor pairs waited for fewer than 10 (a first
try under load: 31.4 / 31.7 before, 34.4 / 34.8 after), so all of them
are slower than a PC of that size on its own; the rollback agent measured
47-48 fps for this case with all 32 processors on a loaded machine. At the
higher frame rate the same 150 ms span more frames, so each misprediction
re-simulates more of them: ~1,400 instead of 400-800 of the match's 4,400
frames. Rollback at RTT 150 stays the heaviest case: 60 fps there needs a
cheaper re-simulation, not more threads. (The latency branch got there: 60.0 fps window
median on 8 processors per game -- docs/ROLLBACK.md section 29.)

### GPU: 3D resolution

(Patch 0027's measurements. Patch 0038 replaced the setting by Internal
resolution, where Lower and Lowest keep the 1280 x 720 display buffers and
the small targets at full size; its own numbers are in [Internal
resolution](#internal-resolution-patch-0038-branch-internal-res).)

A fight frame draws its 3D pass into a 2048 x 1440 target (2.9 M pixels,
3.2 times the 1280 x 720 output) with a 2048 x 1440 depth buffer, a
512 x 512 shadow map (zeta 0xAF0000, sampled with a depth compare -- the
runtime logs it as `[shadow]`), two 128 x 128 targets and the
1280 x 720 output with the HUD. `PS3_RENDER_SCALE` (launcher: Original 1 /
Lower 0.75 / Lowest 0.5) scales all of them; the present scales the result
to the window. Only host pixels change: the game's memory, commands and
state are the same at any scale, so the two PCs of a match may differ
(checked below).

GPU time per fight frame, RTX 3090, D3D12 timestamps around each frame's
command list (`gpu_us`), ~1,000 steady fight frames per run. An idle 3090
clocks down (the same frame then reads 2-4 ms), so the GPU was kept busy by
two other instances at `PS3_RES_SCALE=4`; their work also lengthens some of
our frames' spans, hence the p10 next to the median:

| 3D resolution | GPU ms per frame, p10 (two runs) | median (two runs) | fps |
|---|---|---|---|
| Original (1) | 1.15 / 0.52 | 1.17 / 0.55 | 59.9 |
| Lower (0.75) | 0.41 / 0.41 | 0.46 / 1.03 | 59.9 |
| Lowest (0.5) | 0.29 / 0.30 | 0.35 / 0.37 | 59.8 |
| for scale: `PS3_RES_SCALE=2` / `3` (earlier runs, others' load) | 0.63-0.87 / 1.17 | | |

So on this GPU a frame is ~0.25 ms of fixed work (840 draws, vertex work,
the shadow pass) plus ~0.3 ms that scales with the pixel count; Lowest cuts
the second part to a quarter. By raw throughput a GTX 1050 is ~20 times
slower than a 3090 and integrated graphics 30-90 times, i.e. roughly 10-50 ms
per frame at Original -- that is where Lower and Lowest decide between 60
and 30 fps (an estimate: not measured on such a GPU). Lowest makes the HUD visibly softer (640 x 360 upscaled).

**No "smaller shadows" option.** The shadow map is a 512 x 512 depth-only
pass (0.26 M pixels, 9 % of the 3D pass's pixels), its cost is mostly the
fighters' vertices, which a smaller map does not reduce, and it already
shrinks with the 3D resolution. A separate scale would need per-surface
scales through the surface copies and depth snapshots of the live renderer
for a gain too small to measure here.

### Netplay with different settings on the two PCs

- Lockstep (`--mode1 off --mode2 off`), host at 3D resolution 0.5, joiner
  at 1, RTT 30 ms, 1 % loss, one match: `sync check through frame 4199: 0
  mismatching` on both sides, the same result hash `d0d12f20ce51b8d2`,
  58 fps.
- Rollback (default), host at 0.5, 8 processors each, RTT 150: 0
  mismatching, the same result hash on both sides (the 8-processor row
  above).
- Every rollback pair in the table, before and after: 0 mismatching frames,
  the same result hash on both PCs, no decode errors, no aborts.

## Input latency (patch 0034, branch `latency`)

How long a press takes to reach the screen, measured end to end, and the
part of it that was ours rather than the game's.

### How it is measured

`tools/latency_test.py` boots a direct fight (Lili vs Asuka, stage 20; P2
idle), taps P1's jab (SQUARE) at a random moment every ~1.2 s and reads the
runtime's latency probe (`PS3_LATENCY_LOG=<file>`, patch 0034,
`runtime/platform/lat_log.h`): every step stamped on the
QueryPerformanceCounter clock, the same clock the script's
`perf_counter_ns()` reads when it writes the pad file.

| event | where |
|---|---|
| press | the script writes `PS3_PAD_FILE` |
| E | the pad layer's 1 ms sampler sees the button go down (tap latch, patch 0025) |
| R | a read hands the title the new buttons (cellPadGetData, or netplay's local sample) |
| B | offline: the main thread reads the pads at the top of its frame (`T5_LATE_INPUT`) |
| F | the title asks for a flip: its frame is simulated and drawn; carries watched guest words (`PS3_LATENCY_WATCH`) |
| X | the FIFO walker reached that flip: translated |
| K | a vblank tick completes the flip: the title's next frame starts |
| P | Present() returned for that flip |
| C | the display's vblank clock as DWM keeps it (last vblank, period) |

The reaction: P1's button-hold counter in the fight block (0x1008F01C: 1, 2,
3 ... while held) names the first frame whose fight logic saw the press; the
move flag 0x10090064 (0x80000000 for one frame) names the frame the jab
starts in. Frame dumps around presses (`--frames`, `LD_FRAME_DUMP_GATE`)
show the jab's first pose in exactly that frame (P1's pixels change 7-9 k ->
30 k against the previous frame: runs/vis1). The game's own delay is one
frame between the two (60 of 60 presses).

`to display vblank` is the next vblank of the display after Present() + 0.5 ms
of GPU copy, from the DWM clock -- a minimised test window cannot show the
picture itself. That is when scanout of the new picture begins in borderless
fullscreen or exclusive fullscreen (independent flip). In a normal window DWM
composes the picture and shows it one refresh later: add 16.7 ms to every
"display" number in a window, before and after alike.

### What was ours

- **The present waited for a vblank tick, then for the display.** A
  translated flip waited for the next tick of the game's 59.94 Hz QPC clock
  (~8 ms on average), and the present then waited for the display's own next
  refresh (another ~half a refresh, wandering with the beat between 59.94 Hz
  and the display's rate) -- the "~1.2 frames" of the frame-pacing notes.
- **The pads were read on another thread.** The game's keyread thread reads
  the pads at the vblank, then waits for the frame lock the main thread holds
  and writes its ring after the main thread took this frame's entry: 5-12 %
  of presses (more on a busy PC) came a frame late.

### What changed

| change | switch (default on) | effect |
|---|---|---|
| A flip is presented as soon as the walker has translated it, not at the next vblank tick; the title still sees it complete on the tick, so the game's pace is unchanged | `PS3_PRESENT_AT_XLAT=0` | present queue 7.7-8.5 -> 0.3 ms |
| **Display lock**: on a 59/60 Hz display with vsync, the vblank ticks follow the display's own vblank clock (DWM). The period is the display's (the game runs at 59.94 or 60.00 Hz, like a PS3 on that TV), the phase is set so a tick comes `lead` before a display vblank; `lead` = the 99th percentile of the last 4 s of tick-to-present times + 1.5 ms (`PS3_DISPLAY_MARGIN_MS`), up at once after two late frames, down 1 ms a second. Presents use sync interval 0 on the flip model without tearing: the newest frame is shown at the next refresh, a late one is replaced instead of queueing a frame of delay | `PS3_DISPLAY_LOCK=0`, `PS3_DISPLAY_LEAD_MS=<ms>` | display wait 9.3-10.6 -> 3.7-4.2 ms |
| The pads are read by the main thread at the top of its frame (the netplay take-over, offline) | `T5_LATE_INPUT=0` | no press a frame late |

Other displays keep patch 0031's 59.94 Hz clock (`[pacing] display lock on`
or nothing in the log): slower displays present without vsync, faster ones
(120/144 Hz) show a frame at the next refresh after it is translated (now
right after translation instead of after the next tick), VRR with
`RSX_PRESENT_MODE=tearing` at once. `RSX_TEST_DISPLAY_HZ` (simulated
displays) turns the lock off. The waitable swap chain (max frame latency 1,
flip model) of patch 0005 stays as it was; under the display lock nothing
queues, so the present does not wait on it.

### Results

Medians in ms, 60 presses per run (58-60 used: the press must land in the
fight with P1 idle), two runs each where two numbers are given. "Before" is the
same build with `PS3_PRESENT_AT_XLAT=0 PS3_DISPLAY_LOCK=0 T5_LATE_INPUT=0` (the
old present path and pad thread), online also with the old rollback settings
(`T5_RB_NET_DELAY=2`, no direct-call cut, no early rollback). Window minimised,
display 59.952 Hz, runs under `build/lat/runs/`; "load" = processors other
programs kept busy.

| part | offline before | offline after | 8 processors, before | 8 processors, after | online RTT 0, before | online RTT 0, after | online RTT 150, before | online RTT 150, after |
|---|---|---|---|---|---|---|---|---|
| runs (load) | LB1, LB2 (14, 10) | LA1, LA2 (14, 14) | L8Bb (5) | L8Ab (2) | PB0b (7) | PA0b (5) | PB150 (18) | PA150 (9) |
| sample (press -> 1 ms sampler) | 1.2 / 1.0 | 1.1 / 1.4 | 1.2 | 1.0 | 1.3 | 1.0 | 1.4 | 1.1 |
| to the frame that reads it (online: + input delay) | 8.8 / 10.2 | 6.3 / 8.8 | 8.4 | 5.7 | 40.5 (2 frames) | 23.2 (1 frame) | 38.0 (2) | 38.8 (2) |
| the game's own frame (input read -> move starts) | 16.7 | 16.7 | 16.7 | 16.7 | 16.7 | 16.7 | 16.7 | 16.7 |
| sim + draw of the reacting frame | 6.4 / 6.0 | 6.5 / 6.3 | 5.7 | 5.3 | 7.1 | 6.4 | 9.1 | 6.9 |
| translation | 2.8 / 2.4 | 2.6 / 2.7 | 2.2 | 2.2 | 2.3 | 2.3 | 2.9 | 2.4 |
| present queue (translated -> Present returned) | 7.7 / 8.5 | **0.3 / 0.3** | 9.1 | **0.2** | 7.5 | **0.3** | 4.9 | **0.3** |
| to the display's vblank | 10.6 / 9.3 | **4.2 / 3.7** | 9.6 | **3.3** | 6.1 | **2.9** | 6.3 | **3.8** |
| **total, press -> display (median)** | **54.4 / 54.9** | **38.3 / 39.7** | **53.5** | **34.3** | **81.2** | **53.6** | **82.0** | **71.1** |
| total, mean / p90 | 54.8, 54.0 / 61.7, 60.9 | 38.7, 40.0 / 46.0, 46.0 | 53.3 / 61.3 | 35.1 / 42.9 | 81.3 / 88.0 | 53.1 / 60.7 | 82.7 / 93.0 | 70.9 / 78.0 |
| presses read a frame late (keyread race) | 6 of 58, 4 of 59 | 0 of 59, 0 of 60 | 5 of 60 | 0 of 59 | -- | -- | -- | -- |

So offline a press now reaches the screen ~16 ms (one frame) sooner: ~2.1-2.4
frames from the press to the start of scanout in fullscreen (34-40 ms), of
which the game's own frame and its simulation/draw are ~1.4 frames and our
translation + present + display wait ~0.4 frame (6.2-6.9 ms; was ~1.2 frames,
19-22 ms). For comparison, a PS3 on a CRT/TV: the press waits for the next
vblank (8.3 ms on average), the game's own frame (16.7), and the frame is shown
at the vblank after it was rendered (16.7) -- ~42 ms plus the TV's own
processing. Online at RTT 0 the input delay is now 1 frame instead of 2 (-27.6
ms in total); at RTT 150 it stays 2 frames (-10.9 ms from the present path).

Display cadence over the presses (offline after): 10 and 12 of 3 396
refreshes showed no new frame under 14 processors of other load, 8 of 3 396
on the quiet 8-processor run; before: 4 and 0 (LB1, LB2) -- the lock trades a
few repeated pictures under load (a frame that misses its lead) for the
lower latency; `lead` keeps that near 0.3 %.

Offline fight speed is unchanged: `tools/fight_bench.py` 59.94 fps with the
simulated 50 Hz and 144 Hz displays of patch 0031 (`RSX_TEST_DISPLAY_HZ`, no
lock), the smoke suite's fps checks at 59.8-59.9 with the lock on.

## Internal resolution (patch 0038, branch `internal-res`)

One setting, like an emulator's: **launcher -> Settings -> Internal
resolution**, `PS3_INTERNAL_RES` for the runtime. It replaces the two knobs
of before: `PS3_RES_SCALE` (patch 0010, higher resolutions, environment only)
and `PS3_RENDER_SCALE` (patch 0027, the launcher's "3D resolution: Original /
Lower / Lowest"). Both names still work: they are read as the same setting
(a factor 0.25-4 or an output height), both set multiply, and
`PS3_INTERNAL_RES` wins over them. The launcher turns a saved "3D
resolution" into the new setting (0.75 -> Lower, 0.5 -> Lowest).

| step | `PS3_INTERNAL_RES` | factor | display buffers (HUD, 2D, movies: the picture) | 3D target (guest 2048 x 1440) | shadow map / glow buffers |
|---|---|---|---|---|---|
| Lowest | `lowest` | 0.5 | 1280 x 720 | 1024 x 720 | 512 / 128 |
| Lower | `lower` | 0.75 | 1280 x 720 | 1536 x 1080 | 512 / 128 |
| **Native** (default) | `native` | 1 | 1280 x 720 | 2048 x 1440 | 512 / 128 |
| 1080p | `1080p` | 1.5 | 1920 x 1080 | 3072 x 2160 | 768 / 192 |
| 1440p | `1440p` | 2 | 2560 x 1440 | 4096 x 2880 | 1024 / 256 |
| 4K | `4k` | 3 | 3840 x 2160 | 6144 x 4320 | 1536 / 384 |

`PS3_INTERNAL_RES` also takes a factor or a height (`900` = 1.25x). The log
names the step (`[display] internal resolution 1440p (2x) from
PS3_INTERNAL_RES: display buffers 2560x1440`), so does the window title.
Render targets take about 80 MB of video memory at Native and 0.7 GB at 4K.

**Default: Native.** The GPU's speed is not known before the game draws, and
the window or monitor size alone would pick 1080p-4K on most screens -- 2.3
to 9 times the 3D pixels. That is nothing for the RTX 3090 (below) but a
frame-rate loss on integrated or older graphics, and online both games run at
the slower PC's speed (the lobby also keeps a PC whose last match ran below
40 fps out of ranked). Native is what every player had before and what
emulators default to; the launcher names the step that matches the player's
screen ("Your screen: 2560 x 1440. In fullscreen, 1440p matches it."), so it
is one click.

### How Tekken 5 DR draws a frame

From the draw CSV (`RSX_DRAW_CSV`), surface dumps (`LD_SURF_DUMP`) and the
dumped fragment programs (`LD_HLSL_DUMP`) of the whole smoke suite (boot,
movies, title, menus, options, gallery, save/delete, character select, all
modes, attract demo) and a direct fight on each of the 18 stages:

- a 512 x 512 shadow map (colour 0x0, zeta 0xAF0000, scissor 1,1-511,511),
  sampled with a depth compare (2x2 PCF in the runtime, texel size from the
  texture itself);
- the 3D pass into a 2048 x 1440 target (0x17F0000, zeta 0x2330000): the game
  supersamples. Each stage uses part of it -- 1536 x 1024 up to 2048 x 1440,
  scissor = viewport (stage 17 1792 x 1440, 18 1536 x 1280, 24 and 27
  1536 x 1024, 20/22/25/31/33 the whole target); menus and character select
  likewise;
- on some stages a glow: the 3D target drawn into two 128 x 128 buffers,
  blurred back and forth, added onto the 3D target (stage 20; see [Stage blur
  and glow](#stage-blur-and-glow-patch-0043-branch-stage-blur));
- one draw that filters the 3D target down into the 1280 x 720 display buffer
  (0x0 / 0x3A0000, zeta 0x740000) -- on stages 24, 26, 28 and 34 a soft focus
  of four taps, elsewhere one tap -- then the HUD, text, menus and movie frames
  on top. Reflections (stages 27, 29, 30) are drawn in the 3D pass itself.

What the usual internal-resolution problems would need, and what this game
does: no surface is multisampled (surface AA mode 0 everywhere -- the
supersampling replaces it) and nothing resolves; no 2D blit copies a live
surface (`[res] 2D blit` never appears: its 2D blits are texture uploads);
no fragment program reads the pixel position (WPOS; 343 programs) or uses
derivatives; all primitives are triangle strips and quads (no lines or
points with a pixel width); every surface the game samples is sampled with
normalized coordinates (rectangle textures are normalized by the guest size);
no zeta is shared between passes of different size. (A CPU read of a render
target would see the same at every step: the live renderer never writes
surfaces back to guest memory.)

### What changed

| change | why |
|---|---|
| One parser for the setting (`rsx_internal_res_scale()`: names, factors, heights, the two aliases), used by the renderer, the window title and the log | one runtime path |
| Every surface and zeta carries its own factor. Above native everything scales. **Below native only targets at least as large as the canvas that are not display buffers shrink** (the 3D target); the display buffers, the shadow map and the glow buffers keep the guest size | at Lower/Lowest the HUD, text and menus stay sharp (the old 0.5 drew them at 640 x 360), shadows look the same, and the game's own downsample still filters the smaller 3D pass; the work that costs GPU time still shrinks |
| A zeta takes the factor of the colour target it is bound with (recreated if a pass of another factor binds it -- never happens here, `outgrown` would say so) | depth and colour of a pass must match |
| Viewport = the target's exact host size; scissor scaled with the target's factor | no sub-pixel rounding at 0.75/1.5 |
| **Fix:** below native the scissor gets one host pixel more to the right and below | the game's downsample samples up to the edge of a 1536 x 1280 viewport; at Lowest a host texel is two guest texels wide and the last bilinear tap reached the cleared black next to it: the right column of the picture was 20 % darker, the bottom row 6 % (stage 18: last column 69 vs 86 -> 84.4 vs 86.2 at Native). The extra pixel gets the scene's own continuation |
| Copies between surfaces (NV3089 1:1 and resolve blits) at each surface's factor; different factors use a filtered draw | stays right if a copy goes from a scaled 3D target into a display buffer (unused by Tekken 5 DR) |
| **Present:** a picture larger than the window is filtered down with n x n bilinear taps (an exact box for 2x and 3x) instead of one tap | 4K in a 1280 x 720 window, or 1440p on a 1080p monitor, is supersampling instead of shimmering |
| The window no longer opens at the `PS3_RES_SCALE` size; Display setting and Windows display scaling decide it | internal resolution and window size are separate, as in an emulator |
| Launcher: "Internal resolution" (6 steps, a cost hint each, the step that matches the screen); Display "Borderless fullscreen" now starts the game's own borderless fullscreen (`PS3_FULLSCREEN=1`) instead of restyling the window from outside | with the outside restyle (by the code) Esc closed the game at once and Alt+Enter twice left a framed window as large as the monitor |
| Test hooks `RSX_TEST_CLIENT_SIZE=WxH` (swap chain as if the client area had that size, while the window stays minimised) and `RSX_TEST_BB_SHOT=<file>` (read back what the window shows, after letterbox and scaling) | fullscreen on 1440p/4K/16:10/21:9 monitors checked without taking the screen |

### Checked at every step

Local evidence under `build/res/` (git-ignored; frame dumps of the game stay
local):

- **Fights, all 18 stages (ids 17-34), every step**: a direct fight (Lili vs
  Asuka, 1 round, `PS3_FIXED_TIME`), five consecutive presented frames in the
  intro close-up (+6 s), with the HUD (+24 s) and while P1 attacks (+30 s),
  every live surface at +31 s (`runs/tour/<step>/s<id>/`, overview sheets
  `runs/tour/all_<step>.png`). Looked at: fighters, faces and self-shadows,
  floor shadows, the reflecting floors of 27/29/30, snow (25), fog (34), the
  sun and glow (20, 33), hit sparks, "READY/FIGHT/FINAL ROUND" overlays, the
  VS splash, subtitles. No step showed anything Native does not.
- **HUD and 2D alignment**: the HUD band of each step's frame scaled to
  1280 x 720 against Native's, by phase correlation: 0.00-0.10 px offset at
  every step (stages whose HUD burst caught the same moment: 9-13 per step).
- **Edges**: the last column/row of the picture against Native per stage:
  within +-5.5 % at every step after the fix (Lowest before: -20 %).
- **Movies, logos, notices**: a boot without input for 75 s at every step
  (`runs/tour/<step>/boot/`): notices, logos, the intro movie with its "PRESS
  START" overlay, the title logo.
- **Menus, character select, stage select, practice, attract demo**: the
  smoke suite's quick tests at every step (`smoke/quick_<step>/`), all PASS
  (fps/audio warnings only, from other games on the PC).
- **Logs** of all 108 stage runs + 6 boots: 0 `[surface-fail]`, 0 D3D
  failures, 0 crashes, 0 zeta re-creations, 0 surface re-sizes.
- **Displays** (`runs/disp/`, `RSX_TEST_CLIENT_SIZE` + `RSX_TEST_BB_SHOT`):
  2560 x 1440 at Native (bilinear 2x up), 1440p (1:1, the plain copy), 4K (2x2
  taps down), Lowest; 3840 x 2160 at Native and 4K (1:1); 1920 x 1080 at 1080p
  (1:1) and 1440p (2x2 taps down); 2560 x 1600 at 1440p: 80-pixel bars top and
  bottom; 3440 x 1440: 440-pixel bars left and right. Windows display scaling
  (`PS3_TEST_DPI`): 120 dpi -> 1600 x 900 client, 144 -> 1920 x 1080 (1:1 with
  1080p), 192 and 288 -> 2227 x 1252 (the 95 % / 90 % work-area limit of this
  2560 x 1440 monitor).

### Speed and GPU time

`tools/fight_bench.py` (direct fight Lili vs Asuka on stage 20 -- the whole
2048 x 1440 target and the glow, the heaviest stage per pixel -- P1 pressing
buttons, window fight start +24..42 s), RTX 3090 / Ryzen 9 7950X, window
minimised. Back to back: for each step the base build (main without 0038,
with the old switch that gave that step) and then the new build with
`PS3_INTERNAL_RES`, 4 rounds interleaved, 47 of 48 runs used. The PC was
shared with other agents' games and builds (16-31 of 32 processors busy,
median 29) and the runs went at below-normal priority, muted, partly while
the owner played Tekken 8: **the fps numbers say nothing about the
resolution** (the base build swung 15-60 fps at the same step; the same
load made a 1080p boot crawl at 1-16 fps with the base build as well as the
new one). GPU time per frame (D3D12 timestamps, frame log `gpu_us`) is the
comparison that holds:

| step | base build (main, no 0038) with | GPU ms per frame, p10: base / new | GPU ms, median: base / new | new: GPU time vs Native (p10 / median) | fps, median of 4: base / new (load-bound, see above) |
|---|---|---|---|---|---|
| Lowest | `PS3_RENDER_SCALE=0.5` | 0.28 / 0.31 | 0.31 / 0.34 | 0.82x / 0.72x | 54.1 / 44.9 |
| Lower | `PS3_RENDER_SCALE=0.75` | 0.33 / 0.34 | 0.35 / 0.36 | 0.91x / 0.76x | 40.2 / 44.2 |
| **Native** | -- | 0.36 / 0.38 | 0.39 / 0.48 | 1.00x / 1.00x | 55.4 / 35.4 |
| 1080p | `PS3_RES_SCALE=1.5` | 0.46 / 0.48 | 0.76 / 0.80 | 1.28x / 1.66x | 32.5 / 41.7 |
| 1440p | `PS3_RES_SCALE=2` | 0.62 / 0.65 | 0.92 / 0.95 | 1.73x / 1.99x | 43.3 / 45.0 |
| 4K | `PS3_RES_SCALE=3` | 1.18 / 1.13 | 1.84 / 1.80 | 3.00x / 3.74x | 53.4 / 41.4 |

- **Cost of each step on this GPU**: 4K takes about 3x Native's GPU time,
  1.1-1.8 ms of a 16.7 ms frame; 1440p ~1.7x, 1080p ~1.3x. A frame is a fixed
  part (840 draws, vertex work, the shadow pass) plus a part that grows with
  the pixels, which is why 9x the pixels cost 3x here; on a GPU 20-50 times
  slower (integrated graphics, a GTX 1050) the pixel part dominates and the
  steps cost close to their pixel ratio (2.25x / 4x / 9x) -- an estimate, not
  measured on such a GPU.
- **Cost of the change**: at the same step the new build needs the same GPU
  time as the old switches within the run-to-run spread (+0.01-0.03 ms at
  Native and below, where the HUD/display buffers now stay at 1280 x 720;
  above native both draw the same pixels).
- **Lowest / Lower** cut the 3D pass to 25 % / 56 % of its pixels. On the
  3090 that is 0.82x / 0.91x of Native's GPU time (the fixed part dominates);
  the old 0.5 drew the HUD at 640 x 360 as well and saved 0.03 ms more.
- One run of the 48 (1080p, new build, during the owner's game) crawled at
  0.4 fps from the logos on and never reached the fight. The same load and
  priority gave 1-16 fps boots with the base build too (two base / new boot
  pairs back to back: base 0.9-16 fps, new 8.9-52 fps); the other three
  1080p bench runs and all 18 tour runs at 1080p completed.
- Earlier, quieter tour runs (normal priority, GPU busy with other games):
  Native 0.3-0.5 ms, Lowest 0.25-0.35 ms, 4K 1.0-2.3 ms per fight frame across
  the 18 stages.
- The smoke suite reads back one frame per second for its checks; at 4K that
  is a 33 MB readback and costs about 10 fps in its menus (title 49 fps at 4K,
  57-58 at Native/Lowest under similar load), which is why its menu fps
  warnings rise with the step. A real session does no readbacks.

### Online with different settings on the two PCs

Only host pixels change, so the two players may choose different steps:

- Rollback (default), host **4K** vs joiner **Lowest**, RTT 50 ms +-5, 3 %
  loss, one match of two rounds (`tools/rollback_net_test.py --fight
  26,33,20,2 --env1 PS3_INTERNAL_RES=4k --env2 PS3_INTERNAL_RES=lowest`):
  `sync through frame 4199: 0 mismatching` on both sides, the same result
  hash `23f0ad06f479ba2f`, 112 / 423 rollbacks (203 / 887 frames
  re-simulated). Again on the build rebased onto main with patch 0035: 0
  mismatching, hash `dcf764875296aa5f` on both sides, 148 / 385 rollbacks
  (361 / 1,428 frames re-simulated). (28-35 fps: the PC ran 12 other games
  and a build, the pair at below-normal priority.)
- Lockstep, host **1440p** vs joiner **Lower**, RTT 30 ms, 1 % loss: 0
  mismatching, the same result hash `93f6b16c9bdd829d` on both sides.

## Stage blur and glow (patch 0043, branch `stage-blur`)

Player report: "Some stages like Ominous Mist have a 'blur' effect on them
which is especially bad when playing with a higher internal resolution. It'd
be nice if we could disable this." Two things came of it: the blur now looks
at every internal resolution as it does at Native (the fix), and **launcher
-> Settings -> Stage blur / glow: On (default) / Off** turns the stages' blur
and glow off (`PS3_STAGE_BLUR=0`).

### What the effect is

Found with draw CSVs, the dumped fragment programs and frame-exact surface
dumps of every stage (ids 17-34; intro and fight). Five stages filter the
picture after the 3D pass; the others, the HUD, the menus and the movies do not:

| stage | effect | draws |
|---|---|---|
| 34 (the misty swamp with the willows; by its look the player's "Ominous Mist"), 24, 26, 28 | soft focus | the downsample of the 3D target (2048 x 1440) into the display buffer reads it four times: a centre tap and three taps 2 guest texels around it (a triangle; the offsets come from vertex constants, in guest texels), weighted 1/16 for the centre and 5/16 for each of the others on stage 34, then a colour curve. The stage scenes behind the title screen and practice mode use the same kind of program |
| 20 (the scrapyard) | glow around the sun | the 3D target averaged with four taps into a 128 x 128 buffer, twelve passes back and forth between two 128 x 128 buffers with four diagonal taps each (a Kawase blur, offsets growing per pass), the result blended onto the 3D target |

The runtime calls such a draw a **filter kernel**: a fragment program that
samples a render-target surface two or more times on one texture unit
(`rsx_fp_texture_tap_mask`). Every other read of a render target in this game
is a single tap (the plain downsample of the other 13 stages, stage 33's heat
haze, which reads the 3D target once at an offset taken from a normal map).

### Why it looked worse above Native

The kernels' offsets are guest texels, and they rely on the bilinear filter:
at Native each tap averages a 2 x 2 texel footprint, so taps 2 texels apart
blend into one soft picture. Patch 0038 scales the render targets, and the
offsets stay where they are in texture space (normalised coordinates, as they
should), but each tap's footprint shrinks with the host texel: at 4K a guest
texel is 3 x 3 host texels, the footprint a third as wide, and the four taps
no longer meet. The picture becomes three or four sharp copies of every edge,
1.25 Native pixels apart -- 3.8 pixels on a 4K screen (1080p 1.9, 1440p 2.5):
a doubled outline on branches, hair and every other edge of the 3D scene. The
glow's Kawase passes, which put each tap on a texel corner, skip host texels
at 1440p and 4K: its buffers came out banded and blotchy instead of smooth.
Not a wrong size or a wrong offset -- the same kernel with too little filter
under each tap.

### The fix

A filter kernel on a scaled surface (above Native) samples a **guest-size
view** of it: the surface box-filtered to its guest size (each guest texel the
area-weighted mean of the host texels it covers -- exact for 1.5x and 3x as
well as 2x), made again only when the surface was written since
(`ld_guest_view_srv`: one extra 3-vertex draw before the kernel's draw records
its state, like the scaled copies of 0038). The taps then cover what they
cover at Native, on a supersampled picture. Single-tap reads keep the full
internal resolution, so every other stage (and the HUD of these five) stays as
sharp as before; below Native nothing changes. The log names every kernel
once: `[stage-blur] filter pso ...: unit 0 reads 0x17F0000 2048x1440 (x3) into
0x0 1280x720: guest-size view`.

### The switch

`PS3_STAGE_BLUR=0` (also `off`, `false`, `no`; the launcher's Off): every tap
of a filter kernel reads the kernel's centre -- the tap nearest the taps' mean
when it is less than half the kernel's radius away (the soft-focus kernel's
centre tap), else the mean (a symmetric kernel). This is an HLSL post-pass on
the decompiled program (`rsx_fp_apply_single_tap`, part of the PSO identity),
so the weights and the colour curve stay and the picture keeps its colours,
only sharp. A draw that blends a **glow buffer** (a surface last drawn by a
filter kernel and smaller than the canvas) onto a full-size target is not
drawn: the sun has no glow. The log says `[display] stage blur/glow: off
(PS3_STAGE_BLUR)` and names the first skipped glow composites. HUD, menus,
movies and the other 13 stages draw exactly as with On.

### Checked

Frame-exact comparisons come from **lockstep pairs** (`tools/rollback_net_test.py
--mode1 off --mode2 off --fight lil,ask,<stage>,1` with `T5_NET_SHOT=300,900,1500`
and `LD_SURF_DUMP`): the two games run the same game frames, so the host at
Native and the joiner at another step (or with Off) dump every surface of the
same frame. Two single offline runs do not show the same picture at the same
fight frame, even with `T5_DF_SHOT=+n` (n frames after FIGHT START): the
camera angle comes from random numbers that depend on timing. Hit sparks and
splashes can differ even within a pair (they are not part of the state the
pair keeps equal), so the comparisons below use idle fighters or leave them out. Local evidence under `build/blur/`
(git-ignored).

"Detail" below is the mean gradient of the 3D picture under the HUD band at the
step's own output size, relative to the Native picture of the same frame
scaled up bilinearly: 1.0 = looks like Native; ghost copies of edges raise it.
Three shots per pair (intro, fight), ranges over the shots:

| stage | step | before (main) | after (0043) |
|---|---|---|---|
| 34 | 1080p | 1.16-1.31 | 1.01-1.06 |
| 34 | 1440p | 1.24-1.45 | 1.07-1.15 |
| 34 | 4K | 1.28-1.53 | 1.03-1.05 |
| 24 | 1080p | 1.17-1.28 | 1.05-1.07 |
| 24 | 1440p | 1.23-1.36 | 1.09-1.13 |
| 24 | 4K | 1.26-1.47 | 1.04-1.06 |
| 26 | 1440p | 1.17-1.29 | 1.10-1.17 |
| 26 | 4K | 1.19-1.36 | 1.05-1.08 |
| 28 | 1440p | 1.42-1.54 | 1.21-1.25 |
| 28 | 4K | 1.42-1.57 | 1.11-1.15 |

Stage 28 keeps more of its own detail through its kernel. Stage 20's glow
buffers, scaled to 128 x 128 and compared with Native's of the same frame
(fighters idle, so no hit sparks differ): 4K before a mean difference of
0.27-0.35 levels, max 9-13, after 0.03-0.05, max 1-2; 1440p before 0.18, max 6,
after 0.24-0.27, max 3 (3 % dimmer on average: the box view of a supersampled
picture against Native's point samples, under a blend that multiplies colour by
alpha); the roughness of the buffer before 1.2-2.1x Native's, after 1.0-1.1x.
To the eye: the doubled branch and hair outlines on stage 34 at 4K are gone
and the soft focus looks like Native's; the glow's banding is gone.

Off: the five stages are sharp (detail Off/On on stage 34: 1.30-1.43 at
Native, 1.65-2.07 at 4K), the colours unchanged, stage 20 without the sun's
glow. Every stage was run On against Off (lockstep pairs, fighters idle, at
Native and at 4K): all 18 render correctly with Off and the HUD is the same;
on the 13 stages without a filter the runtime logs no kernel and draws
exactly as with On (what still differs between the two pictures are the
stages' own animated textures and particles -- waterfalls, fire, steam --
which differ between any two games). Smoke suite: quick PASS at Native (On);
at 4K boot, practice and arcade PASS with On and with Off. (A whole quick run
at 4K with Off, next to 19 other games, missed five of its frame shots --
33 MB readbacks timing out -- and failed on that; the frames it got were
right, and the tests passed again on a quieter PC.)

**Cost:** one box pass per filtered surface and frame (stage 34 at 4K:
6144 x 4320 -> 2048 x 1440, nine loads per guest texel). GPU time per fight
frame (frame log `gpu_us`, median of two runs each, the GPU shared with other
agents' games): stage 34 at 4K 1.80 ms before, 1.43 after, 2.47 Off; stage 20
at 4K 2.11 / 1.71 / 1.83; stage 34 at Native 0.67 / 0.43 -- within the spread
of these runs, nothing measurable.

**Off by default (1.1.4, the owner's call).** The launcher's default is Off
(`PS3_STAGE_BLUR=0`); a launcher.json of 1.1.3 or older, which stores every
default and so says "on", is set to Off once (`settings_version` 1), and On
chosen in Settings stays from then on. The runtime without the variable still
draws On. Cost on this PC's integrated Radeon (stage 20, the glow's blur passes;
two rounds each, the same runs as [1.1.4: Auto by default on integrated
graphics](#114-auto-by-default-on-integrated-graphics-and-the-processors-clock-branch-igpu-114)):
4K 23.3 / 23.6 ms of GPU a frame On, 20.6 / 21.6 Off, 37.4 / 35.5 fps against
40.6 / 38.5; Auto (1080p) 6.7 / 6.5 against 5.7 / 5.5 ms, ~60 fps either way.

**Online:** host pixels only -- the patch reads no guest memory and changes no
command, so the two players may choose differently. Rollback pairs (the online
default, `tools/rollback_net_test.py --mode1 default --mode2 default`) with one
side Off, 7 matches of two rounds: stage 34 Native On vs Native Off at RTT 50 ms
/ 3 % loss (2 matches, 850 / 498 rollbacks), stage 20 4K On vs 1440p Off at
RTT 150 ms / 3 % (2 matches, 829 / 505), stages 24, 26 and 28 4K Off vs Native
On at RTT 100 ms / 2 % (3 matches, 482 / 532): 0 mismatching frames and the
same result hash on both sides in every match. All 70 lockstep pair runs above
(Native against 1080p / 1440p / 4K, On against Off): 0 mismatching frames. (The
PC ran 10-19 other games during these runs, at 16-23 fps for the pairs.)

### The dark bottom row and right column (patch 0106, 1.2.0)

With Stage blur / glow On, every soft-focus stage -- Moonlit Wilderness (stage 5) as well as the four above --
had a dark last row (about a third as bright) and a darker last column: the 3D pass draws into part of the
2048 x 1440 target, the rest stays black, and the kernel's taps 2 guest texels past the last drawn row/column
read that black. A filter kernel now reads such a target through the guest-size view (at Native too) with the
undrawn margin filled by the last drawn row/column (`ld_kernel_edge`; `RSX_KERNEL_EDGE=0` = before). Details
and measurements: [MOONLIT_WILDERNESS.md](MOONLIT_WILDERNESS.md).

### Hit effects: the EWGF's lightning (GitHub #12, 1.1.5)

Player report (#12, PlusUltraVEN: i3-3240, GeForce GT 730 4 GB = feature
level 11_0, resource binding tier 1; Lowest 0.5x, Stage blur / glow Off): "the
electricity effect for the EWGF isn't visible. I'm not sure if this applies to
other hit effects as well".

**How it was checked.** Kazuya (P1) against Heihachi on stage 20, offline, the
input scripted per frame (`T5_DF_SCRIPT`: walk forward, then f, n, d, d/f+2
with 2 on the same frame as d/f -- the Electric -- or one frame later -- the
plain Wind God Fist), P2 standing (it blocks) or walking forward (it is hit),
the training overlay's frame data to tell the two apart (`T5_TRAINING_ALL=1`:
EWGF +5 on block / +26 on hit, WGF -10 / +29, both i11), one picture per attempt
9-20 frames after the 2 (`T5_DF_SHOT`, attempts every 150 frames, so the same
offset can be shown for both moves) and a draw CSV of those frames
(`RSX_DRAW_CSV` gated on the shot). Builds of integration-115; local evidence
under `build/int115/d-runs/` (git-ignored).

**What the game draws.** The EWGF has its own effect from 9 frames after the
2 (before the fist lands) for more than 10 frames: blue lightning around the
fist and the opponent (about ten additive, textured triangle strips a frame:
a 64 x 64 DXT5 texture times the vertex colour, blended source alpha + one,
straight onto the 3D target) and a blue-white flash on both fighters (the
lighting); the orange hit spark of both moves comes on top when it hits. The
plain WGF has the hit spark and a few arcs a little later. Every one of these
draws is executed (CSV outcome `execute`), and the pictures show it with Stage
blur / glow On and Off and at Lowest (0.5x) alike, on the RTX 3090 and on the
integrated Radeon (Lowest, Off: the same pictures frame for frame, the
scripted runs being identical): the glow composite that Off
leaves out is stage 20's sun glow (the 3D pass into two 128 x 128 buffers,
blurred, added back), drawn every frame whether anything hits or not, not part
of the effect.

**Other hit effects.** The renderer counts every draw it does not execute
(`[live-draw] ... drop{fetch degen prim alloc pso ring surface}`): over the
test matches of the last weeks (hundreds of fights, every fighter, both sides
mashing) everything stays at 0 except `prim`, a draw whose primitive type has
no topology here (points, lines, quad strips, polygons), one or two in a whole
game -- and only in games that re-simulate frames: each of the 59 logs with
`prim` above 0 is a rollback pair or the rollback test mode; an offline fight
of 9,000 frames with both sides mashing (Lili vs Dragunov, the pairing of one
of them) has none. So no hit effect is missing that way; the two draws look
like something a rollback leaves behind, not an effect. Patch 0076 names them
when they come (`[live-draw] primitive N (...) not drawn ...: frame, vertices,
fragment program, texture 0`, the first three per type), for a later look.

**Not reproduced.** The EWGF's lightning renders here at the player's settings.
The one thing these runs do not cover is his graphics card (Fermi/Kepler GT 730
at feature level 11_0 with resource binding tier 1; no such card here). The
next step needs the player: a screenshot or a short video of an EWGF in
Practice (offline, so rollback cannot skip frames) and that game's log.

## Laptops, handhelds and 8-core APUs (patch 0047, branch `laptop-perf`)

Two player reports: an HP Omen 15 (2017, i7-7700HQ, GTX 1050/1060 with
Optimus) where "the game goes faster but then goes slow", and a Zen 4 APU
(8 cores / 16 threads, Radeon 780M; first thought a handheld, then a mini PC
at 65 W) at 40-52 fps in fights at 720p, 1080p and 4K alike, menus at 60.
The game's speed is its frame rate (one game frame per vblank, like the
PS3), so both are frames that miss their vblank: the CPU side of a frame
(the game, then the render translation) took longer than 16.7 ms. On a
laptop that happens when heat or the power limit lowers the clock after a
few minutes; on an APU the CPU and the graphics share one power budget; on
8 cores with SMT a busy-waiting thread on the sibling of the main thread or
the walker slows the frame's critical path. In every case the waste around
the game is what to cut: the game's own work stays what it is.

### Where the CPU went

`tools/fight_bench.py` now prints, per thread, the share of one processor,
the CPU time per frame and the context switches per second (a thread that
wakes thousands of times a second keeps its core out of its sleep states;
`--json` has every number, `--polite` mutes the game and starts it at
below-normal priority; a kill-on-close job ends the game if the bench is
killed). Fight Lili vs Asuka on stage 20, P1 pressing buttons. Before patch
0047, all 32 logical processors (spin mode for sub-ms sleeps), 3.1
processors for the game:

| thread | share of one processor | context switches/s | what it was doing |
|---|---|---|---|
| main | 75 % | 11,300 | the game's frame (~5-8 ms), then polling the flip: `while (cellGcmGetFlipStatus()) usleep(100)` (0x34BA30), each usleep a SwitchToThread spin from 12 processors up |
| sound core (`spu`) | 58-66 % | 1,300-2,300 | the SPU sound DSP, 187.5 ticks a second: real work |
| SPURS job threads (11) | 57 % | 3,500 | skinning: ~8 ms of work a frame, ~10 ms with 11 threads |
| vertex-fetch workers (3) | 54 % (with driver threads) | 3,600 | ~2 ms of work a frame, the rest 2,000 `PAUSE`s after every job |
| ticker | 27 % | 850 | vblank clock + render translation (~3-4 ms a frame) + present, and a poll through the last millisecond before every tick |
| pad sampler | 7-9 % | 1,100-1,500 | the 1 ms sampler (with a scripted pad file: a file open per sample; a real pad costs 1-3 %) |
| audio mixer | 1 % | 1,850 | a 250 us timer poll between blocks (20 wake-ups per 5.33 ms block) |

The D3D12 driver is not where it goes: the walker's own CPU time per frame
(frame log `fifo_cpu_us`, thread cycles) was 4.0-4.2 ms rendering on this
PC's integrated Radeon (RDNA2, the 780M's driver family) and 4.0-4.05 ms on
the RTX 3090 (paired runs on the two CCDs, halves swapped); the iGPU's GPU
time was 2.8 ms a frame at Native. Nor the GPU: the same fps at 720p and 4K,
and `[slow-frames]` (below) names the GPU only when the CPU waits for its
fences.

### What changed

| change | for whom | switch |
|---|---|---|
| **The flip wait without the poll**: a usleep under 1 ms right after `cellGcmGetFlipStatus` said WAITING waits for the status to change (WaitOnAddress, woken by the vblank's flip completion), at most 20 ms -- one wake-up a frame instead of 50-100 timer wake-ups, or instead of a processor spinning all frame; the frame starts a few microseconds after its flip instead of up to one poll later. The rollback netcode keeps the plain poll on the main thread (its early rollback looks at the network between two polls: `cellGcm_flip_poll_plain`) | everyone | `PS3_FLIP_WAIT=0` |
| Vblank ticker: a high-resolution waitable timer to the microsecond next to the FIFO kick event; it used to wait whole milliseconds (up to 1 ms late) and then poll the last millisecond (FIFO walk + GCM pump + message pump per round); now it polls the last 250 us, none with power saving. Two `getenv` per loop round went too | everyone | `PS3_TICKER_SPIN_US=n` |
| Audio mixer sleeps until its next block is due; it polls every 250 us only while it waits for a block the game writes late (as before) | everyone | -- |
| Sub-ms sleeps spin (SwitchToThread) only from **24** logical processors up (was 12); 3 vertex workers with 2,000 `PAUSE`s also only from 24, one worker with 300 below (was 3 from 12, 2 from 8: on 16 logical processors two workers cost 0.33-0.37 of a processor and 4,400 wake-ups a second, one 0.19, the walk took the same 3.0-3.6 ms). 8 cores with SMT -- the common gaming CPU -- no longer spin on the siblings of the walker and the main thread | 8-23 logical processors | `PS3_SCHED_SUBMS`, `RSX_VERTEX_THREADS`, `RSX_VERTEX_SPIN` |
| The frame-latency wait before a vsync'd present never runs past the game's next vblank tick (was: up to 20 ms on the ticker, i.e. on the game's clock) | displays that are not 59/60 Hz, VSync on | -- |
| **Power saving** (`PS3_LAPTOP`, launcher **Settings -> Power saving: Auto / On / Off**): sub-ms sleeps on the timer, no ticker poll, one vertex worker with the short spin, at most 6 SPURS job threads, background threads (audio device, PSO writer ...) on EcoQoS. The game, its 60 fps, the 1 ms pad sampling and the tap latch are unchanged | Auto: a battery (laptop, handheld), battery saver or the Power saver plan on, a mobile processor by name (Ryzen ...U/H/HS/HX, Ryzen Z1/Z2/AI, Core ...U/H/HQ/HX/P/Y/G7, Core Ultra, N100 ...), or the renderer on integrated graphics (D3D12 UMA: an APU, whose CPU and GPU share one power budget) | `PS3_LAPTOP=1/0/auto` |
| Display lock (patch 0034): every DWM sample is checked, not only the once-a-second one; a period outside 59.3-60.7 Hz or no clock three samples in a row turns the lock off at once (it used to follow a bad period for up to a second); three such drops in 30 s keep it off for a minute; the tick period is never shorter than 1/60 s | 59/60 Hz displays | `PS3_DISPLAY_LOCK=0` |
| Diagnostics: `[sched] power saving on/off (why)`, `[power]` (AC/battery, plan, processor clock limit), `[gpu] adapter: ... integrated/dedicated`, `[gpu] display: ...` (which adapter drives the window's screen: a laptop with two GPUs copies every frame across, "hybrid present"), every 30 s with slow frames a `[slow-frames]` line (below); the window title says "power saving" | everyone | `PS3_SLOW_FRAMES=0` |

The game never runs faster than 60: its clock is the ticker's (59.94 Hz, or
a 59/60 Hz display's own with the display lock); after a stall the ticker
fires each missed vblank once, which can only lose game time, and the
`[slow-frames]` line reports the clock's rate over the window (`vblank clock
59.94 Hz`, flagged above 60.05). "Faster, then slow" on a laptop is a game
that ran at 60 and then lost frames to heat or the power limit.

On a "59 Hz" display with the display lock, `N of M frames late for their
vblank` counts frames whose release-to-present took longer than the lock's
lead; with the lead at its maximum (16.48 ms) every frame over 16.5 ms is
"late", even one that still makes the next vblank tick. Nearly all frames
late (2,485 of 2,495 in the APU log) is the symptom of a CPU-bound frame,
not a cause: the lock costs no throughput (the guest's flip completes on the
first tick after its translation, with or without it).

### `[slow-frames]`

    [slow-frames] last 30 s: 1381 frames, 495 slow (over 20.9 ms): CPU 479 (game 401, render
    translation 25, vblank thread late 53), GPU 0, present 16; median per frame: game 7.4 ms,
    translation 0.3, GPU wait 0.0, present 0.4; worst 250.1 ms (CPU, game); vblank clock 59.95 Hz |
    on AC power (no battery: a desktop PC), power plan "Ausbalanciert", processor clock limit 4501 of 4501 MHz

A frame is slow when it was shown more than 1.25 vblanks after the one
before. Its reason is what took its time: **CPU, game** (the game's frame
from its release by the vblank to its flip request: game logic, skinning,
command building), **CPU, render translation** (flip request -> the walker
reached the flip), **CPU, vblank thread late** (the tick that released the
frame came more than 2 ms late: the ticker got no processor), **GPU** (the
CPU waited for GPU fences for 30 % of the frame or more) or **present**
(the present call, including the frame-latency wait, took 4 ms or more: a
display path through another GPU, a compositor). The power part is read
each time, so heat or a battery that lowers the clock limit shows up next
to the slow frames. Every 5 minutes without slow frames there is a quiet
line. "Report a problem" puts the last few of these lines, the power
source, plan and power mode, the processor clock limit and Windows' thermal
zone temperatures (where the PC has a sensor Windows reads) into
`system.txt`.

### Two GPUs

Checked on this PC, whose screen hangs off the RTX 3090 and which also has
the 7950X's integrated Radeon: `RSX_ADAPTER=radeon` renders on the iGPU and
every frame is copied to the other GPU for the screen, the hybrid present of
an Optimus laptop the other way round. The log says `[gpu] adapter: AMD
Radeon(TM) Graphics (... integrated) -- RSX_ADAPTER`, `[sched] power saving
on (integrated graphics (AMD Radeon(TM) Graphics) share the processor's
power budget)`, `[gpu] display: the window's screen is driven by NVIDIA
GeForce RTX 3090, the game renders on AMD Radeon(TM) Graphics -- every frame
is copied between the two GPUs`; the display lock stayed on (the DWM clock
is the screen's), present median 0.4 ms, no slow frame classed GPU or
present beyond the load's. The exports `NvOptimusEnablement` /
`AmdPowerXpressRequestHighPerformance` and the high-performance adapter
choice are unchanged; the per-app choice in Windows' Graphics settings still
wins over both.

### Results

Paired runs: two games at the same time on the two CCDs of this PC (logical
processors 0-15 and 16-31, 8 cores with SMT each -- the APU's layout), the
halves swapped for the second round, `tools/fight_bench.py --polite`
(muted, below-normal priority), window fight start +24..42 s. Other agents'
games kept 20-30 of the 32 processors busy all the time, so fps below 60 is
the load's; CPU time and wake-ups per frame are the comparison that holds.
"Before" is the series to 0042 (main 932b1c9), "default" this patch with
power saving off (what a desktop gets), "power saving" with it on.

| logical processors | build | fps | frames > 17.5 ms per 1000 | p99 ms | game CPU (processors) | CPU ms per frame | context switches/s | other load |
|---|---|---|---|---|---|---|---|---|
| 16 (8c/16t) | before | 59.93 | 197 | 19.1 | 3.14 | 52.4 | 13,187 | 19.7 |
| 16 | **default** | 59.96 | 198 | 19.1 | **2.21** | **36.8** | 8,260 | 20.5 |
| 16 | before | 59.37 | 275 | 25.3 | 3.17 | 53.5 | 17,172 | 22.4 |
| 16 | **power saving** | 59.64 | 258 | 20.5 | **2.30** | **38.7** | 8,302 | 23.2 |
| 16, more load | before / default (an earlier build with 2 vertex workers) | 54.1 / **59.3** | 451 / 303 | 28.5 / 26.8 | 2.91 / 2.53 | 53.7 / 42.7 | 19,071 / 11,581 | 25 |
| 4 (2c/4t) | before / power saving | 26.3 / 29.6 | 999 / 996 | 67.4 / 54.0 | 1.58 / 1.64 | 60.2 / 55.8 | 11,260 / 8,029 | 29.7 |
| 4 (2c/4t) | default / power saving | 28.9 / 29.0 | 979 / 981 | 74 / 100 | **1.59 / 1.57** | 55.7 / 54.0 | 8,388 / 8,160 | 29.5 |

On 16 logical processors the game needs 30 % less CPU for the same 60 fps:
the main thread 94 % of a processor (3,700 wake-ups a second) -> 42 % (530),
the vertex workers 60 % (three) -> 18 % (one), the walk the same 3.2-3.7 ms
(`fifo_cpu_us`). On 4 threads -- the "4-core laptop" stand-in -- the game
used 1.57-1.64 of its 4 processors (39-41 %) with power saving off or on,
the frame rate set by the 30 other busy processors; below 8 logical
processors the defaults of patch 0027 already avoided spinning, so there
power saving only saves wake-ups (8,400 -> 8,200 a second) and the patch's
general part the rest (11,300 -> 8,400).

**Input latency** (`tools/latency_test.py --polite`, 30 jab presses each,
before and default side by side on the two halves, swapped): median press ->
display vblank 47.9 -> 43.3 ms (29.5 processors busy) and 38.9 -> 38.4 ms (22
busy); refreshes without a new frame 274 -> 177 and 9 -> 9 of ~1,680. The
flip now releases the main thread a few microseconds after the vblank
instead of after the next poll.

**Online.** Power saving is timing only, so the two PCs of a match may
differ: rollback (default settings, RTT 50 +-5 ms, 3 % loss, host with power
saving, joiner without, 8 logical processors each), one match of two rounds:
sync through frame 4199 0 mismatching on both sides, the same result hash
`02f57cf40b7058e3`, 56 / 525 rollbacks (84 / 2,359 frames re-simulated),
no decode error or abort. Lockstep (RTT 30 ms, 1 % loss, host without,
joiner with): 0 mismatching, the same hash `56c3b7de99c1dee9`.

Not tried: a real laptop, handheld or APU (this PC has none), the game's
fps at such a CPU's own clocks, a battery, a thermal sensor (Windows reports
none here; `system.txt` then says so).

## GPU time on integrated graphics (patch 0051, branch `igpu-perf`)

The 780M player (Zen 4 APU, 65 W mini PC) stayed slower than RPCS3 at 1080p
and 4K after the CPU pass (patch 0047). On an APU the graphics share the
processor's memory, so what costs memory bandwidth and shader time on the GPU
also costs the CPU. This pass measures where the GPU time of a fight goes and
makes the expensive parts cheaper without changing the picture.

### Measuring: GPU time per pass

`RSX_GPU_PASSES=1` puts a GPU timestamp at every boundary of GPU work in a
command list -- a draw pass (render target and zeta bound), a clear, a copy,
the depth snapshot of the shadow map, the stage filter's guest-size view, the
present -- labelled with what starts there, and every 600 frames prints

    [gpu-pass] 600 frames, 21.66 ms GPU per frame in 1.0 lists; per frame: | pass 0x017F0000
    6144x4320 rgba8 z 0x02330000: 15.92 ms (3.0x, 599 draws) | guest view 0x017F0000 2048x1440
    rgba8: 2.42 ms (1.0x) | pass 0x003A0000 3840x2160 rgba8 z 0x00740000: 1.20 ms ...

(no CPU wait: the results are read once their fence has passed; off by
default). Measured on this PC's integrated graphics -- the Ryzen 9 7950X's
Radeon (RDNA2, 2 compute units, the 780M's driver family and memory model,
about a sixth of a 780M's shader throughput) with `RSX_ADAPTER=radeon`, while
the screen hangs off the RTX 3090 -- in a direct fight (Lili vs Asuka, P1
pressing buttons, `tools/fight_bench.py --polite`), the last two 600-frame
windows after FIGHT START. The GPU's own clock moves with its temperature and
the load of the PC (16-31 of 32 processors busy with other agents' games), so
the unchanged 3D pass varies by ~10 % between runs; the column in brackets is
everything but the 3D pass, which is what changed.

Where it went before (ms of GPU per frame):

| stage | step | whole frame | 3D pass (2048 x 1440 x scale^2) | guest-size view (0043) | display buffers (downsample + HUD) | present to a 1280 x 720 window | shadow map + its depth snapshot | glow (stage 20) |
|---|---|---|---|---|---|---|---|---|
| 20 | Native | 2.42 | 1.81 | -- | 0.29 | 0.13 | 0.06 | 0.09 |
| 20 | 1080p | 6.98 | 3.98 | 1.36 | 0.62 | 0.47 | 0.13 | 0.31 |
| 20 | 1440p | 10.13 | 6.58 | 1.43 | 0.99 | 0.43 | 0.23 | 0.36 |
| 20 | 4K | 25.05 | 14.67 | 4.44 | 2.74 | 1.84 | 0.43 | 0.74 |
| 34 | 1080p | 6.60 | 3.99 | 1.26 | 0.68 | 0.43 | 0.13 | -- |
| 34 | 4K | 24.32 | 14.88 | 4.67 | 2.41 | 1.68 | 0.49 | -- |
| 27 | 4K | 21.44 | 18.20 | -- | 1.11 | 1.48 | 0.47 | -- |

- **The 3D pass is 60-85 % of every frame**: the game's own shading of its
  supersampled 2048 x 1440 picture (600 draws), times the scale squared. It is
  what Internal resolution buys; nothing outside the game's shaders makes it
  cheaper without drawing fewer pixels.
- **The guest-size view of patch 0043** (the stage blur and glow kernels read
  the scaled 3D target box-filtered to the PS3's size) was the next item: 19-20 %
  of a 1080p-4K frame on the blur and glow stages. Its loop with per-texel
  bounds and weights was shader-bound, not bandwidth-bound.
- **The present** filters a picture larger than the window with n x n taps
  (patch 0038): 1.5-1.8 ms at 4K into a 1280 x 720 window.
- Small: the shadow map pass and the compute copy of its depth (0.06 ms at
  Native, 0.4-0.5 ms at 4K, where the map is 1536 x 1536), the glow buffers,
  clears (fast clears, 0.01-0.1 ms). The display-buffer passes (the game's
  downsample of the 3D picture plus 14-17 HUD draws) cost their pixels; the HUD's
  overdraw is a few draws. Not there at all in a fight: feedback copies (a draw
  sampling its own target), texture uploads, surface copies.
- Formats: every target of a fight is RGBA8 (no FP16 target is drawn), depth is
  `D32_FLOAT_S8X24` -- on AMD a 32-bit depth plane and a separate stencil plane,
  so a narrower format would save nothing there.

### What changed

| change | picture | switch |
|---|---|---|
| Guest-size view: its own unrolled path per Internal resolution step instead of the loop -- 1.5x (1080p): the loop's 2 x 2 texels and weights in the loop's order; 2x, 3x, 4x: the whole host texels unrolled (bit-identical everywhere), or on AMD pairs of texels with one bilinear tap halfway between their centres: 2x one tap instead of 4, 3x four taps weighted 4:2:2:1 instead of 9, 4x four instead of 16 | identical: max difference 0 on AMD and NVIDIA (below) | `RSX_GVIEW_FAST=0` (the loop) / `1` (unrolled) / `2` (pairs) |
| Present at an exact integer ratio (4K or 1440p internal in a window or screen of a half or a third): the same pairs on AMD -- 2x one tap instead of 4, 3x four instead of 9, 4x four instead of 16. Any other ratio, and other GPUs: the n x n taps as before | identical on AMD at 2x and 3x; 4x within one level in 0.005 % of the pixels | `RSX_PRESENT_FAST=1/0` |
| **With power saving** (patch 0047; on by itself on integrated graphics): above native, targets smaller than the canvas -- the 512 x 512 shadow map and the 128 x 128 glow buffers -- keep their guest size, as they do below native; the glow then needs no guest-size view | shadow edges as at Native; glow as at Native | `RSX_SMALL_TARGETS_NATIVE=1/0` |
| `RSX_GPU_PASSES=1` per-pass timestamps; `RSX_FAST_SELFCHECK=1` makes every guest-size view and the present twice from the same input at a frame-exact surface dump (`LD_SURF_DUMP`), the new path and the old, and writes both; the surface dump also writes the frame's backbuffer | -- | -- |

Bilinear pairs are exact in arithmetic (tests/test_igpu_filters.py checks every
tap layout against the box on random textures) and were bit-identical on AMD's
texture units, but NVIDIA's rounded 0.1-4.5 % of the pixels one level
differently (max 1 of 255), so the pairs are AMD's default and other GPUs get
the unrolled loads, which do the loop's arithmetic.

**Same picture.** `RSX_FAST_SELFCHECK=1` in fights on stages 20 and 34 at
1080p, 1440p and 4K (into 1280 x 720 and 960 x 540 windows: present ratios 1.5,
2, 3 and 4), every guest-size view of the frame (3D target, display buffers,
glow buffers, shadow map) and the backbuffer, new path against old on the same
input: **max difference 0, SSIM 1.000000** in every image, on the integrated
Radeon (pairs) and on the RTX 3090 (unrolled loads). Smoke quick passes.

### Results

The same runs after the change (power saving off: what a desktop GPU gets; and
the default on integrated graphics, where power saving turns itself on), ms of
GPU per frame, everything but the 3D pass in brackets:

| stage | step | before | after, power saving off | after, integrated graphics default (power saving on) |
|---|---|---|---|---|
| 20 | 1080p | 6.98 (3.00) | 6.47 (2.68) | 5.98 (2.28) |
| 20 | 1440p | 10.13 (3.41) | 10.00 (2.82) | 9.20 (2.37) |
| 20 | 4K | 25.05 (10.18) | 22.19 (6.91) | 21.66 (5.74) |
| 34 | 1080p | 6.60 (2.61) | 6.30 (2.32) | 5.53 (2.17) |
| 34 | 1440p | 9.75 (3.08) | 9.86 (2.33) | 8.63 (2.17) |
| 34 | 4K | 24.32 (9.22) | 19.25 (5.50) | 19.35 (4.71) |
| 27 | 1440p | 8.08 (0.90) | 7.37 (0.92) | 7.97 (0.70) |
| 27 | 4K | 21.44 (3.02) | (load-bound run) | 18.38 (1.31) |
| 20 / 34 / 27 | Native | 2.42 / 2.43 / 2.35 | (no change: nothing is scaled) | 2.63 / 2.45 / 2.35 |

Per pass at 4K: the guest-size view 4.4-4.7 -> 1.7-2.4 ms, the present into a
1280 x 720 window 1.5-1.8 -> 0.4-0.7 ms, with power saving the shadow map and
its snapshot 0.4-0.5 -> 0.06 ms and the glow 0.74 -> 0.10 ms. At 1440p the view
1.3-1.4 -> 0.6-0.9 ms and the present 0.4 -> 0.2-0.3 ms; at 1080p the view
1.3 -> 1.0 ms. Everything around the 3D pass now costs 17-40 % less GPU time
at 1440p and 4K (30-49 % with power saving), the whole frame 8-21 % at 4K.

**What this means for a 780M.** Its 12 RDNA3 compute units do about six times
this GPU's work, so a fight frame takes it roughly 0.4 ms at Native, 1 ms at
1080p, 1.5 ms at 1440p and 3.5 ms at 4K (estimated from these runs, not
measured on a 780M): the GPU was not what held that PC below 60 -- the CPU side
was (patch 0047). What this pass saves there is memory traffic the GPU no longer
puts on the shared bus at 1440p and 4K. For integrated graphics Native or 1080p
stays the sensible step.

**Online**: host pixels only, nothing the game reads changes, so the two PCs
of a match may differ. Rollback pair (default settings, one match of two rounds), host at 4K on the RTX 3090 with per-pass timestamps and the AMD paths forced on (`RSX_GVIEW_FAST=2 RSX_PRESENT_FAST=1`), joiner at 1080p with power saving (shadow map and glow at guest size), the joiner's game suspended for 60 ms every 0.2-0.6 s (`--stutter 60`: deep rollbacks), a direct connection (after this PC's restart the test proxy got no replies from the games): sync through frame 4199 0 mismatching on both sides, the same result hash `40ab59479a3c405c`, 158 / 277 rollbacks (605 / 1,474 frames re-simulated), no decode error or abort. Before the restart a pair through the proxy (RTT 50 ms, 3 % loss) with the joiner rendering on the integrated Radeon at 1440p stayed in sync through frame 2999 (0 mismatching) before the overloaded PC slowed the host to 1-2 fps.

**A GPU hang on the integrated Radeon, not this patch.** After this PC was
restarted, with 16-18 other games running and only 3.6 of its 31 GB free, a
game rendering on the integrated Radeon at 1080p stopped twice with
`DXGI_ERROR_DEVICE_HUNG` near the title screen. DRED (`[dred]` lines in the
log) puts both hangs in one of the game's own command lists, at its first
clear (`last=0`: not even the clear finished) or among its indexed draws
(`last=8`), neither one of this patch's passes (those are non-indexed draws and
copies at the end of a frame). An A/B on that GPU at 1080p, same build, same
load, interleaved, two games at a time at below-normal priority, boot -> title
-> direct fight -> 40 s of fighting, stages 20 and 26:

| build | runs | reached the fight | hung | other games running | free memory |
|---|---|---|---|---|---|
| 0051, every path off (`RSX_GVIEW_FAST=0 RSX_PRESENT_FAST=0 RSX_SMALL_TARGETS_NATIVE=0`) | 24 | 24 | 0 | 3-10 | 9.0-15.7 GB |
| 0051, default | 24 | 24 | 0 | 2-10 | 9.3-17.3 GB |
| main without 0051 | 24 | 24 | 0 | 1-10 | 9.4-17.1 GB |

So the hang did not come back in 72 runs, with or without the patch; with
the GPU stopping at a frame's first clear under heavy memory pressure it looks
like the integrated GPU's memory being paged out by Windows, not anything the
game draws. `RSX_GVIEW_FAST=0 RSX_PRESENT_FAST=0 RSX_SMALL_TARGETS_NATIVE=0`
still turns every change of this patch off.

**1.1.5: all four hangs seen here, together (patch 0076).** This PC has lost
the device on the integrated Radeon four times, every time with the Radeon
rendering for a screen on the RTX 3090 (`[gpu] display: ... hybrid present`:
every frame copied from one GPU to the other), and always two runs within two
minutes: 2026-10-20 03:04 and 03:05 (a rollback pair's joiner near the title,
frame 227; a fight at its first fight frames, frame 1361) and 2026-10-21 00:38
and 00:39 (the first two runs of the 1.1.4 iGPU matrix below, frames 1323 and
1295, 20-30 frames after the fight's first frame). The 14 runs after the
second pair did not hang, and neither did 8 fresh-folder fight
starts of the 1.1.5 build (cold pipeline cache, stages 30 and 20, Auto, the
same hybrid set-up, the PC busy with other agents' games; 55 fps each). What
the logs of the four have in common:

- DRED: in three of the four the GPU had finished the previous command list and
  not begun the next one (its only unfinished list stops at op 0, the list's
  begin marker, `46` = `BEGIN_COMMAND_LIST`, which 1.1.4 printed as "other" and
  this section read as "its first clear"). Between two of our lists the queue
  holds only the fence signal and the Present, which with a hybrid present is
  DXGI's copy to the other GPU; the fourth (near the title) stopped among the
  list's indexed draws. Nothing points at one of the game's draws.
- In the 2026-10-21 pair the USB audio device stopped taking sound for 200 ms,
  twice, at the moment the frames stopped (`audio device lost ... 0x800705B4`):
  the whole PC stalled. The frame log shows nothing unusual before: the first
  fight frame took 1.2-1.5 s (20-23 pipelines compiled, as in every
  fresh-folder run), then about 20 normal frames, GPU 4.5 ms each.
- No player log or problem report so far has a `device lost` line, and an
  integrated GPU that drives its own screen (a laptop or mini PC without
  another GPU) never copies frames between GPUs.

So it is not reproducible and looks like this PC's state at those moments
(the copy to an RTX 3090 shared with other games, under load), not the
game. Patch 0076 makes the next one say more, logging only: each command list
is named before it is submitted (`rsx frame N fence V`; DRED prints the name of
every list the GPU had not finished, and now prints D3D12's wide names, which
it showed as `<unnamed>` before), DRED names ops 4 and 46, a wait of one second
for the GPU (Windows resets a GPU that hangs for two) logs `[gpu] GPU not done
after 1 s at begin-recording: ...`, and a loss logs `[gpu] state at the loss
at Present: waiting for the list of frame 1400 (fence 1401); the last list
submitted: frame 1400 (fence 1401) 0 ms ago; the GPU had finished fence 1399
(frame 1398) when checked 18 ms ago; the last Present (frame 1401) returned 0 ms
ago after 0.0 ms; video memory: local 179 MB of a 23554 MB budget, shared 477
MB of 15164 MB` (from `RSX_TEST_DEVICE_REMOVED=1400` on the RTX 3090). A
player's hang would then tell whether the GPU stopped inside a list or between
two, how long after the last Present, and whether its memory was over budget.

**1.1.7: still not reproduced.** A player's integrated GPU froze (no log yet). Eight fresh starts on this PC's
integrated Radeon (`RSX_ADAPTER=radeon`, a new folder each: cold shader and pipeline cache), each straight into a
scripted fight of ~40 s on stages 20, 30, 26, 20, 30, 26, 34 and 19 (the x-final 1.1.5/1.1.6 renderer; the screen on
the RTX 3090, so every frame was copied across, the hybrid present of the four hangs above): 59.8-60.0 fps, 0 lines of
`DEVICE_HUNG` / `DEVICE_REMOVED` / `device lost` / `GPU not done` / `state at the loss`. What to ask the player for:
the game log of the session that froze (`logs/` in the game folder: the `[gpu] adapter` and `[gpu] display` lines,
any `[gpu] GPU not done after 1 s ...`, `[gpu] state at the loss ...` and `[dred]` lines, patch 0076), whether the
picture froze with the sound going on (the GPU) or both (the PC), the PC's model (a laptop with two GPUs, a mini PC)
and the graphics driver's version.

**1.2.4: the fifth hang, and patch 0128 (logging only).** 2026-11-11 13:48, the 1.2.3 build (b43edf2c), the first
of that afternoon's Radeon runs (after two on the RTX 3090), stage 20, 2 cores / 4 threads (`--cpus 0xf000`),
`RSX_GPU_PASSES=1`, a fresh folder, AMD driver 32.0.21030.2001, screen on the RTX 3090 (hybrid present). Fight start
at frame 1069; frames 1299 and 1300 took 1.6 s and 0.67 s (the stage's glow and blur pipelines compiled, the GPU idle
meanwhile), five normal frames, then `GPU not done after 1 s` and `DXGI_ERROR_DEVICE_HUNG` 9.7 s after the last
submit. The same picture as three of the four earlier hangs: the GPU had finished fence 1305 (frame 1304) and not
begun the list of frame 1305 (DRED: its only unfinished list, `count=661 last=0`, op 0 = BeginCommandList); no page
fault reported; video memory 624 MB of a 15.6 GB budget. Between those two lists the queue holds only the fence
signal and frame 1304's Present -- with a hybrid present DXGI's copy to the other GPU. So five hangs on this PC, all
with the Radeon rendering for a screen on another GPU, four of them between two of our lists, none inside a draw.

Trying to make it happen again on the same build and set-up (fresh folder per run, 2C/4T, 30 s from boot to 9 s
into the fight, 5 fighter pairs; `D:\t4-night\w018\igpuhang-work\loop.py`): 14 starts on stage 20, 30 on stages
20/30/26 with AMD's own shader caches (`%LOCALAPPDATA%\AMD\DxCache`, `DxcCache`) emptied before every start (the
driver then spent 0.43-0.50 s per start compiling, up to 48 ms a pipeline, instead of 0.02 s), and 9 with patch 0128
and a second game rendering 4K on the RTX 3090 the whole time (the other end of the hybrid copy busy): 0 of 53 hung,
no `GPU not done` note. Like 1.1.4's and 1.1.7's attempts, it does not come back on demand; every hang so far was
in the first one or two Radeon runs of a session.

Patch 0128 adds the one thing the logs could not tell: whether the GPU stopped in DXGI's work for a Present or at
the start of our list. A second fence is signalled on the queue right after every Present (value = the Present's
number, plus the list fence that Present followed); the one-second note and the loss report now add `[gpu] ... :
Presents done on the GPU N of M queued (the first not done followed list fence F; list fence done D) -- stopped in
a Present's work (the list before it finished)` or `... every queued Present's work finished: stopped in or before a
list`. A removed device reads every fence as UINT64_MAX, so the last real value read (each time the renderer reads
its own fence) is kept for the loss report. The first version (without that last-value keeping) ran with
`RSX_TEST_DEVICE_REMOVED=1300` on the Radeon (the line appeared; Present 1300 followed list fence 1300) and in the
9 Radeon fights above; the final version has been compiled and linked, not run. It draws nothing; the
present path gains one `Signal` per Present (frame times not compared).

If the next hang says "stopped in a Present's work", it is the hybrid copy (Windows/AMD driver), not the game; the
way round it without changing a pixel would be to present on the display GPU ourselves (our own cross-adapter
texture and shared fence, the copy made by the RTX side, waits on the CPU), a large change worth making only then.

## Late frames shown when ready (patch 0059, branch `weakpc-fps`)

Why some players had 40-50 fps, and whether a Vulkan renderer would help:
[WEAK_PC.md](WEAK_PC.md). In short: the limit is the speed of the core that
runs the game's main thread, and a frame whose game part ran past its vblank
used to wait for the next one (33.4 ms for a frame of 18-20). Now the first
tick a frame misses waits for it, up to one period, and fires as soon as the
walker has translated the frame (`PS3_LATE_FLIP=0` = the old way): a slowed
game went from 40 to 49-50 fps and from 30 to 43-44 fps, a rollback pair with
one slow PC from 32 to 46 fps, in sync; a 60 fps PC is unchanged. The D3D12
calls are 0.7-1.0 ms of a frame (frame log columns `ph_desc_us`,
`ph_cbcopy_us`, `ph_api_us`, `ph_post_us`), the same on NVIDIA and on the
integrated Radeon.

## 4K on integrated graphics (patch 0063, branch `igpu-4k-stall`)

Player report on 1.1.2: an AMD Radeon 780M mini PC (Zen 4, 8 cores / 16
threads, on AC), a 1920 x 1080 screen at 59 Hz, Internal resolution **4K** in
every run. Fights at 32-38 fps in borderless fullscreen, 40-47 in a large
window and 43-57 in a 1280 x 720 window -- "much higher even though the
internal resolution was unchanged". Power saving Auto or Off "made no
difference". The `[slow-frames]` lines of the fights:

| run (player's logs) | fps | median per frame: game / translation / GPU wait / present ms | slow frames classed GPU |
|---|---|---|---|
| borderless 1920 x 1080 | 32-38 | 13.8-15.9 / 4.6-5.2 / 0.0 / 0.6-0.9 | 24-199 of ~1,000 |
| borderless (second run) | 32-40 | 14.4-14.5 / 4.9-5.2 / 0.0 / 0.7-0.8 | 55-94 |
| window 1848 x 1040 | 40-47 | 13.2-13.3 / 5.0-5.1 / 0.0 / 0.9-1.0 | 0 |
| window 1280 x 720 | 43-57 | 11.1-11.3 / 3.6-3.9 / 0.0 / 1.0-1.3 | 0-54 |

In menus the same runs had a game part of 2.6-3.9 ms. On this PC a fight's
game part is 5-6 ms (a quiet 7950X), so the question was: does the game's main
thread wait for the GPU inside its "game" part, which `[slow-frames]` would
then wrongly call CPU?

### Where the game thread waits: nowhere on the GPU

What Tekken 5 DR's main thread does in a frame (`PS3_SCHED_TRACE`, every
main-thread syscall and HLE call over 20 us, against the release and flip
times of the frame log; `build/igpu4k/scripts/trace_frames.py`):

- release (the vblank tick completes the flip and the GCM pump runs the flip
  and user-command handlers) -> the main thread takes the semaphore the user
  handler posted (already posted: 0.0x ms) -> game logic, the skinning job
  chain kick (~5.5 ms after release on this PC) -> it waits for the skinning
  (1.3 ms of SPURS jobs) and the draw request manager thread (a cond and an
  lwmutex) -> `cellGcmSetUserCommand` + `SetFlip`: the frame's commands are
  flushed and the walker starts translating them;
- the FIFO walker does **not** run during the game part: the game flushes its
  frame once, at the end. Labels, the back-end semaphore, `GET_REPORT` and the
  reference register are written by the walker when it walks them (on the
  CPU, not after the GPU), the flip completes on the vblank after the walker
  reached it -- no readback, no fence wait, no label poll in the game part;
- the main thread's blocked time inside the game part is **0.4-0.6 ms a
  frame** (cond wait 0.25-0.28, lwmutex 0.17-0.21, the user-command semaphore
  0.06), NVIDIA 4K and integrated Radeon 1440p alike; the rest of the game part
  it runs.

Only one wait in the whole frame depends on the GPU: with one command
allocator the walker could record nothing of frame N+1 until the GPU had
finished frame N (`ld_begin_recording`). That shows as **translation** and
`GPU wait`, and `[slow-frames]` already classes those frames GPU -- on this
PC's 2-CU Radeon at 4K it is 12-18 ms of a 28-31 ms frame. On the player's PC
`GPU wait` was 0.0 in the median: the GPU was not slower than the game part,
the game part itself was long.

### What makes the game part long on an APU

The game part is the main thread's own CPU work (and its helper threads'),
running while the GPU draws the previous frame. On integrated graphics the
GPU and the processor share one memory and one power budget, so a busy GPU
slows the processor's work. Measured on this PC: two games at once on the two
halves of the 7950X (game A on logical processors 0-15 = 8 cores / 16 threads,
the player's layout, NVIDIA, Native), game B on 16-31 either rendering 4K on
the integrated Radeon (GPU busy 83-86 %) or Native on the NVIDIA (60 fps, more
CPU work than the 35 fps iGPU game). Game A's processor time per frame
(`fight_bench.py`), two interleaved rounds:

| neighbour on the other CCD | A's main thread ms/frame | A's walker (ticker) ms/frame | other load |
|---|---|---|---|
| integrated Radeon at 4K (round 1 / 2) | 8.27 / 9.93 | 4.46 / 5.23 | 20.6 / 26.8 |
| NVIDIA at Native (round 1 / 2) | 7.35 / 8.24 | 4.22 / 4.89 | 18.4 / 27.1 |

+12-21 % on the main thread, +5-7 % on the walker, from a 2-CU GPU working
next door, while the processors' clock stayed at 4.6 GHz (`processors at ...`
in `[slow-frames]`). The 780M has six times the compute units on the same
kind of memory; at 4K -- whose 3D pass in this game is **6144 x 4320**, the
supersampled 2048 x 1440 target times three -- it can take far more of the
memory's bandwidth, and its 65 W are shared with the cores. That is the most
likely reading of the 780M's long game part (no 780M here to measure it on):
the game's own work, slowed by the GPU's load, not a wait. It would also
explain the window sizes: whatever the output costs the GPU (the downscale,
the compositor) adds to that load. The player's logs agree: `GPU wait` 0.0 in the median but up to
199 GPU-classed frames per 30 s, i.e. the GPU needed about as long as the
whole CPU frame.

### Recording the next frame while the GPU draws: slower on integrated graphics

The one real stall (the walker waiting for the GPU before it records) can be
removed: patch 0063 gives the renderer **two frames in flight** --
`RSX_FRAMES_IN_FLIGHT=2`: two command allocators, two sets of upload, vertex,
index and constant rings and of the shader-visible descriptor rings; a slot
is waited for only when it comes round again, retired textures move with
their slot, everything else the CPU writes for the GPU already rotated
(present descriptors per backbuffer, the overlay's 8 slots). Nothing the guest
sees changes (labels, reports, flips stay walker-time). On the integrated
Radeon at 4K, interleaved A/B, `RSX_GPU_PASSES=1`:

| ms of GPU per frame | one frame in flight | two frames in flight |
|---|---|---|
| 3D pass 6144 x 4320 | 15.8-16.5 | 18.0-18.2 |
| guest-size view (stage filter) | 1.84-1.96 | 4.20-4.25 |
| display buffers 3840 x 2160 (each of two) | 1.22-1.29 | 2.52-2.54 |
| shadow map pass | 0.36-0.39 | 1.29-1.33 |
| whole frame | 23.5-24.5 | 31.7-32.0 |
| fps | 34.8 / 37.5 | 31.0 / 31.8 |

The overlap saves the 4 ms the GPU used to idle, and the walker's work (texture
hashing, vertex decoding into the upload rings, constant copies) now runs
while the GPU draws -- on one memory that costs the GPU 8 ms a frame. So the
default stays one frame in flight (`RSX_FRAMES_IN_FLIGHT=2` is there for a
discrete GPU slower than the game, where there is no shared memory; not
measured: this PC's RTX 3090 is never the limit). The frame-latency queue
stays at 1.

### Present and composition

The swap chain is flip model (`FLIP_DISCARD`, two buffers, frame-latency
waitable, max latency 1, tearing flag where Windows has it) at exactly the
client area's size, resized with the window; in borderless fullscreen that is
the monitor's size, which is what Windows needs for independent flip (no
desktop composition). A picture larger than the window goes through one
downscale pass, patch 0051's bilinear pairs on AMD (2x: one tap per pixel,
3x: four): 1.5 ms at 4K into 1920 x 1080 on the 2-CU Radeon, essentially one
read of the 33 MB 4K picture -- it cannot get much cheaper without a smaller
picture. Not checked
here: whether the 780M's borderless window really got independent flip (this
PC's screen hangs off the RTX 3090, and test windows stay minimised).

### What changed (patch 0063 + launcher)

| change | why | switch |
|---|---|---|
| `[slow-frames]` splits the game part: `game part 14.1 ms on average: main thread running 13.5, waiting for the renderer 0.0, for other game threads 0.6 (its processor time 12.9 ms a frame)` -- every blocking lv2 call and the flip wait time themselves on the main thread (one thread-local test elsewhere), counted only between the release and the flip request; a semaphore posted from a GCM handler, or a sleep while the walker has commands left (a label/fence poll), is a wait for the renderer | the 780M log said "CPU, game" and could not say whether that was work or waiting. A renderer wait inside the game part now counts as GPU for the slow frame | -- |
| `GPU busy 17.2 ms a frame (62 % of the time, integrated graphics)`: GPU timestamps (two per command list, read after their fence: no wait) are on by default | GPU time without `PS3_FRAMELOG` | `RSX_GPU_TIME=0` |
| `processors at 3.42 GHz on average (76 % of their 4.50)` (PDH "% Processor Performance", English counter names) | on an APU the clock drops while the GPU is busy; the old "clock limit" only says what the power plan allows | `PS3_CLOCK_SAMPLE=0` |
| verdict at the end of the line: `GPU-bound: the graphics need 22.9 ms a frame ...` (GPU busy >= 85 % or most slow frames GPU) or `integrated graphics busy 64 % of the time: they share the processor's power and memory ...` (>= 50 %); a present that blocked while the GPU was >= 85 % busy is a GPU frame | the launcher and the problem report read it | -- |
| `PS3_INTERNAL_RES=auto`: the step that matches the window's screen, at most 1080p on integrated graphics (`[display] internal resolution 1080p (1.5x) from PS3_INTERNAL_RES=auto (screen 2560x1440, integrated graphics: at most 1080p)`) | a choice for the launcher's Auto | -- |
| `RSX_FRAMES_IN_FLIGHT=2` (above) | off by default | `RSX_FRAMES_IN_FLIGHT` |
| `power saving off (PS3_LAPTOP=0: launcher Settings -> Power saving Off, or a PS3_LAPTOP line in its extra settings or in Windows' environment)` | the player's four logs all said `PS3_LAPTOP=0` although Auto was tried | -- |
| Launcher: Power saving **Auto** is sent as `PS3_LAPTOP=auto` (was: nothing), so a variable left in Windows' environment cannot overrule it; Settings names an Extra-settings line that does (`Extra settings below set PS3_LAPTOP=0: that wins over this choice.`) | the launcher itself was right (Auto = unset); the game got `=0` from Off, the Extra settings box or the environment | -- |
| Launcher: Internal resolution **Auto (matches the screen)** -- a seventh choice, Native stays the default; with Auto the Settings hint says what it picks on this PC | the owner decides whether it becomes the default (1.1.4: the default on integrated graphics, below) | -- |
| Launcher: on integrated graphics (from the last game log's `[gpu] adapter`), a step larger than the screen gets `4K (3x) on integrated graphics: try 1080p (1.5x) for 60 fps.`; after a game whose log says GPU-bound / integrated graphics busy, the Play tab says so | the 780M player's case | -- |
| Problem report: `system.txt` gets "What the log says about speed" (GPU-bound windows, integrated graphics busy, Internal resolution above the screen on integrated graphics); `[slow-frames]` lines are kept whole (1,800 characters) | -- | -- |

### Results

`tools/fight_bench.py --polite` (Lili vs Asuka, stage 20 -- the heaviest per
pixel, P1 pressing buttons, window fight start +24..42 s), Internal resolution
4K, `PS3_LAPTOP=0` as in the player's logs, the swap chain as for a 1920 x 1080
borderless window or a 1280 x 720 window (`RSX_TEST_CLIENT_SIZE`; the game
window minimised). "Before" is main (1.1.2's runtime, 0001..0053), "after"
this branch (0051 + 0059 + 0063). Other agents' games and builds kept 19-30 of
the 32 processors busy, so the CPU-bound NVIDIA numbers move with that load;
the iGPU runs are GPU-bound. Medians per frame over the last 15 s:

| GPU, picture | build | fps | game part ms | translation ms (GPU wait) | GPU ms per frame | other load |
|---|---|---|---|---|---|---|
| integrated Radeon, 4K into 1920 x 1080 | before | 30.1-32.5 (4 runs) | 7.4-8.4 | 17.1-21.7 (12.3-17.9) | 26.6-27.6 | 21-29 |
| integrated Radeon, 4K into 1920 x 1080 | after | 33.6-35.3 (3 runs; a 4th at 24.5 under 30 of 32 busy) | 8.5-13.7 | 15.3-19.3 (10.4-15.5) | 24.0-24.3 | 20-29 |
| integrated Radeon, 4K into 1280 x 720 | before | 25.4-25.5 | 8.6-9.4 | 21.5-27.4 (16.9-23.0) | 34.3-34.7 | 26-30 |
| integrated Radeon, 4K into 1280 x 720 | after | 28.3-28.5 | 10.8-14.3 | 20.2-24.0 (15.3-19.4) | 30.0-30.4 | 26-29 |
| integrated Radeon, 4K, power saving on (Auto on an APU) | after | 25.0 | 11.7 | 14.3 (9.8) | 22.7 | 28 |
| integrated Radeon, **Auto** (-> 1080p), power saving on | after | **59.7** | 9.3 | 3.9 (0.0) | **6.4** | 24 |
| integrated Radeon, 1080p | before | 50.1 | 11.2 | 4.3 (0.0) | 7.7 | 27 |
| RTX 3090, 4K into 1920 x 1080 | before | 57.3-59.9 (5 runs) | 8.3-10.2 | 4.1-4.8 | 1.5-2.1 | 20-29 |
| RTX 3090, 4K into 1920 x 1080 | after | 54.2-59.9 (5 runs; 24.8 once at 30 of 32 busy) | 8.3-12.4 | 4.2-5.1 | 1.2-1.6 | 19-30 |

- On this 2-CU Radeon 4K is GPU-bound in both builds; after: 9-12 % less GPU
  time per frame (0051's cheaper filters) and 9-12 % more fps. The 4K -> 720p
  window costs this GPU more than 4K -> 1080p (30 vs 24 ms); on the player's
  780M the 720p window was the fastest -- not reproduced here.
- **What helps an APU at 4K is a smaller picture**: Auto (1080p on integrated
  graphics) runs the same fight at 59.7 fps with 6.4 ms of GPU per frame.
- RTX 3090: unchanged within the load's noise (pairs at the same load: 59.9 /
  59.8, 58.0 / 57.3); the main thread's processor time per frame is the same
  in both builds (8.2 / 7.8, 9.0 / 8.9 ms), so the wait accounting costs
  nothing measurable.
- The new line on the integrated Radeon at 4K (one window): `game part 9.1 ms
  on average: main thread running 8.6, waiting for the renderer 0.0, for
  other game threads 0.6 (its processor time 8.3 ms a frame); GPU busy 22.9 ms a frame (84 % of
  the time, integrated graphics) ... | GPU-bound: the graphics need 22.9 ms a
  frame (integrated graphics) -- a lower Internal resolution is what helps`.

**Online and the picture.** Only timing and host pixels change, so the two PCs of a match
may differ. Rollback pair (RTT 50 +-5 ms, 3 % loss, delay 1, one match of two rounds, Lili vs
Asuka on stage 20): host on the RTX 3090 at 4K with two frames in flight, joiner on the
integrated Radeon with Auto (-> 1080p) and power saving: `sync through frame 6599: 0
mismatching` on both sides, the same result hash `6921d865e3a4381f`, 57.2 fps (an earlier
build of the branch: 0 mismatching, hash `dcb35942ae7c6184`). Lockstep pair, both on the RTX
3090 at Native, host two frames in flight, joiner one, frame-exact surface dumps at netplay
frames 300/900/1500 (`T5_NET_SHOT` + `LD_SURF_DUMP`): the shadow maps identical, the 3D target
and the display buffers different only in the background crowd and the water splashes -- a
control pair with the same settings on both sides differs there as well (those effects are
not part of the state a pair keeps equal). The default, one frame in flight, records the same
commands as before; patch 0063 adds two timestamps to each command list. Smoke quick: PASS
(80 checks; 3 fps WARN from the other games on the PC).
### 1.1.4: Auto by default on integrated graphics, and the processor's clock (branch `igpu-114`)

Player report on 1.1.3, the same 780M mini PC (8 cores / 16 threads, on AC),
online fights, Internal resolution **4K** set by the player: `[slow-frames]`
GPU busy 61 % of the time, GPU wait 0.0 (the graphics were not the limit),
game part 12.0 ms + translation 3.6 ms a frame, 6-10 % of the frames late
(55-59 fps), `processors at 2.26 GHz on average (81 % of their 2.79)`, power
plan "Balanced". Neither 0063 verdict fired (GPU-bound needs 85 % busy, the
integrated-graphics one 10 % slow frames), so 1.1.3's Play tab said nothing.
What the line does show: on an APU the busy GPU takes its share of the one
power budget, the cores clock down, and the game's one-core critical path
(game part + translation, ~15.6 ms) misses 16.7 ms now and then.

What changed (launcher only; the runtime is the same):

| change | how |
|---|---|
| **Auto is the default on integrated graphics** | `Settings.internal_res_choice`: the step the player picked, else Auto when the newest game log's `[gpu] adapter` says integrated (`last_gpu`), else Native (a discrete card, or the first game, before there is a log). A click in Settings sets `internal_res_set` in launcher.json. A launcher.json of 1.1.3 or older stores every default, so there only a step other than Native counts as chosen (`settings_version` 1, migrated once) |
| **Above Auto's step on integrated graphics: a warning, after every game** | `igpu_res_better` now compares with Auto's step (the screen's, at most 1080p; was: the screen), so 1440p on a 1440p screen counts too. Settings shows it in the warning colour (was a muted line), and the Play offline tab after every game on integrated graphics, GPU-bound or not: "4K (3x) on integrated graphics: a busy built-in GPU slows the processor too (they share its power and memory). For 60 fps choose Auto in Settings -> Internal resolution: 1080p (1.5x) here." (the GPU-bound / busy notes of 0063 otherwise) |
| **The processor's clock, once** | `clock_hint`: the `[slow-frames]` windows with 10 or more and 5 % or more late frames, on AC power (the power text of the line, as in `[power]`), averaging under 90 % of the normal clock -> once (`clock_hint_shown`): "Your processor ran at 2.26 GHz (81 % of its normal speed): set Windows power mode to Best performance." The launcher changes no Windows setting itself |
| Stage blur / glow **Off** by default | the owner's call; [Stage blur and glow](#stage-blur-and-glow-patch-0043-branch-stage-blur) |

Measured on this PC's integrated Radeon (the 7950X's 2 CUs, `RSX_ADAPTER=radeon`),
integration-114's build with patch 0066 (the runtime of 1302912), `tools/fight_bench.py --polite
--fight lil,ask,<stage>,3 --secs 70 --skip 10`, P1 pressing buttons, the swap
chain as for a 1920 x 1080 window, `PS3_LAPTOP=auto` as the launcher sends it
(power saving on by itself on integrated graphics), two interleaved rounds;
other agents' games and builds kept 12-25 of the 32 processors busy. "late" =
frames over 20.9 ms in the window (fight start +10 s .. +70 s); GPU ms =
median per frame (timestamps); GPU busy and the clock from the fight's
`[slow-frames]` line (printed every 30 s only with 1 % late frames or more):

| stage | Internal resolution | fps (round 1 / 2) | late frames | GPU ms a frame | GPU busy | game part ms | processors' clock | other load |
|---|---|---|---|---|---|---|---|---|
| pool (30) | 4K | 55.4 / 46.5 | 6.4 / 61 % | 15.1 / 16.4 | 80 / 69 % | 4.7 / 10.2 | 108 / 101 % | 13 / 29 |
| pool (30) | **Auto** (1080p) | **59.6 / 59.6** | 2.5 / 3.5 % | 4.5 / 4.8 | 26 / 28 % | 5.9 / 7.4 | 105 / 100 % | 20 / 27 |
| 20 | 4K | 37.4 / 35.5 | 100 / 100 % | 23.3 / 23.6 | 88 / 85 % | 6.7 / 8.2 | 105 / 102 % | 22 / 26 |
| 20 | **Auto** (1080p) | **59.9 / 57.9** | 0.4 / 0.6 % | 6.7 / 6.5 | ~40 % (no line: under 1 % late) | 5.6 / 6.7 | -- | 20 / 24 |
| 20, stage blur Off | 4K | 40.6 / 38.5 | 99 / 99 % | 20.6 / 21.6 | 85 / 85 % | 7.7 / 8.4 | 103 / 102 % | 25 / 26 |
| 20, stage blur Off | Auto (1080p) | 59.7 / 59.8 | 1.8 / 1.5 % | 5.7 / 5.5 | 36 / 36 % | 7.4 / 6.7 | 100 / 101 % | 27 / 25 |

- **The pool stage at 4K is the player's case**: 55 fps with 6.4 % late
  frames and the GPU 80 % busy at a quiet moment (the 780M: 55-59 fps, 6-10 %
  late, 61 % busy), and under more load from other programs (29 of 32 busy)
  46.5 fps, 61 % late, the game part up from 4.7 to 10.2 ms -- the line then
  ends `integrated graphics busy 69 % of the time`, as 0063 meant it to.
  Auto (1080p) holds 59.6 fps with the GPU a quarter busy.
- Stage 20 at 4K is GPU-bound on this 2-CU Radeon (`GPU-bound: the graphics
  need 24.1 ms a frame`); Auto: 58-60 fps on 6.5 ms of GPU.
- **The clock does not move here**: the 7950X's cores stayed at 100-108 % of
  their 4.50 GHz with the integrated GPU busy, because a 170 W desktop chip
  has power to spare for 2 CUs; the 780M's 65 W are shared with a GPU of 12
  CUs. So the clock note was checked with the player's own line (tests) and
  never fires on this PC (it needs under 90 %); the clock column is there to
  show what a desktop APU reports.
- Stage blur Off at 4K: 2.3-2.7 ms less GPU a frame on stage 20 (-10 %, the
  glow's blur passes), +8 % fps while GPU-bound; at 1080p 0.9-1.0 ms (-15 %).
  The other stages without a filter: no difference.
- The first two runs of this build (stage 30 and 20, Auto, fresh run
  folders) ended at the fight's start in `DXGI_ERROR_DEVICE_HUNG` on the
  integrated Radeon, each right after the audio device had stopped consuming
  for 200 ms twice (`audio device lost ... 0x800705B4`): a stall of the whole
  PC, it seems. The same build then ran 14 times on it without a hang (the 12
  above, Native and Auto on stage 20), four other builds (1.1.3's, two other
  1.1.4 builds, igpu4k's) once each; not reproduced, noted here in case a
  player reports it. (1.1.5: all four hangs of this PC compared, and what
  patch 0076 logs for the next one: [GPU time on integrated
  graphics](#gpu-time-on-integrated-graphics-patch-0051-branch-igpu-perf),
  "1.1.5: all four hangs seen here, together".)

## Translation CPU (patch 0062, branch `xlat-cpu`)

The weak-PC study ([WEAK_PC.md](WEAK_PC.md)) left the render translation at
2.2-3.8 ms of every fight frame, on the frame's critical path, with the D3D12
calls 0.7-1.0 ms of it. Patch 0062 cuts the translation by about a quarter and
the D3D12 recording by half, without changing a pixel.

### Who waits for whom

| thread | per fight frame |
|---|---|
| main (the game) | the frame's logic, the skinning job list (on the SPURS workers), the command buffer; then **one** flush (`put`) and the flip request, then it waits for the flip |
| ticker | the vblank clock; walks the command stream from that flush to the flip marker and records the D3D12 command list: the **translation**; the flip completes at the tick (at once for a late frame, 0059); after the flip handlers, submit and Present |
| rsx-vertex (1-3) | each draw's vertex fetch and decode, handed over by the walker; drained before the submit |

Game and translation are in series by design: once its flip completed the
game may rewrite its vertex buffers, textures and programs ("Is the handover
wait necessary?" above). Nothing else serializes them: the walker's CPU time
per frame is the translation's wall time (median 2.14 vs 2.23 ms, frame log
`fifo_cpu_us` and `xlat_us`), so the walker does nothing before the frame's
single flush and never waits inside the translation (the vertex workers keep
up; submit and Present come after the flip, off the critical path). The
threading stays as it is; the lever is the walker's own CPU per frame.

### Where the walker's time went

ETW/WPR needs an administrator, so `tools/thread_profile.py` samples the
ticker thread itself: 2,000 times a second it suspends the thread, reads its
instruction pointer and the top of its stack, and resumes it; samples in a
kernel wait are left out; addresses map to functions through the linker map,
or to source lines with a build that has a PDB (`llvm-symbolizer
--inlining`, see the tool). Fight Lili vs Asuka on stage 20, frame log on;
share of the ticker's busy samples before the patch:

| where | share |
|---|---|
| FIFO walk and method dispatch (`gcm_rsx_process_fifo_unlocked`, `rsx_dispatch_method_block`, `rsx_live_draw_method_block`, `gcm_io2ea`): the stream is mostly short method blocks -- 47 % of them one word, 44 % four (the vertex program, re-uploaded for every draw, one instruction per block) -- each walked, looked up and branched per word | 27 % |
| display driver (`nvwgf2umx.dll`), D3D12 runtime and kernel submit: 14 state calls and one 16-descriptor table copy per draw (11,650 and 830 a frame), plus ~40 heap-start queries a draw | 24 % |
| byte-wise FNV over ~170 bytes a draw for the PSO key and 192 bytes for a diagnostic descriptor signature | 7.5 % |
| texture mutation hash (126 textures, 3.7 MB a frame, read from memory) | 7.4 % |
| `QueryPerformanceCounter` (the frame log's phase timers: both builds pay it in every number below) | 4.6 % |
| vertex job hand-off (`ld_vjob_submit`) | 4.6 % |
| vertex-constant block copies (8 KB a draw when the constants changed) | 2.9 % |
| everything else in a draw: layout, texture and sampler slots, surfaces, pixel constants | ~22 % |

### What changed

| change | switch (default on) | effect |
|---|---|---|
| **D3D12 state only when it changes.** The draw remembers what the open command list has bound (descriptor heaps, root signature, PSO, root CBVs, descriptor tables, render targets, viewport, scissor, stencil reference, topology, vertex and index buffer views) and records only what differs. Forgotten at every command-list reset and right before every other pass that records pipeline state on the list (surface copies, depth snapshots, the stage-blur guest-size view, the present copy, the training overlay) | `RSX_STATE_CACHE=0` | state calls 11,650 -> ~1,900 a frame |
| **Descriptor tables reused.** A draw whose 16 texture slots equal those of a table already in the descriptor ring gets that table again (a 64-entry memo by slots), as long as nothing was written into the CPU-side SRV heap since (a refreshed texture or a re-made surface keeps its slot but gets a new descriptor; every such write bumps a generation) and the ring did not start over. The sampler table checks the previous call's table first. The heaps' start handles are read once | `RSX_STATE_CACHE=0` | table copies 830 -> ~170 a frame |
| **One vertex and one index buffer view for the whole ring.** A draw's vertices start at a multiple of their stride in the upload ring (a few bytes of padding), so one view per stride serves every draw through `BaseVertexLocation`, and one index view through `StartIndexLocation` | `RSX_RING_VIEWS=0` | view calls 1,660 -> ~30 a frame |
| Pixel-constant block reused when the next draw's constants and alpha reference are the same bytes | `RSX_STATE_CACHE=0` | |
| The sampled render targets' transitions in one `ResourceBarrier` call each way (was one call per surface) | -- | |
| **PSO key memo.** The key stays the byte-wise FNV it was, so the PSO cache, the pipeline library and the prewarm file keep their names; its inputs are first looked up in a 256-entry memo and compared in full | `RSX_STATE_CACHE=0` | PSO lookup phase 0.25-0.30 -> 0.12-0.15 ms |
| The recent-draw ring's descriptor signature (diagnostics only) is a word hash instead of byte-wise FNV | -- | |
| **Span dispatch.** A block of incrementing words that all land in registers of one kind (plain state, the transform program window, the transform constant window) is handled as one span: exactly the register stores, write counts and program and constant updates the per-word loop made (`tests/c/xlat_dispatch_test.c` compares both on random streams), without its table lookup and branches per word; a one-word state block is two stores | `RSX_DISPATCH_SPANS=0` | |
| **Header runs in the FIFO walker.** After a method block the fast path takes the next headers itself while each is another plain subchannel-0 block within one IO page and carries no method the walker acts on (reference, labels, reports, semaphores): the same bookkeeping per header as the loop's top (budget, ring position, trace ring), without its flip, branch and probe checks | `PS3_GCM_HEADER_RUN=0` | |
| A locked compare-exchange per draw for two debug flags is a plain load; the draw-CSV hook returns at once without `RSX_DRAW_CSV` | -- | |
| `[xlat-stats]` lines next to `[render-stats]` (`RSX_HITCH_LOG=1`): per frame the draws, state calls made and skipped (by kind), tables copied and reused, PSO key memo hits, textures hashed and their megabytes | -- | |

Nothing here reads or writes guest memory differently, and no command is
skipped: the GPU receives the same draws with the same bound state.

### Results

Paired runs: the old build (series to 0059, `weakpc-fps`) and the new one at
the same time, one on each CCD half (logical processors 0-15 / 16-31, 8 cores
with SMT each), halves swapped for the second repetition;
`tools/fight_bench.py --polite`, direct fight Lili vs Asuka, P1 attacking,
window fight start +24..42 s (~1,070 frames), frame log medians and p99 per
run, mean of the two runs. Other programs kept 14-30 of the 32 processors busy
(the absolute numbers are higher than on a quiet PC, which is why the pairs
run side by side); stage 27 ran below 60 fps in its loaded repetition in both
builds.

| stage, internal resolution | walker CPU per frame, median: before -> after | p99 | D3D12 recording, median | p99 | submit / Present call (both builds) |
|---|---|---|---|---|---|
| 20 (scrapyard, 835 draws), Native | 3.19 -> 2.56 ms (-20 %) | 5.16 -> 4.32 | 0.78 -> 0.43 (-45 %) | 1.24 -> 0.75 | 0.13-0.14 / 0.23-0.25 |
| 20, 1080p | 3.66 -> 2.63 (-28 %) | 4.95 -> 3.87 | 0.90 -> 0.45 (-51 %) | 1.24 -> 0.64 | 0.14-0.16 / 0.25-0.28 |
| 27 (550 draws), Native | 3.43 -> 2.73 (-20 %) | 4.66 -> 4.02 | 0.73 -> 0.36 (-51 %) | 1.04 -> 0.53 | 0.20-0.22 / 0.33-0.34 |
| 27, 1080p | 2.99 -> 2.29 (-23 %) | 3.99 -> 3.25 | 0.72 -> 0.34 (-53 %) | 1.10 -> 0.52 | 0.17 / 0.30-0.31 |
| 34 (misty swamp, 745 draws), Native | 3.18 -> 2.46 (-23 %) | 4.05 -> 3.31 | 0.79 -> 0.40 (-50 %) | 1.04 -> 0.55 | 0.12-0.13 / 0.22-0.23 |
| 34, 1080p | 2.95 -> 2.15 (-27 %) | 4.02 -> 3.14 | 0.73 -> 0.34 (-53 %) | 1.09 -> 0.53 | 0.11 / 0.20 |
| **all** | **3.23 -> 2.47 ms (-24 %)** | **4.47 -> 3.65 (-18 %)** | **0.78 -> 0.39 (-50 %)** | **1.12 -> 0.59 (-48 %)** | 0.15 / 0.27 |

Each of the 12 pairs: walker CPU 0.69-0.89x, D3D12 recording 0.45-0.62x of
the old build's. The translation's wall time (`xlat_us`) fell the same:
3.21 -> 2.44 ms median, 5.06 -> 3.75 ms p99. The ticker thread's whole CPU
time per frame (walk, vblank clock, submit, Present; thread times, not the
frame log) 3.92 -> 3.15 ms. Submit (one `ExecuteCommandLists`) and the
Present call are per frame, not per draw, and stay as they were. The internal
resolution does not change the CPU side (the same draws).

On the weak-PC stand-ins of [WEAK_PC.md](WEAK_PC.md) a translation of
2.3-3.8 ms becomes ~1.8-2.9 ms: 0.5-0.9 ms more of every frame for the game
part, about what a 3-5 % faster core would give.

### Same picture

Lockstep pairs (`tools/rollback_net_test.py --mode1 off --mode2 off --fight
<p1>,<p2>,<stage>,1`): the old build as host and the new one as joiner run the
same game frames, and at lockstep frames 300, 900 and 1500 both dump every live
surface (`T5_NET_SHOT` with `LD_SURF_DUMP`: the two display buffers, the 3D
target, the shadow map, the glow buffers), compared byte for byte. Stages 20,
27 and 34 at Native and 1080p, Lili vs Asuka and Jack-5 vs Bryan; 34 old/new
pairs and 12 controls (old/old, new/new). Two things differ between any two
games, whatever their builds: the stages' animated parts (puddles on 20, the
background waterfall of 27, the water and mist of 34) follow a counter of the
frames each game ran since it started, which differs by 1-40 frames when one
loaded faster; and Lili's ribbon (cloth the game simulates outside the state a
match keeps equal) and the odd splash.

- **Pairs whose counters matched: every surface byte-identical** -- stage 27
  1080p and stage 34 1080p (12 of 12 surfaces each), stage 20 Native (all but
  Lili's ribbon in two shots; the ribbon also differed in 2 of 4 old/old
  pairs); with intermediate builds of this patch also stage 20 Native (18 of
  18) and stage 27 Native (12 of 12).
- Pairs whose counters differed: fighters (but Lili's ribbon), HUD, shadow map
  and glow buffers identical; the animated stage parts differ as they do in
  old/old pairs.
- A new/new pair with matching counters: identical but for one splash.

All 46 pairs stayed in lockstep sync (0 mismatching frames).

### Online

The patch changes only how the host draws, never guest memory or the command
stream, so the two players may run either build: a rollback pair, old build as
host, new one as joiner, RTT 150 ms +-5, 3 % loss, one match of two rounds
(`tools/rollback_net_test.py --fight 26,33,20,2 --mode1 default --mode2
default`): sync through frame 4199 with 0 mismatching frames on both sides,
the same result hash `a1f87325795b0036`, 576 / 553 rollbacks, no decode error
or abort. The 46 lockstep pairs above: 0 mismatching frames.

Also checked: smoke quick PASS on the new build (two fps WARNs from the other
games on the PC), `tests/` (709 OK, with `tests/test_xlat_cpu.py`: the span
dispatch against the per-word loop on 200,000 random blocks; three
deliberately broken copies of the span code all failed it), the whole series
applies in name order on a fresh tree (`tools/prepare_ps3recomp.py`).

### What is left

- The texture mutation hash: ~0.2 ms a frame (126 textures, 3.7 MB read from
  memory every frame; memory-bound, a faster hash would not help). Only
  knowing which guest pages were written would; Windows' write watch belongs
  to the rollback.
- The display driver: ~0.4 ms in the ~2,700 calls a frame that remain (830
  draws and the state that really changes: vertex constants ~520, PSO ~275,
  descriptor tables ~890).
- The command walk: ~0.5 ms for tens of thousands of short method blocks a
  frame, now a few nanoseconds each.
- The frame log's own phase timers (`PS3_FRAMELOG`) cost ~0.15 ms of every
  number above, in both builds; a player's game does not run them.
## The game thread's own time (patch 0061, branch `game-thread-cpu`)

[WEAK_PC.md](WEAK_PC.md) found that one core's speed limits the players at
40-50 fps: the game's main thread needs 5-6 ms per fight frame here and
8-10 ms on slow or shared cores, and a frame is that plus the translation.
This branch is the main thread's own time: the lifted code and the runtime
services it calls every frame (the build -- PGO/LTO -- and the translation
are other branches).

### How it was measured

- **A sampling profiler that needs no admin rights**: the runtime's own
  `PS3_HOST_PROF=<file>`, extended. `PS3_HOST_PROF_WHO=main` samples only the
  threads whose name contains `main` (the game's main thread),
  `PS3_HOST_PROF_DEPTH=48` keeps each sample's whole host stack (x64 unwind
  tables), `PS3_HOST_PROF_AT=a,b` is the window in seconds after start,
  `PS3_HOST_PROF_US` the period (1 ms). `tools/host_prof.py PROFILE --map
  t5dr.map [--busy] [--focus NAME --callers]` gives self and inclusive time
  per function (a lifted function is `func_<guest address>`), the samples by
  kind (lifted code, guest memory helpers, indirect calls, HLE calls, lv2
  syscalls, netplay/rollback, system calls) and, for a sample stopped in a
  system DLL, the export it stopped in and the runtime function that called
  it. `--busy` leaves out the samples blocked in a wait.
- **Per displayed frame**: `PS3_GAME_THREAD_LOG=<file>` writes one line per
  flip request of the game; `tools/game_thread_times.py` turns it into the
  main thread's CPU time per frame (its thread cycles between two flip
  requests: the frame's work, re-simulated frames and snapshots included,
  waits left out) and the game part in wall time (the frame's release -> its
  flip request), median, p90, p99. `tools/fight_bench.py` sets it and prints
  the bench window's numbers.

The fight is `tools/fight_bench.py`'s (Lili vs Asuka, stage 20, P1 pressing
buttons, window fight start +20..60 s). Other agents' builds and games kept
8-31 of the 32 processors busy during the work, so single runs move by 10-20 %;
before/after numbers are paired runs (both games at the same time on the two
CCD halves, swapped every round), shares of a profile are within one run.

### Where the main thread's time went

Offline fight, 16 logical processors, series to 0059. The main thread was
busy ~5.4 ms of each 16.7 ms frame (the rest it waits for its flip):

| what | share of the busy time | ms per frame |
|---|---|---|
| lifted code (the game) | 58 % | 3.1 |
| **lwmutex lock/unlock: two kernel calls per pair even when the lock was free** (`NtWaitForSingleObject` with a zero timeout, `NtReleaseSemaphore`: the lwmutex was a kernel semaphore) | **32 %** | **1.7** |
| VMX float helpers (`vmx_vmaddfp`, `vmx_vaddfp`, ... out of line) | 5 % | 0.27 |
| HLE dispatch (`ps3_hle_call`): a scan of every registered handler per call, with an out-of-line `std::atomic` load per entry; the GCM pump's three locked instructions; the breadcrumb lookup | 2.5 % (8.7 % once the lwmutex calls were gone) | 0.14 |
| indirect calls (`ps3_indirect_call`, the fast path) | 1.7 % | 0.09 |
| everything else (lv2 syscalls, out-of-line guest memory, timers) | < 1 % | |

The lifted code's profile is flat: the 30 hottest functions together are a
quarter of the busy time (share of the busy time before -> with 0061; the
shares grow as the total shrinks):

| function (guest address) | before | 0061 | function | before | 0061 | function | before | 0061 |
|---|---|---|---|---|---|---|---|---|
| 0x355C70 | 3.8 % | 4.6 % | 0x36A758 | 0.8 % | 0.9 % | 0x1551B0 | 0.6 % | 1.0 % |
| 0x355B34 | 2.2 % | 3.1 % | 0x36A7C8 | 0.7 % | 0.9 % | 0x397AF8 | 0.5 % | 0.5 % |
| 0x36AFB8 | 1.8 % | 2.3 % | 0x3A6A40 | 0.7 % | 0.8 % | 0x391728 | 0.5 % | 1.0 % |
| 0x35375C | 1.6 % | 2.1 % | 0x391A4C | 0.7 % | 0.8 % | 0x36991C | 0.5 % | 0.5 % |
| 0x3ADEC4 | 1.5 % | 2.5 % | 0x36A9E0 | 0.7 % | 0.6 % | 0x283CD0 | 0.5 % | 0.9 % |
| 0x07CB14 | 1.4 % | 1.2 % | 0x3524C4 | 0.7 % | 0.7 % | 0x35C230 | 0.5 % | 0.8 % |
| 0x36A8F4 | 0.9 % | 0.9 % | 0x0C5044 | 0.6 % | 0.5 % | 0x369430 | 0.4 % | 0.5 % |
| 0x3520D0 | 0.9 % | 1.1 % | 0x2B29A0 | 0.4 % | 0.5 % | 0x36AE60 | 0.4 % | 0.6 % |
| 0x354160 | 0.9 % | 1.4 % | 0x3694E8 | 0.4 % | 0.3 % | 0x351EBC | 0.4 % | 0.7 % |
| 0x3596C4 | 0.8 % | 1.0 % | 0x0F66CC | 0.4 % | 0.5 % | 0x389788 | 0.4 % | 0.3 % |

The top ones are the draw packet writers (`0x355C70` and `0x355B34`, the
16-byte packet moves: byte loops with the guest registers in memory and two
reservation-bitmap checks per store), the draw-list append `0x354160`, and
the vector math around `0x36A758`..`0x36AFB8`; by subtree the fighters' model
draw (`0x387324`, 15 %) and the scene update (`0x10BD8`, 18 %).

Online (rollback, the default, at RTT 100 ms, 8 logical processors each),
on top of that:

| what | share of the busy time | |
|---|---|---|
| **indirect calls on the full path**: the rollback layer installs `ps3_icall_hook` for the session, and with a hook every indirect call took `ps3_indirect_call_impl` -- a dozen environment probes and the uncached 3 MB hash lookup | **7 %** (5.5 % in it, 1.3 % in the hook) | |
| rollback snapshots (`state_commit`) | 11-12 % | 0.49-0.60 ms per commit, ~2.2 commits per frame, 160-330 pages (0.6-1.3 MB) each; of a commit 0.27-0.35 ms is `GetWriteWatch` (the kernel's walk over the 105 MB state, 27,000 pages, and its TLB shootdowns: 0.14 ms with no other thread running, 0.27 ms with six, in a stand-alone test; one call or seven, with or without a separate reset: the same) and 0.17-0.27 ms the two page copies. About 90 % of it is the early commit, which runs while the frame waits for its translation; the commit at the frame boundary, on the critical path, is ~0.08 ms per frame |
| state hashes | 0.1 % | the gameplay hash (`rb::state_game_hash`, ~25 KB) ~7 us per frame |
| re-simulation | | 1.7-2.2 ms per re-simulated frame, 0.2-0.4 ms per displayed frame on average at RTT 100 |

### What changed (ps3recomp patch 0061)

| change | switch | effect |
|---|---|---|
| **lwmutex without a kernel call while it is free** (`runtime/ppu/ppu_lwm_fast.h`): an atomic word per lwmutex; a locker that finds it held sleeps on a condition variable; an unlock with waiters hands the lock to one of them (it stays locked, as the semaphore's release to a waiting thread did and as the PS3's kernel does). Any thread may unlock, a timed-out lock takes nothing, unlocking a free lock leaves it free -- as before. The guest's owner/recursion words are written as before | `PS3_LWM_FAST=0` | the 32 % above (1.7 ms of kernel calls per frame here), and the same on every thread that takes lwmutexes (the draw thread, the sound threads) |
| **The indirect-call fast path with a hook installed**: the hook is consulted there, with the same target, at the same point and with the same one-shot bypass as on the full path (which now only sees unregistered or null targets and the diagnostics) | `PS3_ICALL_HOOK_FAST=0` | the 7 % of the online busy time above |
| HLE dispatch: the registered handlers by index (rebuilt when one is added; the first registration of a NID still wins), the GCM pump returns at once when nothing is pending, the call-site memo of the breadcrumb 64 -> 1024 entries | -- | HLE dispatch 8.7 % -> 3.6 % of the busy time |
| `-mcx16` for the runtime and `src/` (CMake, clang only): the MSVC STL gives every `<atomic>` function `target("cx16")`, and clang never inlines a function with target features its caller lacks -- every `std::atomic` load, store and compare-exchange in the runtime was an out-of-line call. Every x64 CPU Windows 10/11 runs on has CMPXCHG16B. The lifted code keeps its options | -- | the calls become the instructions they wrap |
| Profiler: `PS3_HOST_PROF_WHO=<name>`, `PS3_HOST_PROF_DEPTH`, `PS3_HOST_PROF_US`; `PS3_GAME_THREAD_LOG` | off unless set | measurements only |

Tried and left out: forcing the VMX float helpers inline made the functions
that use them slower (13.8 % -> 16.2 % of the busy time; register pressure in
the large lifted functions). The lifter is unchanged: the hot lifted loops
(guest registers kept in `ctx`, two reservation-bitmap checks per store) would
need register promotion and alias information, not a clearly safe change.
The snapshot's copies could be halved (a shadow of page pointers), but nine
tenths of them run in the flip wait already, and `GetWriteWatch`'s cost is
the kernel's, the same for every call shape.

Nothing here changes what the game computes: no lifted code, no guest-visible
value, no floating point; the lwmutex keeps mutual exclusion and hands a
contended lock on in turn, only faster when nobody waits.

### Results

Per displayed frame, the game's main thread, ms. "CPU" is its thread time
(its own work), "game part" the wall time from the frame's release to its
flip request (what the frame's translation waits for: the work plus the
waits for the draw thread and the skinning jobs). Paired runs, the two
builds at the same time, swapped every round; "before" is the series to 0059
with the measuring tools only, "0061" the final build. Ranges are the
rounds, the value in brackets their median.

Offline fight, 8 logical processors each (4 cores / 8 threads, the two
halves of the second CCD), 4 rounds, 12-17 other processors busy:

| | before | 0061 |
|---|---|---|
| CPU, median | 6.11-7.32 (6.27) | **4.52-5.49 (4.56)** |
| CPU, p99 | 7.31-8.94 (8.07) | **5.73-6.88 (6.06)** |
| game part, median | 6.21-8.40 (6.56) | **5.48-7.49 (5.64)** |
| game part, p99 | 8.64-13.57 (9.95) | **7.58-12.93 (8.87)** |
| draw thread CPU (`NU::Draw::RequestManager`) | 3.0-3.5 | 2.7-3.1 |

On 16 logical processors (8 rounds, 14-24 other processors busy) the CPU
median went 5.98-8.07 (7.2) -> 4.87-6.19 (5.7). The game part gains less
than the CPU: with its own work done sooner, the main thread waits longer for
the draw thread (`sys_cond_wait`, 0.37 -> 0.56 ms per frame) -- that thread
is the next limit (lifted code, 92 % of its time).

Online, rollback (the default) at RTT 100 ms +-5, 3 % loss, one match per
run, host and joiner on 8 logical processors each, 2 rounds (host / joiner
values together), 17-23 other processors busy:

| | before | 0061 |
|---|---|---|
| CPU, median | 9.04-10.77 | **5.95-6.70** |
| CPU, p99 | 17.8-20.1 | **11.9-13.7** |
| game part, median | 8.8-11.9 | **6.5-7.3** |
| game part, p99 | 17.9-22.4 | **12.6-14.9** |
| displayed frame time, p99 | 24.9-29.7 | **22.6-23.1** |
| match fps | 54.9-58.0 | **57.5-58.8** |

A slower PC by the test hooks of patch 0059 (+10 ms game, +2 ms
translation, 8 logical processors, offline): 41.8 -> 44.0 fps. That stand-in
adds a fixed 10 ms, so it understates the gain: on a core half as fast, the
kernel calls and the dispatch overhead that are gone took twice as long.

### Same game

Nothing of what the game computes changed, and two PCs with and without
0061 play each other. Proof (`tools/rollback_net_test.py`, three matches per
run: Asuka vs Lili stage 20, then Lili vs Dragunov stage 24 and its rematch;
RTT 100 / 3 % loss for rollback, RTT 30 / 1 % loss for lockstep):

| pair (host / joiner) | mode | frames compared per side | result |
|---|---|---|---|
| 0061 / 0061 (twice) | rollback | 16,200 | 0 mismatching frames, the same three result hashes on both PCs |
| 0061 / 0061 (twice) | lockstep | 16,200 | the same |
| 0061 / main (twice), main / 0061 | rollback | 16,200 | the same |
| 0061 / main, main / 0061 (twice) | lockstep | 16,200 | the same |

"main" is main's own build (series to 0053, its CMake) from the same lift.
Of each "twice", one run used the build before the lock moved into its own
header (the same code).
The rollback runs had 450-1,870 rollbacks per side (up to 7,378 re-simulated
frames). The online measurements above were in sync too. Smoke quick PASS
(one fps WARN under load in practice-select, as before), `tests/` OK,
`tests/test_lwm_fast.py` runs the lock's own stress test (8 threads, every
lock path, hand-over, timeouts, unlock by another thread).

### What is left

The main thread is now ~83 % lifted code. Its profile is flat (the 30
hottest functions are a third of the busy time); the biggest single items are the
draw packet writers and the out-of-line VMX helpers (7 %). Online, the
snapshots (11-12 % of the busy time, nine tenths of it in the flip wait) and
re-simulation (1.7-2.2 ms per re-simulated frame) remain; hashing is under
0.1 ms a frame in both modes (lockstep: the netplay frame start, hash
included, ~10 us). The draw thread's wait is the next step for the game
part.
## SPU side on weak PCs (patch 0064, branch `spu-perf`)

Players on 4-core / 4-thread laptops (i5-7300HQ) see ~40 fps in fights.
The game's SPU work runs as lifted SPU code on host threads: the **sound
core** (`bnuscore`, one thread, a 5.33 ms tick 187.5 times a second) and the
SPURS **skinning jobs** (`skin1x`/`skin4x`, ~390 jobs per fight frame on the
walker `spurs-chain` and the `spurs-job` workers, then the small `jcsignal`
job that wakes the game). Before this patch, on 4 logical processors, that
was ~47 % of all the game's CPU time: the sound core alone took 60-65 % of a
processor -- more than the game's main thread (~45 %) -- and the skinning
~9 ms of CPU per frame.

### Where the time went

Measured with `tools/thread_sampler.py` (new: samples a thread's
instruction pointer and resolves it with `llvm-symbolizer` against an exe
built with line tables, inlined helpers included), `SPU_PROF=1` (new, below)
and a `PS3_SCHED_TRACE`:

- **Sound core**: half of its time in the SPU_NEAR_FLOAT float ops
  (`spu_fa`/`fs`/`fm`/`fma`, ~22 instructions per operation for the SPU's
  zero and extended-range rules); ~8 % in the two hooks every transfer
  between lifted functions called (`yz_lockstep_tick`,
  `spu_task_launch_check`: calls and env-cached switches); the local-store
  accessors' debug hook (one load and a branch, but a call the compiler cannot
  see into, so the register file was reloaded from memory after every
  local-store access); a debug scan of every DMA PUT for a crash in another
  title (`POISON-DMA`).
- **Skinning jobs**: `spu_rotqby` was a quarter of a job -- on x86 the byte
  rotates, shifts and the `cwd` family were scalar byte loops of 90-200
  instructions; every job ends in a halt, and MSVC's `longjmp` unwinds the
  frames it skips (~0.8 us of a ~25 us job); the POISON scan.
- **The game waiting**: the main thread kicks the chain, works ~3.5 ms, then
  blocks until the list is done. On 4 processors it blocked on ~60 % of
  fight frames, 1.3 ms at the median, 2.8 ms at p90, its processor idle
  meanwhile. The SPU threads themselves sleep properly (no spinning: the
  sound core waits on its event queue, the job threads on events/condition
  variables); kick -> first job 0.03-0.5 ms.

### What changed

| change | switch | effect |
|---|---|---|
| x86 forms of the byte permutes: `rotqby`, `rotqbyi`, `shlqby`, `shlqbyi`, `rotqbybi`, `shlqbybi`, `rotqmby`, `rotqmbyi`, `rotqmbybi` are one `pshufb` with an index built from the SPU byte arithmetic; `cbd/chd/cwd/cdd` and the x forms a compare + blend; `fsm/fsmh/fsmb` a compare; `shufb` without its three byte swaps (16 -> 6 instructions) | compile-time (`SPU_SCALAR_HELPERS` = the loops) | skinning job ~25 -> ~10 us |
| SPU_NEAR_FLOAT ops in about half the instructions: exponent tests on `abs(x)` as signed compares; no test of the operands for exponent 255 (an Inf/NaN operand always gives an Inf/NaN result, which sends the vector to the exact path as before); the exact path a cold call that returns in a register | -- | sound core -30 % |
| Lifted images are compiled with `SPU_LS_NO_HOOKS`: no debug hooks in `spu_ls_read128/write128` (the runtime's own accessors keep them) | CMake / `build_game_dll.py` define | the compiler keeps SPU registers in host registers across loads |
| The per-transfer hooks inline: with none of their diagnostics armed they are the stack-reset check (only with entries registered), the step count and the LS-0 job end | `SPU_LOCKSTEP`, `SPU_EXITTRACE`, ... arm the old path | sound core ~-8 % |
| The halt landing pad's `longjmp` does not unwind (the jmp_buf's Frame set to 0; the unwinding jump stays when user shadow stacks (CET) are on) | `PS3_SPU_HALT_UNWIND=1` | ~0.8 us per job |
| The POISON-DMA scan of every PUT is off | `SPU_POISON_DMA=1` | ~3 % of a job |
| **The waiting PPU thread runs jobs**: a thread about to block in `sys_event_queue_receive` on a queue SPURS attached first takes jobs from the open job list, like one more worker, and blocks only for the jobs still running elsewhere; a batch is opened without workers too (2-3 processors) | `SPURS_JOB_HELP=0` | on 4 processors the main thread ran ~3 jobs per frame and blocked 0.00-0.01 ms (was 0.65-1.2 ms per frame) |
| Diagnostics: `SPU_PROF=1` (per job binary jobs/time per walk, list wall time, kick -> start, the waiting thread's jobs and blocked time, every 600 walks), `SPURS_JOB_HASH=1` (FNV hash of every byte the jobs PUT, one `[spu-hash]` line per walk), `SPU_SELFCHECK` (compile the lifted SPU code with it: every rewritten helper also runs the code it replaced and counts differences) | off | -- |

Thread counts are unchanged (they come from 0027/0047: on 4 processors the
walker and one worker, 8 job threads from 16); with the waiting game thread
helping, a third thread takes jobs exactly when the game would otherwise sit
idle. Priorities unchanged.

### Results

Paired runs, `tools/fight_bench.py --polite` (Lili vs Asuka, stage 20,
window fight start +24..42 s), before = main's series plus the `SPU_PROF`/
`SPURS_JOB_HASH` instrumentation with `SPURS_JOB_HELP=0`, after = 0064,
started together on two halves (4 processors: 8-11 / 12-15, 16: 0-15 /
16-31), the halves swapped every round. Other agents' games kept 16-26
processors busy, so the fps are this PC under load -- a weaker PC -- not a
quiet 7950X. Median (range) over the rounds:

| | runs | fps | frames > 17.5 ms per 1000 | p99 ms | game CPU ms per frame | sound core: share of a processor (ms per 5.33 ms tick) | skinning: CPU ms per frame (threads) | main thread ms per frame |
|---|---|---|---|---|---|---|---|---|
| 4 processors, before | 4 | 38.5 (37.3-45.1) | 893 | 37.6 | 47.5 | 64 % (3.39) | 8.79 (2) | 8.8 |
| 4 processors, after | 4 | **55.6** (46.9-57.4) | 378 | 32.6 | **31.5** | **36 %** (1.92) | **3.32** (2) | 8.8 |
| 4, power saving (`PS3_LAPTOP=1`), before | 2 | 50.4 (41.5-59.2) | 525 | 34.0 | 43.1 | 58 % (3.10) | 9.24 (2) | 8.4 |
| 4, power saving, after | 2 | **58.0** (57.1-58.8) | 330 | 30.5 | **30.9** | **35 %** (1.86) | **3.22** (2) | 8.3 |
| 16 processors, before | 2 | 59.96 | 182 | 19.0 | 35.7 | 52 % (2.78) | 8.84 (8) | 6.9 |
| 16 processors, after | 2 | 59.95 | 185 | 18.9 | **28.6** | **33 %** (1.76) | **3.93** (8) | 7.3 |

**The pool stage (stage id 30: the poolside with the crowd dancing round the
pool; a player on a 4-core i5-7300HQ laptop: "55-60 fps, but on stages with
lots of 3D models like the pool stage it drops considerably").** The crowd is
skinned in the same job list: ~420 jobs a fight frame against ~390 on stage
20, so 7 % more skinning, and the list ran longer than the game's own work
before it waited -- on 4 processors it blocked 1.0-1.6 ms a frame (2.3 ms in
one earlier run) where stage 20 blocked 0.65-1.2. Same paired setup, `--fight
lil,ask,30,3`, 27-30 other processors busy (so these fps are a much weaker
PC than this one):

| pool stage, 4 processors | runs | fps | frames > 17.5 ms per 1000 | p99 ms | game CPU ms per frame | sound core | skinning CPU ms per frame | skinning job (us) | list wall time | game thread blocked per frame |
|---|---|---|---|---|---|---|---|---|---|---|
| before | 4 + 2 | 31.9 (20.8-42.2); 37.4 with `SPU_PROF` | 975; 903 | 53.4; 44.3 | 55.1; 48.7 | 65 % | 10.8 | 28.2-30.2 | 6.0-6.8 ms | 1.0-1.6 ms |
| after | 4 + 2 | **41.0** (38.3-44.6); **52.9** with `SPU_PROF` | 754; 437 | 46.1; 35.7 | **34.4; 30.9** | **36 %** | **3.9** | **10.0-11.4** | **2.3-2.4 ms** | **0.01 ms** (ran 2-5 jobs itself) |

On a CPU with half this one's speed per core the before list would take
~12 ms of the frame on two threads (24 ms of CPU) while the game's own work
before the wait is ~7 ms: ~5 ms of every pool frame spent waiting -- and the sound core alone
would need ~1.3 processors (more than its 5.33 ms tick). After: ~8 ms of CPU
over three threads, done before the game needs it, and the sound core ~0.7
of a processor.

Per job and per frame (`SPU_PROF=1`, one 600-walk window per run):

| | skinning job (us) | jobs per frame | skinning CPU per frame | list wall time | game thread: jobs run / blocked per frame |
|---|---|---|---|---|---|
| 4 processors, before | 26.4-26.7 | 391 | 10.3-10.5 ms | 5.6 ms | 0 / 0.65-1.22 ms (0.4-0.7 waits) |
| 4 processors, after | 9.9-10.6 | 390 | 3.9-4.2 ms | 2.3-2.6 ms | 2.6-3.1 / 0.00-0.01 ms |
| 16 processors, before | 24.2-24.4 | 390 | 9.4-9.5 ms | 1.3-1.6 ms | 0 / 0 |
| 16 processors, after | 9.5-10.0 | 390 | 3.7-3.9 ms | 0.7-0.8 ms | 0 / 0 |

The `jcsignal` job is 20-28 us either way (its time is the event it sends).
The SPU threads' context switches fell from ~1,050 to ~750 a second (4
processors). One "after" run in ~36 had the sound core at 95 % of a processor
from its boot on (late audio blocks during the title). Hunted afterwards with
72 boots, 3 at a time on this loaded PC: new and old build 36 each, 4, 8 and
16 processors, power saving on and off, `SPU_PROF=1`, the sound core's CPU
logged every second from boot (a watcher would have sampled it with
`tools/thread_sampler.py` above 75 % for 3 s):

| build | runs | sound core, fight window: median (max) | highest 1-s share from boot | seconds above 75 % | runs with late audio blocks (blocks) |
|---|---|---|---|---|---|
| new | 36 | 37 % (42 %) | 55 % | 0 of 2,167 | 4 (70) |
| old | 36 | 66 % (71 %) | 83 % | 66 of 2,176 | 21 (709) |

It never came back (with the 16 earlier checks: 1 in ~88 boots of the new
build). In the outlier run itself the job lists and the waiting game thread
looked like every other run (10.4-10.6 us per job, 0.00-0.01 ms blocked), and
the sound core was already hot before the first skinning list ran; the
job-help path only touches threads waiting on a queue SPURS attached (queue 1),
never the sound core (it waits on its own queue, 5). Most likely the PC (its
processors were shared with 25-30 others' processes); if a player's
`[cellAudio] sound glitches` lines ever show it, `tools/thread_sampler.py
--threads spu` on that game names the code.

### The same results, bit for bit

- The helpers against the code they replace, exactly: `tests/run_ps3recomp_tests.py`
  `spu_int_sse` (every shift count and position, every fsm selector, shufb
  with and without special selectors: 3.9 M checks) and `spu_near_float_sse`
  (the 0041 code copied in; every pair of operand exponents plus 3 M random
  vectors biased to zero/denormal/overflow/cancellation: 19.3 M checks).
- In the game: a `SPU_SELFCHECK` build ran boot, title, select and a fight --
  **5.86 billion** helper calls on real data (sound core fa/fs/fm/fma/fnms
  2.8 G, shufb 2.0 G, rotqby 0.57 G, ...), **0 differences**.
- Lockstep pairs, new host against a before joiner (two pairs, three
  `T5_NET_SHOT` frame dumps each, all six surfaces): 0 mismatching frames
  and the same result hash; 3 of the 6 shots byte-identical in every surface,
  one more identical except Lili's hair strands (secondary motion). The
  others differ the way two games of the *same* build differ: the fight
  camera is not kept equal between two games (two same-build pairs, old/old
  and new/new: 0 of 6 shots identical). Likewise `SPURS_JOB_HASH`: 4,498 of
  6,792 and 3,957 of 6,854 skinning walks gave the same hash on both sides
  (~3.2 M jobs' output byte-identical); the same-build pairs, whose cameras
  had drifted apart, matched 0 walks.
- Rollback pairs (RTT 150, 3 % loss, 500-570 rollbacks a side): new/new,
  new host/before joiner and before host/new joiner, 0 mismatching frames,
  the same result hash both sides; lockstep new/new the same.
- Nothing here reaches game state: the skinned vertices are only drawn, and
  the sound core's samples and replies are the same bits; the game thread
  running jobs changes which thread computes them, not what.
- Smoke quick PASS (audio PASS: 0 % silent blocks in fights); `tests/` OK.

### Not done

- The SPU_NEAR_FLOAT operand tests (zero for a denormal operand) are still
  done on every operand; values that come straight from another float op
  are already flushed. Knowing that needs the lifter (~10 % of the sound core
  at most: an experiment without them took 10-15 % off).
- Job staging (copying the 17 KB binary and clearing the job's regions per
  job, ~12 % of a job) and the 8-byte guest-memory copy loops (~5 %).
- Not tried on a real 4-core laptop or an APU.
## Thread placement (patch 0065, branch `sched-perf`)

Player report: an i5-7300HQ laptop (4 cores, 4 threads, no SMT) plays fights
at about 40 fps. This section is the study of where the game's threads run,
at which priority and how many of them there are -- on that CPU and on kinds
this PC does not have (Intel hybrid) or has only in part (two CCDs, SMT).

**Result:** on 4 processors slowed to a ~40 fps stand-in, fights run 8.6 %
faster (39.6 -> 43.0 fps, faster in 8 of 8 paired rounds, p99 35.9 -> 34.0
ms, a third fewer late audio blocks), on the pool stage (id 30, its crowd
of party guests) 22 % faster (8 of 8): one more skinning thread and the
game's own threads one step above its helpers. On all 32 processors of this
busy PC the game held 59.95 fps where it had dropped to 42-54. Hybrid CPUs get the performance cores
for the frame's threads, two-CCD Ryzens keep them on one CCD, the main thread
and the translation never share a core; the log says all of it.

### The threads of a fight

`tools/fight_bench.py`, 4 cores / 4 threads (affinity 0x55), the PC busy with
other programs (39 fps): CPU per frame of every thread and how it waits.
Priorities are relative to the process class (+1 above normal, +2 highest).

| thread | what it does | CPU per frame | priority before -> 0065 | how it waits |
|---|---|---|---|---|
| `spu` | the SPU sound core (lifted DSP), 187.5 ticks a second | 15.4 ms (0.6 of a core, fixed per second) | +2 | its mailbox: condition variable (10 ms re-poll) |
| `main` | the game's main PPU thread: game logic, kicks the skinning, builds the RSX commands | 8.5 ms | +1 -> +2 | lv2 cond / semaphore / event queue (its helper threads, the skinning), the flip (WaitOnAddress, 0047) |
| `ticker` | vblank clock, FIFO walk = render translation, present | 4.4 ms | +2 | high-resolution timer + FIFO kick event, polls the last 250 us before a tick |
| `spurs-chain` | the skinning job chain's walker; takes jobs itself | 4.1 ms | +1 | an event per chain |
| `spurs-job` (1 on 4 cores; 0065: 2) | skinning jobs | 3.6 ms | +1 | condition variable per job list |
| `NU::Draw::RequestManager` | game thread (lv2 priority 1001): the main thread hands it draw work and waits for it | 3.4 ms | +1 -> +2 | lv2 cond |
| `rsx-vertex` | vertex fetch for the translation | 2.8 ms | +1 | 300 PAUSEs, then WaitOnAddress |
| `pad sampler` | 1 ms pad / keyboard sampling (tap latch) | 2.5 ms with the bench's script file; 1-3 % of a core with a real pad | +2 | high-resolution timer |
| `bnusCoreUpdateThread`, `CnuSound2Thread`, `bnusCoreDecoder*` | the game's sound threads | 0.3 ms | +1 -> +2 | lv2 waits |
| `audio-mix` | cellAudio mixer | 0.07 ms | time-critical | high-resolution timer to the next block |
| `keyread`, `NU::File::RequestManager`, `NU::System::RenderDuration`, `NU::Draw::Geometry::RequestManager`, `particle` | game threads (lv2 1000-1001) | ~0 | +1 -> +2 | lv2 waits |
| loaders: `ZsAread`, `TNUD::ASync`, `decoder`, `data check`, http | lv2 priority >= 1002 | 0 | 0 | semaphores |
| `audio-device`, PSO writer, prewarm, replay writer, pad hot-plug | background | ~0 | -1 (EcoQoS with power saving) | events, timers |
| `netplay-rx`, `netplay-tick` (online) | receive inputs, keepalives | ~0 | 0 -> +2 / +1 | `recvfrom`, 50 ms sleep |
| D3D12 driver threads | | 0.07 ms | -- | -- |

Nothing spins in a fight on a small CPU: sub-millisecond sleeps use the timer
below 24 logical processors (0047), the flip wait sleeps until the flip, the
vertex worker's 300 PAUSEs bridge two draws of one walk. A trace
(`PS3_SCHED_TRACE`, 4 processors, PC busy) shows the frame's critical path:
in its game part the main thread waits ~26 ms of a 40 ms frame in lv2
`sys_cond_wait` for `NU::Draw::RequestManager` and ~8 ms for an lwmutex that
thread holds -- the two hand the frame back and forth -- then the skinning
and the translation; the sound core runs beside them.

### What the scheduler did, CPU by CPU (before 0065)

**(a) 4 cores / 4 threads.** CPU budget 4 (affinity mask): 2 SPURS job
threads (walker + 1 worker), 1 vertex worker, sub-ms sleeps on the timer, no
ideal processors. Oversubscribed? On this PC's ~5 GHz cores the game uses
1.5-1.8 of its 4 processors; on cores 2-2.5x slower the same work is 3.5-4.5
processors -- yes, on the player's PC every thread competes. The workers ran
at +1, the same level as the main thread and the game's own threads; the
translation (+2) was above them. Making the workers lower is the obvious fix
and it is wrong: at below normal -15 % (4 of 4 rounds), at normal -6 % -- the
main thread waits for the skinning, and lower workers then lose their
processor to every other program. Raising the main thread alone did nothing
(+0.1 %): it waits for its helper threads. What helped: one more job thread,
and the main thread *with* the game's other threads one step up.

**(b) Intel hybrid.** EfficiencyClass (`GetSystemCpuSetInformation`) was read
only to rank cores for the opt-in `PS3_SCHED_CPUS=fast` and
`PS3_SCHED_IDEAL=1` (which ranked the whole PC, not the affinity mask).
Nothing kept the main thread or the translation off the efficiency cores:
Windows' Thread Director decides, and with the performance cores busy (our
own workers among them) it moves threads to the E-cores. EcoQoS: the process
opts out of power throttling (EXECUTION_SPEED off), and only background
threads (audio device, PSO writer, trace) get EcoQoS, with power saving --
none of the frame's threads. That part was right.

**(c) Two CCDs (7950X).** Nothing by default: the main thread, the
translation and the game's threads wherever Windows put them, their
hand-offs (cond signals, the command buffer, the flip) crossing between the
two caches.

**(d) SMT.** Nothing kept the main thread and the translation apart; Windows
prefers an idle core, but its default ideal processors can put both on one
core's two threads.

### What changed

`runtime/platform/host_sched_plan.h` (new: pure functions over the processor
table, unit-tested) makes one plan at start; `host_sched.c` applies it to each
thread as it starts.

| change | for | switch |
|---|---|---|
| **The game's own threads one step up**: the main thread and every guest thread of lv2 priority < 1002 (draw request managers, sound threads; their order among themselves stays the PS3's) +1 -> +2, above the SPURS and vertex workers (+1); the translation and the sound core stay +2 | everyone | `PS3_SCHED_PRIO_MAIN`, `_PPU`, `_PPUHI` (=1: before) |
| **SPURS job threads**: half the logical processors or one per core but the main thread's, whichever is more -- 3 instead of 2 on 4 cores without SMT, 5 instead of 3 on 6c/6t; SMT CPUs unchanged | CPUs without SMT | `SPURS_JOB_THREADS` |
| **Performance cores only** for the main thread, the game's threads, the translation, the sound core and the vertex worker (the translation waits for it): a CPU set (`SetThreadSelectedCpuSets`) of the processors with the highest EfficiencyClass. The skinning workers may use every core (hundreds of small jobs dealt out as they finish) but a low-power island's | Intel 12th gen and later, Core Ultra | `PS3_SCHED_PLACE=0` |
| **One cache group**: with several last-level caches the main thread, the game's threads, the translation and the sound core stay in the group with the larger L3 when the sizes differ (X3D's V-Cache CCD), else the one holding the best-ranked core -- if it has 6 cores or more (Ryzen 3000's 4-core CCXs do not). Workers on both | two-CCD Ryzens; Core Ultra (its low-power island stays out) | `PS3_SCHED_PLACE=0` |
| **Ideal processors**: main thread, translation and sound core on three different physical cores, best-ranked first (CPPC preferred cores, Turbo Boost Max), processor 0's core last (it takes most device interrupts and DPCs; on a CPU that ranks no core, like the i5-7300HQ, "by number" put the main thread there) | everyone | `PS3_SCHED_IDEAL=0` |
| The frame's threads and workers say "never EcoQoS" for themselves (`ThreadPowerThrottling`, EXECUTION_SPEED off) besides the process-wide opt-out | hybrids, an older Windows where the process opt-out fails | `PS3_SCHED_THROTTLE=0` |
| The vertex workers go through `host_sched` (`PS3_SCHED_PRIO_VERTEX`, CPU set) | -- | -- |
| Online: the netplay receive thread at +2 (was normal: an input packet could wait a time slice behind the game's threads), the tick thread +1, both named | online | -- |
| `[sched] processors:` / `[sched] placement:` lines and one line each for the main thread, the translation and the sound core (priority, ideal processor, CPU set, EcoQoS, whether Windows took each); the problem report keeps them | everyone | -- |

This PC limited to 4 cores / 4 threads (0x5500):

    [sched] processors: 4 logical, 4 cores (of 32), no SMT, small; one core type; one cache group
    [sched] placement: game thread, translation, sound core on any processor, ideal LP 10 / 8 / 14; game's other threads anywhere
    [sched] placement: workers anywhere; SPURS 3 at a time, vertex workers 1; priorities: game +2, translation +2, sound +2, workers +1/+1
    [sched] game thread 'main': priority +2, ideal processor LP 10 (ok), CPU set none, EcoQoS never (ok)

All 32 processors:

    [sched] processors: 32 logical, 16 cores (of 32), SMT; one core type; 2 cache groups, the game in group 0 (LP 0-15, 8 cores: best-ranked core)
    [sched] placement: game thread, translation, sound core on LP 0-15 (one cache group), ideal LP 6 / 10 / 4; game's other threads the same
    [sched] placement: workers anywhere; SPURS 12 at a time, vertex workers 3; priorities: game +2, translation +2, sound +2, workers +1/+1

A 12700H as the unit test builds it: the frame on the P-cores LP 0-11, ideal
LP 2 / 4 / 6 (core 2 its favoured core, processor 0's core last), vertex
fetch on LP 0-11, skinning anywhere.

Tried and dropped:

- Workers off the game's cores (a CPU set without the main thread's and the
  translation's cores, both their threads, from 6 cores with SMT): on 6c/12t
  and 8c/16t the game took 8-13 % more CPU per frame (35.7 -> 40.3 and 35.2
  -> 38.0 ms), the translation got 0.2-0.6 ms longer and context switches
  went up; other programs' load was higher in 7 of those 8 runs (most
  likely they moved onto the freed cores) and the workers crowded the rest. The ideal processors keep the main thread and the
  translation apart without it.
- The workers in the CCD too, sized from it (8 job threads, 1 vertex worker
  instead of 12 / 3 at 32 processors): the translation 2.7 -> 3.6 ms.
- The translation waiting for a vertex worker's last job by WaitOnAddress
  instead of spinning: translation 2.9 -> 4.7 ms in a paired round under
  load (the wake-up came later than the spin noticed the job).

### How it was measured

`tools/slow_core.py` (new): slower processors on this PC. One busy process per
logical processor of a mask, each pinned to its processor at time-critical
priority (above every thread of a game started below normal), all taking
their processor for the first part of each 4 ms period on the same clock --
the game keeps all its processors for the rest, every thread slowed alike
(`--busy 40` takes ~30-35 % of the time; Windows' timers wake late). Not
exact: a thread frozen for 2 ms can hold a lock another thread needs, which a
slow core does not do.

Paired runs: two configurations at the same time on two 4-processor masks, 4
cores without SMT each, swapped every round, each with its own slow_core
`--busy 40`; fps over fight start +24..42 s. First the two CCDs (0x55 /
0x550000), then -- another agent's pinned games loaded CCD1 -- both on CCD0
(0x55 / 0x5500). Other agents' games kept 11-31 of the 32 processors busy (a
round starts once at most 22 are busy and at most 2 compilers run, or after
4 minutes). The mask alone moved fps by 5-20 % from round to round
(processor 0, in 0x55, was the slower side in most rounds), so only the
geometric mean over swapped rounds compares two configurations.

### Results

4 cores / 4 threads, slow_core `--busy 40` (fights at 30-55 fps), Lili vs Asuka on stage 20 unless the row says otherwise:

| B against A | masks | rounds | B faster in | fps B / A |
|---|---|---|---|---|
| SPURS workers below normal (-1) against +1 (before 0065) | CCDs | 4 | 0 | -15.0 % |
| SPURS workers normal (0) against +1 | CCDs | 4 | 1 | -5.7 % |
| 3 SPURS job threads against 2 (before 0065) | CCDs | 4 | 4 | +9.4 % |
| main thread +2 alone | CCDs | 4 | 3 | +0.1 % |
| 0065 draft with 2 job threads against 3 | CCD0 | 6 | 2 | -4.5 % |
| 0065 draft without ideal processors | CCD0 | 6 | 3 | +0.4 % |
| 0065 draft with the game's threads +2 | CCD0 | 6 | 3 | +3.5 %; late audio blocks 917 -> 102 |
| **0065 against before** | CCD0 | 8 | **8** | **+8.6 %**: 39.6 -> 43.0 fps (mean), p99 35.9 -> 34.0 ms, 42.0 -> 40.7 ms CPU per frame, late audio blocks 324 -> 216 |
| **0065 against before, the pool stage** (id 30: the crowd of party guests around the pool, the stage a 4c/4t player saw drop) | CCD0 | 8 | **8** | **+22.3 %**: 34.8 -> 41.0 fps (mean; the six rounds at 40-58 fps 41.9 -> 48.6), p99 36.4 -> 33.0 ms, 45.2 -> 41.4 ms CPU per frame |
| the same without slow_core (the other agents' load only: 28 of 32 processors busy) | CCD0 | 6 | **6** | **+19.8 %**: 31.3 -> 36.8 fps (mean), p99 88 -> 54 ms, 51.3 -> 48.3 ms CPU per frame |

Bigger CPUs, without slow_core (the CPU per frame of the whole game and of
the walker, `fifo_cpu_us`, are means over the runs):

| CPU (affinity) | how | fps before -> 0065 | p99 ms | CPU ms per frame | walker ms | other programs (processors) |
|---|---|---|---|---|---|---|
| 8c/16t (0x0F0F0F0F / 0xF0F0F0F0: 4 cores of each CCD, so no cache group of 6) | paired, swapped, 5 rounds | 59.10 -> 59.89 (lowest 57.7 -> 59.7) | 24.0 -> 19.0 | 37.5 -> 37.4 | 3.08 -> 2.98 | 18 |
| all 32 (7950X: the frame's threads on CCD0, workers on both) | one game at a time, alternating, 4 runs each | 48.7 -> 59.95 (every 0065 run 59.95) | 37.7 -> 18.5 | 55.4 -> 48.5 | 3.97 -> 3.75 | 16-29 |

(A sixth 8c/16t round ran while this branch's exe was being linked -- both games froze for 4 s -- and is left out.)

Online: a rollback pair (RTT 150 +-5 ms, 3 % loss, host on 4c/8t, joiner on
4c/4t) and a lockstep pair (RTT 30, 1 % loss, the masks swapped), one match
each: sync through frame 4199 0 mismatching frames on both sides of both
pairs, the same result hash (rollback `7756e4de9093d63d`, 559 / 581 rollbacks,
57-58 fps; lockstep `89e1a56b4f15809b`), no decode error or abort. Priorities
and placement are timing only: they never reach the game state.

### Not done

- No hybrid CPU here: (b) is unit-tested only (`tests/c/sched_plan_test.c`:
  12700H, 1215U, 13900K, Core Ultra 155H / 125H with the low-power island,
  7950X, 7950X3D, 7800X3D, 3700X, 4c/4t, 2c/4t, 4c/8t, 6c/6t, 6c/12t, masks
  across CCDs, processor 0 ranked first, 4,000 random tables against the
  rules every plan must keep). (c) and (d) ran on this 7950X under other
  agents' load (tables above); a two-CCD Ryzen on its own was not tried.
- A real i5-7300HQ: the slow_core stand-in slows every thread alike; a real
  Kaby Lake core is also slower per clock in the translation's hashing and the
  lifted code, which this cannot model. Its power saving (on by itself: a
  mobile processor) was off in these runs; at 4 processors it only stops the
  ticker's 250 us poll and puts background threads on EcoQoS.

## Combined 1.1.3 vs 1.1.2 (branch `perf-combined`)

The owner's goal: 60 fps on weak PCs. The reference player has an i5-7300HQ
laptop (4 cores, 4 threads, no SMT) with a GTX 1050 Ti at 720p Native: on
1.1.2 most stages ran at 55-60 fps, the pool stage (id 30, the crowd of
party guests) dropped a lot. The 1.1.3 patches above were each measured
alone. This section measures them together, against 1.1.2, and estimates
what is left on that laptop.

**Result.**

- On this PC, 4 cores with one thread each, the same fights at the same
  time: 1.1.3 needs **38-48 % less CPU per frame** for the whole game than
  1.1.2, the SPU side 57-65 % less, the main thread 8-23 % less; the
  frame's critical path (game part + translation) is **36-51 % shorter**.
  Pool stage: 52 -> 60 fps on the 4 cores, 29 -> 53 fps with the cores
  slowed.
- PGO (cpu-build-opt) on top: the main thread 2-10 % less CPU, the game
  part 7-9 % shorter; the frame rate moved within the noise; the draw
  thread gained nothing.
- **The i5-7300HQ (estimate): 1.1.3 with PGO runs the pool stage at about
  58-60 fps** (most likely ~59.7), stage 20 at 59-60. That is close, but not
  a locked 60: 1-5 % of the frames (up to ~22 % with the pessimistic
  assumptions) still run 1-5 ms past their 16.7 ms. A locked 60 on the pool
  stage needs the critical path about 15 % shorter (28 % in the pessimistic
  case).
- **What is left is one core's speed**, on two threads in series: the main
  thread's own work (the game's code, ~55 % of the critical path), the
  render translation (~30 %), and the main thread waiting for the game's
  draw thread (~20 %). The SPU side is off the critical path now (the main
  thread never waits for the skinning), and so is the GPU.

### The three builds

All three are built the way a player's game is (docs/RELEASE.md): a
runtime `t5dr.exe` compiled with `-DT5DR_GAME_DLL=ON` and the lifted code
compiled into `t5dr_game.dll` by that version's `tools/build_game_dll.py`,
x86-64-v3 (the i5-7300HQ has AVX2 as well), LLVM 23.1.3, from one lift (the
lifter is the same in both versions, sha1 `6bb0bf00`).

| | source | game DLL |
|---|---|---|
| A, 1.1.2 | tag `v1.1.2` (8eb6972): series to 0053 | 45.7 MB |
| B, 1.1.3 | integration-113 caa7158: + 0051, 0059, 0061, 0062, 0063, 0064, 0065 | 44.3 MB |
| C, 1.1.3 + PGO | B's `t5dr.exe`; the DLL built with cpu-build-opt's tool and its shipped profile (`tools/gamedll/t5dr_lifted.proftext`, four parts) | 36.9 MB |

integration-113 has moved on since (cpu-build-opt merged with this same
profile file; review-113's 0063 change moves the processor clock's first
PDH query off the vblank thread -- a one-time 0.3-0.4 s freeze ~30 s after
start, which came before the measuring window in every run here; security
review 3's `-fno-caret-diagnostics`, which gives the same objects). None of
it changes the numbers below.

### How it was measured

- `tools/fight_bench.py` (a copy that also takes the latency probe
  `PS3_LATENCY_LOG` for every build), `--polite` (below normal, muted), Lili
  vs Asuka, P1 attacking, window fight start +24..42 s, Native, a warm
  shader cache per build (`RSX_SHADER_CACHE_DIR`; a player's cache is warm
  after the first fight).
- **All three builds at the same time**, each on its own 4 cores with one
  logical processor per core (a 4c/4t CPU): 0x5500 (cores 4-7, CCD0),
  0x550000 (8-11) and 0x55000000 (12-15, CCD1); processor 0's core stays
  out. Round r puts build i on group (i + r) mod 3, so every build visits
  every group, and each round is a paired comparison of all three.
- **Slowed**: `tools/slow_core.py --busy 50` on each group (it took 33-43 %
  of the time under this load).
- The four conditions (stage 30, stage 30 slowed, stage 20, stage 20
  slowed) took turns round by round, 6 rounds each.
- The PC was shared the whole time: other agents' games, builds and test
  harnesses kept 16-31 of the 32 processors busy, and the SMT sibling of
  each test core was mostly 77-100 % busy (sampled in every round from the
  fourth on; 41-61 % in one sample before). The tables keep
  the rounds where other programs (without this bench's own games and
  slow_core) used at most 22.5 processors; the rest are listed at the end.
- A slowdown matched to the laptop (`--busy 38`, ~28 % taken) was started
  after the batch, but the PC stayed at 28-31 busy processors (slow_core
  itself then took only 12-30 %); it is left out.

Columns, per displayed frame, median over the rounds:

- fps and p99 frame time from the presents (as everywhere in this file);
- **frames late**: game frames (the main thread's frame start to the next,
  probe event B) longer than 17.5 ms, i.e. past their 16.7 ms vblank (the
  presents jitter around the vblank, so their own times do not show this);
- main thread: its CPU time (thread times; with 0064 it also runs a few
  skinning jobs);
- **game part** (B -> flip request F) and **translation** (F -> walker
  reached the flip X): in series, together the frame's critical path;
- SPU: CPU of the sound core thread (`spu`) + the skinning threads
  (`spurs-chain`, `spurs-job`);
- draw thread: `NU::Draw::RequestManager`, the game thread the main thread
  hands draw work to;
- game CPU: all the game's threads (with ~1.5 ms of the bench's own pad
  script sampler).

### Results

Pool stage (30), 4 cores, 3 rounds, other programs 18-21 processors:

| build | fps | p99 ms | frames late | main thread CPU ms | game part ms | translation ms | SPU CPU ms (sound + skinning) | draw thread ms | game CPU ms |
|---|---|---|---|---|---|---|---|---|---|
| 1.1.2 | 52.2 | 43.6 | 17 % | 6.09 | 10.52 | 3.11 | 18.7 (9.9 + 8.9) | 3.00 | 36.0 |
| 1.1.3 | **59.7** | 22.4 | 1 % | 5.09 | 6.20 | 2.78 | 8.5 (5.5 + 3.0) | 2.55 | 23.0 |
| 1.1.3 + PGO | **59.7** | 21.6 | 1 % | 4.54 | 5.91 | 2.72 | 8.2 (5.2 + 3.0) | 2.84 | 22.7 |

Pool stage, 4 cores slowed, 4 rounds, other programs 16-22 processors:

| build | fps | p99 ms | frames late | main thread CPU ms | game part ms | translation ms | SPU CPU ms (sound + skinning) | draw thread ms | game CPU ms |
|---|---|---|---|---|---|---|---|---|---|
| 1.1.2 | 29.0 | 51.0 | 100 % | 6.52 | 21.40 | 6.86 | 26.5 (18.0 + 8.5) | 3.07 | 45.6 |
| 1.1.3 | **52.6** | 29.6 | 56 % | 5.92 | 13.07 | 4.50 | 9.3 (6.3 + 3.1) | 2.97 | 25.0 |
| 1.1.3 + PGO | **52.6** | 25.8 | 67 % | 5.64 | 12.46 | 4.71 | 9.5 (6.3 + 3.2) | 2.93 | 25.9 |

Stage 20 (scrapyard), 4 cores, 3 rounds, other programs 18-21 processors:

| build | fps | p99 ms | frames late | main thread CPU ms | game part ms | translation ms | SPU CPU ms (sound + skinning) | draw thread ms | game CPU ms |
|---|---|---|---|---|---|---|---|---|---|
| 1.1.2 | 45.4 | 48.0 | 52 % | 7.49 | 13.80 | 3.34 | 19.1 (12.6 + 8.1) | 2.93 | 37.7 |
| 1.1.3 | **60.0** | 20.4 | 1 % | 5.95 | 7.36 | 2.84 | 8.1 (5.3 + 2.5) | 2.90 | 23.9 |
| 1.1.3 + PGO | **60.0** | 20.0 | 1 % | 5.42 | 6.70 | 2.81 | 8.1 (5.3 + 2.6) | 3.11 | 24.2 |

Stage 20, 4 cores slowed, 3 rounds, other programs 19-22 processors:

| build | fps | p99 ms | frames late | main thread CPU ms | game part ms | translation ms | SPU CPU ms (sound + skinning) | draw thread ms | game CPU ms |
|---|---|---|---|---|---|---|---|---|---|
| 1.1.2 | 20.4 | 82.9 | 100 % | 8.18 | 32.90 | 6.81 | 29.1 (21.0 + 7.7) | 3.50 | 51.9 |
| 1.1.3 | **46.2** | 58.8 | 80 % | 6.56 | 15.34 | 2.92 | 10.6 (7.9 + 3.1) | 3.02 | 27.9 |
| 1.1.3 + PGO | **49.7** | 30.7 | 75 % | 6.44 | 12.68 | 4.63 | 9.0 (6.8 + 2.2) | 2.95 | 25.3 |

Paired ratios (geometric mean over the rounds of each table; in brackets
the rounds in which the newer build was better):

| | stage 30 | stage 30 slowed | stage 20 | stage 20 slowed |
|---|---|---|---|---|
| 1.1.3 / 1.1.2: fps | 1.16x (3/3) | 1.84x (4/4) | 1.48x (3/3) | 2.16x (3/3) |
| main thread CPU | 0.83x (3/3) | 0.92x (4/4) | 0.84x (3/3) | 0.77x (3/3) |
| game part + translation | 0.64x (3/3) | 0.62x (4/4) | 0.53x (3/3) | 0.49x (3/3) |
| SPU CPU | 0.43x (3/3) | 0.35x (4/4) | 0.38x (3/3) | 0.36x (3/3) |
| game CPU | 0.62x (3/3) | 0.54x (4/4) | 0.60x (3/3) | 0.52x (3/3) |
| PGO / 1.1.3: main thread CPU | 0.90x (3/3) | 0.92x (3/4) | 0.92x (3/3) | 0.98x (2/3) |
| game part | 0.92x (3/3) | 0.93x (3/4) | 0.92x (3/3) | 0.91x (3/3) |
| draw thread CPU | 1.09x (0/3) | 1.02x (2/4) | 1.03x (1/3) | 0.95x (1/3) |
| fps | 1.00x (2/3) | 1.01x (3/4) | 1.00x (3/3) | 1.07x (3/3) |

How the single patches add up:

- 0064 said SPU -40 %: together -57..-65 % (sound core 9.9-12.6 -> 5.3-5.5
  ms, skinning 8-9 -> 2.5-3.0 ms per frame).
- 0061 said game thread -27 % (4c/8t, quieter): the main thread's CPU
  here -16..-23 % (-8 % in one slowed set), on cores whose SMT siblings were
  busy.
- 0062 said translation -24 %: -12..-22 % on the 4 cores; slowed, 1.1.2's
  translation was also held up by its other threads, so -31..-42 %.
- 0059 shows in the slowed runs: 1.1.2's late frames waited for the next
  vblank (every frame late, 29 fps), 1.1.3's are shown when translated.
- 0065 and the SPU change show most where other programs compete (next
  paragraph).
- PGO said main thread -4..-6 %: -2..-10 % here.

**1.1.2 suffers more from other programs than a player's 1.1.2 does.**
With the game below normal (`--polite`), 1.1.2's main and draw threads run
at +1, one step below other programs' normal threads; 0065 put them at +2,
level with them. So under this PC's load 1.1.2's game part is stretched by
waits for its own helper threads (here 10.5-13.8 ms of game part for 6-7.5
ms of main thread CPU; 1.1.3: 6-7.4 for 5-6), and in the rounds left out of
the tables (other programs 24-28.5 processors) 1.1.2 fell to 13-41 fps
where 1.1.3 kept 21-60. A player's game runs at normal priority, so the fps
ratios above are larger than a player sees on an idle PC; the CPU ratios
carry over. A quick 1.1.2 run on stage 20 with 17 busy processors (not
paired) held 59.95 fps.

### The i5-7300HQ

The laptop's cores are taken as 0.55-0.60 of this PC's (the owner's
figure). The test cores here were not quiet ones: their SMT siblings were
mostly 77-100 % busy, which [WEAK_PC.md](WEAK_PC.md) measured as +45 % game part
and +60 % translation with fully busy siblings. So a test core was about
0.7 of a quiet core (0.65-0.8), a slowed one 0.7 x (1 - 0.33..0.43) = 0.40-0.47.
The laptop (0.55-0.60, no SMT, nothing else running) lies between the two
conditions.

The estimate replays every measured frame on the laptop: its game part and
translation (the critical path; in series by design, everything in them is
the game's CPU work or waits for its other threads) scaled by
e / s (e = the test core's speed, s = the laptop's), on the 59.94 Hz clock
with each version's rule (1.1.2: a game part past its tick waits for the
next tick; 1.1.3: a late frame is shown when translated, ~0.8 ms later as
measured). Replayed at the measured speed it gives the measured fps within
1 % for 1.1.3 in three of the four sets, 3-13 % too high in the stage 20
slowed set and 2-9 % too high for 1.1.2: it leaves out stalls longer than a
frame, so it is a little optimistic. The whole
game's CPU per frame, scaled the same way, checks the 4 cores' capacity.

| stage | build | laptop fps, s = 0.55 / 0.60 (from the 4-core runs) | (from the slowed runs) | frames late | critical path on the laptop: median / slowest 5 % | 4 laptop cores busy |
|---|---|---|---|---|---|---|
| 30 | 1.1.3 | 59.3 / 59.6 | 59.1 / 59.6 | 2-10 % | 11.2 / 16.6 ms | 40-48 % |
| 30 | 1.1.3 + PGO | **59.7 / 59.8** | **59.5 / 59.8** | 1-5 % | 10.6 / 15.2 ms | 40-49 % |
| 20 | 1.1.3 | 59.8 / 59.8 | 59.3 / 59.7 | 1-7 % | 12.4 / 15.5 ms | 42-53 % |
| 20 | 1.1.3 + PGO | 59.8 / 59.9 | 59.1 / 59.7 | 1-9 % | 12.1 / 15.1 ms | 42-48 % |

(e = 0.7. With e = 0.65 every 1.1.3 row is 59.5-59.9 fps with at most 3 %
late. With e = 0.8, the pessimistic end: pool stage 1.1.3 57.2-58.9 fps and
9-27 % late, + PGO 58.0-59.5 fps and 5-22 % late.)

- **Does 1.1.3 reach 60 fps on stage 30 there? Nearly.** The average comes
  to 58-60 fps (with PGO most likely ~59.7); the median frame needs ~11 of
  its 16.7 ms, but the slowest 1-10 % of frames (1-5 % with PGO; up to
  ~25 % with the pessimistic numbers) run 1-5 ms late -- seen as small hitches rather than
  as a lower frame rate. A locked 60 (99 % of pool frames in time, 1 ms
  spare) needs the critical path ~15 % shorter (e = 0.7, s = 0.575; ~28 %
  at e = 0.8, s = 0.55): 1.3-2.5 ms per frame in today's terms here
  (median 8.7 ms, p99 15.0 ms with PGO).
- 1.1.2 on the same model comes out at 29-49 fps -- below the 55-60 the
  player saw on most stages, because 1.1.2's frames here carry the waits
  described above. What does carry over: 1.1.2 needs 36-38 ms of CPU per
  frame here, 63-72 % of the laptop's 4 cores before anything else runs,
  so the pool stage's extra skinning (~420 jobs a frame against ~390) had
  nowhere to go; 1.1.3 leaves more than half of the 4 cores free.
- Not modelled: Kaby Lake's lower speed per clock is in the 0.55-0.60;
  slow_core freezes threads ~1.7 ms at a time, which a slow core does not;
  the laptop's power saving (`PS3_LAPTOP` Auto turns it on for a mobile
  processor) was off here -- at 4 processors 0064 measured it slightly
  faster (58.0 against 55.6 fps); programs running beside the game on the
  laptop take from the same 4 cores.
- The GPU is not the limit: the RTX 3090 needs 0.4 ms per frame here at
  Native; a GTX 1050 Ti is several times slower, still a few ms, and it
  draws beside the next frame's CPU work.

### What is left

1.1.3 + PGO, pool stage, 4 cores (the laptop needs ~1.2x these, e/s =
0.7/0.575), from the probe and 1.1.3's `[slow-frames]` split of the game
part:

| part of the critical path | per frame here | share |
|---|---|---|
| main thread running: the game's own code (lifted PPU code ~83 %), its own CPU 4.5-4.7 ms | 4.9 ms | ~55 % |
| main thread waiting for other game threads: the draw thread `NU::Draw::RequestManager` (lv2 cond / lwmutex hand-offs; the draw thread itself 2.6-3.1 ms CPU) | 1.7 ms | ~20 % |
| main thread waiting for the renderer | 0.0 ms | -- |
| translation (walker) | 2.7 ms | ~30 % |
| SPU (skinning, sound core) | 0 on the critical path: the main thread runs open jobs instead of waiting (0064); the sound core has its own thread, 5.2-5.5 ms CPU per frame (~1/3 of a core here, ~0.4 of a laptop core) | -- |

The next steps, by size:

1. The main thread's own code. The profile is flat (RENDER_PERF "The game
   thread's own time"); the build options are used up (docs/BUILD_PERF.md:
   every guest store is a relaxed atomic plus a reservation check, so the
   PPU registers are reloaded after every store). A lifter change there is
   the big lever left.
2. The hand-off with the draw thread: ~1.7 ms of waiting per frame. The
   draw thread is lifted code as well and got nothing from PGO (0.95-1.09x
   of 1.1.3's CPU): give its functions their own share of the profile, or
   find where the two threads wait for each other (`PS3_SCHED_TRACE`).
3. The translation, ~2.7 ms: per 0062's "What is left" the command walk
   ~0.5 ms, the display driver ~0.4 ms, the texture hash ~0.2 ms.

Local evidence: `build/perfcomb/` (git-ignored: `runs/`, `scripts/bench.py`
for the rounds, `scripts/estimate.py` for the replay model,
`scripts/summ.py` / `mdtable.py` for the tables).

## Lifted code: register promotion (patch 0066, branch `lifter-regpromo`)

The game's main thread is ~83 % lifted code ("The game thread's own time"
above) and its profile is flat: no single function to fix, so the lever is
the quality of everything the lifter emits. The lifted code kept every guest
register in the context struct -- `ctx->gpr[n]`, `ctx->fpr[n]`, `ctx->cr`,
`ctx->xer`, `ctx->ctr` -- and `ctx` is memory the compiler must assume any
guest store, fence or call can change: the inline guest store ends in a
compiler fence, the inline load is an atomic access. So every register a
function wrote was stored, and every register it read after a guest memory
access was loaded again. The hottest function of a fight (the 16-byte packet
copy: a byte loop) loaded its two pointers and its counter from the context
and stored them back on every byte it moved.

### What changed (ps3recomp patch 0066)

`ppu_lifter.py --regpromo on|off` (on by default; `tools/build_game.py` lifts
with it, `T5DR_LIFT_REGPROMO=0` without -- the lift's stamp records it, so a
switch lifts again). A post-pass over each function's final C body:

- The GPRs, FPRs, CR, XER and CTR the function uses become C locals of the
  field's own type (`uint64_t`, `double`, `uint32_t`), loaded from the
  context at entry. The compiler keeps them in host registers; nothing can
  change a local behind its back.
- They go back into the context only where something outside the function
  can look: before every **escape** -- a line that hands `ctx` to a function
  (a direct or indirect call, `ps3_hle_call`, `lv2_syscall`, the trampoline
  drain, `ppu_mtfsf`; kept verbatim), every `return`, every trampoline hand-off,
  the jump-table dispatch and the end of the body. Only what may differ from
  the context is written back: a may-"dirty" dataflow over the body's labels
  and gotos (a register written on any path since the context was last up to
  date). After a call every local is loaded again (the callee may have changed
  anything); the compiler drops the loads nobody uses.
- LR, the vector registers, VSCR, FPSCR and the reservation stay in the
  context everywhere. Other threads write a thread's `reserve_addr` (a
  store-conditional breaks the others' reservations) and `ppu_stwcx32` reads
  it through `g_active_ctx`; nothing else reads or writes the promoted fields
  of a running thread's context except at those escapes (crash dumps and
  stuck-thread diagnostics may now show a register a few instructions old).
- The pass is a strict recognizer of the lifter's own line shapes: a function
  with any line it does not understand (an unknown context field or callee,
  control flow it does not model) keeps its unpromoted body. In Tekken 5 DR
  21,942 of 23,059 functions are promoted; the other 1,117 touch no guest
  register (import stubs, bare trampolines). `--regpromo-skip FILE` keeps listed functions unpromoted (not
  needed: every function the runtime's entry detours patch -- rollback sound,
  heap, random, the direct-call cut, unlocks -- still has a prologue
  `rb_detour.cpp` accepts, and the detours install on both builds).
- Not done: `__restrict` on `ctx`. It is not provably valid -- the HLE
  handlers and `ppu_stwcx32` reach the same context through `g_active_ctx`,
  other threads write `reserve_addr` -- and after promotion the hot code
  hardly touches `ctx` anyway. CR stays one 32-bit local: splitting it into
  fields saves little, since a written field goes back to the context at the
  next exit anyway.

Guest memory accesses, their order and their values are unchanged: the pass
only moves where register values live between two escapes. Build cost
(`build_game.py`'s player-side steps, this PC under load): the lift 18 ->
~45 s (the pass runs while the lifter writes the source, in one process);
the DLL compile (`build_game_dll.py --jobs 8`, interleaved runs) 63.7 / 66.0 s
before, 66.2 / 62.2 s after -- the same wall time, 17 chunks instead of 15,
compiler CPU +7 % (436-456 -> 468-497 s summed); `t5dr_game.dll` 44.3 ->
47.7 MB.

### Results

Paired runs (`fight_bench.py --polite`, Lili vs Asuka, window fight start
+24..42 s; old and new build started together on two halves of the second
CCD, 4 cores without SMT each -- `0x55000000` / `0x00550000` -- swapped every
round; 6 rounds per row). Other agents kept 27-31 of the 32 processors busy
the whole time, so the fps are those of a much weaker, loaded PC and move a
lot between rounds; the CPU time per frame of the game thread (its thread
cycles between two flip requests, `PS3_GAME_THREAD_LOG`) is the steady
number. "slow core" = `tools/slow_core.py --cpus 0x55550000 --busy 50` from
the sched-perf branch: TIME_CRITICAL busy loops took ~40 % of every one of
those processors (the game had them ~60 % of the time: a slower CPU).
Medians of the rounds:

| | build | fps | game thread CPU ms/frame p50 / p99 | main thread ms/frame | draw thread ms/frame | game part p50 |
|---|---|---|---|---|---|---|
| pool stage (30), 4 cores | before | 39.9 | 6.23 / 7.95 | 6.27 | 3.08 | 14.7 |
| | after | **41.8** | **5.83 / 7.69** | **5.96** | **2.57** | 14.2 |
| stage 20, 4 cores | before | 39.8 | 6.70 / 8.08 | 6.56 | 3.21 | 15.6 |
| | after | **44.0** | **6.29 / 7.54** | **6.34** | **2.71** | 14.8 |
| pool stage, 4 cores, slow core | before | 29.4 | 6.15 / 7.68 | 6.27 | 3.08 | 19.7 |
| | after | **32.5** | **5.77 / 7.18** | **5.92** | **2.45** | 18.4 |
| stage 20, 4 cores, slow core | before | 49.4 | 5.74 / 7.29 | 5.85 | 2.97 | 14.6 |
| | after | 48.5 | **5.36 / 6.83** | **5.34** | **2.45** | 14.9 |

- Game thread CPU per frame: -6 to -7 % (paired median ratio 0.928-0.935),
  lower in 23 of 24 rounds.
- The draw thread (`NU::Draw::RequestManager`, lifted code too, the main
  thread's next wait): -16 to -20 % CPU per frame.
- fps: paired median ratio +3 to +13 %, higher in 20 of 24 rounds. Under this
  load the processor half a game got moved its fps more than the build did
  (two rounds of the stage-20 slow-core row: the new build on the half that
  was busier then, -20 and -15 fps).

Profile of the main thread on the pool stage (`thread_sampler.py` on the
DLL, RVAs resolved with an lld-link map; one run per build): still flat; the
packet copy went from 9.3 % to 8.0 % of the lifted samples and runs in host
registers. What is
left per guest access is the memory model, not the registers: every inline
store checks the SPU coherence bitmap twice (pointer through the DLL's import,
line bit), every load two gates; the VMX float helpers are out-of-line calls.

### The same results, bit for bit

- **Function by function, old lift against new lift** (`tools/regpromo_diff.py`,
  new): both lifts' versions of the same function compiled into one harness
  with the lifted code's options (`/O2 /Ob2`, `-ffp-contract=off`,
  `-march=x86-64-v3`), run on the same random inputs -- registers drawn from
  zero, -1, small, 32-bit sign/zero-extended, sandbox pointers and random
  64-bit values; FPRs normal, denormal, +-0, +-Inf and NaNs; random CR, XER,
  CTR, vector registers and guest memory (a 64 KB sandbox every guest address
  folds into). Compared after every run: the whole context, guest memory, and
  a trace of every guest load and store (address and value), every
  store-conditional and every call out of the function together with a hash
  of the **whole context at that call** -- a register not written back before
  a call, or not reloaded after it, shows up at that call. The callee stubs
  change volatile and non-volatile registers, CR/XER/CTR/LR, a vector
  register and a memory word as a function of everything seen so far, and
  sometimes leave a trampoline to drain. A run that passes 20,000 events (a
  loop on a random counter) is stopped and compared by trace and memory.
  - the **100 hottest functions** of a pool-stage fight (main-thread profile):
    100,000 inputs each, **10 M runs, 0 differences**; again built for the
    x86-64 baseline: 10,000 inputs each, 1 M runs, 0 differences;
  - **every function of the game** (23,059): 300 inputs each, 6.9 M runs,
    **0 differences**; 42 functions first could not be judged -- a loop that
    touches no guest memory (the title's own `b .` hang among them) never
    ends; again with an event counted at every label: 5,000 inputs each,
    210,000 runs, **0 differences**.
- **Random lifted-style functions** (`tools/test_ppu_regpromo.py`, new; its
  default run is 150 functions x 1,500 inputs, the final one 400 x 2,000):
  random functions built from every line shape the lifter emits for this
  game (loops forward and back, calls direct/indirect/syscall/conditional,
  conditional returns and trampolines, jump-table switches, callee-save
  snapshots, carry, record forms, FP and vector lines, store-conditional)
  x86-64-v3 and baseline: **0 differences** (1.6 M runs); plus 28
  checks of what is written back where. (It found a bug in the pass on the
  way: `a & ctx->gpr[n]`, a binary AND, was taken for an address-of -- only
  an extra store, but now exact.)
- **Instruction by instruction** (`tools/test_ppu_lift.py --regpromo`): every
  conformance case runs as a promoted function of its own (1,174 of 1,202
  cases; 28 vector-only cases touch no promoted register): 1,533 checks, 0
  failed, as without. The suite runs again: it compiles with clang-cl and
  gets the raw access macros it was missing (plain `cl` cannot compile the
  lifter's FP helpers since patch 0032, so it had been compiling nothing),
  and its 5 FPSCR/VRSAVE decode checks expect the lowering the lifter has
  emitted since it models those registers (they expected no-ops).
- **Online, old build against new build** (`tools/cross_build_test.py`, RTT
  100 +-5 ms, 3 % loss, three matches per mode, the pool stage first; final
  state hash of every frame compared, built-in sync check, result files):

  | pair (host / joiner) | mode | frames compared | rollbacks per side | result |
  |---|---|---|---|---|
  | old / new: Asuka vs Lili stage 30, Lili vs Dragunov stage 20 + rematch | rollback | 16,197 | 1,464 / 1,789 | 0 differ, same 3 result hashes |
  | | lockstep | 13,681 | -- | 0 differ, same 3 result hashes |
  | new / old: Lili vs Asuka stage 30, Dragunov vs Lili stage 24 + rematch | rollback | 17,865 | 2,137 / 2,047 | 0 differ, same 3 result hashes |
  | | lockstep | 17,841 | -- | 0 differ, same 3 result hashes |
  | new x86-64-v3 / new baseline with the software fma (`PS3_FP_SOFT_FMA=1`: a PC without AVX2/FMA3): Dragunov vs Asuka stage 30, Asuka vs Dragunov stage 20 + rematch | rollback | 13,197 | 1,545 / 1,462 | 0 differ, same 3 result hashes |
  | | lockstep | 13,222 | -- | 0 differ, same 3 result hashes |

  The detours the runtime installs on lifted functions (direct-call cut, sound
  hooks, sound heap, random generators) went in on both builds; their
  prologues are push/sub sequences `rb_detour.cpp` accepts in both lifts
  (checked statically for all 55 targets, the diagnostics' too).
  `tools/fp_audit.py --strict` (`--audit`): no estimate instructions, no
  x87, no MXCSR writes, no C runtime math in either DLL.
- **One known difference class, never seen in the game**: a single-precision
  *signalling* NaN loaded by `lfs` and stored again by `stfs`. The lifter
  lowers them as C float/double conversions, and LLVM may fold
  `fptrunc(fpext(x))` to `x` (keeping the NaN signalling, as the PPU does)
  or not (quieting it): which, depends on what the optimizer can see, so it
  already differed from site to site in the old lift (an `lfs`/`stfs` pair
  with no guest access between them folded) and can differ between the two
  lifts. The harness quiets such values in its data for that reason (it
  found only this class before). A probe build (every `lfs` checked) loaded
  **0** signalling NaNs through boot and four fights (stages 30, 20, 24, 34).
- FP code is unchanged (`ppu_fp_det.h`): `test_fp_det` PASS.
- Smoke quick on the new build: exit 0 (boot_menu, arcade_fight, title_twice PASS; vs_two_pads and practice
  fps WARN at 54.6/55.4 with 8-9 other games and 8-10 compilers running). `tests/` 780 OK.

Found on the way, not from this patch: the guest's deliberate hang (`b .`,
an empty infinite loop) is undefined behaviour in C++ (forward progress), and
clang compiles what leads to it as unreachable -- in the old lift too, e.g.
func_0001084C's trampoline drain before its `b .` became an unconditional
call through a possibly-null pointer. Harmless while the title never takes
that path; compiling the lifted code with `-fno-finite-loops` would keep it a
hang.

### What is left

- The guest memory path is now most of what the lifted code spends on its
  own: every inline store checks the SPU coherence bitmap before and after
  the store (the bitmap pointer through the DLL's import, then the line's
  bit), every load two gates. Making that cheaper needs proof work on the
  SPU reservation protocol, not register work.
- Vector registers stay in the context: the VMX helpers take them by pointer
  and are out-of-line calls (forcing them inline was slower, 0061).
- The lift takes ~25 s longer: the pass runs while the lifter writes the
  source, in one process.
- Not tried on a real 4-core laptop; the fps here are of this PC with 27-31
  of its 32 processors busy elsewhere.

## Lifted code: the guest store's reservation check (patch 0069, branch `store-path-114`)

After register promotion (0066) the guest memory path was most of what the
lifted code spends on its own. Every inline guest store (`ppu_recomp.h`
`VM_ST_INL`) checks the SPU/PPU reserved-line bitmap twice: before the store
(a reserved line takes the runtime's locked store and notify) and after it
(the half of `spu_coh_reserve`'s barrier handshake that catches a line being
reserved for the first time while the store is under way). In the game DLL
each check was: load the import slot of `vm_coh_bitmap`, load the pointer,
test it for NULL, compute the line and byte index, load the byte, `and 7`,
`bt`, branch -- 13.2 instructions on average, 132,898 such sequences in
`t5dr_game.dll`, 26 of a byte store's ~33 instructions.

### How much, how often

- **How often** (a counting build of the same code, pool stage, fight
  window): the main thread runs **538 k inline stores and 626 k inline loads
  per frame**, the draw thread (`NU::Draw::RequestManager`) 441 k and 389 k.
  Of the main thread's stores 45 per frame (0.008 %) go to a reserved line,
  57 to a 1 KB block that holds one; the check after the store never found a
  line reserved that the check before it had not; no store or load fell
  outside the inline window.
- **What it costs** (`build/storepath/micro`: the check variants compiled
  like the lifted code, four store shapes, TSC cycles per store on one core):

  | check | struct fill | byte copy | scattered read-modify-write | float stores |
  |---|---|---|---|---|
  | 1.1.4: import slot, pointer, NULL test, bit | 5.2 | 7.3 | 14.6 | 5.8 |
  | DLL-local pointer, bit | 3.9 | 6.4 | 13.8 | 4.6 |
  | DLL-local pointer, 32-bit word + `bt` | 3.3 | 5.7 | 12.8 | 3.7 |
  | **0069: DLL-local pointer, the 1 KB block's byte** | **2.4** | **4.8** | **11.6** | **3.0** |
  | (a byte per line, 32 MB map) | 2.4 | 4.8 | 11.5 | 3.0 |
  | (no check at all: the floor, not correct) | 1.5 | 2.7 | 10.9 | 3.0 |

- **Where the threads spend it** (`thread_sampler.py`, raw RVAs of the DLL
  against its disassembly, one fight per build): the check instructions held
  **21 % of the main thread's and 48 % of the draw thread's samples** in the
  lifted code; with 0069 9 % and 24 %.
- A "no reservation active" fast path would not help this game: SPURS
  reserves lines from boot on, so the bitmap is armed in every frame, and
  with 0069 the check is a single load already.

### What changed (ps3recomp patch 0069)

- The runtime hands the game DLL the bitmap's address once, with the other
  gates, before any lifted code runs (`vm_gates_publish` ->
  `ppu_game_set_coh`; `vm_coh_bm_k`, DLL-local and treated as a constant like
  `vm_base_k`). The bitmap is a fixed array, all zero until a line is
  reserved, so there is no NULL test and no import slot.
- The check tests the bitmap **byte** that holds the line's bit as a whole:
  `bm[ea >> 10] != 0`, "some line of this 1 KB block is reserved" -- one
  shift, one load, one compare (4.9 instructions with the address; the
  re-check reuses the index). A store that finds its block non-zero goes out
  of line, to the runtime's `vm_write*`, which checks the line's own bit
  exactly as before (locked store and notify, or plain store and re-check).
  So a store to one of the seven other lines of a reserved line's block pays
  a call -- 12 a frame on the main thread -- and nothing else changes.
- Both checks stay, in the same order (check, store, compiler fence,
  re-check). `t5dr_game.dll`: 9.00 M -> 7.86 M instructions, 39.2 -> 35.2 MB.
- Switches: `PS3_COH_LOCAL=0` hands the DLL no bitmap; the DLL then keeps its
  store window shut and every lifted store goes out of line through the
  runtime's exact path (correct, slower: a diagnostic fallback). A DLL built
  with `build_game_dll.py --copt /DPPU_NO_COH_LOCAL` has exactly the 1.1.4
  inline code. An older runtime (no `ppu_game_set_coh` call) with a new DLL
  also gets every store out of line; a new runtime runs an older DLL as before.
- The PGO profile still fits: 15 of 22,796 profiled functions are out of
  date -- the check helper, one copy per chunk, which has no branch left.

### Why it stays correct

- **The same memory.** The byte the new check loads is the byte the old one
  loaded (bit `line & 7` of byte `line >> 3`, line = ea >> 7, so the byte is
  ea >> 10); bits are set under the lock-line lock and never cleared. "Byte
  non-zero" holds whenever "the line's bit is set" holds.
- **Before the store.** The new check stores inline only when the byte is
  zero, which implies the line's bit was zero: exactly when the old check
  stored inline. Otherwise the runtime's exact protocol runs, a few
  instructions later -- the old protocol at a slightly later moment, at which
  it is correct too. A line reserved before the store is therefore always
  written under the lock-line lock and cannot land inside a PUTLLC's compare
  and commit.
- **After the store.** `coh_mark_line` sets the bit (seq_cst), publishes the
  pointer, then runs `FlushProcessWriteBuffers`; every PPU thread then either
  has its store visible to the SPU's snapshot or loads the byte after the
  barrier -- the same byte, so the new re-check sees the mark whenever the
  old one did (and no longer depends on the pointer being published). An
  extra notify (the block is marked, the line is not) acts only on
  reservations of the store's own line -- SPU contexts whose `resv_ea` is in
  it and PPU lwarx records of it -- and there are none, since a reservation
  marks its line first, under the same lock. No SPU is woken and no
  reservation is taken by a store to a neighbouring line (the "a notify that
  fires too eagerly is a livelock" rule of `test_spu_coherency.c`).
- **Untouched:** the store-conditionals (`ppu_stwcx32`, other threads writing
  `reserve_addr`), the SPU side (GETLLAR, PUTLLC, DMA through
  `spu_coh_is_reserved`), the HLE stores (`ppu_memory.h`), the loads.
- **Not changed, not widened:** the protocol's one known window -- a PPU
  thread stalled between its check and its store for a whole GETLLAR ..
  PUTLLC of a line reserved for the first time ever -- is the same in both
  (the inline path has the old window, the out-of-line path the runtime's).

### Proof

- **Function by function** (`tools/storepath_diff.py`, new): every lifted
  function compiled twice into one harness from the same text, with the
  1.1.4 check and with 0069's, inline loads and stores on (folded into a
  64 KB sandbox), a bitmap with a reserved line in a quarter of the 1 KB
  blocks and all eight in some; compared after every run: the context,
  memory, and the trace of every guest store (inline or not: address, width,
  value), every store that reached the runtime's exact path on a reserved
  line and every post-store notify, besides every load, call and
  store-conditional with the context hash at each call. Every
  function of the game (23,059), 300 inputs each: **6.9 M runs, 0
  differences**; again with no line reserved (the 1.1.4 check's NULL pointer
  against an all-zero bitmap), 100 each: 2.3 M runs, 0; the 167 hottest
  functions of the main and draw threads, 5,000 inputs each: 835,000 runs,
  0; built for the x86-64 baseline, 1,000 each: 167,000 runs, 0. In the
  armed runs 0069 sent 117 M of 640 M guest stores out of line (the
  harness reserves far more than the game: 25 % of the blocks), 36 M of them
  coherent -- the same stores in both builds. With the new check made blind
  on purpose (`--self-check`) 1,438 of 25,200 runs differ.
- **Under threads** (`tools/test_ppu_storepath.py` with `runtime/ppu/tests/
  test_storepath_race.c`, new): the generated header with a random spin
  between the check and the store (up to 256 pauses, widening the window the
  protocol has to get right), the real `spu_coherency.c`, an SPU thread doing
  GETLLAR/PUTLLC like `spu_channels.c`, PPU threads storing. Must pass and passes for 0069 and for the
  1.1.4 check; two deliberately broken variants must fail and do, which shows
  the test sees both races: without the re-check after the store 3,750 of
  20,000 first reservations ended with the store neither in the SPU's
  snapshot nor taking its reservation; without the check before it 23,304
  stores were undone by a PUTLLC commit. 0069: 20,000 first reservations
  (15,657 stores in the snapshot, 4,343 took the reservation, 5,605
  re-check notifies), 32.9 M stores against 0.68 M PUTLLC commits on
  reserved lines and their neighbours with no store undone and no line
  changed under a live reservation; stores to the seven neighbours of a
  reserved line left the SPU's reservation, its events and a PPU lwarx
  reservation alone, one store into the line took them.
- **Online, the integration-114 build against this one:** `tools/cross_build_test.py`, integration-114 host against
  this joiner, RTT 100 +-5 ms, 3 % loss, Asuka vs Lili on the pool stage, then
  stage 20: rollback 9,036 frames compared, **0 differ**; lockstep 9,023
  frames, **0 differ**; the built-in sync check 0 mismatching, the same
  result hashes. The e2e runner's `cross_build_pair` (this build against
  the integration-114 build, one code ID, lobby, rollback, a match and two
  rematches): 2,897 + 2,380 + 2,411 frames, 0 mismatching, PASS (72 checks).
  `fight_flow_test.py` pairs on this build (a new session and a rematch,
  mashing, custom costumes): rollback ALL OK, lockstep ALL OK, desync 0.
  `PS3_COH_LOCAL=0`: a whole fight, every lifted store out of line (main
  thread 6.2 ms per frame instead of 2.7).
- Smoke quick: exit 0 -- boot_menu, arcade_fight, vs_two_pads, title_twice PASS;
  practice WARN (fps 55.4 with 8 other games and 10 compilers running).

### Results

Paired runs as in "Combined 1.1.3 vs 1.1.2" (`fight_bench.py --polite`,
Lili vs Asuka, window fight start +24..42 s, warm shader cache per build):
integration-114 (A) and this branch (B), the same lift, built the BUILD GAME
way with the shipped profile, started together on two halves of the second
CCD -- 4 cores without SMT each, `0x550000` / `0x55000000` -- swapped every
round; the four conditions took turns round by round. Other programs used
4-9 processors. "Slowed" = `slow_core.py --busy 50` on both groups (it took
44 % of their time). Medians of the rounds; in brackets the geometric mean of
the per-round ratios B/A and the rounds in which B was better:

| | rounds | fps A / B | game thread CPU p50 ms | game part p50 ms | critical path p50 ms | draw thread ms | game CPU ms |
|---|---|---|---|---|---|---|---|
| pool stage (30) | 5 | 59.8 / 59.8 | 2.83 -> **2.67** (0.954, 4/5) | 3.32 -> **3.03** (0.912, 4/5) | 5.01 -> **4.67** (0.945, 4/5) | 1.35 -> **1.03** (0.752, 5/5) | 14.8 -> 14.3 (0.987) |
| pool stage, slowed | 5 | 59.8 / 59.8 | 2.94 -> **2.69** (0.929, 4/5) | 5.28 -> **4.85** (0.883, 5/5) | 8.62 -> **8.21** (0.921, 5/5) | 1.38 -> **0.94** (0.766, 5/5) | 14.3 -> 13.4 (0.963) |
| stage 20 | 6 | 59.9 / 60.0 | 2.92 -> **2.77** (0.940, 6/6) | 3.28 -> **3.01** (0.914, 6/6) | 5.01 -> **4.72** (0.943, 6/6) | 1.43 -> **1.13** (0.778, 6/6) | 15.2 -> 14.6 (0.959) |
| stage 20, slowed | 6 | 60.0 / 60.0 | 3.23 -> **2.90** (0.931, 5/6) | 5.60 -> **5.31** (0.903, 6/6) | 9.06 -> **8.68** (0.935, 6/6) | 1.43 -> **1.27** (0.847, 5/6) | 14.7 -> 14.2 (0.966) |

- The main thread needs **5-7 % less CPU per frame**, the draw thread
  **15-25 % less** (it is mostly stores: command copies), the game part --
  the main thread's work plus its waits for the draw thread -- **9-12 %
  less**, the frame's critical path (game part + translation) **5-8 %
  shorter**.
- fps: 60 for both on this PC (quieter than in the sections above); in the
  slowed pool-stage runs the p99 frame 22.6 -> 21.2 ms.
- **The i5-7300HQ** (`estimate.py`, the replay model of "The i5-7300HQ"; these
  test cores had idle SMT siblings, so e = 0.9-1.0, s = 0.55-0.60): both
  builds 59.9 fps on both stages without late frames; on the pool stage the
  laptop's critical path is 9.1 -> 8.5 ms median (e = 1.0, s = 0.55) -- 0069
  adds ~0.6 ms to the margin a locked 60 needs; its 4 cores 40 -> 39 % busy.

### What is left

- Loads: every inline load still has two gates (`ea - 0x10000 < lim` and
  `ea != vm_refpoll_k`). Only `vm_read32` polls the GCM ref word, so the
  second compare could go for 8-, 16- and 64-bit loads without any change.
- Vector and byte-reversed stores go through `VM_RAW_ST` without a
  reservation check (unchanged; they never had one).

Local evidence: `build/storepath/` (git-ignored: `micro/`, `ana/` for the
disassembly and sampler attribution, `bench/` + `runs/` for the rounds).

## Overlap: the present and the D3D12 calls off the critical path (patch 0067, branch `xlat-overlap`)

The goal is 60 fps on weak 4-core / 4-thread PCs (the i5-7300HQ report), the pool stage (id 30) included. A fight
frame there is three things in a row: the game's own part (its release -> its flip request), the translation of
its commands (the walker, on the ticker thread) and the walk from the translated flip to the next release. This
branch looked for every part of the translation and the present that can run beside the game's next frame
without changing anything the game sees.

### Where the game and the translation serialize

`PS3_LATENCY_LOG` stamps every frame: F (the game asked for its flip), X (the walker reached it), P (Present
returned), K (the next frame released). `build/xlatov/scripts/latsplit.py` turns them into a per-frame split.
Four processors (0x55 / 0x5500: four cores of CCD0, one thread each), `tools/slow_core.py --busy 40` on them,
Lili vs Asuka on the pool stage, the series to 0065 (medians, p99 in brackets; the PC was busy with other agents'
games, 14-30 of 32 processors):

| | game part | translation (F -> X) | X -> release | frame |
|---|---|---|---|---|
| all frames | 12.0 (37.7) | 4.5 (8.8) | 0.6 (7.7) | 17.8 (51.1) |
| frames that missed their vblank | 20.6 | 4.9 | 2.5 | |

- **The game flushes once.** A `PS3_SCHED_TRACE` of the pool stage (three frames alike): release -> the
  skinning kick at +5.7-6.4 ms -> `cellGcmSetUserCommand` at +9.4-12.2 ms and the flip request 5 us later (the
  only two moves of `put` in the frame) -> the walk +9.4 -> +13.6 ms -> the present -> the user handler -> the
  release at the vblank, +16.0 ms. The walker cannot start before; walking past `put` -- the "translate while the
  game builds" idea -- would read words the RSX never sees, and the game rewrites and rewinds them before its
  flush (above, "Is the handover wait necessary?").
- **The game waits for the RSX itself.** After its flip request it polls the flip status, and its next frame
  starts with the semaphores the flip and user handlers post; the user command is the last command of the frame,
  so on a PS3 its handler runs when the RSX has executed every draw. Releasing the game into its next frame while
  the translation still reads the frame's vertex buffers (the skinning rewrites them in the next frame),
  textures, fragment programs and index buffers would need a guard on the game's stores. The lifted code stores
  straight into guest memory, so the only guard is page protection -- and with it a file read into a protected
  page fails in the kernel, and a game thread stopped on a page while it holds an lwmutex a GCM handler needs
  (the handlers run on the walker's thread) would wait for ever. Not done: the flip still completes only after
  the translation has read and written everything of the frame.
- **What can move** is everything after the frame's last read of guest memory. That is the queued vertex
  fetches (drained when the walker reaches the flip) -- after them come the present (present copy, overlay,
  command list Close + ExecuteCommandLists, DXGI Present: 0.5 ms at the median, 1.4-1.9 ms at p90-p99, and for a
  late frame it sat between the translation and the release: X -> release 2.5 ms on average) and, during the
  walk, the D3D12 calls themselves (only host values).

### What changed

| change | switch | effect |
|---|---|---|
| **The present on the renderer thread.** When the walker reaches a flip it drains the frame's vertex jobs (the last guest-memory reads), follows a window resize or fullscreen switch (DXGI wants the window's own thread for those) and hands the frame to the new `rsx-render` thread: present copy, overlay, submit, Present, frame log run there while the flip completes and the game starts its next frame. Exclusive fullscreen presents on the walker as before | `RSX_XLAT_OVERLAP=1` (0 = off) | a late frame's X -> release from ~2 ms to ~0.2 ms |
| **The command-list calls on the renderer thread.** The walker records into an object with the command list's own interface (`libs/video/rsx_record_ring.h`): each call of the 30 methods the translation uses is copied with its arrays into a 4 MB ring, the renderer thread makes the real call while the walker goes on. Close, ExecuteCommandLists, fence waits and Reset (`ld_flush`, `ld_begin_recording`) and a present made on the walker take the real list over first (`ld_own_enter`: the ring is empty, every call made). The renderer thread sleeps whenever the ring is empty; the walker wakes it every 256 calls (~10 times a fight frame), at a present and before it waits for it | `RSX_XLAT_OVERLAP=2`, the default (1: the present only) | translation and walker CPU -0.1..0.5 ms; the renderer thread ~0.5 ms of processor time a frame |
| The next walk waits for the present (`rsx_live_draw_sync` in `cellGcm_rsx_process_fifo`); a display-buffer registration, a mid-frame flush, shutdown wait for the renderer thread themselves | -- | in fights the walk never waited (1-2 waits per 600 frames) |
| `[slow-frames]`: the present column is the walker's hand-off plus its waits for the renderer thread; the display lock pairs a handed-off present with the release of its own frame | -- | |
| `RSX_XLAT_OVERLAP_AB=N`: frames alternate every N between the mode and "everything on the walker"; every 1,000 frames of each kind a line compares the walker's processor time, the translation, the frame time and the frames over 17.5 ms -- the same game under the same load. `RSX_HITCH_LOG=1`: an `[xlat-overlap]` line every 600 presents | measurements only | |

The guest sees nothing new: the walker still writes every label, report, reference and `get` of the frame when it
walks them, before the flip; the flip completes when the walker reached it and the frame's guest reads are done,
as before; the command list gets the same calls in the same order.

### Results

**Interleaved A/B (the cleanest measure on a busy PC).** One game, `RSX_XLAT_OVERLAP_AB=8`: the frames switch
every 8 between the patch and "everything on the walker" (exactly the old path), so both kinds share the game, the
stage, the load and the processors; each line compares 1,000 fight frames of each kind. Four processors (four
cores, one thread each), Lili vs Asuka. "slow_core 72" (`tools/slow_core.py --busy 72`) is the weak-PC stand-in:
every thread of the game slowed alike to 37-52 fps, the 4 processors saturated (every thread competes, like the
i5-7300HQ's, whose cores are ~2.2-2.5 times slower than this 7950X's). Medians of the windows, before -> after, ms:

| build, run | windows | walker CPU per frame | translation | frame time, median | frames over 17.5 ms |
|---|---|---|---|---|---|
| **1.1.4 (with 0066)**, pool stage, slow_core 72 (39 fps) | 2 | 2.73 -> 2.43, 2.48 -> 2.25 | 7.94 -> 7.60, 7.63 -> 7.35 | 24.56 -> **23.53**, 24.32 -> **23.41** | 978 -> 950, 924 -> 878 |
| **1.1.4**, stage 20, slow_core 72 (51 fps) | 3 | -0.32..-0.36 | -0.32..-0.36 | 20.06 -> **19.09**, 19.02 -> **16.91**, 20.31 -> **19.64** | 766 -> 604, 585 -> 434, 779 -> 686 |
| 1.1.3 base, pool stage, slow_core 72 (46 fps), two masks | 4 | -0.19..-0.26 | -0.2..-2.3 | 23.85 -> 23.01, 20.55 -> 19.97, 24.08 -> 23.27, 19.96 -> 19.37 | -2..-21 % |
| 1.1.3 base, stage 20, slow_core 72 (46 fps), two masks | 4 | -0.21..-0.30 | -0.5..-2.3 | 23.88 -> 23.05, 20.96 -> 20.10, 24.17 -> 23.43, 20.08 -> 19.36 | -1..-23 % |
| 1.1.3 base, pool / stage 20 without slow_core (60 fps) | 6 | -0.14..-0.21 | -0.14..-0.21 | 16.68 = 16.68 (every frame on time either way) | 0-9 -> 0-8 |

- The frame median is 0.6-1.0 ms shorter (up to 2.1) wherever frames miss their vblank, 3-26 % fewer frames over
  17.5 ms; at 60 fps nothing changes but the headroom (translation -0.15-0.2 ms).
- Two parts: the present on the renderer thread (mode 1) leaves the translation as it was and releases a late
  frame ~0.2 ms after it was translated instead of ~2 ms (A/B mode 1 against 0, pool stage slowed: frame median
  24.40 -> 23.62 and 21.60 -> 20.58, frames over 17.5 ms 983 -> 960 and 927 -> 887); recording the calls through the
  renderer thread (mode 2) takes 0.2-0.4 ms more off the walker -- the display driver's time for ~2,000-2,700 calls
  a frame, less the packets' (A/B mode 2 against 1: translation 4.30 -> 4.10, 4.26 -> 4.06, 6.03 -> 5.61 ms).
- The renderer thread's processor time: ~0.3 ms a frame with mode 1, ~0.5 ms with mode 2 (~150 context switches a
  second). The first version of mode 2 woke the thread every 16 calls and let it spin 300 pauses between them:
  ~2 ms a frame and 700-1,400 switches a second, and on saturated 4 processors (slow_core 60) paired runs lost what
  the walk gained (pool stage 53.9 -> 52.4 fps); woken every 256 calls with no spin it gains there (rows above).

**Paired runs against integration-114** (the same `t5dr_game.dll` with 0066 for both runtimes; `tools/fight_bench.py`
on 0x55 / 0x5500, masks swapped every round, slow_core 72 on each; the PC was busy with other agents' games -- up to
5 others and 2 compilers -- so the stand-in ran at 17-48 fps and the mask moved fps by up to 30 %; fps geometric mean
over the rounds, p99 median of the rounds):

| stage | rounds | integration-114 | + 0067 | faster in | frames over 17.5 ms |
|---|---|---|---|---|---|
| pool (30), slow_core 72 | 4 | 27.2 fps, p99 101.9 ms | **27.4 fps, p99 81.7 ms** | 3 of 4 | 1,903 -> 1,965 |
| 20, slow_core 72 | 4 | 36.0 fps, p99 42.8 ms | **37.5 fps (+4.4 %), p99 35.4 ms** | 2 of 4 | 2,306 -> 2,522 |
| pool, no slow_core | 2 | 59.85 fps, p99 22.8 ms | 59.91 fps, p99 22.4 ms | 2 of 2 | 588 -> 564 |

Earlier paired sets on the 1.1.3 base (quieter PC): pool stage slow_core 40 56.1 -> 57.6 fps (+2.8 %, 3 of 4), slow_core
72 42.5 -> 45.4 (+6.8 %, 3 of 4, p99 32.1 -> 27.9 ms); stage 20 slow_core 72 40.2 -> 42.5 (+5.6 %, p99 31.2 -> 28.2).
Paired runs on this PC cannot resolve a 3 % change against the other programs' load; the A/B above can.

### Same picture, same game

**Pictures.** Lockstep pairs (`tools/rollback_net_test.py --mode1 off --mode2 off`, Jack-5 vs Bryan, Native): the
old runtime as host and this branch as joiner run the same game frames, and at lockstep frames 300, 900 and 1500
both dump every live surface and the backbuffer (`T5_NET_SHOT` + `LD_SURF_DUMP`), compared byte for byte
(`build/xlatov/scripts/paircmp.py`). As in 0062's check, the stages' animated parts follow the frames each game ran
since it started, so only pairs whose two renderer frame counters matched can be identical; a pair whose counters
differed was run again:

| base | stage | pair (host / joiner) | counters | result |
|---|---|---|---|---|
| **1.1.4** (integration-114, same game DLL) | 30 (pool) | old / new | equal | **15 of 15 identical** (3 shots x 4 surfaces + backbuffer) |
| **1.1.4** | 20 (glow) | old / new | equal on the 7th try | **21 of 21 identical** (6 surfaces + backbuffer x 3) |
| 1.1.4 | 20 | old / new, 6 tries | 1-6 apart | 9 of 21: shadow map and glow buffers identical, the animated puddles apart |
| 1.1.3 | 30 | old / new, old / old | equal | 15 of 15 identical, both |
| 1.1.3 | 34 (stage blur, depth snapshot, compute) | old / new, old / old | equal | 15 of 15 identical, both |
| 1.1.3 | 20 | old / old | equal | 21 of 21 identical |
| 1.1.3 | 30 | new / new | 1 apart | 3 of 15: shadow maps identical, the pool's water apart -- as any two games a frame apart |

**Same game.** Rollback pairs (RTT 150 +-5 ms, 3 % loss, delay 6, two matches: Asuka vs Lili on stage 20, then
on the pool stage; host on 0x00FF0000, joiner on 0x55000000) and lockstep pairs (RTT 30, 1 % loss); "old" = the
integration-114 runtime with the same `t5dr_game.dll` (the same code ID):

| base | pair (host / joiner) | mode | frames compared per side | rollbacks per side | result |
|---|---|---|---|---|---|
| **1.1.4** | new / new | rollback | 10,800 | 1,277-1,370 | 0 mismatching, the same two result hashes on both PCs |
| **1.1.4** | old / new | rollback | 10,800 | 1,306-1,375 | the same |
| **1.1.4** | new / new, new / old | lockstep | 10,800-11,400 | -- | 0 mismatching, the same hashes |
| **1.1.4** | e2e `cross_build_pair` (lobby, a match + 2 rematches, this build / integration-114) | rollback, lockstep | -- | -- | PASS, 72 checks each, the same hashes |
| 1.1.3 | new / new, old / new, new / old | rollback | 10,800 | 1,316-1,378 | 0 mismatching, the same hashes |
| 1.1.3 | new / new, old / new, new / old | lockstep | 10,800-11,400 | -- | the same |

Nothing the patch adds writes guest memory (`tests/test_xlat_overlap.py` checks the patch): what the game computes
cannot change, so the code ID stays (no CODE_VERSION bump) and two players may run either build.
`tests/c/xlat_ring_test.c` (built against the patched source by the test): 300,000 random calls of all 30 recorded
methods with every array size the translation passes, NULL pointers, render-target ranges, clears with and without
rects, plus presents and both syncs, through a 16 KB ring (it wraps thousands of times and fills); every call
reaches the replaying thread once, in order, with its arguments (the two logs byte-identical); copies of the ring
with a lost root constant, a render-target list recorded as one handle and a lost copy box fail it, one that never
publishes hangs (the test's timeout reports it). Smoke quick on the final build: exit 0 (81 PASS, two fps WARNs with
7 other games running). `tests/` 809 OK; `tools/prepare_ps3recomp.py` applies all 50 patches.

### Not done

- Overlapping the translation with the game's own frame: see above -- the game's single flush and its wait for
  the user command leave no room without lying to it about the RSX's progress.
- A second translation thread: the walk, the dispatch and each draw's translation share the register file and the
  renderer's caches; the D3D12 calls were the separable part, and they are cheap after 0062 (recording them
  through the ring saves only 0.15-0.4 ms of a 3-4.5 ms translation).
- Not tried on a real 4-core laptop.

## Ring reuse with a slow renderer thread (1.1.5, patch 0070)

Player report (1.1.4, Linux / Steam Proton, vkd3d-proton, Radeon RX 9060 XT, Ryzen 7 5700X3D, offline, 1080p,
vsync): "vertices on models freak out and return to normal after about a second"; the logs show no error. Under
vkd3d-proton every D3D12 call costs more than on Windows, so with `RSX_XLAT_OVERLAP=2` (patch 0067) the renderer
thread could fall behind the walker. The suspicion: the walker hands out vertex / index / constant / upload ring
memory for the next frame (or the vertex-fetch worker fills it) while calls of the last frame that read it are
still queued for the renderer thread or running on the GPU.

**Test hooks** (patch 0070, off unless set):

| switch | what it does |
|---|---|
| `RSX_XLAT_RENDER_DELAY_US=<us>[,<ms>]` | the renderer thread spins `<us>` after every call it makes and sleeps `<ms>` after every present: a renderer thread as slow as you like |
| `RSX_RING_GUARD=1` | every range of the vertex, index, vertex-constant, pixel-constant and upload rings the walker hands out (the inline fetch, the vertex jobs' reservations, texture uploads) is checked against the list that used those bytes last (per 64 KB / 4 KB block: the fence value that list signals): a write while that list is not finished on the GPU -- or not even submitted, its calls still in the renderer thread's ring -- is counted and logged (`[ring-guard] ... reused while list N still uses them`); a summary line every 600 presents |

**Result: the hypothesis is wrong.** Pool stage (30), Lili vs Asuka, `RSX_XLAT_OVERLAP=2`,
`RSX_XLAT_RENDER_DELAY_US=8,30` (the renderer thread ~45 ms behind a frame, the game at 20 fps):

- `RSX_RING_GUARD=1`: **2.6 million ring ranges checked, 0 reused** before the GPU was done with them (a single
  fight and the walker side of a lockstep pair, `build/fix115/runs/g1`, `build/fix115/pairs/p1`).
- Lockstep pair, host the 1.1.4 runtime with `RSX_XLAT_OVERLAP=0`, joiner this one slowed as above
  (`T5_NET_SHOT=300,900`, every surface dumped): the fighters, the crowd and the shadow maps are identical; the only
  differences are the stage's animated torch light and window (the two games' renderer frame counters were 2,223 /
  1,349: the slowed side drew fewer menu frames before the fight) and a hit spark (not part of the state a pair
  keeps equal; see "Same picture, same game" above).

Why it holds by design: every walk waits for the last handed-off present (`rsx_live_draw_sync`), and every point
that resets a ring cursor or submits -- `ld_begin_recording`, `ld_flush`, the ring-full and constant-ring-full
flushes -- first takes the real list over (`ld_own_enter`: the renderer thread has made every queued call) and
then waits for the GPU fence of the list it reuses. A slower renderer thread makes those waits longer (fps), it
cannot make them shorter. The vertex jobs are drained before every submit, before every guest-memory write of the
walker (`rsx_live_draw_guest_write_barrier`) and before the flip.

**Next suspects** for that report, in order: the other two game-side changes of 1.1.4 -- 0069 (the lifted stores'
reserved-line check; the handshake with an SPU's first reservation of a line relies on `FlushProcessWriteBuffers`,
which Wine implements differently from Windows) and 0066 (register promotion in the lifted code) -- both change how
the game's own code meets memory the SPU skinning jobs share. To tell them apart on the player's PC, one evening
each: `RSX_XLAT_OVERLAP=0` (rules the renderer thread out for good), `PS3_COH_LOCAL=0` (every lifted store takes the
runtime's exact out-of-line check, 0069's fast path off), `RSX_VERTEX_THREADS=0` (no async vertex fetch), and
`RSX_RING_GUARD=1` once (a `[ring-guard] ... reused` line in the log would prove this section wrong on Proton).

## 2-core mode and slow graphics cards (patch 0075, branch `speed-115`)

Player reports for 1.1.5: an i3-3240 (2 cores / 4 threads, 3.4 GHz) with a GT 730 4 GB and an i5-4210M (2 / 4)
stay under ~20 fps; an i5-2500 (4 / 4, 3.3 GHz, the same per-core speed) with a GT 730 2 GB reaches 55-60. The
i3-3240's log (GitHub #12) was read as "game 17 ms + render translation 27 ms on 2 cores", and the `[slow-frames]`
verdict told the player to lower an Internal resolution that was already 0.5x.

### What the logs really say

| | i3-3240 + GT 730 4 GB, 0.5x | i5-2500 + GT 730 2 GB, Native |
|---|---|---|
| graphics card | `feature level 11_0, resource binding tier 1` (the GT 730 with the Fermi chip, GF108) | `resource binding tier 2` (the Kepler GT 730, GK208) |
| fights | 20 fps (15.6 at 2x: 16x the pixels cost 22 % of the frame rate) | 55-60 fps |
| median per frame: game / translation / **GPU wait** / present | 22.1-23.5 / 26.6-28.5 / **20.0-20.8** / 5.6-5.7 ms | 10.1-11.0 / 3.4-3.6 / 0.0 / 0.0 ms |
| GPU busy | **32.2-36.6 ms a frame**, 66 % of the time | 3.6-5.2 ms a frame, 19-31 % |
| the game thread's processor time | 16.9-17.5 ms a frame | 7.0-9.5 ms a frame |
| placement | `ideal LP 2 / 0 / 2`: the sound core's ideal processor was the game thread's | 3 cores, all different |

- The "render translation 27 ms" was **20 ms of waiting for the GPU**: with one frame in flight the walker records
  nothing of a frame until the GPU has finished the one before (patch 0063, "Recording the next frame while the
  GPU draws"). The translation's own work was ~6.6 ms (the i5-2500: 3.5).
- The GPU needs 32-37 ms a frame, and that time hardly follows the resolution (0.5x -> 2x, 16x the pixels: 20 ->
  15.6 fps).
  It is per-draw cost on the old card -- the Fermi GT 730 has a quarter of the Kepler one's shader units and
  D3D12 resource binding tier 1 (descriptor tables emulated by the driver) -- not pixels. No card of that kind
  here to measure on; see "What is left".
- The frame was game + GPU wait + recording in series: 22 + 20 + 6.6 ms, about 50 ms (20 fps), while the GPU
  idled a third of the time.

### What changed

| change | why | switch |
|---|---|---|
| **Two frames in flight on a dedicated graphics card** (was: only with `RSX_FRAMES_IN_FLIGHT=2`). Integrated graphics keep one: there the overlap made the GPU's passes slower than it saved (0063). `[pacing] frames in flight: N (why)` is always logged | the walker records the next frame while the GPU draws: game + wait + recording becomes the longer of the two | `RSX_FRAMES_IN_FLIGHT=1` / `=2` |
| **An honest `[slow-frames]` verdict** (below) | a lower resolution is suggested only when it helps | -- |
| **Per-pass GPU times by default on resource binding tier 1** (`[gpu-pass]` every 600 frames, patch 0051; the problem report keeps the last 4) | the next tier-1 log says which passes take the 32 ms | `RSX_GPU_PASSES=0` / `=1` |
| **2-core mode** (auto on 2 physical cores or fewer, `[sched] processors: ... 2-core mode`): the ideal processors of the game thread, the translation and the sound core on three different logical processors -- the game thread on its core, the other two on the other core's two (was: the sound core on the game thread's) | the sound core (25-30 % of a processor) preferred the game thread's processor | `PS3_TWO_CORE=0` / `=1` |
| `PS3_TWO_CORE_OWN=1` (off): the game thread's core for it alone (CPU sets; the other core is also the process's default set, so the driver's and audio's threads stay off it); `PS3_TWO_CORE_GAME=rest|own|any` where the game's helper threads go then | measured slower (below); there for a player with a real 2-core PC to try | -- |
| **Shader warm-up after BUILD GAME** (`tools/shader_warmup.py`, `build_game.py --warmup`, the launcher's Build tab step "Shaders") | the first fights on every stage stutter while their pipelines are made | `build_game.py` without `--warmup` |
| **A8R8G8B8 textures without the per-texel decode** (identity remap: a byte rotation per texel) | the intro movie's and the menus' 1280 x 720 texture every other frame: 3.5 -> 0.7 ms (below) | `RSX_TEX_FAST=0`; `RSX_TEX_FAST_CHECK=1` decodes both ways and counts differences |
| `RSX_RING_GUARD=1` (0070's test hook) keeps one table per frame slot | with two frames in flight it reported reuse that was not there | -- |
| Test hook `RSX_TEST_SLOW_GPU=<loops>[,<groups>]`: a compute dispatch of fixed length before every present -- a slower graphics card on a fast one (the RTX 3090 here: 1,000,000 loops at 256 groups ~3.5 ms, 6.3 million ~12 ms, 16 million ~32 ms; not linear, calibrate with the GPU busy line) | measuring frames in flight without an old card | off unless set |

### The verdict

`[slow-frames]` ends with one of these when 10 % or more of a 30 s window was slow or late for its vblank (late
frames count since 0075: a steady 50 fps has no frame over 20.9 ms and got no verdict before):

| verdict | when | the launcher after the game |
|---|---|---|
| `GPU-bound: the graphics need X ms a frame -- a lower Internal resolution is what helps` | GPU busy >= 85 % and the resolution above Native, or integrated graphics | "choose a lower Internal resolution" (as before) |
| `GPU-bound: the graphics card needs X ms a frame at Native (720p) -- Internal resolution Lowest may help a little; the card itself is the limit (...)` | GPU busy >= 85 % at Native | "the graphics card is too slow for this game; Internal resolution Lowest helps a little at most" |
| `GPU-bound: the graphics card needs X ms a frame at <step> -- the card itself is the limit (an old graphics card: resource binding tier 1), a lower Internal resolution saves little` | GPU busy >= 85 % below Native | the same |
| `integrated graphics busy N % of the time: ...` | integrated graphics busy >= 50 % (0063, unchanged) | as before |
| `CPU and GPU in turn: the game needs X ms a frame and the render translation Y, then the frame waits Z ms for the graphics card (...), busy N % of the time with 1 frame in flight` | GPU busy >= 50 % and a median GPU wait of 4 ms or more | "because of the processor ... a lower Internal resolution does not help" |
| `translation hitches: N slow frames waited for the render translation (median Y ms) -- pipelines (cached for the next start) and textures made at first sight` | most slow frames from the translation, its median under half a frame | -- |
| `CPU-bound: the game needs X ms a frame and the render translation Y (2 processor cores: 2-core mode); the graphics card is busy N % of the time (resource binding tier T) -- a lower Internal resolution does not help` | everything else | "because of the processor ... close other programs" |

The game part is its average (release -> flip request), the translation its median with the GPU wait taken out.
Before, "GPU-bound" came whenever half the slow frames had waited for the GPU: the i3-3240's window, 66 % busy at
0.5x. The problem report's "What the log says about speed" names the card-bound and the CPU-bound windows too.

### Measured

**2-core stand-in.** Two cores / four threads of the 7950X by affinity (`--cpus 0xF000`: logical processors
12-15), `tools/slow_core.py` taking those four processors for 70 or 78 % of every 4 ms (the game gets what an
older 2-core CPU would give it), `tools/fight_bench.py --polite` (Lili vs Asuka, stage 20), one run per row,
other agents' games and builds on the rest of the PC (the "other load" column moves fps by +-3-5):

| slow cores | build / setting | fps | game part ms (median) | translation ms | context switches/s |
|---|---|---|---|---|---|
| 70 % | 1.1.5 base | 59.9 / 53.3 | 11.4 / 12.3 | 2.3 / 5.0 | 5,473 / 5,646 |
| 70 % | the game thread's own core (CPU sets, everything else on the other core; and no spinning) | **40.1** / **42.0** | 12.4 / 11.9 | **7.3** / 7.3 | 3,641 / 4,155 |
| 70 % | no spinning (vertex worker, ticker) + the ideal processors | 53.0 | 12.2 | 6.9 | 7,475 |
| 78 % | 1.1.5 base | 40.5 | 16.3 | 8.0 | 4,736 |
| 78 % | no spinning + the ideal processors | 39.1 | 16.5 | 8.1 | 5,758 |
| 78 % | ... + no vertex worker (`RSX_VERTEX_THREADS=0`) | **35.8** | 16.0 | **11.9** | 4,002 |
| 78 % | ... + one SPURS job thread (`SPURS_JOB_THREADS=1`) | 39.6 | 16.4 | 8.0 | 5,733 |
| 78 % | ... + both | **33.0** | 18.8 | 12.0 | 3,667 |

The game thread on a core of its own put the translation, the renderer thread, the sound core, the skinning and
the game's helper threads on the other core -- their processor time per frame is three to four times the game
thread's (the sound core alone 4.2-4.7 ms against the game thread's 3.6-4.0), so they queued and the translation
tripled. Fewer workers made the translation longer (it decodes the vertices itself), no spinning cost wake-ups
(+20-30 % context switches) for nothing measurable. So 2-core mode keeps the pools and the spinning as they were
and changes only the ideal processors (`PS3_TWO_CORE_OWN=1` is there for a player with a real 2-core PC: an Intel
core with Hyper-Threading may behave differently from this stand-in).

The final 2-core build against 1.1.5's base, two interleaved rounds, slow cores at 70 % (`off` = this build with
`PS3_TWO_CORE=0`):

| | base | 2-core mode (the ideal processors) | `PS3_TWO_CORE=0` |
|---|---|---|---|
| fps, round 1 / 2 | 56.2 / 56.2 | 56.6 / 56.7 | 57.2 / 57.4 |
| game part median ms | 11.9 / 11.9 | 11.9 / 11.8 | 11.8 / 11.7 |
| game thread CPU ms a frame | 4.1 / 4.0 | 4.0 / 4.0 | 4.0 / 4.0 |

Within the noise of the PC's load: the ideal processors neither help nor cost on this stand-in. They stay because
they undo a plain misconfiguration (two busy threads asking for one processor), not for a measured gain.

**Frames in flight with a slower GPU.** `RSX_TEST_SLOW_GPU` on the RTX 3090, the game on 2 cores / 4
threads with slow cores at 70 % (the game part ~12 ms, the translation ~5 ms), paired runs, one frame in flight
(`RSX_FRAMES_IN_FLIGHT=1`, 1.1.4's default) against two (1.1.5's default on a dedicated card):

| GPU per frame | one frame in flight: fps | two frames in flight: fps | `[slow-frames]` (two in flight) |
|---|---|---|---|
| 13.8 ms (3 rounds, then a 4th pair) | 49.8 / 49.7 / 49.0 / 49.8 | **52.9 / 55.7 / 53.1 / 56.3** | median GPU wait 3.4 ms -> 0.0; translation 8.0 -> 5.0 ms; `CPU-bound: the game needs 11.6 ms a frame and the render translation 4.9 ...` |
| 33.5-33.8 ms | 26.4 (GPU 90 % busy) | **29.2** (97 % busy) | GPU wait 30.5 -> 23.9 ms; `GPU-bound: the graphics card needs 33.8 ms a frame at Native (720p) -- ...` |

+7-13 % at 13.8 ms, +10 % when the GPU alone needs 34 ms. For the i3-3240's frame -- game 22 ms + GPU wait 20 +
recording 6.6, the GPU 32-37 ms -- the same arithmetic gives the longer of the two, ~35 ms instead of ~50: about
28 fps instead of 20 (an estimate: the old card itself is not here).

**Same game.** Rollback pair, RTT 150 ms +-5, 3 % loss, Asuka vs Lili on stage 20: the host with two frames in flight
(the new default), the joiner on 2 cores / 4 threads (`--cpus2 0xF000`: 2-core mode on) with one frame in flight:
`sync check through frame 3599: 0 mismatching` on both sides, the same result hash `d31cd26d2dfc199e`. Lockstep
pair, RTT 30 ms, 1 % loss, Jin vs Lili on stage 25, host one frame in flight, joiner two: 0 mismatching through
frame 6599, the same hash `868fd12296ab5236`. Frames in flight change when a frame is recorded, never what the game
computes. With the final build: smoke quick PASS (5 of 5), e2e `net_rollback --short` PASS (84 checks: RTT 20-250,
loss, jitter, the relay path) and `net_internal_res` PASS (4K against Lowest, a match and a rematch with the same
hashes; the scenario now marks the step as chosen -- since igpu-114 an unmarked step is Auto/Native, so both games
had run at Native).

**Ring reuse with two frames in flight.** `RSX_RING_GUARD=1` (patch 0070) reported ~1,800 ring ranges "reused
while list N still uses them" with two frames in flight -- all of them false: the guard kept one table per ring,
while each frame slot has rings of its own (offset 0 of slot 1's vertex ring is not offset 0 of slot 0's). It now
keeps one table per slot. With two frames in flight and the slow GPU: 4,331,112 ring ranges checked, **0 reused** before the GPU was
done with them.

**Shader warm-up.** PSO misses (`RSX_HITCH_LOG=1`: decompile + D3DCompile + driver) in the first fight of a
pair and stage, one shader cache folder that grows from empty, 7950X:

| fight (cache before it) | PSO misses | ms in all | worst frame's share |
|---|---|---|---|
| Lili vs Asuka, stage 20 (empty) | 93 | 1,068 | 136 ms |
| the same again | 0 | 0 | -- |
| Kazuya vs Heihachi, stage 33 | 34 | 288 | 92 ms |
| Law vs Jin, stage 25 | 38 | 197 | 46 ms |
| Asuka vs Dragunov, stage 31 | 19 | 203 | 71 ms |
| Paul vs Nina, stage 17 | 21 | 180 | 104 ms |
| Bryan vs Xiaoyu, stage 0 | 14 | 88 | 59 ms |

Every new stage or pair of fighters brings 15-40 pipelines, 0.1-0.3 s in all and single frames of 50-140 ms on
this PC -- two to three times that on an i5-2500. `tools/shader_warmup.py` plays them once after BUILD GAME. **Skip
warm-up** on the Build tab (next to the step line while "Shaders" runs) ends it at once: the launcher writes
`<out>\logs\warmup.skip`, the warm-up asks the game to quit, notes "skipped" in warmup.json (the next BUILD GAME of
the same game does not start it again; "Redo every step" does) and exits 0 -- the build ends as built and the first
fights build the rest.
After the warm-up -- all 18 stages of the stage select, every fighter of the select screen once (Jinpachi is
locked offline: in a first run his fight never started, so the tool leaves him out), 18 of 18 fights in **205 s**
here (about 11 s a fight with the boot; P1 presses buttons for 6 s of each, so hit sparks and effects are drawn
too -- with idle fighters for 4 s a warmed stage still met 10 new pipelines) -- the first fights met **0-4 new
pipelines** where an empty cache met 14-93: Paul vs Law on stage 25: 0, Lei vs King on stage 18: 3, Lili vs Asuka
on stage 20: 4 (cold: 93); one pair still met 20 (Eddy vs Jack-5 on stage 27, the pair the warm-up had fought
there: what a 14 s fight with more moves draws beyond 6 s of them). It runs once per built game (`warmup.json`
next to the cache, keyed to `t5dr.exe`'s size and time stamp); a fight that does not start within 2 minutes, a
game that stops or the 12-minute limit end it with a note, never the build. The next game start re-creates the
recorded pipelines on a background thread at below-normal priority (`[pso-prewarm] 491 pipeline(s) created
ahead`).

**The i5-2500's first 30 s.** 304 slow frames from the render translation at a median translation of 0.7 ms
were not pipelines: the first 45 s after start (intro, title, menus) on this PC had 6 PSO misses with an empty
cache (66 ms) and none with a warm one -- and the warm start still had 93 slow translation frames in its first
30 s window (the cold one 46). What took the time: the intro movie's 1280 x 720 A8R8G8B8 texture, uploaded every
other frame, 4.0 ms of decoding each (855 such uploads in 45 s). Patch 0075 decodes that kind of texture -- 32-bit A8R8G8B8 with the
identity remap, the commonest -- as one byte rotation per texel instead of `decode_texel`'s format switch and
four remap lookups. The first 45 s after start, 2 cores / 4 threads, two rounds:

| build | 1280 x 720 uploads over 0.5 ms | their median | walker CPU per frame, p99 |
|---|---|---|---|
| per-texel decode | 855 / 855 | 3.52 / 3.49 ms | 4.51 / 4.11 ms |
| patch 0075 | 856 / 855 | **0.66 / 0.72 ms** | **1.11 / 1.34 ms** |

`RSX_TEX_FAST_CHECK=1` decoded 833 such levels both ways: 0 different. `RSX_TEX_FAST=0` is the old decode.

**The game thread.** A stack profile of the main thread in a fight on 2 cores / 4 threads (`PS3_HOST_PROF`,
20 s): 87 % of its samples wait for the flip (the frame's own work is done in 3.5 ms here), and the busy part is
as flat as in patch 0061's profile -- the hottest lifted function 0.9 % of all samples (`0x36AFB8`), the
skinning jobs the game thread runs itself while it waits for a job list (`SPURS_JOB_HELP`) 1 %. Nothing on it
is worth a change of its own now.

### Not done, and what is left

- **The old card's 32-37 ms of GPU time.** Not measurable here (every GPU on this PC is resource binding tier 3).
  Two candidates, both per draw rather than per pixel: tier 1's emulated descriptor tables (on tier 1 the
  driver turns every descriptor table the renderer sets -- up to three a draw, ~830 draws -- into the card's
  fixed binding slots), and the frame's vertices, indices and
  constants, which live in upload heaps in system memory and are read by a dedicated card over PCIe while it draws
  (the new `[gpu-pass]` lines say how many MB a frame: here 2.8 MB of vertices, 0.8 of indices, 4.3 of vertex
  constants -- 8 KB a draw -- and 0.03 of pixel constants: ~470 MB/s at 60 fps, a few ms a frame on a card in a
  PCIe 2.0 x8 slot, more if it reads them slowly). The `[gpu-pass]` lines of a tier-1 player's next log
  (on by default there) say which passes take the time; ask the GT 730 player for one fight's log with 1.1.5.
- **A real 2-core PC.** The stand-in slows every processor alike; an i3's Hyper-Threading shares one core's
  execution units between two threads, which the stand-in does not reproduce. `PS3_TWO_CORE_OWN=1` (and
  `PS3_TWO_CORE_GAME=own`) against the default on such a PC would settle whether the own core helps there.
- **The i5-4210M** (2 cores, a laptop: power saving on by itself) sent no game log.
## Graphics settings for weak graphics cards (1.1.5, patch 0079, branch `graphics-115`)

Owner's 1.1.5 list: more graphics settings for weak graphics cards, each measured, and a "Lowest" preset for old
cards. **Launcher -> Settings -> Graphics (weak graphics cards)**: Shadows and Effects, each On (default) / Off,
and two buttons: **Lowest (old graphics cards)** (Internal resolution Lowest; stage blur / glow and shadows off;
effects stay on -- owner, 1.1.5: the hit effects show what happens in a fight) and **Default** (puts them back: Internal resolution as the launcher picks it -- Auto on integrated graphics,
else Native --, stage blur / glow Off as since 1.1.4, shadows and effects on). Window, VSync and power saving are
not touched. Every setting changes only what is drawn: no guest memory, no command the game sees, so the two PCs of
a match may choose differently (pairs below).

| setting | variable | what is not drawn | GPU ms per fight frame, integrated Radeon, Native: on -> off | translation ms per frame: on -> off |
|---|---|---|---|---|
| Shadows Off | `PS3_SHADOWS=0` | the 512 x 512 shadow map the game draws from the light every frame (183 of 832 draws on stage 20: both fighters and the stage objects again) and its depth snapshot; every shadow lookup returns "lit" | stage 20: 2.21 / 2.23 -> 1.98 / 1.97 (-11 %); stage 34: 2.62 -> 2.40 (-8 %) | stage 20: 1.66 -> 1.47-1.51 (-10 %); stage 34: 1.50 -> 1.33 (-11 %) |
| Effects Off | `PS3_EFFECTS=0` | the see-through effects of the 3D scene: hit sparks and the other hit effects (the EWGF lightning too), flames, smoke, mist, haze, sun glare, neon glows, the waterfalls | stage 20: 2.21 / 2.23 -> 1.90 / 1.88 (-15 %); stage 19: 1.83 -> 1.28 (-30 %); stage 34 (the mist): 2.62 -> 0.88 (**-66 %**) | stage 20: 1.66 -> 1.46-1.48 (-11 %); stage 19: 1.84 -> 1.36 (-26 %); stage 34: 1.50 -> 1.32 (-12 %) |
| Internal resolution Lowest (already there) | `PS3_INTERNAL_RES=lowest` | -- (the 3D scene at half size) | stage 20: 2.21 -> 1.09 (-51 %) | unchanged (1.71) |
| **Lowest preset** | all of the above | | stage 20: 2.21 / 2.23 -> 0.82 / 0.81 (**-63 %**); stage 34: 2.62 -> 0.41 (**-85 %**) | stage 20: 1.66 -> 1.32 / 1.33 (**-20 %**); stage 34: 1.50 -> 1.20 (-20 %) |

How measured: `tools/fight_bench.py --polite RSX_ADAPTER=radeon PS3_STAGE_BLUR=0 [setting]` (the launcher's
default stage blur Off is the baseline), Lili vs Asuka, P1 attacking, window fight start +24..42 s, medians of the
frame log (`gpu_us`: D3D12 timestamps; `xlat_us`: the walker's translation of the frame). Two rounds for stage 20
(the two values), one for 19 and 34; the PC was quiet (1-5 of 32 logical processors busy with other agents' games,
2.7-5.1 in round 1). The GPU is this PC's integrated Radeon (the Ryzen 9 7950X's 2 RDNA2 compute units, about a
UHD 620 / Vega 3 class): the weakest graphics this PC has. **No GT 730 was available**; on the players' GT 730s
the GPU share of the frame is larger (a Kepler GT 730 2 GB: ~5 ms a frame; the old tier-1 GT 730 4 GB: 32 ms at
0.5x, see the 1.1.5 notes), so the same percentages are worth more milliseconds there. The game ran at 59.9-60 fps
in every row: on this PC these settings buy headroom, not frames.

**Where the GPU time goes** (`RSX_GPU_PASSES=2`, new: a timestamp before every draw, the time per pipeline and per
target, `[gpu-pass] draws per target: ...`; stage 20, Native, integrated Radeon, two 600-frame windows): the 3D
pass (2048 x 1440, ~610 draws) 1.74-1.92 ms of 2.3-2.5 -- opaque draws 0.96 ms, alpha-blended draws that write
depth 0.46, see-through effects that do not write depth 0.39 --; the shadow map pass 183
draws 0.05 ms plus its depth snapshot 0.055 ms (the shadow lookups in the 3D pass ~0.13 ms more); the two display
buffers (downsample + HUD) 0.2; the present 0.12; the glow buffers 0.1. The CPU side follows the draw count: the
shadow map is 22 % of the draws, the effects 17 %, and both are skipped before their vertices are fetched, so the
walker translates 10-26 % less per frame (a tier-1 GT 730 PC with 27 ms of translation would save in proportion,
if its time per draw is like ours -- not measured).

**Measured and not offered:**

- *Texture detail* (mipmapped textures one level coarser, LOD bias +1): stage 20 GPU 2.21 -> 2.23 ms, translation
  1.66 -> 1.69: nothing. The game's textures are small (32-256 texels), already bilinear with point mip selection
  (no trilinear to drop), and Internal resolution Lowest already samples one mip level coarser. Removed again.
- *Fewer effects* (only the additive ones, a destination factor of one): they are a few mist wisps on stage 34;
  hit sparks, flames and waterfalls are alpha-blended. Stage 20 2.22, 34 2.61, 19 1.82 ms: nothing. Removed again.
- *Post effects*: the only ones are the stage blur and glow, already a setting (Off by default since 1.1.4).

### How each switch works

**Shadows Off.** A shadow sampler is a 2D depth texture read with a depth compare (the rule of the PSO's
`shadow_mask`). With `PS3_SHADOWS=0` the HLSL helper returns what an empty map gives
-- the far plane, 1.0, compared with the fragment's reference: lit, for the compare Tekken 5 DR uses -- without
reading the map (`rsx_fp_apply_shadow_compare`, zfunc bit 16, part of the PSO identity like the compare op). The
binding leaves the unit white and makes no depth snapshot. The map's address is noted at that binding, and every
later draw into it (its zeta, a pass smaller than the canvas, depth writes on; within 2 s of the last read) returns
at the top of `sink_end_impl`, before its vertices are fetched. Its clears stay. The log: `[display] shadows: off
(PS3_SHADOWS) ...`, `[shadows] off: shadow map 0:0xAF0000 (512x512) is not read, its draws are skipped`.

**Effects Off.** A draw into a pass at least as large as the canvas that is not a display buffer (the 3D scene;
the HUD, the menus' 2D and movies are drawn into the display buffers), with blending on, the depth test on and depth
writes off, returns at the same place. Stage blur / glow composites (no depth test) and glow buffers are not
touched (they are Stage blur / glow's). The log: `[display] effects: off (PS3_EFFECTS) ...` and the first skipped
frame. What it hides, from the stage tour below: every hit spark and hit effect (GitHub #12's EWGF lightning is one
of them: so Effects is On by default and only the Lowest button the player clicks turns it off, and the hint says
so), the torches and waterfalls of stage 19, the neon glows of stage 21, the sun glare of stage 20, the haze of
stage 17, the ground mist of stage 34 (all 18 stages below).

### Checked

- **Same game, different pictures.** Lockstep pairs (`tools/rollback_net_test.py --mode1 off --mode2 off --fight
  lil,ask,<stage>,2`, host default, joiner Shadows and Effects Off, `T5_NET_SHOT=300,900` with every surface
  dumped): all 18 stages, 17-34 (+ 5 pairs with only the additive effects off): 0 mismatching frames in every
  pair. Rollback pairs (the online default, `--mode1 default --mode2 default --rtt 100 --jitter 5 --loss 2`), host
  default, joiner the Lowest preset (Internal resolution Lowest, shadows and effects off), stages 19 and 34, one
  whole match each: 0 mismatching frames on both sides (through frame 7,799 / 7,199), the same result hash on
  both sides (`0c9e26ce073b4f1b` / `8f3adec5c4b4d1bd`), 881 / 879 rollbacks (1,605 / 1,444 frames re-simulated).
- **The pictures.** The frame-exact pairs show the two pictures of the same game frame side by side: the shadows of
  the fighters and the stage objects are gone, and with Effects Off the list above.
  Per stage, what Effects Off hides besides every hit spark: 17 the haze behind the dragon skeleton, 19 the
  torches and the two waterfalls (the one loss that looks like something is missing), 20 the sun glare, 21 the
  neon glows of the bowling balls, 24 the lamp and pumpkin glows, 26 the lantern glows, 27 the glow over the sea,
  29 the steam, 33 the dust and smoke, 34 the ground mist; 18, 22, 23, 25, 28, 30, 31, 32 only the hit sparks
  and small things. No stage shows a hole or a wrong colour.
- `tests/test_graphics_settings.py`: the launcher settings (default on, Off sends 0, saved, unknown values, Extra
  settings win, the presets, the problem report, every catalog), the patch (switches, host pixels only, skipped
  before the vertices, PSO identity) and `tests/c/graphics_test.c` (the shadow-off HLSL compiles with D3DCompile and
  differs from the shadow-on program only in the compare's function number). i18n: 0 problems; the layout check at
  100 / 133 / 150 %: 0 problems in every language.
- Local evidence: `build/int115/i-runs/` (git-ignored, outside the repository).

### Not done

- Measured on a GT 730: none was available. A GT 730 player's game log with Lowest against default would show it
  (`[slow-frames]`, GPU busy and the translation median).
- The tier-1 descriptor path and the translation per draw on old cards are agent C's (speed-115); this patch only
  removes draws.

## Online pictures and old graphics cards (1.1.5, patch 0081, branch `render-online-115`)

Two questions for 1.1.5: which draws the renderer drops in rollback games (patch 0076 counted 1-2 per game with an
unusual primitive type, only in rollback runs) and whether anything visible is lost online (GitHub #12: the EWGF's
lightning missing); and what can be taken off the per-draw work of an old graphics card with D3D12 resource
binding tier 1 (the Fermi GT 730: 32-37 ms of GPU per frame, "2-core mode and slow graphics cards" above).

### The dropped draws of rollback runs were walker garbage, gone since patch 0035

`drop{prim}` above 0 is in 59 game logs under `build/`, all of them rollback games -- and all 59 from 2026-10-17,
the day before patch 0035 (docs/ROLLBACK.md "The GCM ring's last word, and the drain thread's recycle"). Every one
of them also has `FIFO JUMP to unmapped IO` / `FIFO CALL to unmapped IO` and `FIFO resync` lines (471 in the 59
logs): the drain thread's recycle had rewound the ring under a title still writing it, and the FIFO walker parsed
the previous lap's leftovers -- a `VERTEX_BEGIN_END` argument that was no primitive type at all. Of the 2026-10-17
logs with the renderer's counters, 421 of 730 rollback logs and 17 of 1,597 offline ones have those jumps, and only
rollback logs with jumps have a dropped "primitive" (59 of the 421); of the 271 rollback logs since 2026-10-18 none
has a jump or a dropped draw of any kind (`drop{...}` all 0), and neither have the pairs of this branch (among them
one session of six matches at RTT 150 with 2 % loss, both sides mashing motions and the joiner stuttering 60 ms every
0.2-0.6 s: 30,600 frames, 0 dropped draws of any kind, 0 mismatching frames). So the two draws a game were never an
effect, and the renderer drops nothing online any more.

Patch 0081 makes the next one say where it came from: the note names the FIFO offset of the packet (the walker's
`get`), the flip, the colour target and the 25 ring words around it (`[live-draw]   ring at 0x...: ... [word]
...`), `RSX_PRIM_NOTES=n` names more than the first three of a kind, and with `PS3_LATENCY_LOG` every one is a `Z`
line on the latency log's clock, next to the rollbacks (`M`/`Q`) and boundaries (`N`).

### The EWGF's lightning (GitHub #12): lost with long frames, not with rollback -- still open

**How it was looked at.** A scripted EWGF in a pair (`build/int115/s-runs/ewgf_pair.py`, local): Kazuya on the host
does f, n, d, d/f+2 every 150 frames from frame 1000; Heihachi on the joiner taps R2 every 5 frames (no move, but
an input change: the host rolls back 1-3 frames all the time and through every EWGF; the joiner rolls back when the
host's motion arrives). The same script in a lockstep pair is the same game frame for frame. With `LD_FRAME_DUMP`
gated by the `T5_NET_SHOT` gate every presented frame of the 30 after a press is written on both PCs, and with
`RSX_FX_COUNT=1` (patch 0081, diagnostics, off by default) the latency log gets per present the effect draws the
game submitted (`H` lines; `Y` is patch 0080's skipped tick). Offline: the same moves as scripted input of a direct
fight (`ewgf_off.py`, local, after agent D's), with `RSX_TEST_SLOW_GPU` for a slow graphics card.

**What the pictures show.** Rollback host, rollback joiner, lockstep host and lockstep joiner show the same frames:
the hit spark, the blue lightning around Kazuya's arm and on Heihachi, from 9 frames after the press; only the
arcs' shapes differ on every screen (they differ between the two PCs of a lockstep pair too: a random source outside
the game's synchronized state). Re-simulating the EWGF's frames loses nothing. (The game's "particle" thread, a
thread beside the frame whose memory is in the rollback state, was checked as a suspect: parked with no post pending
at every boundary of these pairs, so no snapshot or restore catches it half way.) But in some EWGFs the lightning was
gone after one or two frames on one PC -- 2 of 8 on the rollback host of the first pair, and one on the lockstep host
as well -- ~40 draws a frame fewer for the rest of the effect (frames.csv), the renderer dropping none (`drop{...}`
all 0): the game had not submitted them. Those runs dumped every frame of the window (the dumps made those frames
25-35 ms long); without the dumps, at 60 fps, 12 of 12 EWGFs kept the lightning on both PCs, rollback or not.

**Long frames, not rollback.** Offline, the same scripted EWGFs/WGFs, the frames (presents) of each hit with 40 or
more effect draws above the count before the press (attempts 3-6):

| run | fps | effect frames per hit |
|---|---|---|
| RTX 3090 | 60.0 | 63, 70, 59, 67 |
| + a GPU of ~12 ms a frame (`RSX_TEST_SLOW_GPU=6300000,256`) | 60.0 | 63, 70, 59, 67 |
| + a GPU of ~32 ms a frame (`RSX_TEST_SLOW_GPU=16000000,256`, the GT 730 of #12), 10 runs | 28.3-29.4 | 13, 5, 11, 3 in 8 runs; 43, 25, 50, 40 and 64, 40, 47, 61 in the other two |

The effect is not aged faster, it is ended: at 60 fps its draws (~210 a frame with the stage's own ~110) fall off
over ~65 frames; at 29 fps they stay at ~210 for a few frames and drop back to the stage's own in one frame -- and
the stage's own effects are fewer too (106 a frame instead of 112). The game itself stops its effects when its
frames are long, deterministically (8 of 10 runs frame for frame the same) but not always at the same moment. GitHub
#12's PC (i3-3240 + Fermi GT 730, ~20 fps) sees almost none of them ("the electricity effect for the EWGF isn't
visible ... other hit effects as well"); at 60 fps online only a stretch of long frames does it.

**Ruled out** (slow GPU, effect frames 13, 5, 11, 3 each time):

- the renderer: `drop{...}` 0 in every run; the draws are not submitted;
- the vblank handler per frame: a runtime rule that calls the title's vblank handler (0x34BC08: the callback list
  at 0x106D4BE0, the frame semaphore, the counter at 0x106D4D90) only once per frame -- the counter then steps exactly
  1 per flip (2,717 of 2,720) instead of 1-3 -- changed nothing;
- flip completions without a flip: at 29 fps the runtime completed ~1,500 flips a run on vblank ticks between the
  game's `cellGcmResetFlipStatus` and its flip request (8 a run at 60 fps); a gate that completes a flip only after
  a request removed them (3 left) and changed nothing;
- one frame in flight (`RSX_FRAMES_IN_FLIGHT=1`), and timed semaphore waits (none timed out in a slow run);
- the particle thread at rollback boundaries (above).

The two experiments (vblank rule, flip gate) are not in patch 0081: they change the runtime's pacing for nothing
measurable (`build/int115/s-runs/cellGcmSys-experiments.diff`, local).

**Found in 1.1.7** ("Hit effects on slow graphics cards: the walker passed the game's semaphore" below): not long
frames but a card slower than the game; the FIFO walker did not wait for the game's semaphore ACQUIRE (patch 0085).

**Next step** (after 1.1.5, with a player's clip and log): find what ends the effects. Watch the game's effect pool
per frame (`PS3_LATENCY_WATCH`) once it is located, or compare the HLE calls of a 60 fps and a 29 fps fight (a time
source the game reads per frame -- `sys_time_get_system_time`, the timebase, `cellGcmGetLastFlipTime` -- is the next
suspect: everything the vblank and the flip give the game was held at 60 fps values above without a change). From a
player: `RSX_FX_COUNT=1` with `PS3_LATENCY_LOG=<file>` under Extra settings writes the `H` lines that show whether
an effect ended early, next to the frame times.

### Tier 1: less binding work per draw (no such card here; measured as calls and CPU)

Every GPU on this PC is resource binding tier 3, so the GT 730's GPU time cannot be measured here. What can be
measured is the work the renderer hands a tier-1 driver per draw: there the driver emulates descriptor tables --
every table a draw sets is copied into the card's own binding slots -- so the tables set, the heap changes and the
root signature changes are what it multiplies. The tier-1 path (patch 0081) is on by default with `resource binding
tier 1` and off on tier 2 and 3, where nothing changes; `RSX_TIER1_PATH=1` / `=0` forces it, which is how it was
measured here:

- **texture units the fragment program does not sample are not bound**: the game leaves units enabled that the next
  program does not read (1,538 a frame in a fight); each got its texture looked up, hashed, uploaded when new and, when
  it pointed at a render target, a feedback copy. They keep the white texture and the default sampler;
- **a draw that differs from the one before it only in such units keeps that draw's table** (texture or sampler):
  without it the white units made ~13 more tables a frame to set; with it the count is that of the old path;
- **the main descriptor heaps are set once per command list**: every copy, depth snapshot and guest-view pass set the
  same two heaps again and the draw after it once more (on some old cards a heap change flushes the binding state).

`fight_bench` (Lili vs Asuka, stage 20, 3,000 frames), two rounds each, per frame:

| | path off | path on |
|---|---|---|
| draws | 832 | 830 |
| tables set (textures + samplers) | 892 (472 + 420) | 897 (476 + 421) |
| root signatures set | 2 | 2 |
| descriptor heaps set | 3.0 | 1.0 |
| tables copied into the shader-visible heap: textures / samplers | 175 / 33 | 170 / 38 |
| textures hashed | 127 (3.66 MB) | 126 (2.66 MB) |
| renderer CPU: translation / draw recording / texture binding | 1.625 / 1.025 / 0.305 ms | 1.559 / 0.962 / 0.250 ms |

So on a tier-1 card the driver gets the same number of tables, two heap changes a frame fewer, and the CPU side of
the renderer is ~4 % (texture binding ~18 %) lighter; whether the heap changes were part of the GT 730's 32 ms is
what the next tier-1 player log says. Pictures: offline scripted EWGFs on stages 19, 34 and 20, path off against
on, 6 shots each -- pixel-identical whenever the two runs' fights line up (stage 34: 6 of 6; stage 20: 3 of 6 and the
other three within 1,888 pixels of particles, as two runs with the path off differ by up to 2,244); in some runs the
scripted fight starts a frame earlier or later (the training display's input counter 380 against 381), with the
path off as well (stage 20 off against off), and then every shot is a frame apart.

**What a tier-1 player's 1.1.5 log shows.** `[gpu] tier-1 binding path: on (resource binding tier 1)`, and every
`[gpu-pass]` line (on by default on tier 1 since patch 0075) now starts with the binding work per frame before the
passes' GPU times:
`[gpu-pass] 600 frames, N ms GPU per frame in 1.0 lists; per frame: binding 832 draws, tables set 897 (textures
476, samplers 421, vertex textures 0), root signatures 2, descriptor heaps 1.0 of 3.0, constant buffers 639; tables
copied: textures 170, samplers 38.3; units not sampled 1538, tables kept 771 (tier-1 path on) | pass ...`
(this PC's fight; `tables kept`: draws that took the table of the draw before; `descriptor heaps 1.0 of 3.0`:
set of asked). With
`RSX_TIER1_PATH=0` under Extra settings the same line shows the old path for a direct comparison on that card.

### Checked

- Rollback pair at 120 ms RTT (8 ms jitter, 2 % loss, both mashing, 92 s, merged with patch 0080): 0 mismatching
  frames on both PCs, the same final hash, `drop{...}` all 0, no dropped-draw note; patch 0080's skipped ticks still
  cost exactly one refresh each (1 skipped tick: 2 refreshes between two flip completions, 16 times; 4: 5, twice).
- EWGF pairs on the final build (frame dumps on): rollback 0 and lockstep 0 mismatching frames; the lightning at 9, 12
  and 15 frames after the 2 offline, on both rollback PCs and in lockstep (`build/int115/s-runs/
  ewgf_final_online_vs_offline.png`, local: game pictures stay out of the repo); with the dumps' long frames 1 of 8
  EWGFs lost it on the rollback host and 1 of 8 on the lockstep joiner.
- Patch series 0001-0081 applies (`prepare_ps3recomp`) and gives the files built; unit tests, i18n checks.

## City at Sunset: one black frame at a time (1.1.7, patch 0082, branch `sunset-117`)

Player report (1.1.6, Ryzen 7 3800X = 16 logical processors, RTX 3060, a 165 Hz and a 75 Hz screen, borderless,
Native, Stage blur / glow Off = the default): the picture of "City at Sunset" flickers and tears, VSync on or off;
the owner: by day, not at night. "Day" and "night" are two stages: id 4 (`t5s05`, Tekken 5's City at Sunset, the
sunset rooftop; needs the Tekken 5 stages unlocked) and id 21 (`s21`, Dark Resurrection's City Lights, the same
rooftop at night); the game draws each the same way every time. The owner then saw the flicker on this PC in one of
these test runs; on the Mac (Metal) the stage is fine.

### What it was

Single frames whose 3D picture is gone -- black with the HUD on it, sometimes with a slanted sliver of the floor
(the "tear") -- a few times a second, during the fight. The 3D target (`0x017F0000`, 2048 x 1440, the scene drawn at
1536 x 1440) is intact in those frames (read back at the same present); the draw that copies it into the display
buffer, a full-screen quad, drew nothing or one wrong triangle.

Stage 4 is the only stage with a glow pass on the sun (the 3D picture averaged into two 128 x 128 buffers, blurred
twelve times, blended back with two draws; stage 21 and the others have none). With Stage blur / glow Off the
renderer skips the second blend ("glow composites skipped", patch 0043) -- but `sink_end_impl` skipped it after the
draw's vertex fetch had been queued to the vertex workers (patch 0023's asynchronous fetch: the walker reserves ring
space, a worker fills it later). The ring cursors only move when a draw is recorded, so the next draw -- the
full-screen copy -- reserved the same bytes, and two jobs wrote one place. Whichever finished last won: with three
vertex workers (24 or more logical processors, this PC) the copy's job practically always finished last; with one
(every PC below 24 logical processors, and power saving) the walker runs the frame's last jobs itself while the
worker still runs the skipped one, and the copy got the glow quad's vertices and indices. Blur On never skips the
draw (no black frame); a dropped PSO or a debug skip after the fetch had the same hole.

Patch 0082: `sink_end` keeps such space -- when a draw returns after its job was queued and nothing reset the ring
meanwhile, the cursors move past the job's vertices and indices as if the draw had been recorded (one `[rsx-vertex]
a draw ended after its vertex job was queued ... its ring space is kept` line per run). `RSX_VERTEX_KEEP_SKIPPED=0`
gives the old behaviour, for tests.

Why it was missed first: frame dumps (`LD_FRAME_DUMP`) wait for the GPU at every dumped frame, and this PC has
three vertex workers -- neither shows it. Glow on and off gave bit-identical pictures over 600 frames there, the
glow's alpha is 0 in the fight's views. New for this: **`LD_FRAME_DUMP_ASYNC=1`** puts the copy of the presented
picture into the frame's own command list (8 readback slots, a writer thread, nothing waits; frames whose slot is
still busy are skipped and counted), `LD_FRAME_DUMP_ASYNC_SURF=<hex offset>` copies that render target too;
**`tools/flicker_check.py`** runs a scripted fight with it and counts the frames whose 3D picture is less than half as
bright as both neighbours (`--cpus 0xFF`: the game on 8 of this PC's processors, one vertex worker).

### Checked

Scripted direct fight (Kazuya vs Raven, both pads walking, jumping, punching), 6 s of every presented frame from
9 s after the fight state, `LD_FRAME_DUMP_ASYNC=1`, Native, Stage blur / glow Off unless noted; dark-frame counts:

| run | before (1.1.6 renderer / `RSX_VERTEX_KEEP_SKIPPED=0`) | after (patch 0082) |
|---|---|---|
| stage 4, 8 logical processors (1 vertex worker) | 7-17 in each of 15 runs (178 in all) | 0, 0, 0, 0, 0, 0 |
| stage 4, 16 logical processors (the player's) | 10, 11 | 0, 0, 0, 0 |
| stage 4, 4 logical processors | 18 | 0 |
| stage 4, 32 processors with `RSX_VERTEX_THREADS=1` | 14 | -- |
| stage 4, 8 processors, 2 / 3 vertex workers | 1 / 0 | -- |
| stage 4, 8 processors, `RSX_VERTEX_THREADS=0` (fetch on the walker) | 0 | -- |
| stage 4, 8 processors, Stage blur / glow On | 0 | -- |
| stage 4, 32 processors (3 vertex workers) | 0, 0 | -- |
| stages 21, 17, 19, 3 at 8 processors | 0 each | -- |

Toggles that did not change it (stage 4, 8 processors): `RSX_FRAMES_IN_FLIGHT=1` (18), `RSX_XLAT_OVERLAP=1` (9),
`GCM_SEMA_ACQUIRE=1` (11), `PS3_SHADOWS=0` (7), `PS3_EFFECTS=0` (11), `RSX_VERTEX_SPIN=0` / `200000` (14 / 14).
`RSX_XLAT_OVERLAP=0` made it rarer (0-3). Ring reuse against the GPU fence (`RSX_RING_GUARD=1`): none; a source
check of every job (indices and attributes hashed when queued, when the job starts and when it ends): the guest
never changed them; no job finished after its list was submitted.

- The other stages and the fix itself change no pixel: the same scripted fight with synchronous frame dumps from the
  1.1.6 renderer (`build/int115/x-final`) and the new build, both starting the fight at frame 1058, compared frame by
  frame over 152-163 frames each: stages 21, 19, 3 and 4 identical, 17 differing by 0.01-0.02 levels of 255 on average in
  some frames. Glow On / Off gave identical pictures on stage 4 before too (the glow's strength is 0 in the fight's views).
- `tools/flicker_check.py` (and its unit test `tests/test_flicker_check.py`): before, with `RSX_VERTEX_KEEP_SKIPPED=0`,
  14 dark frames at 8 processors and 18 at 4; after 0.
- `tools/smoke/run.py` quick on the new build: 5 of 5 PASS (83 checks). Patch series 0001-0082 applies on a fresh
  `prepare_ps3recomp` and gives exactly the files built.
- Not reproduced here: real scan-out tearing on the player's 165 Hz + 75 Hz screens. With VSync On the swap chain
  presents with sync interval 1 and no tearing flag; VSync Off allows tearing by design. The "tearing" in the report
  matches the slanted sliver of the black frames above, which VSync does not touch -- which is why VSync on or off
  made no difference. If a player still sees tearing on 1.1.7 with VSync On, it is the display path (a driver
  setting that forces VSync off, e.g. the NVIDIA control panel's Vertical sync = Off), not this.

### Performance

`tools/fight_bench.py --polite`, Kazuya vs Raven with P1 pressing buttons, 12-42 s after the fight start, Stage blur /
glow Off, the builds' own warmed shader caches, the 1.1.6 renderer (old, `build/int115/x-final`) and patch 0082
(new) run one after the other per stage; Native and Lowest (`PS3_INTERNAL_RES=lowest PS3_SHADOWS=0`); this PC (32
logical processors, RTX 3090, a 500 Hz screen: the frame times step by the 2 ms refresh, hence the frames over
17.5 ms at 60 fps). Game thread = its CPU time a frame; walker / translation = the renderer's medians; GPU = the
timestamp median; `[gpu-pass]` = the last 600-frame window. No `[slow-frames]` line in any run.

| preset | stage | build | fps | p50 / p95 / p99 ms | frames > 17.5 ms | game thread CPU p50 ms | walker / translation ms | GPU ms (timestamps) | [gpu-pass] ms |
|---|---|---|---|---|---|---|---|---|---|
| native | 4 | old | 59.79 | 16.68 / 19.83 / 20.86 | 190 | 2.05 | 1.45 / 1.44 | 2.721 | 2.956 |
| native | 4 | new | 59.85 | 16.68 / 19.93 / 20.83 | 182 | 2.02 | 1.46 / 1.46 | 2.722 | 2.924 |
| native | 21 | old | 59.95 | 16.68 / 19.66 / 20.68 | 169 | 2.03 | 1.44 / 1.43 | 2.827 | 2.932 |
| native | 21 | new | 59.92 | 16.69 / 19.64 / 20.52 | 167 | 2.10 | 1.46 / 1.45 | 2.835 | 2.916 |
| native | 17 | old | 59.00 | 16.69 / 19.18 / 20.28 | 128 | 2.18 | 1.18 / 1.18 | 2.521 | 2.748 |
| native | 17 | new | 59.92 | 16.69 / 19.06 / 20.22 | 117 | 2.08 | 1.19 / 1.18 | 2.487 | 2.681 |
| native | 19 | old | 59.79 | 16.69 / 18.36 / 19.88 | 130 | 2.29 | 1.56 / 1.56 | 2.308 | 2.633 |
| native | 19 | new | 59.89 | 16.69 / 18.32 / 19.63 | 127 | 2.34 | 1.56 / 1.55 | 2.310 | 2.592 |
| native | 3 | old | 59.91 | 16.68 / 18.63 / 19.88 | 125 | 2.54 | 1.02 / 1.02 | 2.254 | 2.415 |
| native | 3 | new | 59.91 | 16.68 / 18.61 / 19.98 | 129 | 2.56 | 1.03 / 1.03 | 2.264 | 2.423 |
| lowest | 4 | old | 59.77 | 16.68 / 19.83 / 20.79 | 177 | 2.04 | 1.41 / 1.40 | 2.073 | 2.226 |
| lowest | 4 | new | 59.92 | 16.68 / 19.94 / 20.72 | 180 | 2.02 | 1.42 / 1.42 | 2.066 | 2.229 |
| lowest | 21 | old | 59.92 | 16.67 / 19.52 / 20.64 | 161 | 2.04 | 1.39 / 1.38 | 1.934 | 2.026 |
| lowest | 21 | new | 59.92 | 16.69 / 19.74 / 20.64 | 175 | 2.02 | 1.39 / 1.37 | 1.925 | 2.031 |
| lowest | 17 | old | 59.92 | 16.68 / 19.18 / 20.42 | 119 | 2.05 | 1.14 / 1.13 | 1.517 | 1.588 |
| lowest | 17 | new | 59.83 | 16.69 / 18.80 / 20.28 | 107 | 2.04 | 1.16 / 1.15 | 1.521 | 1.608 |
| lowest | 19 | old | 59.79 | 16.67 / 18.21 / 19.71 | 127 | 2.31 | 1.50 / 1.50 | 1.471 | 1.663 |
| lowest | 19 | new | 59.82 | 16.68 / 17.94 / 19.73 | 128 | 2.30 | 1.55 / 1.54 | 1.468 | 1.637 |
| lowest | 3 | old | 59.88 | 16.69 / 18.72 / 20.10 | 133 | 2.51 | 0.98 / 0.98 | 1.194 | 1.194 |
| lowest | 3 | new | 59.85 | 16.68 / 18.76 / 20.18 | 125 | 2.50 | 1.02 / 1.02 | 1.205 | 1.329 |

Repeats where a number moved: Lowest stage 3 `[gpu-pass]` old 1.19 / 1.30 / 1.30 ms, new 1.33 / 1.32 / 1.32 (the
GPU timestamps the same, 1.20-1.21; the patch adds no GPU work there -- nothing is skipped on stage 3), walker 0.98 /
0.98 / 0.99 vs 1.02 / 0.99 / 1.00 ms; Lowest stage 19 walker 1.50 / 1.50 / 1.56 vs 1.55 / 1.51 / 1.51. Stage 4 on 16
of the processors (the player's count, one vertex worker): fps 59.82 / 59.89 vs 59.85 / 59.76, p99 20.99 / 20.87 vs
21.18 / 21.04 ms, game thread 2.00 / 2.03 vs 2.01 / 2.01, walker 1.42 / 1.42 vs 1.42 / 1.43, GPU 2.74 / 2.72 vs 2.74 /
2.74 ms. The patch's work per draw is two stores and a compare: no regression beyond the run-to-run spread.

## Hit effects on slow graphics cards: the walker passed the game's semaphore (1.1.7, patch 0085, branch `fx-117`)

GitHub #12 (a GT 730 at ~29 fps: "the electricity effect for the EWGF isn't visible") and 1.1.5's open question above
("Long frames, not rollback -- still open"). Found and fixed: the FIFO walker did not wait for the game's semaphore
ACQUIRE, which a real RSX does.

**Not long frames: a slow graphics card.** The scripted EWGFs/WGFs of 1.1.5 (Kazuya vs Heihachi, stage 20, offline;
`tools/effects_test.py` now does it in the repository), effect pictures per hit (40 or more effect draws above the
count before the press, `RSX_FX_COUNT=1`), attempts 3-6, x-final (1.1.5/1.1.6 renderer):

| run | fps | effect pictures per hit |
|---|---|---|
| RTX 3090 | 60.0 | 63, 70, 59, 67 |
| graphics card slowed (`RSX_TEST_SLOW_GPU=16000000,256`, ~33 ms of GPU a frame) | 29.2 | 13, 5, 11, 3 |
| the same with the game's own effect time budgets set out of reach (below) | 29.1 | 13, 5, 11, 3 |
| the game's frame made long on the processor (`PS3_TEST_SLOW_GAME_US=25000`) | 34.3 | 64, 67, 71, 62 |
| the translation made long (`PS3_TEST_SLOW_XLAT_US=25000`) | 34.3 | 64, 67, 71, 62 |
| slowed card, one frame in flight (`RSX_FRAMES_IN_FLIGHT=1`) | 28.4 | 13, 5, 11, 3 |
| **slowed card, `GCM_SEMA_ACQUIRE=1`** | **29.6** | **68, 83, 84, 78** |

Frames of 29-34 ms keep the effects when the processor makes them long; only a card slower than the game ends them,
and it does so the same way in every run. Ruled out on the way: the effect worker's time budgets -- the side thread at
0x1230AC (the "particle" thread) asks the game's frame meter (0x259BB8: time since the frame started, in % of a
60 Hz refresh, from the timebase) before each piece of work and stops past 194.5 % or 94.5 % (float constants at
0x46BCD8, 0x46BD78, 0x46BE4C, 0x46BEEC, 0x46BF6C, 0x46BFE4); poked to 1.7e38 (`T5_DF_POKE`) they changed nothing.
The main thread waits in the flip wait (0x34BA30) in both slow runs; with the slowed card the walker waits for the
card at the start of the next frame's recording (`[slow-frames]`: "GPU wait 29.7 ms", frame log `flush_wait_us`),
in the middle of what the game is writing.

**The cause.** Tekken 5 DR's present (0x34BA30 -> 0x34B9D8) stores its frame counter (graphics object 0x106D4A00
+ 0x28C) into label 0xFD and puts a semaphore ACQUIRE of counter + 1 into the GCM ring (0x39AD48: NV406E
SEMAPHORE_OFFSET 0xFD0, SEMAPHORE_ACQUIRE): the RSX must not run past the end of frame N until the processor has
finished frame N + 1 and stored the next count. The walker honoured that only on macOS (patch 0071, where it was
measured: "no stale reads and full hit effects at 60 fps"); on Windows it passed every acquire, so with a card slower
than the game it translated parts of frames the game was still writing, and the game's effects did not survive it.
Patch 0085 makes the wait the default on every platform (`GCM_SEMA_ACQUIRE=0` passes it again; a wait longer than
`GCM_SEMA_ACQUIRE_MS`, 200 ms, is given up and logged as `[SEMA] acquire ... gave up`; the log says
`[cellGcmSys] semaphore ACQUIRE: the walker waits for the label, as the RSX does` at the first wait).

**Rollback.** Two things, both found with this patch's first build in e2e `net_rollback` (RTT 80 ms: 9.4 fps on
both PCs, "FIFO recycle: drain stalled", the match never finished; 53 `[SEMA] acquire off=0xFD0 == 0x00003098 gave
up after 200 ms (label 0x0000309A)` lines in the two games):

- A re-simulated frame runs its present without waiting for a flip (the rollback answers the flip status itself), so
  the game stores several counts into the label while the walker is still behind the acquire of the first: the label
  steps over the value the walker waits for, and an acquire of exactly that value waited 200 ms. A PS3 never sees
  this (the game cannot get two presents ahead of the RSX). The walker now takes Tekken 5 DR's label as a count: an
  ACQUIRE of v is satisfied by any count at or past v (`cellGcm_set_sema_acquire_geq(1)`, set by
  `src/rollback/rb_state.cpp` at start-up; the runtime's default for other titles stays equality).
- The counter is in the rollback state, the GCM ring is not (docs/ROLLBACK.md section 26): a restore put an older
  count back and the label would go backwards. `rb_state.cpp` keeps the counter live (`kKeepLive`, never restored;
  written by the main thread only, in neither hash), so it only counts up, live or re-simulated, like the ring.
  Watched in a run (`T5_DF_WATCH=106D4C8C`): +1 every frame.

**Checked** (the 1.1.7 tree: integration-117 0c92208 with patches 0082/0083, built from branch `fx-117` as
`w117/E-native`, against agent G's build of the same tree without this change, `w117/G-native1`):

- `tools/effects_test.py` (card slowed to ~29 fps): old 29.6 fps, 13, 7, 11, 2 pictures -- FAIL; new 29.6 fps, 68,
  85, 85, 85 -- PASS; new with `GCM_SEMA_ACQUIRE=0` 29.4 fps, 13, 7, 11, 2 -- FAIL. At 60 fps (not slowed): new 65,
  70, 66, 67 -- PASS.
- The rollback test mode (`tools/rollback_test.py --fight kaz,hei,20,3 T5_RB_MODE=test`, a restore every 60 frames,
  120 s): old tree with `GCM_SEMA_ACQUIRE=1` -- 37 rollbacks in the time (the walker kept waiting), the `[SEMA] ...
  gave up` line at its cap of 12; new -- 93 rollbacks, gameplay hash 0 mismatches in 744 re-simulated boundaries, 0
  acquires given up.
- e2e `net_rollback --replays` (RTT 20/80/150/250 ms, input delay Auto/0/1/2, 2 % and 10 % loss, jitter, the relay
  path): PASS, 323 checks, 11 matches with 0 mismatching frames, 58.2-60.2 fps, all 22 replays identical to their
  live matches. e2e `net_relay_smooth --replays`: PASS, 311 checks, 12 matches with 0 mismatching frames, 58.2-59.6
  fps, all 24 replays identical. 0 acquires given up in all their games (the first build: 53, see above).
- `tools/smoke/run.py --suite quick` (boot and intro, menus, Arcade, VS with two pads, Practice, the title twice):
  PASS, 83 checks; the wait was on in all five games, 0 acquires given up.
- `tools/fight_bench.py` (Kazuya vs Raven, stage blur off, 2 runs each, old / new; the first build of the patch,
  before the label was taken as a count -- offline the label never steps past a value, so that part changes nothing
  there):

| stage, processors | fps | p95 / p99 ms | game thread ms | walker ms |
|---|---|---|---|---|
| 17, all | 59.83, 59.82 / 59.88, 59.88 | 18.9, 18.9 / 18.9, 18.9 -- 20.3, 20.4 / 20.5, 20.4 | 2.06 / 2.06 | 1.18 / 1.16 |
| 19, all | 59.79, 59.85 / 59.79, 59.82 | 18.1, 18.6 / 18.3, 18.4 -- 19.6, 20.1 / 19.9, 20.3 | 2.29 / 2.26 | 1.60 / 1.55 |
| 4, all | 59.85, 59.92 / 59.85, 59.89 | 19.9, 20.0 / 20.1, 20.1 -- 20.9, 20.8 / 21.0, 21.0 | 2.01 / 2.02 | 1.46 / 1.44 |
| 4, 8 (0xFF) | 59.75, 59.82 / 59.82, 59.82 | 19.7, 19.9 / 20.0, 20.0 -- 20.9, 20.8 / 21.0, 21.1 | 2.13 / 2.11 | 1.45 / 1.43 |
| 4, 4 (0xF) | 59.89, 59.85 / 58.77, 59.88 | 19.2, 19.3 / 19.6, 19.5 -- 20.0, 20.6 / 21.0, 20.5 | 2.52 / 2.49 | 1.58 / 1.57 |
| 20, slowed card | 29.84, 29.54 / 29.62, 29.33 | 34.8, 35.1 / 34.7, 35.1 -- 35.4, 36.0 / 35.5, 35.5 | 2.60 / 2.59 | 1.37 / 1.37 |

  No regression beyond the run-to-run spread. The one low run (4 processors, new, 58.77) had one stall of ~0.9 s
  mid-fight (game thread, no acquire given up, other programs on 2.1-2.4 of its 4 processors); its repeat ran 59.88.
  With the slowed card the new build draws the effects again (684 draws a frame against 679) and the card needs
  ~0.2 ms more a frame (33.37 / 33.60 against 33.16 / 33.39 ms): ~0.2 fps, the price of the effects being there.
- `tools/flicker_check.py --stage 4 --cpus 0xFF` (patch 0082's case), two runs: 0 dark frames of 362 and of 362
  (the first build: 0 of 359 and of 362).
- `tests/test_sema_acquire.py` (no game): the patch's default and the "at or past" compare, the series order, the
  counter kept live and in neither hash -- 3 of 3 fail on 0c92208, pass on `fx-117`.

**For a player's log:** `[cellGcmSys] semaphore ACQUIRE: the walker waits for the label, as the RSX does
(GCM_SEMA_ACQUIRE=1); the title's label counts up: at or past the value` at the first wait; `[SEMA] acquire off=0xFD0
== ... gave up after 200 ms` would mean a stall of 200 ms (none in any run here). `GCM_SEMA_ACQUIRE=0` under Extra
settings is the old behaviour.

## 1.1.7: before/after measurements, 2-core PCs and GitHub #12 (patch 0084, branch `perf-117`)

### Repeating the measurements: `tools/perf_compare.py`

One command measures a built game the same way every time and a second prints the before/after table; the 1.1.7
gate runs it on the candidate and compares with the 1.1.6 baseline (`build/w117/perf-scratch/base116*`, local):

    python tools/perf_compare.py run --game <built game folder> --out <dir> [--runs 2]
        [--lock C:/T5DROnline/build/int115/HEAVY.lock --lock-name <name>] [--parts offline,rollback,e2e]

`--lock` takes a comma list too (`...HEAVY.lock,...HEAVY2.lock`): with two heavy slots on the PC a timing run
holds both for each game run (taken atomically and all at once: a slot is never held while waiting for the other;
given back after the run), so no other game shares those slots with a measurement.
    python tools/perf_compare.py table <dir>/results.json
    python tools/perf_compare.py compare <before>/results.json <after>/results.json

- **offline**: `fight_bench.py --polite` direct fights, Lili vs Asuka, stages 17, 19, 4 (City at Sunset) and 13
  (Poolside), 720p Native with the launcher's defaults and with the Lowest preset, on all processors and on 2 cores /
  4 threads by affinity (`--two-core-mask`, default LP 12-15; the game's 2-core mode turns on by itself:
  `PS3_TWO_CORE` auto on 2 physical cores or fewer, `[sched] processors: ... 2-core mode`), `--runs` times each, after
  one unmeasured fight per stage and preset into one shader cache (a player's cache is warm after BUILD GAME). Per
  run: fps, frame p99, frames over 20.9 ms (the `[slow-frames]` limit), the game part / translation / GPU wait
  medians, `[gpu-pass]` GPU ms a frame (`RSX_GPU_PASSES=1`), the game thread's CPU per frame, every thread's CPU.
- **rollback**: `rollback_net_test.py --latlog` pairs (one whole match, Asuka vs Lili on stage 20, both sides
  attacking) through the proxy at RTT 60 +-5 / 1 %, 120 +-8 / 2 %, 180 +-10 / 3 %, 260 +-12 / 3 % (input delay by
  ping, the lobby's 3 above 150 ms and 4 above 250): pictures shown twice or longer while fighting per side and
  match (docs/ROLLBACK.md section 34's measure), present-to-present p99, mismatching frames, fps, rollbacks, the
  display lock's lead (tick -> present: the screen part of input-to-screen, on top of the input delay).
- **e2e**: `tools/e2e/run.py` with real games and a local lobby: `net_rollback` (RTT 20-250, delays, loss, jitter,
  the relay), `net_relay_smooth` on the direct path at the four networks above, `ranked_set`.

Every game run is one heavy step under the shared lock (taken per run, given back after it). The PC's other load is
in every row; compare two builds measured under similar load.

### The baseline: 1.1.6 (`build/int115/x-final`, patches 0001-0081)

`perf_compare.py run --game build/int115/x-final`, 2 runs per row, RTX 3090, 2026-10-28 (other agents' games on the PC
during most of it: "other" = processors busy besides the game). Offline, Lili vs Asuka (fps; frames over 20.9 ms; the
game part / translation medians; `[gpu-pass]` GPU ms a frame; the game thread's CPU per frame):

| | stage 17 | stage 19 | stage 4 (City at Sunset) | stage 13 (Poolside) |
|---|---|---|---|---|
| all 32, default | 59.9 fps; 12; 2.38 / 1.42; GPU 3.09; 2.12 ms | 59.8; 9; 3.04 / 1.80; 2.80; 2.42 | 59.8; 4; 2.44 / 1.69; 4.20; 2.17 | 59.9; 8; 2.70 / 1.42; 2.71; 2.31 |
| all 32, Lowest | 59.9; 8; 2.38 / 1.12; 1.26; 2.11 | 59.7; 8; 3.01 / 1.06; 1.24; 2.43 | 59.8; 6; 2.40 / 1.44; 1.89; 2.15 | 59.9 / 48.0 (\*); 555; 2.78 / 1.36; 0.70; 2.39 |
| 2 cores / 4 threads, default | 59.9; 6; 2.88 / 1.67; 3.09; 2.63 | 59.7; 10; 3.17 / 1.86; 2.69; 2.55 | 59.8; 6; 3.02 / 1.96; 3.61; 2.65 | 59.9; 3; 3.34 / 1.69; 2.66; 2.90 |
| 2 cores / 4 threads, Lowest | 59.9; 6; 2.87 / 1.31; 1.26; 2.62 | 59.9; 8; 3.40 / 1.41; 1.09; 2.69 | 59.8; 6; 3.02 / 1.62; 1.82; 2.65 | 59.9; 4; 3.32 / 1.33; 1.19; 2.88 |

(\*) One run GPU-bound (803 of 816 slow frames "GPU", GPU wait 12.9 ms): another agent's game on the same card; the
second run 59.9. The GPU wait median is 0.0 everywhere else. On this PC 2 cores at full clock keep 60 fps on every
stage and preset; the game's processor time grows from ~21-24 ms a frame on 32 processors (spinning workers) to 14-17
ms on 2 cores (`cpu_ms_per_frame`), the game part from ~2.4 to ~3.0 ms. The `[slow-frames]` lines appear only where
frames were slow (every 5 minutes otherwise), so the medians come from the frame and game-thread logs.

Rollback pairs (per side and match, mean of 2 pairs; 4,229 presents while fighting each):

| network (input delay) | pictures shown twice+ | present p99 | display lead | rollbacks | mismatching | fps |
|---|---|---|---|---|---|---|
| RTT 60 +-5, 1 % (by ping) | 18.0 | 18.9 ms | 13.1 ms | 116 | 0 | 60.0 |
| RTT 120 +-8, 2 % (by ping) | 14.0 | 20.0 | 13.1 | 570 | 0 | 60.0 |
| RTT 180 +-10, 3 % (3) | 18.2 | 20.9 | 13.5 | 569 | 0 | 60.0 |
| RTT 260 +-12, 3 % (4) | 18.5 | 22.1 | 13.9 | 570 | 0 | 60.0 |

The same 1.1.6 pairs again on the quiet PC (11:00-12:00, no other agent's games): 12.8 / 12.0 / 9.8 / 12.2 pictures
shown twice per side and match at 60 / 120 / 180 / 260 ms, p99 18.8 / 19.6 / 20.5 / 21.9 ms, 0 mismatching -- so the
first set's 14-18.5 were mostly the other load, and 1.1.7 (6.2-17.0, table below) is the same as 1.1.6 within the
spread. The gate should compare pairs measured under similar load.

With a warm shader cache (1.1.5's section 34 counted 36-40 at 60-180 ms, ~22 of them shader work in games whose cache
never grew). What is left, by cause (`rollback_frame_times.py`): at 60 ms nearly all "nothing logged" (the machine:
other agents' load); at 120-180 ms half rollbacks of depth 2-3 that ran past the display lock's lead, half the
machine; at 260 ms (delay 4) ~80 intervals a side over 20 ms with a depth-4 rollback in them, of which ~12 cost a
refresh. e2e: `net_rollback` PASS (300 checks, 11 matches, fps 57.3-60), `net_relay_smooth` at the four networks PASS
(0 mismatching), `ranked_set` PASS (170 checks).

### Patch 0084 (timing and host code only; CODE_VERSION unchanged)

- **The SPU signal log's `fflush`** (`runtime/spu/spu_workload.c`, upstream ps3recomp, found by the Mac build's
  `-Wmisleading-indentation`): `if (n++ < 24) fprintf(...); fflush(stderr);` flushed stderr on *every* SPU task signal
  and every task dispatch; the same in the `[persist-ls]` line. Both now inside the throttle, and the counter is
  read before its locked add. On Windows stderr is unbuffered, so the flush itself cost ~2 ns uncontended
  (measured): neutral, a correctness fix of the logging.
- **The software fused multiply-add of PCs without FMA3** (`ppu_fma_soft`, `runtime/ppu/ppu_fp_det.h`): GitHub #12's
  i3-3240 (Ivy Bridge: AVX, no FMA3) runs it for every `fmadd` of the game; on the 2-core stand-in below it was ~8 %
  of the main thread's time (`PS3_HOST_PROF`). A double-only path for the common case (Boldo & Melquiond's emulated
  FMA: Dekker's exact product, TwoSum, round to odd) gives the same bits as `vfmadd` and is 1.7x faster than the
  128-bit integer path (12.2 against 20.5 ns a call); operands outside |x|, |y| in [2^-450, 2^451), |z| in
  [2^-900, 2^901) keep the integer path. Checked against the instruction: `runtime/ppu/tests/test_fp_det.c` (new
  cases for the window, its edges, cancellation; 50 M random + 4,913 special: 0 differ), a 400 M-case stress (0
  differ), `tests/c/fma_soft_test.c` (`tests/test_weak_cpu_117.py`). CPUs with FMA3 never run it.

**The full set, before and after** (`perf_compare.py compare`: before = integration-117 6f1074b, patches 0001-0083 +
0085; after = the same + 0084; x86-64-v3 builds as on this PC, so the FMA path is not used; the PC quiet, one build after
the other, 2 runs per row): every offline row within the run-to-run spread -- fps 59.8-59.9 before and after on all 32
and on 2 cores, stages 17/19/4/13, default and Lowest (one 2-core stage 4 run at 58.0 with 1.8 processors of other load;
its pair 59.9), the game thread's CPU per frame -1.6..+2.3 %, translation -6.7..+1.2 % except one 2-core stage 13 Lowest
pair (1.34 -> 1.65 ms at 59.9 fps either way); rollback pairs 0 mismatching and the same result hash on both sides at
every network, pictures shown twice 7.8 / 8.0 / 11.2 / 17.0 -> 6.2 / 9.0 / 10.8 / 14.5 at 60 / 120 / 180 / 260 ms (the
patch does not touch pacing: noise); e2e `net_rollback`, `net_relay_smooth`, `ranked_set` PASS -> PASS.

### GitHub #12's PC on this one (the stand-in)

The player: Intel i3-3240 (Ivy Bridge, 2 cores / 4 threads, 3.4 GHz, AVX but no AVX2 and no FMA3: the game is
built for `-march=none` there and every fused multiply-add runs in software), GT 730 4 GB (Fermi, resource binding
tier 1), 1440x900. His Practice screenshots: 24 fps at the defaults with the CPU at 79 % and the card at 46 %, 34 fps
with lighter settings and the CPU at 97 %. His 1.1.6 warm-up log averages ~49 fps, but that average is mostly menus and
loading: the warm-up fights are 4 s each (frames 1099-1338 of a 500-frame cycle) and their own 5-second windows ran at
34-52 fps with an empty shader cache; the `[gpu-pass]` lines there average ~100 draws a frame against ~830 in a fight,
so the card's 2-7 ms in them says little about a fight (1.1.5's fight log: 32-37 ms on that card). So: at the defaults
the old card is the limit (tier-1 binding per draw), with the lighter settings the CPU (97 %, both cores saturated).
The training overlay is not it (16-21 us a frame, docs/TRAINING.md "Cost").

Stand-in: the 1.1.7 tree built with `T5DR_LIFTED_ARCH=none` (his build), 2 cores / 4 threads by affinity (`0xF000`,
the game's 2-core mode on by itself), `tools/slow_core.py --busy 78` on them, `PS3_FP_SOFT_FMA=1 PS3_CRT_FMA3=0` (his
CPU's software FMA and C runtime paths), `RSX_TIER1_PATH=1`, the training overlay on (`T5_TRAINING=frames
T5_TRAINING_ALL=1`), Kazuya vs Jin on stage 25 (his screenshot's stage), Native, `fight_bench.py --polite`. It runs at
41-53 fps with the 4 processors saturated -- the game asks ~19 ms of CPU a frame -- like his 97 %.

Where the CPU goes there (ms of processor time a fight frame, the thread table of `fight_bench.py`): the SPU sound core
5.8-6.4, the game's main thread 3.9-4.3, the translation (`ticker`) 1.7-3.4, the vertex worker 0.3-1.8, the game's
draw thread `NU::Draw::RequestManager` 1.3-1.5, the skinning (`spurs-chain` + `spurs-job`) 2.1-2.3, the renderer thread
0.5-0.7, the pad sampler 0.7-1.1 (most of it the bench's pad *file*, read every millisecond; a real pad costs 1-3 % of a
core). The main thread's own profile (`PS3_HOST_PROF`): 90 % lifted game code, of which the software FMA
(`ppu_fma_soft`) 7.6 % and the VMX multiply-add (`vmx_vmaddfp`, its four lanes through the single-precision software
FMA) 4.4 %.

**Patch 0084 on the stand-in** (A = 0001-0083+0085, B = the same + 0084; both baseline arch, alternated):

| slow_core | runs A / B | fps A / B | main thread CPU a frame (game thread log) | game part median | main thread (thread table) |
|---|---|---|---|---|---|
| 78 %, 1 ms period (not CPU-bound: 60 fps) | 4 / 4 | 59.9 / 59.9 | 3.85 -> **3.68 ms (-4.4 %)** | 7.28 -> 7.13 ms | 3.81 -> 3.57 ms (-6 %) |
| 78 %, 4 ms period (CPU-bound) | 3 / 2 | 43.4-52.8 / 41.3-52.4 | 4.22 -> 4.10 ms (-3 %) | 16.08 -> 15.86 ms | 4.04 -> 3.79 ms |

The fps of the CPU-bound stand-in cannot show 3-4 %: it is bimodal -- the same build runs at 41-45 or at 51-53 fps from
run to run, with the translation's median at 4.5-7 ms or at 1.7 ms. A stack profile of the translation thread in a slow
run shows it waiting for nothing of ours (71 % idle in `cellGcm_fifo_kick_wait_us`, 24 % walking), so most likely the
walk lands in slow_core's taken part of its 4 ms period or does not (the game's frame and the period beat); with a
1 ms period the stand-in is no longer CPU-bound. So the stand-in's
fps compares builds only over many runs; the processor time per frame compares them in every run. On his i3 the main
thread's ~17 ms of processor time a frame (1.1.5 log) would lose ~0.5-0.7 ms; at 34 fps with the CPU saturated that is
worth ~1 fps. Not the "clearly faster" the owner asked for: see "What is left" below.

All 32 processors (v3 build, hardware FMA; Lili vs Asuka stage 20, 2 + 2 runs): 59.92 / 59.95 fps either way, game thread
2.61 / 2.60 ms, translation 1.59 / 1.57 ms -- no change, as expected (the patch's FMA path runs only without FMA3).

**Same game.** Rollback pair (RTT 150 +-5, 3 % loss, Asuka vs Lili on stage 20, one match): host the tree without 0084
built for x86-64-v3 (hardware FMA), joiner the tree with 0084 built for the baseline with the software FMA
(`PS3_FP_SOFT_FMA=1 PS3_CRT_FMA3=0`): sync through frame 4,199, 0 mismatching on both sides, the same result hash
`a796b74ae16a32f9`; the same pair in lockstep (RTT 30, 1 % loss, Kazuya vs Jin on stage 25): 0 mismatching through 3,599,
hash `f72fd0da7d742ca4`. With 0001-0081 + 0084 (before 0082/0085 were merged): the same kind of pair at RTT 120 (+-8, 2 %
loss) 0 mismatching, hash `678e64fd4412b0d4` on both; e2e `net_rollback` with the 0084 build: PASS (300 checks, 11
matches). The patch changes no result: the FMA path is bit-exact, the log fix is logging.

### Tried and dropped (2-core stand-in)

| what | result |
|---|---|
| the sound core one step down (`PS3_SCHED_PRIO_SPU=1`) | 44.4 against 44.1 fps (1 run each), audio as before: nothing |
| `PS3_TWO_CORE_OWN=1` (the game thread's core for it alone) | **30.1** fps against 44 (everything else on one core): as in 1.1.5, slower |
| no spinning (`PS3_TICKER_SPIN_US=0 RSX_VERTEX_SPIN=0`) | 44.8 fps: nothing |
| no vertex worker (`RSX_VERTEX_THREADS=0`: the walker fetches each draw's vertices itself) | **37.2 / 37.8** fps, translation 11.4 ms: slower (as in 1.1.5) |
| the vertex worker on the translation's processor in 2-core mode (a CPU set; drafted as part of 0084) | 51.5, 50.7, 40.0 fps against 52.1, 44.1, 45.1 and 43.7, 52.8, 43.4: the stand-in's two modes above, not the placement -- dropped |
| the vertex worker at the game's priority (`PS3_SCHED_PRIO_VERTEX=2`) | 43.9 fps: nothing |
| the lifted code for x86-64-v2 (SSE4.2, POPCNT: what an i3-3240 has) / v2 + AVX | 46.0 against 46.7 fps, main thread 4.08 against 4.13 ms, sound core 5.89 against 5.84: nothing -- the baseline build stays for CPUs without AVX2 |

### 16 logical processors (a Ryzen 7 3700X player: 52-56 fps, 60 with Internal resolution 0.75x)

Below 24 logical processors the renderer runs one vertex worker (32 here: three). On 16 processors of this PC (`0xFFFF`,
8 cores / 16 threads), Lili vs Asuka stage 20, Native and 1440p, one and two vertex workers (`RSX_VERTEX_THREADS=2`),
two runs each, also with slow_core 40 on them (a slower core): **59.9-59.95 fps in all 16 runs**, translation 1.59-1.76
ms, GPU 2.9-3.2 ms (RTX 3090). A second worker only doubled the workers' processor time (1.5 -> 3.0 ms a frame) with
the same translation. So neither the single worker nor the translation is the limit on 16 processors; that 0.75x
fixed it points at the graphics side (his Internal resolution before, his display's refresh rate or scaling, the
driver). Not changed; his game log's `[slow-frames]` verdict and `[gpu-pass]` lines would say which.

### What is left for #12

- His defaults are bound by the old card: per draw on resource binding tier 1 (1.1.5 log: 32-37 ms GPU a fight
  frame). Shadows and Effects Off cut the draws by ~40 % (the "lighter settings" 24 -> 34 fps). Nothing here can
  measure a Fermi card; see "Online pictures and old graphics cards" above.
- With lighter settings his CPU is saturated: the biggest single consumer is the SPU sound core (~6 ms of the ~19 ms a
  frame on the stand-in, ~30 % of the game's processor time; a fixed amount per second of audio). It is exact lifted
  DSP code (FFT butterflies) already on patch 0064's fast float path; making it cheaper is lifter/runtime work for a
  feature release, not a minor update. Next on the main thread: `vmx_vmaddfp`'s four scalar lanes (4.4 %), which a
  vectorised single-precision software FMA would cut -- not done (needs the same bit-exact proof as 0084's double path).

## 1.2.0 VRR pacing candidate

Patch 0103 adds an opt-in presentation pacing experiment; its default is off. See
[VRR_PACING_1.2.0.md](VRR_PACING_1.2.0.md) for the comparison and release gates, and
[VRR_STALL_PROFILE_1.2.0.md](VRR_STALL_PROFILE_1.2.0.md) for the source-only profile of the supplied
rare game-thread stalls. The target remains 60000/1001 Hz. Neither flat displayed intervals, unchanged input
latency, compilation nor pair determinism has been demonstrated by this source-only work.

## 1.2.1: old PCs -- SPU registers in host registers, VMX float math four lanes at a time (patches 0113, 0114, branch `perf-121`)

Owner: "weak PC means OLD PC -- it's static recomp." Target: 2010-2012 PCs (2 cores / 4 threads like an i3-2100 /
i3-3240, 4 cores without SMT like an i5-2500), the oldest Direct3D 12 cards (feature level 11_0), 4 GB RAM. What
those PCs need is in [WEAK_PC.md "Old PCs"](WEAK_PC.md#old-pcs-121); this section is the CPU work.

### Where an old PC's processor time goes (1.2.0)

1.2.0 built for the x86-64 baseline (no AVX2/FMA3: every 2010-2012 CPU), 2 cores / 4 threads of the 7950X by affinity
(`0xF000`), Lili vs Asuka on stage 30 (the pool), `fight_bench.py --polite`, CPU per fight frame per thread (thread table)
and the main thread's own profile (`tools/thread_profile.py`, linker map):

| thread | CPU ms per frame | where |
|---|---|---|
| SPU sound core (`spu`) | 4.4-4.7 (26-28 %) | 8 lifted blocks ~78 %: FFT butterflies (`B1E8` 25 %, `A868` 15 %, `AF58` 10.5 %, `85D8` 9.4 % ...); DMA 6 %; the trampolines between blocks ~2 % |
| game thread (`main`) | 4.0-4.5 | flat lifted code; the matrix functions `0x36A8F4` / `0x36AFB8` / `0x36A9E0` ~20 % -- mostly their inlined `vmaddfp` (16 a function), each lane a software fused multiply-add on a CPU without FMA3: 4,667 instructions for a 65-line guest function (2,284 with FMA) |
| translation (`ticker`) | 2.0-2.2 | `sink_end_impl` 14 %, FIFO walk 14 %, guest texture hashing 11 %, span dispatch 10 % (and 8 % `QueryPerformanceCounter`: the bench's own per-draw frame-log timers, `PS3_FRAMELOG`) |
| skinning (`spurs-chain` + `spurs-job`, and the game thread's help) | 2.5-2.9 | lifted SPU jobs |
| vertex worker, draw thread, pad sampler, renderer | 1.8 / 1.4 / 0.9 / 0.7 | |

### Patch 0113: SPU registers in C locals (`tools/spu_regpromo.py`, `spu_lifter.py --regpromo`)

The SPU lifter wrote every register access as `ctx->gpr[N]`. A local-store store (`spu_ls_write128`) goes through
a byte pointer, which the compiler must assume can alias the register file, so the lifted SPU code kept every value
in memory. Like the PPU lifter's patch 0066, the SPU lifter now keeps the registers a function uses in C locals:
loaded at entry, written back before every exit (`{ ctx->pc = ...; g_spu_trampoline_fn = ...; return; }`, also behind
an `if`; `SPU_RET`), before every barrier (calls of lifted functions, channels, DMA, stops, halts, indirect branches,
any line it does not recognise -- those run unchanged on `ctx->gpr`, and every local is loaded again after them) and at
the body's end. A function with more barriers than one per eight plain lines stays as it was. Sound core: 710 of
1,026 functions promoted; skinning jobs 44 + 46 of 92 each.

Second, under `SPU_NEAR_FLOAT` (the sound core) each float operation first flushes denormal operands to +0. A register
that holds the result of `fa/fs/fm/fma/fms/fnms` is never denormal and never -0 (their results are flushed; the exact
path for exponent-255 values makes neither -- `tests/c/spu_clean_float_test.c`: 120 M random and special operations,
0 such lanes), so the lifter marks such operands known-clean (`spu_fa_k(a, b, 1, 0)`) and the flush is left out:
known-clean = written by one of those operations earlier in the same straight line of code, forgotten at labels,
barriers and other writes. Without `SPU_NEAR_FLOAT` the `_k` forms are the plain operations.

The same operations in the same order on the same values: only where a value sits between them changes.
`--regpromo off` gives the 1.2.0 lift byte for byte. `build_game.py` records the SPU lifter in the SPU step's stamp,
so a BUILD GAME after the update lifts the sound core and the jobs again (~1 min).

**Proof.** `tools/spu_regpromo_diff.py` runs every function of an image as lifted with `--regpromo off` and with it
side by side on random inputs (registers mixing floats of every class, small integers and local-store addresses; a
random 256 KB local store) and compares the whole register file, pc, the pending trampoline, status, host depth, the
local store and a trace: every other lifted function and every runtime routine (`spu_drain_call`, `spu_stop`,
channels, halts ...) is a stub that hashes the whole register file at the call and then changes registers by that
hash, so a stale write-back or a missing reload shows up. Sound core, all 710 promoted functions, near float: 212,471
cases compared, **0 differ**; exact float the same. Skinning jobs: 0 differ with near or exact float; with
`SPU_FAST_FLOAT` (their real build: host IEEE) only NaN payloads differ -- which input NaN an x86 add returns
depends on the operand order the compiler picks, in the old lift as much as in the new (a NaN never reaches the
vertices drawn). Mutations -- a dropped write-back, a dropped reload, a wrong known-clean mark -- are caught.
`tests/test_spu_regpromo.py` runs the tool on lifted-style functions in CI.

**Cost.** The hottest block (`B1E8`, an FFT butterfly loop) in a microbenchmark: 36 -> 29 ns per iteration with the
locals, 24.4 with the known-clean operands (same output hash). In the game less: 33 promoted registers do not fit 16
XMM registers (the compiler spills to the stack where the old code kept them in `ctx`), and the functions are entered
for a few iterations at a time. Paired runs (below): sound core -7 %, skinning -10 %.

### Patch 0114: vaddfp, vsubfp, vmaddfp, vnmsubfp four lanes at a time (`runtime/ppu/ppu_vmx.h`)

The VMX float helpers were per-lane loops: big-endian load, VSCR[NJ] flush, the operation, NaN rules, flush, store,
four times -- on a CPU without FMA3 each `vmaddfp` lane a software fused multiply-add (`ppu_fmaf_soft`: double
product, TwoSum, round to odd). Now x86-64 does each as one vector sequence with the same IEEE operations per lane:
`addps/subps` for `addss/subss`; `vfmadd213ps` for `vfmadd213ss` with FMA; without FMA `ppu_fmaf_soft`'s steps in two
f64x2 halves (SSE2); the flushes and NaN rules as bit masks. The scalar loops stay as `*_scalar` (the definition);
`PPU_VMX_SCALAR` keeps them, non-x86 hosts use them. Patch 0104's experimental `PPU_VMX_SOFT2` stays inside the scalar
form.

**Proof.** `tests/c/vmx_vec_test.c` (`tests/test_vmx_vec.py`) compares the vector forms with the scalar loops bit for
bit, built for the baseline and for x86-64-v3: every pair/triple of 32 special values (zeros, denormals, min/max
normal, Inf, quiet/signalling NaNs, ulp neighbours) in all lanes, 4 M random cases per op and VSCR[NJ] setting
(ordinary, tiny, huge, cancelling, and products just off a halfway point of the addend -- where rounding twice
differs from rounding to odd), aliased destinations: 32 M cases, **0 differ** in both builds. With the round to odd
removed the test fails. Game state is unchanged by construction: CODE_VERSION stays, old and new builds play each
other (pairs below).

**Cost.** `vmaddfp` alone: 9.9 -> 8.5 ns (baseline), 2.9 -> 2.2 ns (v3). `func_0036A8F4` in the baseline build:
4,667 -> 2,819 instructions. Re-simulation benchmark (`T5_RB_MODE=test`: the same fight frames re-run from a restored
state in every build, the game thread's cycles per re-simulated frame; stage 30, 3 reps, builds side by side on the
least loaded processors): **0.955** of 1.2.0 (per rep 0.990 / 0.948 / 0.927); patch 0113 alone 1.006 (it does not
touch the game thread).

### Measured

The PC was busy with other agents' games and builds the whole time (11-31 of its 32 logical processors), so the
frame rate of a CPU-bound stand-in moved by +-30 % from run to run; the per-thread processor time and the
re-simulation cycles carry the comparison.

**Processor time per fight frame**, baseline builds, 2 cores / 4 threads (`0xF000`), stage 30, interleaved runs at 60
fps (the CPU per frame of each thread, `fight_bench.py`):

| thread | 1.2.0 | + 0113 |
|---|---|---|
| SPU sound core | 4.41 / 4.58 ms | 4.06 / 4.30 (**-7 %**) |
| skinning (`spurs-job` + `spurs-chain`) | 2.90 / 2.79 | 2.51 / 2.55 (**-10 %**) |
| game thread, cycles per frame (median, `PS3_GAME_THREAD_LOG`) | 4.14 / 4.53 | 4.31 / 4.26 |

0113 against 0113 + 0114 in the next two rounds (loads 13-19 processors): game thread 4.93 / 4.61 -> 4.28 / 4.43 ms --
too loaded to read a few percent from; the re-simulation benchmark below is the number for 0114.

**The game thread on identical work** (re-simulation benchmark): baseline 1.2.1 / 1.2.0 = **0.955**, x86-64-v3 0.953
(per rep 0.966 / 0.934 / 0.960; 129 paired rollbacks, median 0.955).

**Same game.** `tools/rollback_net_test.py`, one whole match each, a 1.2.1 baseline game with the software paths of a
CPU without FMA3 (`PS3_FP_SOFT_FMA=1 PS3_CRT_FMA3=0`) against the others:

| pair | network | frames compared | mismatching | result hash (both PCs) |
|---|---|---|---|---|
| rollback: 1.2.0 v3 host / 1.2.1 baseline joiner, Asuka vs Lili, stage 20 | RTT 150 +-5, 3 % loss | 4,199 (581 / 559 rollbacks) | **0** | d9bf6acdd78b964c |
| lockstep: 1.2.1 v3 host / 1.2.0 baseline joiner, stage 25 | RTT 30 +-2, 1 % | 6,599 | **0** | b85823a1491f975b |
| rollback: 1.2.1 v3 / 1.2.1 baseline, Law vs Yoshimitsu, stage 30 | RTT 120 +-8, 2 % | 3,599 (468 / 451) | **0** | 1fbff83296ca69de |

All six replays the pairs recorded play back identical with the 1.2.1 v3 build (`tools/replay_play.py`: every recorded
hash and result), and the two recorded by 1.2.0 games also with the 1.2.1 baseline build on the software paths.

**Old-PC stand-ins** (a local script around `fight_bench.py`): baseline builds with the software paths of a
CPU without FMA3 (`PS3_FP_SOFT_FMA=1 PS3_CRT_FMA3=0`), the tier-1 path forced (`RSX_TIER1_PATH=1`),
`tools/slow_core.py` taking 60 % of the game's processors, two heavy slots, interleaved; runs with at most 12 other
processors busy (the others in the notes: 1.2.0 47.2 / 47.5 fps and 1.2.1 41.1 fps under 12.6-31 busy -- the load, not
the build):

| stand-in | build / settings | fps | game CPU per frame (all threads) | sound core / game thread / translation |
|---|---|---|---|---|
| 2 cores / 4 threads, Kazuya vs Jin, stage 25 | 1.2.0, defaults | 59.40 | 19.4 ms | 5.32 / 4.35 / 1.77 ms |
| | 1.2.1, defaults | 59.45, 58.94 | **18.0, 18.6** | 4.62, 5.06 / 3.98, 4.13 / 1.99, 1.93 |
| | 1.2.1, Old PC settings | 59.95, 59.48 | **16.0, 16.4** | 4.27, 4.33 / 3.79, 3.85 / 1.64, 1.45 |
| 4 cores / 4 threads, Lili vs Asuka, stage 30 | 1.2.0, defaults | 52.3 (one 0.7 s stall) | 15.4 | 4.36 / 3.56 / 1.58 |
| | 1.2.1, defaults | 59.7 | 15.0 | 3.81 / 3.60 / 1.68 |

At 60 % taken these stand-ins mostly hold 60 fps either way: the change shows as headroom -- 4-7 % less processor
time a frame at the defaults, 15-18 % less with the Old PC settings (fewer draws to translate and to skin for the
effects). A real 2-core PC two to three times slower per core than this one is CPU-bound, and there that is
roughly the frame rate it gains.

**Memory**: the game in a fight 0.80-0.84 GB working set, 1.1 GB committed (2 cores / 4 threads, Native).

### Not done

- **The old graphics card itself** (GitHub #12's Fermi GT 730, resource binding tier 1: 32-37 ms of GPU a fight
  frame). Every GPU here is tier 3, so nothing here can measure it; see WEAK_PC.md "Old PCs" for what is known and
  what a tier-1 player's log would settle.
- **No SSE4.1** (Core 2 before Penryn, Phenom II, Athlon II, Llano, Bobcat): the scalar fallbacks of the SPU helpers
  exist and give the same bits, but the sound core on them needs ~2-3x its time (the reason 1.0 compiled the runtime
  with `-msse4.1`: 9-12 ms per 5.33 ms audio tick before it) -- such a PC could not keep the sound going; a second
  runtime build for them was not made. The game says so at its start (exit code 14) and Check my problem before a build.
- **PGO** was subsequently retrained for 0113/0114 in `3524a712` (seven fights, 2026-11-04). It is already in
  `integration-121`; see 1.2.2 for a repeat training comparison. The earlier claim that all promoted SPU entries
  lost their profiles was too broad: most frontend structural hashes survive register promotion.
- An AVX (no AVX2) build level was subsequently measured and added in 1.2.2 below. The earlier 1.1.7
  scalar-code result does not describe 0114's vector code.


## 1.2.2: old-PC follow-up (`perf-122`, baseline `f81432c4`)

Target: Sandy/Ivy Bridge, 2 cores / 4 threads or 4 cores without SMT, AVX without AVX2/FMA3, resource binding tier 1,
4 GB RAM. These are stand-ins on the development PC; they do not measure a real Sandy Bridge CPU or Fermi GPU.
Every run, including failed/interrupted attempts and rejected candidates, is in [PERF122_RUNS.md](PERF122_RUNS.md).

### Already in the baseline

The guest-store follow-up to 0066 was already implemented by **0069**: the DLL-local constant bitmap pointer and
two atomic block-byte reads, with the store and compiler fence between them. No duplicate store patch is needed.
The new optimized-IR regression checks all four store widths, both reads, their order and the shared byte address.
The shipped profile is already the seven-fight 1.2.1 retrain from `3524a712`; its normalized bytes match the
integration build's profile. A fresh training run changes counts, not missing promoted-SPU coverage.

### Tried and dropped

- **Per-waiter address waits**, no application spinning: 32 paired syscall micro runs. On slowed 2c/4t, the median
  paired address/CV ratio was 0.9455; on slowed 4c/4t it was 1.0480. In a pool fight the main thread waited about
  **1.1 ms/frame** on the draw condition, but signal-to-ready dispatch was only **0.023 ms/frame**. Most of the
  wait is drawing work. The unchanged CV run also improved as other machine load fell; the new wake path's direct
  saving was only a few microseconds. No default synchronization change is retained.
- **Tier-1 per-slot descriptor versions**: the existing `RSX_TIER1_PATH=1` hook already forces the required path
  on this GPU. The candidate preserved only **0.0 extra tables/frame on stage 30, 0.1 on stage 20**, against
  roughly 160-200 tables copied. It has no useful opportunity in these fights and was removed. An independent
  descriptor-content oracle passed 900,000 operations; all three broken invalidation mutants failed.

The warm forced-tier-1 translation profile (stage 20, 4c/4t, 2,911 busy samples) was 18.3% `sink_end_impl`,
12.9% FIFO walking, 9.2% texture hashing, 8.7% `blk_span`, 6.8% block dispatch, 2.6% NVIDIA driver and 0.8%
descriptor-table memoization. Another 7.1% was the benchmark's per-draw QPC instrumentation. No shader-compiler
samples remained in that warm profile. This cannot establish Fermi driver/GPU cost. The player's old 27 ms
translation figure included about 20 ms of GPU waiting; it was not 27 ms of CPU descriptor work.

### AVX1 retained (0116)

The software VMX FMA keeps the same per-lane double product, TwoSum error and round-to-odd correction. AVX1 does
the FP arithmetic in four double lanes, then the unchanged SSE2 integer correction in two halves; baseline and
FMA3 paths stay unchanged. `avx` is a build-level label mapped to `-mavx`, with FP contraction disabled. Both DLL
and CMake auto selection use the same compiler feature probe. The runtime checks the enabled predecessor
features, AVX/OSXSAVE and XMM/YMM OS state before the DLL's deferred constructors. Unsupported systems use the
baseline when building; a copied incompatible DLL exits with code 14. The real DLL has no entry point or TLS
callbacks, and the simulated-no-AVX loader check passed.

Six paired helper repetitions: existing baseline **8.31-8.71 ns**, AVX flags alone **6.25-6.35 ns**, four-double
AVX1 **5.58-5.70 ns**; median paired reduction **32.5%**. Baseline, AVX1 and v3 each passed **32,262,144** scalar
comparison cases, zero differing results. Full-game retention gate: at least 3% less main-thread work; the
60-fps cap makes CPU time/headroom the useful measure. Two simultaneous games, then their processor masks
exchanged, baseline DLL against AVX1 DLL with the **same retained host and old profile**, `slow_core --busy 60`
(4 ms period), software FMA forced, tier 1 forced, default graphics, Lili vs Asuka. Each displayed value is the
geometric mean of the two crossed placements; all CSV windows have complete coverage.

| stand-in / stage | main CPU ms/frame before / after | total CPU ms/frame before / after | fps before / after | main work saved |
|---|---:|---:|---:|---:|
| 2c4t, 30 | 5.36 / **5.09** | 23.44 / 22.75 | 55.25 / 56.56 | **5.2%** |
| 2c4t, 20 | 5.28 / **5.00** | 22.26 / 21.46 | 59.02 / 59.07 | **5.3%** |
| 4c4t, 30 | 4.25 / **4.05** | 18.66 / 18.77 | 58.98 / 58.64 | **4.8%** |
| 4c4t, 20 | 4.49 / **4.19** | 18.76 / 18.69 | 57.60 / 59.64 | **6.6%** |

Across eight pairs: **5.46% less main-thread work**, **1.57% less total processor time/frame**, **1.34% more fps**.
All four crossed configuration means clear the 3% main-thread gate; six of eight individual main-thread ratios
win. Individual ratios span 0.804-1.098, showing why one placement is insufficient. These are headroom numbers;
the total-CPU/FPS gain is smaller than the main-thread saving. A paired stage-20 runtime sample used 0.987 /
0.988 GB working set and 1.291 / 1.291 GB private memory, baseline / AVX1. No material RAM increase.

The actual three hot matrix functions have no reachable dirty-YMM outgoing call/return boundary. The compiler
cleanup regression catches `-mno-vzeroupper` as a negative control, addressing an AVX-to-legacy-SSE penalty that
this modern development CPU cannot reproduce.

An auxiliary draw-skipping resimulation diagnostic produced 0 gameplay-hash mismatches over 240 boundaries
per build, but full-state mismatches occurred in **both** baseline (32) and AVX1 (33). Its steady CPU ratio was
0.995 median / 0.982 geometric mean; the drawing work being optimized was cut out. It is excluded from both
the performance gate and the state proof; three unlaunched follow-ups were cancelled. The accepted state
proof is the complete cross-build matches and their replays below.


### Benchmark correction

`fight_bench.py` previously killed the asynchronous CSV writer with approximately two seconds still buffered.
Its thread CPU totals then used an incomplete frame denominator. It now records the measurement cutoff, waits
up to ten seconds for a complete CSV row beyond it, and excludes all drain frames from analysis. Results record
CSV coverage and both CPU snapshot QPCs. Only its owned game process is terminated. Four fake-clock/file tests
cover partial rows, tail seeks, timeout/process exit and cutoff exclusion. The first three exploratory runs'
thread-table CPU/frame values are invalid and are marked as such in the ledger; subsequent runs confirm full
coverage. Main-thread CPU medians from the separate game-thread log are unaffected by that denominator bug.

### Cross-build state proof

Stock 1.2.1 baseline DLL/host against the AVX1 DLL and retained host, software FMA paths, local UDP only, whole
matches, Lili vs Asuka: rollback stage 20 at RTT 150 +-5 ms and 3% loss, **0 mismatching through frame 3,599**,
result hash **087916b94ba9c6d3** on both; lockstep stage 30 at RTT 30 +-2 ms and 1% loss, **0 mismatching through
frame 3,599**, hash **f2fdbfcb1219ebbb** on both. All four recordings (both peers of both modes) replay identically on AVX1: every recorded hash and match result.

### Repeat PGO training: no replacement retained

Seven fights were trained for 75 seconds each with `tools/pgo_train.py`; all 449 sound, 121 skinning and 38
other SPU records still match the current profile's structural hashes. The new counters were compiled into
a baseline DLL and compared in eight simultaneous, mask-swapped pairs on the same four conditions as AVX1.

| after/before, crossed placements | main CPU | total CPU | sound CPU | fps |
|---|---:|---:|---:|---:|
| 2c4t, stage 30 | 0.9866 | 0.9778 | 1.0111 | 1.0006 |
| 2c4t, stage 20 | 1.0009 | 0.9928 | 0.9864 | 0.9812 |
| 4c4t, stage 30 | 0.9980 | 0.9895 | 0.9869 | 0.9976 |
| 4c4t, stage 20 | 1.0095 | 0.9997 | 1.0176 | 0.9967 |

Overall point changes: main **-0.13%**, total CPU **-1.01%**, sound **+0.04%**, fps **-0.60%**. Each metric
won only four of eight individual placements; all descriptive intervals across the four crossed conditions
include no change. No convincing improvement over the already-trained 1.2.1 profile: its bytes remain
unchanged. Fresh profiles and all training/measurement paths remain in the local evidence ledger.

### 1.2.2: displayed-frame pacing and the i3-3240 target

The acceptance target is **each displayed frame**, not an average of 60 FPS:
at 59.94/60 Hz, 15.7-17.7 ms per frame, offline p99 <=17.5 ms and zero
frames >20 ms/minute on 4c/4t; rollback through RTT 150 ms, 3% loss, p99
<=20 ms and at most one frame >20 ms/minute. Report p50/p95/p99/p99.9,
>20/>25/>33 ms counts and rates, repeated refreshes and the band share.

**The earlier 1.2.2 CPU/FPS table does not prove these targets.** Its
background windows were minimized. A retained AVX pool capture contains
1,006 occluded rows in its 18-second window and no valid display evidence
(`build/perf122/pacing/historical-occluded-analysis.json`). Some occluded
captures even expose advancing DXGI counters; counters must also be linked
to a successful non-occluded Present. Neither guest vblanks, successful
Present calls alone nor rollback live-boundary times prove scanout pacing.

`tools/frame_pacing.py` reconstructs display QPC from
`SyncQPCTime + (PresentRefreshCount - SyncRefreshCount) * physical_period`.
`SyncQPCTime` alone is a refresh reference, not this frame's display time.
It de-duplicates statistics, handles counter wrap, excludes window-crossing
intervals, and marks missing present IDs, trace loss and absent coverage
incomplete. A present-ID gap cannot distinguish an unseen observation from
a dropped present, so skipped frames remain unknown in that case. Counts
per minute use the observed interval duration. The supplied display rate,
if any, must describe the real monitor. `RSX_TEST_DISPLAY_HZ=144` exercises
wait policy; it does not create a physical 144 Hz display. A real 144 Hz
display naturally holds 60 FPS frames for two or three refreshes; those
holds are distinct from accidental doubled refreshes at 60 Hz.

**Hitch fixes and audit:** patch 0119 removes foreground text-log filesystem
I/O from the game, renderer and ticker. The old latency probe took a shared
lock across formatting and `fflush` every ~50 ms. A bounded asynchronous
writer now copies events under a short lock and reports queue overflow;
`PS3_LATENCY_SYNC=1` restores synchronous I/O for A/B diagnostics. Optional
guest-memory binary dumps remain intrusive and must be omitted for timing.
The blocked-disk concurrency test verifies producer completion, ordered
surviving records and exact delivered-plus-dropped accounting. Background
mode `PS3_WINDOW_BACKGROUND=2` shows without activation and leaves the
window at the bottom, instead of minimizing it; actual display statistics
still have to pass the visibility/coverage checks.

The six-fight background shader warm-up now starts with pool stage 30 and
stage 20 and varies fighters/effects; its versioned coverage invalidates
old completed plans. This addresses the previous plan's six consecutive
stages 17-22, which never visited the pool. The full foreground warm-up
still covers all selectable fighters/stages. This is broader coverage,
not proof that every possible first-seen pipeline has been precompiled.

Historical attribution, not a new stand-in result: the retained AVX pool
trace's worst selected interval coincides with `[hitch] pso` creation through
the pipeline library, with no HLSL compilation. Its frame-log PSO/create
fields account for almost the entire translation stall. This is concrete
first-seen pipeline/driver evidence for that event, rather than a growing
summary claim. Raw fields/key are retained in
`build/perf122/pacing/historical-hitch-attribution.json` and the original
`build/perf122/pairs/avx_pair_2c4t_s30_r1/after/game.log`; the minimized,
uncalibrated capture cannot establish the new display targets or prove
that the expanded warm-up covers that exact key.

No lifetime-growing summary traversal was found: render/xlat summaries use
fixed counters, rollback quantiles scan fixed 400-bin histograms, and the
periodic frame-time sample arrays have bounded windows. This does not
exclude blocking stderr writes. Pipeline-library serialization is still
foreground work after 300 frames without a new PSO; asynchronous disk writes
do not remove that serialization. Texture/PSO first-sight counters and
rollback depth must be correlated with real captures before blaming a tail
on either. This native runtime has no managed GC; general allocator and
driver stalls have not been ruled out by a GC claim.

The calibrated stand-in, before/after measurements and every unsuccessful
reservation are recorded in [FRAME_PACING122_RUNS.md](FRAME_PACING122_RUNS.md).
The i3 CPU/GPU budget and limitations are in [WEAK_PC.md](WEAK_PC.md#i3-3240-stand-in).

Current acceptance status (no substitute CPU/Present-call numbers):

| Required machine / conditions | Before display metrics | After display metrics | State proof for this continuation |
|---|---|---|---|
| Full PC, stages 20/30, offline and local rollback RTT 50/150 + 3% loss, 60 Hz / 144-Hz wait hook | Not measured: shared slots unavailable | Not measured | Not run |
| 4c/4t, same stages/network/display cases | Not measured | Not measured | Not run |
| Calibrated baseline / AVX1 i3 stand-in, Old PC + forced tier 1 + Fermi compute proxy, same cases | No accepted calibration or capture | No accepted calibration or capture | Not run |

Thus p50/p95/p99/p99.9, >20/>25/>33-ms rates, repeated/skipped refreshes
and the 15.7-17.7-ms share are **unavailable for the requested new matrix**.
Neither the constant-frame target nor the 60-FPS i3 goal has been established.
The new host build passes, and baseline/AVX1 stand-in binaries are assembled.
The retained earlier-round state proofs concern its binaries; they do not
replace new pair runs after patch 0119.

## Long sessions (1.2.3, branch `t5-longsession-123`)

Report: after ~30 minutes online inputs feel laggier and black flashes appear late in a session (owner: RTX 3090,
2560x1440 at 500 Hz, internal 2x, persistent game; Massot: RX 9070 XT, 240 Hz). Measured on this PC (RTX 3090, the
display at 59/60 Hz during the runs, 3-6 other games of other agents running) with two persistent games on 127.0.0.1,
the host as the owner plays (1440p internal, vsync, stage blur off, a visible topmost window, a fake DualSense over
Bluetooth jabbing every 0.8-1.6 s), the joiner mashing, 3 rounds a match, 27 fighters, 19 stages:

| run | length | texture cache | press -> screen p50 per 5 min | frame p99 | dark frames on screen |
|---|---|---|---|---|---|
| a new session per match, display lock on | 36 min, 13 matches | full after ~25 min, 2,048 evictions | 67-72 ms, no trend | 19-34 ms (load) | 0 of 130,000 |
| the same, display lock off (`RSX_TEST_DISPLAY_HZ=500`) | 50 min, 21 matches | full, 1,991 | 70-77 ms; 88.6 in the last 5 min | 19-37 ms | 0 of 165,000 |
| one session, 19 rematches (the owner's room) | 50 min, 20 matches | full, 5,352 | 64-71 ms, no trend | 19-23 ms | 0 of 177,000 |

The one step up (88.6 ms) was one more input delay frame in the last two matches: the Balanced online feel saw this
PC's rollback capacity at 0 after one measurement window whose re-simulated frame read 18 ms (one rollback met a stall)
-- fixed: trimmed means and a capped step (NETPLAY.md "Online feel and rollback capacity"). Nothing else grew:
translation (F->X), the present queue (X->P), present -> display (DXGI statistics), the game's own memory (+170 MB
private, +95 MB video over 37 min: the texture cache filling) and handles stayed flat. Screen = `tools/screen_watch.c`
(DXGI desktop duplication of the game window: mean brightness of every composed desktop frame; a flash = a frame below
half of both neighbours); numbers by `tools/long_session_stats.py`.

Not covered here: a real 240/500 Hz display (this PC's screen was at 60 Hz; changing it is a system setting), borderless
fullscreen (independent flip), a real DualSense, a real network. The owner's logs of 2026-11-08 show no growth either:
frame times p99 per match 20-29 ms with no trend over 10 matches, fps 59.6-60, the rollback cost per match moving with
the stage (stage 24 heaviest), the texture cache full from match 3 on.

Offline input (Blauechips: "older releases read inputs better", DualSense, every mode): `tools/tap_latch_test.py --hid
dualsense,bt-ext|usb`, 80 taps of 0.1-5 ms a run, interleaved over own builds of 1.1.9, 1.2.0, 1.2.1 and 1.2.2: delivered
1.1.9 324 of 329, 1.2.0 246/251, 1.2.1 254/262, 1.2.2 263/264 (losses only in runs at 6-50 fps under load, all
versions); `tools/latency_test.py` offline, press -> display p50 1.1.9 38.1-39.5 ms, 1.2.2 35.7-36.2 ms. The pad layer and
the offline latency did not get worse in 1.2.x.

## 1.2.3: frames held before the GPU starts them, frames in flight, transform constants (patch 0123, branch `t5-perf-123`)

Owner's goals: performance for every PC, frame timing, less input delay. Measured on this PC (Ryzen 9 7950X, RTX 3090,
display at 59/60 Hz; 1-14 processors busy with other agents' work during the runs, so every comparison below is either
interleaved inside one game or a pair of runs back to back). Local evidence: `build/perf123/runs`.

### An old GT 730 that waits without working (report YESB6Y)

i7-9700 + GT 730 (Fermi, resource binding tier 1, driver 391.35 of March 2018 -- the last for Fermi), 75 Hz screen,
1.2.2 at the defaults (Native, vsync on, borderless, effects and shadows off). Its game log:

| window | fps | median per frame | GPU busy | old verdict |
|---|---|---|---|---|
| title menus (~150 draws) | **37.5-37.9** (= 75 / 2) | game 1.4 ms, translation 24-25, **GPU wait 23-24** | 4.1 ms a frame, 16-17 % | CPU-bound |
| practice fight (730 draws) | **25.0-27.6** (= 75 / 3) | -- | 9.0 ms a frame | -- |
| movies, light menus | 55-60 | GPU wait 0.0 | 3.8-4.8 ms | -- |

The `[gpu-pass]` timestamps add up to 4 ms a frame, the walker waits 23 ms for the fence of the frame before (two in
flight), and the rate is the display's refresh divided by a whole number: each frame's command list sat in the queue
for whole refreshes before the card started it. That is no CPU limit and no resolution limit. Whether the hold is the
display path (the flip of a vsync'd present) or the old driver's tier-1 handling cannot be measured here: every GPU on
this PC is tier 3, and with `RSX_TEST_SLOW_GPU` (11.7 and 19.5 ms of real GPU work a frame) vsync'd presents with the
display lock off ran at 59.94 and 50.5 fps -- the GPU's own rate, never 60 / n.

What changed:

- **The hold is measured.** Every list's start and end timestamps are mapped to QPC with
  `ID3D12CommandQueue::GetClockCalibration` (refreshed every 100 ms): hold = start - max(submit, the previous list's
  end), the time the queue had the list and the GPU had finished everything before it. `[slow-frames]` gets "GPU
  queue: X ms a frame held before the GPU started it (median Y ms a list), N of M lists held 1 ms or more, K of them
  until just after a display refresh" whenever its GPU wait is 2 ms or more. One harvester at a time now (the ticker's
  `rsx_live_draw_gpu_ms` raced the walker's).
- **A verdict for it**: GPU wait >= 4 ms a frame, GPU busy under 50 %, the wait longer than the game part and the
  translation, not integrated graphics -> " | GPU held: the frame waits X ms for the graphics card, which works Y ms
  of it (busy N % of the time), an old graphics card (resource binding tier 1); it starts a frame Z ms after it gets
  it (37.5 fps = the 75 Hz display's refresh rate / 2) -- the graphics driver or the display holds the frames back,
  not the processor; a lower Internal resolution does not help". The launcher's note after a game
  (`core.SLOW_GPU_HELD`, 6 catalogs) says to try VSync Off; the problem report's speed lines name it.
- **Vsync fallback**: in such a window, on a display faster than 61 Hz that is not display-locked, the present goes
  without vsync from then on -- sync interval 0 on the flip model *without* ALLOW_TEARING, what the 59/60 Hz display
  lock and displays under 59 Hz always used: no tearing, the newest frame at the next refresh, a Present that never
  waits for a refresh. Logged once (`[pacing] display 75 Hz: frames were held ...`); `RSX_HOLD_VSYNC=0` keeps vsync.
  **Unproven on a Fermi card**: the player's next log shows the "GPU queue" part after the switch.
- Test hook `RSX_TEST_GPU_HOLD_MS=<ms>`: every list waits in the queue (a GPU-side `Wait` on a fence a helper thread
  signals <ms> after the submit). 45 ms with `RSX_TEST_DISPLAY_HZ=75` on the RTX 3090: 40 fps, "GPU queue: 22-23 ms a
  frame held ... (median 25-28 ms a list)", the GPU-held verdict and the fallback once. Without the hook the RTX 3090
  holds lists 0.3-0.8 ms (median, GPU-bound by `RSX_TEST_SLOW_GPU`).

### Frames in flight: two stay

Does patch 0075's second frame in flight on a dedicated card add a frame of input delay? Separate runs were too noisy
to say (press -> display modelled from the DWM vblank grid: one in flight 29.3-41.6 ms, two 30.3-42.9 ms, 4 + 4 runs at
4.5-14 other processors busy), so `RSX_FIF_AB=<n>` alternates one and two in flight every n frames inside one game
(one = the walker waits for the list just submitted, as `RSX_FRAMES_IN_FLIGHT=1` does) and `[fif-ab]` compares, per
mode, how long after its present each frame's list ended on the GPU and how many frames that made a refresh late.
Lili vs Asuka, stage 20, n = 60, 2,400 frames per mode:

| GPU work a frame | present -> GPU end, median, one / two in flight | a refresh late, one / two |
|---|---|---|
| 0.3 ms (the RTX 3090 itself) | 0.34 / 0.37 ms; 0.62 / 0.67 ms | 158 / 194; 150 / 114 |
| ~4.5 ms (`RSX_TEST_SLOW_GPU=2000000`) | 8.77 / 8.90; 6.12 / 6.12 | 1,659 / 1,630; 1,924 / 1,968 |
| ~12 ms (`=5000000`) | 11.17 / 11.17 | 2,117 / 2,147 |

No difference: a frame's own list starts at once in both modes, because the one before it is done by then; two in
flight only let the walker start the next frame early. fps, all 32 processors: 59.95 / 59.95 (one) against 59.90 /
59.95 (two); with 15 ms of GPU work 59.49 / 55.35 against 55.64 / 55.56; on a 2-core stand-in 1.1.5 measured +7-13 %
for two. **Two stay the default**; an adaptive one/two was written and dropped (nothing to gain). DXGI frame
statistics of a visible but covered window (`PS3_WINDOW_BACKGROUND=2`) said ~64 ms press -> shown: DWM composes such a
window a refresh or two later; a player's fullscreen window flips directly, which this PC cannot measure without taking
the owner's screen. `tools/latency_test.py` also reads patch 0123's `G` events (each list's submit / start / end on the
QPC clock) and DXGI's `D` events when they cover the presses.

### Weak CPUs: where the time goes, and the transform constants

2 cores / 4 threads (`--cpus 0xF000`) and 4 cores / 4 threads (`0x5500`), `tools/slow_core.py --busy 60` on them,
`fight_bench --polite`, 1.2.3 base, two runs each: 59.7-60.0 fps everywhere; processor time a fight frame 13-19 ms:
sound core 3.1-4.4, game thread 2.6-3.5, translation 1.6-2.9, vertex worker 1.0-2.3, the game's draw thread 1.0-2.0,
skinning (chain + jobs) 1.6-3.2, renderer thread 0.6-1.2. Stack profiles (`tools/thread_profile.py`, 2c/4t, stage 20):
the sound core is lifted DSP code (one FFT loop 26 %), the game thread flat (top function 4 %), the skinning chain one
job function 39 %; the translation thread `sink_end_impl` 16 %, FIFO walk 12 %, texture hashing 10.5 %, `blk_span`
10 %, `RtlQueryPerformanceCounter` 7.4 % and `memcpy` ~7 % called from `sink_end_impl`.

Two cuts, both renderer-side:

- **Transform constants: only what the program reads.** A draw whose constants changed copied the whole 8 KB block
  (512 vec4) into the upload heap -- 4.2-4.4 MB of write-combined stores a fight frame. `rsx_vp_const_mask`
  (`rsx_vp_decompiler.c`) marks every constant a vertex program can read (every source field of type 3 of every
  instruction up to the end bit, whatever the opcode uses; an address-register-indexed read = all 512); the draw
  copies the runs of marked constants (gaps under 4 copied along) and the viewport transform, and the ring still steps
  a whole block. A block is reused for the next draw only if it holds every constant that draw's program reads.
  Copied: **4,198-4,366 -> 149-151 KB a frame**. Interleaved in one game (`RSX_VP_CONST_AB=60`, 2c/4t + slow_core 60,
  stages 20 and 30, 2 runs each, ~710 frames per mode): the copy 248-284 -> 110-122 us (median), the translation
  4,252-4,368 -> 4,120-4,218 us (median -2.4..-3.4 %, mean -4..-11 %), the walker's processor time 2,084-2,194 ->
  1,949-2,052 us; 4 of 4 lower. All 32 processors, back to back: translation 1.66 -> 1.54 ms (median). The picture
  cannot change: `RSX_VP_CONST_CHECK=1` decompiles every program the game binds and checks each `vp_c[N]` of its HLSL
  against the mask -- stages 20, 30 and 4 with boot, title and menus: 201,201 / 296,701 / 239,901 programs (memo
  misses), 0 reads outside; `tests/c/vp_const_range_test.c`: 20,000 random programs against the decompiler's HLSL, and a
  mask that forgets source 2 or the index bit is caught. `RSX_VP_CONST_RANGE=0` = whole blocks.
- **The per-draw clock only for the frame log**: `sink_end` and `sink_clear` read QueryPerformanceCounter twice a draw
  (~1,700 a fight frame) for the frame log's `draw_us` / `clear_us`, also without `PS3_FRAMELOG`; now only with it
  (1.3 % of the translation thread's busy samples; the rest of the 7.4 % above is the frame log's own phase timers,
  which every benchmark switches on).

Not done: the sound core and the skinning jobs are on their fast paths already (0064, 0113); the vertex worker decodes
with type-specialised loops (a cache of decoded static vertex data would be next); texture hashing runs at memory
speed.

### Frame-time spread (owner 2026-11-10: a constant 16.7 ms, not a good average)

What a player sees is not the present-to-present time: under the display lock (59/60 Hz screens) a tick comes `lead`
before a display refresh, and a frame presented within `lead` after its tick is shown on that refresh, whatever its
present time. A frame presented later is shown one refresh late -- the picture before it stays 33 ms. So the measure
is release (the tick) -> present per frame against the lead, and the runtime's own count of frames late for their
vblank. Patch 0123's build, Lili vs Asuka stage 20, 126 s of fight each (`fight_bench --secs 150`, the window
minimised; the lead and counts from the game's `[pacing] display lock` lines, the split from `build/perf123/late.py`:
game thread log + frame log):

| PC / stand-in | release -> present p50 / p99 / max | game part p50 / p99 | request -> present p50 / p99 | lead | frames shown a refresh late | of those, mostly the game part |
|---|---|---|---|---|---|---|
| all 32 processors | 5.0 / 7.8 / 11.0 ms | 3.1 / 5.8 | 1.9 / 2.9 | 7.6-10.1 ms | 6-9 of ~3,500 a minute (0.2-0.3 %) | 85 of 85 over 7.6 ms |
| 2c/4t (`0xF000`), no slow_core | 5.7 / 7.8 / 12.6 | 3.6 / 5.7 | 2.0 / 2.7 | 8.5-9.6 | 9-10 (0.3 %) | 23 of 26 |
| 4c/4t + slow_core 60, 1 ms period | 6.9 / 10.2 / 16.1 | 4.2 / 7.0 | 2.5 / 4.0 | 10.9-12.5 | 3-14 (0.1-0.4 %) | 24 of 29 |
| 2c/4t + slow_core 60, 1 ms period | 8.6 / 11.5 / 18.5 | 5.3 / 7.6 | 3.2 / 5.0 | 13.5-13.7 | 8-9 (0.25 %) | 4 of 6 |
| 4c/4t + slow_core 60, 4 ms period | 9.9 / 15.7 / 93.8 | 5.8 / 10.5 | 4.0 / 7.1 | 16.5 (the most) | 19-33 (0.5-1 %) | 23 of 26 |
| 2c/4t + slow_core 60, 4 ms period | 13.3 / 18.2 / 36.6 | 8.6 / 11.9 | 4.6 / 7.5 | 16.5 (the most) | 99-390 (3-11 %) | 183 of 393 |

The present-to-present times of the same runs (p50 16.3-16.7, p99 19-22 ms, the earlier table of this section's
first draft) are the Present calls moving inside the lead, not the screen. On every stand-in with whole processors
(no slow_core, or slow_core's 1 ms period) 99.6-99.9 % of the frames are shown on their refresh; the frames that are
not come from the **game part** (the game thread's own frame: median 6-11 ms in those frames against 3-5 ms
normally), not from the translation. Only slow_core's 4 ms period (the processors taken 2.4 ms at a time, the walk
stopped mid-frame) makes the translation share the blame, and it needs the longest lead (16.5 ms: a frame of extra
input delay on such a PC).

### The spike frames: the command ring's wrap (PS3_SCHED_TRACE + timestamped stack samples)

Decision case: whole processors (all 32, and 2c/4t without slow_core). `PS3_SCHED_TRACE` (every guest syscall / HLE
call over 20 us, all guest threads) and the game thread log, 80 s of stage 20 (`build/perf123/trspike.py`):

| | game part | main thread CPU | blocked | of it the draw-thread cond (sc 107) |
|---|---|---|---|---|
| frames around the median (32 processors) | 3.19 ms | 2.99 | 0.23 | 0.18 |
| the top 1 % (= the late frames) | 6.00 | 2.94 | 3.09 | 2.93 |
| 2c/4t, around the median | 3.55 | 3.25 | 0.49 | 0.27 |
| 2c/4t, the top 1 % | 6.24 | 2.88 | 3.38 | 3.06 |

The main thread's own work is the same; it waits 3-5 ms for the game's draw thread (`NU::Draw::RequestManager`). In
those waits the draw thread is busy only 20 % of the time (ordinary waits: ~100 %). `tools/thread_profile.py
--raw-time` (new: QPC-stamped samples, waits included) says where it waits: ~80 % in our `cellGcm_fifo_recycle`,
called by the title's GCM "buffer full" callback. The title's command ring reaches its end about once a second on
stage 20 (51 wraps in 50 s; on the pool stage 30, ~6 a second), and the recycle waits until the FIFO walker has
translated the whole tail of the ring -- 2.8 ms (median), p90 4.0, max 6.2 a wrap -- polling with `Sleep(1)`. The
skinning chain's queue (sc 130) is not a cause here: 0.00-0.17 ms a frame, 0.06 in the top 1 %; it only grows on the
4 ms stop-go stand-in (0.57 -> 1.31 ms), where the main thread is also runnable but not running for 2 ms more (the
stand-in itself). Two to three frames per 80 s run are the main thread's own CPU at 7-11 ms (cause not found then;
found since: two game frames between two logged flip requests, "A frame that ends at the ring's end" below, and the
round's first frame).

**Patch 0123, the ring wrap's wait woken by the walker**: the same wait condition and bound, but `WaitOnAddress` on
the walker's drained position, woken when the walker publishes it (at most 1 ms a round, so the semaphore case is
seen as before); `PS3_GCM_RECYCLE_WAKE=0` = `Sleep(1)`, `=2` alternates the two wrap by wrap and `[gcm-recycle]`
compares them in one game:

| run | wraps | the guest thread waited, median (woken / Sleep) | mean |
|---|---|---|---|
| 32 processors, stage 20 | 120 | 2.13 / 3.00 ms | 2.06 / 3.11 |
| 2c/4t, stage 20 | 120 | 1.90 / 2.73 | 1.76 / 2.61 |
| 2c/4t, stage 30 (the pool) | 720 | 1.49 / 2.67 | 1.65 / 2.52 |

Whole runs on 2c/4t, stage 20, interleaved (woken, Sleep, woken, Sleep; 7,000 frames each): game part p99 5.1 / 6.0 /
5.0 / 6.2 ms, release -> present p99 7.4 / 8.0 / 7.1 / 8.1, frames over 8.5 ms 9 / 40 / 8 / 36 (0.13 / 0.57 / 0.11 /
0.51 %); the display lock's own count of frames shown a refresh late 15 / 19 / 16 / 19 in ~7,100 frames each (its lead
follows the tail, so the shorter tail mostly means a shorter lead: less input delay at the same smoothness).

Same game with the wake: rollback pair (this build hosting with the defaults vs the 1.2.3 base, RTT 150 +-5, 3 % loss,
Asuka vs Lili stage 20) 0 mismatching through frame 10,199, hash `4b229446e8d1442b` on both; lockstep pair (base
host vs this build, RTT 30, 1 % loss, Jin vs Lili stage 25) 0 mismatching through 10,199, `93ae13b6e919adbf` on both;
smoke quick PASS (83 checks).

Not done -- owner's decision: the PS3 SDK's callback waits only until the RSX has left the head of the ring it is
about to overwrite, not for the whole tail. Doing that would make most of each wrap's 1.5-2 ms wait vanish, but the
walker would then translate the tail while the game writes the head -- a change in the emulation's order that needs
picture checks and pairs before anyone relies on it.

### Same game

Patch 0123 changes only the renderer and the log; the game's state is the same (no CODE_VERSION change).
Pairs, patch 0123's build against the 1.2.3 base build (`rollback_net_test.py`, both mashing, whole matches):

| pair | network | sync | result hash, both PCs |
|---|---|---|---|
| rollback, new host with lists held 45 ms + a 75 Hz display (fallback taken, 40 fps) vs base joiner, Asuka vs Lili stage 20 | RTT 150 +-5, 3 % loss | 0 mismatching through frame 10,199 | `3d61528929666149` |
| rollback, base host vs new joiner (defaults), Lili vs Asuka stage 30 | RTT 150 +-5, 3 % loss | 0 mismatching through frame 8,399 | `368a3951180a2ff2` |
| lockstep, new host vs base joiner, Jin vs Lili stage 25 | RTT 30 +-2, 1 % loss | 0 mismatching through frame 10,199 | `5afae04c54559e48` |

Smoke quick on the new build: PASS (83 checks). All 94 patches apply to a fresh f17bcd3 (`prepare_ps3recomp`) and give
the files built here.

## Black flashes on fast displays (1.2.3 investigation, patch 0124, branch `flash-hz-018`)

Report (owner, 1.2.2, RTX 3090, a display that runs up to 500 Hz; an earlier one: RX 9070 XT, 240 Hz): online,
single black frames on every stage. Our pair tests ran minimised on a 59/60 Hz desktop, i.e. with the display lock
on -- the path a display faster than 61 Hz takes (no lock: the 59.94 Hz QPC clock, a vsync'd present with the
frame-latency wait) had not been run under rollback.

**Not reproduced.** What was run on main `db9711a5` (this PC, desktop at 59 Hz, games minimised, LPs 16-31, muted):
rollback pairs, both sides mashing, RTT 60-160 ms with jitter and 2 % loss, every presented frame of both games
measured.

| display | fight, settings | frames measured (host / joiner) | rollbacks | dark frames |
|---|---|---|---|---|
| real 59 Hz (display lock on) | stage 20, defaults | 7,376 / 7,387 | 2,180 / 2,259 | 0 / 0 |
| simulated 240 Hz (`RSX_TEST_DISPLAY_HZ`, no lock) | stage 20, defaults | 7,518 / 7,528 | 2,374 / 2,359 | 0 / 0 |
| simulated 500 Hz | stage 20, defaults | 7,382 / 7,393 | 2,223 / 2,258 | 0 / 0 |
| simulated 240 Hz | stage 34, Stage blur Off, 4K internal, RTT 160 | 6,879 / 6,891 | 2,019 / 2,023 | 0 / 0 |
| simulated 500 Hz | stage 30, Stage blur Off, 1440p internal | 5,464 / 5,159 | 1,133 / 1,227 | 0 / 0 |
| simulated 240 Hz | stage 27, Stage blur Off, 1440p internal, RTT 60 | 7,032 / 6,582 | 735 / 675 | 0 / 0 |
| real 59 Hz (lock on) | stage 34, Stage blur Off, 1440p internal, RTT 160 | 3,324 / 3,101 | 530 / 539 | 0 / 0 |

(The last three rows with `RSX_FLASH_CHECK` from the start of the game, boot and loading included; the others
from 6 s into the fight.) Both pictures of every frame are clean: the game's display buffer and the window's back buffer after the present
copy and the overlay (the last thing the game hands to Windows). Every pair: 0 mismatching frames. The check
itself sees a lost picture: the 1.1.7 bug switched back on (`RSX_VERTEX_KEEP_SKIPPED=0`, stage 4, 8 processors)
gives 4 dark frames in 354, on both pictures, each named in the game log.

**What that rules out** (as far as a minimised window can): a present of an empty or cleared display buffer, a
present copy that reads its source too early, a re-simulation drawing into the picture being shown, and the
draw cut of re-simulated frames reaching a shown frame -- at any of the three rates. What it cannot show is
anything after `Present()`: the window on a real 240/500 Hz screen (independent flip or DWM), variable refresh,
the driver.

**What is different online on a fast display** (measured, `PS3_LATENCY_LOG` P events during the fight, host, per
minute):

| run | presents under 8.3 ms after the last | over 20.8 ms | over 25 ms |
|---|---|---|---|
| real 59 Hz, lock on (the display hides it: one picture per refresh) | 79 | 351 | 105 |
| simulated 240 Hz | 111 | 529 | 147 |
| simulated 500 Hz | 115 | 428 | 137 |

(mashing bots at RTT 100: far more rollbacks than people cause.) A frame made late by a rollback is presented
when it is translated and the next one 4-8 ms later (it catches up with the vblank clock); offline the game
never presents two pictures closer than a tick. A 60 Hz screen shows one picture per refresh whatever the
presents do. A faster screen shows the 5 ms picture and the 30 ms one; with G-Sync/FreeSync active each present
is a refresh of its own, and an interval over 20.8 ms is below a 48 Hz range's floor (the display repeats the
frame). That is the known cause of brightness flicker on variable-refresh panels (OLED and VA most). Whether it
is what the owner saw is **not verified**: it needs the real screen.

### The flash check (patch 0124)

`RSX_FLASH_CHECK=<folder>` (launcher Settings -> Extra settings; any player can leave it on while playing):
every presented frame's two pictures are copied in the frame's own command list (no wait, as
`LD_FRAME_DUMP_ASYNC`), measured on a writer thread and logged to `<folder>\flash.csv`; a dark picture between
two bright ones is named in the game log (`[flash-check] DARK game|window picture ...`) and written as a `.ppm`;
every 1,800 frames `[flash-check] N pictures read back ...: D dark ...`. Bright pictures are not kept whole (the
present thread copies ~180 rows), so a 1440p pair keeps its speed (58.8 fps median; whole copies: 41). Writing
every picture to disk, as `tools/flicker_check.py` does for 6 s, slowed a pair to 14-25 fps.

It answers the open question in one session on the real screen: **a flash the player sees with 0 dark pictures
in the log is not in the game's picture** (display path: try VSync Off, G-Sync/FreeSync off for `t5dr.exe`,
a fixed refresh rate); a dark picture in the log is ours, and its frame number and the latency log's M/Q lines
say which rollback it belongs to (`tools/flash_stats.py FLASH.csv LAT.log`).

Tests set the pieces one by one: `LD_FRAME_DUMP_STATS=<csv>` (statistics instead of pictures),
`LD_FRAME_DUMP_ASYNC_BB=1` (the back buffer too, `frame_<n>_flip<n>_bb`). Nothing changes without these
variables: same present path, same pictures.

Checked: main's build hosting against the patched build (no flash check set), rollback, RTT 100: 0 mismatching
frames through 4,799, the same state hashes on both sides; the 94 patches apply on a fresh tree
(`prepare_ps3recomp`) and give the file that was built; `tests/test_flash_stats.py`.

Seen on the way, not followed up: one pair (simulated 500 Hz, stage 30) lost its connection after 56 s -- the
joiner's packets stopped reaching the host through the test's UDP proxy, both games ended with
`peer_timeout` / `peer_quit` (the rerun was fine); one pair hung in the loading before the select screen (async
reader busy) while two other heavy jobs ran on this PC (the rerun was fine).

## A frame that ends at the ring's end: one picture lost, two frames of work (patch 0125, branch `t5-spikes-018`)

Two open items, one cause. (1) "Two to three frames per 80 s are the main thread's own CPU at 7-11 ms" (above). (2) The
owner, 2026-11-10: the Electric Wind God Fist (f, n, d, d/f+2) gives frame-time spikes in offline Practice, with
dropped inputs.

**The EWGF itself costs almost nothing.** Scripted per frame (`T5_DF_SCRIPT`, as `tools/effects_test.py`: Kazuya vs
Heihachi, stage 20, P2 walking in so every one hits), 20 times, 150 frames apart, against the plain Wind God Fist (2 one
frame later: the same motion, launch and hit spark, a few arcs instead of the lightning) and the bare motion; frames
-5..+90 around the press, this PC (16 logical processors, RTX 3090, 720p, below-normal priority beside other agents'
runs), cache warm:

| 20 x, stage 20 | game thread CPU p50 / p99 | game part p50 / p99 | translation p50 / p99 | draws p50 / max | lost pictures |
|---|---|---|---|---|---|
| EWGF (hits) | 2.40 / 3.05 ms | 2.62 / 5.09 | 1.31 / 1.64 | 724 / 846 | 0 |
| WGF (hits) | 2.34 / 2.89 | 2.55 / 5.18 | 1.29 / 1.55 | 722 / 838 | 0 |
| the motion alone | 2.23 / 2.69 | 2.47 / 5.08 | 1.23 / 1.44 | 698 / 726 | 0 |
| frames between the moves (EWGF run) | 2.46 / 2.90 | 2.67 / 5.09 | 1.31 / 1.58 | 754 / 815 | |

The lightning and the hit are 100-140 more draws for ~30 frames (9 frames after the 2), +0.2 ms of game thread and
+0.15 ms of translation in those frames; no pipeline is built from the second EWGF on (the first one on a stage whose
effects are not in the cache yet is another matter: one Practice run on a stage this cache had not seen compiled 3
shaders in two frames of its first hits, 23 and 61 ms -- the shader warm-up's subject, `tools/shader_warmup.py`). The same in
offline Practice with a player's settings (`T5_PRACTICE=1`, `T5_TRAINING=frames`, the pads through `PS3_PAD_FILE`,
20 of 20 EWGFs out): game thread 2.62 / 3.40 ms in the move's frames against 2.51 / 3.13 between them.

**What does spike: a frame whose commands end in the last 4 KB of the command ring.** In the old build's runs above
3 of ~3,500 Practice frames and 4 of 3,100 fight frames came 53-55 ms after the frame before them, with twice a
frame's work on the main thread (4.2-5.8 ms where a frame is 2.4-2.6) -- the "7-11 ms" frames of the first item, which
are two frames between two logged flip requests, not one slow frame. The latency log of one of them:

| ms | event |
|---|---|
| 0.0 | tick: flip N done, the game starts frame N+1 (the pads are read) |
| +2.9 | the game asks for N+1's flip -- **not** through the FIFO (no `F` line) |
| +4.4 | a picture is presented with 0 draws: the walker has read none of N+1's commands |
| +16.7 | the next tick is held a whole period: it waits for a flip in the FIFO that is not there (`PS3_LATE_FLIP`) |
| +33.4 | the held tick and the next one together; the game starts frame N+2 (the pads are read again) |
| +39.8 | N+2's flip, through the FIFO; its picture has both frames' draws (1,434 for ~720) |

Cause: `cellGcmSetUserCommand` and `cellGcmSetFlip` (the title's two calls at the end of every frame) put their
words into the title's command ring -- unless `current` is within `GCM_RECYCLE_SLACK` (4 KB) of the ring's end
(`gcm_flip_into_fifo`, `libs/video/cellGcmSys.c`); then the user command was delivered at once and the flip made at call
time. Tekken's ring is 4 MB and a fight frame writes 450-700 KB into it (`[cellGcmSys] ring wrapped at a flip`
every 6-9 frames: the runtime wraps it at a flip once less than 256 KB are left), so a frame ends in the last 4 KB when
k frames add up to the ring's size within 4 KB: never while every frame is the same size, about once in a thousand
frames while the size moves -- and the size moves when effects come and go. That is the link to the EWGF: in the
scripted fight the lost pictures sit 13, 48 and 48 frames after a press (three within 200 frames), and in Practice
between two EWGFs. A lost picture is a tick without a frame: the pads are read at +0 and at +33 ms, so a direction
held for one frame of a just-frame input (the neutral or the down of f, n, d, d/f+2) can fall between two reads -- the
"dropped inputs".

**Patch 0125.** Near the ring's end the two calls now do what the runtime does at a flip on every lap anyway: write
the words and the JUMP to the ring's start (`current` = begin), by the same rule (the walker has left the first 128 KB
of the ring); with fewer than 16 / 8 bytes left the JUMP comes first and the words go to the ring's start. Refused as
before -- call time -- only when the walker is still in the ring's head. `PS3_GCM_RING_END=0` = before. The log says
which happened (the first 4 and every 100th): `[cellGcmSys] frame ended N bytes before the ring's end: ring wrapped
there, the flip stays in the FIFO` / `... flip made at call time, outside the FIFO (one picture is lost)`.
Tests: `PS3_GCM_TEST_RING_SLACK=<bytes>` widens "the end" (more frames end there), `PS3_GCM_TEST_RING_WRAP=1` takes the
JUMP-first way every time. `tools/frame_skips.py GT_LOG [--game-log LOG]` lists the lost pictures of a
`PS3_GAME_THREAD_LOG` (exit 1 when there is one); `tests/test_ring_end_flip.py`.

| scripted fight, stage 20 (the same frames in every run) | lost pictures | frames at the ring's end kept in the FIFO | longest frame |
|---|---|---|---|
| before (`PS3_GCM_RING_END=0`), 3,100 frames | 4 (flips 3012, 4118, 4153, 4303) | 0 | 54.5 ms |
| patch 0125, 3,100 frames | 0 | 4 (the same flips) | 22.6 ms (the round's first frame, below) |
| before, the end widened to 64 KB, 2,300 frames | 36 | 0 | 55.8 ms |
| patch 0125, widened to 64 KB | 0 | all | 24.8 ms |
| patch 0125, widened to 64 KB, JUMP first | 0 | all | 22.5 ms |
| offline Practice, 20 EWGFs: before / patch 0125 | 3 / 0 | 0 / 3 | 54.2 / 19.5 ms in the moves' frames |

Same game: rollback pairs (`rollback_net_test.py --rtt 60 --fight kaz,hei,20,3 --mash --moves`, 6,000 frames each):
before vs before, patch vs patch, patch vs patch with the widened end and JUMP first, and patch (host) vs before
(joiner): 0 mismatching frames through frame 5,999 on both PCs in all four (the pair before lost at least 4 + 1
pictures, the pair with the patch none; the patched Practice run had one 116 ms and one 36 ms frame of its own, a
single frame's work each: the translation thread stood still for 113 ms, not at a press and not at the ring's end --
other jobs were starting on this PC). The ring and the context are not part of the compared state, and where the ring wraps
already depended on the walker's position.

**The other 7-8 ms frame is the game's own.** With the lost pictures gone the longest frames of a Versus fight are the
first frame of each round (flip 1665 in every scripted run, 3410 for round 2: game thread 7.1-8.4 ms, the frame 22-24
ms long) and one about 120 frames after a KO (5.8-6.3 ms). Timestamped samples of the main thread
(`tools/thread_profile.py --thread main --rate 4000 --raw-time`) in that frame: 28 busy samples against 8 in a normal
frame, 7 of them in the guest's `func_00283CD0` and 7 more in `func_00285F6C`, `func_000C78D8`, `func_003693A8` /
`func_003698D8` (0.2 samples a frame otherwise) -- the title's round set-up, the same on a PS3; not changed. Offline
Practice has no rounds and no such frame.

Not found: a spike on every EWGF. On this PC, with this build, 20 of 20 in Practice and 60 of 60 in fights cost what
the table says; what a player doing them over and over meets is the lost picture above (three in a minute of
Practice here), which needs the frame's size to move and takes an input read with it.

## 1.2.3: tier 1 and 2 cores (branch `t5-perf-019`, patch 0127)

Question: is resource binding tier 1 (the Fermi GT 730 of GitHub #12 and report YESB6Y) the big cost on old PCs, and
is there a change that keeps the picture and the game state and makes old PCs faster? Measured on this PC (7950X,
RTX 3090, the 7950X's Radeon iGPU, WARP), base = `release-123-final` b43edf2c built as one `t5dr.exe`; 2c/4t stand-in
= `--cpus 0xF000` + `tools/slow_core.py --busy 60 --period-us 1000` (uncalibrated: not a measured i3-3240), Lili vs
Asuka, `fight_bench --polite`, window 12-40 s after fight start. Local evidence: `D:\t4-night\w018\perf019-work\runs`.

### What tier 1 changes in the renderer

Only patch 0081's binding path (`ld_tier1_path()`): units the fragment program does not sample are not bound (white
texture, default sampler, no lookup / hash / upload / feedback copy / depth snapshot), a draw that differs from the
one before only in such units keeps that draw's table, and the two main heaps are set once per command list. Tier 1
also turns `[gpu-pass]` timestamps on by default (0075) and names the tier in the `[slow-frames]` verdict. The root
signature is the same on every tier: one SRV table of 16, one sampler table of 16, a vertex-texture table of 4, two
root CBVs (version 1.0, so descriptors volatile). `RSX_TIER1_PATH=1` already forces the path on a tier-3 card.

Per fight frame (stage 20, `[xlat-stats]`): 835-841 draws, 1,879 state calls recorded of ~11,700 asked, **~895 table
sets** (475 SRV + 420 sampler), 162-170 SRV and 32-40 sampler tables copied into the shader-visible heap. A tier-1
driver that copies every set table into the card's binding slots copies ~895 x 16 = **~14,300 descriptors a frame**,
whatever our path does (the path changes which tables, not how many are set). Every fight program samples units 0-2
only (`units sampled 0x0007` on stages 20 and 30), so a 4-wide table would cut that to ~3,600 -- not done: it needs a
second root signature, PSOs built against it (pipeline library and prewarm records) and a tier-1 card to show any
gain; the cost per copied descriptor on Fermi is not known here.

### Forced tier-1 path vs the normal path, same stage

2c/4t stand-in, one run each (the GPU columns are timestamps of our own lists):

| adapter | path | fps | walker CPU | translation | texture/sampler binding | GPU per frame | 3D pass |
|---|---|---|---|---|---|---|---|
| RTX 3090 | off | 59.64 | 2.11 ms | 3.34 ms | 0.47 ms | 1.59 ms | 1.70 ms / 614 draws |
| RTX 3090 | on | 59.97 | 2.03 | 3.04 | 0.35 | 1.59 | 1.79 / 612 |
| Radeon iGPU | off | 59.86 (one of two runs: `DXGI_ERROR_DEVICE_HUNG` at fight start, exit 12) | 2.15 | 3.47 | 0.45 | 2.90 | 2.25 / 612 |
| Radeon iGPU | on | 59.94 | 2.10 | 2.83 | 0.35 | 2.93 | 2.12 / 605 |
| WARP (8c/16t, software) | off | 18.9 | 1.31 | 48.95 (waits for WARP) | 0.28 | 46.4 (41.8 in `[gpu-pass]`) | 27.4 / 415 = 66 us a draw |
| WARP | on | 17.9 | 1.64 | 53.69 | 0.28 | 50.9 (43.8) | 28.0 / 440 = 64 us a draw |

GPU time does not move with the path on any of the three, WARP included (per draw the same within 3 %); the CPU side
moves by 0.1 ms of binding. WARP's numbers also show what a GPU-bound frame looks like in our log: "translation"
49-54 ms is the walker waiting for the GPU -- the shape of the i3-3240 + Fermi log's 27 ms "translation" (patch
0123's analysis: ~20 ms of it GPU waiting), not 27 ms of descriptor work on the CPU.

### Tried: the tier-1 path on every GPU -- dropped

Made the default on every tier and measured paired against the base (alternating base / new, 3 + 3 runs per stage,
2c/4t stand-in), medians:

| stage | build | fps | walker CPU (frame log) | binding | ticker thread CPU (OS) | game CPU total | GPU |
|---|---|---|---|---|---|---|---|
| 20 | base | 59.97 | 2.12 ms | 0.48 | 2.09 | 19.1 | 2.94 |
| 20 | path on | 60.00 | 2.09 | 0.34 | 2.00 | 18.9 | 3.00 |
| 30 (pool) | base | 59.82 | 2.03 | 0.39 | 2.24 | 18.5 | 2.69 |
| 30 (pool) | path on | 59.75 | 1.97 | 0.30 | 2.42 | 18.0 | 2.74 |

Binding is 0.09-0.14 ms lower in every run, the frame log's walker CPU 0.03-0.06 ms lower, but the walker thread's
own CPU time (GetThreadTimes) is lower on stage 20 and higher on stage 30, and fps, GPU and the game part do not move:
no gain beyond run-to-run noise, so tier 2 and 3 keep their old binding. Patch 0127 keeps only the check below.

### Patch 0127: the units the tier-1 path binds, checked

`RSX_FP_TEX_MASK_CHECK=1` checks every fragment program the game binds: the units `rsx_fp_texture_mask` reports (the
ones the tier-1 path binds) against the final HLSL of its PSO (after the alpha-test, unnormalised, shadow-compare and
single-tap rewrites); any `rsx_tex[N]` / `rsx_texN` of another unit outside its declaration is logged as `-- WRONG`.
`tests/c/fp_tex_mask_test.c` (built by `tests/test_perf_019.py`) does the same on 30,000 random programs (texture ops
on random units, inline constants after any CONST source, random cube masks): 0 wrong; a mask that forgets TXB/TXL is
caught 22,946 times, one that does not step over inline constants 18,425 times. Nothing changes unless the switch is
set; no CODE_VERSION change.

### 2 cores: where the time goes (2c/4t stand-in, Old PC settings)

`--cpus 0xF000` + slow_core 60 % (1 ms period), `PS3_FP_SOFT_FMA=1 PS3_CRT_FMA3=0` (no FMA3, like Ivy Bridge),
`RSX_TIER1_PATH=1`, Lowest internal resolution, stage blur / shadows / effects off; stage 20; 2-core mode on
(`[sched] ... 2-core mode`, 1 vertex worker, idle spin 300). 59.95 fps, game part median 6.04 ms (p99 8.17),
translation 2.75 ms, game CPU 18.1 ms a frame (1.09 processors). `tools/thread_profile.py`, 10 s per thread:

| thread | CPU a frame | where |
|---|---|---|
| sound core (`spu`) | 4.23 ms | lifted DSP code: five `bnuscore_spu_func_*` 69 %, MFC transfers 4.5 % |
| game thread (`main`) | 3.64 | flat: top guest function 5.4 %; guest memory access helpers ~8 %, indirect calls 3.4 %, HLE calls 2.4 %, skinning jobs it helps with 2.5 % |
| skinning (`spurs-chain` + `spurs-job`) | 2.80 | -- (0064 / 0113) |
| `NU::Draw::RequestManager` | 1.86 | guest code (the game's draw thread) |
| translation (`ticker`) | 1.81 | `sink_end_impl` 16 %, FIFO walk 15.8 %, `blk_span` 10.8 %, texture hashing 9.5 %, QueryPerformanceCounter 6 % (the frame log's own timers; only with `PS3_FRAMELOG`) |
| vertex worker | 1.46 | fetch / decode / remap 64 %, its idle spin ~18 % |
| pad sampler | 1.41 | the benchmark's pad script file read every ms (a real pad: 1-3 % of a core, 0025) |

Top three: the sound core, the game thread, skinning -- all guest code already on its fast paths (0064, 0066, 0113,
0114); translation is fourth. Runtime-only and safe, tried: **no idle spin for the vertex worker in 2-core mode**
(`RSX_VERTEX_SPIN=0`, stage 30, 3 runs each against the same build): its CPU 2.19 -> 1.86 ms a frame, context switches
600 -> 2,500 a second, walker CPU 1.97 -> 1.98, fps and game CPU total unchanged (18.0 -> 18.1) -- the saving does not
reach the game, not changed. On a real Ivy Bridge PAUSE is ~10 cycles instead of Zen 4's ~65, so 300 of them are
~1 us there, even less to gain.

In game with the final build (check only, path at its default): boot, title and a fight on stages 20, 30, 34, 1 and 33
(`RSX_FP_TEX_MASK_CHECK=1`, every PSO decompiled: fresh shader cache per run): at least 90 / 130 / 60 / 70 / 70
programs checked, **0 with a texture read outside the mask**; with the path on, stages 20 and 30 never sample a unit above 2 (`units sampled 0x0007`).

### Same picture, same game (the tier-1 path forced against the old binding)

- **Lockstep pair, pictures** (`rollback_net_test.py --mode1 off --mode2 off --fight lil,ask,20,1`, `T5_NET_SHOT=300,900,1500`
  + `LD_SURF_DUMP` per game): host with the path on, joiner with it off, against a control pair of two base builds.
  Shadow map (512 x 512) and both glow buffers (128 x 128): identical in all 3 shots of both pairs. The 3D target,
  display buffers and backbuffer differ in both pairs alike -- the same rows (y 690-1439 of the 2048 x 1440 target,
  the animated floor of stage 20, which follows the frame counters, not the lockstep frame), 413 / 534 / 511 rows
  path-on vs path-off against 414 / 534 / 511 rows base vs base, 51,712 / 91,531 / 106,997 backbuffer pixels against
  50,914 / 92,467 / 104,575. The upper part of every picture is byte-identical in both pairs: the path adds no
  difference of its own.
- **Lockstep**: both pairs 0 mismatching through frame 2,399, the same result hash on both PCs of each pair.
- **Rollback pair**, path on (host) vs off (joiner), RTT 150 +-5 ms, 3 % loss, both mashing, Asuka vs Lili stage 20:
  0 mismatching through frame 5,999 on both PCs, 1,982 / 1,966 rollbacks, 5,867 / 6,005 frames re-simulated.

### For a tier-1 player (1.2.3)

What a tier-1 log can settle that this PC cannot: `[gpu-pass]` per-pass times with `RSX_TIER1_PATH=0` against the
default, and `[slow-frames]`' "GPU queue" (patch 0123) with VSync Off. If the 3D pass is per-draw bound there, the
4-wide table (above) is the next step to try; if the frames are held (YESB6Y), it is the driver/display, not binding.
Not seen here, for the iGPU owners: one `DXGI_ERROR_DEVICE_HUNG` at fight start in 3 runs on the Radeon iGPU (tier-1
path off, 2c/4t stand-in) -- the open "iGPU hang at fight start" (1.1.4), still there on the 1.2.3 base.

### Patch 0132: clear-only shadow maps in offline rankings

Poolside (stage 13) rankings clear shadow zeta `0xAF0000` to Z24 `0xFFFFFF`
(depth 1), then sample it without drawing any shadow casters. The live renderer
invalidated its snapshot on that clear and marked the zeta as unwritten. The
texture consumer consequently uploaded the stale CPU copy of VRAM, whose depth
texels were zero. The floor's LESS comparison used the wrong depth image,
producing the reported dark floor and light strips. The continue countdown and GAME OVER still had a fighter
and depth-writing draws, so their floor was bright.

An explicit guest depth clear now marks pending GPU depth contents. The first
matching texture consumer publishes the cleared or subsequently drawn image
through the existing snapshot path. Allocation-only initialization keeps its
CPU-memory fallback; stencil-only clears preserve published depth. Ordinary
fight passes still clear, draw and publish once. `PS3_SHADOWS=0` bypasses the map
lookup. The patch changes no guest commands, shaders or simulation state.

`tests/test_shadow_clear.py` compiles the production clear and snapshot functions
with a recording GPU substitute: 17 checks cover clear-only sampling, replacement
of old depth, non-far-plane clears, stencil preservation, repeated consumers,
normal depth draws and descriptor-allocation retry. The old source fails the
clear-only case; patch 0132 passes all 17 checks. The complete local patch series
also applies cleanly.

Old/new fight captures cover stages 13, 20, 27, 30 and 34 at Native, shadows off,
1080p and Lowest: 20 pairs, 160 captures and 80 synchronization checks with zero
mismatches. Every color target was compared, including relocated targets.
Images retain named hair/cloth, particle and stage-animation differences also
seen in controls; strict byte equality is not claimed. Later cumulative zero
depth-rejection samples cover every captured fight frame, excluding the changed
clear-only fallback from those differences.

Two isolated stage-13 ranking runs on an RTX 3090 (Native 720p, overlap off)
disabled all captures for 45 seconds. Excluding the mixed bucket leaves 2,400
steady frames per build: GPU time averaged 0.16325 ms before and 0.18250 ms after
(observed +0.01925 ms/frame). The new 512x512 snapshot took 0.016 ms/frame at one
dispatch per frame. These are GPU timestamps, not CPU or wall-frame measurements;
fight frames add no snapshot through the changed clear-only path.
