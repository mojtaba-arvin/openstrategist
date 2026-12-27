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
- [#70 — Decision/outcome feedback loop](https://github.com/mojtaba-arvin/openstrategist/issues/70): observer and append-only execution-record infrastructure are implemented. The one authorized self-pilot falsification replay completed successfully at exact source SHA `ef11e08b9c13bee04b6eceab291aef4c1eceba6f` ([run #52001978412](https://github.com/mojtaba-arvin/openstrategist/actions/runs/52001978412), [artifact #17934350053](https://github.com/mojtaba-arvin/openstrategist/actions/runs/52001978412/artifacts/17934350053)). SBD emitted one project-specific but unranked candidate; NBA repeated the already-executed test rather than recommending an intervention. Decision Record `decision:openstrategist-falsification-no-action-2026-12-27` records the inconclusive/no-action result, and the pipeline now suppresses that completed test. See [the decision-loop outcome record](decision-loop-outcome-2026-12-27.md). No P3 execution or attributable post-action outcome exists; #70 remains open only for a future execution-linked outcome if genuinely new evidence justifies a new scoped action.
- [#227 — Gateway-dispatched exact-SHA execution records](https://github.com/mojtaba-arvin/openstrategist/issues/227): the bounded execution-plan and exact-SHA implementation merged in [PR #402](https://github.com/mojtaba-arvin/openstrategist/pull/402) at `3a39cbc5dcaec846129030f8cf102caa8f070344`. Exact-head policy run [#51822747092](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51822747092) passed branch-name, commit-message, full policy/Evidence Bundle tests, and aggregate `policy-gate`. Issue #227 is closed; any future execution-linked outcome remains tracked in #70. This capability is not a substitute for Gate 1's explicit delegation.

Exit evidence: frozen protocol, evidence-backed project mapping, sampling, baseline/counterfactual, decision-quality and outcome-quality contracts; internal manual/model-assisted execution under 30 minutes; deterministic fact checks; reproducible outputs; no manual target-owner data entry; read-only collection credentials; and Gateway-only, policy-bounded execution where the v1.2 owner delegation applies.

### Gate 1 — Cross-project strategic-judgment validation

Purpose: test the core proposition on actual Strategic Projects, not repository counts.

Work:
- [#353 — Run the 12-project strategic-judgment validation](https://github.com/mojtaba-arvin/openstrategist/issues/353)
- [#354 — Publish the public verdict on the core proposition](https://github.com/mojtaba-arvin/openstrategist/issues/354)

Pass: at least 12 distinct evidence-backed Strategic Projects across the three predeclared lifecycle strata (four per stratum), excluding the self-owned OpenStrategist engineering pilot and unattributed repositories; one complete baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → review → scoring cycle per project; and traceable owner-delegated material P3 decisions and executions in at least three distinct projects, observed through normal GitHub events and linked to immutable Decision and Execution Records.

Fail: if a complete eligible cohort produces fewer than three qualifying material P3 changes, contract the proposition and publish failure analysis. If the cohort, baseline, counterfactual, objective-linked evidence, or follow-up is incomplete, report inconclusive. Do not expand features/connectors to mask a failed validation.

**Final Gate 1 result — 2026-12-26: INCONCLUSIVE**

- The frozen cohort `gate1-owner-portfolio-2026-12-25` contains 12 distinct projects (four per lifecycle stratum); the self-pilot is excluded. The 162-resource public portfolio inventory contains 12 mapped cohort sources, one separate self-pilot source, and 149 unassociated sources.
- All 12 exact allowlisted source IDs were collected through three successful Gateway read-only batches (5,190 records total) and persisted through PRs #417, #426, and #433. Collection limits and per-source partial-coverage gaps remain explicit.
- Final post-Batch-03 processing [#51936429571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51936429571) passed 407 regression tests. Its artifact [#17907918515](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51936429571/artifacts/17907918515) reports 393 full-ledger bundles / 74,510 records (digest `2aae5e96cdbd357460c718c36efd035c90b204f1fd2aff0247e4aa704ae24aa6`) and 392 analysis bundles / 73,062 records (digest `3edc6bcf443eae4a49d9f44f0ed1fd44643802b08fcd9ea6442399485eefed11`), excluding one quarantined bundle (1,448 records). Decision-output audit passed: 136 claims, 316,094 references, zero blocked claims, zero unresolved references, zero audit issues, traceability 1.0.
- All 12 cohort baselines remain unknown; all 12 SBD runs returned `no_defensible_hypothesis`; all 12 NBA proposals returned `insufficient_evidence_to_recommend` with no recommended option. The single unranked SBD candidate and repeated falsification-test recommendation belong to the excluded self-pilot, not the Gate 1 cohort. No project-specific Measurement Contracts, P3 executions, or attributable post-action observations exist.
- The full protocol was not completed, so neither the pass nor fail condition is met. Do not convert missingness into zero or a pass/fail claim. The three-distinct-project material-P3 threshold remains unchanged.
- The baseline full-ledger and 20-proposal history persistence is complete through Gateway request [#17295](https://github.com/mojtaba-arvin/github-agent-gateway/issues/17295), target run [#51939342533](https://github.com/mojtaba-arvin/openstrategist/actions/runs/51939342533), and [PR #438](https://github.com/mojtaba-arvin/openstrategist/pull/438). The canonical proposal history subsequently reached 33 entries. Read-only run #52001978412 produced a 46-entry proposal-history projection in its artifact, but its persistence job was skipped; the completed-test feedback change in this PR enables the next normal processing run to persist the terminal no-action proposal.
- The remaining Gate 1 evidence gaps are project-level measured baselines with declared denominators/windows, objective-linked falsifiable hypotheses, pre-review counterfactuals, and post-action observations. GitHub activity is not a substitute for these outcomes.

The v1.2 amendment permits bounded P3 selection/execution only for the 12-project owner portfolio after a project-specific Measurement Contract and Decision Record bind the exact proposal, project/repository scope, allowed action class, and execution bounds. It does not authorize the excluded OpenStrategist self-pilot, new product direction, security/permission changes, credential disclosure, external commitments, or actions outside existing project objectives and repository policy.

### Gate 2 — Continuous ingestion justification

Only proceed when Gate 1 and actual operating evidence show that local-first collection cannot meet a material freshness or scale need.

Owner-owned intake is already provided by the existing Gateway App under ADR-0012. [#29](https://github.com/mojtaba-arvin/openstrategist/issues/29) and [#36](https://github.com/mojtaba-arvin/openstrategist/issues/36) describe the separate third-party public Collector App path; its registration and independent-maintainer installation acceptance remain deferred and are not prerequisites for the operator-owned Gate 1 cohort.

Gate 2 operational work:
- [#309 — Sanitized collector API telemetry](https://github.com/mojtaba-arvin/openstrategist/issues/309): closed; its telemetry acceptance is no longer an open Gate 2 task.
implementation and exact-byte persistence path are merged; issue #312 is closed. Retain its historical live-acceptance evidence separately from Gate 1 evaluation.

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
