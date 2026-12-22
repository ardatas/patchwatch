"""Offline behavior tests. No network or target package manager required."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/patchwatch/scripts"
sys.path.insert(0, str(SCRIPTS))
import inventory  # noqa: E402
import patchwatch as pw  # noqa: E402


class Patchwatch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, path, value):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value if isinstance(value, str) else json.dumps(value))

    def pairs(self):
        return {(r["name"], r["version"]) for r in inventory.scan(self.root)["components"]}

    def test_scoped_nested_and_aliased_locks(self):
        self.put(
            "app/package-lock.json",
            {
                "packages": {
                    "": {"version": "3.1.0"},
                    "node_modules/x": {"version": "2.0.0"},
                    "node_modules/a/node_modules/@scope/lib": {"version": "1.0.2"},
                    "node_modules/alias": {"name": "real", "version": "1.0.0"},
                    "node_modules/link": {"link": True},
                }
            },
        )
        self.put("node_modules/x/package.json", {"dependencies": {"ignored": "1.2.3"}})
        self.assertEqual(self.pairs(), {("x", "2.0.0"), ("@scope/lib", "1.0.2"), ("real", "1.0.0")})

    def test_range_offline_and_redaction(self):
        self.put(
            "package.json",
            {"dependencies": {"x": "^1.0.0", "y": "https://user:pass@host/lib.tar.gz"}},
        )
        self.put(
            "requirements.txt",
            "a[extra]==2.1 ; python_version > '3'\nb>=1.2\n--index-url https://secret\n",
        )
        report = pw.audit(self.root, fetch=lambda *a: self.fail("unexpected request"))
        self.assertNotIn("pass@", json.dumps(report))
        self.assertNotIn("secret", json.dumps(report))
        self.assertEqual(
            list(filter(None, map(pw.lookup_key, report["components"]))), [("PyPI", "a", "2.1")]
        )

    def test_go_rust_php_gradle_ruby_dotnet(self):
        self.put("go.mod", "go 1.22\nrequire (\n example.com/pkg v1.2.3 // indirect\n)")
        self.put("Cargo.lock", '[[package]]\nname="foo"\nversion="1.0.0"\n')
        self.put("composer.lock", {"packages-dev": [{"name": "org/pkg", "version": "v3.2.1"}]})
        self.put("gradle.lockfile", "org:test:5.0=runtimeClasspath\n")
        self.put("Gemfile.lock", "    gem (3.4.5)\n      nested (~> 3.0)")
        self.put("packages.lock.json", {"dependencies": {"net8.0": {"Foo": {"resolved": "2.2.1"}}}})
        self.assertEqual(
            self.pairs(),
            {
                ("go", "1.22"),
                ("example.com/pkg", "v1.2.3"),
                ("foo", "1.0.0"),
                ("org/pkg", "v3.2.1"),
                ("org:test", "5.0"),
                ("gem", "3.4.5"),
                ("Foo", "2.2.1"),
            },
        )

    def test_toml_and_tools(self):
        self.put("pyproject.toml", '[project]\nrequires-python=">=3.11"\ndependencies=["lib>=2"]')
        self.put(
            "uv.lock",
            '[[package]]\nname="lib"\nversion="2.1"\nsource={ registry="https://registry" }',
        )
        self.put("yarn.lock", '"@foo/bar@^1.0.0":\n  version "1.0.5"\n')
        self.put(".tool-versions", "node 22.0.1\n")
        self.put(".terraform.lock.hcl", 'provider "vendor/module" {\n  version = "1.2.3"\n}')
        self.assertEqual(
            self.pairs(),
            {
                ("python", ">=3.11"),
                ("lib", ">=2"),
                ("lib", "2.1"),
                ("@foo/bar", "1.0.5"),
                ("node", "22.0.1"),
                ("vendor/module", "1.2.3"),
            },
        )

    def test_images(self):
        self.put(
            "Dockerfile",
            "FROM registry:5000/repo:tag@sha256:abc AS builder\nFROM builder\nFROM scratch",
        )
        self.assertEqual(self.pairs(), {("registry:5000/repo", "tag@sha256:abc")})

    @unittest.skipUnless(inventory.yaml, "optional PyYAML")
    def test_yaml(self):
        self.put("pnpm-lock.yaml", "packages:\n  '@foo/bar@1.2.3': {}\n")
        self.put(
            ".github/workflows/test.yml",
            "jobs:\n  build:\n    steps:\n    - uses: actions/setup-node@v4\n      with:\n        node-version: 22\n",
        )
        self.put("compose.yaml", "services:\n  db:\n    image: postgres:16\n")
        self.assertEqual(
            self.pairs(),
            {
                ("@foo/bar", "1.2.3"),
                ("actions/setup-node", "v4"),
                ("node", "22"),
                ("postgres", "16"),
            },
        )

    def test_optional_yaml(self):
        self.put("compose.yaml", "services: {}")
        with patch.object(inventory, "yaml", None):
            self.assertIn("PyYAML", inventory.scan(self.root)["review"][0])

    def test_coverage(self):
        self.put("bad/package.json", "{")
        self.put("pom.xml", "")
        (self.root / ".nvmrc").symlink_to(self.root / "pom.xml")
        self.assertEqual(len(inventory.scan(self.root)["review"]), 3)
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPTS / "patchwatch.py"), str(self.root)],
            capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["components"], [])

    def test_changes_and_repeat_scan(self):
        self.put(".nvmrc", "20")
        before = pw.audit(self.root)
        self.put(".nvmrc", "22")
        after = pw.audit(self.root, previous=before)
        self.assertEqual(after["changes"]["removed"][0][2], "20")
        self.assertEqual(after["changes"]["added"][0][2], "22")

    def test_public_allowlist_and_deduplication(self):
        self.put("package.json", {"dependencies": {"public": "1.0.0", "private": "1.0.0"}})
        self.put("sub/package.json", {"dependencies": {"public": "1.0.0"}})

        def fetch(endpoint, data):
            self.assertEqual(
                data,
                {
                    "queries": [
                        {"package": {"ecosystem": "npm", "name": "public"}, "version": "1.0.0"}
                    ]
                },
            )
            return {"results": [{}]}

        result = pw.audit(self.root, True, allowed={"npm public"}, fetch=fetch)
        self.assertEqual(result["queries"], 1)
        self.assertEqual(
            sorted(r["status"] for r in result["components"]), ["checked", "checked", "skipped"]
        )

    def test_pagination_and_fix_scope(self):
        key = ("npm", "foo", "1.0.0")
        other = ("npm", "bar", "1.0.0")

        def fetch(endpoint, data=None):
            if endpoint == "querybatch":
                if len(data["queries"]) == 2:
                    return {"results": [{"next_page_token": "next"}, {}]}
                self.assertEqual(data["queries"][0]["page_token"], "next")
                return {"results": [{"vulns": [{"id": "GHSA-123"}, {"id": "GHSA-withdrawn"}]}]}
            if endpoint.endswith("withdrawn"):
                return {"withdrawn": "2026-01-01"}
            return {
                "affected": [
                    {
                        "package": {"ecosystem": "npm", "name": name},
                        "ranges": [{"type": "SEMVER", "events": [{"fixed": version}]}],
                    }
                    for name, version in [("bar", "5.0.0"), ("foo", "1.0.2")]
                ]
            }

        results, errors = pw.check([key, other], fetch)
        self.assertFalse(errors)
        self.assertEqual(results[key]["advisories"][0]["fixed_events"], ["1.0.2"])
        self.assertEqual(len(results[key]["advisories"]), 1)
        self.assertFalse(results[other]["advisories"])

    def test_incomplete_response(self):
        key = ("npm", "a", "1.2.3")
        results, errors = pw.check([key], lambda *a: {"results": []})
        self.assertTrue(errors)
        self.assertEqual(results[key]["status"], "incomplete")

    def test_details_failure_keeps_match(self):
        def fetch(endpoint, data=None):
            if data:
                return {"results": [{"vulns": [{"id": "GHSA-abc"}]}]}
            raise OSError()

        key = ("npm", "lib", "1.0.0")
        results, errors = pw.check([key], fetch)
        self.assertTrue(errors)
        self.assertEqual(results[key]["advisories"][0]["id"], "GHSA-abc")

    def test_runtime_kept_separate(self):
        self.put("package.json", {"dependencies": {"lib": "1.0.1"}})
        observed = [
            {
                "ecosystem": "npm",
                "name": "lib",
                "version": "1.0.0",
                "environment": "production",
                "source": "SBOM",
            }
        ]
        report = pw.audit(self.root, observed=observed)
        self.assertEqual(
            [(r["version"], r["evidence"]) for r in report["components"]],
            [("1.0.1", "declared"), ("1.0.0", "observed")],
        )
        with self.assertRaises(ValueError):
            pw.audit(self.root, observed=[{"name": "incomplete"}])

    def test_advisory_change_with_same_lock(self):
        self.put("requirements.txt", "foo==1.0.0")
        before = pw.audit(self.root, True, fetch=lambda *a: {"results": [{}]})
        after = pw.audit(
            self.root,
            True,
            previous=before,
            fetch=lambda *a: {"results": [{"vulns": [{"id": "GHSA-xyz"}]}]},
        )
        self.assertEqual(after["changes"]["added"], [])
        self.assertEqual(after["changes"]["new_matches"], [("PyPI", "foo", "1.0.0", "GHSA-xyz")])

    @unittest.skipUnless(inventory.yaml, "optional PyYAML")
    def test_runner_and_bundled_tools(self):
        self.put("Dockerfile", "FROM node:22-alpine")
        self.put(".github/workflows/test.yml", "jobs:\n  build:\n    runs-on: ubuntu-latest")
        self.assertIn(("GitHub Actions", "ubuntu-latest"), self.pairs())
        self.assertTrue(any("bundled npm" in item for item in inventory.scan(self.root)["review"]))

    def test_numeric_ids_severity_order_and_locations(self):
        self.put(
            "package-lock.json",
            json.dumps(
                {
                    "packages": {
                        "node_modules/foo": {"version": "1.0.0", "deprecated": "unsupported"},
                        "node_modules/other/node_modules/foo": {"version": "1.0.0"},
                    }
                },
                indent=2,
            ),
        )

        def fetch(endpoint, data=None):
            if data:
                return {"results": [{"vulns": [{"id": "GHSA-abc"}, {"id": "GHSA-xyz"}]}]}
            return {
                "database_specific": {
                    "severity": "HIGH" if endpoint.endswith("xyz") else "MODERATE"
                }
            }

        result = pw.audit(self.root, True, fetch=fetch)
        self.assertEqual(result["coverage"], {"checked": 1})
        self.assertEqual([x["severity"] for x in result["findings"]], ["High", "Medium"])
        first = result["findings"][0]
        self.assertRegex(first["finding_id"], r"^PW-\d+$")
        self.assertEqual(first["evidence"][0]["lines"], [3, 7])
        self.assertIn("deprecated", result["review"][0])
        self.put("package.json", {"dependencies": {"foo": "1.0.0"}})
        repeat = pw.audit(self.root, True, fetch=fetch, previous=result)
        self.assertEqual(repeat["matches"], 2)
        self.assertEqual(repeat["findings"][0]["finding_id"], first["finding_id"])
        self.assertEqual(len(repeat["findings"][0]["evidence"]), 2)
        self.assertEqual(repeat["changes"]["new_matches"], [])

    def test_missing_severity_and_markdown(self):
        from contextlib import redirect_stdout
        from io import StringIO

        self.put("requirements.txt", "foo==1.0.0")

        def fetch(endpoint, data=None):
            if data:
                return {"results": [{"vulns": [{"id": "GHSA-example"}]}]}
            return {"summary": "test\n# forged heading"}

        result = pw.audit(self.root, True, fetch=fetch)
        text = StringIO()
        with redirect_stdout(text):
            pw.markdown(result)
        self.assertIn("## Unrated", text.getvalue())
        self.assertNotIn("\n# forged", text.getvalue())
        self.assertIn("requirements.txt", text.getvalue())

    def test_docker_os_packages(self):
        self.put(
            "Dockerfile",
            "FROM debian:12\nRUN apt-get update && apt-get install -y --no-install-recommends qpdf=12.4.3 poppler-utils && rm -rf /var/lib/apt/lists/*\n",
        )
        self.assertEqual(
            self.pairs(), {("debian", "12"), ("qpdf", "12.4.3"), ("poppler-utils", "unknown")}
        )

    @unittest.skipUnless(inventory.yaml, "optional PyYAML")
    def test_cloud_build_steps(self):
        self.put(
            "cloudbuild.web.yaml",
            "steps:\n- name: gcr.io/cloud-builders/docker\n  args: [build, .]",
        )
        self.assertIn(("gcr.io/cloud-builders/docker", "latest (implicit)"), self.pairs())

    def test_reference_links_resolve(self):
        import re

        folder = SCRIPTS.parent
        for md in [folder / "SKILL.md", *(folder / "references").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", md.read_text()):
                if not link.startswith("https://"):
                    self.assertTrue((md.parent / link.split("#")[0]).is_file(), link)

    def test_skills_page_includes_readme_examples(self):
        """skills.sh renders SKILL.md, so check both fenced and inline commands."""
        import re

        skill = SCRIPTS.parent
        readme = (skill.parents[1] / "README.md").read_text()
        page = (skill / "SKILL.md").read_text()
        pattern = r"^```(?:sh|text)\n(.*?)\n```"
        examples = re.findall(pattern, readme, re.MULTILINE | re.DOTALL)
        published = re.findall(pattern, page, re.MULTILINE | re.DOTALL)
        self.assertTrue(examples)
        for example in examples:
            self.assertIn(example, published)
        for command in re.findall(r"`((?:npx skills (?:add|update) |[$/]patchwatch )[^\n`]+)`", readme):
            self.assertIn(f"`{command}`", page)


    def test_patch_workflow_documents_review_required_drafts_and_worker_boundary(self):
        """Guard published guidance, not live agent execution or permission."""
        skill = SCRIPTS.parent
        page = (skill / "SKILL.md").read_text()
        rules = (skill / "references" / "patches.md").read_text()
        workers = (skill / "references" / "subagents.md").read_text()
        recurring = (skill / "references" / "recurring.md").read_text()
        prompt = (skill / "agents" / "openai.yaml").read_text()
        self.assertIn("### Standard draft", rules)
        self.assertIn("### Review-required draft", rules)
        self.assertIn("scope limited to stable same-minor patches does not permit the review-required tier", rules)
        self.assertIn("REVIEW REQUIRED", rules)
        self.assertIn("not treated as a compatibility guarantee", rules)
        self.assertIn("[subagent workflow](references/subagents.md)", page)
        self.assertIn("Do not push, create a PR", workers)
        self.assertIn("Assign a separate review/test worker from the author", workers)
        self.assertIn("review-required draft PRs", recurring)
        self.assertIn("review-required drafts", prompt)
        self.assertIn("never merge or deploy", prompt)
