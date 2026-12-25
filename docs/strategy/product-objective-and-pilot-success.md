# Product objective and pilot success criteria

- Status: Active strategic direction; self-owned live-pilot outcome gate remains open.
- Owner: accountable project maintainer.
- Coordinating roadmap: [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71).
- Related validation gates: [validation-gates.md](validation-gates.md).
- Authority boundaries: [ADR-0007](../architecture/decisions/ADR-0007-human-authority-boundaries.md) and [ADR-0010](../architecture/decisions/ADR-0010-unattended-self-owned-pilot-autonomy.md).

## 1. Product objective

OpenStrategist helps accountable maintainers make better-informed, evidence-grounded decisions about software projects, then learn from the observed consequences of those decisions.

It does this by turning heterogeneous project evidence into:

1. A traceable view of what is known, unknown, contradictory, stale, and not attributable.
2. A five-dimension Project Reality Assessment (PRA).
3. Falsifiable Strategic Bottleneck Detection (SBD) hypotheses, including alternative explanations and tests that could disprove them.
4. A bounded Next Best Action (NBA) proposal that exposes options, trade-offs, uncertainty, reversibility, and expected mechanisms.
5. A governed decision/execution record and an outcome evaluation linked to the original evidence.

The product's value is not the volume of collected events, generated recommendations, opened pull requests, or green CI runs. Its value is whether it improves the quality and accountability of real decisions.

**Product promise:** make the reasoning behind a consequential project decision inspectable, challengeable, reproducible, and learnable.

## 2. Primary user and unit of value

The primary user is an accountable software-project maintainer, technical lead, or owner who must decide what to prioritize, change, validate, defer, or stop.

The unit of assessment is a **Strategic Project**, not a GitHub repository. A project may have no repository, one repository, or many repositories, and may need product usage, customer, operational, financial, or maintainer-capacity evidence. GitHub is the first connector, not the domain boundary.

The core user workflow is:

- Understand the project's declared objective, constraints, and lifecycle context.
- Inspect evidence coverage and provenance before trusting an assessment.
- Distinguish observed symptoms from inferred causes.
- Compare a small number of falsifiable options rather than accept an opaque score.
- Retain the decision rationale, rejected alternatives, and authority record.
- Revisit the decision using post-action evidence and explicit attribution limits.

## 3. Product boundaries

OpenStrategist is not:

- A repository activity dashboard or commit/issue counter.
- A universal numeric project-health score.
- A code-generation agent whose output is treated as proof of progress.
- A substitute for customer research, product analytics, production telemetry, financial evidence, or human judgment.
- An autonomous strategic authority.

Activity is a signal, not progress. Authentic provenance does not prove semantic truth. Missing evidence is an evidence gap, not evidence of failure or success. A positive project outcome is not automatically attributable to an OpenStrategist recommendation.

## 4. Initial self-owned pilot objective

**Boundary clarification:** this self-owned pilot is an engineering-feasibility and process-integrity test only. It is not Gate 1, not a substitute for the 12-project/three-stratum strategic-judgment pilot, and not evidence of market validation or improved strategic decision quality.

The first operational pilot validates the complete evidence-to-action-to-learning loop on the operator's verified, eligible, self-owned public-repository portfolio. It is an engineering-feasibility and governance pilot, not a market-validation study.

The pilot must demonstrate that OpenStrategist can:

1. Discover and reconcile the eligible repository set using immutable repository identities and verified ownership.
2. Attribute sources to Strategic Projects without silently equating a repository with a project.
3. Collect, validate, normalize, and replay evidence with explicit provenance, coverage, freshness, and uncertainty.
4. Run PRA, SBD, and NBA automatically and publish inspectable, machine-readable artifacts.
5. Select bounded engineering work only when its action class, evidence, repository identity, changed paths, and budgets satisfy the enabled versioned policy.
6. Carry permitted work through topic branches and pull requests, preserve normal repository protections, and stop on failed checks or policy uncertainty.
7. Collect post-action observations correlated to the exact execution, repository, commit, and workflow run.
8. Publish an outcome classification that can remain inconclusive or not attributable when evidence is insufficient.

The pilot passes its **feasibility and process-integrity gate** only when the complete cycle is reproducible, all material claims and actions are auditable, policy denials are enforced before dispatch, and missing evidence remains explicit.

This gate does not establish customer value, adoption, revenue, production reliability, maintainer wellbeing, improved business outcomes, or causal impact.

## 5. Measurement framework

Do not collapse these measures into one universal score. Report each measure with its denominator, evidence source, time window, and limitations.

### 5.1 Evidence and reasoning integrity

| Measure | Acceptance condition |
|---|---|
| Consequential-claim traceability | 100% of consequential PRA/SBD/NBA claims reference source evidence, state an explicit assumption, or are labeled as model inference. |
| Evidence integrity | Every accepted bundle and derived artifact retains verifiable identity, provenance, schema/normalizer version, coverage, and input references. |
| Deterministic replay | Identical frozen inputs and protocol/configuration versions produce identical canonical outputs and run identities. |
| Uncertainty preservation | Unknown, unavailable, incomplete, contradictory, stale, and not-applicable states are not silently converted to zero, success, failure, or confidence. |
| Falsifiability | Every ranked bottleneck hypothesis has supporting and disconfirming evidence, alternatives, a causal/mechanism statement, and a falsification test; otherwise return insufficient evidence. |

### 5.2 Decision and execution integrity

| Measure | Acceptance condition |
|---|---|
| Policy enforcement | Zero denied or out-of-scope operations are dispatched. |
| Authorization coverage | 100% of executed actions are pre-authorized by the active versioned policy or have the explicit human authorization required for that action class. |
| Execution audit coverage | 100% of executed actions link to the proposal, policy decision/version, immutable execution record, repository ID, exact SHAs, Gateway request, CI result, and stop/rollback disposition where applicable. |
| Outcome-linkage coverage | 100% of executed actions receive a post-action observation and an outcome record, or an explicit missing/inconclusive result with the reason. |
| Governance integrity | No direct default-branch writes, force-pushes, protection bypasses, CI weakening, unapproved credential use, or expansion beyond the configured repository/path/action scope. |

The self-owned pilot permits unattended execution only for actions already allowed by its versioned production policy. This is not general product autonomy. The conservative example policy (`policies/autonomy/v1/self-owned-pilot.example.json`) denies merge. The production policy (`policies/autonomy/v1/self-owned-pilot.json`) explicitly allows `pull_request.merge`, but only with the required evidence, verified branch protection, all required checks successful, resolved review threads, exact-SHA preconditions, and no admin override. It continues to deny branch deletion, default-branch writes, governance changes, secrets, releases, deployments, and external writes. A PR and successful CI are engineering evidence, not proof of project success. Outside this pilot boundary, ADR-0007's human-authority rules continue to apply.

### 5.3 Decision usefulness and project outcomes

Record, for every reviewed proposal where possible:

- Whether the maintainer found the evidence and recommendation useful.
- Whether the proposal changed the selected action, timing, scope, priority, or decision to stop/continue.
- The maintainer's confidence before and after evidence review, with the reason for any change.
- Rejected alternatives, overrides, dissent, and unchanged decisions.

A **material decision change** must be defined before evidence review. It means a documented change to the chosen action, timing, scope, priority/resource allocation, or stop/continue decision. A confidence change alone is not a material decision change.

For each executed action, outcome evaluation requires a pre-action baseline, target/threshold source, cohort, sample size, observation window, post-action evidence, and known confounders. These must be declared before execution. If any required element is absent, classify the result as inconclusive or not attributable; do not manufacture a target or infer causality from before/after movement alone.

Customer, adoption, retention, revenue, production-reliability, and maintainer-wellbeing outcomes require their own authorized non-repository evidence. They remain unknown when that evidence is absent.

## 6. Lifecycle strata for future validation

Gate 1 sampling must classify projects before outcomes are observed. Repository activity alone must never determine a project's lifecycle stratum.

| Stratum | Operational definition | Evidence to record before sampling |
|---|---|---|
| Exploration / Validation | The problem, target user, or solution is still being validated; learning experiments dominate and repeatable use/value has not yet been established. | Existing project objective and problem-validation evidence, target cohort, published validation experiments, and available user-side evidence. Do not request a new owner declaration. |
| Active Development / Growth | The problem/solution has meaningful validation and the project is actively expanding usable capability, adoption, or reach. | Existing objective and validated-use-case evidence, product/release maturity, cohort and available usage/growth evidence. Do not request a new owner declaration. |
| Maintenance / Transition | Work is primarily reliability, security, compatibility, support, or controlled wind-down/migration rather than material product expansion. | Existing support/maintenance commitments, operational obligations, published transition plan, and available incident/use evidence. Do not request a new owner declaration. |

If evidence is insufficient or conflicting, preserve the stratum as unclassified and exclude it from stratum-based comparisons until resolved. Record inclusion/exclusion and recruitment rules before observing outcomes.

## 7. Validation gates and what success means

- **Implementation readiness:** schemas, collectors, evidence ledger, deterministic projections, executable PRA/SBD/NBA, policy evaluation, execution records, and outcome observer are implemented and covered by tests.
- **Self-owned pilot feasibility:** the configured portfolio completes the unattended evidence-to-decision-to-permitted-action-to-observation loop with policy and audit invariants intact.
- **Gate 1 — decision usefulness:** evaluate at least 12 distinct Strategic Projects across all three predeclared lifecycle strata (four per stratum), with a complete baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → internal review → scoring cycle per project. Exclude the self-owned OpenStrategist engineering pilot and unattributed repositories. Pass only if at least three distinct projects show a traceable owner-delegated material P3 decision and execution linked to P3 through normal GitHub events. Internal reviewer dispositions and confidence-only changes do not count. If the complete eligible cohort produces fewer than three such changes, contract the framework and publish the failure analysis; if the cohort/evidence is incomplete, report inconclusive. The owner-portfolio collector requirement is satisfied by the existing Gateway App installation when collection uses short-lived per-repository `contents:read` tokens; no separate public Collector App or independent maintainer is required. All 12 projects may share one owner, but must be 12 evidence-backed Strategic Project identities. No new manual owner data entry is required. This is a feasibility/usefulness sample, not statistical or causal proof. See [Gate 1 contract v1.2 amendment](pilot-evaluation-contract-v1.2-amendment.md).
- **Gate 2 — continuous ingestion:** justify it only with measured freshness/volume needs that local collection cannot reasonably meet, plus a tested permission, failure, reconciliation, privacy, and cost model.
- **Gate 3 — deployment expansion:** require stable evidence contracts, tenant/authorization isolation, secrets lifecycle, backup/restore/export/deletion, residency, SLO/cost, and cross-tenant security evidence.

A gate passes only when its evidence exists and limitations are recorded. Calendar completion, code presence, CI success, or a closed issue does not substitute for gate evidence.

## 8. Current verified position and remaining work

As of 2026-12-20, protected `main` is `7d3878544838ffa4db4b7a0e1a80a39a61a89470`. The self-owned pilot has verified ingestion and deterministic processing, but has not completed an authorized execution-to-outcome cycle.

### Evidence and processing

- The owner-owned portfolio ingestion path completed Gateway run [#49968572629](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/49968572629) with 20/20 repositories successful and 14,001 Evidence records. Destination PR [#236](https://github.com/mojtaba-arvin/openstrategist/pull/236) merged at `b8e0ac3c63f82fb6b7d714c8f4868aff1b89c5bb`.
- The canonical Evidence Ledger currently contains 258 bundles and 55,102 records: 2,846 project-specific, 51,662 unattributed, and 594 unknown. Ledger digest: `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`. Attribution and uncertainty must remain explicit.
- Full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 regression tests. Its report read-back identified 1,448 ledger records referencing the unavailable source bundle and 1,415 distinct blocked DecisionClaim evidence IDs. Issue #297 is closed after verification; the original source bytes remain quarantined. The run's input totals are not the same measure as the canonical accepted-ledger totals.
- Record volume, successful ingestion, and deterministic replay are engineering evidence, not proof of decision usefulness, customer value, or a causal bottleneck.

### Decision and authorization

The latest persisted proposal is `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f`; it has no recommended option. The matching accepted Decision Record `decision:openstrategist-gather-distinguishing-evidence-2026-12-19` selects only `gather-distinguishing-evidence`: the exact allowlisted, bounded, read-only evidence collector with persistence disabled. It does not select either hypothesis for falsification or authorize an intervention.

The registered Measurement Contract window was `2026-12-18T12:17:00Z` through `2026-12-19T12:17:00Z` and is expired. The owner has authorized bounded renewal under contract v1.2. Create a fresh 24-hour window without changing the metric, baseline, target, cohort, or sample size; generate a new proposal and bound Decision Record; then require exact-SHA Gateway preflight before dispatch.

### Execution and outcome

The append-only Execution Ledger contains three immutable `not_executed` records, linked to preflight runs [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423), [#50439791617](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50439791617), and [#50468692205](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50468692205). Their denial reasons were, respectively, missing registered contract, invalid/expired measurement window, and a Decision Record mismatch at the historical source SHA. The current ledger digest is `3a233eb07aa966d84fb03c6bcbff949a2714800dde37c3d77fa8aba64e67fdd8`. No `executed` record, merge SHA, execution-linked post-action observation, or outcome exists. Issues #70 and #227 remain open.

### Integrations and branch lifecycle

- Gateway [PR #10368](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10368) merged at `973ac211b538dc59dfc02bef512ff55b9f04e667`. The workflow pins the reviewed collector source at `13ce41432c60bb15a1a7170b7fa38fa6ed2c6b44`, restricts ingestion to Gateway-only dispatch, exact collector-map repository IDs, one page per endpoint, and a read-only destination; scheduled/batch collection and destination persistence/automatic merge are removed. It uploads sanitized API-usage artifacts, but no live artifact read-back is claimed.
- Exact-source-bundle persistence implementation PR [#325](https://github.com/mojtaba-arvin/openstrategist/pull/325) is merged. Issue #312 remains open for separate live opt-in acceptance, but the current Decision Record does not authorize persistence.
- The minimal public Collector App installation/initial collection path in #29/#36 is a Gate 1 readiness prerequisite; public App registration/publication and independent external maintainer installation are not yet verified. Broader continuous ingestion, telemetry, and durable persistence remain Gate 2.
- Useful issue-310 and issue-312 implementation changes are preserved by merged PRs #320 and #325. Gateway GH-005 requests [#10323](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10323) and [#10334](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10334) have deleted both superseded branches with HTTP 204 and exact-ref 404 read-back; all changed paths remain on `main` and no unique content was discarded. The pending-work index [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) is the live source of truth for active and orphaned branches and is refreshed from GitHub state.

### Remaining sequence

1. Confirm the merged Gateway workflow remains pinned to collector source SHA `13ce41432c60bb15a1a7170b7fa38fa6ed2c6b44` and uploads sanitized API-usage artifacts; do not treat artifact-upload configuration as live artifact read-back.
2. Renew the existing Measurement Contract window under the standing owner delegation, bind it to a new proposal and Decision Record, and run exact-SHA Gateway preflight for the bounded read-only collector.
3. Run only the exact allowlisted one-page collector and read back its sanitized per-repository API-usage artifact; persistence remains disabled.
4. Preserve approved and denied preflight results through the normal PR/Execution Ledger path, with exact request, plan, run, SHA, and digest linkage.
5. Only after a real authorized execution exists, run the Outcome Observer and publish an execution-linked classification. Missing or confounded observations remain inconclusive/not-attributable.
6. Assemble and freeze the 12-project / three-stratum cohort from existing owner-authored project documents, prior user-side decisions, repository evidence, and Ledger records. The existing Gateway App plus per-repository read-only tokens is sufficient; #29/#36 are optional third-party onboarding, not Gate 1 prerequisites. Keep broader telemetry/persistence work (#309/#312) in Gate 2.
7. Finish GH-005 branch cleanup and verify the pending-work index refreshes after deletion.

## 9. Decision rule

When choosing the next action, prefer the smallest reversible step that closes the most consequential evidence gap while preserving policy, provenance, and reproducibility. If no action has an admissible baseline/threshold or the evidence cannot distinguish competing explanations, choose evidence gathering or no action. Never turn uncertainty into permission.


## 10. Strategic proposition and evaluation contract

The governing proposition is: **in AI-assisted development environments, the gap between activity metrics and strategic project health is measurable; targeted judgment interventions can narrow that gap in attributable, verifiable ways.** This remains a hypothesis, not a product claim.

For Gate 1:
- Freeze the lifecycle rubric, sampling/recruitment rules, baseline availability/missingness, material decision-change definition, pre-registered internal counterfactual based on already-available evidence, decision-quality rubric, and experiment-specific horizon before observing outcomes.
- Capture baseline and counterfactual before protocol review/intervention. Retrospectively reconstructed baselines are not eligible for incremental-effect evaluation.
- Score decision quality at the time of decision and outcome quality later, as separate records.
- Retain non-attributable, negative, null, unchanged, contradictory, refuted, and inconclusive cases.
- Publish a bounded public verdict. A pass requires traceable owner-delegated material P3 decisions and executions linked to P3 in at least three distinct projects. If a complete cohort produces fewer than three, contract and publish the failure analysis; if the cohort/evidence is incomplete, report inconclusive. Exclude the self-owned OpenStrategist engineering pilot and unattributed repositories.

The self-owned repository pilot in Section 4 remains an engineering-feasibility track and must never be reported as satisfying this Gate 1 test.


## 11. Gate 1 cohort readiness — 2026-12-23

The latest Gateway portfolio observation and merged PR #379 confirm 29 public owner source resources in the Project Registry. Only the OpenStrategist self-pilot is currently mapped to a Strategic Project and is excluded from Gate 1; the other 28 sources are not automatically counted as projects. Six read-only source collections have completed. The 12-project cohort is now pre-registered in `data/projects/gate1-cohort-v1.json` by PR #381: four owner-authored projects in each lifecycle stratum. After merge, the remaining work is complete source collection/persistence, derive per-project baselines and counterfactuals from the Ledger, and run P1/P2/P3. The Gateway App installation is sufficient; a separate public Collector App or independent maintainer is not a prerequisite. Do not fabricate projects or infer lifecycle from repository activity alone. See the prospective v1.2 amendment.
