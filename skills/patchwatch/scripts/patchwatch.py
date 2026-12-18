"""Generate a fresh inventory and optionally check exact package versions with OSV."""

import argparse
import datetime
import json
import re
import ssl
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import clean, scan  # noqa: E402
from reporting import markdown, severity, summarize  # noqa: E402
from views import finding, save_snapshot, show  # noqa: E402

ECOSYSTEMS = {"npm", "PyPI", "Go", "crates.io", "Packagist", "RubyGems", "Maven", "NuGet"}
VERSION = re.compile(r"v?\d+(?:\.\d+)+(?:[A-Za-z0-9._+-]*)")
PACKAGE = re.compile(r"@?[A-Za-z0-9_][A-Za-z0-9._:/+-]*")
ID = re.compile(r"[A-Za-z0-9_-]+")


def lookup_key(row):
    eco, name, version = row["ecosystem"], row["name"], row["version"]
    if eco not in ECOSYSTEMS or not PACKAGE.fullmatch(name) or not VERSION.fullmatch(version):
        return None
    if row["evidence"] not in ("locked", "pinned", "selected", "observed"):
        if eco != "npm" or not re.fullmatch(r"v?\d+\.\d+\.\d+(?:[-+][\w.+-]+)?", version):
            return None
    return eco, name, version


def request(endpoint, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        "https://api.osv.dev/v1/" + endpoint,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    context = ssl.create_default_context()
    # Python.org builds on macOS may ship without a configured CA bundle.
    if (
        sys.platform == "darwin"
        and not context.get_ca_certs()
        and Path("/etc/ssl/cert.pem").is_file()
    ):
        context.load_verify_locations("/etc/ssl/cert.pem")
    with urllib.request.urlopen(req, timeout=25, context=context) as response:
        return json.load(response)


def details(record, key):
    eco, name, _ = key
    fixes = set()
    for entry in record.get("affected", []):
        pkg = entry.get("package", {})

        def normalize(s):
            return re.sub(r"[-_.]+", "-", s).lower() if eco == "PyPI" else s

        if pkg.get("ecosystem") != eco or normalize(pkg.get("name", "")) != normalize(name):
            continue
        for ranges in entry.get("ranges", []):
            if ranges.get("type") == "GIT":
                continue
            for event in ranges.get("events", []):
                if event.get("fixed"):
                    fixes.add(event["fixed"])
    return {
        "modified": record.get("modified", ""),
        "aliases": record.get("aliases", []),
        "severity": severity(record),
        "summary": record.get("summary", ""),
        "fixed_events": sorted(fixes),
        "references": [
            r["url"]
            for r in record.get("references", [])
            if r.get("type") in {"ADVISORY", "FIX", "REPORT"}
            and r.get("url", "").startswith("https://")
        ],
    }


def check(keys, fetch=request):
    """Keep unknown coverage separate from a successful empty response."""
    failures = (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError)
    results, errors, records = {}, [], {}
    for start in range(0, len(keys), 100):
        pending = {key: None for key in keys[start : start + 100]}
        matches = {key: set() for key in pending}
        for _ in range(20):
            if not pending:
                break
            queries = [
                {
                    "package": {"ecosystem": e, "name": n},
                    "version": v,
                    **({"page_token": token} if token else {}),
                }
                for (e, n, v), token in pending.items()
            ]
            try:
                batch = fetch("querybatch", {"queries": queries})["results"]
                if not isinstance(batch, list) or len(batch) != len(pending):
                    raise ValueError("unexpected batch size")
                more = {}
                for key, result in zip(pending, batch, strict=True):
                    if not isinstance(result, dict) or "error" in result:
                        raise ValueError("invalid result")
                    for hit in result.get("vulns", []):
                        if not ID.fullmatch(hit["id"]):
                            raise ValueError("invalid advisory ID")
                        matches[key].add(hit["id"])
                    if result.get("next_page_token"):
                        more[key] = result["next_page_token"]
                pending = more
            except failures as exc:
                errors.append(f"OSV batch {start // 100 + 1} incomplete ({type(exc).__name__})")
                break
        else:
            if pending:
                errors.append("OSV pagination limit reached")
        for key, ids in matches.items():
            found = []
            for identifier in sorted(ids):
                advisory = {"id": identifier, "url": "https://osv.dev/vulnerability/" + identifier}
                try:
                    if identifier not in records:
                        records[identifier] = fetch("vulns/" + identifier)
                    record = records[identifier]
                    if record.get("withdrawn"):
                        continue
                    advisory.update(details(record, key))
                except failures as exc:
                    errors.append(f"OSV details missing for {identifier} ({type(exc).__name__})")
                found.append(advisory)
            results[key] = {
                "status": "incomplete" if key in pending else "checked",
                "advisories": found,
            }
    return results, sorted(set(errors))


def diff(old, current):
    def index(report):
        return {
            tuple(
                row[k] for k in ("ecosystem", "name", "version", "evidence", "source", "group")
            ): row["status"]
            for row in report["components"]
        }

    before, after = index(old), index(current)

    def findings(report):
        # Match identity excludes location. A new environment or an upstream
        # revision can change exposure without changing the advisory ID.
        result = {}
        for row in report["components"]:
            for advisory in row["advisories"]:
                key = (row["ecosystem"], row["name"], row["version"], advisory["id"])
                evidence = (row["evidence"], row["source"], row["group"])
                result.setdefault(key, {})[evidence] = advisory
        return result

    def changed(before, after):
        if before.keys() != after.keys():
            return True
        for location, prior in before.items():
            current = after[location]
            # Older reports have no OSV revision. Compare all shared evidence
            # without labeling every open match as revised on first upgrade.
            if "modified" not in prior:
                current = {k: v for k, v in current.items() if k != "modified"}
            if current != prior:
                return True
        return False

    prior, latest = findings(old), findings(current)
    return {
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
        "new_matches": sorted(latest.keys() - prior.keys()),
        "no_longer_reported": sorted(prior.keys() - latest.keys()),
        "changed_matches": sorted(
            k for k in prior.keys() & latest.keys() if changed(prior[k], latest[k])
        ),
        "coverage_changed": sorted(
            (*k, before[k], after[k]) for k in before.keys() & after.keys() if before[k] != after[k]
        ),
        "new_review": sorted((gap,) for gap in set(current["review"]) - set(old["review"])),
        "removed_review": sorted((gap,) for gap in set(old["review"]) - set(current["review"])),
    }


def observations(items):
    fields = ("ecosystem", "name", "version", "source", "environment")
    if not isinstance(items, list):
        raise ValueError("expected an array of observed versions")
    for item in items:
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in fields
        ):
            raise ValueError("observations require nonempty strings for " + ", ".join(fields))
        yield {
            "ecosystem": clean(item["ecosystem"]),
            "name": clean(item["name"]),
            "version": clean(item["version"]),
            "source": clean(item["source"]),
            "group": clean(item["environment"]),
            "evidence": "observed",
        }


def audit(root, online=False, previous=None, allowed=None, fetch=request, observed=None):
    report = scan(root)
    report["scanned_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    report["osv"] = "requested" if online else "off"
    rows = report["components"]
    if observed is not None:
        rows.extend(observations(observed))
    keys = sorted(
        {
            key
            for row in rows
            if (key := lookup_key(row)) and (allowed is None or f"{key[0]} {key[1]}" in allowed)
        }
    )
    results, errors = check(keys, fetch) if online else ({}, [])
    report["errors"] = errors
    for row in rows:
        key = lookup_key(row)
        row.update(
            results.get(key, {"status": "manual" if not key else "skipped", "advisories": []})
        )
    if previous is not None:
        report["changes"] = diff(previous, report)
    report["queries"] = len(results)
    summarize(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument(
        "--osv",
        action="store_true",
        help="send eligible package names, ecosystems and versions to OSV",
    )
    parser.add_argument(
        "--allowlist", type=Path, help="restrict OSV to one 'ecosystem name' per line"
    )
    parser.add_argument("--previous", type=Path, help="previous JSON report for this repository")
    parser.add_argument("--observed", type=Path, help="JSON array of observed runtime versions")
    parser.add_argument(
        "--save",
        type=Path,
        help="write a new private JSON snapshot outside the project and print a summary",
    )
    parser.add_argument(
        "--read", type=Path, help="inspect a saved snapshot offline without scanning"
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--markdown", action="store_true")
    output.add_argument(
        "--view",
        choices=["summary", "inventory", "gaps", "changes", "findings"],
        help="select a compact view of a live or saved report",
    )
    output.add_argument("--finding", help="show one PW-ID with advisory details and evidence")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args()
    if args.read and any(
        (args.root, args.osv, args.allowlist, args.observed, args.previous, args.save)
    ):
        parser.error("--read cannot be combined with a project or scan options")
    if args.allowlist and not args.osv:
        parser.error("--allowlist requires --osv")
    try:
        if args.read:
            report = json.loads(args.read.read_text(encoding="utf-8"))
            if not isinstance(report, dict) or not all(
                isinstance(report.get(k), list)
                for k in ("components", "files", "review", "findings", "errors")
            ):
                parser.error("expected a full Patchwatch JSON report")
        else:
            root = (args.root or Path.cwd()).resolve()
            if not root.is_dir():
                parser.error("expected a project directory")
            if args.save and (
                args.save.resolve().is_relative_to(root)
                or args.save.exists()
                or args.save.is_symlink()
            ):
                parser.error("--save requires a new file outside the project")
            if args.view == "changes" and not args.previous:
                parser.error("--view changes requires --previous or a saved comparison")
            allowed = set(args.allowlist.read_text().splitlines()) if args.allowlist else None
            previous = json.loads(args.previous.read_text()) if args.previous else None
            observed = json.loads(args.observed.read_text()) if args.observed else None
            if args.observed and not isinstance(observed, list):
                parser.error("--observed requires a JSON array")
            report = audit(root, args.osv, previous, allowed, observed=observed)
            if args.save:
                save_snapshot(args.save, report)
        if args.markdown:
            markdown(report)
        elif args.finding is not None:
            finding(report, args.finding)
        elif args.view or args.save or args.read:
            show(report, args.view or "summary")
        else:
            print(json.dumps(report, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as exc:
        parser.error(f"invalid input or output ({exc})")
    if report["errors"] or any("unreadable" in gap for gap in report["review"]):
        return 2
    return int(args.fail_on_findings and report["matches"] > 0)


if __name__ == "__main__":
    sys.exit(main())
