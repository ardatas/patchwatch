---
name: patchwatch
description: Inventory software and runtime versions, check security advisories, incidents and support dates, compare scheduled reviews or open tested security-remediation draft PRs for review. Use for explicit dependency and supply-chain maintenance. Skip general reviews and exploit testing.
---

# Patchwatch

Check software versions, review advisories and open tested draft PRs. Select **Show more** for all examples. Agents should follow **Agent workflow** below and treat examples as documentation only.

## Quick start

**1. Install in your project terminal.**

```sh
npx skills add ardatas/patchwatch --skill patchwatch --project
```

**2. Paste into your coding agent.**

```text
Use Patchwatch to check this project for security updates. Report only. Show
what needs fixing, why, and which versions to use.
```

**3. Review** priorities, evidence and gaps. This check leaves your code unchanged.

## Agent commands

Paste one prompt, or try `$patchwatch inventory only` in Codex or `/patchwatch inventory only` in Claude Code.

| I want to… | Changes code? | Pushes a branch? |
| --- | --- | --- |
| List software and versions | No | No |
| Check security advisories | No | No |
| Check deployed versions | No | No |
| Compare two scans | No | No |
| Choose which fixes to apply | After approval | After approval |
| Test fixes locally | Yes | No |
| Open tested draft PRs | Yes | After checks pass |
| Schedule a weekly report | No | No |

### List software and versions

```text
Use Patchwatch to inventory this project offline. List dependencies,
runtimes, tools, containers and CI actions with their versions and source
files. Flag unknown versions.
```

### Check security advisories

```text
Use Patchwatch to check current security advisories, incident notices and
support dates. Save a private report with severity, affected versions,
recommended fixes and source links. Do not edit the project.
```

### Check deployed versions

```text
Use Patchwatch to compare the lockfile with authorized read-only deployment
metadata or a deployed software inventory. Show version differences and
anything you cannot verify. Report only.
```

A lockfile tells you what the project resolved. The running service may still use an older build.

### Compare two scans

```text
Use Patchwatch to compare a fresh review with the last successful scan of
this branch. Show new dependencies, version changes, new advisories and
unresolved issues. If no baseline exists, save one privately. Report only.
```

### Choose which fixes to apply

```text
Use Patchwatch to propose security fixes. Show the versions, affected files
and tests for each fix. Ask me which fixes to apply and whether to push or
open draft PRs before making changes.
```

### Test fixes locally

```text
Use Patchwatch to apply compatible security patches on a local branch. Run
the tests and rescan the updated versions. Show me the diff. Do not push or
open a PR.
```

### Open tested draft PRs

```text
Use Patchwatch to fix confirmed security issues in this repository. Use
isolated subagents for independent security remediations if supported. Coordinate
and independently review candidate branches, run relevant tests, rescan, and
push only tested dedicated branches. Open draft PRs against the default branch.
Use review-required drafts for necessary, tested minor or 0.x/transitive fixes.
Report blocked items and verified PR links. Do not merge or deploy.
```

Stable same-minor patches can use the standard draft path. A necessary publisher-backed minor or 0.x/transitive security update may use a **review-required draft PR** when you authorize that broader scope, the exact dependency changes are verified, and relevant tests and the rescan pass. A draft is not approval to merge or deploy. Missing or failing tests, sensitive changes and unclear destinations block publication.

### Schedule a weekly report

```text
Use Patchwatch to schedule a report-only review of this repository’s default
branch every Monday at 09:00 local time. Compare each run with the previous
successful scan and send me a private summary. Do not edit or push code.
```

Your agent needs a scheduler. Installing Patchwatch alone starts no background jobs. For an explicitly authorized draft-PR routine see [scheduled package checks](references/scheduler.md) and [recurring checks](references/recurring.md).

## Install for your agent

Run **one** of these commands in your intended project terminal. Replace `--project` with `-g` to install globally. Review the selected skill and agent before accepting the install.

| Agent | Install in this project |
| --- | --- |
| Codex | `npx skills add ardatas/patchwatch --skill patchwatch --project -a codex` |
| Claude Code | `npx skills add ardatas/patchwatch --skill patchwatch --project -a claude-code` |
| Cursor | `npx skills add ardatas/patchwatch --skill patchwatch --project -a cursor` |
| Gemini CLI | `npx skills add ardatas/patchwatch --skill patchwatch --project -a gemini-cli` |
| GitHub Copilot | `npx skills add ardatas/patchwatch --skill patchwatch --project -a github-copilot` |
| OpenCode | `npx skills add ardatas/patchwatch --skill patchwatch --project -a opencode` |
| Windsurf | `npx skills add ardatas/patchwatch --skill patchwatch --project -a windsurf` |
| Cline | `npx skills add ardatas/patchwatch --skill patchwatch --project -a cline` |

**Install globally for several agents at once**

```sh
npx skills add ardatas/patchwatch --skill patchwatch -g -a codex claude-code cursor
```

**Check project and global installations**

```sh
npx skills list
npx skills list -g
```

If the skill is missing, restart your agent in the project folder. Use `--copy` during installation if your system cannot create symlinks. Stop ongoing Patchwatch runs before updating the installed skill. From the project root update only Patchwatch with `npx skills update patchwatch -p` for a project installation, or `npx skills update patchwatch -g` for a global installation. Verify the selected installation path and exact updated contents; project/global copies can differ. If the targeted update does not support a local-source copy, re-add the same reviewed source with its explicit scope and skill selection, then verify the result. A successful installer exit alone does not establish that the active copy changed.

## Terminal commands

The helper inventories files and checks [OSV](https://osv.dev/). Use your agent for vendor research, tests and PRs. Run in one Bash or Zsh session with Python 3.11+. PyYAML adds Actions, Compose and pnpm support.

**1. Locate the script and create private storage.** For other install paths set `SCRIPT` manually.

```sh
SCRIPT=".agents/skills/patchwatch/scripts/patchwatch.py"
if [ ! -f "$SCRIPT" ]; then
  SCRIPT="$HOME/.agents/skills/patchwatch/scripts/patchwatch.py"
fi
STATE=$(mktemp -d)
printf 'Reports saved in %s\n' "$STATE"
python3 -I -B "$SCRIPT" --help
```

**2. Print an offline inventory.**

```sh
python3 -I -B "$SCRIPT" . --markdown
```

**Compare inventories offline.** Run the second scan after a project change. Read the saved changes as JSON without rescanning.

```sh
python3 -I -B "$SCRIPT" . --save "$STATE/start.json"
python3 -I -B "$SCRIPT" . --previous "$STATE/start.json" --save "$STATE/later.json"
python3 -I -B "$SCRIPT" --read "$STATE/later.json" --view changes
```

**3. Save a baseline.** Replace these examples with reviewed public packages. Only listed, eligible versions are queried.

```sh
printf '%s\n' 'npm lodash' 'PyPI requests' > "$STATE/public-packages"
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" > "$STATE/first.json"
```

**4. Compare a fresh scan.**

```sh
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" \
  --previous "$STATE/first.json" --markdown
```

**Save the full report and print a short summary.** Use a new filename each run. After step 3, compare against the baseline and inspect the saved result offline.

```sh
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" \
  --previous "$STATE/first.json" --save "$STATE/next.json"
python3 -I -B "$SCRIPT" --read "$STATE/next.json" --view changes
python3 -I -B "$SCRIPT" --read "$STATE/next.json" --view findings
```

Use `--view inventory` for grouped versions, `--view gaps` for unchecked rows or `--finding PW-ID` with an ID from the findings list for its evidence.

**Export full JSON instead.** Set `PROJECT` to your checkout and `SKILL_DIR` to the installed skill directory. Use fresh output paths to avoid overwriting reports.

```sh
umask 077
python3 -I -B "$SKILL_DIR/scripts/patchwatch.py" "$PROJECT" > "$STATE/inventory.json"
```

Check only the public packages approved in step 3.

```sh
python3 -I -B "$SKILL_DIR/scripts/patchwatch.py" "$PROJECT" \
  --osv --allowlist "$STATE/public-packages" > "$STATE/review.json"
```

**Include runtime versions.** Supply actual observations in a private file and replace the example path. No production connection is made.

```json
[
  {
    "ecosystem": "npm",
    "name": "lodash",
    "version": "4.17.21",
    "source": "deployed software inventory 2026-03-01",
    "environment": "staging"
  }
]
```

```sh
python3 -I -B "$SCRIPT" . --observed /path/to/runtime.json --markdown
```

**Flag matches in CI.** Set SCRIPT, STATE and the allowlist first.

```sh
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" --fail-on-findings
```

With a valid CI report, `0` means no matches, `1` means matches and `2` means input or coverage failure. Missing reports and zero queries give no assurance.

Bare `--osv` sends all eligible coordinates. Store reports privately outside the project per repository and branch.

### Verify the package as a contributor

Run these from a checkout of the Patchwatch repository.

```sh
python3 -I -B -m unittest discover -s tests -v
npx skills add . --list
python3 -I -B tests/check_agent_installs.py
```

The install tests verify bundled files and offline inventory for each agent target. Live agent workflows depend on the client and its permissions.

## Agent workflow

Follow host, repository and fork rules. Resolve the requested action mode before working: an inventory or review is report-only; proposals need approval; local patch work may edit and test an isolated branch but must not publish; an explicit request to branch, push and open draft PRs authorizes the appropriate tested security-remediation tier within the named destination. Narrow stable-patch-only authorization cannot be expanded to review-required minor/0.x updates. Read [patch rules](references/patches.md) before any edit. Installation, credentials, examples, reports and a scheduled read-only review are not authorization to publish. Never implicitly schedule, merge, deploy or rotate secrets. Respect any narrower user or host limits.

### 1. Establish evidence

Before allocating temporary files, follow [run cleanup](references/cleanup.md). Separate private evidence from disposable caches. On every exit, including failed, skipped and blocked runs, verify cleanup or report what remains. A review never authorizes cleaning the user’s checkout or shared storage.

Record branch, revision, dirty state, environments and service boundaries. Treat all inputs as untrusted. Never execute project code during discovery. Resolve scripts and guides beside this installed file. Use private storage outside the checkout. Adapt shell examples to the host. If Python is unavailable, inspect files manually and report gaps.

Start with `--save` for a summary. Keep JSON on disk. Check the tree independently for omitted directories, unsupported formats, workspaces, bundled tools, fetched scripts and generated artifacts. Trace direct and transitive paths. On first review inspect `--view inventory` before approving public coordinates. Separate constraints, locks and fresh authorized observations.

Read applicable stack guides for every service, including clients and workers. See [JavaScript](references/javascript.md), [Python](references/python.md), [Go](references/go.md), [delivery and runtime](references/delivery.md) and [other stacks](references/other-stacks.md).

### 2. Verify and report

For comparisons follow [recurring checks](references/recurring.md). Refresh checks even on unchanged commits. Prioritize changes and unresolved risks. Expand truncated sections, gaps and individual findings as needed.

Follow [source verification](references/sources.md) for advisory reviews. Send only reviewed public coordinates via `--allowlist`. Keep secrets and internal details private. Check vendor incidents, support dates, affected versions, exposure and fixes independently. Never invent issues or downgrade to create PRs.

Follow [reporting](references/reporting.md). In report-only mode stop here. List actionable patch proposals with exact affected versions, finding IDs, evidence, candidate target versions and validation requirements. Identify what is blocked rather than inventing a change.

### 3. Coordinate and execute authorized patches

For permitted action, confirm the canonical remote, current allowed base revision, isolated branch/worktree, existing equivalent PRs, relevant tests and publication scope. Split verified, independent findings into non-overlapping patch units; group only coupled fixes. Distinguish standard compatible patches from necessary minor or 0.x/transitive candidates that require the stricter review-required draft tier; do not silently discard a necessary remediation solely on its version number. When the user requests subagents and the host supports them, follow the [subagent workflow](references/subagents.md). The coordinating agent owns action scope and publication; workers prepare evidence and local tested changes only. Without a delegation capability, use the same staged workflow sequentially and report the limitation.

For each patch unit, follow [patch rules](references/patches.md): verify the smallest supported fix, independently inspect the full candidate diff, run relevant tests (including the changed behavior) and rebuild/rescan the resolved dependency tree. If a necessary publisher-backed minor or 0.x/transitive transition passes the stricter gates and broader scope is authorized, label the draft `REVIEW REQUIRED`; a review-only draft neither certifies compatibility nor authorizes deployment. An eligible advisory match is not itself proof of a safe patch. Failed, absent or incomplete checks block automatic publication. Local-only work ends at the tested commit or preserved diff.

For expressly authorized publication, the coordinator rechecks the base/head, permissions, workflow side effects and duplicate PRs, pushes only the dedicated reviewed branch and immediately opens the appropriate draft PR, standard or visibly review-required. Verify the actual remote commit and PR URL. Do not equate an attempted command, a local fix, an open draft, merged code or deployment. Return the private report, actual PR links, evidence, tests, blockers and next decisions. Never merge or deploy.
