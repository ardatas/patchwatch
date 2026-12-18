# Recurring checks

An installed skill runs when invoked. For ongoing reviews use an authorized scheduler in the host agent. Offer a weekly review plus a run after dependency, toolchain or deployment changes. Confirm the target repository, branch, timezone, cadence, report destination and permitted actions before enabling a schedule if unspecified.

Example scheduled prompt

> Use the Patchwatch skill every Monday at 09:00 local time on the current default branch of OWNER/REPO. Inventory the project again, check fresh security and release sources, compare against the last successful report and save the complete inventory privately. Automatically push tested compatible security patches to dedicated branches in OWNER/REPO and open draft PRs against its default branch. Report PR links, new or changed findings, unresolved risks and coverage gaps. Never merge or deploy.

Use a separate private state directory per repository and branch outside the checkout. Restrict its permissions to the owner. Retain the previous successful JSON snapshot, the enriched inventory with source links, checked dates, open findings and any existing patch PRs. Never commit audit reports by default.

For repeat runs add `--previous "$STATE/last.json"` to the helper. It lists added and removed evidence rows. A version change appears as a removal and an addition. Reconcile those rows by component, source and environment. Review `new_matches` and `no_longer_reported` separately, even when the inventory has no changes. Missing matches can result from changed coverage or a failed lookup. Retire a finding only after verifying the fix or removal. Preserve the last successful baseline on failed or partial runs.

For a scheduler without an agent, use the example below for a package-only check. Set absolute paths in the scheduler. Create the private directory and a reviewed file named public-packages first. The helper does not fetch vendor pages or edit projects. Configure the scheduler to surface nonzero exits and deliver reports privately.

```sh
set -eu
umask 077
cd "$STATE"
set --
if [ -f last.json ]; then set -- --previous last.json; fi
result=0
python3 -I -B "$SKILL_DIR/scripts/patchwatch.py" "$PROJECT" \
  --osv --allowlist public-packages --fail-on-findings "$@" > current.json || result=$?
case "$result" in
  0|1)
    python3 -I -c 'import json, sys; data=json.load(sys.stdin); sys.exit(int("components" not in data or bool(data["errors"])))' < current.json
    cp current.json last.tmp
    mv last.tmp last.json
    ;;
esac
exit "$result"
```

Exit 1 with a valid report signals matches when requested. Exit 2 signals an incomplete OSV batch, missing advisory details, unreadable inputs or command-line error. Treat exceptions and missing or invalid reports as failures. Always review the manual list, skipped rows and newly discovered packages before extending the allowlist. Prevent overlapping runs and refresh the checkout in a separate trusted step.
