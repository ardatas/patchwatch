# JavaScript, TypeScript and web applications

## Reconstruct the dependency graph

Read each workspace manifest and the authoritative lock. Check the package manager version, overrides, resolutions, aliases, optional platform binaries and peer dependencies. Match lock entries to their nearest workspace. Keep browser bundles, server runtimes, development tooling and build-time code distinct. A dev dependency may execute during a production build.

Use the project's existing package manager. In an isolated checkout cross-check the resolved graph with its list or explain command and a frozen install with install hooks disabled. Only use registry audits where disclosure is authorized. Review lifecycle changes, integrity hashes and new sources. Remove unrelated lockfile rewrites and verify another clean install.

## Check the runtime and framework

- Compare Node in CI, local version managers and final images using [Node releases](https://nodejs.org/en/about/previous-releases) and [security announcements](https://nodejs.org/en/blog/vulnerability). Check bundled npm, Corepack or Yarn separately.
- For Next.js check [framework support](https://nextjs.org/support-policy), [advisories](https://github.com/vercel/next.js/security/advisories) and the resolved framework release. Identify App Router, Pages Router, server functions, edge runtimes and standalone output. Check bundled implementations against the framework fix.
- For React compare React, React DOM, the framework and any server-component transport packages against the exact names in [React advisories](https://github.com/react/react/security/advisories). Matching version strings alone are insufficient. Keep coupled versions compatible.
- Check browser-delivered scripts, tag managers, service workers, embedded editors, workers copied after install and CDN resources. Record who controls independent updates. For other frameworks use their own support policy, registry and publisher notices.

## Validate the patch

Build the production bundle, run type and unit checks, and exercise affected rendering or server flows. For browser assets verify version parity between worker and client. For framework changes check caching, redirects, hydration and session behavior where affected. Escalate a required framework migration or a dependency that changes credential handling.
