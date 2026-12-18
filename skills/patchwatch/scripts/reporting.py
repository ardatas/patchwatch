"""Summarize advisory matches without assigning exposure or inventing severity."""

import hashlib
from collections import Counter

RANK = ("Critical", "High", "Medium", "Low", "Unrated")


def severity(record):
    value = str((record.get("database_specific") or {}).get("severity", "")).capitalize()
    if value == "Moderate":
        value = "Medium"
    return value if value in RANK else "Unrated"


def summarize(report):
    rows = report["components"]
    report["coverage"] = dict(sorted(Counter(row["status"] for row in rows).items()))
    groups = {}
    for row in rows:
        for advisory in row["advisories"]:
            key = row["ecosystem"], row["name"], row["version"], advisory["id"]
            digest = hashlib.sha256("\0".join(key).encode()).digest()
            number = int.from_bytes(digest[:6], "big")
            item = groups.setdefault(
                key,
                {
                    "finding_id": f"PW-{number:015d}",
                    "ecosystem": key[0],
                    "name": key[1],
                    "version": key[2],
                    "severity": advisory.get("severity", "Unrated"),
                    "advisory": advisory["id"],
                    "url": advisory["url"],
                    "summary": advisory.get("summary", ""),
                    "fixed_events": advisory.get("fixed_events", []),
                    "evidence": [],
                },
            )
            item["evidence"].append(
                {k: row[k] for k in ("source", "evidence", "group", "lines") if k in row}
            )
    report["findings"] = sorted(
        groups.values(),
        key=lambda item: (
            RANK.index(item["severity"]),
            item["name"],
            item["version"],
            item["advisory"],
        ),
    )
    report["matches"] = len(groups)


def location(row):
    lines = row.get("lines", [])
    return row["source"] + (":" + ",".join(map(str, lines)) if lines else "")


def literal(value):
    safe = "".join(c if c.isprintable() else " " for c in str(value))
    return "`" + (safe or "—").replace("`", "'").replace("|", "&#124;") + "`"


def markdown(report):
    print("# Patchwatch review\n")
    print("## Summary\n")
    print(
        report["scanned_at"],
        "·",
        len(report["components"]),
        "inventory rows · OSV",
        report["osv"],
        "·",
        report["queries"],
        "distinct queries attempted ·",
        report["matches"],
        "advisory matches\n",
    )
    print(
        "Inventory coverage",
        " · ".join(f"{n} {literal(k)}" for k, n in report["coverage"].items()) or "empty",
        "\n",
    )
    if report["errors"]:
        print("**Incomplete review. Resolve lookup errors before relying on these results.**\n")
        for err in report["errors"]:
            print("-", literal(err))
    if not report["queries"]:
        print("No version queries were attempted. This report provides inventory evidence only.\n")
    if report["findings"]:
        print(
            "Publisher severity is separate from application impact. Confirm the affected range and release line before choosing a fix.\n"
        )
    elif report["queries"]:
        print(
            "No matches returned for completed checks. Review vendor notices, skipped rows and runtime evidence separately.\n"
        )
    last = None
    for item in report["findings"]:
        if last != item["severity"]:
            last = item["severity"]
            print("\n##", last, "\n")
        print(
            "###",
            item["finding_id"],
            "·",
            literal(item["ecosystem"]),
            literal(item["name"]),
            literal(item["version"]),
            "\n",
        )
        print(literal(item["summary"] or "Advisory details unavailable"), "\n")
        print("-", item["url"])
        print(
            "- Fixed events across release lines",
            literal(", ".join(item["fixed_events"]) or "verify upstream"),
        )
        for row in item["evidence"]:
            print("-", literal(location(row)), literal(row["evidence"]), literal(row["group"]))
    for change, entries in report.get("changes", {}).items():
        if entries:
            print("\n##", change.replace("_", " ").capitalize(), len(entries), "\n")
            if change == "no_longer_reported":
                print("Check for coverage changes before treating these findings as resolved.\n")
            for item in entries:
                print("-", literal(" ".join(item)))
    if report["review"]:
        print("\n## Manual review\n")
        for gap in report["review"]:
            print("-", literal(gap))
    print("\n## Inventory\n")
    print(
        "| Ecosystem | Component | Version | Evidence | Source | Group | OSV |\n"
        "|---|---|---|---|---|---|---|"
    )
    for row in report["components"]:
        values = [
            row["ecosystem"],
            row["name"],
            row["version"],
            row["evidence"],
            location(row),
            row["group"],
            row["status"],
        ]
        print("|", " | ".join(map(literal, values)), "|")
