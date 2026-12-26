"""The fixed lobby CI shards must cover every module, once, including new ones."""
from pathlib import Path
import re
import unittest
from unittest import mock

from helpers import load_tool

ci = load_tool("ci_lobby")


class ShardCoverage(unittest.TestCase):
    def setUp(self):
        self.parts = {"1": ["test_a"], "2": ["test_b"], "3": ["test_c"]}
        self.modules = ["test_a", "test_b", "test_c"]

    def test_repository_manifest_covers_every_module_once(self):
        ci.load_shards()

    def test_workflow_matrix_runs_every_part(self):
        workflow = (ci.ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        lobby = workflow.split("\n  lobby:\n", 1)[1].split("\n  runtime:\n", 1)[0]
        match = re.search(r"(?m)^\s+shard: \[([^\]]+)\]$", lobby)
        self.assertIsNotNone(match, "lobby must declare its fixed shard matrix")
        self.assertEqual(tuple(part.strip() for part in match[1].split(",")), ci.SHARD_IDS)

    def test_unassigned_module_fails(self):
        with self.assertRaisesRegex(ValueError, "unassigned: test_new"):
            ci.validate(self.parts, self.modules + ["test_new"])

    def test_stale_module_fails(self):
        with self.assertRaisesRegex(ValueError, "stale: test_b"):
            ci.validate(self.parts, ["test_a", "test_c"])

    def test_duplicate_within_or_between_parts_fails(self):
        for part in ("1", "2"):
            with self.subTest(part=part):
                parts = {key: list(names) for key, names in self.parts.items()}
                parts[part].append("test_a")
                with self.assertRaisesRegex(ValueError, "duplicate: test_a"):
                    ci.validate(parts, self.modules)

    def test_matrix_keys_and_nonempty_parts_are_required(self):
        with self.assertRaisesRegex(ValueError, "exactly shards"):
            ci.validate({"1": ["test_a"]}, self.modules)
        self.parts["2"] = []
        with self.assertRaisesRegex(ValueError, "nonempty list"):
            ci.validate(self.parts, self.modules)

    def test_all_modules_run_after_failure_through_ci_wrapper(self):
        with mock.patch.object(ci.subprocess, "call", side_effect=[1, 0]) as call:
            self.assertEqual(ci.run_shard(["test_a", "test_b"]), 1)
        self.assertEqual(call.call_count, 2)
        for index, name in enumerate(("test_a", "test_b")):
            args, kwargs = call.call_args_list[index]
            self.assertEqual(Path(args[0][1]).name, "ci_unittest.py")
            self.assertEqual(args[0][2:], ["-v", name])
            self.assertEqual(kwargs["cwd"], ci.TESTS)
