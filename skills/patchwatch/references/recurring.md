# Recurring checks

Include [run cleanup](cleanup.md) in each scheduled task. Give each run and worker fresh scratch space. After preserving the baseline, reports and any blocked work, retire only this run’s disposable files. Include cleanup status even on partial runs. Never sweep previous runs.

An installed skill runs when invoked. For ongoing reviews use an authorized scheduler in the host agent. Offer a weekly review plus a run after dependency, toolchain or deployment changes. Confirm the target repository, branch, timezone, cadence, report destination and permitted actions before enabling a schedule if unspecified.

## Configure the run

A report-only schedule must remain report-only. An upgrade to patch publication requires explicit authorization for the repository, base, remote/fork scope, allowed draft tier (standard stable patches or broader review-required remediations) and permission to push dedicated branches and open draft PRs. A host without Git, a writable isolated workspace, tests or a verified PR destination can still produce a report, but cannot claim publication. If the user asks for subagents and the host supports them, delegate independent units through the [subagent workflow](subagents.md); the scheduling coordinator remains responsible for authorization, integration and remote publication.

Example scheduled prompt (explicit draft-PR authorization)

> Use the Patchwatch skill every Monday at 09:00 local time on the current default branch of OWNER/REPO. Inventory the project again, check fresh security and release sources, compare against the last successful report and save the complete inventory privately. When the host supports subagents, use separate workers for independent verified patch units on isolated local branches/worktrees. As coordinator, check existing equivalent PRs, verify each candidate diff, rebuild and rescan, and run tests. Automatically push only verified, tested security remediations to dedicated branches in OWNER/REPO and open draft PRs against its default branch. Authorize review-required draft PRs for necessary publisher-backed minor or 0.x/transitive updates meeting the stricter gates in the patch rules; clearly mark their review requirement. Never publish candidates with unresolved tests, coverage or sensitive risks. Report verified PR links, new or changed findings, unresolved risks and coverage gaps. Never merge or deploy.

Use a separate private state directory per repository and branch outside the checkout. Restrict its permissions to the owner. Retain the previous successful JSON snapshot, the enriched inventory with source links, checked dates, open findings and any existing patch PRs. Never commit audit reports by default.

Record every proposed unit privately with the finding IDs/aliases, affected coordinates and paths, target version, draft tier, base revision, candidate branch, PR URL or last known outcome, and failed checks. Treat this as a reconciliation ledger, not proof the remote PR still exists. Refresh the authorized remote default/base branch and check remote PR status each run; keep the user’s checkout untouched. Never push to a branch merely because the previous scan recorded it. If an equivalent PR is open, link it instead of creating another. If an earlier candidate was declined or closed without merge, do not resurrect it unchanged without new material evidence or authorization.

For repeat runs use the reviewed allowlist, `--previous last.json --save next.json` and fresh observations. Use a new destination each time. The helper rescans supported files and rechecks every eligible allowlisted version with OSV enabled. Inspect the summary first. Use `--read next.json` with a view to expand it offline.

- Reconcile added and removed evidence by component, source and environment. Version changes appear as removal plus addition. Review new public coordinates before extending any allowlist.
- Check every new or changed match, including revised advisories and changed evidence. Use `--view findings` for remaining matches and `--finding PW-ID` for details. Review unresolved decisions even when the summary is unchanged.
- Examine coverage changes and review flags. A missing match may indicate lost coverage. Verify removal or remediation before closing it. Keep the last successful baseline on any failed or partial run.
- A recurring publication run is complete only after every eligible patch unit was verified in its correct draft tier or explicitly blocked, every authorized remote branch/PR action was verified, and its ledger/report records what remains. Unknown PR creation outcomes require an exact remote head/base lookup before retry; no duplicate push or PR. If a schedule loses access or relevant tests, report the limitation, not an all-clear.

For non-agent scheduling see [scheduled package checks](scheduler.md).
