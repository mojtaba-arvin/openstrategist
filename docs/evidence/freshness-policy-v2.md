# Evidence Freshness Policy v2

Policy version: `2`. This version supersedes v1 for new assessments. It does not rewrite immutable source timestamps, evidence IDs, payloads, or prior ledger digests.

Freshness is derived at assessment time from the source occurrence timestamp. Unknown observation types, missing timestamps, timezone-naive timestamps, and future timestamps remain `not_assessed`; they are never treated as current.

| Evidence kind / observation type | Inclusive freshness window |
|---|---:|
| `human_reported` | 30 days |
| `github.issue.snapshot` | 30 days |
| `github.pull_request.snapshot` | 30 days |
| `pull_request.merged`, `pull_request.opened`, `pull_request.closed` | 30 days |
| `issue.opened`, `issue.closed` | 30 days |
| `github.workflow_run.snapshot` | 14 days |
| `bottleneck.signal` | 14 days |
| `github.commit.snapshot` | 30 days |
| `github.release.snapshot` | 90 days |

## Operational bottleneck signals

A `bottleneck.signal` is eligible for freshness assessment only when it has a valid `occurred_at` source timestamp. Its 14-day window matches the short operational relevance window used for workflow-run observations. The `observed_at` or `recorded_at` capture time does not replace the source occurrence time for source-observed signals.

Freshness is only one eligibility gate. SBD still requires an eligible evidence class, explicit project-specific attribution, a declared objective, a complete falsification test, supporting evidence links, and no unresolved contradictions. A current signal is a hypothesis input, not a causal finding or execution authorization.

## Derived states

- `current`: a supported evidence kind has a valid source timestamp and is within its inclusive age threshold.
- `stale`: a supported evidence kind exceeds its age threshold.
- `not_assessed`: no policy exists for the observation type, its source timestamp is missing/invalid, or the timestamp is in the future.
- `mixed`: a PRA dimension contains more than one freshness state; the summary does not erase the underlying evidence references.

The assessment is deterministic for a fixed source record and assessment timestamp. It never mutates the immutable source record.
