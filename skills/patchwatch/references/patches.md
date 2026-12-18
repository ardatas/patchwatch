# Patch workflow

| Mode | Authorization and stopping point |
|---|---|
| Report only | Return findings and proposed changes. Stop there. |
| Ask first (default) | Bundle the proposals into one decision. Ask which items to apply, whether to push and whether to open a draft PR. Apply only the chosen scope. Local-only approval ends after testing. |
| Automatic draft PR | Requires explicit user opt-in for the repository, destination and cadence. Only compatible stable patch releases addressing confirmed security findings qualify. Defer everything else to review. |

In automatic mode exclude major or minor jumps, 0.x releases, pre-releases, floating tags, new dependencies or registries, changes to privileges or lifecycle scripts, migrations, incident response and changes to authentication, payments or sensitive data handling. Verify the publisher and release notes. Defer any change whose compatibility, safety or coverage is uncertain.

1. Confirm the checkout, base, remote owner and permitted destination. Respect fork-only workflows. Preserve unrelated edits using a clean isolated checkout or branch. Check for an existing equivalent PR or branch first. Avoid duplicate proposals across runs.
2. Select the smallest supported change resolving all relevant advisories. Prefer a direct parent update for transitive packages. Use the existing package manager and lockfile format. Avoid broad upgrades, forced resolution and unreviewed install hooks. Use a sandbox without production secrets for package installs, builds and tests.
3. Review the diff for unexpected packages, integrity changes, sources, scripts, permission changes and unrelated churn. Rebuild the inventory and recheck affected advisories against the resolved tree. Run relevant project tests, build and compatibility checks. If checks fail, are absent, or leave relevant uncertainties, stop before automatic publishing. Report the blocker and preserve the local diff.
4. For authorized pushes, commit only the reviewed files on a dedicated branch and push to the approved remote. Open a draft PR or MR only when authorized. Include evidence links, version changes, validation, remaining risks and rollback. Keep private details out of public descriptions. Never force-push, push directly to the default branch, merge or deploy as part of this mode.
5. Verify the remote commit and PR URL. Report local, pushed, CI and deployed states separately. Flag pending CI. A merged dependency change still requires rollout and runtime verification.
