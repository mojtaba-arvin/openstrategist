# Validation gates

Gates are evidence requirements, not calendar deadlines. A gate passes only when its required evidence exists, is reproducible, and its limitations are published. Issue milestones group work toward these gates; closing issues or completing implementation is not itself a gate pass.

## Gate 0 — Protocol and evidence readiness

The frozen Gate 1 sampling and evaluation contract is [Pilot Evaluation Contract v1.1](pilot-evaluation-contract-v1.md), prospectively amended for the owner portfolio by [v1.2](pilot-evaluation-contract-v1.2-amendment.md), with one schema-validated case record per screened project. The schema and temporal/integrity validator are covered by `tests/test_pilot_protocol.py`.

Required:
- Strategic Project domain and the three lifecycle strata (Exploration / Validation; Active Development / Growth; Maintenance / Transition) are defined before pilot selection.
- Sampling, recruitment, inclusion/exclusion, read-only App authorization, no-manual-owner-input, and baseline-missingness rules are versioned before outcomes are observed.
- Canonical Evidence Bundle, provenance, attribution, coverage, freshness, and uncertainty semantics are versioned.
- PRA, SBD, and NBA define inputs, outputs, support labels, contradictions, falsification, and rejection conditions.
- Each protocol has a useful Markdown procedure and template executable internally (manual/model-assisted) in under 30 minutes on a bounded case; this does not create manual steps for target repository owners.
- Factual claims are independently verified with deterministic checks; model-inferred content remains labeled as inference and is never promoted to source evidence by another model.
- Decision-quality, counterfactual, baseline, outcome-quality, and attribution records are separate and replayable.
- Repeatable local-first collection/replay exists; GitHub remains one connector and a repository is not treated as the Strategic Project.
- Research premises are verified with exact source locators or marked unresolved.

Fail if protocol outputs cannot be reproduced from declared inputs, material claims cannot be traced to evidence/assumptions, or a protocol cannot be executed manually into a useful output.

## Gate 1 — Strategic-judgment pilot feasibility and decision usefulness

Run at least **12 distinct evidence-backed Strategic Projects across all three predeclared lifecycle strata** (four projects per stratum in the registered cohort, excluding the self-owned OpenStrategist engineering pilot), with a complete **baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → review → scoring** cycle for every counted project.

Before sampling and protocol review, freeze:
- lifecycle classification rubric and recruitment/inclusion/exclusion method;
- baseline evidence availability and missingness;
- a pre-registered internal counterfactual scenario based on baseline and already-available evidence, recorded before review; no target-owner form or new manual input;
- definition of material decision change (action, timing, scope, priority/resource allocation, or stop/continue; confidence change alone does not count);
- decision-quality rubric scored at decision time;
- outcome measures, experiment-specific horizon, and attribution rules.

For every project record evidence permissions, explicit project/repository mapping, window and coverage; baseline; P1/P2/P3 artifacts; counterfactual; internal review and decision-quality scores; normal GitHub change events from Gateway execution after a bound Decision Record; separate outcome-quality scores; and attribution limits. The self-owned OpenStrategist engineering pilot (`project-openstrategist-demo`) and unattributed source repositories are not Gate 1 projects. The existing Gateway App installation with short-lived per-repository `contents:read` tokens satisfies the owner-portfolio collector requirement. No separate public Collector App or independent maintainer is required. No manual owner data entry, consent form, Issue/URL submission, secret, workflow configuration, or CLI step is required; the collector performs no target-repository writes.

**Pass condition:** at least one protocol produces a traceable owner-delegated P3 decision and material action change linked to P3 in at least **three distinct Strategic Projects**, observed through normal GitHub events without manual confirmation forms, with traceable evidence and explicit limitations.

**Fail condition:** if the full eligible cohort completes the protocol but fewer than three distinct projects show a owner-delegated P3 decision and execution, publish the failure analysis and re-examine the core proposition. If the cohort, baseline, counterfactual, or follow-up evidence is incomplete, report inconclusive rather than converting missingness into failure or success. Do not expand the connector or feature surface.

### Cohort readiness

The latest Gateway observation and merged PR #379 confirm 29 public owner source resources in the Project Registry. PR #382 is merged at `e6f2b7507d8cb673778c999e1e485c4f297d2c40` and registers 12 distinct owner-declared Strategic Projects in `data/projects/gate1-cohort-v1.json`, with explicit project-to-repository mappings in `data/projects/registry.json`: four projects in each predeclared lifecycle stratum, supported by pinned owner-authored README revisions. The OpenStrategist self-pilot remains separate and excluded from Gate 1; the other 16 source repositories remain unassigned and are not counted as projects. Each of the 12 selected source repository IDs already has canonical Evidence Bundle files in `data/ingestion/github/`; the separate unpersisted Gateway staging artifacts are not needed and must not be replayed. The processing workflow is being wired to run a read-only full-corpus projection when the registry, cohort, ledger, or processing inputs change on `main`; push-triggered runs upload a projection artifact only and do not persist the ledger or proposal history. This registration and projection are not a Gate 1 pass: per-project baselines, measurement contracts, counterfactuals, P1/P2/P3 case records, internal review, decision-quality scoring, and the final verdict remain outstanding. The owner-installed Gateway App with per-repository `contents:read` tokens is sufficient; #29/#36 remain optional third-party onboarding, not prerequisites.

### Analysis integrity and no-manual-input enforcement

The canonical Evidence Ledger is append-only and remains the complete audit record. Decision analysis uses a deterministic derived ledger view that excludes every record associated with a quarantined bundle; the full ledger and the provenance-resolution manifest remain in the processing report. Quarantined bytes are never reconstructed from partial metadata, and quarantined records are never used as decision evidence.

For the frozen Gate 1 cohort, the no-manual-owner-input rule is enforced in the SBD/NBA path. When no defensible bottleneck hypothesis exists and no permitted already-persisted source can resolve the evidence gap, the request is marked `blocked_by_policy` with access mode `not_available_under_current_policy`; NBA returns `insufficient_evidence_to_recommend`. No human-report request is sent, no manual data is collected, and no P3 intervention is authorized. The result remains inconclusive until eligible, project-attributed objective evidence supports a baseline, counterfactual, and falsifiable hypothesis.

Twelve distinct Strategic Projects and three owner-delegated P3 decisions and executions are feasibility criteria, not statistical proof or causal attribution. A GitHub maintainer role does not prove business ownership. GitHub state does not establish business truth, market acceptance, or value. Report evidence-supported contribution, not causal proof from baseline/counterfactual alone. Preserve negative, null, contradictory, refuted, inconclusive, unchanged, non-attributable, and missing-evidence cases.

## Gate 2 — Continuous ingestion justification

Do not build or expand continuous ingestion merely because it is technically possible. Require evidence of a freshness/automation need that local collection cannot reasonably meet; measured expected event volume/repository count; permission/privacy model; webhook loss/reordering/duplicate and reconciliation requirements; cost/failure ownership; and tested threat, retention, revocation, and deletion policies.

The public Collector App, collector telemetry, and durable continuous-ingestion work belong to this gate unless a specific Gate 0/1 evidence requirement demonstrates otherwise. Owner-owned bulk ingestion is engineering feasibility evidence, not proof that external continuous ingestion is valuable.

## Gate 3 — Deployment expansion

Before hosted or broad self-hosted deployment require a stable evidence contract, tenant/authorization isolation, secrets lifecycle and connector revocation, backup/restore/export/deletion, residency policy, operational SLO/cost model, incident ownership, and cross-tenant security tests. Gate 3 cannot be pulled forward to avoid Gate 1 validation.

## Experiment horizons

Each experiment declares its evaluation horizon before intervention. A missed review is recorded as missing evaluation evidence, not success. Framework progression remains evidence-driven; there is no calendar-based terminal deadline.
