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
        "aliases": record.get("aliases", []),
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
    def index(rows):
        return {
            tuple(row[k] for k in ("ecosystem", "name", "version", "evidence", "source", "group"))
            for row in rows["components"]
        }

    before, after = index(old), index(current)

    def findings(report):
        return {
            (r["ecosystem"], r["name"], r["version"], a["id"])
            for r in report["components"]
            for a in r["advisories"]
        }

    prior, latest = findings(old), findings(current)
    return {
        "added": sorted(after - before),
        "removed": sorted(before - after),
        "new_matches": sorted(latest - prior),
        "no_longer_reported": sorted(prior - latest),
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
    report["matches"] = sum(len(result["advisories"]) for result in results.values())
    return report


def markdown(report):
    def literal(value):
        return "`" + str(value).replace("`", "'").replace("|", "&#124;").replace("\n", " ") + "`"

    print("# Patchwatch", report["scanned_at"], "\n")
    print(
        f"{len(report['components'])} inventory rows · OSV {report['osv']} · "
        f"{report['queries']} distinct queries attempted · {report['matches']} advisory matches\n"
    )
    print(
        "Verify deployment, affected branches and vendor fixes separately. Missing matches do not establish remediation.\n"
    )
    for title, items in [
        ("Incomplete checks", report["errors"]),
        ("Manual review", report["review"]),
    ]:
        if items:
            print("##", title, "\n")
            for item in items:
                print("-", literal(item))
            print()
    for change, entries in report.get("changes", {}).items():
        print("##", change.replace("_", " ").capitalize(), len(entries), "\n")
        for item in entries:
            print("-", literal(" ".join(item)))
        print()
    print("## Version matches\n")
    print(
        "Fixed events may refer to other release lines. Verify each candidate before upgrading.\n"
    )
    shown = set()
    for row in report["components"]:
        for item in row["advisories"]:
            match = (row["ecosystem"], row["name"], row["version"], item["id"])
            if match in shown:
                continue
            shown.add(match)
            fixes = ", ".join(item.get("fixed_events", [])) or "verify upstream"
            print(
                "-",
                literal(row["ecosystem"]),
                literal(row["name"]),
                literal(row["version"]),
                item["url"],
                "· fixed events",
                literal(fixes),
            )
    print("\n## Inventory\n")
    print(
        "| Ecosystem | Component | Version | Evidence | Source | Group | OSV |\n"
        "|---|---|---|---|---|---|---|"
    )
    for row in report["components"]:
        print(
            "|",
            " | ".join(
                literal(row[k])
                for k in ("ecosystem", "name", "version", "evidence", "source", "group", "status")
            ),
            "|",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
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
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("expected a project directory")
    if args.allowlist and not args.osv:
        parser.error("--allowlist requires --osv")
    allowed = set(args.allowlist.read_text().splitlines()) if args.allowlist else None
    previous = json.loads(args.previous.read_text()) if args.previous else None
    observed = json.loads(args.observed.read_text()) if args.observed else None
    if args.observed and not isinstance(observed, list):
        parser.error("--observed requires a JSON array")
    try:
        report = audit(args.root.resolve(), args.osv, previous, allowed, observed=observed)
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(f"invalid input ({exc})")
    if args.markdown:
        markdown(report)
    else:
        print(json.dumps(report, indent=2))
    if report["errors"] or any("unreadable" in gap for gap in report["review"]):
        return 2
    return int(args.fail_on_findings and report["matches"] > 0)


if __name__ == "__main__":
    sys.exit(main())
