# Additional stacks

Use the same evidence standard when the helper marks a file for review or has no parser. Identify the owner, supported branches, official security channel and release history. Explain which checks required manual work.

| Stack | Look beyond the top-level manifest | Verify with |
| --- | --- | --- |
| Rust | Cargo.lock, workspace patches, source replacements, rust-toolchain, feature flags, build scripts | [RustSec](https://rustsec.org/advisories/), crate releases and toolchain notices |
| JVM | Parent POMs, BOMs, effective dependency constraints, Gradle wrappers, plugins, JDK vendor and installed revision | Framework bulletins, Maven coordinates and vendor JDK errata |
| .NET | Central package props, runtime packs, SDK selection and resolved assets per target framework | [Microsoft guidance](https://msrc.microsoft.com/update-guide/) and NuGet advisories |
| Ruby or PHP | Interpreter, extensions, platform-specific gems, Composer plugins and development groups | [Ruby advisories](https://www.ruby-lang.org/en/news/), [Packagist](https://packagist.org/security-advisories/) and framework support policies |
| Mobile, native or embedded | SDKs, package resolutions, vendored libraries, firmware and build images | Platform bulletins, component release histories and shipped binary metadata |

If identity, version semantics or publisher support remains unclear, record the gap and next evidence needed. Avoid guessing a version range or substituting a similar package. Keep unresolved changes in manual review.
