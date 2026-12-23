# Manual PRA → SBD → NBA run (under 30 minutes)

This is the operator quick-start for a bounded, single-project assessment. The full normative procedures remain in [PRA](project-reality-assessment.md), [SBD](strategic-bottleneck-detection.md), and [NBA](next-best-action.md); executable details are in their implementation guides.

## Safety and scope

- The runner is local and read-only with respect to the project. It makes no network or model calls, requires no LLM/API key, and writes report files only to the output directory supplied by the operator.
- It does not create a Decision Record, grant execution authorization, change a repository, or execute a recommendation.
- A Strategic Project is the unit of assessment; a repository is only one possible source resource.
- Model-generated suggestions remain model-inferred hints. They are never source evidence and cannot verify themselves.
- Preserve missing, contradictory, rejected, null, unchanged, and non-attributable results. "No defensible hypothesis", "insufficient evidence", "defer", and "no action" are valid outputs.
- Private repositories and newly collected non-public evidence are out of scope. Use human-reported evidence only when it is already available as authorized user-side evidence with provenance; do not solicit new owner input or require a consent form. The only required target-owner action is installing the read-only GitHub App. Do not put personal/customer data, credentials, private communications, or raw source text into public fixtures or reports.

## 25-minute operator budget

| Step | Target time | Operator action |
|---|---:|---|
| Scope and input check | 3 min | Verify the evidence-backed project ID, objective, lifecycle context, evidence references, existing authorization, and declared decision question. If a fact is not already supported, preserve it as unknown; do not ask the target owner to enter it. |
| Deterministic run | 2 min | Execute the single runner command below. |
| PRA review | 5 min | Review all five independent dimensions, support labels, contradictions, attribution, coverage, freshness, and evidence gaps. |
| SBD review | 5 min | Check symptom/cause separation, alternatives, causal mechanism, falsification test, and whether ranking is defensible. |
| NBA review | 5 min | Compare options including evidence gathering, defer, and no action; inspect costs, risks, reversibility, dependencies, and review trigger. |
| Internal reviewer disposition | 5 min | Record accept/modify/reject/defer/no-action/not-reviewed and rationale in OpenStrategist's separate Decision Record process. This is internal review, not target-owner data entry, and grants no execution authorization. |

The budget is for one bounded project and a small, preselected evidence set. Larger ledgers or additional human research are outside this timebox; narrow the input scope rather than skipping protocol checks.

## Reproducible worked case

The fixture is synthetic and intentionally small. It demonstrates protocol behavior, not customer evidence, a real business-impact claim, or Gate 1 validation.

| Input | Frozen reference |
|---|---|
| Project | `example-strategic-project` |
| Objective | `objective-adoption` |
| Evidence Bundle | `github-bundle:manual-protocol-example-v1` |
| Evidence record | `evidence-manual-signal-001` |
| Evidence class | `human_reported` |
| Observation | `bottleneck.signal` |
| Project/source mapping | `association-example-project` in the fixture registry |
| Fixed assessment time | `2026-12-07T10:00:00Z` |

The timestamps are deliberately fixed so the fixture's freshness and run IDs are reproducible. They are not a current assessment timestamp. The case contains one synthetic, pre-existing user-side human-reported signal, one explicit alternative explanation, and a falsification test. It is not a request to collect a new maintainer report. It does not claim that the proposed business value is established.

Run from the repository root:

```sh
python3 -m scripts.run_manual_protocols \
  --registry examples/manual-protocol-run/project-registry.json \
  --portfolio-manifest examples/manual-protocol-run/portfolio-manifest.json \
  --bundle examples/manual-protocol-run/evidence-bundle.json \
  --project-id example-strategic-project \
  --generated-at 2026-12-07T10:00:00Z \
  --output-dir /tmp/openstrategist-manual-run
```

The runner validates the bundle, builds a bounded Evidence Ledger, then runs PRA → SBD → NBA against the same registry and ledger. It prints the input digest, run IDs, candidate count, comparison result, recommendation, and explicit false values for decision-record/authorization creation.

Expected behavior for this fixture:

- PRA emits five independent dimension records and keeps evidence references traceable to the frozen bundle.
- SBD emits one **proposed** hypothesis, links it to `evidence-manual-signal-001`, and does not rank a single candidate against itself.
- NBA recommends a bounded falsification test rather than a direct intervention; a no-action option remains present.
- The proposal has no Decision Record and no execution authorization. An internal OpenStrategist reviewer may separately record a disposition. That internal disposition is not the Gate 1 maintainer-approved change; Gate 1 counts only a normal GitHub maintainer event linked to P3, without a manual confirmation form.

Output files:

- `evidence-ledger.json`
- `pra-run.json`
- `sbd-run.json`
- `decision-proposal.json`

## Validation

Install the repository's declared Python requirements, then run:

```sh
python3 -m unittest tests.test_pra tests.test_sbd tests.test_nba tests.test_manual_protocol_run -v
```

The frozen fixture and end-to-end test validate the schemas, evidence linkage, deterministic run IDs, five PRA dimensions, SBD hypothesis, NBA option boundary, and absence of execution authorization.

## Operator checklist

1. Verify the project boundary, objective, lifecycle stratum, and decision-owner reference from the existing Project Registry and already-available user-side evidence; do not infer them from repository activity. If unsupported, preserve unknown and do not request owner data entry.
2. Confirm every evidence reference resolves to the same project and declared time window. Preserve shared, disputed, unattributed, stale, and unknown evidence as such.
3. Review all five PRA dimensions independently. Do not calculate an aggregate project-health score.
4. For every SBD candidate, inspect the symptom, proposed constraint, causal mechanism, support, contradictions, alternatives, and falsification condition. Rank at most five; return insufficient evidence when comparison is not defensible.
5. For NBA, compare at least two serious options, including status quo/no action where relevant. Keep costs, risks, reversibility, dependencies, and uncertainty explicit.
6. Record the internal OpenStrategist reviewer disposition separately. Rejection, modification, deferral, no action, and no response are valid outcomes; this is not a target-owner form or a target-repository write.
7. This pilot never executes an action. Any future execution requires a separate, explicitly authorized governance path outside this runner and outside Gate 1; do not turn that future path into a manual owner step for this pilot.
8. Schedule the review trigger and outcome horizon before any intervention. Never reconstruct a missing baseline or counterfactual after the fact.

## Deterministic factual verification

For every factual repository claim used to support a hypothesis or option:

1. Pin the repository immutable ID and exact commit SHA (or the immutable source-object ID) plus observation time. A branch name or a model summary is not an immutable reference.
2. Verify the claim against that exact object using deterministic inspection: for example, `git cat-file -e <sha>^{commit}`, `git show <sha>:<path>`, `git grep -n <pattern> <sha> -- <path>`, a static-analysis/test run at the pinned SHA, or a reproducible calculation over named input digests.
3. Record the verifier/tool version, exact command or query, exit status, output digest, and the Evidence ID that carries the result. If the object cannot be resolved or the check is inconclusive, label the claim unknown/blocked and request evidence; do not infer a pass.
4. Keep model-generated statements labeled `model_inferred`. They may suggest what to inspect, but cannot verify their own factual claims or become supporting source evidence.

The repository's deterministic traceability components are `scripts/decision_claims.py` and `scripts/decision_output_audit.py`; they preserve unresolved references as blockers rather than converting them into support.

## Output contracts

The machine-readable output templates are the versioned schemas: [PRA run](../../schemas/pra-run-v1.schema.json), [SBD run](../../schemas/sbd-run-v1.schema.json), [NBA proposal](../../schemas/decision-proposal-v1.schema.json), and [Decision Record](../../schemas/decision-record.schema.json). The manual runner creates only the first three; an optional internal OpenStrategist Decision Record is a separate reviewer-disposition artifact. It is not target-owner input and is not execution authorization.

## Automation maturity

- **Level 1 — Manual protocols:** a person executes the documented procedures and records complete, traceable results. This guide and the synthetic fixture demonstrate this internal operator level; target repository owners do not run the CLI or enter data.
- **Level 2 — Automation-assisted judgment:** evidence collection and deterministic calculations may be automated; models may produce bounded hypotheses/proposals; deterministic checks verify factual claims and route exceptions/red lines to a human. Model output never becomes source evidence.
- **Level 3 — Autonomous action:** not enabled by these protocols. It requires empirical Gate 1 validation, explicit governance, bounded authority, reversibility controls, and independent safety evidence. Green CI or successful ingestion is not sufficient justification.
