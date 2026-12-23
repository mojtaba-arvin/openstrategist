# Executable Strategic Bottleneck Detection

The SBD runner is `scripts/sbd.py`; its output contract is `schemas/sbd-run-v1.schema.json`.

## Execution

```sh
python3 -m scripts.sbd --registry data/projects/registry.json --ledger data/evidence-ledger/ledger.json --pra-run /path/to/pra-run.json --project-id project-openstrategist-demo --output /tmp/sbd-run.json
python3 -m unittest tests.test_sbd -v
```

The evidence-processing projection runs SBD after PRA for every declared active/provisional/paused project and includes the versioned SBD report in the processing artifact.

## Candidate eligibility

SBD only creates a candidate from an explicit `bottleneck.signal` record when:
- the record is source-observed, external-observed, or human-reported (never model-inferred); human-reported records must already exist in authorized user-side evidence; do not solicit new target-owner input;
- its source is explicitly project-specific to the requested project;
- it references a declared objective;
- it includes a symptom, proposed constraint, causal mechanism, at least one alternative explanation, predicted implication, and a falsification test;
- supporting and contradicting references resolve to eligible project-specific evidence.

PRA dimension labels, repository activity, missing data, and model-inferred suggestions do not by themselves create bottleneck candidates. Model-inferred signals are retained separately as retrieval hints.

## Comparison

Severity, leverage, reversibility, and uncertainty remain separate qualitative fields with rationales. The runner emits only explicit dominance relations when candidates share the same project objective, dimension, and target window and all comparison dimensions are known. Otherwise it returns `insufficient_evidence_to_rank`; no weighted or aggregate score is calculated. Every supporting and contradicting evidence record must also have confirmed project-specific attribution and `freshness_state: current`; `stale`, `unknown`, or `not_assessed` evidence blocks ranking. Freshness is derived at assessment time under the versioned policy in `docs/evidence/freshness-policy-v2.md`. In v2, source-observed `bottleneck.signal` records use a 14-day inclusive window from `occurred_at`; unknown observation types and records without valid source timestamps remain `not_assessed`. A source-observed signal becomes a candidate only after attribution, freshness, falsification, and evidence-link gates pass.

## Current pilot boundary

The live Project Registry, Evidence Ledger manifest, ingestion/reconciliation reports, and pinned evidence references are authoritative for current coverage. This guide deliberately avoids hardcoded bundle or record counts because ingestion and compaction evolve. The current replay must be inspected at its pinned registry/ledger SHA and as-of time before a project-level finding is made.

Do not substitute repository activity, open Issue count, missing measurement contracts, CI results, or model-generated interpretations for an objective-linked project symptom. Human-reported signals may be used only when already present in authorized user-side evidence; no new target-owner data entry is requested. This is an evidence-sufficiency result, not a finding that the project is failing.

## Combined manual run

For the bounded end-to-end operator flow, frozen worked case, and human-review checklist, see [Manual PRA → SBD → NBA run](manual-run.md).
