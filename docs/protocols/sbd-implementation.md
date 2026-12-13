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
- the record is source-observed, external-observed, or human-reported (never model-inferred);
- its source is explicitly project-specific to the requested project;
- it references a declared objective;
- it includes a symptom, proposed constraint, causal mechanism, at least one alternative explanation, predicted implication, and a falsification test;
- supporting and contradicting references resolve to eligible project-specific evidence.

PRA dimension labels, repository activity, missing data, and model-inferred suggestions do not by themselves create bottleneck candidates. Model-inferred signals are retained separately as retrieval hints.

## Comparison

Severity, leverage, reversibility, and uncertainty remain separate qualitative fields with rationales. The runner emits only explicit dominance relations when candidates share the same project objective, dimension, and target window and all comparison dimensions are known. Otherwise it returns `insufficient_evidence_to_rank`; no weighted or aggregate score is calculated. Every supporting and contradicting evidence record must also have confirmed project-specific attribution and `freshness_state: current`; `stale`, `unknown`, or `not_assessed` evidence blocks ranking. The current ledger schema emits only `not_assessed` until a dimension-specific freshness policy is declared, so multi-candidate ranking is intentionally unavailable in the current pilot.

## Current pilot boundary

The OpenStrategist pilot has no declared objectives and its evidence ledger is initially empty. The expected initial SBD result is zero bottleneck hypotheses, `no_defensible_hypothesis`, and an explicit request to declare an objective and collect objective-linked evidence. This is not a finding that a bottleneck exists or that the project is failing.
