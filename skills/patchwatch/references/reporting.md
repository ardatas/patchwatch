# Review report

Keep a private `patchwatch-report.md` and the machine-readable inventory outside version control unless the user specifies another destination. The helper's Markdown output is a feed summary. Enrich it with the vendor review, deployment evidence and decisions below.

## Executive summary

Name the project, revision, environment, UTC check time, highest confirmed impact and next decision. Show distinct queried versions, matched advisories, confirmed findings, unresolved rows and failed sources separately. Lead with time-sensitive incidents and draft PR links. Never describe a zero-match scan as proof of safety.

## Prioritized findings

Group critical, high, medium and low findings separately. Keep unrated findings visible. Preserve the publisher's severity and record local urgency separately. Prioritize active exploitation and exposed production paths over version age. Keep support gaps, incident response, routine maintenance and unverified claims in separate sections.

Each finding should include the following details.

- A stable numeric ID, component, exact version, environment, advisory identifiers and aliases. The helper derives an ID from the ecosystem, name, version and advisory. Reuse it across repeat scans. Group aliases for the same issue and list all affected locations.
- A one-sentence impact statement, a confidence level and the evidence for applicability. For critical findings identify the affected users or service and the immediate containment decision.
- Repository-relative path and verified line numbers, dependency chain, immutable artifact evidence where available, and dated links to the advisory and release. Quote only the minimum non-sensitive evidence.
- A supported target version, affected files, risk of regression, tests, mitigation if blocked, and rollback. Include why a possible false positive was excluded and what could change the decision.
- Disposition and evidence. Distinguish proposed, locally verified, draft opened, CI pending, merged and verified in deployment.

## Coverage and changes

Provide the full component inventory, source coverage, unreadable files, skipped versions, unresolved tags and missing runtime data. Compare new and removed evidence, changed findings and expiring exceptions. Lost access to a source never closes a finding. If local conventions require holding a version, document the reason and alternative protection. Never silently override an intentional pin.

End with exact validation outcomes, skipped tests, local artifacts and links to any review requests. Keep private details out of public PRs and logs.
