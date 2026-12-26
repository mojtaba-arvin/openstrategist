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

### Cohort readiness and final verdict — 2026-12-26

The frozen 12-project cohort is registered in [`data/projects/gate1-cohort-v1.json`](../../data/projects/gate1-cohort-v1.json), with four distinct projects in each lifecycle stratum. The OpenStrategist self-pilot is excluded. The latest public owner inventory contains 162 eligible sources: 12 mapped cohort sources, one separate self-pilot source, and 149 unassociated sources. A repository is not automatically a Strategic Project.

All 12 exact allowlisted cohort source IDs were collected through three successful, read-only Gateway batches (2,087 + 2,259 + 844 = 5,190 source evidence records). Exact Evidence Bundle bytes were persisted through PRs [#417](https://github.com/mojtaba-arvin/openstrategist/pull/417), [#426](https://github.com/mojtaba-arvin/openstrategist/pull/426), and [#433](https://github.com/mojtaba-arvin/openstrategist/pull/433). Collector page/PR-check limits create declared partial-coverage scopes; these snapshots are not complete repository histories.

Final post-Batch-03 processing [#51936429571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51936429571) passed 407 regression tests. The projection artifact [#17907918515](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51936429571/artifacts/17907918515) reports 393 full-ledger bundles / 74,510 records and 392 analysis bundles / 73,062 records after excluding one quarantined bundle (1,448 records). Decision-output audit passed with zero issues, zero blocked claims, zero unresolved references, and traceability 1.0. These integrity results do not establish strategic value or causality.

**Verdict: INCONCLUSIVE.** All 12 cohort baselines remain unknown; all 12 SBD runs returned `no_defensible_hypothesis`; all 12 NBA proposals recommend evidence gathering; no project-specific Measurement Contracts, Decision Records, P3 executions, or attributable post-action observations exist. The full protocol was not completed, so neither pass nor fail is justified. The three-distinct-project material-P3 threshold remains unchanged. See the [versioned public verdict](../reports/2026-12-26-gate1-verdict.md) for exact missing evidence, coverage, provenance, and reproducibility references.

Durable ledger/proposal-history persistence is complete via Gateway request [#17295](https://github.com/mojtaba-arvin/github-agent-gateway/issues/17295), target run [#51939342533](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51939342533), and [PR #438](https://github.com/mojtaba-arvin/openstrategist/pull/438). Exact main read-back verified the 393-bundle/74,510-record ledger digest, compressed payload SHA-256, and 20-proposal history digest.

### Analysis integrity and no-manual-input enforcement

The canonical Evidence Ledger is append-only and remains the complete audit record. Decision analysis uses a deterministic derived ledger view that excludes every record associated with a quarantined bundle; the full ledger and the provenance-resolution manifest remain in the processing report. Quarantined bytes are never reconstructed from partial metadata, and quarantined records are never used as decision evidence.

For the frozen 12-project Gate 1 cohort, no manual owner input is requested. The v1.2 frozen delegation resolves the accountable owner for each exact cohort project; it does not replace a project-specific Measurement Contract or pre-P1 baseline and does not authorize P3 by itself. SBD/NBA may request bounded Gateway App read-only metadata collection only for the exact active project-specific source mapping registered in `gate1-cohort-v1.json`; raw Issue/PR bodies, comments, source files, workflow logs, secrets, and repository writes remain outside this collection path. The excluded OpenStrategist self-pilot and non-cohort sources receive neither manual-owner nor Gateway collection permission; requests for those sources remain `blocked_by_policy` with access mode `not_available_under_current_policy`. If permitted cohort collection still cannot resolve objective-linked evidence, NBA returns `insufficient_evidence_to_recommend` and preserves missingness. No P3 intervention may begin until the project-specific Measurement Contract, pre-P1 baseline, counterfactual, linked Decision Record, and Execution Record are validated.

Twelve distinct Strategic Projects and three owner-delegated P3 decisions and executions are feasibility criteria, not statistical proof or causal attribution. A GitHub maintainer role does not prove business ownership. GitHub state does not establish business truth, market acceptance, or value. Report evidence-supported contribution, not causal proof from baseline/counterfactual alone. Preserve negative, null, contradictory, refuted, inconclusive, unchanged, non-attributable, and missing-evidence cases.

## Gate 2 — Continuous ingestion justification

Do not build or expand continuous ingestion merely because it is technically possible. Require evidence of a freshness/automation need that local collection cannot reasonably meet; measured expected event volume/repository count; permission/privacy model; webhook loss/reordering/duplicate and reconciliation requirements; cost/failure ownership; and tested threat, retention, revocation, and deletion policies.

The public Collector App, collector telemetry, and durable continuous-ingestion work belong to this gate unless a specific Gate 0/1 evidence requirement demonstrates otherwise. Owner-owned bulk ingestion is engineering feasibility evidence, not proof that external continuous ingestion is valuable.

## Gate 3 — Deployment expansion

Before hosted or broad self-hosted deployment require a stable evidence contract, tenant/authorization isolation, secrets lifecycle and connector revocation, backup/restore/export/deletion, residency policy, operational SLO/cost model, incident ownership, and cross-tenant security tests. Gate 3 cannot be pulled forward to avoid Gate 1 validation.

## Experiment horizons

Each experiment declares its evaluation horizon before intervention. A missed review is recorded as missing evaluation evidence, not success. Framework progression remains evidence-driven; there is no calendar-based terminal deadline.
