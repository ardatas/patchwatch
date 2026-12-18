# Patchwatch

Patchwatch helps coding agents inventory software, check vendor advisories and open tested draft pull requests for compatible security fixes.

**Codex · Claude Code · Cursor · Gemini CLI · GitHub Copilot · OpenCode · Windsurf · Cline**

## Install

Choose your agent in the [Vercel skills CLI](https://github.com/vercel-labs/skills) or use a command below. Run it in the project you want to review. Add `-g` for a user-wide installation.

```sh
npx skills add ardatas/patchwatch --skill patchwatch
```

| Agent | Project installation | Start a local inventory |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `npx skills add ardatas/patchwatch -a codex` | `$patchwatch inventory only` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `npx skills add ardatas/patchwatch -a claude-code` | `/patchwatch inventory only` |
| Cursor | `npx skills add ardatas/patchwatch -a cursor` | Select `/patchwatch` and ask for inventory only |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `npx skills add ardatas/patchwatch -a gemini-cli` | Ask Gemini to use Patchwatch for inventory only |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) | `npx skills add ardatas/patchwatch -a github-copilot` | In Copilot CLI, run `/patchwatch inventory only` |
| [OpenCode](https://opencode.ai/docs/skills/) | `npx skills add ardatas/patchwatch -a opencode` | Ask OpenCode to load the `patchwatch` skill for inventory only |
| Windsurf | `npx skills add ardatas/patchwatch -a windsurf` | Ask Cascade to use Patchwatch for inventory only |
| Cline | `npx skills add ardatas/patchwatch -a cline` | Ask Cline to use Patchwatch for inventory only |

Install for several agents at once by listing them after `-a`.

```sh
npx skills add ardatas/patchwatch --skill patchwatch -a codex claude-code cursor
```

Start a new session if your client cached its skill list. Check the installation with `npx skills list` or `npx skills list -g`. If your environment cannot use symlinks, add `--copy` to the install command.

### What each agent needs

All eight targets use the same [Agent Skills](https://agentskills.io/) package. The bundled helper needs Python 3.11+ and uses PyYAML for YAML files such as GitHub Actions, Compose and pnpm locks. Without a shell, the agent can inspect available files manually. Current advisories require web or API access. Draft PRs also require a checkout, test tools and an authorized Git host connection. Scheduling depends on the client.

We test installation, bundled files and offline inventory for each target. Each agent controls its own skill discovery, permissions and available integrations.

## Try it

> Use the Patchwatch skill to review this repository. Include build tools, containers, CI and runtime dependencies. Check official security notices and releases. Automatically open tested draft PRs for compatible security patches in this repository. Report everything else.

Patchwatch separates a dependency range in a manifest from a locked version and from what's actually deployed. For example, a project can request Node 22, build from a floating container tag and still run an older image in production. Supply an authorized deployed SBOM or runtime inventory to check that last step.

| Mode | Result |
| --- | --- |
| **Automatic draft PR · default** | Let the agent prepare compatible security patch releases on a separate branch after checks pass. Major upgrades, sensitive changes and uncertain fixes stay in review. |
| Ask first | Review the plan, then approve selected edits, branch pushes and draft PRs together. |
| Report only | Get findings and suggested changes without editing the project. |

The agent handles research, edits, testing and Git operations using its available tools. Automatic mode uses the repository and push permissions authorized for the task. An audit-only request stays read-only. Missing permissions, unclear destinations or incomplete tests stop publication. The maintainer handles merging and deployment. See the [patch workflow](skills/patchwatch/references/patches.md).

## What a review includes

Patchwatch identifies the stacks behind each service, then follows the relevant [JavaScript](skills/patchwatch/references/javascript.md), [Python](skills/patchwatch/references/python.md), [Go](skills/patchwatch/references/go.md), [delivery](skills/patchwatch/references/delivery.md) and [additional ecosystem](skills/patchwatch/references/other-stacks.md) guides. A full review includes both client and server evidence.

The [private review report](skills/patchwatch/references/reporting.md) starts with impact and next steps. It separates publisher severity from project exposure, and distinguishes security fixes from unsupported software and routine updates. The helper adds stable numeric IDs, groups duplicate evidence, records npm lockfile lines where available and marks unknown severity as unrated. The agent verifies the remaining source locations, applicability and release choices.

For a read-only review, ask the agent to “Use the Patchwatch skill in report-only mode and show the evidence for each finding.” For a local inventory, ask for “inventory only”.

## Repeat weekly

Use the [scheduled prompt and snapshot example](skills/patchwatch/references/recurring.md) with your agent scheduler. Installation alone starts no background process. Each run refreshes the inventory and advisory data, so a newly published advisory can appear even when the repository has no new commits.

## Run the helper separately

From a checkout of this repository, set PROJECT to the directory you want to inspect. The first command stays offline. The second sends only allowlisted package coordinates to [OSV](https://osv.dev/).

```sh
PROJECT=/path/to/project
SCRIPT=skills/patchwatch/scripts/patchwatch.py
python3 -I -B "$SCRIPT" "$PROJECT" --markdown

# Example after reviewing which package names are public
umask 077
STATE=$(mktemp -d)
printf '%s\n' 'npm lodash' 'PyPI requests' > "$STATE/public-packages"
python3 -I -B "$SCRIPT" "$PROJECT" --osv --allowlist "$STATE/public-packages" > "$STATE/first.json"
python3 -I -B "$SCRIPT" "$PROJECT" --osv --allowlist "$STATE/public-packages" --previous "$STATE/first.json" --markdown
```

Use `--observed` for [runtime evidence](skills/patchwatch/references/sources.md#runtime-format) and `--fail-on-findings` for scheduled checks. JSON includes file paths and may contain private package names. Keep reports private. Bare `--osv` submits all eligible names, ecosystems and versions, including any private names that match supported formats.

## Coverage and limits

- The helper reads common npm, Yarn, pnpm, Python, Cargo, Go, Composer, Ruby, Gradle and NuGet files, plus Docker base images, common literal OS installs, Cloud Build images, runtime pins, CI workflows and Terraform provider locks. It skips symlinks, generated and vendored directories, and files over 25 MiB. It never runs project commands.
- The agent fills gaps using project evidence, vendor advisories, incident histories, release notes and support policies. Web access and repository permissions determine coverage. The standalone helper queries OSV only. It cannot infer production versions or verify that a patch is safe.
- Review unresolved ranges, mutable tags, manual checks and failed lookups. A fixed version listed by an advisory might belong to another release branch. Zero matches cannot establish security.

## Verify the package

```sh
python3 -I -B -m unittest discover -s tests -v
npx skills add . --list
python3 -I -B tests/check_agent_installs.py
```
