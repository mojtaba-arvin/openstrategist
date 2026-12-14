# Protocol 3: Next Best Action and Decision Outcome Evaluation

## 1. Purpose and decision question

Next Best Action and Decision Outcome Evaluation (NBA) turns sufficiently supported bottleneck hypotheses into bounded Decision Proposals, preserves the accountable human's disposition, and evaluates the resulting decision and outcome.

It answers:
- Which available action, including no action or evidence gathering, best addresses the validated objective gap under current constraints?
- What mechanism is expected to connect the action to a target outcome?
- What are the costs, risks, dependencies, reversibility, and unknowns?
- Who owns the decision, and what commitment or authorization is actually being granted?
- What evidence will be collected, over what experiment-specific horizon, to evaluate the mechanism and outcome?
- Did OpenStrategist improve decision quality, regardless of whether the project outcome was positive?

A recommendation is not a decision, an authorization, an execution, or an outcome. NBA is read-only in the initial product. It does not commit strategy, grant tool permissions, or execute repository/product changes.

## 2. Inputs and eligibility

### Required inputs

- Strategic Project ID, declared objectives, constraints, and decision context.
- A versioned Project Reality Assessment and Strategic Bottleneck Detection run.
- A bottleneck hypothesis with supporting/contradicting evidence, alternatives, uncertainty, and a falsification test.
- Immutable Evidence Bundle IDs and evidence references.
- Decision owner or an explicit statement that ownership is not yet assigned.
- Protocol version and configuration.

### Optional inputs

- Prior proposals, human decisions, execution records, and outcomes.
- Cost/resource estimates, risk register, dependency map, and delivery constraints.
- Baselines, comparison cohorts, prior experiments, and operational measurements.
- Human-reported dissent, concerns, and organizational context.

### Eligibility rule

Do not generate an intervention proposal from an unsupported root-cause claim. If SBD reports insufficient evidence to rank or a hypothesis remains highly uncertain, the next best action may be a bounded evidence-gathering test, clarification of objectives, or explicit no-action/defer decision. Do not disguise an evidence gap as a recommendation to rewrite, add features, or increase repository activity.

## 3. Candidate action generation and option comparison

### 3.1 Candidate generation

Generate a bounded set of options from the bottleneck hypothesis and decision context. Consider:
- address the proposed mechanism directly;
- run a smaller reversible experiment;
- gather evidence that distinguishes competing explanations;
- remove a dependency or precondition;
- defer until a declared trigger;
- take no action and record why.

Include the status quo/no-action option when it is a plausible choice. Do not generate actions solely because an agent can implement them.

### 3.2 Compare options transparently

For each option, record:

| Comparison field | Required reasoning |
|---|---|
| Target hypothesis | Which bottleneck hypothesis and objective does the option address? |
| Expected mechanism | What intermediate change is expected, and why should it affect the objective? |
| Evidence basis | Which evidence supports the mechanism, and which assumptions remain? |
| Expected outcome | What target outcome should change, for which population/cohort and horizon? |
| Leading indicators | Early observable signals that the mechanism is operating |
| Lagging indicators | Later outcome measures tied to the declared objective |
| Cost and effort | Time, money, opportunity cost, infrastructure, and ongoing maintenance |
| Risk and adverse effects | Security, privacy, reliability, user, organizational, and opportunity risks |
| Reversibility | How easily the option can be stopped or undone; what is irreversible |
| Dependencies/preconditions | People, permissions, data, services, sequencing, and external decisions required |
| Time to signal | When a meaningful leading indicator could reasonably be observed |
| Uncertainty | Evidence gaps, alternative explanations, and estimate limitations |
| Stop/change conditions | Evidence or conditions that would stop, narrow, or change the option |

Do not hide value judgments in a weighted total. Preserve tradeoffs. If options cannot be compared fairly because evidence, scope, or objectives differ, state that explicitly.

### 3.3 Expected mechanism must be falsifiable

Every proposal states a causal chain in bounded terms:

    Selected action
        -> intended intermediate change
        -> leading indicator
        -> target outcome / lagging indicator

Each arrow is a claim with evidence or an explicit assumption. State what should be observed if the mechanism is operating and what result would weaken or reject it. A feature being implemented or an issue being closed is not itself proof of the target outcome.

## 4. Decision Proposal record

A Decision Proposal is an immutable, versioned recommendation artifact. It does not contain human commitment or execution permission.

| Field | Required content |
|---|---|
| Proposal identity | Proposal ID, version, project ID, creation time, author/agent identity |
| Context | Objective, decision question, assessment window, constraints, decision owner |
| Upstream references | PRA run ID, SBD run ID, bottleneck hypothesis ID/status, Evidence Bundle IDs |
| Problem statement | Observed gap and its supporting evidence, separated from inferred cause |
| Options | Recommended option, alternatives, no-action option, and rationale |
| Expected mechanism | Falsifiable action-to-intermediate-change-to-outcome chain |
| Target outcome | Objective-linked result, target population/cohort, and evaluation horizon |
| Indicators | Leading and lagging measures, definitions, source, collection method, and limitations |
| Baseline | Pre-intervention value/context, time window, cohort, and data quality |
| Counterfactual/comparison | Proposed comparison or counterfactual and why it may be informative; limitations |
| Evaluation plan | Horizon, review trigger, evidence collection owner, analysis method, and stop/change conditions |
| Costs and risks | Effort, financial/operating cost, opportunity cost, adverse effects, and uncertainty |
| Reversibility | Reversal/compensation plan and irreversible consequences |
| Dependencies | Preconditions, resource owners, external approvals, and sequencing |
| Assumptions | Explicit assumptions, confidence limitations, and what would invalidate the proposal |
| Human boundary | Accountable decision owner; explicit statement that the proposal grants no execution authorization |

If a field is unknown, record unknown and its decision consequence. Do not invent baseline values, success thresholds, or owner identities. Targets and thresholds must come from the project or a predeclared experiment design.

When an objective has measurement contracts, the proposal may carry a decision owner or evidence owner only when the relevant declared contracts agree on one non-empty owner. Conflicting or missing owners remain `null` and the proposal records the unresolved owner dependency. A declared owner identifies accountability for review or evidence collection; it does not create a human decision, commitment, or execution authorization.

## 5. Separate objects and states

The protocol maintains separate records for proposal, human decision, execution authorization, execution, and outcome. They must not be collapsed into one status field.

### 5.1 Decision Proposal

The agent creates and versions a proposal. Proposal lifecycle may be proposed, ready for human review, withdrawn, or superseded. Changing the recommendation creates a new proposal version; the original remains available.

### 5.2 Human Decision Record

An accountable human records a disposition:

- **Accepted:** the proposal is accepted as written. This is a strategic commitment, not an execution authorization.
- **Modified:** a different scope/option is selected. Record the modifications and link the resulting proposal/version or human-defined action.
- **Rejected:** the proposal is not adopted. Record the rationale and selected alternative if any.
- **Deferred:** no commitment now; record the trigger/date/condition for reconsideration.
- **No action:** the human explicitly chooses the status quo or no intervention; record why and what would cause reconsideration.
- **Not reviewed:** no human disposition was recorded by the review trigger. This is missing decision evidence, not rejection, acceptance, or success.

Required Decision Record fields:
- decision ID, proposal ID/version, project ID;
- disposition and selected option;
- decision owner and decision timestamp;
- rationale and evidence considered;
- accepted modifications, if any;
- rejected alternatives and reasons;
- dissent/override and the person/role expressing it, where recorded;
- review trigger and next review owner;
- explicit statement whether any execution authorization was separately issued.

A human override is preserved as a decision event with its rationale and relationship to the original proposal. Do not overwrite the agent recommendation or present the override as agent agreement.

The machine-readable Draft 2020-12 schema is [decision-record.schema.json](../../schemas/decision-record.schema.json). Representative accepted, modified, no-action, and not-reviewed records are in [examples/decision-records](../../examples/decision-records/). The schema enforces owner/disposition consistency, explicit review state, and the separation between decision references and execution authorization. Validate it with:

    python3 -m unittest discover -s tests -p test_decision_record_contract.py -v

### 5.3 Execution Authorization

Authorization is a separate, explicit, scoped, time-bounded, revocable grant. It records:
- authorizing human and authority basis;
- actor/tool allowed to act;
- exact resource/action scope and constraints;
- effective time, expiry, and revocation;
- required preview/dry-run and audit conditions;
- approval evidence.

Acceptance of a proposal does not imply authorization. The initial OpenStrategist product does not issue or exercise repository/product write permissions. Any future execution adapter requires separate security design, least privilege, policy checks, and explicit human authorization.

### 5.4 Execution Record

An Execution Record describes what actually happened, not what was recommended or authorized. If an external human/tool executes an action, record:
- execution ID, linked Decision Record and Authorization where applicable;
- actor, action, resource scope, and timestamps;
- status: not started, in progress, succeeded, partial, failed, cancelled, or rolled back;
- actual changes/deviations, result evidence, and failure reason;
- rollback/compensation and remaining effects.

A successful command or merged pull request does not prove a successful project outcome. Initial OpenStrategist does not execute or create repository writes.

### 5.5 Outcome Record

An Outcome Record captures observed results for the declared evaluation horizon:
- outcome ID, linked proposal, decision, and execution (if any);
- evaluation window and review trigger;
- target outcome and leading/lagging indicators;
- baseline/comparison and observed values, with evidence IDs;
- population/cohort, measurement method, and coverage/freshness;
- concurrent changes, external conditions, confounders, and attribution threats;
- outcome classification and rationale;
- limitations, dissent, and next review/evidence request.

## 6. Outcome classifications and attribution

Classify the evidence about the proposal's expected contribution, not the project's overall worth.

| Classification | Meaning |
|---|---|
| **Supported contribution** | Observations are consistent with the expected mechanism and indicate the action plausibly contributed to the outcome within the declared scope. This is not causal proof unless stronger identification is justified |
| **Unsupported** | Available evidence does not support the claimed contribution or expected mechanism, but does not establish the opposite |
| **Contradicted** | Adequate evidence conflicts with a material prediction or indicates the proposed mechanism did not operate as expected |
| **Inconclusive** | Evidence is missing, mixed, low-quality, underpowered, stale, or otherwise insufficient to distinguish the possible outcomes |
| **Not attributable** | An outcome was observed, but the action's contribution cannot reasonably be separated from concurrent changes, external conditions, selection effects, or the absence of a credible comparison |

These classifications are not project-health states. A project may improve while the recommendation is contradicted or not attributable; a project may worsen while the recommendation was a reasonable decision given the evidence available at the time.

### Distinguish unsupported, contradicted, inconclusive, and not attributable

- Use **unsupported** when the claimed contribution lacks supporting observations, but there is no decisive contrary evidence.
- Use **contradicted** when adequate evidence directly conflicts with a predicted mechanism or result.
- Use **inconclusive** when measurement or evidence quality cannot resolve the question.
- Use **not attributable** when the outcome is real but causal contribution cannot be isolated.

Do not force a classification when evidence supports more than one interpretation; record the ambiguity and the additional evidence needed.

## 7. Baseline, counterfactual, and evaluation design

### 7.1 Predeclare the plan

Before intervention, define:
- target outcome and leading/lagging indicators;
- metric definitions, data source, population/cohort, and observation window;
- baseline period and data quality;
- comparison/counterfactual strategy and known limitations;
- experiment-specific evaluation horizon and review trigger;
- concurrent changes to track;
- stop, rollback, or modification criteria;
- owner responsible for collecting and reviewing evidence.

Do not change success criteria after seeing results without recording a new protocol/experiment version and rationale.

### 7.2 Counterfactual limitations

A baseline or before/after comparison alone does not establish causality. Record threats such as:
- seasonality and external market/product changes;
- selection effects and changing user cohorts;
- regression to the mean;
- concurrent engineering/product/operational interventions;
- spillovers between comparison groups;
- instrumentation or metric-definition changes;
- small samples, missing observations, and survivorship bias.

A comparison group, phased rollout, matched case, historical baseline, or qualitative process tracing may strengthen interpretation when appropriate, but none guarantees causal identification. State what the design can and cannot support.

Use **evidence-supported contribution** unless a stronger causal claim is justified by the design and evidence. Do not say an action caused an outcome merely because the outcome followed it.

### 7.3 Evaluation horizons and missed reviews

The evaluation horizon belongs to each experiment/intervention and is declared before the action. Framework gate progression remains evidence-based, not calendar-deadline-driven.

If the planned review is missed:
- record the review as not performed;
- mark evaluation evidence as missing;
- preserve the planned horizon and missed trigger;
- do not silently count the proposal or project as successful;
- define a new review trigger only through an explicit update.

## 8. Protocol-level evaluation: did OpenStrategist improve decision quality?

Evaluate recommendation quality separately from decision disposition, execution quality, and project outcome.

### Recommendation quality

- Was the proposal traceable to PRA/SBD findings and evidence?
- Was the bottleneck hypothesis sufficiently supported or was the recommendation correctly limited to evidence gathering?
- Were alternatives, no-action, costs, risks, reversibility, and dependencies represented fairly?
- Was the expected mechanism falsifiable and the evaluation plan feasible?
- Was uncertainty calibrated and were material assumptions visible?

### Decision-process quality

- Did the accountable human understand the proposal and its limitations?
- Was the decision rationale recorded?
- Were rejected alternatives, dissent, modifications, overrides, and no-action choices preserved?
- Did the proposal materially improve, clarify, or challenge the decision?
- Was the decision appropriate to the information and constraints available at that time?

### Execution and outcome quality

- Was any authorization explicit and scoped?
- Did execution match the authorized scope, and were deviations recorded?
- Were outcomes measured under the predeclared plan?
- Were adverse effects and unintended consequences recorded?
- Is the outcome classification justified, including inconclusive/not-attributable cases?

A positive project outcome is not automatically attributed to OpenStrategist. A negative outcome does not automatically mean the recommendation was poor. Evaluate the quality of the decision process using information available at decision time, then separately evaluate what happened.

## 9. End-to-end procedure

1. **Establish context:** pin project, objective, decision owner, constraints, time horizon, and relevant PRA/SBD runs.
2. **Check hypothesis eligibility:** verify evidence references, alternatives, uncertainty, and falsification test; if insufficient, propose evidence gathering or no action rather than an intervention.
3. **Generate options:** include a direct intervention, a reversible test, evidence gathering, defer, and no action where relevant.
4. **Compare options:** record mechanism, outcomes, indicators, costs, risks, reversibility, dependencies, and uncertainty without an opaque aggregate.
5. **Draft immutable Decision Proposal:** pin evidence and protocol versions, expected mechanism, baseline/counterfactual, and experiment-specific evaluation plan.
6. **Human review:** record accepted, modified, rejected, deferred, no-action, or not-reviewed disposition with owner and rationale.
7. **Authorization boundary:** if action execution is contemplated, require a separate explicit authorization; proposal acceptance is insufficient. Initial OpenStrategist remains read-only.
8. **Record execution evidence:** if a human/external tool acts, create an Execution Record with actual scope, result, and deviations.
9. **Review outcomes:** collect evidence at the predeclared horizon; classify supported contribution, unsupported, contradicted, inconclusive, or not attributable.
10. **Evaluate decision quality:** assess recommendation quality, decision process, execution adherence, and outcome separately.
11. **Preserve learning:** retain rejected options, overrides, no-action, missed reviews, negative/null results, and revised hypotheses.

## 10. Worked examples

The examples are synthetic and illustrate record semantics, not expected outcomes or thresholds.

### 10.1 Accepted proposal with supported contribution

**Context:** PRA shows repeated user setup failures; SBD identifies onboarding friction as a testable Product Progress hypothesis, with direct usability evidence and a reversible test.

- Proposal: run a limited onboarding simplification experiment for the affected cohort.
- Expected mechanism: fewer setup steps should reduce setup failure (leading indicator) and increase successful completion of the target workflow (lagging outcome).
- Baseline: setup completion and task completion for the declared cohort/window, with instrumentation coverage recorded.
- Counterfactual: a comparable cohort or phased rollout if feasible; limitations and spillovers documented.
- Costs/risks: small implementation and support cost; risk of confusing existing users; rollback path specified.
- Human decision: accepted by the named owner. This does not itself authorize OpenStrategist to change the product.
- Authorization/execution: the human separately authorizes an external team to implement the limited experiment; the execution record captures the actual change.
- Outcome: observed setup failures decline and task completion improves for the declared cohort, with no material concurrent change identified. Classification: **Supported contribution**, not proof of universal causality.
- Decision evaluation: recommendation was evidence-traceable, reversible, and included an evaluation plan; record whether it improved the human decision.

### 10.2 Rejected proposal

**Context:** SBD proposes adding broad user-level telemetry to diagnose adoption uncertainty, but the privacy impact and data-retention burden are not justified by the expected information gain.

- Proposal: instrument detailed user-level behavior.
- Human decision: rejected; rationale cites privacy risk and insufficient minimization.
- Rejected alternative: broad telemetry is preserved in the record and not silently removed.
- Selected alternative: request aggregated, privacy-preserving evidence or conduct voluntary interviews.
- Authorization/execution: none for the rejected proposal.
- Outcome: the rejected proposal has no execution outcome. The decision can still be evaluated for evidence quality, privacy reasoning, and whether the alternative reduced uncertainty.
- Correct classification: no outcome attribution to the rejected action; do not call the project successful because the proposal was rejected.

### 10.3 Modified proposal and human override

**Context:** The proposal recommends a major architecture rewrite to address slow delivery. The human owner considers the evidence insufficient for a rewrite and chooses a bounded profiling and dependency-isolation experiment instead.

- Original proposal: rewrite a subsystem.
- Decision: modified/overridden by the human, with rationale and dissent preserved.
- New action: profile the actual workload and isolate one dependency behind a narrow interface.
- New proposal/version: records the changed scope, expected mechanism, lower reversibility risk, and new evaluation plan.
- Outcome: profiling identifies an external service latency issue, not the proposed internal architecture bottleneck.
- Classification for original mechanism: **Contradicted** if the measurement adequately rules it out for the tested workload; otherwise **Inconclusive**.
- Learning: preserve the original recommendation and the human's correction; do not rewrite history to make the agent appear correct.

### 10.4 Deferred proposal

**Context:** A storage migration could improve future scale but is costly and hard to reverse. Current workload evidence does not show that the existing system is near its declared capacity limit.

- Human decision: deferred until a declared load/latency threshold or customer requirement is observed.
- Review trigger: a specific workload measure, source, and owner are recorded.
- No execution authorization is created.
- Outcome: until the trigger is evaluated, the proposal is deferred, not successful or failed.
- If the trigger is never reviewed, record missing evaluation evidence rather than counting the deferral as success.

### 10.5 Not-reviewed proposal

**Context:** A proposal is sent to the decision owner, but the review trigger passes without a response.

- Record: disposition **Not reviewed**, no decision owner response, trigger date, and missing review evidence.
- Do not infer rejection, acceptance, or tacit consent.
- No authorization or execution follows.
- Follow-up: reassign or renew the review trigger only through an explicit human process.
- Evaluation: count the missed review as a process gap, not a positive outcome.

### 10.6 Inconclusive outcome

**Context:** A small onboarding experiment shows a change in the leading indicator, but the observation window is too short and the cohort too small to assess the lagging outcome.

- Record observed leading indicator and evidence quality.
- State that the lagging outcome is not yet assessable.
- Classification: **Inconclusive**.
- Next step: extend or redesign the evaluation only if the expected information value justifies the additional cost.
- Do not convert an early directional signal into a success claim.

### 10.7 Contradicted outcome and not-attributable outcome

**Contradicted:** A proposal predicts that reducing build steps will materially reduce installation failures. A controlled test with adequate coverage shows installation failures remain unchanged and the observed failures occur after installation. The predicted mechanism is contradicted for the tested scope; preserve the result and investigate alternatives.

**Not attributable:** A proposal is followed by improved adoption, but a pricing change, marketing campaign, and major product release occurred in the same window with no credible comparison. The adoption increase is real, but the proposal's contribution cannot be isolated. Classify **Not attributable**, not Supported contribution.

## 11. Output contract

An NBA run contains:
- immutable proposal IDs/versions and links to PRA/SBD runs and evidence bundles;
- options considered, including no action where relevant;
- mechanism, target outcome, leading/lagging indicators, baseline, comparison/counterfactual, and limitations;
- cost, risk, reversibility, dependencies, uncertainty, owner, and review trigger;
- human Decision Record or explicit not-reviewed state;
- separate Authorization and Execution Records only when they exist;
- Outcome Record with evidence IDs and attribution classification;
- protocol-level decision-quality evaluation and lessons;
- rejected alternatives, dissent, overrides, missed reviews, and unresolved evidence gaps.

## 12. Safeguards and versioning

- Initial OpenStrategist behavior is read-only: it recommends and records; it does not commit strategy or execute repository/product changes.
- Consequential or low-reversibility actions require explicit human commitment. Any execution also requires a separate scoped authorization.
- Baseline/counterfactual alone do not prove causality. Use evidence-supported contribution unless stronger identification is justified.
- Experiment horizons belong to experiments; framework Gate progression is evidence-based rather than calendar-deadline-driven.
- Failure to perform a planned review is recorded as missing evaluation evidence, not silently counted as success.
- Preserve rejected alternatives and outcomes that contradict the recommendation.
- A proposal modification creates a new version; decisions, authorizations, executions, and outcomes remain separate immutable records.
- Changes to state semantics, required proposal fields, outcome classifications, or evaluation rules require a protocol version change and migration note.
