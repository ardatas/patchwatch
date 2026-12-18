# Delivery and runtime

Track source revision → build inputs → immutable artifact → active deployment. Record traffic splits and rollbacks. Read only authorized version metadata. Never dump a service configuration containing credentials.

| Surface | Evidence to collect | Decision |
| --- | --- | --- |
| Containers | Every build stage, final image digest, distribution release, SBOM, OS packages and copied tools | Compare vendor errata with full package revisions. Confirm backports. Rebuild and verify the resulting digest. |
| CI | Workflow actions, reusable workflows, runner images, downloaded tools and service containers | Resolve mutable tags to commits and published releases. Verify ownership and [GitHub advisories](https://github.com/advisories). Record historical runs separately. |
| Cloud builds | Builder images, project scripts, buildpacks and caches | Check platform bulletins and rebuild requirements. A moving tag cannot establish the version used in a past build. |
| Infrastructure | Terraform providers and module sources, charts, controllers and managed add-ons | Distinguish a locked provider from a service version. Keep state operations and migrations outside automatic updates. |
| Managed products | Exact service tier, region, release channel and maintenance window | Determine provider versus customer responsibility from vendor incidents and maintenance notices. |

For a suspected compromised release, identify build and execution windows from existing logs. Flag containment and potential credential rotation for the owner. Never rerun suspect installers to establish exposure.

Before pushing, inspect workflow triggers for branch pushes, PRs and downstream deployments. Defer if the branch could deploy or expose secrets. Report missing native test tools as environment gaps. Use an isolated tool installation and rerun affected tests without weakening them.
