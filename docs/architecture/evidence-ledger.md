# Evidence ledger and temporal projections

## Contract and storage

The canonical payload contract is `schemas/evidence-ledger-v1.schema.json`. The stable repository entry point is `data/evidence-ledger/ledger.json`: it may contain a legacy plain ledger or a versioned gzip-storage manifest validated by `schemas/evidence-ledger-storage-manifest-v1.schema.json`. The compressed payload is stored beside it as `ledger.json.gz`; accepted source bundles remain immutable inputs and are not rewritten by normalization.

`scripts/evidence_ledger.py` validates every bundle against the Evidence Bundle schema, runtime contract, and privacy audit before normalizing it. The ledger retains bundle digests, exact evidence provenance, source IDs, evidence class, timestamps, coverage, payload, and supersession links. `scripts.evidence_ledger_storage` verifies the canonical ledger digest and compressed-payload SHA-256 on read; it accepts legacy plain JSON during migration and writes deterministic gzip payloads so the Git blob remains below GitHub's single-file size limit.

## Identity, replay, and corrections

- Bundle IDs and evidence IDs are immutable logical identities.
- Replaying the same bundle is idempotent.
- Repeating the same evidence record in another bundle adds bundle provenance without duplicating the logical record.
- Reusing an evidence ID with different content is rejected; corrections use a new evidence ID and an explicit `supersedes` reference.
- Prior records are retained; supersession never deletes or rewrites history.
- The canonical ledger digest is computed from sorted, canonical JSON.

## Attribution, freshness, and metrics

Attribution is resolved only through the explicit project registry. A bundle's declared project ID is retained as provenance but is not treated as proof of project membership. Shared, disputed, unattributed, and unknown records remain separate. Freshness is marked `not_assessed` until a dimension-specific policy exists.

Every metric records formula version, cohort, time window, value/unit, source evidence IDs, source bundle IDs, missing-data semantics, and limitations. Metrics count observed records only; missing observations are never converted to zero. Provider API access is outside this module.

## Replay

```sh
python3 -m scripts.evidence_ledger --evidence-dir data/ingestion/github --project-registry data/projects/registry.json --existing-ledger data/evidence-ledger/ledger.json --output /tmp/evidence-ledger.json
python3 -m unittest tests.test_evidence_ledger -v
```
