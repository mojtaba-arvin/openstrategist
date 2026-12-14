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
| Exploration / Validation | The problem, target user, or solution is still being validated; learning experiments dominate and repeatable use/value has not yet been established. | Owner-declared stage, problem-validation status, target cohort, validation experiments, and available user evidence. |
| Active Development / Growth | The problem/solution has meaningful validation and the project is actively expanding usable capability, adoption, or reach. | Owner-declared stage, validated use case, product/release maturity, cohort and available usage/growth evidence. |
| Maintenance / Transition | Work is primarily reliability, security, compatibility, support, or controlled wind-down/migration rather than material product expansion. | Owner-declared stage, support/maintenance commitments, operational obligations, transition plan, and available incident/use evidence. |

If evidence is insufficient or conflicting, preserve the stratum as unclassified and exclude it from stratum-based comparisons until resolved. Record inclusion/exclusion and recruitment rules before observing outcomes.

## 7. Validation gates and what success means

- **Implementation readiness:** schemas, collectors, evidence ledger, deterministic projections, executable PRA/SBD/NBA, policy evaluation, execution records, and outcome observer are implemented and covered by tests.
- **Self-owned pilot feasibility:** the configured portfolio completes the unattended evidence-to-decision-to-permitted-action-to-observation loop with policy and audit invariants intact.
- **Gate 1 — decision usefulness:** evaluate at least 12 projects across the three predeclared lifecycle strata and observe at least three material decisions that change after evidence review. Include unchanged, negative, contradictory, and inconclusive cases. This is a feasibility/usefulness sample, not statistical or causal proof.
- **Gate 2 — continuous ingestion:** justify it only with measured freshness/volume needs that local collection cannot reasonably meet, plus a tested permission, failure, reconciliation, privacy, and cost model.
- **Gate 3 — deployment expansion:** require stable evidence contracts, tenant/authorization isolation, secrets lifecycle, backup/restore/export/deletion, residency, SLO/cost, and cross-tenant security evidence.

A gate passes only when its evidence exists and limitations are recorded. Calendar completion, code presence, CI success, or a closed issue does not substitute for gate evidence.

## 8. Current verified position and remaining work

The coordinating [Issue #71](https://github.com/mojtaba-arvin/openstrategist/issues/71) tracks the self-owned pilot. The protected default branch is `main`. PRs #161 and [#162](https://github.com/mojtaba-arvin/openstrategist/pull/162) are merged, and their topic refs have been removed. The latest complete branch inventory contains only `main`; the open-PR inventory is empty.

### Evidence and measurement contract

- The active objective is registered in `data/projects/registry.json` with one action-level `policy-gate-success-rate` measurement contract.
- The baseline and threshold evidence IDs resolve in the canonical Evidence Ledger to source-observed, project-specific records from repository ID `1484734686`.
- The contract defines a same-repository PR cohort, a one-sample feasibility baseline of 1.0, a target of at least 1.0, explicit confounders and stop conditions, and an evaluation window from `2026-12-13T20:00:00Z` through `2026-12-14T12:17:00Z`. This is a bounded engineering-safety gate, not a statistically reliable rate estimate or a customer-value measure.
- The persisted canonical Evidence Ledger contains 48 bundles and 16,406 source-observed records. Its attribution summary is 567 project-specific and 15,839 unattributed; the latter remain unattributed. Ledger digest: `5612a7d7d4b82b77a9da325c7c3039b269f80071d7373c4c65dafd5da765f680`.

### Fresh full-corpus replay

Full-corpus processing run [#49253181872](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49253181872) completed successfully against the evidence snapshot at `main` SHA `8bb0da72a4cf89f11db81c10c7d4bc22d88dab91`. It processed all 48 bundles / 16,406 records and passed all 216 regression tests.

- PRA produced 27 assessments. For `project-openstrategist-demo`, value remains unknown; product, engineering, operational, and sustainability are partially evidenced. Freshness remains `not_assessed`; repository evidence does not establish customer value or production use.
- The run reconstructed 80/80 DecisionClaims with 100% traceability, zero blocked claims, and zero captured-query claims. This is reconstruction/traceability evidence, not proof that humans accepted or acted on those claims.
- The project SBD run produced zero hypotheses and `no_defensible_hypothesis`. Its only `bottleneck.signal` record, `github:sha256:de8901b890d372f51cd5e0303d7414e8acc4cf445baa3f3b30b1ba2b3078cd0f`, was rejected because `reversibility.level` was `easy`, outside the protocol's accepted values (`hard_to_reverse`, `costly_to_reverse`, `easy_to_reverse`). The signal also describes the earlier missing-contract/empty-ledger state and is not current evidence.
- NBA generated one proposal with `recommended_evidence_gathering` and `gather-objective-linked-evidence`. It correctly proposed evidence gathering rather than an intervention. The required next observation is a project-specific symptom linked to the declared objective, with at least one alternative explanation and a falsification test; repository activity must not be substituted for that observation.
- The replay exposed an NBA ownership propagation defect: the active measurement contract declares both decision and evidence owners, but the generated proposal left both fields null and retained an owner-identification dependency. PR [#162](https://github.com/mojtaba-arvin/openstrategist/pull/162) adds unambiguous owner propagation and tests conflicting/missing-owner behavior without granting a decision or authorization.

### Post-merge owner propagation verification — 2026-12-14

The fresh full-corpus workflow [#49257614571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49257614571) ran on the exact post-merge `main` SHA `e86aefabb6d7cf5c337446b77213fc5d5b8a6636`. Its processing artifact `openstrategist-processing-e86aefabb6d7cf5c337446b77213fc5d5b8a6636` (artifact ID `16736607724`) confirms the generated NBA proposal carries both declared owners as `mojtaba-arvin` and recommends `gather-objective-linked-evidence`. The run processed 48 bundles / 16,406 records, 20 candidates, 27 PRA assessments, and 80/80 traceable DecisionClaims; the complete 218-test regression suite passed. SBD correctly remains `no_defensible_hypothesis`; no current objective-linked symptom passed the evidence screen. This verifies the #162 fix, not a human decision, execution authorization, live action, or outcome.

### Execution and outcome

- The immutable Execution Ledger remains empty: no live pilot action has been executed or recorded.
- Scheduled observer run [#49238722254](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49238722254) completed successfully on the earlier main snapshot and published artifact `execution-outcomes-49238722254`. Since no execution record exists, this verifies only the observer's safe empty-state path; it is not an execution-linked post-action observation or an outcome.
- The production policy permits `pull_request.merge` only after exact-SHA preflight, an admissible current proposal/measurement contract, verified branch protection, successful required checks, resolved review threads, and no admin override. It continues to deny branch deletion, direct default-branch writes, force-pushes, governance bypass, CI weakening, secrets, releases, deployments, and external writes.

### Remaining sequence

1. **Complete — post-merge owner propagation:** replay [#49257614571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49257614571) ran on exact `main` SHA `e86aefabb6d7cf5c337446b77213fc5d5b8a6636`. The report confirms both `decision_owner` and `evidence_owner` are `mojtaba-arvin`; missing/conflicting owner cases remain covered by regression tests. All 218 tests passed. The run processed 48 bundles / 16,406 records, 20 candidates, 27 PRA assessments, and 80/80 traceable DecisionClaims. SBD remains `no_defensible_hypothesis`; NBA recommends `gather-objective-linked-evidence`.
2. Obtain a fresh, source-observed, project-specific bottleneck symptom tied to the active objective, with at least one competing explanation and a falsification test. The rejected historical signal must not be repaired in place or reused as current evidence.
3. Re-run PRA/SBD/NBA with the new immutable evidence record and inspect the resulting proposal. Preserve no-hypothesis/insufficient-evidence outcomes when warranted.
4. Build the exact-SHA execution plan for any selected policy-allowlisted action. Dispatch no mutation unless the plan returns `authorized_pending_execution` and every repository/protection/check precondition is verified.
5. If authorized, carry one bounded action through a topic branch and normal PR; record exact execution, request, source/base/head/merge SHAs, checks, and disposition in the append-only Execution Ledger.
6. Verify scheduled post-action observations inside the registered window and publish an execution-linked outcome classification. Missing or confounded observations remain inconclusive/not-attributable.

The public Collector App acceptance work in Issues #29 and #36 is a separate external-source lane. It is not a prerequisite for the self-owned pilot and must not be presented as independently validated until an external maintainer completes the installation-only acceptance test.

## 9. Decision rule

When choosing the next action, prefer the smallest reversible step that closes the most consequential evidence gap while preserving policy, provenance, and reproducibility. If no action has an admissible baseline/threshold or the evidence cannot distinguish competing explanations, choose evidence gathering or no action. Never turn uncertainty into permission.
