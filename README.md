# Patchwatch

Find out what software your project uses, which versions need security fixes, and which patches your coding agent can safely propose in a draft pull request.

[Quick start](#quick-start) · [Agent commands](#agent-commands) · [Install for your agent](#install-for-your-agent) · [Terminal commands](#terminal-commands)

## Quick start

**1. In your terminal**, open your project folder and install Patchwatch with [npx](https://github.com/vercel-labs/skills).

```sh
npx skills add ardatas/patchwatch --skill patchwatch --project
```

**2. In your coding agent**, open the same project and paste this first prompt.

```text
Use Patchwatch to check this project for security updates. Report only. Show
what needs fixing, why, and which versions to use.
```

**3. Review the results.** You’ll get a prioritized list with evidence, suggested versions and any checks the agent couldn’t complete. This first run leaves your code unchanged. When you’re ready, [approve selected fixes](#choose-which-fixes-to-apply) or [open draft PRs automatically](#open-tested-draft-prs).

## Agent commands

Paste **one prompt** into your agent’s chat. The examples below work as plain-language requests. For a direct shortcut, try `$patchwatch inventory only` in Codex or `/patchwatch inventory only` in Claude Code.

| I want to… | Changes code? | Pushes a branch? |
| --- | --- | --- |
| [List software and versions](#list-software-and-versions) | No | No |
| [Check security advisories](#check-security-advisories) | No | No |
| [Check deployed versions](#check-deployed-versions) | No | No |
| [Compare two scans](#compare-two-scans) | No | No |
| [Choose which fixes to apply](#choose-which-fixes-to-apply) | After approval | After approval |
| [Test fixes locally](#test-fixes-locally) | Yes | No |
| [Open tested draft PRs](#open-tested-draft-prs) | Yes | After checks pass |
| [Schedule a weekly report](#schedule-a-weekly-report) | No | No |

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

Stable same-minor patches can use the standard draft path. A necessary
publisher-backed minor or 0.x/transitive security update may use a
**review-required draft PR** when you authorize that broader scope, the exact
dependency changes are verified, and relevant tests and the rescan pass.
A draft is not approval to merge or deploy. [See the full patch rules](skills/patchwatch/references/patches.md).

### Schedule a weekly report

```text
Use Patchwatch to schedule a report-only review of this repository’s default
branch every Monday at 09:00 local time. Compare each run with the previous
successful scan and send me a private summary. Do not edit or push code.
```

Your agent needs a scheduler. Installing Patchwatch alone starts no background jobs. [See recurring checks and snapshot storage](skills/patchwatch/references/recurring.md). See [scheduler setup](skills/patchwatch/references/scheduler.md) for a draft-PR routine with explicit subagent and parent verification, or a separately scoped, non-agent private OSV runner.

## Install for your agent

Run **one** of these commands in the intended project terminal. The explicit `--project` scope avoids accidentally installing globally because of an installer setting. To install globally instead, replace `--project` with `-g`. Review the selected skill and agent before accepting the install.

| Agent | Install in this project |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `npx skills add ardatas/patchwatch --skill patchwatch --project -a codex` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `npx skills add ardatas/patchwatch --skill patchwatch --project -a claude-code` |
| Cursor | `npx skills add ardatas/patchwatch --skill patchwatch --project -a cursor` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `npx skills add ardatas/patchwatch --skill patchwatch --project -a gemini-cli` |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) | `npx skills add ardatas/patchwatch --skill patchwatch --project -a github-copilot` |
| [OpenCode](https://opencode.ai/docs/skills/) | `npx skills add ardatas/patchwatch --skill patchwatch --project -a opencode` |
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

If the skill is missing, restart your agent in the project folder. Use
`--copy` during installation if your system cannot create symlinks. When
Patchwatch changes, stop any in-flight scans and refresh only the intended
installation: `npx skills update patchwatch -p` for the project, or
`npx skills update patchwatch -g` for global. Review the installer result and
verify the active skill path and contents before restarting the agent. A
project-local copy can differ from a global copy; do not assume one update
refreshes both. A copy installed directly from a local checkout is not
necessarily tracked as an updatable Git source; re-run the original scoped
install from the reviewed local checkout instead. Never assume a successful
installer exit means content changed. Do not run an unscoped update of every
installed skill.

## Terminal commands

For builds and scheduled checks, read [how to isolate and clean up temporary files](skills/patchwatch/references/cleanup.md). Keep reports and checkouts separate from disposable package caches. Inventory and comparison commands never prune Docker or shared storage.

<details>
<summary><strong>Run the Python helper without an AI agent</strong></summary>

The helper inventories files and checks package versions against [OSV](https://osv.dev/). Use the [agent commands](#agent-commands) for vendor research, code changes, testing and pull requests.

Run the examples from the project root in the **same Bash or Zsh session**. You need Python 3.11+. PyYAML adds support for GitHub Actions, Compose and pnpm locks.

**1. Locate the installed script and create a private report folder.** The paths below cover the default project and global Codex installations. For other locations, set `SCRIPT` to the installed `scripts/patchwatch.py` file.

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

**3. Check selected public packages and save a baseline.** Replace the sample entries with public packages from your inventory. Only listed packages with eligible versions are queried. An empty match list can mean no packages were queried.

```sh
printf '%s\n' 'npm lodash' 'PyPI requests' > "$STATE/public-packages"
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" > "$STATE/first.json"
```

**4. Compare a later scan with the baseline.** Run this after a dependency change or when you want to check for new advisories.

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

**Include runtime versions** from a [private JSON file](skills/patchwatch/references/sources.md#runtime-format). Replace the example path with your file.

```sh
python3 -I -B "$SCRIPT" . --observed /path/to/runtime.json --markdown
```

**Flag matches in CI** using the same allowlist.

```sh
python3 -I -B "$SCRIPT" . --osv --allowlist "$STATE/public-packages" --fail-on-findings
```

Exit `0` means no matches were returned. Exit `1` with a valid report means matches were found. Exit `2` indicates an input or coverage error. Treat a missing or invalid report as a failed check.

Keep reports private. They can contain internal paths and package names. Bare `--osv` sends all eligible package coordinates to OSV. For comparisons across sessions, move the temporary reports to [private persistent storage](skills/patchwatch/references/recurring.md).

</details>

## Coverage and limits

The helper reads common JavaScript, Python, Go, Rust, PHP, Ruby, Gradle and NuGet files, plus Dockerfiles, Cloud Build images, CI workflows and runtime pins. It skips symlinks, selected generated and vendored directories, and files over 25 MiB. It never runs project commands.

The agent needs web access for current advisories and authorized repository access for PRs. Review unknown versions, mutable tags and failed lookups even when the scan returns zero matches.

[Report format](skills/patchwatch/references/reporting.md) · [Source verification](skills/patchwatch/references/sources.md) · [Stack guides](skills/patchwatch/SKILL.md#1-establish-evidence)

<details>
<summary><strong>For contributors · verify the Patchwatch package</strong></summary>

Run these from a checkout of the Patchwatch repository.

```sh
python3 -I -B -m unittest discover -s tests -v
npx skills add . --list
python3 -I -B tests/check_agent_installs.py
```

The install tests verify bundled files and offline inventory for each agent target. Live agent workflows depend on the client and its permissions.

</details>
