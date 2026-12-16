# Evidence Freshness Policy v1

This policy assigns a bounded freshness window to evidence classes used by PRA and SBD. Freshness is derived at assessment time; it does not rewrite the immutable Evidence Bundle, evidence payload, source timestamp, evidence ID, or record digest.

| Evidence kind | Maximum age | Basis |
| --- | ---: | --- |
| Human-reported evidence | 30 days | `occurred_at`; if absent, the explicit intake/capture time in `observed_at` |
| GitHub issue snapshot/event (including legacy `issue.opened` and `issue.closed`) | 30 days | `occurred_at` |
| GitHub pull-request snapshot/event (including legacy `pull_request.merged`, `pull_request.opened`, and `pull_request.closed`) | 30 days | `occurred_at` |
| GitHub workflow-run snapshot | 14 days | `occurred_at` |
| GitHub commit snapshot | 30 days | `occurred_at` |
| GitHub release snapshot | 90 days | `occurred_at` |

The assessment timestamp is an explicit timezone-aware input. For human-reported records, the intake timestamp assesses freshness of the report itself, not the start date of the underlying symptom. A caller replaying a projection must supply the same `--assessment-at` value to reproduce the same freshness states and projection identity. An omitted CLI value means a new assessment at current UTC time, not a replay of a prior assessment.

## State semantics

- `current`: a supported evidence kind has a valid source timestamp and is within its inclusive age threshold.
- `stale`: a supported evidence kind exceeds its age threshold.
- `not_assessed`: no policy exists for the observation type, its source timestamp is missing/invalid, or the timestamp is in the future. This is not equivalent to current.
- `mixed`: a PRA dimension contains more than one freshness state; the summary does not erase the underlying evidence references.
- Contradiction is a relation between evidence claims and remains represented by supporting/contradicting IDs and claim labels; it is not a freshness state.
- Incomplete collection remains represented by its original coverage status and reason. It is not converted into stale or complete evidence.
- Missing evidence remains an absence/coverage gap and triggers an evidence request; it is never fabricated as an observation.

SBD only accepts a bottleneck signal and its linked support/contradiction records when all are current and explicitly project-specific. Non-current records remain in the ledger and are reported as rejected signal evidence; they are not silently discarded from source history.

Policy version: `1`.
