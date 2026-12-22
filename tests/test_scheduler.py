"""Private state, safe baseline advancement and offline scheduler behavior."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/patchwatch/scripts"
sys.path.insert(0, str(SCRIPTS))
import scheduled_check as scheduler  # noqa: E402


@unittest.skipUnless(scheduler.fcntl is not None, "requires POSIX locking")
class ScheduledCheck(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        (self.project / "requirements.txt").write_text("demo==1.0.0\n")
        self.state = self.root / "state"
        self.state.mkdir(mode=0o700)
        self.allowlist = self.state / "public-packages"
        self.write_private(self.allowlist, "PyPI demo\n")
        self.baseline = self.state / "last.json"

    def write_private(self, path, text):
        path.write_text(text, encoding="utf-8")
        path.chmod(0o600)

    def report(self, matches=0, **changes):
        return {
            "components": [], "files": [], "review": [], "errors": [],
            "findings": [{"advisory": "EXAMPLE"}] * matches, "osv": "requested",
            "queries": 1, "matches": matches, **changes,
        }

    def mock_scan(self, report, result=0, expect_previous=False):
        def scan(args, **kwargs):
            self.assertEqual(args[:4], [sys.executable, "-I", "-B", str(scheduler.SCRIPT)])
            self.assertEqual(args[4], str(self.project))
            self.assertEqual(args[args.index("--allowlist") + 1], str(self.allowlist))
            self.assertIn("--fail-on-findings", args)
            self.assertEqual(kwargs["cwd"], self.state)
            if expect_previous:
                self.assertEqual(args[args.index("--previous") + 1], str(self.baseline))
            else:
                self.assertNotIn("--previous", args)
            target = Path(args[args.index("--save") + 1])
            self.assertFalse(target.exists())
            self.assertTrue(target.is_relative_to(self.state))
            self.assertEqual(target.parent.stat().st_mode & 0o777, 0o700)
            if report is not None:
                self.write_private(target, json.dumps(report))
            return subprocess.CompletedProcess(args, result)
        return scan

    def test_completed_scans_advance_baseline_and_keep_distinct_reports(self):
        first = self.report()
        with patch.object(scheduler.subprocess, "run", self.mock_scan(first)):
            self.assertEqual(scheduler.run(self.project, self.state), 0)
        self.assertEqual(json.loads(self.baseline.read_text()), first)
        self.assertEqual(self.baseline.stat().st_mode & 0o777, 0o600)
        second = self.report(matches=1, revision="changed")
        with patch.object(scheduler.subprocess, "run", self.mock_scan(second, 1, True)):
            self.assertEqual(scheduler.run(self.project, self.state), 1)
        self.assertEqual(json.loads(self.baseline.read_text()), second)
        reports = list(self.state.glob("scan-*/report.json"))
        self.assertEqual(len(reports), 2)
        self.assertEqual([json.loads(p.read_text()) == first for p in reports].count(True), 1)
        self.assertEqual([json.loads(p.read_text()) == second for p in reports].count(True), 1)

    def test_failed_or_invalid_scans_do_not_replace_baseline(self):
        original = json.dumps(self.report())
        self.write_private(self.baseline, original)
        failures = [
            (self.report(errors=["incomplete"]), 2),
            (self.report(errors=["incomplete"]), 0),
            (self.report(queries=0), 0),
            (self.report(matches=1), 0),
            (None, 0),
            ({}, 0),
        ]
        for report, result in failures:
            with self.subTest(report=report, result=result):
                with patch.object(scheduler.subprocess, "run", self.mock_scan(report, result, True)):
                    with self.assertRaises((ValueError, OSError)):
                        scheduler.run(self.project, self.state)
                self.assertEqual(self.baseline.read_text(), original)

    def test_private_state_and_symlink_paths_are_enforced_before_scan(self):
        inside = self.project / "state"
        inside.mkdir(mode=0o700)
        link = self.root / "linked-state"
        link.symlink_to(self.state, target_is_directory=True)
        for state in (inside, self.project.parent, link, Path("relative")):
            with self.subTest(state=state):
                with patch.object(scheduler.subprocess, "run") as scan:
                    with self.assertRaises(ValueError):
                        scheduler.run(self.project, state)
                    scan.assert_not_called()
        self.state.chmod(0o755)
        with self.assertRaises(ValueError):
            scheduler.run(self.project, self.state)
        self.state.chmod(0o700)
        self.baseline.symlink_to(self.allowlist)
        with self.assertRaises(ValueError):
            scheduler.run(self.project, self.state)
        self.baseline.unlink()
        self.allowlist.chmod(0o644)
        with self.assertRaises(ValueError):
            scheduler.run(self.project, self.state)

    def test_overlapping_run_is_refused_and_existing_baseline_untouched(self):
        self.write_private(self.baseline, json.dumps(self.report()))
        lock_path = self.state / "run.lock"
        self.write_private(lock_path, "")
        with lock_path.open("rb") as lock:
            scheduler.fcntl.flock(lock, scheduler.fcntl.LOCK_EX | scheduler.fcntl.LOCK_NB)
            with patch.object(scheduler.subprocess, "run") as scan:
                with self.assertRaisesRegex(ValueError, "another scan"):
                    scheduler.run(self.project, self.state)
                scan.assert_not_called()
        self.assertEqual(json.loads(self.baseline.read_text()), self.report())

    def test_actual_cli_rejects_zero_query_without_network(self):
        self.write_private(self.allowlist, "PyPI unrelated\n")
        process = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPTS / "scheduled_check.py"),
             "--project", str(self.project), "--state", str(self.state)],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(process.returncode, 2, process.stderr)
        self.assertIn("no eligible package queries", process.stderr)
        self.assertFalse(self.baseline.exists())
        snapshots = list(self.state.glob("scan-*/report.json"))
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(json.loads(snapshots[0].read_text())["queries"], 0)

if __name__ == "__main__":
    unittest.main()
