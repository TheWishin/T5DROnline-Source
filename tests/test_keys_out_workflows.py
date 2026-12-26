"""The value-based key check in CI, the release workflow and the preflight (keys-out, 1.2.5).

The guard steps that match names run before the vendored ps3recomp clone exists. The check by value (the key
constants of the pinned ps3recomp, derived at run time by tools/upstream_keys.py) needs that clone, so it runs
right after the prepare step:

- ci.yml: "Guard -- new commits" exports its commit range as GUARD_RANGE; a bash step after the prepare step runs
  the guard with --upstream on the tracked files, fails on an empty GUARD_RANGE and then reads those commits.
  bash matters: the job runs on Windows, where a step without `shell:` is PowerShell and "$GUARD_RANGE" would be
  an unset PowerShell variable (the guard would get an empty range).
- release.yml: the guard with --upstream after its prepare step; the zip scan gets --ps3recomp (--scan-only fails
  without a source of the constants).
- tools/release_preflight.py: steps 3b and 4b with the same commands.

The workflows are read as text (as tests/test_release_tools.py does); the two bash bodies of ci.yml also run
through bash with `python` replaced by a stub, so the empty-range check and the exported range are exercised.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from helpers import load_tool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CI = os.path.join(ROOT, ".github", "workflows", "ci.yml")
RELEASE = os.path.join(ROOT, ".github", "workflows", "release.yml")
PREFLIGHT = os.path.join(ROOT, "tools", "release_preflight.py")

PREPARE = "ps3recomp at the pin + patch series"
CI_RANGE = "Guard -- new commits"
CI_KEYS = "Guard -- upstream key constants (tracked files + new commits)"
REL_KEYS = "Guard -- upstream key constants (tracked files)"
REL_ZIP = "Guard -- the zip (game files, lifted code, keys)"
GUARD_UPSTREAM = "python tools/check_no_game_data.py --upstream deps/ps3recomp"
ZIP_SCAN = ('python tools/package_release.py --scan-only "dist/T5DR-Online-$env:VERSION.zip" '
            '--ps3recomp deps/ps3recomp')


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def job(text, name, next_name=None):
    """The text of one job (`  name:` up to the next job or the end)."""
    body = text.split(f"\n  {name}:\n", 1)[1]
    return body.split(f"\n  {next_name}:\n", 1)[0] if next_name else body


class Step:
    """One `      - ` step of a job: its name, its shell (None = the runner's default), its run body."""

    def __init__(self, text):
        self.text = text
        self.name = None
        self.shell = None
        lines = text.split("\n")
        for ln in lines:
            s = ln.strip()
            if s.startswith("name:") and self.name is None:
                self.name = s[5:].strip()
            elif s.startswith("shell:"):
                self.shell = s[6:].strip()
        self.run = None
        for i, ln in enumerate(lines):
            s = ln.strip()
            if s.startswith("run: |"):
                body = []
                for b in lines[i + 1:]:
                    if b.strip() and not b.startswith(" " * 10):
                        break
                    body.append(b[10:])
                self.run = "\n".join(body).strip("\n") + "\n"
                break
            if s.startswith("run:"):
                self.run = s[4:].strip()
                break


def steps(job_text):
    parts = job_text.split("\n      - ")[1:]
    return [Step(p) for p in parts]


def index(steps_, name):
    names = [s.name for s in steps_]
    return names.index(name) if name in names else -1


def git_bash():
    """Git's bash (the shell GitHub's Windows runner gives `shell: bash`); never WSL's System32 bash."""
    if os.name == "nt":
        git = shutil.which("git")
        if not git:
            return None
        d = os.path.dirname(os.path.realpath(git))      # Git\cmd, Git\bin or Git\mingw64\bin
        for _ in range(3):
            d = os.path.dirname(d)
            for cand in (os.path.join(d, "bin", "bash.exe"), os.path.join(d, "usr", "bin", "bash.exe")):
                if os.path.isfile(cand):
                    return cand
        return None
    return shutil.which("bash")


class CiWorkflow(unittest.TestCase):
    def setUp(self):
        self.steps = steps(job(read(CI), "checks", "lobby"))

    def test_range_step_exports_guard_range(self):
        i = index(self.steps, CI_RANGE)
        self.assertTrue(i >= 0, "ci.yml checks job has the step 'Guard -- new commits'")
        st = self.steps[i]
        self.assertEqual(st.shell, "bash")
        self.assertIn('echo "GUARD_RANGE=$range" >> "$GITHUB_ENV"', st.run)
        self.assertIn('python tools/check_no_game_data.py --history "$range"', st.run)

    def test_value_step_follows_prepare_in_bash(self):
        p, k = index(self.steps, PREPARE), index(self.steps, CI_KEYS)
        self.assertTrue(p >= 0 and k >= 0, "ci.yml checks job has the prepare step and the key-constant step")
        self.assertEqual(k, p + 1, "the key-constant step comes right after the prepare step")
        self.assertTrue(index(self.steps, CI_RANGE) < p, "the range step runs before the prepare step")
        st = self.steps[k]
        self.assertEqual(st.shell, "bash", "under PowerShell \"$GUARD_RANGE\" is an unset PowerShell variable")
        lines = [ln.strip() for ln in st.run.splitlines() if ln.strip()]
        self.assertEqual(lines.pop(0), "set -e", "a failed value guard must stop the step")
        self.assertEqual(lines[0], GUARD_UPSTREAM)
        self.assertTrue(lines[1].startswith('if [ -z "$GUARD_RANGE" ]; then') and lines[1].endswith("exit 1; fi"),
                        lines[1])
        self.assertIn("::error::", lines[1])
        self.assertEqual(lines[2], GUARD_UPSTREAM + ' --history "$GUARD_RANGE"')
        self.assertEqual(len(lines), 3)
        self.assertNotIn("$env:GUARD_RANGE", st.text)

    def test_early_guards_stay_and_nothing_needs_the_clone_before_it_exists(self):
        p = index(self.steps, PREPARE)
        t = index(self.steps, "Guard -- tracked files")
        self.assertTrue(0 <= t < p, "the name guard on the tracked files stays before the prepare step")
        self.assertEqual(self.steps[t].run, "python tools/check_no_game_data.py")
        for st in self.steps[:p]:
            self.assertNotIn("--upstream", st.text, st.name)
            self.assertNotIn("deps/ps3recomp", (st.run or "").replace("--dest deps/ps3recomp", ""), st.name)
        self.assertTrue(index(self.steps, CI_KEYS) < index(self.steps, "Python unit tests"))


class CiBashBodies(unittest.TestCase):
    """The two bash bodies run through bash (as `bash -eo pipefail`, the runner's `shell: bash`), with `python`
    replaced by a function that only records its arguments."""

    @classmethod
    def setUpClass(cls):
        cls.bash = git_bash()
        if not cls.bash:
            raise unittest.SkipTest("no bash (Git for Windows) on this PC")
        st = steps(job(read(CI), "checks", "lobby"))
        cls.range_body = st[index(st, CI_RANGE)].run
        cls.keys_body = st[index(st, CI_KEYS)].run

    def run_body(self, body, env):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "calls.txt")
            gh_env = os.path.join(tmp, "github_env")
            open(gh_env, "w").close()
            script = os.path.join(tmp, "step.sh")
            stub = ('python() { printf "%s\\n" "$*" >> "$CALLS"; '
                    'return "${T5DR_TEST_PYTHON_STATUS:-0}"; }\n')
            with open(script, "w", encoding="utf-8", newline="\n") as f:
                f.write(stub + body)
            e = {k: v for k, v in os.environ.items() if k not in ("GUARD_RANGE",)}
            e.update(env, CALLS=log.replace("\\", "/"), GITHUB_ENV=gh_env.replace("\\", "/"))
            r = subprocess.run([self.bash, "--noprofile", "--norc", "-eo", "pipefail", script.replace("\\", "/")],
                               cwd=ROOT, env=e, capture_output=True, text=True, timeout=60)
            calls = []
            if os.path.exists(log):
                with open(log, encoding="utf-8") as f:
                    calls = f.read().splitlines()
            with open(gh_env, encoding="utf-8") as f:
                exported = f.read().splitlines()
        return r, calls, exported

    def test_range_step_writes_the_range_it_checks(self):
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        r, calls, exported = self.run_body(self.range_body, {"EVENT": "push", "BEFORE": head, "AFTER": head})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(exported, [f"GUARD_RANGE={head}..{head}"])
        self.assertEqual(calls, [f"tools/check_no_game_data.py --history {head}..{head}"])
        r, calls, exported = self.run_body(self.range_body, {"EVENT": "push", "BEFORE": "0" * 40, "AFTER": head})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(exported, [f"GUARD_RANGE={head}"], "a new branch: its whole history")

    def test_key_step_checks_files_then_the_range(self):
        r, calls, _ = self.run_body(self.keys_body, {"GUARD_RANGE": "aaa..bbb"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(calls, ["tools/check_no_game_data.py --upstream deps/ps3recomp",
                                 "tools/check_no_game_data.py --upstream deps/ps3recomp --history aaa..bbb"])

    def test_key_step_fails_on_an_empty_range(self):
        for env in ({"GUARD_RANGE": ""}, {}):
            r, calls, _ = self.run_body(self.keys_body, env)
            self.assertEqual(r.returncode, 1)
            self.assertIn("::error::no commit range", r.stdout)
            self.assertEqual(calls, ["tools/check_no_game_data.py --upstream deps/ps3recomp"],
                             "the history check never runs with an empty range")

    def test_failed_tracked_value_guard_stops_before_history(self):
        r, calls, _ = self.run_body(self.keys_body, {"GUARD_RANGE": "aaa..bbb", "T5DR_TEST_PYTHON_STATUS": "7"})
        self.assertEqual(r.returncode, 7)
        self.assertEqual(calls, ["tools/check_no_game_data.py --upstream deps/ps3recomp"],
                         "a failed guard must not be hidden by a later successful command")


class ReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        self.steps = steps(read(RELEASE).split("\n  publish:", 1)[0])

    def test_value_guard_follows_prepare(self):
        p, k = index(self.steps, PREPARE), index(self.steps, REL_KEYS)
        self.assertTrue(p >= 0 and k >= 0, "release.yml has the prepare step and the key-constant step")
        self.assertEqual(k, p + 1)
        self.assertEqual(self.steps[k].run, GUARD_UPSTREAM)
        t = index(self.steps, "Guard -- tracked files")
        self.assertTrue(0 <= t < p, "the name guard stays before the prepare step")
        for st in self.steps[:p]:
            self.assertNotIn("--upstream", st.text, st.name)

    def test_zip_scan_has_its_clone(self):
        z = index(self.steps, REL_ZIP)
        self.assertTrue(z >= 0, "release.yml has the zip guard step")
        st = self.steps[z]
        self.assertEqual(st.run, ZIP_SCAN)
        self.assertIsNone(st.shell, "PowerShell (the runner's default): the $env:VERSION spelling")
        packs = [i for i, s in enumerate(self.steps) if (s.run or "").startswith("python tools/package_release.py "
                                                                                  "--release")]
        self.assertTrue(packs and max(packs) < z, "the zip guard runs after every package step")
        self.assertTrue(index(self.steps, PREPARE) < z)


class ParseAsYaml(unittest.TestCase):
    def test_both_workflows_parse(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        for path in (CI, RELEASE):
            with open(path, encoding="utf-8") as f:
                doc = yaml.safe_load(f)
            self.assertIn("jobs", doc, path)
        ci = yaml.safe_load(read(CI))["jobs"]["checks"]["steps"]
        names = [s.get("name") for s in ci]
        st = ci[names.index(CI_KEYS)]
        self.assertEqual(st["shell"], "bash")
        self.assertEqual(names.index(CI_KEYS), names.index(PREPARE) + 1)
        rel = yaml.safe_load(read(RELEASE))["jobs"]
        build = next(j for n, j in rel.items() if n != "publish" and any(
            s.get("name") == REL_ZIP for s in j.get("steps", [])))
        names = [s.get("name") for s in build["steps"]]
        self.assertEqual(build["steps"][names.index(REL_ZIP)]["run"].strip(), ZIP_SCAN)
        self.assertEqual(names.index(REL_KEYS), names.index(PREPARE) + 1)


class Preflight(unittest.TestCase):
    def setUp(self):
        self.pf = load_tool("release_preflight")

    def test_3b_commands(self):
        (t1, c1), (t2, c2) = self.pf.upstream_guard_steps("PY", "TREE", "v1.2.4")
        self.assertTrue(t1.startswith("3b.") and t2.startswith("3b."))
        self.assertEqual(c1, ["PY", "tools/check_no_game_data.py", "--upstream", "TREE"])
        self.assertEqual(c2, ["PY", "tools/check_no_game_data.py", "--upstream", "TREE", "--history", "v1.2.4..HEAD"])
        (_, _), (_, c3) = self.pf.upstream_guard_steps("PY", "TREE", "")
        self.assertEqual(c3[-2:], ["--history", "HEAD"], "no tag: the whole history, never an empty range")

    def test_4b_command(self):
        self.assertEqual(self.pf.zip_scan_cmd("PY", "Z.zip", "TREE"),
                         ["PY", "tools/package_release.py", "--scan-only", "Z.zip", "--ps3recomp", "TREE"])
        cmd = self.pf.zip_scan_cmd("PY", "Z.zip", "TREE", "k.keys")
        self.assertEqual(cmd[:6], ["PY", "tools/package_release.py", "--scan-only", "Z.zip", "--ps3recomp", "TREE"])
        self.assertEqual(cmd[6:], ["--keys", os.path.abspath("k.keys")])

    def test_step_order_in_main(self):
        src = read(PREFLIGHT)
        main = src[src.index("def main():"):]
        marks = ['step("3. ps3recomp', "upstream_guard_steps(py, ps3, last)", 'step("4. player zip',
                 'zip_scan_cmd(py, zipf, ps3, a.keys)', 'step("5. zip smoke test']
        pos = [main.find(m) for m in marks]
        self.assertTrue(all(p >= 0 for p in pos), list(zip(marks, pos)))
        self.assertEqual(pos, sorted(pos), "3, 3b, 4, 4b, 5 in this order")
        self.assertTrue(main.index("last = subprocess.run") < pos[1], "3b reads the tag step 2b found")
        doc = src[:src.index('"""', src.index('"""') + 3)]
        self.assertIn("  3b. ", doc)
        self.assertIn("  4b. ", doc)


if __name__ == "__main__":
    unittest.main()
