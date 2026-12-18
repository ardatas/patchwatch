"""Private reports, incremental reviews and compatibility of compact views."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/patchwatch/scripts"
sys.path.insert(0, str(SCRIPTS))
import patchwatch as pw  # noqa: E402


class ReviewViews(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name)
        self.project = self.state / "project"
        self.project.mkdir()
        (self.project / "requirements.txt").write_text("example==1.0.0\n")
        self.snapshot = self.state / "first.json"

    def cli(self, *args, status=0):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", SCRIPTS / "patchwatch.py", *args],
            text=True,
            capture_output=True,
            cwd=self.state,
            timeout=10,
        )
        self.assertEqual(proc.returncode, status, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def advisory(self, modified="2025-01-01", count=1, **options):
        def fetch(endpoint, data=None):
            if data:
                self.assertEqual(len(data["queries"]), 1)
                return {"results": [{"vulns": [{"id": f"EX-{i}"} for i in range(count)]}]}
            return {
                "modified": modified,
                "aliases": ["CVE-EXAMPLE"],
                "summary": "untrusted\n# heading",
                "references": [{"type": "FIX", "url": "https://example.org/fix"}],
                "database_specific": {"severity": "HIGH"},
            }

        result = pw.audit(self.project, True, fetch=fetch, **options)
        self.snapshot.write_text(json.dumps(result))
        return result

    def test_summary_retains_full_report_and_legacy_formats(self):
        original = json.loads(self.cli(self.project))
        summary = self.cli(self.project, "--save", self.snapshot)
        self.assertNotIn("example", summary)
        self.assertIn("No package queries", summary)
        saved = json.loads(self.snapshot.read_text())
        original.pop("scanned_at")
        saved.pop("scanned_at")
        self.assertEqual(original, saved)
        if os.name == "posix":
            self.assertEqual(self.snapshot.stat().st_mode & 0o777, 0o600)
        (self.project / "requirements.txt").unlink()
        for option in ("inventory", "gaps"):
            view = self.cli("--read", self.snapshot, "--view", option)
            self.assertIn("example 1.0.0", view)
            self.assertIn("requirements.txt", view)
        self.assertIn("## Inventory", self.cli("--read", self.snapshot, "--markdown"))
        self.assertEqual(self.cli("--read", self.snapshot), summary)

    def test_snapshot_safety_and_offline_only(self):
        self.cli(self.project, "--save", self.project / "unsafe.json", status=2)
        self.cli(self.project, "--save", self.snapshot)
        data = self.snapshot.read_bytes()
        self.cli(self.project, "--previous", self.snapshot, "--save", self.snapshot, status=2)
        self.assertEqual(data, self.snapshot.read_bytes())
        self.cli("--read", self.snapshot, "--osv", status=2)
        self.cli("--read", self.snapshot, "--view", "changes", status=2)
        self.cli("--read", self.snapshot, "--finding", "PW-0", status=2)
        self.snapshot.write_text("{}")
        self.cli("--read", self.snapshot, status=2)

    def test_upgrading_a_legacy_snapshot_only_flags_material_differences(self):
        old = self.advisory(count=2)
        for a in old["components"][0]["advisories"]:
            del a["modified"]
        old["components"][0]["advisories"][1]["severity"] = "Low"
        current = self.advisory(count=2, previous=old)
        self.assertEqual(
            current["changes"]["changed_matches"], [("PyPI", "example", "1.0.0", "EX-1")]
        )

    def test_modified_advisory_and_evidence_prompt_a_review(self):
        original = self.advisory()
        revised = self.advisory("2025-03-01", previous=original)
        self.assertEqual(revised["changes"]["new_matches"], [])
        self.assertEqual(len(revised["changes"]["changed_matches"]), 1)
        self.assertIn("EX-0", self.cli("--read", self.snapshot))
        observed = [
            {
                "name": "example",
                "ecosystem": "PyPI",
                "version": "1.0.0",
                "environment": "prod",
                "source": "SBOM",
            }
        ]
        exposed = self.advisory("2025-03-01", previous=revised, observed=observed)
        self.assertEqual(len(exposed["changes"]["changed_matches"]), 1)
        identifier = original["findings"][0]["finding_id"]
        evidence = json.loads(self.cli("--read", self.snapshot, "--finding", identifier))
        self.assertEqual(evidence["references"], ["https://example.org/fix"])
        self.assertEqual(evidence["aliases"], ["CVE-EXAMPLE"])
        self.assertEqual(len(evidence["evidence"]), 2)
        self.assertEqual(evidence["modified"], "2025-03-01")

    def test_unchanged_matches_still_available_and_fail_ci(self):
        first = self.advisory(count=13)
        summary = self.cli("--read", self.snapshot)
        self.assertIn("--view findings", summary)
        self.assertNotIn("# heading", summary)
        repeat = self.advisory(count=13, previous=first)
        self.assertEqual(repeat["queries"], 1)
        summary = self.cli("--read", self.snapshot, "--fail-on-findings", status=1)
        self.assertIn("High=13", summary)
        self.assertNotIn("PW-", summary)
        listing = self.cli("--read", self.snapshot, "--view", "findings")
        for item in first["findings"]:
            self.assertIn(item["finding_id"], listing)

    def test_coverage_loss_and_errors_are_visible(self):
        first = self.advisory()
        skipped = pw.audit(self.project, True, allowed=set(), previous=first)
        self.assertEqual(skipped["changes"]["coverage_changed"][0][-2:], ("checked", "skipped"))
        self.assertEqual(len(skipped["changes"]["no_longer_reported"]), 1)
        failed = pw.audit(self.project, True, previous=first, fetch=lambda *args: {"results": []})
        self.snapshot.write_text(json.dumps(failed))
        text = self.cli("--read", self.snapshot, "--fail-on-findings", status=2)
        self.assertIn("INCOMPLETE", text)
        self.assertIn("no_longer_reported", text)
        self.assertIn("coverage_changed", text)
        self.assertIn("EX-0", text)

    def test_file_changes_and_truncated_review_are_retrievable(self):
        self.cli(self.project, "--save", self.snapshot)
        (self.project / "requirements.txt").write_text("example==1.1.0")
        for n in range(12):
            folder = self.project / str(n)
            folder.mkdir()
            (folder / "pom.xml").write_text("<project/>")
        updated = self.state / "second.json"
        summary = self.cli(self.project, "--previous", self.snapshot, "--save", updated)
        self.assertIn("1.0.0", summary)
        self.assertIn("1.1.0", summary)
        self.assertIn("--view gaps", summary)
        self.assertIn("--view changes", summary)
        changes = json.loads(self.cli("--read", updated, "--view", "changes"))
        self.assertEqual(len(changes["changes"]["new_review"]), 12)
        self.assertEqual(self.cli("--read", updated, "--view", "gaps").count("pom.xml"), 12)
