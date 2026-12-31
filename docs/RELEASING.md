# Making a release

Releases are built and published by GitHub Actions
(`.github/workflows/release.yml`) when a version tag is pushed. Nobody needs a
GitHub token on their PC: the workflow publishes with its own `GITHUB_TOKEN`.
Only the owner's account can start it: the owner, or the owner's own release tooling,
which pushes with the owner's git login.

How the zip is put together, and why, is in [RELEASE.md](RELEASE.md). This page
is the procedure.

## Two repositories (since 2026-10-17)

Like Tekken 6 Native Online:

- **TheWishin/T5DROnline-Dev** (private): all code, history, CI and the release
  workflow. `origin` of every checkout.
- **TheWishin/T5DROnline** (public): only README.md, README.de.md,
  TROUBLESHOOTING.md and LICENSE, in one commit by a neutral author (no
  contributors shown), plus the Releases with the zips.

Never push source to the public repository. Its content is made with
`python tools/make_public_repo.py --out C:/T5DR-public` and committed there as
`T5DR Online <noreply@t5dr-online.invalid>` (a separate clone, remote `public`).
Update it when the player README changes (amend + force-push keeps it at one
commit).

## One-time setup (the owner, in the GitHub web UI)

Only the owner's account (TheWishin) may publish releases: the owner, or the
owner's release tooling, which pushes with the owner's own git login (the owner's
choice, 2026-10-17).

**0. The token that lets the private workflow publish into the public repo.**

1. github.com -> your picture -> **Settings** -> **Developer settings** ->
   **Personal access tokens** -> **Fine-grained tokens** -> **Generate new token**.
2. Name `T5DR release`, Expiration e.g. 1 year, Resource owner `TheWishin`.
3. **Repository access** -> **Only select repositories** -> `TheWishin/T5DROnline`
   (the public one only).
4. **Permissions** -> Repository permissions -> **Contents: Read and write**
   (Metadata: Read-only is added by itself). Nothing else.
5. **Generate token** and copy it (it is shown once).
6. In **T5DROnline-Dev** -> Settings -> Secrets and variables -> Actions ->
   **New repository secret**: name `PUBLIC_RELEASE_TOKEN`, paste, **Add secret**.

Nobody else ever sees the token; the workflow uses it only in the publish job.

**1. Nobody else has write access** to either repository (Settings ->
Collaborators and teams: no one, or only Read).

**2. A tag ruleset -- only the admin creates, moves or deletes release tags.**

Settings -> Rules -> Rulesets -> **New ruleset** -> **New tag ruleset**:

- Ruleset name `release tags`, Enforcement status **Active**.
- **Bypass list** -> **Add bypass** -> **Repository admin** (role), "Always allow".
- **Target tags** -> **Add target** -> **Include by pattern** -> `v*`.
- Rules: tick **Restrict creations**, **Restrict updates**, **Restrict
  deletions** (keep **Block force pushes** ticked).
- **Create**.

**3. The `release` environment -- publishing only from `v*` tags.** It exists
since the first release (GitHub created it then).

Settings -> Environments -> `release`:

- **Deployment branches and tags**: choose **Selected branches and tags** ->
  **Add deployment branch or tag rule** -> Ref type **Tag** -> pattern `v*` ->
  **Add rule**.
- **Required reviewers**: off, so a release can finish without a click
  without a click. Tick it and add `TheWishin` if every publish should wait for
  the owner's approval (then leave **Prevent self-review** off).
- No variables, no wait timer, and one secret only: `T5DR_RELEASE_SIGNING_KEY` (see "Release signature"). **Save protection rules**.

The workflow's owner check (`github.actor` and `github.triggering_actor` must be
the repository owner, for tag pushes and manual runs) is the last guard: a run
started by anyone else stops before it builds anything.

Nothing else is needed: Actions are already enabled (CI runs), and the publish
job asks for `contents: write` itself; the build job only reads.

## Cutting a release (the main session)

1. **Pick the version.** `vMAJOR.MINOR.PATCH`, optionally with a suffix:
   `v0.1.0-preview`, `v0.2.0-rc1`, `v0.2.0`. A suffix makes it a GitHub
   *pre-release*. Never reuse a version number.

2. **Changelog.** In `CHANGELOG.md`, add a section for the version above the
   older entries. Its heading must start with the version:

       ## v0.1.0-preview (2026-10-20)

       First public test build: offline play (Arcade, Versus, ...), no online yet.

       ### Game
       - ...

   Everything up to the next `## ` heading becomes the release notes (`###`
   subsections are kept). The workflow fails within a minute if the section is
   missing or empty. Also update the "No release zip is published yet" line at
   the top of `README.md`. Commit on `main`.

3. **Check locally (recommended).** The key constants of the pinned ps3recomp
   are searched on every run, CI included (derived at run time from a local
   clone of the pin, never stored). The local run also checks against the local
   keys file, which adds the keys of the player-side build, and the game files;
   CI has neither (see "Local build" below). At least:

       python tools/check_no_game_data.py --keys keys/ps3.keys
       python tools/check_no_game_data.py --upstream deps/ps3recomp
       python tools/release_notes.py --version 0.1.0-preview --check

**The order is mandatory (owner, after 1.1.5).** Every step below, in this order, for every release -- a hotfix
too. Never tag on a red or skipped check: not a failed unit test "that is unrelated", not a preflight that ran
`--no-gui`, not CI still running. 1.1.5 reached players because its launcher was never started from the release
zip with a package chosen (the preflight ran the smoke test `--no-gui`) and nobody made the update a player makes
before it was public; it closed 2 s after its start on every PC with a .pkg, also right after the update.

    PREFLIGHT OK (with the GUI checks) -> push main, CI green -> tag -> draft: VirusTotal, publish as PRE-RELEASE
    -> update drills from the last two releases (real package) -> owner marks it latest -> t5lobby-admin release X

4. **Preflight (required):** `python tools/release_preflight.py --version 0.1.0-preview`
   runs what the release workflow runs (changelog, guard, patch series, the zip with
   `--release`, the binary checks, the zip smoke test **with the GUI checks**: the launcher renders every tab and
   `T5DR Online.exe` starts it with a package chosen and it still runs 15 s later, unit tests) on this PC, and last checks
   that the changelog section is ready for players: a date in its heading and no HTML comments
   (placeholders for branches still to merge, notes for the release; the launcher's update offer
   shows the notes as plain text, comments included), and that the release line of README.md and
   docs/README.de.md names the version. Tag only when it prints `PREFLIGHT OK`. (0.1.5-preview's first run failed on the runner at the
   binary check; the preflight finds that in ~4 minutes locally.) Run it at a desktop (not over a
   service session): the GUI checks need one.

   For a local-only gate, reuse a local ps3recomp clone and a complete local keys file:

       python tools/release_preflight.py --version X --llvm <LLVM> --ps3recomp-source <LOCAL_CLONE> --keys <LOCAL_KEYS> --jobs 4 --keep

   Step 6 runs the unit tests with `tests/parallel_unittest.py`: the same tests as `python -m unittest discover -s tests`,
   every module in a process of its own and several at the same time (`--test-jobs N`; default: a third of the
   logical processors, at most 10). The four suites that walk through the launcher's windows
   (`test_layout_lobby_entry`, `test_i18n`, `test_font_fallback`, `test_layout_overlap`) run one at a time beside
   them. Nothing is retried. The run fails when a test fails, when a module's process dies or passes its deadline
   (7200 s per module), and when the number of tests that ran is not the number unittest finds. Tests of a class or
   module that its own setup skips (no compiler on PATH) count as skipped, not as lost; the end of the run names
   them. In one process the tests took more than an hour on a busy PC. CI still runs them one after the other
   (`tests/ci_unittest.py`, [CI.md](CI.md)). Other programs that draw a lot (another launcher's window tests) slow
   the window suites down; let those end first.

   `--keys` also seeds only the private GUI smoke folder, so selecting its stand-in package does not trigger the
   launcher's first package-preview key download. Keys are still scanned out of the release archive: the local
   keys file's keys, and with or without `--keys` the key constants of the pinned ps3recomp (steps 3b and 4b of
   the preflight: the guard with `--upstream` on the index and the commits since the last tag, and
   `package_release.py --scan-only <zip> --ps3recomp <step 3's tree>`). These options
   keep the clean-checkout requirement and every GUI check intact; they do not permit tagging a dirty tree.

5. **Push `main`** and wait for CI to be green -- every job of the push, none skipped or cancelled. Once: the secret `T5DR_RELEASE_SIGNING_KEY` must exist in
   the `release` environment ("Release signature", owner steps), or the run stops before publishing.

6. **Tag and push the tag:**

       git tag -a v0.1.0-preview -m "T5DR Online 0.1.0-preview"
       git push origin v0.1.0-preview

   The tag must point at a commit on `main`. The run (Actions -> Release) must be green, its required
   "Smoke test -- launcher starts with a package chosen" included.

7. **The owner checks it on VirusTotal, then publishes it as a pre-release.** The run builds
   and checks the zip (about 7 minutes) and creates the release in the public repository as a
   **draft** marked **pre-release**: only the owner sees it. The owner downloads the zip from the draft (public
   repository -> Releases -> the draft), uploads it to https://www.virustotal.com, and when it is clean
   (owner's rule, 2026-10-18) clicks **Publish release** with **Set as a pre-release** still ticked. A pre-release
   is public, but no launcher offers it (`/releases/latest` never returns one). If a scanner flags it:
   leave the draft, report the detection names, fix, tag a new version.

8. **Update drills from the last two releases, with a real package** (see "Update drill"), on the owner's PC:

       python tools/update_drill.py --old-zip T5DR-Online-<last>.zip     --tag v<new> --pkg "<the .pkg>" --work D:/drill/a
       python tools/update_drill.py --old-zip T5DR-Online-<one before>.zip --tag v<new> --pkg "<the .pkg>" --work D:/drill/b

   Both must print `UPDATE DRILL PASS` (the drill reads the pre-release by its tag). A FAIL: the release stays a
   pre-release (nobody is offered it); mark it "Do not use" in its notes, fix, release the next version.

9. **The owner marks it latest**: Releases -> the release -> **Edit** -> untick **Set as a pre-release**, tick
   **Set as the latest release** -> **Update release**. Launchers offer it within about an hour. (A suffixed
   version, `-rc1`, stays a pre-release: players get it by hand.)

10. **Tell the lobby**: `t5lobby-admin release <new>` on the central server (launchers of older releases are told to
    update). Only now may players be told it is out. Then check the release page: the zip, the Linux file
    `T5DR-Online-<new>-Linux-x64.tar.gz` (from 1.2.9 on), `SHA256SUMS` and `SHA256SUMS.sig` are attached, the notes are
    right.

**What players' launchers do with it** (`launcher/updater.py`, README "Updating"): at start and from
**Check for updates**, new launchers first ask the shipped default lobby for release metadata in
`welcome.latest_release`. The server caches GitHub's latest published release, only when it matches
the version announced with `t5lobby-admin release <new>`. It refreshes in the background, rather than
spending a GitHub API request for every launcher check. The launcher parses this metadata with the
same rules as a direct GitHub response. An older or unavailable lobby, or one without usable metadata,
falls back to `GET /repos/TheWishin/T5DROnline/releases/latest`, retaining the conditional request and
rate-limit cache. Older launchers continue using GitHub directly; the lobby protocol stays at version 1.
The cache expires after five minutes and failed refreshes leave the lobby metadata unavailable.
`release --clear` clears the lobby announcement and metadata; launchers can still find updates through
GitHub. Servers with `T5L_BUILDS` also return the metadata in the build-rejection reply, allowing an
update check without admitting that build to play. The maintainer must deploy the server changes to
enable the lobby path. That endpoint never returns drafts or pre-releases, so:

- a draft is offered to nobody, nor is a published pre-release (step 7: the workflow makes every draft a
  pre-release); marking it latest (step 9) offers it to everyone within about an hour;
- a suffixed version (`-preview`, `-rc1`) is a GitHub pre-release and is **not** offered by the
  launcher (players get it by hand); only a plain `vX.Y.Z` reaches everyone;
- the launcher needs the two assets exactly as the workflow names them, `T5DR-Online-<version>.zip`
  and `SHA256SUMS` (and, from 1.1.5 on, `SHA256SUMS.sig` signed by the project's key: see
  "Release signature"; an unsigned or wrongly signed release is refused), and refuses a zip whose SHA-256 differs from `SHA256SUMS` or from GitHub's own
  digest; never replace a published zip (release a new version);
- the Linux file (`T5DR-Online-<version>-Linux-x64.tar.gz`, from 1.2.9 on) is the finished, scanned zip packed again by
  `tools/linux/linux_archive.py`: the same files with the same bytes, and `play-on-linux.sh` may be run. It has its own
  line in `SHA256SUMS`. No launcher downloads it: under Proton the launcher updates itself from the zip, like on Windows;
- the release notes' "Code ID" line tells the launcher whether players must build the game once
  after the update (it says so in the offer).

## The macOS package (1.2.6)

`python tools/package_release.py --macos --version X.Y.Z --zip [--out DIR]` writes `T5DR-Online-X.Y.Z-macOS/`, its
zip and `SHA256SUMS-macOS` (never `SHA256SUMS`: that file is the Windows zip's and the release signs it). It is a
source package -- no bundled Python, prebuilt runtime or LLVM -- so it can be made on any OS, Windows CI included; the
player's Mac compiles everything (`build_game.py` `compile_unix`). What differs from the Windows layout:

- `T5DR Online.command` instead of `T5DR Online.exe` / `.cmd`: checks Apple's command line tools, Python 3.10+ with
  Tk and Homebrew's cmake, ninja, glslang, spirv-cross and SDL2 (it names what is missing), sets up `.venv` with
  pycryptodome on the first start and starts the launcher. Executable in the zip (`write_zip`). Not signed: macOS
  asks the player to confirm it once (right-click > Open, README.txt).
- `src/rollback/hook_slots.txt` (the lift's hook slots for the `src/` modules, which a Mac builds itself).
- README.txt starts with the macOS steps; `release.json` has `"platform": "macos"` and `"macos_online"`
  (`--macos-no-online` makes it false). `build_game.mac_package_online()` reads it: the launcher's BUILD GAME passes
  no `--macos-online`, so a package's builds get `"online": true` in their stamp only through it.
- The scans are the same (game files, lifted code, keys) on the folder and on the zip.
- A Mac package never updates itself: `updater.is_release_install()` wants the bundled Python, which it has not.

Online: a Mac build's code ID equals a source build's of the same commit, but not the Windows release's (that hashes
the prebuilt `runtime/t5dr.exe`), and so does its crossplay group. So Macs match each other (exact build ID) and PCs
that built the same commit from source, not Windows release players. Matching those would need the crossplay group to
leave out the runtime binary (or the Mac to declare the release's group) -- only after a Mac-vs-PC match has proven 0
mismatching frames (docs/MACOS_ONLINE_TEST.md); not done.

Checked on the Mac (M5 Pro, macOS 26) for 1.2.6, from the branch's package: the zip scanned clean (861 files, 6.1 MB),
unzipped to a fresh folder with the starter still executable; the starter set up `.venv` (pycryptodome 4.0.0); the
launcher's build command (`build_game.py --out native --pkg --rap`) built the game in 78 s, stamp `online: true`,
`modules: true` and the source build's code ID; a direct fight on stage 19 ran at 59.9 fps; the lobby client registered
and logged in against a local lobby (`T5L_CHAT_FILTER=0`, as Host for friends runs without the term list); the starter
opened the launcher. Not checked: a quarantined download (Gatekeeper's "Open Anyway"), a Mac without Homebrew's
packages (the starter's messages), and an Intel Mac.

## Update drill (tools/update_drill.py)

The update a player makes, for real, from an older release to the new one -- the path 1.1.5 broke (its launcher
closed two seconds after the update, on every PC with a .pkg). It runs on the owner's PC with the real package:

    python tools/update_drill.py --old-zip T5DR-Online-1.1.6.zip --tag v1.1.7 --pkg "D:/game/xxx.pkg" --work D:/drill/116

1. Unpacks the old release's zip into `--work` (an empty folder) and writes the package into its `launcher.json`,
   as a player's launcher has it.
2. The old release's own Python and updater fetch the new release by its tag (`--tag`: also a pre-release),
   check it (size, SHA-256, signature), stage it and start the swap step -- the same calls the launcher's
   "Update now" makes (`prepare_update`, `start_swap`).
3. Waits for the swap step's `result.json` ("done", "undone" or an error; when the new launcher already removed
   the staging folder, the folder's `release.json` decides), then `--alive` seconds (30).
4. **PASS** when the swap step says updated, the folder has the new version and the new launcher still runs.
   It prints the swap step's log and ends the launchers it started.

Other forms:

- `--new-zip T5DR-Online-1.1.7.zip` instead of `--tag`: a local zip (a candidate before the tag, a test build).
  The old updater unpacks and swaps it exactly as after a download; only the download and its checksum and
  signature check are skipped.
- `--close-after 3`: the player closes the new launcher after 3 s (`WM_CLOSE` to its window). PASS when the
  update stayed and no launcher came back. (From 1.1.7 on a launcher confirms the update after 15 s or when
  closed by hand; one that ends by itself before is rolled back.)
- `--expect rollback`: the new release is broken on purpose. PASS when the swap step put the old files back
  and the old launcher runs again.

Checked by hand on 2026-10-27 (from the release zips): 1.1.4 -> 1.1.5 FAIL (the launcher was gone after the
update), 1.1.4 -> 1.1.6 PASS, 1.1.5 -> 1.1.6 PASS; 1.1.4 and 1.1.6 -> a 1.1.7 test build (1.1.6 + this tree's
launcher) PASS, closed by hand after 3 s PASS, and the same build with 1.1.5's crash (SystemExit 2 s after the
start) rolled back to the old version, its launcher running (`--expect rollback` PASS); with 1.1.6's launcher
(confirms after 0.3 s) and the same crash the update was kept (FAIL). `tests/test_update_drill.py` covers the
arguments, the reading of the result and the verdict.

## What the workflow does

Job **build** (`windows-latest`, read-only token):

| step | |
|---|---|
| owner check | tag pushes and manual runs: actor and re-runner must be the owner |
| version | from the tag (`v0.1.0-preview` -> `0.1.0-preview`); refuses other tag shapes and tags not on `main`; a suffix -> pre-release |
| release notes exist | `tools/release_notes.py --check` |
| guard | `tools/check_no_game_data.py` on the tracked files |
| Python | `actions/setup-python` CPython **3.12.10** + `tools/release-requirements.txt` (pycryptodome 4.0.0, hash-checked) -- this interpreter is copied into the zip |
| LLVM | `tools/fetch_llvm.py`: the official **LLVM 23.1.3** `clang+llvm-23.1.3-x86_64-pc-windows-msvc.tar.xz`, SHA-256 checked against the pin |
| MSVC | `ilammy/msvc-dev-cmd` (MSVC + Windows SDK of the runner image), Ninja |
| ps3recomp | `tools/prepare_ps3recomp.py`: the pinned commit + `patches/ps3recomp/*.patch` |
| guard: upstream key constants | `tools/check_no_game_data.py --upstream deps/ps3recomp` on the tracked files: the key constants of the pinned ps3recomp, derived at run time from the clone above (`tools/upstream_keys.py`; never stored or printed). Exit 2 when the clone does not hold the pin or the derivation fails |
| code signing | only when a signing service is set up (see "Code signing"), only for tag runs: `package_release.py --sign-stage prepare`, the service signs `T5DR Online.exe` and `runtime/t5dr.exe`, `--sign-stage finish` installs them. Without the secrets this step is skipped |
| package | `tools/package_release.py --release`: stages everything, builds the runtime host with the pinned clang-cl and `T5DR Online.exe` with MSVC (see "The launcher stub"), self-tests the bundled Python, scans folder and zip, writes `SHA256SUMS` |
| guard on the zip | `package_release.py --scan-only <zip> --ps3recomp deps/ps3recomp` on the zip once more. Every scan of the tool (folder, zip, `--scan-only`, `--sign-stage finish`) searches for the pinned ps3recomp's key constants; without a clone that holds the pin it stops with exit code 1, never skips. The stage never holds ps3recomp's EDAT / SDAT decryptor (`libs/filesystem/edat.c`, `runtime/ppu/sdata_decrypt.h`: patch 0129 builds a stub instead, and the stage fails if either file is missing) nor its job-module scripts |
| smoke test | `tools/smoke_release.py`: unpack into a fresh folder; layout, version stamp, bundled Python with a bare `PATH`, `prereqs.py` finds everything inside the folder, clang-cl version, `t5dr.exe` and the starter import only Windows DLLs, every signature is `Valid` (signed releases). Then, **required**, `T5DR Online.exe` starts the launcher with a package chosen (a stand-in retail `.pkg` header in `launcher.json`) and it still runs 15 s later (`--gui-checks starter`; 1.1.5's closed after 2 s), and, informational only, the launcher renders every tab offscreen (`--gui-checks launcher`: whether the runner paints windows is not known) |
| notes | `tools/release_notes.py`: the CHANGELOG section + download facts (SHA-256, LLVM/Python versions, ps3recomp pin, commit, run link) |
| hand-over | tag runs: zip, `SHA256SUMS`, `RELEASE_NOTES.md` in the Actions cache (`release-files-<run id>`, 10 GB of its own; the private repository's artifact storage filled up at 1.1.5); dry runs: the artifact `T5DR-Online-<version>`, 3 days, only when there is room |

Job **publish** (`ubuntu-latest`, environment `release`, `contents: write`),
only for tag pushes, after approval: owner check again, restore the files from the cache,
`sha256sum -c`, the release signature (`tools/release_sign.py ci`: signs `SHA256SUMS` into
`SHA256SUMS.sig` with the `release` environment's secret, see "Release signature"), then
`gh release create <tag> <zip> <Linux file> SHA256SUMS [SHA256SUMS.sig] --verify-tag --notes-file RELEASE_NOTES.md
[--prerelease]`. It is safe to run twice: an
existing draft or half-published release gets its files and notes; a published
release that already has the *same* zip only gets its notes refreshed; a
published release with a *different* zip is never overwritten (yank it first).

What the zip ships, pinned: LLVM 23.1.3 (clang-cl, lld-link, llvm-profdata, clang's headers),
CPython 3.12.10 with Tcl/Tk 8.6 and pycryptodome 4.0.0, ps3recomp `f17bcd3` +
our patches, and the runtime host built by clang-cl 23.1.3 against the runner
image's MSVC libraries and Windows SDK (static C runtime), and the starter `T5DR Online.exe`
built by the runner's MSVC (`cl.exe`, `link.exe`). To move a pin:
LLVM in `tools/fetch_llvm.py`, Python in `release.yml` (`PYTHON_VERSION`),
pycryptodome in `tools/release-requirements.txt`, ps3recomp in
`tools/build_game.py`. python.org's "embeddable" Python is not used: it has no
tkinter, and the launcher is a tkinter program.

## Dry runs (nothing is published)

- **Actions -> Release -> Run workflow** (owner only), optionally with a
  version to stamp; default `0.0.0-dryrun.<run number>`. Tick **sign** to sign it too (needs the
  signing secrets, see "Code signing"); pick **stub_compiler** to try the other compiler for
  `T5DR Online.exe` (see "The launcher stub").
- **A push to a branch other than `main`** that changes the release tooling
  (`release.yml`, `tools/package_release.py`, `fetch_llvm.py`,
  `release_notes.py`, `smoke_release.py`, `code_signing.py`, `release-requirements.txt`,
  `launcher/stub/`) runs the same build. A push to `main` runs only the CI
  `checks` job. The GUI preflight is still required before pushing `main`.

Both stop after the build (an artifact when the storage has room). A missing CHANGELOG section is only a warning.

## Re-running

- **The build failed** (a download, the runner): Actions -> the run -> **Re-run
  failed jobs** (owner only). Approve again when it reaches publish. A signed release asks for
  the SignPath approval again.
- **Publish failed half-way**: **Re-run failed jobs** re-runs only publish,
  with the same files from the run's cache (same bytes, same checksum), and finishes the release.
- **Rejected, or not approved in time** (GitHub waits 30 days): re-run the
  publish job while the cache entry exists (7 days unused), or push the tag again (below).
- **The code needs a fix and nothing was published yet**: delete the tag,
  fix on `main`, tag again:

      git push origin :refs/tags/v0.1.0-preview
      git tag -d v0.1.0-preview
      # fix, commit, push main, then step 5 again

- **It was published**: do not move the tag. Yank it if needed (below) and
  release the next version (`v0.1.1-preview`, `v0.1.0-preview.2`).

## Yanking a bad release

- **Buggy, but harmless**: Releases -> the release -> **Edit**: put a warning at
  the top of the notes ("Do not use, see v0.1.1-preview"), tick **Set as a
  pre-release**, **Update release**. Links keep working.
- **Must go** (broken zip, wrong files): Releases -> the release -> **Delete**
  (the owner, in the web UI; the main session has no API access). Then remove
  the tag, so no one builds from it by mistake:

      git push origin :refs/tags/v0.1.0-preview
      git tag -d v0.1.0-preview

  Note the withdrawal in `CHANGELOG.md` with the next release. Do not publish
  different bytes under the same version later -- release a new version.
- **Game data in a zip** (the scans exist to make this impossible): delete the
  release at once, as above, and fix the scan so it catches that file before
  anything else.

## The launcher stub: MSVC or clang-cl

A release ships a finished starter (next section). For a new one, `tools/package_release.py --stub-variant current`
builds `T5DR Online.exe` (208 KB). Two compilers can build it:

- **MSVC** (the default): `cl.exe` and `link.exe` with `/O2 /MT /GS /guard:cf` and
  `/DYNAMICBASE /NXCOMPAT /GUARD:CF /RELEASE`, the same icon, version info and manifest.
  This is the file Microsoft's own tools make. Some machine-learning scanners like it better.
- **clang-cl**: the build of 1.0.0. Do not use it for a release: 12 of 70 scanners flag it.

`--stub-compiler clang` (or the environment variable, the repository variable or the workflow input of that name)
switches the compiler of a built variant. It does nothing to the checked file. The zip's `release.json` says what was
used (`stub_compiler`). If MSVC is not found, the build warns and uses clang-cl.

### The checked starter

Since 1.2.7 a release does not build the starter. It ships `launcher/stub/T5DR Online.exe`, one build that no
scanner on VirusTotal flags, and every release ships that same file. A new build is a new, unknown file each time,
and Microsoft's model guesses wrong about many of them, even about an empty program:

| Uploaded on 2026-12-29 | VirusTotal |
|---|---|
| Starter of 1.2.5 (PNG icon, runs a Python from PATH) | 2 of 67: Google, Ikarus "Krypt" (looks packed) |
| Starter of 1.2.6 (the same, and it waits under RecompLauncher) | 3 of 69: also Microsoft "Wacatac.C!ml" |
| **The checked file: icon of bitmaps, only its own Python, nothing to wait for** | **0 of 70** |
| The same with `/Brepro` and version 1.0.0 | 1 of 70: Microsoft |
| `dynamic` | 1 of 69: Microsoft |
| `inprocess` | 2 of 69: Microsoft, Malwarebytes |
| Built with clang-cl | 12 of 70 |
| A program that only shows the message "Hello." | 1 of 70: Microsoft |

`package_release.py` compares the file with its pinned SHA-256 and compares the source, icon, manifest and
properties with the ones it was built from. When one of them changes, the release build stops. `release.json` in the
zip has the file's SHA-256 (`stub_sha256`): `https://www.virustotal.com/gui/file/<stub_sha256>` shows today's result.

To replace the file (only when the starter itself has to change):

1. Change the source, then `python tools/stub_variants.py --out DIR --release-folder <a built release folder>
   --version <this release> --variants current`.
2. Upload `DIR/v0-current.exe` to VirusTotal. Flagged by one model? Report it as a false positive (below), or build
   once more: the build time is part of the file, and the models' guesses change with it.
3. Copy the clean file to `launcher/stub/T5DR Online.exe`, and set `CHECKED_STUB_SHA256` and `CHECKED_STUB_SOURCE`
   (`stub_source()`) in `tools/package_release.py`. `tests/test_av_tools.py` checks all three.

`recomplauncher.json` starts `python/pythonw.exe` with the launcher itself, so RecompLauncher still sees when the
player stops playing.

### Keeping the runtime

The build ID contains a hash of `runtime/t5dr.exe` and `runtime/sse2/t5dr.exe`. Compiled again, even from the same
sources, they are other files: every player would have to run BUILD GAME again and could not play anyone on the release
before. So `package_release.py` compares everything the runtime is compiled from (`CMakeLists.txt`, `src/`, ps3recomp
with our patches) with `KEPT_RUNTIME["inputs"]`. When it is the same, the release gets the four runtime files of the
published release named there, read from its zip on GitHub and checked against their pinned SHA-256. When anything
differs, both runtimes are built as before and the release has a new build ID.

- A local copy of that zip instead of the download: `T5DR_RUNTIME_ZIP=<path>`.
- Build them although nothing changed: `--rebuild-runtime` (a new build ID).
- After a release with a new runtime is published, set `KEPT_RUNTIME` to it: `version`, `url`, `code_id` (its
  `release.json`), the SHA-256 of the four files, and `inputs` =
  `python -c "import sys; sys.path.insert(0, 'tools'); import package_release as p; print(p.runtime_inputs(sys.argv[1]))" <the unzipped release>`.
  From 1.2.8 on also `header_rules: True`: the kept files then have to pass the checks of the next section too (the
  files of 1.2.6 were built before them and are shipped as they were published).

### The runtime programs

`runtime/t5dr.exe` and `runtime/sse2/t5dr.exe` are unsigned programs that every player downloads. Scanners judge
such a file by its header, its resources, its imports and its strings before anything else, so both are built to be
ordinary Windows programs in every point that has a real reason -- nothing is packed, hidden or renamed.
`tools/runtime_pe.py` reads the finished files and names every point that is lost; `package_release.py` runs it on
each runtime it builds and again on the files in the folder it packs; `tests/test_runtime_pe.py` checks the rules.

    python tools/runtime_pe.py runtime/t5dr.exe runtime/sse2/t5dr.exe --version 1.2.8 --guard-cf off

| Point | Up to 1.2.7 | From 1.2.8 | How |
|---|---|---|---|
| Header checksum | 0 | the file's checksum | `/RELEASE` |
| Build time | the moment of the link (two builds of one commit were two files, each with its own build ID) | the time of the commit that is built, the same in both files | `-DT5DR_BUILD_EPOCH` -> lld-link `/TIMESTAMP`; `SOURCE_DATE_EPOCH` wins when set. No `/Brepro`: that writes a hash where a date belongs |
| Version information | the same text in both files | `FileDescription` of the SSE2 file: "T5DR Online game runtime (SSE2 build for processors without SSE4.1)"; company, product, version, original name as before, the same in both | `src/platform/t5dr.rc.in` |
| Manifest | asInvoker, Windows 10/11, per-monitor DPI, UTF-8, long paths | the same (now checked) | `src/platform/t5dr.manifest` + the linker's own |
| ASLR (64-bit, with relocations), no-execute | on | on (now checked) | linker defaults |
| Debug directory | none | none (a PDB name with a folder would fail) | Release build, no `/DEBUG` |
| Sections | the linker's and the static C runtime's (`.fptable`, `_RDATA`, `.ltfsmap`) | the same; no other name, none empty, none writable and executable | checked |
| Imports | `CreateProcessW`, `CreatePipe` | gone | ps3recomp patch 0135 |
| Strings | `ffmpeg ...`, `COMSPEC`, `cmd.exe`, `D:/recomp/tools/rpcs3/dev_flash` | gone | ps3recomp patch 0135 |
| Icon | none (a console program started by the launcher) | none | -- |

What patch 0135 takes out: upstream's `LD_RECORD` developer recording piped frames into an `ffmpeg` it started with
`_popen`, with a command line built from an environment variable. No tool or document of ours uses it; it stays in
the source behind `-DPS3_RECORD_PIPE`. Without `_popen` the C library's process and pipe code is not linked, so
`CreateProcessW` and `CreatePipe` leave the import table. The `/dev_flash` fallback was a folder on the upstream
developer's PC and is now the relative `dev_flash`.

The two runtimes import exactly the same functions (checked; it was so in 1.2.6 too). What is still unusual for a
game, and why it stays -- each is used:

- `VirtualProtect`, `FlushInstructionCache`, `VirtualAlloc` with execute rights: the rollback's entry detours patch
  code of the game DLL the player's PC compiled (`src/rollback/rb_detour.cpp`).
- `GetWriteWatch`, `ResetWriteWatch`, `AddVectoredExceptionHandler`: the rollback's memory snapshots, crash reports.
- `CreateToolhelp32Snapshot`, `Thread32First/Next`, `OpenThread`, `SuspendThread`, `ResumeThread`,
  `GetThreadContext`, `SetThreadContext`: the hang and crash dumps of the game's own threads, the sampling
  profilers, the developer watchpoints. Own process only (no `OpenProcess`, no `WriteProcessMemory`: those would fail
  the check).
- `GetAsyncKeyState`, `GetForegroundWindow`, `GetWindowThreadProcessId`: keyboard play and "is the game in front".
- `BitBlt`, `GetDIBits`, `CreateDIBSection`: text for the system dialogs and the overlay, drawn with GDI.
- `RegGetValueA/W` (read only): the processor's name for the log, Windows' graphics-card preference for the game.
- Strings `8.8.8.8`, `8.8.4.4`, `192.168.1.1`, `255.255.255.0`: stand-in answers of the PS3 network-info calls;
  nothing connects to them. Log texts with "hook" and "inject" (input injection of the direct-fight driver).
- The console subsystem: the game writes its log to standard output, which the launcher reads.

**Control Flow Guard is off** (`-DT5DR_GUARD_CF`, `RUNTIME_GUARD_CF` in `package_release.py`). It works: built with
it, the runtime loads the game DLL, fights, and the detours install (the DLL has no guard table and the relays live in
memory from `VirtualAlloc`; Windows takes both as call targets). But under it the C library's `longjmp` checks the
jump buffer and ends the process (exit code 0xC0000409) on one without a frame -- which is how the SPU halt jump skips
the unwind (patch 0064). Patch 0135 therefore keeps the unwinding jump when Windows enforces the guard, and every
SPURS job, about 400 a fight frame, pays that again: in three paired fights on a busy PC the skinning threads took
7.6-8.6 ms of processor time a frame with it and 6.5-7.8 without. The normal runtime of 1.2.6, built without it, is
clean at all scanners, so the flag is not what the one verdict on the SSE2 file hangs on.

What these points cannot do: the verdict in question is a machine-learning rule of one vendor; nobody outside can say
which bytes it weighs, and the local Defender does not show it (it finds nothing in the 1.2.6 files either). Only a
scan of the published file tells. A signature would help more than any of this (section "Code signing").

Reproducible, as far as it goes: with the same commit, compiler, Windows SDK **and staged folder**
(`--out`), two `package_release.py --prebuilt-host --rebuild-runtime` runs give the same bytes, so the same build ID.
The folder counts because clang puts a hash of the source file's path into the names of types in anonymous
namespaces (`?A0x1234ABCD@`), and the type names of `src/netplay/replay.cpp` (`rp::Frozen`, `InputSource`, `Store`)
and of the `replay_worker` lambdas end up in the file: staged in another folder, 12 such names in `.data` and the
checksum differ, nothing else -- and that is another build ID. The workflow always stages in the same folder. A
build machine with another C runtime version makes other bytes too (the workflow's has a `.ltfsmap` section that
Build Tools 14.44 do not make): the release's files are the workflow's, a local build is its own.

### Variants of the starter for the antivirus tests

`python tools/stub_variants.py --out DIR --release-folder <a built release folder>` builds all variants, tests each,
and writes `DIR/v0-current.exe` ... and `DIR/variants.md` (size, SHA-256, what differs, test results). Upload them to
VirusTotal one by one and compare.

| Variant | What differs from the one above it | Size | What it costs to adopt |
|---|---|---|---|
| `classic` (the default up to 1.2.6) | MSVC, static C runtime, PNG icon, no debug entry, starts `python\pythonw.exe` as a child process, falls back to a `pythonw.exe` on PATH | 124 KB | it is flagged |
| `current` (the checked file is one) | never runs a PATH python, an icon of bitmaps (`launcher/stub/t5dr_bmp.ico`, made by `tools/make_stub_icon.py`) | 208 KB | nothing |
| `plain` | a CodeView debug entry (a PDB name only) | 208 KB | nothing |
| `dynamic` | plain + the dynamic C runtime: it imports `vcruntime140.dll` and the Windows UCRT, like `pythonw.exe` does | 52 KB | `vcruntime140.dll` (Microsoft's, signed) beside the exe in the zip; the smoke test must allow it |
| `inprocess` | plain + no child process: the starter loads `python\python312.dll` and calls `Py_Main`, as `pythonw.exe` does itself. It is then the launcher's process | 147 KB | the launcher process is `T5DR Online.exe`, not `pythonw.exe`: the update busy-check in `launcher/updater.py` and `launcher_processes()` in `tools/smoke_release.py` must look for the starter too; the build needs the import library of the bundled Python (`libs\python312.lib`) |

Use a variant in a release: repository variable `T5DR_STUB_VARIANT` (`current`, `classic`, `plain`, `dynamic`, `inprocess`,
or delete it for `checked`), the **stub_variant** input of a manual run, or `--stub-variant`.
`release.json` records it (`stub_variant`).

What the tests show (Windows 11, all variants): the launcher gets the same Python as under
`pythonw.exe` (`sys.executable` is `python\pythonw.exe`, `sys.prefix` and `sys.path` stay inside
`python\`, a child process and `multiprocessing` start with it, tkinter works); the real launcher renders
all its tabs; a folder with a name like `Tekken Früh Ł東京` and a 200-character folder work. An install
folder of 243 characters (the deepest Windows can start the starter from) fails in every variant, as it did
in 1.0.0: `python\pythonw.exe` inside it is over 259 characters and Windows refuses it.
Not tested here: Windows "N" editions (the starter uses nothing from Media Foundation) and other Windows
versions.

### What a scanner sees in the starter

`python tools/pe_features.py FILE` prints these features (standard library only, reads the file and
changes nothing). The first column is the 1.0.0 starter (clang-cl). `pythonw.exe` is CPython 3.12.10's
own, which is signed.

| Feature | 1.0.0 (clang-cl) | 1.2.6 (MSVC, `classic`) | `pythonw.exe` |
|---|---|---|---|
| Rich header (the MSVC tools that made it) | none | yes | yes |
| Header checksum correct (`/RELEASE`) | no | yes | yes |
| Control Flow Guard | no | yes | no |
| ASLR and high-entropy ASLR | yes | yes | yes |
| Debug directory | none | POGO entry only | CodeView with PDB path, features, POGO |
| Build time | real | real (not `/Brepro`) | real |
| Version info, `OriginalFilename` | `T5DR Online.exe` | `T5DR Online.exe` | `pythonw.exe` |
| Overlay (bytes after the last section) | none | none | none |
| Sections | `.text .rdata .data .pdata .rsrc .reloc` + `.fptable`, `_RDATA` | the same + `.fptable` | `.text .rdata .data .pdata .rsrc .reloc` |
| Entropy of `.rsrc` (8 = random) | 7.7 (PNG icon) | 7.7 | 6.2 |
| Imports | kernel32 (77) + user32 `MessageBoxW` | the same | `python312.dll!Py_Main`, vcruntime, UCRT |
| Signature | none | none | Python Software Foundation |

The starter since 1.2.7 differs from the middle column in one line: the entropy of `.rsrc` is 4.5.

What cannot be fixed on this PC: it has no signature, and up to 1.2.6 the file was new with every release (no
download history). Both are things ML models weigh. Since 1.2.7 the file stays the same, so its history can grow.

What the starter does: it finds its own folder, checks that `python\pythonw.exe` exists (`classic`
otherwise took a `pythonw.exe` from PATH), and starts `pythonw.exe launcher\t5dr_launcher.pyw` as a
child process with the folder as working directory. It hides nothing (no hidden window flag, `pythonw.exe`
is a normal windowed program), makes no network connection, writes no file and changes no setting.
One thing in it looks like a "dropper" to a model: it starts an interpreter with a script path. Up to 1.2.6 it
also had a PATH fallback. Options weighed:

| Option | For | Against |
|---|---|---|
| Child process (default) | Simple. `pythonw.exe` stays the launcher's process, as every tool in the repository expects | The classic chain starter -> interpreter -> script in a behavior log |
| No PATH fallback (the default since 1.2.7) | A release folder always has its own Python. Removes the one path an outside program could take | none |
| Dynamic C runtime (`dynamic`) | Imports and size like `pythonw.exe` | One more file in the zip |
| In the same process (`inprocess`) | No `CreateProcess`. The imports are those of `pythonw.exe` | The process in Task Manager is `T5DR Online.exe`; two small code changes; ties the starter to Python 3.12 |
| `ShellExecute` instead of `CreateProcess` | none | It is the API droppers use. Not built |
| Python script inside the exe | none | A big blob in the exe raises the entropy. Not built |

If the checked file is flagged one day: report it as a false positive first (below).

### Scanning with the local Windows Defender

`python tools/av_local_scan.py <release folder or zip>` lists every program (PE file) in it and scans
each with `MpCmdRun.exe -Scan -ScanType 3 -File <file> -DisableRemediation`. It only reports, changes no
Defender setting and uploads nothing. (Defender itself may ask Microsoft's cloud about a file when the PC's
cloud protection is on.)

Result on 2026-10-18 (Defender engine 1.1.26090.9, signatures from that day): the 1.0.2 test build had
**85 programs** (84 since `tix84.dll` was dropped) and Defender found nothing in any of them, nor in the zip.

| Group | Files | Signed |
|---|---|---|
| Ours: `T5DR Online.exe`, `runtime/t5dr.exe` | 2 | no (until a signing service is set up) |
| Bundled CPython 3.12.10 (`python/`) | 37 (38 with `tix84.dll`, which is unsigned and unused) | yes, by the Python Software Foundation or Microsoft |
| pycryptodome (`python/Lib/site-packages/Crypto`) | 43 `.pyd` | no. Only AES is used |
| LLVM (`toolchain/llvm/bin`: `clang-cl.exe`, `lld-link.exe`, `llvm-profdata.exe`) | 3, 196 MB | no |

VirusTotal opens a zip and shows its members, so every one of these is judged, and so is the zip.
`t5dr_game.dll` is not in the zip. The player's PC builds it from their own game, so VirusTotal never
sees it; the player's own antivirus does.

The control that shows the scan works: the old `T5DR-Online-0.1.8-preview.zip` (with the script
files) is detected by Defender as `Trojan:Win32/Tecabans.STV!cl`, a cloud detection. The 0.1.9, 1.0.0
and 1.0.2 zips are clean. If that name ever shows up for a new zip, report it at
https://www.microsoft.com/wdsi/filesubmission (see "Reporting false positives").

Possible next steps, not done: fewer unsigned programs in the zip (keep only the `.pyd` files AES
needs: far fewer than the 43), and signing (see "Code signing").

## Release signature (what the launcher's self-update trusts)

**Why.** The launcher installs updates by itself. Up to 1.1.4 it checked the zip against `SHA256SUMS` and
GitHub's digest -- but those come from the same release as the zip. Whoever can change the public
repository's releases (a stolen `PUBLIC_RELEASE_TOKEN`, which may write them; a hijacked GitHub login; a
tampered workflow run) could publish a zip with a matching `SHA256SUMS`, and every launcher would offer
it within the hour: code on every player's PC. Windows code signing (below) does not cover this: the
launcher does not check Authenticode, and the zip is mostly scripts.

**What.** An Ed25519 signature over `SHA256SUMS` and the version (`launcher/release_sig.py`; no paid
certificate, standard library only), published as the release file `SHA256SUMS.sig`. The private key
is a secret of the Dev repository's **`release` environment** only: the build job never sees it, and the
`release` environment only runs for `v*` tags. The public key ships in the launcher
(`RELEASE_PUBLIC_KEYS` in `launcher/updater.py`). A launcher that has a key refuses any update without a
valid signature by it -- also an old, genuinely signed release re-published under a newer version.
Launchers up to 1.1.4 have no key: they ignore the extra file and update as before.

**The workflow** (`tools/release_sign.py ci`, publish job, before anything is published):

| `RELEASE_PUBLIC_KEYS` in this release | secret `T5DR_RELEASE_SIGNING_KEY` | result |
|---|---|---|
| empty | missing | not signed (as up to 1.1.4); a notice in the log |
| has a key | present, its public key is in the list | signed: `SHA256SUMS.sig` is uploaded with the zip |
| has a key | missing | **the run stops**: launchers with the key would refuse this release |
| empty, or without the secret's public key | present | **the run stops**: this release's launcher could not check the next update |

### The project's key (made 2026-10-27)

| | |
|---|---|
| public key (in `RELEASE_PUBLIC_KEYS` of `launcher/updater.py` from 1.1.5 on) | `b47cc1692fbdb91cb7e13a98edd56e99ceea307e693a151b05688ca8f9e67425` |
| key id (in the publish log and in `SHA256SUMS.sig`) | `c2acdfbc80f3c4c2` |
| private key (64 hex digits, one line) | only in `C:\T5DROnline\keys\release_signing_private.key` on the owner's PC (the `keys\` folder is git-ignored) |

The private key was never committed, printed or logged. From the release that ships this public key on
(**1.1.5**), a release run without the secret below **stops** at the step "Release signature" (before
anything is published), so add the secret before tagging v1.1.5.

### Owner steps (once, about 5 minutes, on the PC)

1. Check that the file belongs to the key in the launcher (prints the public key and key id only, never
   the private key), in `C:\T5DROnline`:

       python tools\release_sign.py public-key --key-file C:\T5DROnline\keys\release_signing_private.key

   It must print `b47cc169...7425  (key id c2acdfbc80f3c4c2)`, the same key as in `launcher/updater.py`.
2. Copy the private key: `notepad C:\T5DROnline\keys\release_signing_private.key`, click into the one line
   of 64 characters (0-9, a-f), **Ctrl+A**, **Ctrl+C**, close Notepad without saving. Never paste it into a
   chat, an issue, a commit or a log.
3. In the browser: **github.com/TheWishin/T5DROnline-Dev** -> **Settings** -> (left) **Environments** ->
   **release** -> section **Environment secrets** -> **Add environment secret**:
   - **Name**: `T5DR_RELEASE_SIGNING_KEY` (exactly this)
   - **Value**: **Ctrl+V** (the 64 characters; a line break at the end does no harm)
   - **Add secret**.

   An *environment* secret of `release`, not a repository secret (Settings -> Secrets and variables ->
   Actions): only the publish job, which runs in `release` and only for `v*` tags, can read it; the build
   job and pull requests never see it. If **release** is not in the list, do "One-time setup" step 3
   first. GitHub shows the secret's name afterwards, never its value.
4. Keep one offline copy of the private key: paste the same line into your password manager (or save it
   on a USB stick kept in a drawer). Without a copy no future update can be signed with this key (see
   "Losing or changing the key"). Then you may delete the file (`del
   C:\T5DROnline\keys\release_signing_private.key`); the release workflow only needs the secret.
5. Release 1.1.5 as always. The publish job's log says
   `signed SHA256SUMS of 1.1.5 with release key c2acdfbc80f3c4c2`, and the draft has a third file,
   `SHA256SUMS.sig`. Check it before publishing: download `SHA256SUMS` and `SHA256SUMS.sig` from the
   draft into one folder, then in `C:\T5DROnline`

       python tools\release_sign.py verify --version 1.1.5 --sums <folder>\SHA256SUMS --sig <folder>\SHA256SUMS.sig

   must print `good signature by key c2acdfbc80f3c4c2`.

If the run stopped at "Release signature" (secret missing or wrong: the message says which), the zip is
kept in the run's cache: add or fix the secret (step 3) and click **Re-run failed jobs**.

Players on 1.1.4 or older update to 1.1.5 as before (their launcher has no key, so it checks the
SHA-256 sums only); from 1.1.5 on, every update must be signed by this key, or the launcher refuses it
with "not signed with the project's release key" / "failed the signature check" and changes nothing.

**A new key later** (only for "Losing or changing the key"): `python tools\release_sign.py keygen --out
C:\T5DROnline\keys\<new name>.key` (refuses a path inside the repository and never overwrites a file;
prints only the public key), then `python tools\release_sign.py add-public-key <public key>` and commit
`launcher/updater.py`; the secret as in steps 2-4.

### Losing or changing the key

- **Lost** (no copy of the private key): launchers from 1.1.5 on can no longer update themselves. Make a
  new key ("A new key later" above: new public key into the launcher, steps 2-4 for the secret), release, and tell players to
  download that release by hand once.
- **A planned change**: make a new key, add its public key **next to** the old one (`add-public-key`),
  release that version still signed with the **old** key; then replace the secret with the new key,
  remove the old public key from the list, and release the next version (signed with the new key).
- **Leaked**: the same two releases, right away, one after the other (somebody with the old key and a
  way onto the releases could sign updates until players run the second one). Also make a new
  `PUBLIC_RELEASE_TOKEN` (one-time setup, step 0) and check the public repository's releases for files
  you did not upload.
- A stronger option for later: sign on the owner's own PC after the VirusTotal check instead of in the
  workflow (`tools/release_sign.py sign --version X --sums SHA256SUMS --out SHA256SUMS.sig --key-file
  ...`, then upload `SHA256SUMS.sig` to the draft before publishing); then no GitHub secret holds the
  key at all.

## Code signing

Code signing puts a publisher name on our programs. It is **off** today. The release workflow signs
only when the secrets of a signing service exist. Without them it does nothing and the release is
built as before. We prepared two services: SignPath (free for open source) and Azure Artifact Signing
(paid). You need only one.

### What is signed

- `T5DR Online.exe` and `runtime/t5dr.exe`. A DLL that we add next to them later is signed too.
- Not signed, on purpose:
  - `python/`. python.org signs its own files (publisher "Python Software Foundation"), and
    `vcruntime140.dll` is signed by Microsoft. Checked on CPython 3.12.10.
  - `toolchain/llvm/`. LLVM's Windows binaries are **not** signed (checked on 23.1.3). They are not our
    programs, so we do not sign them.
  - pycryptodome's `.pyd` files. They are unsigned too, and not ours.
- `t5dr_game.dll` is built on the player's PC from the player's own game. Nobody can sign it.

### What changes for players

- Windows shows a publisher name on `T5DR Online.exe` (right-click, Properties, Digital Signatures),
  not "Unknown publisher".
- SmartScreen ("Windows protected your PC") is about reputation. Reputation grows with downloads and
  time. A signature does not switch the warning off on the first day.
- Some virus scanners judge unsigned programs by guesswork (machine learning). A signature from a known
  publisher makes a false alarm less likely. It does not rule it out. Keep reporting false positives.
- Publisher name: with SignPath it is "SignPath Foundation" (they are the legal publisher of what they
  sign). With Azure it is the name you validate for the account. For a person that is the name on
  the ID, plus city, state and country.

### How a signed release runs

1. You push the tag as always. The workflow builds the first half: everything is staged and checked.
2. The two programs go to the signing service. SignPath waits for your click (it e-mails you);
   the workflow waits up to 20 minutes for it, so approve at once (the Windows runner waits, and its minutes count double in a private repository). Azure signs at once.
3. The second half installs the signed copies. It checks that each is the built file plus a signature
   that Windows reports as `Valid`, and nothing else changed. If not, the run stops.
4. The zip, the checks, the smoke test and the draft release go on as before. The release notes say
   which files are signed.

Only tag runs are signed. Dry runs (pushes to a branch) are not, so they never wait for you.
To test the setup, use Actions -> Release -> Run workflow and tick **sign**. It never publishes.

### Which one

| | SignPath Foundation | Azure Artifact Signing |
|---|---|---|
| Cost | Free for approved open source projects | Paid Azure subscription (no free or trial one). Basic includes 5,000 signatures a month. The price is on Azure's pricing page (about 10 USD a month at launch). Billed in full every month from the day the account exists |
| Who can get it | An open source project with an OSI license, public source, released, maintained. SignPath decides, no appeal | A person in the USA or Canada, or an organization in the USA, Canada, EU, UK, Australia, New Zealand, Japan, South Korea, Singapore, Switzerland, Norway or Israel |
| Wait | Review by SignPath (days to weeks, not stated) | Identity check: 1 to 20 business days |
| Publisher shown | SignPath Foundation | The validated name |
| Each release | You approve it in SignPath's web page | Automatic |
| Their rules | Code signing policy page, team roles listed, MFA on GitHub and SignPath, build from the repository | Keep the secret safe; the certificate lasts 3 days, so the workflow timestamps |

The text for the SignPath application is ready in [SIGNING_APPLICATION.md](SIGNING_APPLICATION.md).
SignPath is the first choice: free, and the publisher is not you. Azure is the plan B if SignPath says no.

### A. SignPath Foundation: your steps

1. Read [SIGNING_APPLICATION.md](SIGNING_APPLICATION.md). Check the list "Before you apply".
2. Apply at https://signpath.org/apply with the text from that page.
3. Wait for SignPath's e-mail. Turn on two-factor login (MFA) for your SignPath and GitHub accounts.
4. In SignPath, make the **artifact configuration** (it can be the project's default one) from this XML.
   It signs exactly the two programs:

       <artifact-configuration xmlns="http://signpath.io/artifact-configuration/v1">
         <zip-file>
           <pe-file-set>
             <include path="T5DR Online.exe"/>
             <include path="runtime/t5dr.exe"/>
             <for-each>
               <authenticode-sign/>
             </for-each>
           </pe-file-set>
         </zip-file>
       </artifact-configuration>

   A DLL added later needs one more `<include path="runtime/name.dll"/>` line.
5. In SignPath, make an API token for a user who may submit signing requests for the project's
   signing policy. Copy it.
6. Install the SignPath GitHub app on the repository where releases are built, if SignPath asks for it
   (github.com/apps/signpath). Follow the setup mail from SignPath for the policy file in the repository.
7. GitHub -> the repository -> Settings -> Secrets and variables -> Actions:
   - **Secret** `SIGNPATH_API_TOKEN`: the token.
   - **Variables** `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_SIGNING_POLICY_SLUG`,
     and, if the configuration from step 4 is not the default one, `SIGNPATH_ARTIFACT_CONFIGURATION_SLUG`.
   (A variable may also be a secret. The workflow takes either.)
8. Test: Actions -> Release -> Run workflow -> tick **sign**. Approve the request in SignPath.
9. Add the code signing policy and the credit line from SIGNING_APPLICATION.md to the public README
   (SignPath's terms ask for it).

If SignPath's policy forbids re-runs of signed builds (`disallow_reruns`), "Re-run failed jobs"
(see "Re-running") will not be signed. Push a fresh tag instead.

### B. Azure Artifact Signing: your steps

(Microsoft renamed "Trusted Signing" to "Artifact Signing". Older guides use the old name.)

1. Check that you qualify (table above). For a person: you must live in the USA or Canada.
2. Make a paid Azure subscription (pay-as-you-go). In it, register the resource provider
   `Microsoft.CodeSigning`.
3. Azure portal -> **Artifact Signing Accounts** -> Create. Pick a region and the **Basic** plan.
4. In the account: **Identity validations** -> New -> Public. A person uses the Verified ID check
   (government ID and the Microsoft Authenticator app). Wait for **Completed**.
5. **Certificate profiles** -> Create -> **Public Trust**, with that identity.
6. Microsoft Entra -> App registrations -> New. Add a client secret. Give this app the role
   **Artifact Signing Certificate Profile Signer** on the account (Access control).
7. GitHub -> the repository -> Settings -> Secrets and variables -> Actions:
   - **Secrets** `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`.
   - `ARTIFACT_SIGNING_ENDPOINT`: the regional address, for example `https://weu.codesigning.azure.net`
     (West Europe) or `https://eus.codesigning.azure.net` (East US). It must be the region of the account.
   - `ARTIFACT_SIGNING_ACCOUNT`: the account name. `ARTIFACT_SIGNING_PROFILE`: the profile name.
   (These three may be variables or secrets.)
8. Test: Actions -> Release -> Run workflow -> tick **sign**.
9. Put the client secret's end date in your calendar. When it runs out, signing stops (the workflow
   then fails and says so).

### Switching and checking

- Both set up: SignPath is used. The repository variable `SIGNING_PROVIDER` (`signpath`, `azure`
  or `none`) overrides this. `none` turns signing off for all runs.
- Half set up (a token, but no organization ID, for example): the run stops and names what is missing,
  so a release is never made unsigned by mistake.
- Check a downloaded zip: unpack it, then
  `python tools/code_signing.py verify "T5DR Online.exe" runtime/t5dr.exe` (from a checkout), or
  right-click the file -> Properties -> Digital Signatures. `release.json` in the zip lists the
  signed files.
- Local test without a service: `tools/package_release.py --sign-stage prepare`, sign
  `dist/to-sign/*` yourself, then `--sign-stage finish --signed-dir DIR`. `--accept-untrusted-signature`
  allows a self-signed test certificate.

## Reporting false positives

A scanner on VirusTotal that flags our zip or `T5DR Online.exe` is usually guessing: names like
"Suspicious", "Gen", "ML.Score" mean a machine-learning model, not a known virus. The vendors fix such
cases after a report, often within days. Report each one.

**What to send each vendor**

1. The file: `T5DR Online.exe` (123 KB, small enough for every form). The zip is 90 MB, which most
   forms refuse. Give the zip as a link, and its SHA-256 from `SHA256SUMS`. A draft release is not
   visible to vendors, so use the released zip, or a download link you control.
2. The VirusTotal link of the scan, and the detection name the vendor showed.
3. The text. `tools/fp_pack.py` writes one file per vendor below, with the sizes and SHA-256 of
   your files, the vendor's own detection name, where to send it and what to attach. It sends nothing:

       python tools/fp_pack.py --zip dist/T5DR-Online-1.0.2.zip --exe "dist/T5DR-Online-1.0.2/T5DR Online.exe" ^
           --release-url https://github.com/TheWishin/T5DROnline/releases/tag/v1.0.2 --vt-url <VirusTotal link> ^
           --out build/fp-pack --detection Trapmine=Suspicious.low.ml.score --detection Webroot=Win.Trojan.Gen

   The body of every report reads like this (the file facts are filled in):

       this is a false positive report for an open source program.
       Program: T5DR Online.exe (123,904 bytes), SHA-256 <hash>. Archive: T5DR-Online-1.0.2.zip, SHA-256 <hash>.
       Detection: <name>. VirusTotal: <link>. Release: <link>. Source: https://github.com/TheWishin/T5DROnline-Source (MIT).
       What it is: T5DR Online is an open source Windows port of a PlayStation 3 fighting game, with online
       play. "T5DR Online.exe" is a small starter (about 120 KB, built with Microsoft Visual C++ from
       launcher/stub/t5dr_stub.c). It has one job: start python\pythonw.exe with launcher\t5dr_launcher.pyw from
       its own folder. The starter makes no network connection, writes no file and changes no setting. The zip
       holds the launcher (Python and tkinter, a private CPython), the game runtime runtime\t5dr.exe, an LLVM
       compiler, and no game files. Online play connects to a lobby server the player chooses; the launcher
       can ask GitHub for newer releases. Please check the file and remove the detection.

**Where** (the e-mail addresses and forms are from VirusTotal's own list of false-positive contacts,
https://docs.virustotal.com/docs/false-positive-contacts, and the vendors' pages; look there if one fails)

| Scanner | Where |
|---|---|
| Webroot | The vendor form https://www.webroot.com/us/en/business/support/vendor-dispute-contact-us. Or upload the file at https://snup.webrootcloudav.com/SkyStoreFileUploader/upload.aspx and choose the reason "False Positive detection". (VirusTotal also lists https://support.threatintel.opentext.com/tools/change-request.php, which Webroot uses for web addresses.) |
| Trapmine | E-mail fp@trapmine.com |
| Symantec | https://symsubmit.symantec.com -> **Clean software incorrectly detected**. Upload the file or give a link. Add your e-mail; the tracking number goes there. |
| Bkav | E-mail fpreport@bkav.com (or bkav@bkav.com) |
| SecureAge | https://www.secureage.com/support/report-false-positive (put the file in a ZIP first). Or https://www.secureage.com/contact-us. Help: docs@secureage.com |
| Microsoft Defender | https://www.microsoft.com/wdsi/filesubmission: choose "Software developer", upload the exe, say that you believe the file is clean. Use it when Defender (not VirusTotal) shows a detection such as `Trojan:Win32/Tecabans.STV!cl`. |
| Bitdefender | E-mail virus_submission@bitdefender.com, or the form https://www.bitdefender.com/consumer/support/answer/29358/ (business form: https://www.bitdefender.com/business/support/en/77211-343057-submitting-sample-files-and-websites-for-analysis.html). Choose **False positive**. Put big files in a ZIP. |

Bitdefender's engine is also inside ALYac, Arcabit, Emsisoft, G Data and VIPRE. When Bitdefender
removes its detection, those usually follow. If one still flags after a week, report to it too:

| Scanner | Where |
|---|---|
| ALYac | E-mail esrc@estsecurity.com |
| Arcabit | E-mail vt.fp@arcabit.pl |
| Emsisoft | E-mail submit@emsisoft.com or fp@emsisoft.com, or https://www.emsisoft.com/en/support/contact/ |
| G Data | https://www.gdata.de/help/en/general/GeneralInformation/submitFileAppURL/ |
| VIPRE | https://helpdesk.vipre.com/hc/en-us/requests/new |

After a vendor answers, open the VirusTotal page of the zip and press **Reanalyze**. Vendors update
their detections on their own schedule. Do not publish the release while a scanner still flags it
(the owner's rule); fix, report, and scan again.

## The zip trim

`tools/package_release.py` stages the release folder, runs its build and copy steps, and then takes out the
files that no launcher, BUILD GAME, update or game run reads (`trim_stage`, right after `add_docs`). What leaves
and how much, rule by rule: [RELEASE.md](RELEASE.md#the-release-zip), "Left out by the trim step".

**Where the rules live** (all in `tools/package_release.py`, block `# ---- the trim`):

- `trim_reason(rel, rules=TRIM_RULES)` names the rule that removes a path, or `None`. Everything else (the trim
  step, the packaging check, the smoke checks, the tests) asks it, so there is one definition of "what leaves".
- `TRIM_RULES` holds the rules that can be switched off: `ps3-tests`, `ps3-tools`, `tk-demos`, `clang-foreign`.
- `TRIM_ALWAYS` holds `ps3-jobmods`, which matches whatever `rules` says and is never switched off.
- The lists the rules read: `PS3_TOOLS_KEEP` (the 15 ps3recomp tools that ship), `PS3_TESTS_KEEP` (the 2 files
  below a `tests` folder that ship), `PS3_JOBMODS`, `CLANG_FOREIGN_DIRS`, `CLANG_FOREIGN_FILES`, and
  `TOOL_IMPORTS_OK` (what a kept tool may import besides the standard library and its neighbours: `Crypto`).
- `trim_stage` refuses a folder without `deps/ps3recomp/.t5dr-vendored.json` or with a `.git` folder, so it
  never deletes from a checkout.

**Three guards** keep the keep list complete when the patch series changes:

1. `tests/test_zip_trim.py`, group 3 (`ImportClosure`): on a patched ps3recomp tree (`PS3RECOMP_DIR`, else
   `deps/ps3recomp`) the import closure of the tools our build names (`tools/build_game.py`,
   `tools/lift_spu_jobs.py`, `tools/build_game_dll.py`, `CMakeLists.txt`) must equal `PS3_TOOLS_KEEP`, and the
   kept tools must import nothing the folder lacks. CI prepares `deps/ps3recomp` and sets `PS3RECOMP_DIR`
   before the unit tests; `tools/release_preflight.py` step 6 sets it to step 3's tree. Without a tree the
   group is skipped with a message.
2. `check_trimmed` at packaging time (in `check_stage`, so also in the `--sign-stage finish` half): the run
   fails on a staged file that still has a trim reason, a missing `PS3_TOOLS_KEEP` / `PS3_TESTS_KEEP` file,
   or a kept tool that imports a module the zip does not ship.
3. `tools/smoke_release.py` on the unpacked zip (preflight step 5, the release workflow):
   `layout: build inputs`, `layout: nothing the trim removes`, `layout: build tools import only what ships`.

**A guard fails after a patch added an import to a build tool** (the message names the tool and the module):

- The module is another file of `deps/ps3recomp/tools/`: add its name to `PS3_TOOLS_KEEP` (it must ship, or
  the tool stops with an ImportError on a player's PC), then run `tests/test_zip_trim.py` with
  `PS3RECOMP_DIR` set to a tree prepared with the new series. Correct the count in RELEASE.md ("only the 15
  files the build uses") and `test_keep_lists_have_the_designed_size`.
- A new tool our build runs (a new name in one of the four files above) is found the same way: add it too.
- A third-party module: it goes into `TOOL_IMPORTS_OK` only if the zip ships it (as pycryptodome's
  `Crypto`); otherwise the patch must not need it.
- "kept but not needed" (group 3): a tool fell out of the closure; take it out of `PS3_TOOLS_KEEP`.

**Dropping a rule** (when a build or a check from a trimmed zip fails and there is no time to find out why):
delete the rule's id from `TRIM_RULES` (one line). `trim_stage`, `check_trimmed` and the smoke checks follow,
because they ask `trim_reason`. `ps3-jobmods` is not in `TRIM_RULES`, so no step below brings its two scripts
back.

| What failed | Drop |
|---|---|
| a compile, on a missing header | `clang-foreign` |
| the lift or SPU step, a kept tool that does not import, an import gap, lifted sources that differ from an untrimmed build | `ps3-tools` |
| the smoke GUI check or a tkinter check, naming Tk files | `tk-demos` |
| packaging or a build, on a `tests/` path | `ps3-tests` |
| no build from a trimmed folder could be run before the release | all but `tk-demos` (`TRIM_RULES = ("tk-demos",)`) |
| anything unclear | all (`TRIM_RULES = ()`) |

In the same commit: take the rule's line out of RELEASE.md "Left out by the trim step" and out of the
CHANGELOG. `tests/test_zip_trim.py` was written with all four rules in force, and several of its tests expect
every rule's sample paths to leave under the default rules (with `clang-foreign` dropped:
`test_each_rule_takes_its_files`, `test_trim_leftovers`, `test_trim_removes_files_and_empty_folders`; with
`TRIM_RULES = ()` more): change them to the rules in force and run the module before the commit.

**What proves what.** `tools/update_drill.py` proves the update: the old launcher's updater swaps the
top-level folders whole (`PROGRAM_ITEMS`), so the removed files are gone afterwards. It never runs BUILD GAME,
so it does not prove that a player can still build from the trimmed zip. That takes its own run: unpack the
candidate zip into an empty folder and run its own `python\python.exe tools\build_game.py --out
<folder>\native --pkg <pkg> --rap <rap>`; it must end with `built ... t5dr_game.dll`, and the `code_id` in
`native\build\t5dr_build.json` must equal the one in the zip's `release.json`.

## Local build

The same commands the workflow runs; output under your own folder. Use
`--jobs` when other builds share the PC.

    python tools/fetch_llvm.py --dest build/<you>/llvm          (or --llvm "C:\Program Files\LLVM" if it is 23.1.3)
    python tools/prepare_ps3recomp.py --dest build/<you>/ps3recomp
    python tools/package_release.py --release --version 0.1.0-preview --llvm build/<you>/llvm ^
        --ps3recomp build/<you>/ps3recomp --out build/<you>/dist --jobs 8 ^
        --keys keys/ps3.keys --game-dir build/recomp --game-dir build/spu --game-dir game
    python tools/smoke_release.py build/<you>/dist/T5DR-Online-0.1.0-preview.zip --version 0.1.0-preview
    python tools/release_notes.py --version 0.1.0-preview ^
        --release-json build/<you>/dist/T5DR-Online-0.1.0-preview/release.json ^
        --sums build/<you>/dist/SHA256SUMS

`--keys` and `--game-dir` add two checks CI cannot do (it has neither keys
nor game files): no key bytes of the local keys file anywhere, and no file
byte-identical to a game file. The key constants of the pinned ps3recomp are
searched on every run without an option (from `--ps3recomp` when it is a local
clone of the pin, else `deps/ps3recomp`, else the clone the stage prepares);
the scan line names how many: `(10 upstream key constants searched; local keys
file: searched | not present)`. The smoke test's GUI part opens the launcher window for a few seconds;
`--no-gui` skips it.
