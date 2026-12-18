# Go modules and binaries

Locate every go.mod, go.work, replacement, exclusion, vendored module tree and toolchain directive. A go.sum entry can be historical. A module minimum may differ from the selected version. Use trusted build metadata or a read-only resolved graph and record platform, build tags, cgo and toolchain.

Check the [Go vulnerability database](https://pkg.go.dev/vuln/), [security policy](https://go.dev/security/) and [release history](https://go.dev/doc/devel/release). Include the standard library and compiler even when module versions are unchanged. Verify module path suffixes, pseudo-versions and forks before selecting a patch.

Preserve checksum validation and private module routing. Avoid broad upgrades and implicit downloads of new toolchains. Rebuild the relevant binaries in isolation, inspect embedded module information, and run tests for affected targets. A patched builder alone does not update an existing binary.
