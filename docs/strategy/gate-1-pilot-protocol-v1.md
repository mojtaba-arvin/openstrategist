# Gate 1 pilot protocol v1.0

**Status:** frozen protocol contract for the first cross-project feasibility pilot.  
**Issue:** #351. **Frozen protocol:** [protocol-v1.json](../../examples/strategic-pilot/protocol-v1.json), validated by [strategic-pilot-protocol-v1.schema.json](../../schemas/strategic-pilot-protocol-v1.schema.json). **Per-case record:** [strategic-pilot-case-v1.schema.json](../../schemas/strategic-pilot-case-v1.schema.json) with [case-template.json](../../examples/strategic-pilot/case-template.json).

## Purpose and inference boundary

This protocol freezes recruitment, lifecycle classification, pre-intervention records, decision evaluation, and outcome attribution before Gate 1 recruitment or outcome inspection. It is a small feasibility/usefulness study, not a population estimate, randomized trial, or causal proof. The unit is a Strategic Project, never a repository.

The proposition is not presumed true. Preserve negative, null, unchanged, contradictory, refuted, inconclusive, missing, and non-attributable cases. Activity, code volume, successful ingestion, issue closure, and CI are not strategic value.

## Cohort and sampling

- Recruit **12 Strategic Projects: four in each of the three lifecycle strata**. This balanced quota is a feasibility design choice, not a claim about population prevalence or statistical power.
- Use stratified purposive recruitment from an explicitly recorded recruitment frame. The accountable maintainer must consent to participation and identify the Strategic Project; a GitHub repository alone is not an eligible unit.
- Classify each project before protocol review and before inspecting post-intervention outcomes. Record owner-declared stage, supporting evidence, rationale, classifier, and timestamp.
- Within each stratum, invite eligible projects using the same documented procedure. Record every screened, invited, declined, excluded, and enrolled project. Do not replace a refusal or exclusion based on its observed outcome; record the reason and recruit the next eligible project from the same stratum.
- Inclusion: an identifiable Strategic Project; an accountable maintainer; permission to use the proposed evidence; enough context for a complete PRA → SBD → NBA cycle; and an agreed follow-up review window.
- Exclude from the enrolled cohort: no accountable maintainer, no valid project identity, no evidence-use permission, unresolved privacy/safety concern, or inability to complete a protocol cycle. Retain the screening record without unnecessary personal or confidential data.
- If a stratum cannot recruit four eligible projects, the cohort is incomplete. Do not silently rebalance, lower the total, or claim Gate 1 completion.

### Lifecycle rubric (classify before outcome review)

| Stratum | Operational rule | Required classification evidence |
|---|---|---|
| Exploration / Validation | Problem, target user, or solution is still being validated; learning experiments dominate and repeatable use/value is not established. | Owner-declared stage, problem-validation status, target cohort, validation experiments, available user evidence. |
| Active Development / Growth | Problem/solution has meaningful validation and work is expanding usable capability, adoption, or reach. | Owner-declared stage, validated use case, product/release maturity, cohort and available usage/growth evidence. |
| Maintenance / Transition | Work is primarily reliability, security, compatibility, support, or controlled wind-down/migration rather than material product expansion. | Owner-declared stage, support obligations, maintenance commitments, transition plan, available incident/use evidence. |

If evidence is insufficient or conflicting, mark the project unclassified and do not enroll it until resolved. Repository activity alone never determines a stratum.

## Pre-registration and baseline

Before the first protocol review, register the protocol version, cohort frame, inclusion/exclusion rules, lifecycle rubric, material-change rubric, decision-quality rubric, outcome indicators, evaluation horizon, and attribution rules. Record the registration timestamp and immutable protocol version with every case.

Capture baseline using the same indicator definition, cohort, source, unit, and measurement method intended for follow-up. For every indicator record its value or explicit missingness, sample size, observation window, evidence references, coverage, and method identifier. A retrospective baseline is not eligible for incremental-effect evaluation. If baseline evidence is absent or invalid, retain the case for process evaluation but classify incremental contribution as inconclusive or not attributable.

Before seeing the assessment, the maintainer records the counterfactual expectation: what action would most likely have been taken without OpenStrategist, why, and with what evidence. A retrospective reconstruction is not a valid counterfactual.

## Protocol cycle and decision records

Execute PRA → SBD → NBA on frozen, referenced inputs. Preserve protocol versions and output references. Record deviations and reasons; never silently change the protocol after seeing a case outcome.

Before review, capture the maintainer's intended action, timing, scope, priority/resource allocation, or stop/continue decision and confidence. After review, capture the selected action and confidence again, including an unchanged decision. A **material decision change** is a maintainer-confirmed change to action, timing, scope, priority/resource allocation, or stop/continue. Confidence change alone does not count.

Score decision quality at decision time, separately from later outcome quality. Assess evidence grounding, serious alternatives, uncertainty calibration, objective alignment, and reversibility/risks. Retain the rubric version, dimension-level judgments, rationale, scorer, and timestamp; do not collapse dimensions into a universal score. Record rejected alternatives, dissent, overrides, and reasons.

## Outcome and attribution

Declare each outcome indicator, unit, baseline, target/threshold source, cohort, sample-size requirement, confounders, and evaluation horizon before intervention. Record follow-up evidence using the same measurement method. Score outcome quality only after the declared window; it is not the same as decision quality.

Use attribution labels **High / Medium / Low / Non-attributable** and explain evidence and limitations. Before/after movement alone does not establish causality. If baseline, counterfactual, follow-up, sample, or confounder evidence is missing, classify the result as inconclusive or not attributable. Never convert missingness to zero, failure, or success.

## Gate 1 decision rule

Gate 1 requires 12 enrolled Strategic Projects, four per stratum, and one complete protocol cycle per project. Pass only if at least one protocol produces a maintainer-confirmed judgment correction or material action change in at least three projects, with traceable evidence and explicit limitations. Otherwise publish the failure analysis, contract the framework, and re-examine the proposition; do not expand connectors/features to mask a failed result.

Twelve projects and three changed projects are feasibility criteria, not statistical proof or causal attribution. Publish cohort composition, recruitment and exclusion flow, evidence coverage/missingness, unchanged and negative cases, decision-quality and outcome-quality findings separately, and attribution limits.

## Case record and verification

The frozen protocol artifact and one case record per screened project are schema-validated. The case validator also enforces temporal ordering: lifecycle classification, counterfactual, and baseline precede protocol review; decision review precedes outcome observation. Fixtures are structural examples, not participant data. See `scripts/pilot_protocol.py` and `tests/test_pilot_protocol.py`.

No real project may be enrolled until the protocol and schemas are merged and the maintainer has approved the applicable evidence-use/consent process. This document does not authorize private-data collection, an intervention, execution, or external publication.
