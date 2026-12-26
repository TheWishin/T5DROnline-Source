# Continuous integration

`.github/workflows/ci.yml` runs on `windows-latest`. It uses **no game data**:
no package, no license, no keys, no lifted code. So it cannot boot the game. It
catches the breakage that can be caught without it.

## When it runs (the repository is private)

A private repository has a monthly budget of runner minutes (about 2,000 on the
free plan) and a Windows minute counts double, so the work is in two tiers:

| Job | push | pull request | by hand | Mondays 04:23 UTC (default branch) | Windows elapsed limit / billed cap |
|---|---|---|---|---|---|
| `checks` -- guard + patch series + Python tool tests | yes | no (the push already ran it) | yes | yes | 60 min / 120 min |
| `lobby` -- `lobby/tests` | no | yes | yes | yes | 30 min per part / 180 min total |
| `runtime` -- patched ps3recomp build + native tests | no | yes | yes | yes | 60 min / 120 min |

So a push to a branch gets the cheap job, and a pull request's head commit gets
all three. Concurrency: one run per ref, a newer push cancels the older one
(`concurrency: ci-<ref>`, `cancel-in-progress`). Run the long jobs on any branch
with "Run workflow" (`workflow_dispatch`); `runtime` needs no game data and can
be started from there at any time. The release workflow is separate
([RELEASING.md](RELEASING.md)).

## What runs

The three job types run in parallel; `lobby` expands to three Windows runners.
Run steps default to PowerShell (`pwsh`); Git history/syntax steps explicitly use Bash.

### `checks` -- game-data guard + Python tests (limit 60 min)

| Step | Catches |
|---|---|
| `tools/ci_llvm.ps1` | the shared LLVM version and SHA-256 pin; exports the checked compiler for subsequent steps |
| `tools/check_no_game_data.py` | anything game-derived in the tracked files |
| `... --history <range>` | the same in every commit of the push or PR (a file added and deleted again is still public) |
| `py_compile` on every tracked `.py`/`.pyw` | syntax errors in tools/, tests/, launcher/, lobby/ |
| `tools/prepare_ps3recomp.py` | a patch that no longer applies (named) |
| `tools/check_no_game_data.py --upstream deps/ps3recomp`, then with `--history "$GUARD_RANGE"` (`bash`) | a key constant of the pinned ps3recomp in the tracked files or in the commits the guard step above checked (an empty range fails the step) |
| `tests/ci_unittest.py` discovery plus three layout invocations | every root test, with expensive native layout suites given separate deadlines; every failed test becomes an annotation |

Python tests in `tests/` (stdlib `unittest`, plus `pycryptodome` for unself
and Pillow for the smoke suite's frame checks):

The workflow runs discovery with `--exclude-module test_i18n --exclude-module
test_font_fallback --exclude-module test_layout_lobby_entry`, then runs each
excluded module by name through the same wrapper. The repeatable exclusion
option takes a Python module basename without `.py` and applies only to
discovery; the loader skips those files before importing them as test suites.
Other tests can still import their helpers normally. All tests still
run once. Each invocation retains its own 900-second deadline, and an earlier
failure is retained while later invocations run. The job retains its 60-minute
limit. Running `python tests/ci_unittest.py -v` locally still means one discovery
invocation with one total deadline; use the workflow's PowerShell routing block
to reproduce its batching.

- `test_unself.py` -- `rap_to_rif_key` against an independent reference and a
  fixed vector; a full decrypt of a **synthetic NPDRM SELF** built in the test
  with fake keys (compressed + plain segments, section headers); a wrong
  license is refused.
- `test_make_keys.py` -- `make_keys.py --source` on a fake key vault in
  RPCS3's layout (every name in `make_keys.NAMED`, package keys included);
  output read back by `unself.load_keys`.
- `test_build_game.py` -- pins, the output layout (`--out`, defaults inside
  ignored folders), the code ID, argument parsing and step order, one
  `ERROR:` line and exit 2 on a build error, the `deps` step's commands
  (patches in name order), its vendored-copy check, and with real git a
  developer's checkout prepared again when the patch series changed, `.rap`/`.pkg`
  validation, `PARAM.SFO` parsing, another title or another version refused.
- `test_lift_spu_jobs.py` -- the job fingerprint against the runtime's own
  (see the FNV note below), the job table, guest reads from a synthetic ELF,
  the include rewrite, the registration block, a loud failure on the wrong
  game version.
- `test_run_game.py` -- `game_command()`: paths, environment, overrides.
- `test_check_no_game_data.py` -- the guard catches each kind of game file
  and passes ordinary sources.
- `test_prepare_ps3recomp.py` -- name order, and the failing patch is named.
- `test_padmap_sync.py` -- the launcher's copy of the game's controller presets
  (`lobby/t5lobby/padmap.py`) equals the tables in patch 0009, and no later patch
  edits them.
- `test_smoke.py` -- the game-independent half of `tools/smoke/` (see
  docs/SMOKE.md): log parsing, every check on synthetic runs (crash, hang,
  fps/audio thresholds and the under-load WARN, NIDs, memory, white/frozen
  screens, fighters), known-issue marking, the report and exit codes,
  process selection by parent PID, the HUD/spike heuristics on synthetic
  frames, the runner's missing-exe path.

All fake keys are derived from hashes at run time. No key-shaped value is in
the repository (the guard would flag it).

`lobby/tests/test_tk_tab.py` used to abort the interpreter ("Tcl_AsyncDelete:
async handler deleted by the wrong thread": a worker thread dropped the last
reference to the Online tab). Fixed on branch `ranked`: the tab's worker
threads hold only a queue and the client call, never the tab or a Tk object,
so every lobby module is required again.

Native fixtures use `helpers.NativeTemporaryDirectory` for executable-bearing
scratch folders. A native assertion, compile error or timeout still fails. Only
Windows sharing/access-denied errors during final folder removal become a warning
with the retained TEMP path: antivirus can keep an already-exited image open.
Other cleanup errors still fail. Tests wait for subprocess exit before cleanup;
thread fixtures synchronize with observable readiness/completion instead of
assuming a worker finished during a fixed sleep.

Profile-picture screenshot requests are written to a sibling temporary file,
closed and atomically renamed to `shot.req`. The game can no longer consume an
empty path while the producer is descheduled after opening the request. Each
capture uses a unique subdirectory under `profile-pics/work`, so a scanner-held
file from an earlier capture cannot block copying the next costume save. Old
work is still cleaned up on the next capture where Windows permits deletion.

### `lobby` -- the lobby's own suite

`lobby/tests`, one process per module through the same wrapper, so a module that
kills the interpreter cannot hide the others: server, NAT/relay, Glicko-2, TLS
pinning, ranked play and match integrity, hosting, the launcher's Online tab, the
match driver with the stub game. It starts real servers and clients and waits on
real time windows, which is why it is not in the per-push tier.

The lobby matrix runs `python tools/ci_lobby.py --shard 1` (and `2`, `3`)
in parallel, with `fail-fast: false`. The fixed lists in `tests/lobby_shards.json`
contain all 178 current modules (60 / 59 / 59). Before executing anything,
**every part** compares the entire manifest with `lobby/tests/test_*.py`:
unassigned, duplicate, stale or malformed entries fail. `tests/test_ci_lobby.py`
explicitly adds an unassigned module and requires failure, and checks matrix/list
agreement. New or renamed modules require updating the manifest. Each module
still gets its own `tests/ci_unittest.py -v MODULE` process and 900-second deadline;
failures are retained while the remaining modules run. No module is optional.

Splitting reduces elapsed time, not test work billed. Windows billing is
`2 * (ceil(T1) + ceil(T2) + ceil(T3))` minutes, with each `T` the actual runner
job duration in minutes. Three 11-minute jobs cost 66 billed minutes. Two extra
checkout/Python setup sequences and separate rounding add overhead. The lobby
cap is now `3 * 30 * 2 = 180` billed minutes (previously 60, but that job could
time out before finishing); all job types together have a 420-minute billed
cap on a scheduled run. Actual duration and cost need a real Actions run.

The local server fixture waits for synchronous database construction to finish
before starting its existing 10-second listener-start deadline. File-backed
SQLite schema creation can exceed that deadline under disk contention; treating
it as a failed socket startup also left the previously stopped fixture in the
test's teardown. Construction failures are relayed immediately, and the outer
900-second wrapper still bounds construction. Listener startup keeps its check.

Region boundary tests use an exact synthetic monotonic origin: with a real
clock, `(now + 60) - now` can round below 60 and incorrectly expect a far pair
to become eligible. Matchmaking code and thresholds are unchanged.

### `runtime` -- patched ps3recomp (estimate: 7-11 min cold, 4-5 min with a warm compile cache)

Local builds use `-j 4` and the coordination heavy-run lock.

1. `tools/prepare_ps3recomp.py --dest deps/ps3recomp`: clones
   NoahBPeterson/ps3recomp at the commit `tools/build_game.py` pins and applies
   `patches/ps3recomp/*.patch` in name order. The first patch that does not
   apply fails the job with its name and git's reason. New patches are picked
   up automatically.
2. Both `checks` and `runtime` call `tools/ci_llvm.ps1`, using the one version,
   asset and SHA-256 pin in `tools/fetch_llvm.py`. That script performs the
   checked download/extraction into the stable `build/ci-llvm` path.
   `CLANG_CL`, `CC_CLANG_CL` and `PATH` select it for Python native harnesses,
   CMake, native tests and the stub. `tools/fp_vectors.py` honors explicit
   compiler variables even when a nested vcvars call changes `PATH`. The
   fetched Clang resource tree also retains AddressSanitizer for the native
   fixtures that use it. The image's old Clang can fail the MSVC
   STL's `STL1000` version check. No LLVM install or CMake tree is cached.
   The optional archive cache was omitted: there is no locally verified
   current-Node cache action version, so this adds no new JavaScript action.
   `tools/ci_msvc.ps1` finds x64 Build Tools with `vswhere`, calls `vcvars64.bat`
   and exports the changed environment through `GITHUB_ENV`. This replaces
   `ilammy/msvc-dev-cmd@v1` without guessing an action version and removes that
   action's Node 20 dependency. Verified LLVM goes first again after vcvars
   changes `PATH`. Ninja and CMake remain runner tools. Optional `sccache`
   fingerprints the compiler binary and uses a stable compiler path; a setup
   failure leaves every build check running without the cache.
3. **Release host**: configure exactly like `package_release.py
   --prebuilt-host` (`T5DR_GAME_DLL=ON`, static CRT). It needs no lift.
   Build `ps3recomp_runtime` (every runtime file, including every file a
   patch changes), then `t5dr.exe` + `t5dr.lib` (the patched boot scaffold,
   the HLE NID table, the exports for `t5dr_game.dll`, the link).
4. `PS3RECOMP_BUILD_TESTS=ON`: `sync_stress` and the condition-variable
   tests (ctest). `fiber_switch` is left out: it does not link on Windows at
   the pin, with or without our patches. Patch 0083 gives the two programs
   stand-ins for the hooks our patches call from the sync sources and that
   live in files they do not link (`host_sched_main_wait_begin/end` from 0063,
   `cellSpurs_queue_wait_help/done`, `ppu_fp_thread_init`); before it they did
   not link (the Monday run was red from 0063 on). It touches only
   `tests/sync_stress`, so it changes nothing that is built for players --
   but, like every patch, the code ID (`patch_digest`).
5. `tests/run_ps3recomp_tests.py`: ps3recomp's self-contained native tests,
   compiled straight from source with clang-cl and run. `spu_float` is
   `test_spu_float_neon.c` (patch 0003's SSE4.1 SPU float ops, bit-exact
   against the scalar reference); `spu_mfc_slots` and `spu_lockline_peer`
   link `spu_workload.c` and `spurs_job.c` (patch 0002); plus shufb, SPU
   helpers, numeric semantics, lock-line coherence, RSX texture layout and
   primitives; `spu_int_sse` and `spu_near_float_sse` check patch 0064's x86
   byte permutes and SPU_NEAR_FLOAT ops bit for bit against the code they
   replaced. A test that prints "nothing to compare" fails.
   `tests/shim/pthread.h` gives the POSIX-only ones the four pthread calls
   they use. **`spu_mfc_slots` is our adapted copy of the upstream test**
   (`tests/c/test_spu_mfc_slots_ci.c`, header lists every change): upstream
   starts one spinning worker per MFC slot (128 at the pin) behind a barrier with
   a 10 s deadline, which a 4-vCPU runner cannot meet, so the step used to fail
   after 367 s. The copy runs 2 workers per CPU (8 on the runner; at least 8, at
   most one per slot, `T5_MFC_WORKERS=n` to override, 128 = upstream), yields in
   the barrier, claims the same 4096 contexts, and checks the same things; it
   takes about a second. It was checked against `mfc_for()` with the claim lock
   removed: that fails with 8, 16, 64 and 128 workers pinned to 4 CPUs. Time
   limits: 300 s for each of the two SPU tests (a normal run is under 10 s).
6. **In-exe build** (`T5DR_GAME_DLL=OFF`, what `build_game.py`'s full compile
   does). There is no game lift, so ps3recomp's `tools/make_smoke_elf.py`
   writes a `ppu_recomp.h` for its hand-written "smoke title" and
   `tests/smoke_t5dr.cmake` (passed as `CMAKE_PROJECT_t5dr_INCLUDE`) adds that
   title's C file to `t5dr`. Our `CMakeLists.txt` configures as for the game.
7. The launcher stub `T5DR Online.exe`, compiled as `package_release.py` does.
8. *Informational* (`continue-on-error`): boot the smoke title in the in-exe
   `t5dr` for up to 60 s and require three FIFO flips and `sys_process_exit`.
   This needs a D3D12 device on the runner. The smoke title's guest-thread
   checks (`sys_ppu_thread_create` returns 0) fail on Windows without our
   patches too -- the pin plus only 0001's two Windows build fixes fails them
   the same way -- so they are not required.

## Reading a red run without logs

The job logs need a login, the annotations do not. `tests/ci_unittest.py` and
`tests/run_ps3recomp_tests.py` write what you need to read as `::error`
annotations: each failed unit test (id and the end of its traceback) and a
summary line naming all of them; for a failed native test its FAIL/assert lines,
exit code, time and last output lines; plus one `::notice` with the runner's
CPUs/memory and the timings. GitHub keeps 10 error annotations per step, so
the tools mute the `::error::` lines they print on purpose while tests drive
them into error paths (`[muted] ::error::...` in the log); without that the
real failure was pushed out of the list.

Since 1.1.7 (the push job was red from the 1.1.5 merge on, after 9.5-11 min, with
nothing anyone could read) `tests/ci_unittest.py` also:

- writes each failure's annotation the moment it fails (a later crash cannot lose it);
- prints and flushes every failure, error and failing subtest's full traceback
  immediately, both locally and on GitHub Actions. These log details have no
  eight-failure cap; the separate GitHub error annotations remain capped so the
  summary and process-failure annotation have room. Completed failing runs also
  retain unittest's usual final traceback listing, so those details appear twice;
- prints the time per module at the end, slowest first, and names the slowest in the notice;
- lists why tests were skipped (one `::warning`): a runner that lacks something a
  test needs -- a font, a compiler, a display -- says so;
- runs the tests in a child process: if that one dies (an interpreter abort, an
  access violation, a test ending its own process), an `::error` "unittest
  process died" names the exit code, the test that was running and the modules
  done so far; faulthandler prints the Python stacks into the log.

The parent also enforces a **900-second wall-clock deadline per invocation**,
including discovery, module/class fixtures and interpreter shutdown after the
test summary. Set `T5DR_CI_TIMEOUT` to a positive finite number of seconds, or
pass `--timeout SECONDS` to override it. This is separate from the workflow's
job limit; the lobby job gives each module its own invocation and deadline, and
the root job separates its three expensive layout modules from other discovery
tests. This avoids charging all native layout walks to one 900-second budget.
On timeout, the child dumps every thread's Python stack before the parent
terminates the process tree and returns a failure. The diagnostic names the
last recorded phase or test, including fixture setup/teardown and shutdown.
A timeout stack shows where execution was waiting; it does not establish the
cause of the hang. `--in-process` skips the parent and is explicitly unbounded:
the timeout setting does not apply in that mode.

A Windows exit code such as `0x80000003` reports a process crash, separate from
the wrapper's timeout exit code 124. The last recorded test identifies where the
process stopped; it does not establish which earlier operation caused the
crash. Preserve the earlier immediate tracebacks and any fatal-error thread
stacks as well as the exit message. A `Timeout` block is a snapshot of every
thread's Python stack at that moment, not another test failure traceback.

Found while looking for the 1.1.5 red run (none of it reproduced the red run on
this PC, with 2 CPUs by affinity and `os.cpu_count()` = 2, a fresh user profile,
only pycryptodome + Pillow, a 768 KB desktop heap): the launcher's cut-off walk
(`test_i18n.EveryLanguageRenderTests`) needs its fonts -- with Bahnschrift hidden,
es, fr and pt-BR "cut off" in 1 to 43 places. Since then the launcher draws a stand-in
for a missing face smaller by how much wider it is (`theme.width_factor`), so the walk
judges every PC again; `tests/test_font_fallback.py` runs it with Bahnschrift and Segoe UI
hidden (`python tests/i18n_layout.py --without-font Bahnschrift --without-font "Segoe UI"`).
Native layout matrices dominate the suite's runtime; their cost depends on the
runner's fonts and display environment. They run in separate bounded batches.

From a shell, no token needed:

    curl -s https://api.github.com/repos/TheWishin/T5DROnline/actions/runs?branch=<branch>
    curl -s https://api.github.com/repos/TheWishin/T5DROnline/actions/runs/<run>/jobs
    curl -s https://api.github.com/repos/TheWishin/T5DROnline/check-runs/<job id>/annotations

Things that only go wrong on the runner, found this way: the workspace is on
`D:` and the temp folder on `C:` (`os.path.relpath` raises `ValueError` between
drives: `tools/release_notes.py`); 4 CPUs (a test that needs a CPU per
thread); an English Windows (no localized output to decode). To try a unit test
the way the runner sees it, set `TEMP`/`TMP` to a folder on another drive and
`GITHUB_ACTIONS=true CI=1`.

## The game-data guard

Run it before you commit:

    python tools/check_no_game_data.py                       # staged + tracked files
    python tools/check_no_game_data.py --keys keys/ps3.keys  # also: the real key bytes (local only)
    python tools/check_no_game_data.py --history HEAD        # every commit
    python tools/check_no_game_data.py --upstream deps/ps3recomp [--history A..B]  # also: ps3recomp's key constants

It fails on:

- **paths**: `.pkg .rap .rif .edat .sdat .self .sprx .prx .elf .sfo .pfd .trp
  .at3 .pam .pamf .keys .bin`, `EBOOT.BIN`, `PARAM.SFO`, `ICON0.PNG`/`PIC*.PNG`,
  `T55DATA*`, lifted output (`ppu_recomp*`, `spu_recomp.c/.h`,
  `spu_workloads.c`), anything under `keys/ game/ build/ deps/ _ref/ USRDIR/
  dev_hdd0/ PS3_GAME/ gamedata/ scratch/`;
- **size** over 1 MiB;
- **magic**: ELF, SCE (SELF/SPRX), PKG, NPD (EDAT/SDAT), PSF, PAMF, RIFF, TRP;
- **binary**: anything that is not UTF-8 text;
- **content**: the lifters' "generated" headers, 50+ lifted function names
  (`func_XXXXXXXX`), a `GIT binary patch`, hex runs of 512+ digits, base64 runs
  of 2048+ characters, and a **key name** (`RAP_KEY`, `NP_KLIC_KEY`,
  `NPDRM_xxxx_ERK`, ...) next to a 32+ digit hex value or a 16+ byte list.

The CI copy has no keys file. It looks for key *names* with long values instead.
`--keys` (local) searches for each key's bytes as raw bytes, hex text or a C
byte list, and prints only the key's name, never its value.

Since 1.2.5 CI also searches by value for the key constants of the pinned
ps3recomp (the EDAT / SDAT and package keys of `libs/filesystem/edat.c` and
`tools/pkg_extract.py`). `--upstream DIR` derives them at run time from the
pinned commit of a local clone (`tools/upstream_keys.py`, `git archive` of the
pin into memory: patches cannot change what it reads); they are never stored and
never printed, a finding names only the constant and the file. The step runs
right after "ps3recomp at the pin + patch series", on the tracked files and on
the same commits as "Guard -- new commits". A folder that is no clone of the pin,
a derivation that misses one of the named constants or finds fewer than 10, or
an empty `--history` is exit code 2: a check that cannot run is not a pass. The release workflow searches the
tracked files and the zip the same way (RELEASING.md "What the workflow does").

A file we made that trips a rule (a synthetic fixture, say) goes in `ALLOW`
in the script, with the reason next to it.

## Run it locally

### PowerShell: distinguish test failures from stderr

`unittest` writes its progress and even `OK` to stderr. Windows PowerShell can
display that output as `python.exe : ...` / `NativeCommandError` when a native
command is piped through `2>&1`. That wrapper alone does not mean a test failed:
check the suite's summary and its exit code. Tests of rejected certificates,
conflicting match results and unavailable relays also deliberately log warnings.

For the lobby suite, run the fixed parts from the repository root in three
terminals at the same time (at most three local suite invocations). Give each
terminal its own `OPENRECOMP_HOME`, `APPDATA`, `LOCALAPPDATA`, `TEMP` and `TMP`
inside an ignored build folder before running. The same manifest validation and
per-module bounded wrapper run on Actions:

```powershell
python tools/ci_lobby.py --shard 1
# Other terminals: --shard 2 and --shard 3
```

For the root suite use the workflow's discovery exclusions and three layout
invocations. Run expensive native Tk layout walks serially on a shared local
desktop; the other independent parts can run side by side. Keep the same
deadlines and preserve failed/timeout logs. Save the exit status of
every invocation; a later successful part must not hide a failure.

`OK (skipped=N)` still means the executed tests passed. The wrapper lists the
skip reasons so that missing coverage remains visible. Keep the full traceback
for a `FAIL` or `ERROR`; truncating output can hide the cause.

### Command Prompt and native checks

From a shell with the MSVC environment (`vcvars64.bat`) and LLVM on `PATH`:

    python tools/check_no_game_data.py --keys keys/ps3.keys
    python tests/ci_unittest.py -v
    python tools/ci_lobby.py --shard 1
    rem other terminals: --shard 2 / --shard 3
    python tools/prepare_ps3recomp.py --dest build/<you>/patchcheck --source deps/ps3recomp --replace

    rem release host (no lift needed)
    cmake -S . -B build/<you>/ci-host -G Ninja -DCMAKE_BUILD_TYPE=Release ^
          -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl ^
          -DPS3RECOMP_DIR=<abs>/build/<you>/patchcheck -DT5DR_GAME_DLL=ON ^
          -DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded -DPS3RECOMP_BUILD_TESTS=ON
    cmake --build build/<you>/ci-host --target ps3recomp_runtime t5dr sync_stress test_cond_semantics -j 4
    ctest --test-dir build/<you>/ci-host/ps3recomp -E fiber_switch
    python tests/run_ps3recomp_tests.py --ps3recomp build/<you>/patchcheck --out build/<you>/native-tests

    rem in-exe build against the smoke title
    python build/<you>/patchcheck/tools/make_smoke_elf.py --out build/<you>/smoke/smoke.elf --header build/<you>/smoke/ppu_recomp.h
    cmake -S . -B build/<you>/ci-smoke -G Ninja -DCMAKE_BUILD_TYPE=Release ^
          -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl ^
          -DPS3RECOMP_DIR=<abs>/build/<you>/patchcheck -DRECOMP_DIR=<abs>/build/<you>/smoke ^
          -DCMAKE_PROJECT_t5dr_INCLUDE=<abs>/tests/smoke_t5dr.cmake
    cmake --build build/<you>/ci-smoke --target t5dr -j 4

If other builds share the machine, check `Get-Process clang-cl` first and keep
`-j` low.

## What CI cannot check

Anything that needs the game: decrypting the real EBOOT, lifting it, the SPU
lift, compiling the lift into `t5dr_game.dll` (`tools/build_game_dll.py`),
booting, rendering, audio, frame rate, netplay. Those still need a run on a
PC with the player's package. `tools/package_release.py` (which has its own
no-game-data checks) is not run by this workflow; only the pieces it builds
(the release host, the stub) are. The release workflow
(`.github/workflows/release.yml`, [RELEASING.md](RELEASING.md)) runs it in
full, on version tags and on pushes that change the release tooling.

Also not run: `test_spu_lifted_start.c` (POSIX-only; with shims it links on
Windows but crashes the same way on the unpatched pin), and
`test_gcm_user_command.c` / `test_audio_ring.c` (POSIX-only, and upstream CI
does not run them either). These would cover patches 0001/0002/0007 more
directly on a Linux runner.

## Notes

- **The pin lives in one place**: `tools/build_game.py` (`PS3RECOMP_URL`,
  `PS3RECOMP_BRANCH`, `PS3RECOMP_COMMIT`). `prepare_ps3recomp.py` and the
  tests read it from there.
- **FNV**: ps3recomp's FNV-1a-64 starts from `1469598103934665603`, the
  textbook offset basis (`14695981039346656037`) with the last digit
  dropped. It is used consistently by the runtime and the build tools, so
  `lift_spu_jobs.py` must keep it. A test pins this.
- A new patch: add it as `patches/ps3recomp/NNNN-topic.patch` and run
  `prepare_ps3recomp.py` on a fresh directory before committing.
