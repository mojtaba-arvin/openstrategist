# Implementation roadmap: from strategic proposition to evidence

This roadmap implements the archived Strategic Brief. It is organized by evidence gates, not dates. The Strategic Brief is the source of product intent; this document maps the current GitHub work to that intent.

## Governing proposition

In AI-assisted development environments, the gap between activity metrics and strategic project health is measurable; targeted judgment interventions can narrow that gap in attributable, verifiable ways.

This is unproven. The first substantive public result must be a reproducible judgment on the proposition, including a failure analysis if the evidence does not support it.

## Gate-based sequence

### Gate 0 — Protocol and evidence readiness

The preregistered sampling, baseline/counterfactual, decision-quality, outcome-quality, and attribution contract is defined in [Pilot Evaluation Contract v1.1](pilot-evaluation-contract-v1.md), prospectively amended for the owner portfolio by [v1.2](pilot-evaluation-contract-v1.2-amendment.md). Machine-readable v1.2 protocol, case, Decision Record, and Execution Record schemas are maintained in `schemas/`.

Purpose: ensure the framework can be used and falsified before automating or scaling it.

Work:
- [#351 — Freeze lifecycle strata, sampling, and decision-evaluation contract](https://github.com/mojtaba-arvin/openstrategist/issues/351): complete. The v1.1 contract, v1.2 prospective owner-portfolio amendment, machine-readable protocol, case/decision/execution schemas, chronology checks, and regression fixtures are on `main`.
- [#352 — Make PRA/SBD/NBA internally executable and deterministically constrained](https://github.com/mojtaba-arvin/openstrategist/issues/352): implementation is merged in [PR #369](https://github.com/mojtaba-arvin/openstrategist/pull/369). The manual-run guide, deterministic runner, synthetic fixture, and end-to-end/adversarial tests are on `main`; target owners do not run the CLI or enter data.
- [#70 — Decision/outcome feedback loop](https://github.com/mojtaba-arvin/openstrategist/issues/70): the observer and append-only execution-record infrastructure are implemented. The separate self-owned OpenStrategist engineering pilot has no currently authorized executed action or attributable post-action outcome; its prior Measurement Contract window expired on 2026-12-19. Do not reuse that window or the Gate 1 cohort delegation for the excluded self-pilot.
- [#227 — Gateway-dispatched exact-SHA execution records](https://github.com/mojtaba-arvin/openstrategist/issues/227): the bounded execution-plan and exact-SHA implementation merged in [PR #402](https://github.com/mojtaba-arvin/openstrategist/pull/402) at `3a39cbc5dcaec846129030f8cf102caa8f070344`. Exact-head policy run [#51822747092](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51822747092) passed branch-name, commit-message, full policy/Evidence Bundle tests, and aggregate `policy-gate`. The separate self-pilot execution acceptance in #227 remains open; this capability is not a substitute for a fresh self-pilot Measurement Contract/Decision Record or Gate 1 protocol validation.

Exit evidence: frozen protocol, evidence-backed project mapping, sampling, baseline/counterfactual, decision-quality and outcome-quality contracts; internal manual/model-assisted execution under 30 minutes; deterministic fact checks; reproducible outputs; no manual target-owner data entry; read-only collection credentials; and Gateway-only, policy-bounded execution where the v1.2 owner delegation applies.

### Gate 1 — Cross-project strategic-judgment validation

Purpose: test the core proposition on actual Strategic Projects, not repository counts.

Work:
- [#353 — Run the 12-project strategic-judgment validation](https://github.com/mojtaba-arvin/openstrategist/issues/353)
- [#354 — Publish the public verdict on the core proposition](https://github.com/mojtaba-arvin/openstrategist/issues/354)

Pass: at least 12 distinct evidence-backed Strategic Projects across the three predeclared lifecycle strata (four per stratum), excluding the self-owned OpenStrategist engineering pilot and unattributed repositories; one complete baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → review → scoring cycle per project; and traceable owner-delegated material P3 decisions and executions in at least three distinct projects, observed through normal GitHub events and linked to immutable Decision and Execution Records.

Fail: if a complete eligible cohort produces fewer than three qualifying material P3 changes, contract the proposition and publish failure analysis. If the cohort, baseline, counterfactual, objective-linked evidence, or follow-up is incomplete, report inconclusive. Do not expand features/connectors to mask a failed validation.

**Current readiness — 2026-12-25:**

- The existing Gateway App is installed on the operator's owner-owned portfolio. Gateway GH-023 inventory acceptance [#15072](https://github.com/mojtaba-arvin/github-agent-gateway/issues/15072) verified a complete, paginated inventory of 29 explicitly public repositories for owner ID 6056661. The portfolio manifest contains 162 eligible public source resources; 12 are mapped to the frozen Gate 1 cohort, one to the separate self-pilot, and 149 remain unassociated. A source repository is not automatically a Strategic Project.
- The 12-project cohort is pre-registered in [PR #381](https://github.com/mojtaba-arvin/openstrategist/pull/381), with four distinct projects in each frozen lifecycle stratum. Explicit project-to-repository mappings are recorded in [PR #382](https://github.com/mojtaba-arvin/openstrategist/pull/382). The self-owned OpenStrategist pilot remains excluded.
- Canonical Evidence Bundle files exist on `main` for the 12 cohort source repository IDs. Six initial read-only Gateway collections produced 2,644 evidence records. The additional three-source diagnostic collection in Gateway run [#51780740553](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/51780740553) produced 1,201 records (384, 378, and 439); each source declares five coverage gaps caused by the one-page-per-endpoint and five-PR-check limits. These are partial-coverage observations, not complete repository histories.
- The exact three-source artifact was persisted byte-for-byte and merged in [PR #399](https://github.com/mojtaba-arvin/openstrategist/pull/399) at main commit `ec7894ac6eba7b350605e03b32cc2fdf656a1e54`, following successful Gateway request [#16219](https://github.com/mojtaba-arvin/github-agent-gateway/issues/16219). Those bundles are present on `main`; the diagnostic coverage remains partial and must not be described as complete repository history. Gateway request #16164 is a duplicate idempotent replay, not an outstanding evidence dependency. Full-corpus processing run [#51833967587](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51833967587) completed on main SHA `03983d58` with the regression suite green and projection artifact `openstrategist-processing` (artifact `17868357492`). The projection's `decision_output_audit` nevertheless reported `failed` with three blocked claims, all for the excluded self-pilot `project-openstrategist-demo`; they share one 2026-12-17 evidence record whose bundle `github-bundle:sha256:94b2573a1ec151c7d61503f1ed0f14376eea3f03c23c562c8de40c03ae810c1e` does not declare matching coverage for its pull-request snapshot. This is a separate self-pilot provenance defect and must not be hidden or counted as a Gate 1 result. The 12 Gate 1 proposals also carried the false dependency `Accountable project owner must be identified` despite the frozen v1.2 owner delegation. PR #410 corrects owner resolution from the exact frozen cohort delegation and enables bounded Gateway read-only collection only for the 12 mapped project sources; PR #408 tightens exact-resource coverage matching. Both changes require a fresh full-corpus run after merge, and the decision-output audit must be checked separately before any P3 selection.
- **Still outstanding:** project-specific Measurement Contracts; pre-P1 baselines and observation windows; pre-review counterfactuals; P1/P2/P3 case records; internal review and dimension-level decision-quality scoring; and at least three distinct projects with an executed owner-delegated material P3 action linked to the exact proposal, Measurement Contract, Decision Record, Gateway request, merge/event SHA, and Execution Ledger record. Collection, cohort registration, code merges, and green CI do not satisfy these requirements by themselves.

The v1.2 amendment permits bounded P3 selection and execution only for the 12-project owner portfolio, through Gateway, after a project-specific Measurement Contract and Decision Record bind the exact proposal, project/repository scope, allowed action class, and execution bounds. This is owner-delegated automation, not individually human-reviewed approval. It does not authorize new product direction, security/permission changes, credential disclosure, external commitments, or actions outside existing project objectives and repository policy. The excluded OpenStrategist self-pilot requires its own separate gate.

### Gate 2 — Continuous ingestion justification

Only proceed when Gate 1 and actual operating evidence show that local-first collection cannot meet a material freshness or scale need.

Owner-owned intake is already provided by the existing Gateway App under ADR-0012. [#29](https://github.com/mojtaba-arvin/openstrategist/issues/29) and [#36](https://github.com/mojtaba-arvin/openstrategist/issues/36) describe the separate third-party public Collector App path; its registration and independent-maintainer installation acceptance remain deferred and are not prerequisites for the operator-owned Gate 1 cohort.

Gate 2 operational work:
- [#309 — Sanitized collector API telemetry](https://github.com/mojtaba-arvin/openstrategist/issues/309)
- [#312 — Durable source-bundle persistence acceptance](https://github.com/mojtaba-arvin/openstrategist/issues/312): implementation and exact-byte persistence path are merged; retain the historical live-acceptance evidence separately from Gate 1 evaluation.

Broader continuous-ingestion and operational enhancements remain deferred until Gate 1 demonstrates the freshness/automation need. Their technical completion does not prove that continuous ingestion improves strategic judgment.

### Gate 3 — Deployment expansion

Do not start broad hosted or self-hosted deployment until Gate 1 and Gate 2 evidence justifies expansion and security, tenant isolation, secrets lifecycle, recovery, residency, operational ownership, and cost requirements are satisfied.

### Cross-cutting governance

- [#349 — Gateway capability status document](https://github.com/mojtaba-arvin/openstrategist/issues/349) was reconciled and closed in PR #374.
- [#71](https://github.com/mojtaba-arvin/openstrategist/issues/71) coordinates this roadmap.
- [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) is machine-maintained pending-work state, not project work; do not edit or close it manually.

## Milestone grouping

GitHub milestones should mirror the evidence gates, with no due dates:
1. `Gate 0 — Protocol & Evaluation Readiness`
2. `Gate 1 — Strategic-Judgment Pilot`
3. `Gate 2 — Continuous Ingestion Justification`
4. `Gate 3 — Deployment Expansion`

Do not create a Gate 3 implementation backlog before Gate 1 and Gate 2 evidence justifies expansion.

## Operating rules

- A Strategic Project is the unit of assessment; a repository is a source resource, not necessarily a project.
- Activity, successful ingestion, issue closure, code volume, and green CI are not evidence of strategic value.
- Keep source observations, deterministic derivations, human-reported context, external observations, and model inferences distinct.
- Recommendation, owner delegation, authorization, execution, post-action observation, decision quality, and outcome quality are separate records.
- Use only existing user-side objective/context evidence; do not request new manual owner data or infer project identity/lifecycle from repository activity alone.
- Collection remains read-only with short-lived per-repository `contents:read` tokens. Any v1.2 P3 write is a separate, bounded Gateway action after its exact Measurement Contract and Decision Record are recorded, and follows normal topic-branch, PR, required-check, and merge protections.
- Do not claim causality from before/after movement alone or equate owner-delegated decisions with per-action human review.
- Preserve failure, contradiction, rejection, missingness, null/negative, unchanged, and non-attributable results as first-class outcomes.
