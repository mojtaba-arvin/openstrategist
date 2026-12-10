# Canonical Evidence Bundle contract

## Purpose and versioning

All collectors emit a provider-neutral, versioned Evidence Bundle. The strategic engine consumes this contract and never depends on provider-specific API response shapes.

The machine-readable contract is [`schemas/evidence-bundle.schema.json`](../../schemas/evidence-bundle.schema.json), using JSON Schema Draft 2020-12. The current schema version is `1.0`. A bundle declares its schema version once; each evidence record declares its normalizer version in provenance.

A bundle contains:
- stable bundle and project identifiers;
- creation time and collector identity/version/method;
- per-source coverage declarations;
- zero or more normalized evidence records.

The schema validates structural shape, types, enums, required fields, date-time formats, and class-specific metadata. The runtime validator additionally rejects duplicate `evidence_id` values within one bundle. Semantic truth, authorization, project attribution, and completeness still require domain/protocol checks; JSON Schema does not establish them.

## Evidence classes

- `source_observed`: provider/source observation, such as a GitHub API snapshot or received webhook.
- `external_observed`: observation from a non-repository source such as product analytics or an incident system.
- `human_reported`: structured human context with author and capture method.
- `deterministic_derived`: reproducible calculation with method/version and input evidence references.
- `model_inferred`: model hypothesis/interpretation with model, prompt, input, uncertainty, alternatives where available, and a falsification test.

Model output is never source evidence. The schema requires inference metadata for `model_inferred` and rejects a record carrying the complete inference metadata set when it is relabeled as another evidence class. Derived and human-reported records also have class-specific required metadata.

## Identity and idempotency

- `bundle_id` identifies an export/collection bundle; it is not an evidence identity. A collector may derive it deterministically from the project/source identity, normalized evidence IDs, and declared coverage so an identical snapshot is idempotent; observation timestamps alone should not create a new logical bundle.
- `evidence_id` is stable for the same logical source observation under the same normalization semantics.
- Preserve immutable provider resource/object IDs. Slugs and display names are locators, not stable identities.
- `delivery_id` identifies a provider delivery. It deduplicates a delivery, not necessarily a logical source object; the same logical object may be observed through a later snapshot or correction.
- A repeated `evidence_id` within one bundle is invalid. Across bundles, consumers reconcile by stable evidence identity and source identity; do not assume event ordering.
- Corrections/new snapshots are new observations with explicit `supersedes` references where applicable. Do not silently rewrite history.

## Time semantics

Every timestamp is timezone-aware RFC 3339 date-time:
- `occurred_at`: source-reported event time; may be `null` when unavailable or not meaningful.
- `observed_at`: time the collector observed the source/delivery.
- `recorded_at`: time the evidence was durably recorded in the producing system.
- `created_at`: time the exported bundle was assembled.

Preserve source timestamps and parsing uncertainty. Never fabricate missing times. The three evidence timestamps describe different events and must not be collapsed into one timestamp.

## Provenance and trust

Provenance records acquisition and integrity checks, not semantic truth:
- `capture_method` records CLI, Actions, API snapshot, webhook, human input, external import, deterministic calculation, or model generation.
- `delivery_id` is nullable and applies to delivery-based capture.
- `signature_status` is `verified`, `unverified`, `invalid`, or `not_applicable`.
- `payload_digest` is nullable or a SHA-256 digest in `sha256:<64 lowercase hex characters>` form.
- `collector_version` and `normalizer_version` support reproducibility and migration.

Verified webhook HMAC means the payload matched the configured shared-secret signature; it is not public non-repudiation or proof of complete project history. API snapshots are observations at collection time. A digest detects change relative to a retained digest. A hash chain in one database does not resist privileged rewriting; external checkpoints are deferred pending threat model.

## Coverage and unknowns

Coverage states:
- `complete_for_declared_scope`
- `partial`
- `not_collected`
- `unavailable`
- `not_applicable`
- `unknown`

Bundle-level coverage declares the source and scope observed by a collection attempt. Evidence-level coverage describes the scope relevant to that evidence record. Every coverage entry names its scope; time bounds and cursor may be included when available. Complete means complete only for the declared scope/method/time window.

Never convert absent observations into zero. Permission gaps, API errors, pagination gaps, and unavailable resources must be represented as partial/unavailable/unknown coverage with a reason where known.

## Typed payload requirements

Payloads are intentionally extensible provider-neutral JSON objects. The envelope is stable; payload fields are defined by observation type and normalizer version.

- `human_reported`: requires `author` and `capture_method`.
- `deterministic_derived`: requires `method_id`, `method_version`, `input_evidence_ids`, and `calculated_at`.
- `model_inferred`: requires `model_provider`, `model_name`, `model_version`, `prompt_version`, `input_evidence_ids`, `uncertainty`, and `falsification_test`.

Do not place credentials, private keys, access tokens, or authorization headers in payloads. Apply source-specific minimization/redaction before export.

## Examples and validation

Representative examples are under [`examples/evidence-bundles/`](../../examples/evidence-bundles/):
- GitHub pull request observation.
- Human-reported customer context.
- Deterministic derived metric.
- Model inference.
- External product analytics observation.

Validate bundles locally with the test dependency installed:

```sh
python3 -m pip install --requirement requirements-test.txt
python3 -m scripts.evidence_contract examples/evidence-bundles/*.json
python3 -m unittest discover -s tests -v
```

The same validation is run in pull-request CI. Validation is deterministic for the same schema and bundle. Export never uploads implicitly.

## Compatibility, replay, and privacy

- Breaking changes require a new major schema version and a documented migration.
- Additive optional fields may be introduced only with compatibility tests and explicit normalizer behavior.
- Every normalized record carries a normalizer version; every derived record carries method ID/version and input evidence IDs.
- Replay declares the bundle and protocol version used. Replaying a bundle must not require live provider API access.
- Preserve provenance and coverage through export/import.
- Minimize/redact sensitive payloads and honor source/workspace visibility, retention, and deletion constraints.
