# DecisionClaim evidence traceability

## Purpose

A DecisionClaim is a bounded statement emitted by an assessment planner. It is not a human decision, execution authorization, or proof of customer/project success. A claim is decision-ready only when its evidence lineage, source identity, schema, planner, policy context, and journal integrity can be independently checked.

## Claim boundary

- A \`source_candidate\` claim is about observations from one exact immutable GitHub repository ID. It does not declare that repository to be a Strategic Project.
- A \`strategic_project\` claim is accepted only when every referenced record has active, exact \`project_specific\` attribution to that project in the explicit project registry. Bundle project IDs are retained as provenance and are not an attribution authority. Shared, disputed, or unattributed records fail closed for project claims.
- Unknown dimensions do not become claims. Missing evidence remains unknown; it is not zero, failure, or success.
- Partial source coverage is retained as a limitation. It is never silently promoted to complete coverage.

## Evidence reference contract

Every evidence reference carries:

- Immutable Evidence ID and provider/resource/object identity.
- Query hash for the collection scope and pagination boundary.
- Result hash, equal to the normalized payload digest, plus the immutable ledger record digest.
- Every source bundle ID and bundle digest that contains the evidence, its schema version, collector version, normalizer version, coverage status, and cursor.
- Observed and recorded timestamps, evidence class, and current attribution state.

The collector now captures a query hash over the exact normalized GET request URL, GitHub API version, repository identity, page bound, coverage result, and final pagination cursor. Before a captured hash is accepted, the verifier checks that the descriptor's repository ID, registry locator, HTTP method, API version, endpoint path, endpoint parameters, scope, coverage status, reason, and cursor agree with the evidence and bundle. The hash identifies the request contract and pagination boundary; it is not a signature of GitHub's response body. The normalized payload digest is the result hash.

Exact-resource captures such as `exact:pull_request:<number>` and `exact:issue:<number>` are accepted only when the evidence object's type and payload number match the scope and the captured request URL resolves to that exact resource endpoint. An exact capture never widens into a repository-wide collection scope.

## Legacy evidence

The accepted 20-repository corpus predates captured query hashes. A legacy query hash may be reconstructed only for the pinned collector contract \`0.1.0\` and only from the known endpoint/parameter contract plus the stored coverage status, reason, and cursor. Such a hash is labelled \`reconstructed\`, never \`captured\`. Unknown collector versions, missing scope mappings, or missing coverage records block the claim.

New captures carry \`captured\` query hashes in bundle coverage. The evidence ledger preserves them per capture, including repeated captures of the same normalized Evidence ID.

## Version and integrity envelope

Each claim records:

- Assessment planner name, protocol version, run ID, and the GitHub build SHA when available.
- Autonomy policy ID, schema version, canonical policy digest, and status. This is execution-boundary context only; it does not grant authorization.
- Evidence ledger ID, schema version, normalizer version, and verified ledger digest.
- Current Evidence Bundle and ledger schema versions and SHA-256 fingerprints, plus validation time and freshness state.
- Per-record payload/result digest, record digest, and per-bundle digest.

The builder revalidates the current Evidence Bundle and ledger schemas, ledger digest, bundle digests, record digests, payload digests, Evidence ID resolution, source/subject consistency, and project attribution before assigning a traceability status.

## Traceability states

| State | Meaning |
|---|---|
| \`captured\` | Every evidence reference has a collector-captured query hash and all integrity/source/schema checks pass. |
| \`reconstructed\` | All checks pass, but at least one legacy query hash was deterministically reconstructed from the pinned collector contract. |
| \`blocked\` | A required reference, digest, query, source, schema, or attribution check is missing, invalid, stale, or mismatched. |

A blocked claim is never executable or decision-ready. The manifest reports both overall traceability ratio (\`captured + reconstructed\`) and captured-query ratio separately so reconstructed legacy provenance is not confused with an original request capture.
