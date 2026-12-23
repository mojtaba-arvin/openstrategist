# Validation gates

Gates are evidence requirements, not calendar deadlines. A gate passes only when its required evidence exists, is reproducible, and its limitations are published. Issue milestones group work toward these gates; closing issues or completing implementation is not itself a gate pass.

## Gate 0 — Protocol and evidence readiness

The frozen Gate 1 sampling and evaluation contract is [Pilot Evaluation Contract v1.0](pilot-evaluation-contract-v1.md), with one schema-validated case record per screened project. The schema and temporal/integrity validator are covered by `tests/test_pilot_protocol.py`.

Required:
- Strategic Project domain and the three lifecycle strata (Exploration / Validation; Active Development / Growth; Maintenance / Transition) are defined before pilot selection.
- Sampling, recruitment, inclusion/exclusion, privacy/consent, and baseline-missingness rules are versioned before outcomes are observed.
- Canonical Evidence Bundle, provenance, attribution, coverage, freshness, and uncertainty semantics are versioned.
- PRA, SBD, and NBA define inputs, outputs, support labels, contradictions, falsification, and rejection conditions.
- Each protocol has a useful Markdown procedure and template executable manually in under 30 minutes on a bounded case.
- Factual claims are independently verified with deterministic checks; model-inferred content remains labeled as inference and is never promoted to source evidence by another model.
- Decision-quality, counterfactual, baseline, outcome-quality, and attribution records are separate and replayable.
- Repeatable local-first collection/replay exists; GitHub remains one connector and a repository is not treated as the Strategic Project.
- Research premises are verified with exact source locators or marked unresolved.

Fail if protocol outputs cannot be reproduced from declared inputs, material claims cannot be traced to evidence/assumptions, or a protocol cannot be executed manually into a useful output.

## Gate 1 — Strategic-judgment pilot feasibility and decision usefulness

Run at least **12 Strategic Projects across all three predeclared lifecycle strata**, with at least one complete PRA → SBD → NBA → maintainer disposition → review/evaluation cycle per project.

Before sampling and protocol review, freeze:
- lifecycle classification rubric and recruitment/inclusion/exclusion method;
- baseline evidence availability and missingness;
- the maintainer's counterfactual expectation (what would likely happen without the assessment);
- definition of material decision change (action, timing, scope, priority/resource allocation, or stop/continue; confidence change alone does not count);
- decision-quality rubric scored at decision time;
- outcome measures, experiment-specific horizon, and attribution rules.

For every project record source permissions, window and coverage; assessment and uncertainty; hypotheses and refutations; alternatives; maintainer decision before/after review including unchanged decisions; proposal disposition; decision quality; subsequent outcome quality; and attribution limits.

**Pass condition:** at least one protocol produces a maintainer-confirmed judgment correction or material action change in at least **three projects**, with traceable evidence and explicit limitations.

**Fail condition:** if no protocol produces an attributable correction/action change, contract the framework, publish the failure analysis, and re-examine the core proposition. Do not expand the connector or feature surface.

Twelve projects and three changed projects are feasibility criteria, not statistical proof or causal attribution. Report evidence-supported contribution, not causal proof from baseline/counterfactual alone. Preserve negative, null, contradictory, refuted, inconclusive, unchanged, non-attributable, and missing-evidence cases.

## Gate 2 — Continuous ingestion justification

Do not build or expand continuous ingestion merely because it is technically possible. Require evidence of a freshness/automation need that local collection cannot reasonably meet; measured expected event volume/repository count; permission/privacy model; webhook loss/reordering/duplicate and reconciliation requirements; cost/failure ownership; and tested threat, retention, revocation, and deletion policies.

The public Collector App, collector telemetry, and durable continuous-ingestion work belong to this gate unless a specific Gate 0/1 evidence requirement demonstrates otherwise. Owner-owned bulk ingestion is engineering feasibility evidence, not proof that external continuous ingestion is valuable.

## Gate 3 — Deployment expansion

Before hosted or broad self-hosted deployment require a stable evidence contract, tenant/authorization isolation, secrets lifecycle and connector revocation, backup/restore/export/deletion, residency policy, operational SLO/cost model, incident ownership, and cross-tenant security tests. Gate 3 cannot be pulled forward to avoid Gate 1 validation.

## Experiment horizons

Each experiment declares its evaluation horizon before intervention. A missed review is recorded as missing evaluation evidence, not success. Framework progression remains evidence-driven; there is no calendar-based terminal deadline.
