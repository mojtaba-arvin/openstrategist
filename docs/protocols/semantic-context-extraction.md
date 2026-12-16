# Local semantic-context extraction v1

## Scope and source allowlist

The first implementation is a local-only, deterministic candidate extractor. It does not fetch GitHub content and does not change the default collector. An operator must explicitly supply one transient text field from this allowlist:

- issue.title
- issue.body
- pull_request.title
- pull_request.body

Comments, review text, commit messages, patches, logs, artifacts, source code, profiles, and secrets are not accepted. The source must be a GitHub Issue or pull request in a repository already registered and exclusively attributed to the declared Strategic Project.

## Invocation

Provide one JSON object on standard input and the canonical registry and ledger paths as arguments:

    python3 -m scripts.semantic_context --registry data/projects/registry.json --ledger data/evidence-ledger/ledger.json

The input contains the project/objective IDs, exact source locator, source field, source observation timestamp, the existing source-observed Evidence Ledger ID, and the transient text value. The CLI reads text from stdin only; do not put it in command arguments, a file, an Issue, a PR, or an Actions input. The output is a minimized JSON candidate conforming to schemas/semantic-context-extraction-v1.schema.json.

## Privacy and deterministic behavior

- Input is limited to 8 KiB and 8,192 Unicode code points.
- Unicode is normalized with NFKC before matching. Sensitive spans are replaced in the transient working value before any classifier runs. If a likely secret, email, phone number, or username is detected, the whole observation is rejected with a stable code; no partial extraction is returned.
- The classifier receives only the sanitized value. It uses a closed vocabulary and versioned regular-expression rules. Zero matches produce no_match; more than one match produces ambiguous; exactly one match produces a categorical candidate and offsets into the normalized transient input.
- The output never includes source text, excerpts, redacted values, author identity, or profile data. The digest covers only the minimized output; it is not proof of semantic truth.
- The output references an existing source-observed ledger record and validates exact repository/project attribution. It does not resolve or fetch provider objects.
- Every result requires human review and has eligible_for_projection=false. It is not automatically admitted to the Evidence Ledger, promoted to a bottleneck hypothesis, or used to authorize an action. A separate reviewed Evidence Bundle and exact provenance/freshness checks are required before projection.

## Limitations

This is a conservative vocabulary baseline, not natural-language understanding. It may abstain on valid context and may produce a candidate that a human rejects. A category is not a causal explanation, severity assessment, project bottleneck, or recommendation. Unknown and contradictory evidence must remain explicit. No collector endpoint, permission, or source field is enabled by this implementation.
