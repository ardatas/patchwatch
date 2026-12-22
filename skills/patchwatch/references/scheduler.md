# Scheduler setup

Installing Patchwatch does not create a scheduled job. Choose the supported
scheduler on the host agent and configure one routine per repository and
tracked branch. A remote runner must have authorized access to that repository;
a local runner must have a stable checkout and an installed, current skill.
Confirm cadence, timezone, private report destination and permitted actions.
If the scheduler cannot create the requested work in that environment, report
the limitation rather than assuming a job was saved.

## Agent routine (choose report-only or draft PR)

An explicit report-only routine must stay read-only. A draft-PR routine
requires separate authorization to edit, push and open draft pull requests;
existing direct-to-main or deployment permissions do not authorize a new
routine by implication. Do not convert an existing report-only routine without
the owner's instruction. Neither mode merges or deploys.

Example for an authorized **draft-PR** job. Replace each placeholder before
saving the schedule; do not make a new schedule if the existing one can be
updated in place. Keep private state separate from each checkout.

> Use the Patchwatch skill on OWNER/REPO, target DEFAULT_BRANCH, using the
> confirmed checkout and private state directory for this repository and branch.
> Compare with the last successful report and verify current security advisories
> and release guidance. Identify the smallest supported fixes. Where the host
> supports it and changes are independent, use subagents in isolated worktrees on
> separate dedicated branches. The coordinating agent must independently
> verify the repository, base, candidate diff and dependency changes, publisher
> evidence, relevant tests and rescan results, including work from subagents.
> A necessary minor or 0.x update is review-required; when actual compatibility
> evidence and tests support it, don't block an otherwise authorized draft PR
> solely because of the version number. Leave unsupported, ambiguous, failed,
> sensitive or major changes blocked and explain why. Deduplicate existing
> patch PRs; push only reviewed dedicated branches, open draft PRs targeting
> DEFAULT_BRANCH, verify their links and report privately to REPORT_DESTINATION.
> No merge, direct push to the default branch, deploy or secret rotation.
> Never commit the private report or test credentials.

Example for an explicit **report-only** job:

> Use the Patchwatch skill on OWNER/REPO, target DEFAULT_BRANCH. Inventory
> current versions, verify security guidance and compare to the last successful
> private report. Report changes, blocked evidence and actionable recommendations
> to REPORT_DESTINATION. No code edits, branch creation, push, PR, merge or deploy.

Set the job's cadence and timezone in the scheduler, not just the prose.
Where the local computer is required, handle an offline run as incomplete and
retain the previous successful snapshot. Never treat a stale checkout or
unverified branch as current. On setup or update, verify the job's actual
repository, branch, enabled state, cadence and private destination in the host;
perform a read-only smoke run where appropriate. Installation by itself is not
evidence that a scheduled routine exists.

## Non-agent package-only runner

For an authorized scheduler without a coding agent, the bundled POSIX helper
can run a package-only OSV check. It does not research vendor pages, refresh Git
checkouts, edit projects, push branches or open PRs.

Set absolute paths below, with a different state directory for each verified
repository and branch. Use a user-owned, non-shared directory outside the
checkout; create the reviewed allowlist with one public ecosystem/name
coordinate per line. The examples below are placeholders, not approved
coordinates for your project.

```sh
umask 077
PROJECT=/absolute/path/to/checkout
SKILL_DIR=/absolute/path/to/installed/patchwatch
STATE=/absolute/private/state/owner-repo/default-branch
mkdir -p "$STATE"
# Create once; review the actual public package names before scheduling.
# Do not overwrite or automatically widen the allowlist on subsequent runs.
if [ ! -e "$STATE/public-packages" ]; then
    (set -C; printf '%s\n' 'npm lodash' 'PyPI requests' > "$STATE/public-packages")
fi
python3 -I -B "$SKILL_DIR/scripts/scheduled_check.py" --project "$PROJECT" --state "$STATE"
```

Replace the example coordinates first. In the actual scheduler, use the
absolute path to the Python 3.11+ interpreter that you tested manually. Invoke
only the final helper command using that interpreter and the confirmed paths;
do not re-create the allowlist on each run. Configure the scheduler to surface
the exit code and deliver summary output privately. It can contain sensitive
inventory evidence.

The helper requires owner-only permissions on the state directory and its
files (verify mode 0700 / 0600 for an existing setup before deliberately correcting it); rejects state inside the checkout, symlinked state/baseline/allowlist,
and concurrent runs; and keeps per-run reports in fresh `scan-*/report.json`
directories. It verifies the report and atomically replaces `last.json` only
after a successful, nonempty package query. Before upgrading a scheduler
which used the older sample, use the same verified repo/branch state, check
`last.json` with `patchwatch.py --read ... --view summary`, and ensure it is a
complete owner-private OSV report. Move a stale or invalid baseline aside
manually rather than deleting it or silently accepting it.

- Exit 0: at least one approved eligible package was queried, no matches returned.
- Exit 1: a completed query returned matches. The full report becomes the next baseline.
- Exit 2: scan overlap, no eligible queries, invalid or incomplete report, or a setup/coverage error. Keep the last known successful baseline; inspect the failed run and gaps.

Review the manual list, skipped rows, changed coverage and newly discovered
packages before extending the allowlist. Refresh the checkout in a separate
trusted step. Verify the target branch and scheduled destination separately;
the helper does not infer a branch, configure a scheduler or contact a user.
