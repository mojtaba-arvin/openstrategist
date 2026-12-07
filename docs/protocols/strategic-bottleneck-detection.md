# Protocol 2: Strategic Bottleneck Detection

## 1. Purpose and decision question

Strategic Bottleneck Detection (SBD) generates and compares a bounded set of falsifiable hypotheses about constraints limiting a Strategic Project's progress toward declared objectives.

It answers:
- Which observed gap or tension may be materially limiting a declared objective?
- What causal mechanism could connect the proposed constraint to that observed symptom?
- What evidence supports or contradicts the mechanism?
- Which alternative explanations remain plausible?
- What observation or test would weaken, reject, or strengthen the hypothesis?
- Is there enough comparable evidence to prioritize one candidate over another?

A bottleneck is a hypothesis until tested. A symptom is not a cause. Correlation, sequence, or repository activity alone does not establish causation. The valid output may be **insufficient evidence to rank** or **no defensible bottleneck hypothesis yet**.

SBD does not commit strategy, authorize execution, or make changes to repositories/products.

## 2. Inputs and decision context

### Required inputs

- Strategic Project ID, declared purpose, objectives, constraints, and decision context.
- A versioned Project Reality Assessment (PRA) run with all five dimension records.
- Immutable Evidence Bundle IDs and evidence references used by PRA.
- Relevant prior decisions, interventions, and outcome records where available.
- Assessment window, lifecycle stratum, and protocol version/configuration.

### Optional inputs

- Additional source-observed, external-observed, deterministic-derived, and human-reported evidence.
- Prior bottleneck hypotheses, tests, and rejected explanations.
- Known dependencies, resource constraints, and cross-project/shared-source relationships.
- Explicit human concerns or alternative interpretations.

If the objective is missing, ambiguous, or disputed, do not manufacture a bottleneck ranking. The correct next step may be to clarify project intent or define a measurable objective.

## 3. Bottleneck taxonomy and boundaries

Generate candidates across the five strategic dimensions. The taxonomy is a retrieval and reasoning aid, not a requirement that every project has a bottleneck in every dimension.

| Dimension | Candidate bottleneck families | Evidence boundary and common false inference |
|---|---|---|
| **Value Progress** | Problem not sufficiently validated; target user/segment mismatch; value proposition unclear; adoption or retention barrier; outcome/economic value not demonstrated | Issue volume, stars, downloads, releases, or traffic alone do not prove demand or value. Low usage may reflect missing instrumentation, access, onboarding, or segment mismatch rather than absence of need |
| **Product Progress** | Missing critical capability; workflow mismatch; usability/onboarding friction; integration/accessibility barrier; feedback loop absent | Feature code or a closed issue does not prove a user can complete the intended task. User failure may arise from wrong task/segment, missing capability, or measurement bias |
| **Engineering Progress** | Architectural constraint; quality/test feedback weakness; security gap; performance/scalability limit; maintainability/dependency burden | CI failures, code churn, or technical debt indicators are symptoms. They do not by themselves establish root cause or user impact |
| **Operational Progress** | Installation/deployment friction; insufficient observability; incident response weakness; recovery/backup gap; support or operating-cost constraint | A runbook or deployment manifest proves documentation/configuration exists, not that installation, monitoring, incident response, or recovery succeeds in a real environment |
| **Sustainability Progress** | Maintainer/team capacity constraint; contributor continuity or knowledge concentration; funding/resource uncertainty; support burden; succession risk | Slow response or low commit frequency does not prove burnout, low motivation, or lack of capacity. These require appropriate human-reported or operational evidence |

A candidate may span multiple dimensions. For example, an onboarding issue may appear as Product Progress friction and reduce observed Value Progress; this does not prove which is the root constraint. Record the cross-dimension relationship as a causal hypothesis.

## 4. Candidate generation and evidence retrieval

### 4.1 Candidate generation

Generate candidates only from:
- a documented gap between an objective/target and the PRA evidence-backed position;
- a material contradiction or tension in the evidence;
- a constraint explicitly reported by a responsible human;
- a dependency whose failure is observed and relevant to an objective;
- a repeated outcome pattern that has a plausible, testable mechanism.

Do not generate a bottleneck merely because:
- a metric is available;
- a repository is inactive or unusually active;
- a project lacks data;
- a model suggests a familiar industry pattern;
- an issue, test failure, incident, or delay exists without showing material relation to an objective.

A candidate must be decision-relevant: if it were true and relieved, some declared objective, constraint, or next decision would materially change.

### 4.2 Retrieval procedure

For each candidate, retrieve:
1. supporting evidence IDs and the exact claim each supports;
2. contradicting evidence IDs and what they challenge;
3. evidence coverage, freshness, attribution, provenance, sample/cohort, and collection method;
4. relevant human context and declared assumptions;
5. evidence from other dimensions that may explain the same symptom;
6. missing evidence that would distinguish this candidate from alternatives.

Model-inferred material may suggest a candidate or search query, but it is not supporting source evidence. The model must expose its inputs and uncertainty and cannot verify its own hypothesis by restating it.

## 5. Hypothesis structure

Every candidate is recorded using the following structure.

| Field | Required content |
|---|---|
| Hypothesis ID and status | Stable ID; proposed, evidence-screened, test-planned, under-test, supported (provisional), weakened, rejected, inconclusive, or superseded |
| Project/objective | Project ID, affected objective, target window, and decision relevance |
| Dimension(s) | One or more of the five dimensions; primary dimension and cross-dimension links |
| Observed symptom | Bounded observation with evidence IDs; do not state a cause here |
| Proposed bottleneck | The hypothesized constraint, stated in falsifiable language |
| Causal mechanism | A stepwise explanation connecting the constraint to the symptom and objective shortfall |
| Supporting evidence | Evidence IDs, exact claims supported, relevance, provenance, coverage, freshness, and limitations |
| Contradicting evidence | Evidence IDs, exact claims challenged, and why they matter |
| Assumptions and unknowns | Explicit assumptions, missing measurements, and attribution uncertainty |
| Alternative explanations | At least one plausible competing explanation, or a reason why none is currently available |
| Predicted implication | What should be observable if the mechanism is materially true |
| Falsification test | Test/observation, measure, cohort/scope, comparison/baseline, evaluation horizon, and result that would weaken or reject the hypothesis |
| Severity | Consequence of leaving the constraint unresolved relative to the declared objective and time horizon |
| Leverage | Expected effect if the mechanism is relieved; evidence and dependencies supporting that expectation |
| Reversibility | How easily the proposed intervention can be undone; distinguish the intervention's reversibility from confidence in the hypothesis |
| Uncertainty | Quality/coverage of evidence, causal identification, alternatives, and remaining unknowns |
| Decision implication | What decision could change if the hypothesis is strengthened, weakened, or rejected |

A hypothesis must not be marked supported merely because a model assigns high confidence. Supported is provisional and means the evidence strengthens the mechanism under the stated test; it is not proof of universal causation.

## 6. Causal reasoning: symptom, mechanism, and alternatives

### 6.1 Required separation

- **Observed symptom:** what the evidence directly shows.
- **Bottleneck hypothesis:** the proposed constraint that may explain the symptom.
- **Causal mechanism:** the intermediate steps by which the constraint affects the objective.
- **Alternative explanation:** another mechanism that could produce the same symptom.
- **Falsification condition:** an observation that would materially weaken or reject the proposed mechanism.

Do not skip from symptom to intervention. A test failure is not automatically an engineering bottleneck; it may be a flaky environment, incorrect test, dependency outage, or a problem irrelevant to the declared objective.

### 6.2 Causal map

Use a directed map when a candidate has multiple steps or dependencies. Label every edge as observed, externally supported, or hypothesized. An edge based only on temporal order or correlation remains hypothesized.

Example structure:

    Constraint hypothesis
          |
          v
    Intermediate mechanism
          |
          v
    Observed symptom
          |
          v
    Objective gap

Competing explanations must be represented as separate paths, not hidden in a single narrative. Shared causes and feedback loops are recorded explicitly; do not claim a unique root cause when the evidence supports multiple interacting constraints.

### 6.3 Cross-dimension caution

A product usability problem may reduce adoption, but weak adoption can also arise from segment mismatch, pricing, missing market access, or measurement failure. A release delay may be caused by technical debt, but it may also be a deliberate scope decision or lack of demand. A slow maintainer response may reflect limited capacity, planned leave, low urgency, or an intentional maintenance posture; it is not a wellbeing diagnosis.

## 7. Separate comparison dimensions

Assess severity, leverage, reversibility, and uncertainty separately. Do not multiply them, sum them, or hide tradeoffs in an opaque score.

| Comparison dimension | Question | Suggested qualitative expression |
|---|---|---|
| **Severity** | If the candidate is true and remains unresolved, how materially does it constrain the declared objective in the stated horizon? | Low, moderate, high, or unknown, with an impact rationale |
| **Leverage** | If the mechanism is relieved, how much improvement is plausible and through what path? | Low, moderate, high, or unknown, with dependencies and evidence |
| **Reversibility** | How costly or difficult would the proposed intervention be to undo? | Easy to reverse, costly to reverse, hard to reverse, or unknown |
| **Uncertainty** | How much remains unknown about evidence, attribution, causal mechanism, and alternatives? | Low, moderate, high, or unknown, with explicit sources of uncertainty |

These categories are descriptive, not calibrated numeric scales. The same label must not imply identical impact across unrelated projects. Record the rationale and decision context.

### 7.1 When comparison is defensible

Compare candidates only when they address a sufficiently shared decision context:
- same Strategic Project and relevant objective set, or a clearly justified cross-project comparison;
- compatible assessment windows and lifecycle context;
- comparable evidence quality/coverage or explicit adjustment for differences;
- declared intervention horizon and resource constraints;
- visible tradeoffs across severity, leverage, reversibility, and uncertainty.

Use a transparent partial ordering where one candidate is better supported on the decision-relevant criteria without being worse on material constraints. If one candidate is more severe but much less certain, or high leverage but hard to reverse, preserve the tradeoff for human judgment.

### 7.2 When ranking is not justified

Return **insufficient evidence to rank** when:
- objective or success criteria are unclear;
- evidence coverage or project attribution differs materially;
- competing mechanisms explain the same symptom and no distinguishing evidence exists;
- severity/leverage estimates depend on unsupported assumptions;
- candidate time horizons or populations are not comparable;
- a low-reversibility intervention would be selected mainly on model inference;
- available evidence supports a gap but not its cause.

Do not force a ranked list to satisfy a UI or report format. An unranked candidate set with an evidence request is a valid, useful output.

## 8. Falsification and test design

Every hypothesis requires a test before it can be treated as supported.

A test plan states:
- the mechanism being tested and the predicted implication;
- the smallest observable measure that can distinguish the candidate from its alternatives;
- source, cohort/population, project attribution, collection method, and evaluation window;
- baseline/comparison or counterfactual limitations;
- result patterns that strengthen, weaken, reject, or leave the hypothesis inconclusive;
- expected cost, risk, reversibility, owner, and required human authorization;
- evidence that must be retained for later reassessment.

Prefer tests that distinguish between competing explanations rather than tests that merely collect more of the same signal. A failed test can be inconclusive if measurement quality or sample coverage is inadequate; do not force a binary conclusion.

Do not infer causation from a before/after change alone. Record concurrent changes, selection effects, external conditions, and attribution limits. Use “evidence-supported contribution” unless stronger causal identification is justified.

## 9. Handling competing and interacting bottlenecks

Classify relationships where relevant:
- **Competing explanations:** different mechanisms may explain the same symptom.
- **Dependent constraints:** one constraint prevents another from being relieved.
- **Reinforcing loop:** two constraints plausibly amplify each other.
- **Shared constraint:** one constraint affects multiple objectives/dimensions.
- **Independent candidates:** separate issues with no established causal relation.

For interacting candidates:
1. draw the dependency/causal map;
2. identify which edges are evidence-backed versus hypothesized;
3. test the smallest upstream uncertainty first when doing so is safe and informative;
4. avoid double-counting the same symptom as multiple independent bottlenecks;
5. preserve the possibility that no single bottleneck explains the observed gap.

## 10. End-to-end procedure

1. **Establish decision context:** pin project, objective, time horizon, lifecycle stratum, constraints, and the relevant PRA run.
2. **Identify objective gaps:** use dimension-level PRA findings; do not treat activity metrics as objectives.
3. **Generate bounded candidates:** include only decision-relevant, falsifiable explanations.
4. **Separate symptom from cause:** write the direct observation before the mechanism.
5. **Retrieve evidence:** collect supporting, contradicting, and missing evidence with provenance, coverage, freshness, and attribution.
6. **Generate alternatives:** include plausible competing mechanisms and non-causal explanations such as missing instrumentation or changed scope.
7. **Map causal paths:** label evidence-backed and hypothesized edges.
8. **Assess comparison dimensions:** severity, leverage, reversibility, and uncertainty separately.
9. **Decide whether comparison is defensible:** rank only when the context and evidence support it; otherwise state insufficient evidence to rank.
10. **Design falsification tests:** define predictions, evidence, horizon, costs, risks, and human authority.
11. **Publish and preserve:** record candidates, rejected alternatives, uncertainty, and evidence requests as an immutable protocol run.

## 11. Outputs

An SBD run contains:
- run metadata: project, PRA run, bundle IDs, protocol version, assessment window, and decision context;
- a bounded candidate set with complete hypothesis records;
- evidence maps showing supporting, contradicting, and missing evidence;
- causal/dependency maps with edge labels;
- alternatives and rejected explanations with reasons;
- separate severity, leverage, reversibility, and uncertainty rationales;
- comparison result: transparent ordering, partial ordering, or insufficient evidence to rank;
- falsification test plans and minimal next evidence requests;
- human decision boundary and any authorization required;
- explicit limitations and reproducibility references.

The output is not an automatic work queue, a project-health score, a strategy decision, or permission to execute.

## 12. Worked examples

The examples are synthetic and demonstrate reasoning structure, not empirical benchmarks.

### 12.1 Contradictory evidence: adoption is rising but value is uneven

**Observed evidence:** External-observed usage data shows repeated use increasing in one user segment. Customer interviews from another segment report that the product does not solve the primary workflow. Repository activity shows frequent feature work, but it does not explain the segment difference.

**Candidate A — onboarding friction in the second segment**
- Symptom: the second segment abandons the workflow during setup, as shown by a scoped usability observation.
- Mechanism: onboarding friction prevents otherwise relevant users from reaching the core capability.
- Supporting evidence: observed setup failures and interview reports about setup.
- Contradicting evidence: users who complete setup still report that the core workflow is not valuable.
- Alternative: the segment's underlying need differs from the first segment.
- Falsification test: observe a small cohort using a simplified onboarding path and separately measure setup completion and successful completion of the core task. If setup improves but task value does not, onboarding is not the primary value bottleneck.
- Comparison: severity may be moderate/high for the affected segment; leverage is uncertain until task outcomes are measured; reversibility of a small onboarding experiment is high; uncertainty remains material.

**Candidate B — target-segment/value mismatch**
- Symptom: users in the second segment report low relevance even after reaching the product workflow.
- Mechanism: the current value proposition is not aligned with that segment's problem.
- Supporting evidence: interview statements from users who completed setup but did not find the workflow useful.
- Contradicting evidence: repeated use in the first segment demonstrates that the product may create value for a narrower audience.
- Alternative: the product capability is incomplete for the second segment.
- Falsification test: test the core problem/value proposition with the second segment independently of the current UI. If problem relevance is confirmed but task completion remains poor, investigate product capability instead.
- Comparison: neither candidate can be declared the single root cause from the current evidence. Preserve both and collect the distinguishing evidence before ranking.

### 12.2 Two competing explanations for low task completion

**Observed symptom:** A product's target users do not complete a key workflow. The event instrumentation is verified for the relevant step, but the current sample does not identify why.

- **Hypothesis A — missing core capability:** users cannot complete the task because a required operation is absent. Predicted implication: users who receive the missing operation in a controlled prototype should complete the task more often, while onboarding remains unchanged.
- **Hypothesis B — workflow/usability friction:** the capability exists but users cannot discover or understand it. Predicted implication: guided or redesigned interaction should improve completion without changing the underlying capability.
- **Contradicting evidence:** the current evidence confirms the capability is present in code and tests, but that does not prove users can discover it. A small number of support reports mention both missing behavior and confusing navigation.
- **Falsification plan:** inspect failed sessions, then run a task-based comparison that changes one factor at a time. Predeclare the task, cohort, success criterion, and observation horizon.
- **Correct interim output:** both hypotheses remain testable; do not select a root cause or prioritize a costly rewrite based only on code presence or issue volume.

### 12.3 Insufficient evidence to rank

**Observed evidence:** A repository has low recent activity and no recent releases. There is no current product usage data, customer feedback, operational telemetry, maintainer capacity report, or declared near-term objective.

Possible hypotheses include:
- the project has no current user demand;
- the project is in deliberate maintenance or transition;
- maintainers have limited capacity;
- the product is stable and requires little change;
- activity is occurring outside the connected repository.

The available evidence cannot distinguish these explanations. Low repository activity is a symptom of repository activity, not proof of low value, burnout, or project failure.

**Correct output:** insufficient evidence to rank. Request the current objective/lifecycle context, a human maintainer status report, and the smallest relevant external usage/operational evidence. Do not prescribe more commits or a rewrite.

## 13. Falsification, status transitions, and learning

Candidate status is updated only in a new protocol run:
- **Proposed:** a plausible, decision-relevant mechanism has been stated.
- **Evidence-screened:** supporting, contradicting, and missing evidence have been reviewed.
- **Test-planned:** a falsification test and evaluation horizon are declared.
- **Under-test:** the declared test is in progress.
- **Supported (provisional):** results strengthen the mechanism within the declared scope; not proof of universal causation.
- **Weakened:** evidence reduces the plausibility or materiality of the mechanism.
- **Rejected:** the predicted implication fails under adequate test conditions or a better-supported alternative explains the symptom.
- **Inconclusive:** the test/evidence cannot distinguish the mechanism.
- **Superseded:** a revised hypothesis replaces the candidate while preserving history.

Retain rejected and weakened hypotheses, failed tests, and no-result cases. Do not delete a hypothesis because it is inconvenient or because a recommendation was not adopted.

## 14. Human authority and safeguards

- SBD proposes hypotheses and tests; it does not decide the project's strategy.
- Consequential or low-reversibility interventions require explicit human commitment and, where applicable, separate execution authorization.
- Model-generated candidates expose inputs, uncertainty, alternatives, and falsification tests; a model cannot validate its own hypothesis.
- Do not infer mental health, burnout, motivation, or personal capacity from public activity signals.
- Do not use repository write permissions or automation credentials to implement a proposed intervention.
- Preserve rejected alternatives and human dissent/overrides.

## 15. Evaluation and versioning

Evaluate SBD by whether it:
- distinguishes symptoms from causes;
- surfaces credible alternative explanations and contradictions;
- avoids unsupported causal claims and false rankings;
- proposes tests that distinguish competing hypotheses;
- preserves rejected/inconclusive hypotheses;
- improves decision quality and evidence collection efficiency.

Every run pins PRA run ID, bundle IDs, protocol version, taxonomy version, configuration, and test horizon. Changes to taxonomy, hypothesis fields, comparison semantics, status transitions, or falsification rules require a protocol version change and migration note. Reassessment creates a new run; it never overwrites prior hypotheses or outcomes.
