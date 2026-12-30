"""Offline checks for disposable worker caches."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/patchwatch/scripts"
sys.path.insert(0, str(SCRIPTS))
import scratch  # noqa: E402


@unittest.skipUnless(os.name == "posix" and scratch.shutil.rmtree.avoids_symlink_attacks,
                     "Requires safe POSIX directory removal")
class ScratchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.enterContext(patch.object(tempfile, "gettempdir", return_value=str(self.parent)))
        self.root = scratch.create()
        self.cache = self.root / "pnpm"
        self.cache.mkdir()
        self.blob = self.cache / "blob"
        self.blob.write_bytes(b"package")
        self.probe = self.enterContext(patch.object(scratch.subprocess, "run"))
        self.probe.return_value.stdout = b"p1\nn/other/file\n"

    def test_preview_and_clean_one_worker(self):
        other = scratch.create()
        report = self.parent / "report.json"
        report.write_text("keep")
        (self.cache / "link").symlink_to(other, target_is_directory=True)
        self.assertEqual(scratch.plan(self.root), [self.cache])
        self.assertTrue(self.blob.exists())
        scratch.clean(self.root)
        self.assertFalse(self.root.exists())
        self.assertTrue(other.is_dir())
        self.assertEqual(report.read_text(), "keep")

    def test_missing_or_copied_marker_and_unsafe_roots(self):
        other = scratch.create()
        (other / scratch.MARKER).write_text(scratch.identity(self.root))
        link = self.parent / ("patchwatch-" + "0" * 32)
        link.symlink_to(self.root)
        for path in (other, link, self.parent, self.root / ".."):
            with self.assertRaises(ValueError):
                scratch.clean(path)
        self.root.chmod(0o755)
        with self.assertRaises(ValueError):
            scratch.clean(self.root)
        self.root.chmod(0o700)
        (self.root / scratch.MARKER).unlink()
        with self.assertRaises(OSError):
            scratch.clean(self.root)
        self.assertTrue(self.blob.exists())

    def test_preflight_refuses_unexpected_entries_before_any_deletion(self):
        for path in (self.root / "report.json", self.cache / ".git",
                     self.cache / "PG_VERSION", self.cache / "evidence"):
            path.touch()
            with self.assertRaises(ValueError):
                scratch.clean(self.root)
            path.unlink()
        (self.root / "uv").symlink_to(self.parent)
        with self.assertRaises(ValueError):
            scratch.clean(self.root)
        self.assertTrue(self.blob.exists())

    def test_uv_empty_boundary_only(self):
        uv = self.root / "uv"
        boundary = uv / "sdists-v10/.git"
        boundary.parent.mkdir(parents=True)
        (uv / "CACHEDIR.TAG").touch()
        boundary.write_text("gitdir: ../repo")
        with self.assertRaises(ValueError):
            scratch.clean(self.root)
        boundary.write_text("")
        scratch.clean(self.root)
        self.assertFalse(self.root.exists())

    def test_open_files_and_failed_checks_leave_files_in_place(self):
        for output in (b"", b"p2\nn" + os.fsencode(self.blob) + b"\n"):
            self.probe.return_value.stdout = output
            with self.assertRaises(ValueError):
                scratch.clean(self.root)
        self.probe.side_effect = subprocess.CalledProcessError(1, ["lsof"])
        with self.assertRaises(subprocess.CalledProcessError):
            scratch.clean(self.root)
        self.assertTrue(self.blob.exists())
