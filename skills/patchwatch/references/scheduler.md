# Scheduled package checks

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
