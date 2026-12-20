# ADR-0011: Repair the evidence-to-decision-to-outcome pilot loop

- Status: Accepted
- Date: 2026-12-15
- Scope: self-owned repository assessment and improvement pilot
- Related roadmap: [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71)
- Evidence coverage implementation: [Issue #170](https://github.com/mojtaba-arvin/openstrategist/issues/170)
- Strategic reasoning implementation: [Issue #171](https://github.com/mojtaba-arvin/openstrategist/issues/171)
- Existing execution implementation: [Issue #69](https://github.com/mojtaba-arvin/openstrategist/issues/69)
- Existing outcome evaluation: [Issue #70](https://github.com/mojtaba-arvin/openstrategist/issues/70)

## Context

The current accepted-corpus processing and deterministic replay demonstrate that collection, normalization, provenance, and replay can work. They do not demonstrate that the system can identify a real project bottleneck, select a defensible action, execute it, or evaluate its outcome.

The current pilot replay reports `no_defensible_hypothesis` and NBA recommends `gather-objective-linked-evidence`. The current Execution Ledger has no records. A successful scheduled observer run with zero executions and zero observations is an empty-state run, not post-action evidence.

The active registry contains a `policy-gate-success-rate` measurement contract whose evaluation window ended on 2026-12-14T12:17:00Z. This contract measures a narrow repository-governance leading indicator; it is not, by itself, a current project symptom or proof of a strategic bottleneck. Do not silently extend its window, invent a new baseline, or treat its single-sample value as a general project outcome.

The collector already reads repository metadata, issue metadata (excluding pull requests), pull-request metadata, releases, commits, and workflow-run metadata. It deliberately excludes issue/PR bodies and comments, commit messages and patches, source code, workflow logs, artifacts, check annotations, user profiles, and secrets. This privacy-minimized scope is a real limitation for semantic diagnosis: metadata can expose workflow/process signals but often cannot explain the underlying symptom or competing causes. The corpus also contains unattributed or non-objective-linked records. Record count and successful ingestion are not measures of semantic coverage or decision usefulness.

## Decision

Repair the complete chain in independently verifiable slices:

1. **Objective-linked evidence (Issue #170).** Audit coverage by source, field, project attribution, PRA dimension, freshness, completeness, and privacy. Collect bounded read-only Issue/PR and other available source observations where they can answer a declared project question. Preserve provenance, contradictions, stale/missing states, and uncertainty. Never infer customer value, adoption, production reliability, or maintainer wellbeing from GitHub activity.
2. **PRA → SBD → NBA reasoning (Issue #171).** Align contracts, orchestration, validators, and persisted artifacts. PRA must expose dimension-specific gaps and decision-relevant evidence requests. SBD must distinguish symptoms from causes, compare falsifiable hypotheses, and explicitly represent insufficient evidence. NBA must compare bounded options and turn evidence gathering into a specific question/source/scope/window/discriminating result/reassessment trigger. Detect repeated requests and prevent unbounded loops.
3. **Policy-governed execution (Issue #69).** Reuse the existing execution controller and Gateway. A recommendation is not authorization. Execute only an exact, policy-allowed action after fresh exact-SHA preflight; preserve PR governance, idempotency, bounded scope, audit linkage, and fail-closed behavior.
4. **Outcome evaluation (Issue #70).** Record immutable execution identity and collect post-action evidence linked to that exact execution. Scheduled observer runs count only when they evaluate a real execution. Missing or insufficient evidence yields explicit inconclusive/not-attributable results, never fabricated success.
5. **Pilot coordination (Issue #71).** Keep one end-to-end Definition of Done and report each stage with its own evidence. Do not mark the pilot complete from a green replay, collection run, empty observer, or implementation-only merge.

## Measurement and evaluation rules

- Do not reuse the expired evaluation window.
- Do not invent a baseline, target, cohort, sample size, threshold, or horizon.
- A new action-level contract must name the objective, indicator, unit, source, cohort, baseline evidence, target/threshold source, decision owner, evidence owner, confounders, stop conditions, and future evaluation horizon before the action.
- A narrow policy-gate indicator may remain a process-integrity guard; it must not substitute for the objective outcome or for a project bottleneck signal.
- If the required baseline or threshold cannot be established from available evidence, record the exact missing field and collect the evidence needed to establish it. Do not claim a live action is authorized.

## Issue creation and backlog disposition

The repository's Issue Creation Decision Skill and canonical Issue Lifecycle Policy were applied before creating work:

- Existing #69, #70, and #71 already own execution, outcome evaluation, and pilot coordination; they are retained and not duplicated.
- #170 is justified as an independently deliverable evidence-coverage and collection contract with observable source/provenance/privacy tests.
- #171 is justified as an independently deliverable strategic reasoning contract with protocol-level and end-to-end tests. It depends on #170.
- Owner-only and third-party operations are not converted into agent-owned engineering blockers. Missing evidence is investigated using available repository-owned capabilities first.
- Each Issue specifies outcome, scope, current evidence, acceptance criteria, verification, ownership, dependencies, and completion boundary.

## Gateway Inbox relationship

Gateway collection and OpenStrategist strategic reasoning are separate responsibilities. Gateway collection success is not a decision, an execution, or an outcome. OpenStrategist does not own the lifecycle implementation of Gateway Issue #2117 and cannot close it by changing local state. The evidence package linked from #2117 must distinguish collection, analysis, authorized execution, and outcome evaluation. Gateway must apply its own explicit terminal-state contract to close the Inbox record after the required evidence is present; an indefinitely open audit stream is not a substitute for a completion contract.

## Consequences

- The pilot will not advance merely by increasing collection volume or repeating the same generic evidence request.
- A valid terminal result may be a defensible bounded action and measured outcome, or a clearly justified inconclusive/no-action result when evidence cannot support intervention. It must not be a fabricated success.
- Implementation proceeds through normal topic branches and pull requests. No direct default-branch writes, force pushes, protection bypasses, CI weakening, or privileged scope expansion.
- Issue #2117 remains open until the actual Gateway-owned closure criteria are satisfied and verified.

## Acceptance evidence

- Exact-head tests validate evidence coverage, attribution, privacy, PRA/SBD/NBA contracts, and repeated-request termination.
- Deterministic replay reproduces canonical outputs from frozen inputs and versioned protocols.
- A real pilot action, if authorized, has an immutable execution record linked to the exact proposal, policy decision, Gateway request, repository ID, source/base/head/merge SHAs, CI results, and post-action observations.
- Two scheduled observer cycles are counted only after a real action and only when their evidence is linked to that execution.
- Final outcome classification cites the pre-action contract and exact post-action evidence, or explicitly reports inconclusive/not-attributable.


## Operational status addendum — 2026-12-20

This addendum updates implementation evidence without changing the accepted architectural decision above.

- Protected `main` is `7d3878544838ffa4db4b7a0e1a80a39a61a89470`. The canonical Evidence Ledger contains 258 bundles / 55,102 records (2,846 project-specific, 51,662 unattributed, 594 unknown), digest `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`.
- Full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 tests. The report read-back retained the quarantine for 1,448 ledger records referencing the unavailable source bundle and 1,415 blocked DecisionClaim evidence IDs.
- Latest proposal `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f` has no recommended option. The matching accepted Decision Record `decision:openstrategist-gather-distinguishing-evidence-2026-12-19` selects only bounded, read-only evidence gathering with persistence disabled; it does not select a falsification test or intervention.
- The registered Measurement Contract window ended at `2026-12-19T12:17:00Z` and has not been extended. The append-only Execution Ledger contains three `not_executed` records (preflight runs #50229924423, #50439791617, and #50468692205), and no executed record or outcome.
- Gateway telemetry integration remains open under OpenStrategist #309 and Gateway PR #10361. Exact-source-bundle persistence implementation PR #325 is merged, but live persistence acceptance in #312 is not authorized by the current Decision Record. The public Collector App acceptance in #29 still requires registration/publication and an independent external maintainer installation.
- Issues #70, #71, and #227 remain open for the execution-linked observation and outcome loop. A denied preflight, successful processing replay, or empty observer run is not evidence of a live action or outcome.
