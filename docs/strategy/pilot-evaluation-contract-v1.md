# Gate 0 pilot evaluation contract v1.0

**Status:** frozen protocol specification  
**Version:** 1.0.0  
**Governing Issue:** [#351](https://github.com/mojtaba-arvin/openstrategist/issues/351)

This contract freezes the pilot design before recruitment or post-review outcome inspection. Amendments require a new version, reason, effective date, and prospective application. Existing cases retain the version they used. This is a protocol, not evidence that the proposition is true.

## 1. Unit and lifecycle strata

The assessment unit is a **Strategic Project**, not a repository, organization, team, or issue. A project may span zero or more repositories and may require external or human-reported evidence. Repository activity alone must never determine lifecycle classification.

Assign exactly one stratum before PRA/SBD/NBA review:

| Stratum | Operational definition | Classification evidence |
|---|---|---|
| **Exploration / Validation** | Establishing whether the problem, intended users, value proposition, or proposed solution is sufficiently real to justify sustained investment. | Declared validation questions, problem/customer discovery, prototype/experiment status, unresolved assumptions, and the maintainer's next decision. |
| **Active Development / Growth** | Problem/solution direction is sufficiently established and the project is actively building, delivering, adopting, or expanding intended capability or reach. | Current product commitments, delivery/adoption objectives, user/stakeholder use where known, planned investment, and decision context. |
| **Maintenance / Transition** | Primary obligation is to sustain, support, secure, migrate, reduce, hand over, or sunset an existing project rather than pursue its prior growth direction. | Support/compatibility obligations, maintenance commitments, migration/sunset plans, redirected investment, and decision context. |

Ask the accountable maintainer for the current primary lifecycle objective and decision context. Record classification date, rationale, and evidence/assumption references. A second reviewer checks fit and confirms repository activity was not used as a proxy. Resolve disagreement before recruitment; otherwise mark the candidate classification unresolved and do not count it toward a stratum quota. Freeze the stratum before protocol review. A later transition is a new dated observation, not a backdated reclassification.

## 2. Recruitment, sampling, and eligibility

Recruit at least **12 distinct Strategic Projects**, with at least **four in each stratum**. The registered base cohort target is 12; any expansion requires a prospective protocol-version amendment and is reported separately. This is a feasibility cohort, not a statistically representative sample. Use purposive maximum-variation recruitment within each stratum. Freeze and timestamp the sampling frame and candidate-identification method before invitations. Include projects with sparse/no GitHub evidence and projects needing external evidence. Do not select by repository activity, code volume, issue volume, or apparent success.

A candidate is evaluable only if it is a distinct Strategic Project with a stated objective/decision question, an identifiable accountable maintainer who consents, a lawful and proportionate evidence scope, and a pre-review baseline and counterfactual. If baseline cannot be captured, retain a process-only record but exclude it from incremental-effect evaluation.

Record every screened candidate with disposition: eligible, excluded, declined, non-response, withdrawn, or classification unresolved; include reason and date. Exclude candidates lacking a distinct project boundary, consenting accountable maintainer, meaningful decision context, or authorized evidence access. Do not silently replace candidates: replacements come from the frozen frame under the same within-stratum procedure, and original screening records remain. If four evaluable cases per stratum cannot be obtained, Gate 1 remains incomplete; do not relabel projects to fill quotas.

Freeze frame, eligibility, strata, recruitment, and replacement rules before outcome inspection. Preserve invitations, responses, exclusions, withdrawals, and replacements. Do not select cases based on whether a protocol is expected to change a decision. Report non-response and recruitment limitations; do not claim random sampling or representativeness.

## 3. Baseline and counterfactual

Capture baseline **before** the maintainer sees protocol outputs or recommendations. Record timestamp, project/objective scope, assessor, method, protocol version, and for each predeclared measure: definition, unit, population/scope, observation window, value/status, source references, and limitations. Also record the maintainer's current planned action, timing, scope, priority/resource allocation, and stop/continue posture, plus constraints, alternatives, assumptions, and evidence gaps.

Use the same measure definition, population/scope, and collection method at follow-up where possible. If a measure cannot be observed, record missing, unavailable, or not applicable with a reason; never substitute a convenient proxy after seeing results. Baseline absence does not erase the process record, but excludes the case from incremental-effect evaluation.

Before protocol exposure, ask the maintainer:

> If you did not receive this OpenStrategist assessment, what would you most likely do next, and why?

Record the answer verbatim or as a faithful attributed summary, timestamp, owner reference, rationale, confidence (low/medium/high/not stated), and evidence/assumption references. The maintainer confirms the record before review. Never construct or revise the counterfactual after seeing protocol output or the later decision. Baseline and counterfactual improve interpretability; neither alone establishes causality.

## 4. Material decision change

Compare the pre-review plan with the maintainer's disposition after reviewing PRA/SBD/NBA. A change is material only if at least one of these changes:

1. **Action:** a different action or option is selected.
2. **Timing:** materially accelerated, delayed, or tied to a different trigger.
3. **Scope:** population, capability, project boundary, or intervention scope changes materially.
4. **Priority/resource allocation:** relative priority or committed people, time, or budget changes materially.
5. **Stop/continue:** project, workstream, or experiment changes between continuing, pausing, stopping, or restarting.

A confidence, belief, or wording change without one of these changes is confidence-only, not a material decision change. Preserve it as an observation, not a success. The maintainer explicitly confirms whether the review informed the difference. Unchanged decisions remain first-class outcomes.

## 5. Decision-quality rubric

Score decision quality at decision time, separately from later outcome quality. Rate each dimension independently; **do not sum, average, weight, or collapse ratings into one score**.

Use the frozen scale:
- **Inadequate:** no relevant evidence/rationale; material assumptions and risks are not identified.
- **Partial:** some relevant evidence is cited, but important gaps, alternatives, or risks remain unexamined.
- **Adequate:** relevant evidence and at least one serious alternative are considered; uncertainty and material risks are explicit.
- **Strong:** independent/contradictory evidence, serious alternatives, uncertainty, reversibility, and a measurable review trigger are addressed.

Score exactly these dimensions: objective alignment; evidence grounding; serious alternatives; uncertainty calibration; reversibility and risk. Record dimension-level rating, rationale, assessor, role, timestamp, and evidence references. A rating must not be improved retrospectively because the outcome was positive.

## 6. Outcome quality and observation

Outcome quality is a separate, later record; it must not rescore the original decision. Before decision/intervention, define outcome measures, target population, method, baseline, expected direction/threshold where supplied by the project, and experiment-specific horizon. Use project-owned targets; do not invent universal thresholds. Separate leading indicators from lagging outcomes.

Score five dimensions after the declared horizon: target attainment; measurement quality; implementation fidelity; unintended effects; and durability. Use the same four-level scale (inadequate, partial, adequate, strong), with a rationale for each dimension. Record value, timestamp/window, source, method, coverage, and limitations. A missed review is missing evidence, not success or failure. A favorable outcome does not prove a high-quality decision; an unfavorable outcome does not prove a poor-quality decision.

## 7. Attribution and evidence retention

Assign one attribution label to the relationship between the protocol and each claimed decision change/outcome:

- **High:** maintainer confirms material influence; timing/records support the link; no plausible competing influence explains the change as well or better.
- **Medium:** maintainer confirms influence and sequence is documented, but plausible competing influences remain.
- **Low:** relationship is plausible but mainly retrospective, weakly linked in time, or substantially confounded.
- **Non-attributable:** evidence cannot defensibly link the change/outcome to OpenStrategist, or the maintainer does not confirm the link.

Record competing influences, concurrent changes, selection effects, missingness, and the exact claim covered. Attribution labels are not causal proof. Retain unchanged decisions, confidence-only changes, rejected/refuted hypotheses/options, negative/null/contradictory/inconclusive observations, missing/unavailable/stale/unattributable evidence, and withdrawn/incomplete cases.

## 8. Privacy, consent, and minimization

Obtain informed consent before collecting/processing non-public, human-reported, customer, operational, financial, or other non-repository evidence. State purpose, source categories, access scope, retention, visibility, withdrawal route, and public reporting intent before consent. Collect the minimum needed; prefer references, aggregates, and redacted summaries over raw personal/customer records. Never place credentials, secrets, private communications, customer-identifying data, or unnecessary personal data in public Issues, fixtures, logs, or reports.

Keep consent records and sensitive source material outside the public repository under approved access/retention controls. Public case records use pseudonymous references and non-sensitive evidence locators. Record consent status/scope; stop new collection on withdrawal and apply the agreed retention/deletion policy. Public reporting must not identify participants or expose confidential project evidence.

## 9. Gate 1 reporting

Complete Gate 1 only after at least 12 evaluable Strategic Projects have completed one PRA → SBD → NBA → maintainer disposition → review/evaluation cycle, with at least four per frozen stratum, or after a documented failure/inconclusive decision caused by recruitment/evidence insufficiency. Any cohort expansion beyond the registered 12-project target requires a prospective versioned amendment and separate reporting.

**Pass:** at least one protocol produces a maintainer-confirmed material decision correction/change in at least three distinct projects, with traceable evidence and limitations.

**Fail/contract:** if no protocol produces an attributable correction/material action change, publish failure analysis, contract the framework, and re-examine the core proposition. Do not expand features/connectors to mask the result.

**Inconclusive:** required cases, baselines, counterfactuals, or outcome observations are missing. Name the missing evidence and do not report a pass.

Twelve projects and three changed projects are feasibility criteria only. Report descriptive findings and bounded evidence-supported contribution; do not claim statistical generalizability or causality from this cohort.

## 10. Canonical case record

The frozen protocol JSON and Draft 2020-12 schema are [protocol-v1.json](../../examples/strategic-pilot/protocol-v1.json) and [strategic-pilot-protocol-v1.schema.json](../../schemas/strategic-pilot-protocol-v1.schema.json). Per-project records use [case-template.json](../../examples/strategic-pilot/case-template.json) and [strategic-pilot-case-v1.schema.json](../../schemas/strategic-pilot-case-v1.schema.json). These contracts keep baseline, counterfactual, decision-time quality, later outcome, and attribution separate.
