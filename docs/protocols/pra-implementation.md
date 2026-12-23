# Executable Project Reality Assessment

The deterministic PRA runner is `scripts/pra.py`; its output contract is `schemas/pra-run-v1.schema.json`.

## Execution

```sh
python3 -m scripts.pra --registry data/projects/registry.json --ledger data/evidence-ledger/ledger.json --portfolio-manifest data/portfolio/manifest.json --generated-at 2026-12-11T15:00:00Z --output /tmp/pra-run.json
python3 -m unittest tests.test_pra -v
```

The runner emits five independent dimension records for every active/provisional/paused declared Strategic Project. It also emits source-candidate assessments for eligible resources that do not have a project-specific association. A source-candidate assessment is explicitly not a Strategic Project.

## Evidence eligibility

- Project assessments consume only evidence with a current project-specific association to that project.
- Shared, disputed, unattributed, and unknown evidence is not promoted into project-specific findings.
- Evidence whose bundle project claim conflicts with the active registry association remains excluded from project findings and is surfaced in a source-candidate assessment with its record-level attribution state (for example, `disputed`); the registry association itself is not silently rewritten.
- Source-candidate assessments may describe source-level observations but cannot claim project value or project outcomes.
- Value findings require external-observed or human-reported evidence with an explicitly relevant observation type; GitHub activity alone is insufficient. Human-reported evidence may be used only when already available with provenance and an existing authorization basis; do not solicit new owner input.
- Every dimension records evidence IDs, coverage, attribution, freshness, time window, limitations, and a confidence rationale.
- Freshness remains `not_assessed` until a dimension-specific threshold policy is declared.
- Missing objectives and targets remain missing. The runner never creates an aggregate health score.

## Current pilot boundary

The live Project Registry, portfolio manifest, Evidence Ledger manifest, and pinned Evidence Bundle references are the source of truth for current counts and coverage. Do not hardcode snapshot counts in this implementation guide. Every assessment must pin the registry and ledger versions plus its as-of timestamp. A source-candidate assessment is not a Strategic Project; project mapping must remain explicit. Missing objectives and targets remain unknown, and source-candidate results cannot claim project value or outcomes.

## Combined manual run

For the bounded end-to-end operator flow, frozen worked case, and human-review checklist, see [Manual PRA → SBD → NBA run](manual-run.md).
