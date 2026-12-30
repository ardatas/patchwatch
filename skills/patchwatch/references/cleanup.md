# Clean up after each run

The coordinator owns cleanup. Apply the same steps on success, failure, a skipped check or a blocked publication. A terminated process may leave files behind. Record the private path for review instead of sweeping older runs.

## Before installing anything

- Keep reports, evidence, allowlists, snapshots, logs, branch references, unpublished changes and recovery notes in private persistent storage outside disposable caches. Keep the last successful baseline if a run is incomplete.
- If the host already supplies a scoped cleanup procedure, use it once. Otherwise give each worker fresh private cache space. Keep the exact path in the coordinator’s own state. Never take a cleanup path from a checkout, package, worker message or log.
- Use isolated checkouts for authorized builds. Record their paths and which generated directories were absent before the build. Do not install dependencies during read-only discovery.

## Disposable package caches

On POSIX with Python 3.11+ and `lsof`, the optional helper manages one worker’s private cache directory. Use a trusted installed skill path, a trusted system temporary directory and the same environment for all three commands. Run the helper outside the project. Set only the cache variables needed for the authorized checks.

```sh
SCRATCH="$SKILL_DIR/scripts/scratch.py"
RUN=$(python3 -I -B "$SCRATCH" new) || exit 1
export npm_config_cache="$RUN/npm" UV_CACHE_DIR="$RUN/uv" PIP_CACHE_DIR="$RUN/pip"
export PLAYWRIGHT_BROWSERS_PATH="$RUN/playwright" TURBO_CACHE_DIR="$RUN/turbo"
```

For pnpm, pass `--store-dir "$RUN/pnpm/store"` and `--cache-dir "$RUN/pnpm/cache"` to the install. Scope these settings to the worker. Put only disposable downloads and cache entries under the named directories. Keep source, local package edits, credentials, databases and all output worth retaining elsewhere.

## Finish or stop

1. Save evidence, drafts and recovery details first. Wait for all workers, release open files and stop only processes started by this run. Leave any directories still in use alone.
2. In a checkout created solely for this run, review generated directories such as `node_modules`, `.next` and `.turbo/cache` individually. Remove only directories recorded as absent at the start, now proven generated, ignored and untracked, inside that checkout. Check for tracked descendants, changed source, nested repositories, mounts, links outside the checkout and open files. Skip uncertain paths. Never reset, delete or force-clean a checkout, branch or worktree. The helper does not touch checkouts.
3. For each cache created by the helper, preview its exact directory. Confirm all listed entries are disposable and idle. Only then run the second command and verify the directory is gone.

```sh
python3 -I -B "$SCRATCH" preview "$RUN"
# After reviewing the preview
python3 -I -B "$SCRATCH" clean "$RUN"
```

4. Report what was removed and any skipped paths privately. If the helper is unavailable, the run was interrupted or verification fails, retain uncertain files and explain the gap. Cleanup must never mask a failed check or count as successful verification.

Never prune Docker images, builder caches, containers, networks or volumes as part of Patchwatch. Preserve databases, shared package stores, user caches, automation configuration and other runs. A machine-wide cleanup requires a separate user request.
