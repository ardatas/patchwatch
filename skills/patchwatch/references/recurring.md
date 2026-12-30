# Recurring checks

Include [run cleanup](cleanup.md) in each scheduled task. Give each run and worker fresh scratch space. After preserving the baseline, reports and any blocked work, retire only this run’s disposable files. Include cleanup status even on partial runs. Never sweep previous runs.

An installed skill runs when invoked. For ongoing reviews use an authorized scheduler in the host agent. Offer a weekly review plus a run after dependency, toolchain or deployment changes. Confirm the target repository, branch, timezone, cadence, report destination and permitted actions before enabling a schedule if unspecified.

Example scheduled prompt

> Use the Patchwatch skill every Monday at 09:00 local time on the current default branch of OWNER/REPO. Inventory the project again, check fresh security and release sources, compare against the last successful report and save the complete inventory privately. Automatically push tested compatible security patches to dedicated branches in OWNER/REPO and open draft PRs against its default branch. Report PR links, new or changed findings, unresolved risks and coverage gaps. Never merge or deploy.

Use a separate private state directory per repository and branch outside the checkout. Restrict its permissions to the owner. Retain the previous successful JSON snapshot, the enriched inventory with source links, checked dates, open findings and any existing patch PRs. Never commit audit reports by default.

For repeat runs use the reviewed allowlist, `--previous last.json --save next.json` and fresh observations. Use a new destination each time. The helper rescans supported files and rechecks every eligible allowlisted version with OSV enabled. Inspect the summary first. Use `--read next.json` with a view to expand it offline.

- Reconcile added and removed evidence by component, source and environment. Version changes appear as removal plus addition. Review new public coordinates before extending any allowlist.
- Check every new or changed match, including revised advisories and changed evidence. Use `--view findings` for remaining matches and `--finding PW-ID` for details. Review unresolved decisions even when the summary is unchanged.
- Examine coverage changes and review flags. A missing match may indicate lost coverage. Verify removal or remediation before closing it. Keep the last successful baseline on any failed or partial run.

For non-agent scheduling see [scheduled package checks](scheduler.md).
