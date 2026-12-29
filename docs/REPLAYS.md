# Replays

Every online match is saved as a small file, and the launcher's **Replays** tab plays it back in
the game, exactly as it was played: both players' inputs frame by frame, the same random seeds,
the same netcode, checked against the live match while it plays. Code: `src/netplay/replay.cpp`
(record and play), `src/netplay/t5_hooks.cpp` (sync points, the playback's pace),
`src/netplay/netplay_core.cpp` (the inputs, the replay as a peer), `src/directfight/df_fight.cpp`
(each match's setup), `launcher/replays.py` + `launcher/replays_ui.py` (the list, Watch),
`tools/replay_play.py` (play files back and check them).

## Choosing the replay folder

In **Settings**, choose a **Replay folder** by browsing or entering a path, then click **Apply folder**.
Relative paths start from the folder containing `launcher.json`. An empty choice uses
the default `<native folder>\replays` (normally `native\replays`). Spaces and Unicode characters
in folder names are supported. The launcher saves the choice in `launcher.json` as `replay_dir`
and passes the effective folder to the game as `T5_REPLAY_DIR` while recording is enabled. This
choice also controls the **Replays** list, **Open replays folder**, the Online profile's replay
links, and the newest replay attached to **Report a problem**. Playback opens the selected file
from that folder. The folder choice takes precedence over `T5_REPLAY_DIR` in Extra settings.

Changing the folder leaves existing replay files where they are unless the player chooses to
move them. A move handles replay files only and removes a source file only after its destination
copy has been verified. If a name already exists in the destination, the original stays in the
old folder; neither file is overwritten. A failed move also keeps the source copy and reports the
problem. To view files left in an older folder, choose that folder again. Folder selection itself
does not delete old replays.

The chosen custom folder must already exist and allow reading and writing. If it is missing,
is a file, or cannot be written, the launcher explains the problem and uses the default folder;
it keeps the saved choice so it can be used again when available. The default folder is created
when needed. If the default cannot be written either, the launcher reports that too. Recheck
Settings if a removable drive was disconnected or folder permissions changed. The launcher no
longer deletes old replay files at startup; delete recordings explicitly in the **Replays** tab.

## What is recorded

One file per netplay session -- one opponent: the first match and every rematch after it (a
persistent game starts a new session for every new opponent). It is written into
the chosen replay folder (`T5_REPLAY_DIR`, set by the launcher while **Save online matches as replays** is
on, the default) and holds:

- the session: this PC's side (P1/P2), the build id (`T5_NET_BUILD`), the netcode the session ran
  (rollback or lockstep) and its input delays, the session seed (`T5_NET_SEED`) and the match seed
  the random generators were seeded with at lockstep frame 0, the date;
- each match's setup at FIGHT START: both fighters, their confirm buttons (the costumes), the model
  ids the game fights with, stage, rounds to win, whether it was picked on the in-game select screen,
  and -- unless **Keep the players' names in replays** is off (`T5_REPLAY_NAMES=0`) -- the two
  names under the health bars; since format 3 (1.1.3) also the custom costume blocks both
  fighters wore (docs/DIRECTFIGHT.md "Custom costumes online": the 0x108 bytes the driver wrote
  for each side at FIGHT START), which the playback writes again -- checked the same way as live --
  so a replay shows both players' customizations; a format 2 file plays with the default costumes,
  as its match had them;
- each match's result: winner, score, the state hash of the deciding frame (the one the result
  file has, equal on both PCs), how many frames mismatched live;
- every sync point of the session (docs/NETPLAY.md): its kind (the next match's start, the end of a
  fight's loading, a lockstep scene change, the in-game select's pause and resume), the frame this
  game reached it at and the frame both games went on from, the seed the random generators got
  there (Mersenne Twister, C `rand()`, the TLS generator with its per-call-site streams of
  `rb_rand.cpp`, the scene LCG -- all from that one value, `reseed()`) and the game's frame
  counters after it;
- both players' confirmed inputs for every frame of the session (buttons and the four axes), and
  the state hash the peers compare (`kDefaultHash` / `kGame`: lockstep's per-frame hash, rollback's
  final hash) of every 60th frame (`T5_REPLAY_HASH_EVERY`).

The inputs are taken from netplay's input rings once both are final (this PC's decided -- they never
change -- and the peer's arrived in order), so they are exactly what the game ran with, the
rollback loop's corrections included. Nothing of the recording writes guest memory or changes what
the game does.

### The file

```
T5REPLAY 1                       first line
{"format": 7, "build": ..., ...}  one line of JSON: what the Replays tab lists
<zlib stream>                     the binary below (Python's zlib reads it)
```

The binary (little-endian): `T5RP`, version 7 for new recordings, flags (bit 0 rollback; since format 4: bit 1 the select
screen's random generator is pinned to the session seed mixed with the match number, bit 2 the match
kind offered Jinpachi and the random cell -- `T5_NET_UNLOCKS=open`), side, delay, rollback delay,
session seed, match seed, frames, hash interval, the last frame the recording game ran (its inputs
reach the input delay further: decided ahead, never run -- the playback ends at the last frame; a
format-1 file from development has no such field and plays to frames minus the delay); the matches
(setup, result, names; format 3: a flag and the two costume blocks); the sync
points; the hashes (frame, 64-bit hash); then the inputs as 12 columns (P1 buttons low, high, lx,
ly, rx, ry, then P2) of one byte per frame, each XORed with the frame before, so a held input is a
run of zeros. The JSON line is a view of the binary (format 4 adds `"unlocks": "open"|"closed"`); the
game reads only the binary. `launcher/replays.py` reads both (`read_header`, `read_payload`).

**Format 9 (mixed-edition hash policy, 1.2.1).** A recording of a session between a US and an EU Online PC
(rollback or lockstep) uses format 9 and guarded SESSION 5: header flags bit 3 says the compared state hashes are
in the US program's canonical layout (typed pointers compared by what they point at, see docs/EU.md "Cross-play"),
the EU game applies the US round deadlines, and its private random streams are keyed by the US call sites. Either
edition plays such a file back identically. The binary layout is otherwise format 8. Recordings of same-edition
sessions stay format 8 (US/US and EU/EU hash exactly as before) and are played back by their own edition only;
older readers reject format 9.

**Format 8 (throw-break timing).** All new native recordings use format 8 and guarded SESSION 4.
The binary layout remains the same as format 7. The game applies the deterministic online throw-break
rule using the recorded session's actual input delay: rollback delay when known, otherwise the header's
lockstep delay. Playback inputs already include that delay; the playback's own delivery delay must not be
used as the compensation. Formats 1–7 and SESSION 1–3 keep their original throw timing. A live match keeps
the policy captured at its first MATCH record, even when a later SESSION upgrade precedes its result.
Older readers reject format 8 / SESSION 4 before simulating it. Strict upgrades to SESSION 4 require the
same version guard as earlier upgrades; repeated SESSION 4 delay updates carry no new guard.

**Format 7 (1.2.0 integrated).** Format 7 recordings introduced a policy version even when automatic
round skipping is disabled. Its layout matches format 6, but it selects the new deterministic START+SELECT
soft-reset guard. SELECT takes priority when the combined inputs could reach the game's reset chord;
START is removed symmetrically after the ordinary skip decision. Native readers of older formats reject
format 7. The current reader preserves the historical input policy for formats 1–6; it must not apply the
new guard retroactively. Historical absent/all-zero costume blocks also keep their original setup bytes.
Format 7 also assigns bit 2 of the per-match rules word: the fighters' intros skipped by the match rule
(`auto_skip_intro`, docs/NETPLAY.md "Automatic skips"); a playback writes `auto_skip_intro=1` back onto the
fight line. Readers clear the bit in formats 5 and 6 (no released build wrote format 6 or 7 before it).

Format 7 live streams use guarded SESSION 3 from the first session record, with the same payload layout as
SESSION 2. The guard makes older native spectators refuse before unsupported input rules can run.
Legacy SESSION 1/2 keeps the historical reset policy. Strict guarded upgrades 1->2, 1->3 and 2->3 are
accepted; downgrade, same-version guard and unguarded upgrade are rejected. A match keeps the policy it
was recorded with, including after a later stream upgrade or a repeated result update. Build, old/new
replay and live-viewer rejection checks and real pairs with **0 mismatches** remain unexecuted release gates.

**Format 6 (earlier 1.2.0 draft).** Enabled automatic after-round skips set bit 1 of the per-match rules
word and used format 6 / guarded SESSION 2; skip-off recordings used format 5 / SESSION 1. These are
legacy reader paths retained by format 7, rather than the new recording formats.

**Format 5 (1.1.5).** Each match also keeps its rules word (after the costume blocks): bit 0 a training
room's fight (endless health, no round timer, SELECT held to give up), bits 8-15 / 16-23 P1's / P2's
health in percent (the health handicap; 0 = 100); `src/netplay/match_rules.h`, docs/NETPLAY.md "Online
training and the health handicap". The playback hands the game the match's line with `train=1` /
`life=P1|P2` again, so it simulates what the live match did, and FIGHT START checks the rules against the
recording like the fighters and costumes. A format 4 or older file has no rules word: no training, both
at 100 %, as before. The JSON line's match gets `"training"` and `"life"` when it had rules.

**Format 4 (1.1.4).** Two things a playback must do as its live session did, so the file says them:
the select screen's generator seed changes with every match of a session since 1.1.4 (Mokujin's copy
and the random cell draw anew in a rematch, docs/NETPLAY.md "Desync hunt": the select pin), and a
casual session's select grid has Jinpachi and the random cell (docs/DIRECTFIGHT.md "Unlocks"). A
format 3 or older file has neither bit: it plays back with one select seed for the whole session and
the closed grid -- exactly as 1.1.3 recorded it (tests/test_replays.py: a format-3 file reads with
select mix 0, unlocks 0 and the same inputs; a real one: the base build's format-3 recording of a
session with a Mokujin rematch chain, run pair_base, plays back identical on 1.1.4 -- 3 of 3 matches,
every hash and result). The live stream's SESSION record carries the same bits in its flags word.

Size: 2.5-5.5 KB for a match of 1-2 minutes with both players mashing buttons and motion inputs
the whole time (the tests' worst case; see Tested), a few hundred bytes of it the hashes.

## Watching

**Replays** tab: one row per match (date, the two fighters with this player's first, the result
from this player's side, the opponent, rollback or lockstep, rematch). **WATCH** starts the game in
playback mode (also **Watch replay** under the match history of your own profile on the Online tab
(1.1.5): a match there that has a replay on this PC is marked with a play sign. The lobby's history and this PC's
files are matched by the time -- within 15 minutes, the server's clock -- both fighters and, where the replay kept
it, the opponent's name: `replays.for_history`, `lobby/t5lobby/tk_history.py`):

```
T5_NET_MODE=replay  T5_REPLAY_FILE=<file>  T5_REPLAY_MATCH=<k>  T5_REPLAY_RESULT=<verdict.json>
```

The local pad (keyboard or controller, not a player in a replay) steers it:

| Button | Keyboard | What it does |
|---|---|---|
| START | Enter | pause; again: go on |
| SELECT | Tab | end the replay (the game closes) |

The players' own skips are part of the recording: an intro or a round's replay that both players
skipped with START online (1.1.4, NETPLAY.md "Skipping intros and replays online") is skipped on the
same frame in the playback -- the recorded inputs go through the same rule, so the playback stays
identical. The viewer's START only pauses the playback; it cannot skip anything there (that would
make the playback differ from the live match).

Noninteractive playback closes by itself a few seconds after the watched match's KO, and the tab shows the verdict
("identical to the live match (N checks, same result)", or the frame from which it went another way).
`T5_REPLAY_CONTROLS=0` takes the pad away from the playback (tests), `T5_REPLAY_EXIT=0` keeps the
game open after the end.

### Leaving playback cleanly (1.2.0 source review)

SELECT is a viewer command, including before the first fight, during loading, in the fight, during
a pause or a live-data wait, and on character select between fights. It closes the replay process;
the launcher observes that process ending and releases a live watch. It does not send SELECT into
the recorded players' input or attempt to resume an ordinary game with playback already finished.
Explicit SELECT takes precedence over `T5_REPLAY_EXIT=0`.

The source-supported suspect for a SELECT/white-picture report is **the initial character-select
or loading phase before the replay lockstep becomes active**: the old replay controls were called
only when `g_active` was true. SELECT was ignored by the replay controls while it waited for its
first fight; the inactive pad hook supplies neutral input, so this is not evidence of SELECT
triggering a guest mode transition. A separate stuck route existed in live input/sync-point waits, which had no quit
callback, and between fights, where the playback frame could stop advancing while the stream's
END or inactivity timeout was never turned into a process exit. These are control-flow findings;
the source alone cannot establish which route produced a particular white picture.

The exit path now polls the viewer before the active-lockstep gate, shares the quit callback with
live input and sync-point waits, and checks for a finished or timed-out stream while the driver is
waiting for its next fight. A buffered fight is played before an ordinary stream end closes the
game. Finishing playback also closes the live file handle. The existing runtime window-close
callback closes a replay with exit code 0 independently of the guest's playback wait; both exit
paths now log the phase. Window close uses the last cached boundary snapshot and exits directly;
it does not traverse replay data from the runtime thread, so its verdict can be absent or incomplete.
The launcher still releases the watch after observing process death. See
[the 1.2.0 review checklist](AUTOSPECTATE_1.2.0_REVIEW.md) for the phase matrix, window-close checks
and the real-game evidence still required.

### Viewer controls (replay2)

The library combines fighter (either side), opponent, netcode and favourites filters. Favourites
are per match in `.replay-library.json`; the original replay bytes do not change. Watch opens a
control panel with pause/resume, a frame timeline, back/forward 10 seconds, round jumps,
0.25x/0.5x/1x/2x/4x speed, frame step, and Take P1/Take P2. START and SELECT retain their viewer
meanings. Interactive playback parks just after the deciding KO, before result-screen loading, so the viewer can seek; **Stop replay**
requests a clean verdict before a fallback process stop.

A seek restores the closest earlier checkpoint and runs the recorded inputs up to the requested
frame. It parks **before that frame's input**; one frame step executes exactly one input frame.
Checkpoints become due every 300 frames while a loaded match is undecided. The viewer keeps up to
eight compressed checkpoints, or two on Windows with less than 1.5 GiB of available physical
memory at match start. Both policies retain the first checkpoint to reach older intervals by
resimulation. Seeking back may take longer with the smaller cache.
A single compression worker accepts at most one checkpoint at a time. If it is busy when a
checkpoint is due, capture retries at the next stable frame after the worker finishes; checkpoints
are therefore sometimes farther apart than 300 frames. A seek uses only completed checkpoints,
including the earlier fallback while a newer checkpoint is being compressed. A new match clears
the cache and invalidates any old work without waiting for compression. The final catch-up frame
is presented before parking, so seeking refreshes the picture. The timeline starts one frame after the first safe loaded checkpoint: seek into
loading or an earlier match is unavailable. Old files acquire round marks as they are watched;
new recordings also keep their round marks in the header and a validated `.rounds` sidecar.

Taking control replaces the chosen side's input with the local pad. START/SELECT remain viewer
commands. The other side keeps its recorded inputs. Hash and result verification stops from the
first controlled frame, and the verdict has `verified: false`, `unverified_from` and
`identical: false`. Seeking or returning to recorded inputs cannot erase that provenance.
Seeking after a takeover uses original recorded inputs during catch-up, then resumes the selected
local side at the requested frame. This is a local retry, with no network session or ranked result. Altered round transitions use local counters/seeds; the retry can continue beyond the original input length (the recorded side becomes neutral there) and parks at its own match result.

Slow motion holds extra vblank ticks. Fast-forward skips draw/present work on intermediate frames
using the rollback presentation bypass, and displays one frame per speed group. Loading stays
paced normally. This replaces the old attempt that only removed the frame wait and measured
30?44 fps. **New skipped-present speeds have not yet been measured in a real game; the 2x/4x
settings are requested rates, not measured performance claims.**

### Checkpoint cost and threads

The frame boundary drains loaders and geometry workers and holds the GCM pump while copying
guest state. The first checkpoint is a full snapshot. Subsequent captures copy only pages changed
since the preceding capture, plus complete host metadata. A checkpoint dirty-page accumulator
observes every page returned by the rollback write watch before its reset or render/job exclusion.
The boundary also reads the current watch without resetting it, so it cannot steal writes from
the rollback logger. Lockstep owns its checkpoint watch and collects and resets it in one call
before copying. This preserves any writes during the copy for the next checkpoint. Skipped
captures keep the accumulated changes. A failure after resetting forces a full retry.

The viewer worker starts at pad initialization and allocates and touches capture storage before loaded
gameplay. Completed jobs return initialized storage for reuse. Hot full copies use aligned SSE2
streaming stores and one final fence on supported x86 hosts; other hosts use normal copies.
Dirty-page copies use normal stores, and cold growth appends directly without first zero-filling
a complete snapshot. Serialization places guest pages directly after their host prefix, avoiding
another full-memory intermediate copy.

The compression worker owns one full raw baseline. It validates each internal changed-page packet,
applies its pages and host metadata to that baseline, and compresses a complete independent state.
Only those complete compressed states enter the seek index: no delta chains survive into the cache,
so eviction never breaks another entry. A new match, seek/restore, session reset, exclusion-map
change, or failed capture/materialization/packing forces the next capture to be full. A contended
submission keeps one immutable captured packet and its original frame for retry; it does not
recapture or lose dirty history accumulated after that boundary.

Only this stable guest-memory copy and small host-state serialization run on the game thread.
Deflate runs on one BelowNormal worker, outside the frame boundary. Its mailbox holds at most
one capture and one result, and the game thread publishes the result into the bounded index.
Frame-side worker APIs try the mailbox lock and return for a later retry on contention, without
waiting behind a descheduled worker holding it. Clear/stop use atomic tokens.
Match changes invalidate the mailbox generation; a result from the old match is discarded by the
worker and cannot enter the new match's index. Checkpoint deflate polls an atomic cancellation
flag roughly every 16 KiB of input and during checksum/output work, so obsolete work aborts and
releases its temporary buffers instead of finishing the old compression first. The recorder and
capsule compressor retain their original uncancelled quality-8 zlib path. The viewer uses the
portable cancellable quality-5 compressor. In the all-three-slot prototype on the same local
103,329,604-byte start snapshot, quality 5 used 1,531.250 ms calling-thread CPU versus
2,187.500 ms for quality 8 (about 30% less), with compressed size 21,205,757 versus 21,137,457
bytes (about 0.3% more). This is a measured single-input codec comparison, not a universal
frame-time guarantee. See `build/compress-bench/isolated-final/RESULTS.md`; Windows codec
experiments remain unshipped. Evicted entries and a cleared match's cache transfer
ownership to fixed retirement slots on this same worker. A failed try-lock handoff remains owned
in fixed main-thread slots for retry. One just-evicted entry plus the old eight-entry cache bounds
the old states to nine. The cache limit is checked again when the match changes. Pending submission
or queued/active reclamation keeps capture busy,
and the worker frees these buffers outside its mutex, so cache eviction and match changes do not
free large compressed buffers on the game thread. The callback owns its full baseline through
shutdown and join. Normal shutdown requests cancellation and joins outstanding work; process
termination lets the operating system release its private buffers.

Viewer command-file polling, status-file writes and atomic status replacement run on a separate
BelowNormal I/O worker. Its command mailbox holds one command, and its status mailbox keeps
only the newest status. The frame builds a small status at most every 100 ms, with immediate
updates after control operations, and consumes commands without doing filesystem I/O.

The state set is 103.625 MiB before exclusions; fixed exclusions reduce the serialized page
payload to about 98.27 MiB, with live streaming exclusions reducing it further. Up to eight compressed
states, one reusable capture buffer, one full worker baseline, and the compressor's temporary output
are the bounded checkpoint allocations. Thus two full-size raw allocations can remain resident,
even when an individual changed-page capture is small. Retirement moves existing states rather than copying them, and blocks another capture
until reclamation finishes. Seek additionally needs decoded restore storage. Compression size and whole-process
peak memory depend on the match and must be measured, not inferred from these bounds.
Set `T5_REPLAY_PROFILE=1` to log each capture's raw byte count and game-thread copy time, plus
each worker pack's compressed size and deflate time. The measured release/new-program timings
and run artifacts belong in the replay-lag validation report; model tests alone do not establish
the vblank budget.

The released program reproduced a pause exactly every 300 recorded frames on the eight-processor
test machine. The common comparison window is recorded frames 300..3100, excluding initial
loading. The primary profile-OFF comparison contains nine released checkpoint positions and eight
patched periodic captures; the bounded worker postpones due captures while busy. Isolated copy
timers come from a separate instrumented run. These sample counts and workloads differ.

| Metric, median in the common window | Released viewer | Released without viewer | Patched viewer |
|---|---:|---:|---:|
| Game-thread cycle-equivalent CPU at checkpoint positions | 1,262.083 ms | 3.939 ms | 4.908 ms |
| Release-to-flip wall time at checkpoint positions | 1,315.824 ms | 4.244 ms | 5.759 ms |
| Frame interval at checkpoint positions | 1,359.013 ms | 16.514 ms | 17.932 ms |
| Isolated capture copy/serialization | Not isolated | N/A | Not timed (profile OFF) |

Game-thread CPU comes from calibrated cycle-equivalent `PS3_GAME_THREAD_LOG` values, not
GetThreadTimes. Worker codec CPU uses GetThreadTimes; copy and release-to-flip values are wall
timers. Primary timing uses `build/no-profile-timing.json`; the separate isolated-copy evidence
is pinned to `build/after-viewer-acceptance/`. See also `build/baseline-summary.json` and
`build/timing-summary.json`.

Across seven separately instrumented periodic captures, copy time was 0.524..1.244 ms (median 0.693 ms). The first full
copy still took 8.940 ms. In separate functional 0.5x/seek stress, 15 delta copies were
0.498..1.315 ms and eight full/seek-forced copies reached 9.560 ms. Full copies therefore do
not meet an all-few-ms guarantee. Slow worker compression postpones checkpoint availability
rather than accumulating jobs. Command/status frame-side mailbox costs averaged
0.000313/0.004517 ms, with wall maxima 0.3597/1.1719 ms.

A later checkpoint frame had 167.233 ms release-to-flip wall despite 4.370 ms cycle-equivalent
CPU and a 1.244 ms timed copy; adjacent ordinary frames were also slow. Existing timestamps do
not identify the cause of that broader window. Capture diagnostics have synchronous note/flush
work outside the copy timer. See `build/acceptance-3749-forensics.json`. The separate profile-OFF
pass measured eight periodic checkpoints: CPU maximum 5.687 ms, release-to-flip maximum
6.253 ms, interval maximum 18.522 ms, and 8/8 future virtual deadlines met. Its ordinary-frame
release-to-flip p99/max were 8.156/34.773 ms; the largest interval, 98.247 ms, was ordinary.
This comparison does not establish the earlier slow window's cause. Mandatory background
presentation returned `DXGI_STATUS_OCCLUDED`
and no eligible S_OK/display-statistics samples, so these runs do not prove zero visible vblank
misses. Virtual tick checks and low CPU cost are insufficient for that claim.

Whole-process private-memory peaks were 2,065,375,232 bytes (1.924 GiB) for the released regular
viewer, 1,536,778,240 bytes (1.431 GiB) without it, and 1,912,721,408 bytes (1.781 GiB) for the
patched seven-checkpoint full playback. The shorter profile-OFF run reached eight entries and
eviction, with private peak 1,943,764,992 bytes (1.810 GiB) and OS commit 1,963,823,104 bytes.
Eight-entry plus seek stress reached 2,199,552,000 bytes
(2.049 GiB), OS commit 2,199,588,864 and working set 1,933,455,360 bytes. These different cache/
seek workloads do not demonstrate a matched memory reduction. Actual 4-GB hardware was not tested.

The final replay family has 128 tests: 121 pass and seven missing-Tcl GUI skips. The latest six
pure viewer-probe checks are an overlapping rerun, not six additional tests. Saved game proofs:

| Gate | Result and evidence |
|---|---|
| Controls, eight-entry eviction, in-flight seek, busy quit | PASS; 449 hashes/zero mismatches, identical result; origin 224 retained, 524 evicted, busy seek restored complete 224; `build/after-viewer-matrix-final/evidence-summary.json` |
| P1/P2 takeover | PASS; 60 local frames per side; provenance stays unverified from 700 after `control 0`; expected `identical=false`; `build/after-viewer-matrix-final/matrix.json` |
| Rollback and lockstep pairs, two matches each | PASS; both peers zero mismatches and no FIFO stall/resync; `build/qa-rollback-final/pair/report.json`, `build/qa-lockstep-final/pair/report.json` |
| Rollback full playback, both matches | PASS; 69 hashes/zero mismatches, 3/3 sync points, identical; `build/qa-rollback-final/full-viewer/result.json` |
| Lockstep full playback, both matches | PASS; 61 hashes/zero mismatches, 19/19 sync points, identical; `build/qa-lockstep-final/full-viewer-clean/result.json` |
| Independent rollback match-2 capsule controls | PASS; 36 hashes/zero mismatches, identical; seven capsule proofs, restore 2244 before first probe seek, busy quit clean; `build/qa-rollback-final/capsule-match2/result.json` |
| Independent lockstep match-2 capsule controls | PASS; 37 hashes/zero mismatches, identical; seven capsule proofs, restore 2223 before first probe seek, busy quit clean; `build/qa-lockstep-final/capsule-match2/result.json` |

Controls, takeover, pairs and instrumented timing reserved all three heavy slots. The final
lockstep full playback and independent-capsule cases are shared-load functional checks, with
no performance claims; profile-OFF timing reserved all three. Its intentional quit at frame 3310
retained verified=true and 56 hashes/zero mismatches; identical=false is expected for this
partial timing window, not a full-playback verdict. Every run, including intermediate,
failed and superseded runs, is indexed in `build/REPLAY_LAG_REPORT.md` and `build/run-index.json`.
Live first-loaded capsule copies are measured separately under [Cost](#cost).

### Independent match starts

New recordings capture a compressed local start capsule per match as
`<file>.t5replay.startN`. Capture happens at the first drained, loaded frame, rather than inside
FIGHT START's asynchronous loading. The capsule includes the rollback state set, CPU registers,
private RNGs, frame and barrier cursors, skip/training rules, direct-fight state and reader tokens.
The recorder takes ownership of the captured buffer without another full copy under its mutex.
The writer releases raw storage even when publication fails. If two start caches are
already waiting for the disk, the next optional cache is skipped. Input recording continues.
On Windows the recorder checks available physical memory at session start and after each
match-start capture. Below 1.5 GiB, it allocates only at capture time and leaves no replacement
buffer waiting between matches. With more memory a worker prepares the next buffer in advance.
Set `T5_REPLAY_LOW_MEMORY=1` to test the smaller viewer cache and cold recording path.
The launcher and native player limit replay files and inflated payloads to 512 MiB.
The local two-match proof produced approximately 21 to 24 MB per capsule, separate from its 5.8 KB input replay; these caches use substantially more disk than the input file.

Watch enables `T5_REPLAY_CAPSULES=1`: when a matching capsule exists for a selected later match,
the game loads that match's fighters/stage, restores the capsule, and starts there. It checks the
build id, session, setup, bounded decoded size and complete state-page map before applying it.
A missing, corrupt or other-build capsule falls back to the historical session-start path. A
capsule that passes the outer checks but cannot be restored closes with a failure verdict.

The `.t5replay` binary remains format 7. Formats 1?7 retain their original input policy and
session-start playback, including `tools/replay_play.py` without capsule opt-in. Older recordings
have no capsules and still play earlier matches first. Cross-process starts, seeks and all speeds
require the real-game gates in [REPLAY2_HANDOFF.md](REPLAY2_HANDOFF.md) before release.

Capsules contain raw guest state, potentially including names and game data. **They are local
cache files, never report attachments or privacy-safe exports.** When **Keep the players' names
in replays** is off, no start capsules are written: raw memory can retain earlier HUD names.
Those recordings use historical session-start playback; their input files remain anonymous. Export/share the `.t5replay`
file alone. Removing sidecars loses acceleration/round indexing only. Current replay-folder move
and delete helpers operate on `.t5replay` files; remove/move local sidecars separately if needed.

## How the playback works

The playback is netplay's local mode (no socket, no devices) with the file as a perfect peer
(`netplay_core.cpp`, `s.replay`): every input of every frame is known, so nothing is predicted and
the rollback loop never rolls back. Everything else is the live code path:

- **The same netcode.** A rollback session plays back through the rollback loop (its sync point
  rules, the barrier after the boundary's hash, the final hashes), a lockstep session through the
  lockstep (ring resets are sync points there). The file decides (`rb_net.cpp offered_by_env`),
  whatever `T5_RB_MODE` says. The same side: the recorder's slot, so the direct-fight driver's
  "my player's record" checks (select screen live, the pause request) fire at the same frames.
- **The same fights.** Direct fight (process mode) takes each match's line from the file
  (`p1,p2,stage,rounds buttons=b1|b2 [pick=N] [names=]`): the first at the title, the next ones at
  the select screen after each match, like `T5_FIGHT_FILE` lines. A picked match is driven like a
  lobby-picked one (the recorded buttons); `pick=` stays on the line so the lockstep pauses for the
  next select screen where the live one paused. FIGHT START compares the model ids and the stage
  with the recording.
- **The same frame 0.** The session's start is `t5_netplay_start()` at FIGHT START of match 1, as
  live: equal counters, input ring cleared, the generators seeded with the recorded match seed; the
  TLS generator pinned to the recorded session seed while the select mode runs (Mokujin's pick).
- **The same sync points, with the recorded seeds and counters.** The k-th `scene_barrier()` of the
  playback is the k-th recorded sync point. The frame the playback continues at follows the
  recording: arriving earlier than the recording's continuation, it jumps there (as the earlier PC
  of a live pair does); arriving later -- a fresh game loads a fight more slowly than a persistent
  one that has played, so this is the usual case at the end of the first loading -- it keeps its own
  frame number and the recorded frames are looked up that many frames on. Either way the game's
  frame counters (0x106D4D88, 0x1008EB9C, 0x1008F07C, 0x1009442C) are set to the recorded values
  and the generators get the recorded seed: what the game state is after a sync point does not
  depend on how long this PC took to get there. The kind of each sync point is checked.
- **Every recorded hash compared.** At each frame whose recorded hash exists, the playback's hash of
  the same frame (lockstep: the per-frame hash; rollback: the final hash) must be equal; each match's
  result (winner, score, the deciding frame's hash) must be equal. `T5_REPLAY_RESULT` gets the
  verdict:

```json
{"file": "T5R-....t5replay", "watched": 2, "matches_total": 2, "end": "the watched match is over",
 "frames": 4093, "hashes_compared": 69, "hash_mismatches": 0, "first_mismatch": null,
 "sync_points": 3, "sync_points_recorded": 3, "sync_point_problems": 0, "setup_problems": 0,
 "identical": true, "matches": [{"n": 1, "winner": 0, "score": [1, 0], "hash": "a127dd4580ccb38c",
 "recorded_winner": 0, "recorded_hash": "a127dd4580ccb38c", "same": true, ...}]}
```

## Privacy

What a replay never holds: IP addresses, ports, the match key, the lobby's match id, account data.
Player names only as the HUD shows them, and only while **Keep the players' names in replays** is on.
**Report a problem** adds the newest replay (`replay/` in the zip) with every name taken out
(`replays.strip_names`: the JSON's names become `<player>`, the binary's are emptied; the copy still
plays back), the same rule as for the logs. Known replay folder paths in report text are replaced
with `<replays>`, including a saved custom choice that is currently unavailable.

## Cost

The historical numbers below measure input/hash recording only. Start-capsule capture copies
103,329,604 bytes once per match at the first confirmed loaded boundary; that copy is outside
the old per-frame recorder timer. The new local rollback/lockstep pair measurements span
4.462..13.208 ms, including noticeable first-load full-copy work. The buffer moves to the writer
without another full copy under its mutex; compression and writing run there. See
[checkpoint cost and threads](#checkpoint-cost-and-threads) and the live-capture analyses under
`build/qa-rollback-final/` and `build/qa-lockstep-final/`. Other supported PC tiers and visible
frame deadlines remain unmeasured.

Recording reads netplay's rings and the hashes it computes anyway. The inputs go into 4096-frame
chunks that never move: the main thread appends and publishes the frame count, one writer thread
(below-normal priority) reads below that count without a lock; the rest (matches, sync points,
hashes) is small and taken under a mutex. A write is a request to that thread (an event) at each
match's end and again once its after-match frames are in; it compresses and writes the file in 2-8 ms.
Only a session's end writes on the calling thread (the process may end right after). The main
thread's time inside the recording is logged once a minute and at a session's end:

```
replay: recording cost the frame 0.57 us on average, 74.5 us at most, over 3600 frames
```

(final runs pX: 0.57-0.70 us on average, 8.6-172 us at most per frame, the most being a chunk
allocation or the thread being preempted on a PC running 8 games. A first version copied the
session and started a thread at each match's end on the main thread: up to 39 ms once, under load;
that is why it is the writer thread now.) Sync: every match below ran with recording on, with 0
mismatching frames live.

## Tested

Two games on this PC (`tools/fight_flow_test.py`, `tools/pick_flow_test.py`: host and joiner, both
recording into their own folder, muted, minimized, below-normal priority, both players mashing with
motion inputs), then every file played back by `tools/replay_play.py` (the whole session) and compared: every recorded hash (one per 60 frames), every
sync point, each match's FIGHT START setup and result.

| run | netcode | flow | matches (stage) | files |
|---|---|---|---|---|
| t1 | rollback | process mode, a rematch through `T5_FIGHT_FILE` | Jin vs Lili x2 (20) | 2 |
| pR | rollback | persistent, N R R N R N, 2 rounds | Jin vs Lili (27, 20, 33, 25, 31), Steve vs Hwoarang (27) | 6 |
| pL | lockstep | persistent, N R N R, 2 rounds, rematches change fighters through the select screen in lockstep | Marduk vs King (24), Devil Jin vs Mokujin (29), Asuka vs Law (17), Steve vs Hwoarang (27) | 4 |
| pP | rollback | in-game select (picks, the pause at the select screen and the resume), 2 sessions of 2 | Jin vs Lili (22), Kazuya vs Xiaoyu (30), Steve vs Steve mirror (18), Bryan vs Law (27) | 4 |
| pV | rollback | process mode, 3 matches | Asuka vs Law (27), Dragunov vs Lili (34), Kazuya vs Heihachi (29) | 2 |
| pW | lockstep | persistent, N R | Steve vs Hwoarang (27, 30) | 2 |
| pX | rollback | persistent, N R N | Kuma vs Panda (26, 27, 21) | 4 |
| pY | rollback | persistent, N R, 2 rounds | Raven vs Feng (27), Baek vs Armor King (32) | 2 |
| pZ | lockstep | process mode, 2 rounds | Yoshimitsu vs Nina (19), Lee vs Julia (27) | 2 |
| pQ | lockstep | process mode | Wang vs Ganryu (27), Roger Jr. vs Anna (23) | 2 |

Live: 30 matches, every one confirmed by both games with 0 mismatching frames. Recorded: 30 files
(host and joiner each), 4.4-4.7 KB per minute of play with both players mashing (5 KB for a match of
two rounds; 2.8-7 KB per match). Played back with the final build (before the merge with 1.1.2's
main; run final4): **30 of 30 files identical to the live match** -- 3,509 recorded hashes compared, 0
different; 370 sync points, all where the recording had them; 60 of 60 match results the same winner,
score and deciding frame's hash (20 of them on stage 27), as `tools/replay_play.py` prints them:

```
| replay | match | mode | stage | fighters | winner live / replay | final hash live | final hash replay | same |
| T5R-20261019-162607-9ec6.t5replay | 1 | rollback | 27 | Jin vs Lili | 0 / 0 | 073882e52780ad87 | 073882e52780ad87 | True |
| T5R-20261019-162607-9ec6.t5replay | 2 | rollback | 20 | Jin vs Lili | 1 / 1 | f2bc0384c44e2982 | f2bc0384c44e2982 | True |
| T5R-20261019-165122-3dda.t5replay | 2 | lockstep | 29 | Devil Jin vs Mokujin | 1 / 1 | 85b04dc0325081cd | 85b04dc0325081cd | True |
| T5R-20261019-170041-d7bf.t5replay | 2 | lockstep | 27 | Steve vs Hwoarang | 1 / 1 | a5f5ea0a72dca487 | a5f5ea0a72dca487 | True |
| T5R-20261019-170630-a17b.t5replay | 1 | rollback | 18 | Steve vs Steve | 0 / 0 | 800be2bf95d213cb | 800be2bf95d213cb | True |
| T5R-20261019-170630-a17b.t5replay | 2 | rollback | 27 | Bryan vs Law | 1 / 1 | b254c0c1b2640f91 | b254c0c1b2640f91 | True |
... (60 rows)
30 of 30 replays identical to the live match (every recorded hash and result)
```

After the merge with main 7486b0c (1.1.2: series up to 0048) the same check on the merged build,
runs pM1-pM3: rollback persistent with a rematch (Steve vs Hwoarang, 25 and 27), lockstep process mode
(Lili vs Kazuya 31, Jin vs Dragunov 27), in-game picks with the pause and resume (Devil Jin vs Mokujin
20, Asuka vs Xiaoyu 27): 6 matches live with 0 mismatching frames, **6 of 6 files identical** (12 of
12 results, 416 hashes).

Also checked: the viewer's pause (`replay_play.py --press 10:START,15:START`, the second match of t1
watched): "paused at frame 2746", "going on (paused 5.0 s)" in the log, the verdict still identical.
(These runs were made while the playback still had double speed and a fast-forward for the earlier
matches; both were taken out afterwards -- see "No faster pace" -- and the merged build's runs pM1-pM3
played at normal speed.) A file whose names were taken out for a
report plays the same (tests). Bugs the proof runs found and fixed (none of them in the game's
determinism -- the hashes were equal every time): a lockstep playback held a match's result for
netplay's 3-second fallback and lost it when the recording ended sooner; a playback that ran to the
last recorded input -- the inputs are decided the input delay ahead -- went past the last frame the
live game ran and met a sync point the recording could not have (pW, host's file: the file now holds
that last frame, format 2); a lockstep game that wrote its file at the very frame of a result had
not counted that frame yet (pZ, joiner's file: counted before the match watch now, and a playback
never stops before a recorded match's end).

## Limits

- A replay plays back only on the game build that recorded it (the build id is in the file; the tab
  warns when it differs). The same lift, the same patches: the hashes say whether it still matches.
- Offline VS is not recorded (the offline game is not deterministic from a known state: no netplay
  sync points, menus with their own history).
- Only direct-fight sessions (the launcher's way) are replays; netplay from boot through the menus
  (`T5_NET_START=boot`) is not recorded (no match setup to play it from).
- The hash is compared every 60 frames (a difference shows up to 59 frames late; the result's hash
  is compared exactly).
- The playback shows the game's "Unknown" in the HUD when names were not kept.

## Files and variables

| | |
|---|---|
| `T5_REPLAY_DIR` | record online sessions into the Settings replay folder (default: `<native folder>\replays`) |
| `T5_REPLAY_NAMES=0` | leave the players' names out |
| `T5_REPLAY_HASH_EVERY` | hash interval in frames (default 60) |
| `T5_NET_MODE=replay` + `T5_REPLAY_FILE` | play a file back |
| `T5_REPLAY_MATCH=k` | watch match k (0 / unset: the whole session, every match checked) |
| `T5_REPLAY_RESULT` | the verdict (JSON) |
| `T5_REPLAY_CONTROLS`, `T5_REPLAY_EXIT`, `T5_REPLAY_TAIL` | pad control, close at the end, frames shown after the KO (360) |
| `tools/replay_play.py` | play files or folders back, print the table, exit 0 when all are identical; `--press` tests the controls |
| `launcher/replays.py` | read, list, safely move files, strip names; `prune` remains an explicit tool helper |
| `tests/test_replays.py`, `tests/c/replay_test.cpp` | format, both readers and writers against each other, the frame renumbering, the tab, the report |

### Local viewer IPC

`T5_REPLAY_COMMAND` names a local UTF-8 command file, published by atomic replace. The game
consumes/removes one complete command before the launcher sends the next: `pause`, `resume`,
`seek <absolute recorded frame>`, `speed <0.25|0.5|1|2|4>`, `step`, `control <0|1|2>`, `quit`.
`T5_REPLAY_STATUS` is atomically replaced JSON with `frame`, `start`, `end`, `paused`, `speed`,
`control`, `verified`, `unverified_from`, `seeking`, `seekable`, `rounds` and `error`. This IPC is enabled only
for local replay files, never a live spectator stream. `T5_REPLAY_CONTROLS=0` disables pad viewer
commands but permits this IPC for automated tests. `control 0` returns to recorded inputs and
retains the unverified marker. Frame numbers in commands/status are those of the original file.
