"""Small, offline views of a full Patchwatch snapshot."""

import json
from collections import Counter, defaultdict
from tempfile import NamedTemporaryFile

from reporting import RANK


def save_snapshot(path, report):
    # Publish only a complete file. Linking fails if the destination already
    # exists (including symlinks), so a failed run cannot replace a baseline.
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8") as temp:
        json.dump(report, temp, indent=2)
        temp.write("\n")
        temp.flush()
        path.hardlink_to(temp.name)


def label(value):
    """Quote ambiguous fields and keep untrusted data on one output line."""
    if value and all(c.isprintable() and not c.isspace() and c not in '"\\' for c in value):
        return value
    return json.dumps(value)


def inventory(report, gaps=False):
    groups = defaultdict(list)
    for row in report["components"]:
        if gaps and row["status"] == "checked":
            continue
        key = tuple(row[k] for k in ("ecosystem", "evidence", "status", "source", "group"))
        groups[key].append((row["name"], row["version"]))
    for key, pairs in sorted(groups.items()):
        print("#", *(label(field) for field in key if field))
        for name, version in pairs:
            print(label(name), label(version))
    for gap in report["review"]:
        print("review", json.dumps(gap))


def finding(report, identifier):
    for item in report["findings"]:
        if item["finding_id"] == identifier:
            key = ("ecosystem", "name", "version")
            advisory = next(
                a
                for row in report["components"]
                if all(row[k] == item[k] for k in key)
                for a in row["advisories"]
                if a["id"] == item["advisory"]
            )
            print(
                json.dumps(
                    {
                        **item,
                        **advisory,
                        "scanned_at": report["scanned_at"],
                        "errors": report["errors"],
                    },
                    indent=2,
                )
            )
            return
    raise ValueError("unknown finding ID")


def show(report, view, limit=10):
    changes = report.get("changes")
    if view == "changes":
        if changes is None:
            raise ValueError("no comparison in this report")
        print(
            json.dumps(
                {
                    key: report[key]
                    for key in (
                        "scanned_at",
                        "osv",
                        "queries",
                        "coverage",
                        "errors",
                        "matches",
                        "changes",
                    )
                },
                indent=2,
            )
        )
        return
    rows = report["components"]
    print(
        label(report["scanned_at"]),
        len(rows),
        "rows",
        len(report["files"]),
        "files",
        "OSV",
        label(report["osv"]),
        report["queries"],
        "queries",
        report["matches"],
        "matches",
    )
    print("Coverage", json.dumps(report["coverage"]))
    for error in report["errors"]:
        print("INCOMPLETE", json.dumps(error))
    if not report["queries"]:
        print("Inventory only. No package queries.")
    print("Verify vendor sources, runtime evidence and coverage gaps separately.")
    if view in {"inventory", "gaps"}:
        inventory(report, gaps=view == "gaps")
        return
    counts = Counter(i["severity"] for i in report["findings"])
    if counts:
        print("Open matches", *(f"{s}={counts[s]}" for s in RANK if counts[s]))
    if view == "summary":
        gaps = report["review"]
        for gap in gaps[:limit]:
            print("review", json.dumps(gap))
        if len(gaps) > limit:
            print(len(gaps) - limit, "more review entries. See --view gaps")
        if changes is not None:
            counts = [f"{label(k)}={len(v)}" for k, v in changes.items() if v]
            print("Changes", *(counts or ["none"]))
            if changes["no_longer_reported"]:
                print("Missing matches require coverage and resolution checks.")
            for kind, entries in changes.items():
                if kind in {"new_matches", "changed_matches"}:
                    continue
                for entry in entries[:limit]:
                    print(label(kind), json.dumps(entry))
                if len(entries) > limit:
                    print(len(entries) - limit, "more", label(kind), "entries. See --view changes")
    states = {}
    if changes is not None:
        for kind in ("new_matches", "changed_matches"):
            states.update({tuple(entry): kind for entry in changes.get(kind, [])})
    shown = 0
    for item in report["findings"]:
        key = tuple(item[k] for k in ("ecosystem", "name", "version", "advisory"))
        state = states.get(key, "existing" if changes is not None else "match")
        if view == "summary" and (state == "existing" or shown >= limit):
            continue
        print(state, label(item["severity"]), label(item["finding_id"]), *(label(k) for k in key))
        shown += 1
    if report["matches"] > shown:
        print(report["matches"] - shown, "additional open matches. See --view findings")
    if shown:
        print("Inspect evidence with --finding PW-ID")
