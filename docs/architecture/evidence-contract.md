# Canonical Evidence Bundle contract

## Purpose and evidence classes
All collectors emit a provider-neutral, versioned contract. The strategic engine never consumes provider-specific API shapes.

- `source_observed`: provider/source observation.
- `external_observed`: non-repository observation.
- `human_reported`: structured human context with author/capture method.
- `deterministic_derived`: reproducible calculation with method/version and input references.
- `model_inferred`: model hypothesis/interpretation; separate from source evidence.

## Illustrative envelope
```json
{
  "schema_version": "1.0",
  "evidence_id": "stable-id",
  "project_id": "project-id",
  "source": {
    "provider": "github",
    "connection_id": "connection-id",
    "resource_type": "repository",
    "resource_id": "immutable-provider-id",
    "object_type": "pull_request",
    "object_id": "provider-object-id"
  },
  "evidence_class": "source_observed",
  "observation_type": "pull_request.merged",
  "occurred_at": "2026-12-06T10:00:00Z",
  "observed_at": "2026-12-06T10:00:04Z",
  "recorded_at": "2026-12-06T10:00:05Z",
  "provenance": {
    "capture_method": "webhook",
    "delivery_id": "provider-delivery-id",
    "signature_status": "verified",
    "payload_digest": "sha256:...",
    "collector_version": "0.1.0",
    "normalizer_version": "1"
  },
  "coverage": {
    "scope": "repository-events",
    "status": "partial",
    "reason": "initial-backfill-not-run"
  },
  "payload": {},
  "supersedes": null
}
```
Illustrative only; Issue #10 owns the machine-readable schema and compatibility tests.

## Identity and idempotency
Evidence identity is stable for the same source observation and normalization semantics. Preserve immutable provider IDs. Delivery ID deduplicates a delivery, not necessarily the logical source object. Corrections/new snapshots are new observations with explicit supersession; do not silently rewrite history.

## Time semantics
- `occurred_at`: source-reported event time; may be absent/approximate.
- `observed_at`: time collector observed source/delivery.
- `recorded_at`: time durably recorded.
Use timezone-aware UTC. Preserve source timestamp and parsing uncertainty; never fabricate missing times.

## Provenance and trust
Provenance records acquisition and integrity checks, not semantic truth. Verified webhook HMAC means payload matched the configured shared-secret signature; it is not public non-repudiation or proof of complete project history. API snapshots are observations at collection time. A digest detects change relative to a retained digest. A hash chain in one database does not resist privileged rewriting; external checkpoints are deferred pending threat model.

## Coverage and unknowns
States: `complete_for_declared_scope`, `partial`, `not_collected`, `unavailable`, `not_applicable`, `unknown`. Every state names scope and time range. Complete means complete only for declared scope/method. Never convert absent observations into zero.

## Derived/inferred records
Derived records include method ID/version, input evidence IDs, cohort/window, and calculation time. Inferences include model/provider/version where available, prompt/policy version, input IDs, uncertainty, alternatives, and falsification test. Model output is not source evidence.

## Versioning, replay, privacy
Every bundle declares schema version; normalized records declare normalizer version. Breaking changes require major version and migration. Export retains provenance/coverage. Replay declares bundle and protocol version. Minimize/redact sensitive payloads; export never uploads implicitly.
