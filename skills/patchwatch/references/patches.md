# Patch workflow

Plan [run cleanup](cleanup.md) before installing dependencies. Keep candidate branches, changes and test evidence recoverable on every exit. The coordinator handles cleanup after all workers finish.

| Mode | Authorization and stopping point |
|---|---|
| Report only | Return findings and proposed changes. Stop there. |
| Ask first | Bundle the proposals into one decision. Ask which items to apply, whether to push and whether to open a draft PR. Apply only the chosen scope. Local-only approval ends after testing. |
| Automatic draft PR (default) | Within the authorized repository and push scope, proceed without per-fix approval. Only compatible stable patch releases addressing confirmed security findings qualify. Defer everything else to review. |

Use automatic mode for patch work unless the user selects another mode. An inspection-only task, unavailable write access, or an ambiguous destination ends with a report. Installation alone grants no permission.

Require a verified affected version, a publisher-confirmed fix, a supported release line and a compatible change. For SemVer require identical major and minor numbers and a higher patch number. For other schemes require explicit vendor evidence of a compatible maintenance patch. Never automatically mix routine updates into a security PR. Group only tightly coupled fixes.

In automatic mode exclude major or minor jumps, 0.x releases, pre-releases, floating tags, new dependencies or registries, changes to privileges or lifecycle scripts, migrations, incident response and changes to authentication, payments or sensitive data handling. Verify the publisher and release notes. Defer any change whose compatibility, safety or coverage is uncertain.

## Before editing

Resolve the finding ID to the specific installed version, advisory, dependency path and environment. Record any pre-existing test failure. Honor deliberate version holds, explain the residual risk and propose alternatives. Check whether a base image or upstream framework already supplies the fix. If a separate historical replay is expressly authorized, isolate both branches, label the draft clearly and never target the default branch.

## Verification and publication

1. Confirm the checkout, base, remote owner and permitted destination. Respect fork-only workflows. Preserve unrelated edits using a clean isolated checkout or branch. Check for an existing equivalent PR or branch first. Avoid duplicate proposals across runs.
2. Select the smallest supported change resolving all relevant advisories. Prefer a direct parent update for transitive packages. Use the existing package manager and lockfile format. Avoid broad upgrades, forced resolution and unreviewed install hooks. Use a sandbox without production secrets for package installs, builds and tests.
3. Review the diff for unexpected packages, integrity changes, sources, scripts, permission changes and unrelated churn. Rebuild the inventory and recheck affected advisories against the resolved tree. Run relevant project tests, build and compatibility checks. If checks fail, are absent, or leave relevant uncertainties, stop before automatic publishing. A partial advisory check for the changed component also blocks automatic publishing. Report the blocker and preserve the local diff.
4. For authorized pushes, commit only the reviewed files on a dedicated branch and push to the approved remote. In automatic mode create the draft PR or MR immediately after the authorized push. Verify the base and head. If draft creation fails, record the branch and error instead of repeating the push. Include evidence links, version changes, validation, remaining risks and rollback. Include the finding ID and exact base revision. Keep private details out of public descriptions. Never force-push, push directly to the default branch, merge or deploy as part of this mode.
5. If creation times out or returns an ambiguous error, check for an existing PR by exact head and base before retrying. Verify the remote commit and PR URL. Report local, pushed, CI and deployed states separately. Flag pending CI. A merged dependency change still requires rollout and runtime verification.
