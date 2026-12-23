# Gate 0 / Gate 1 pilot evaluation contract v1.1

**Status:** frozen protocol specification  
**Version:** 1.1.0  
**Governing Issue:** [#351](https://github.com/mojtaba-arvin/openstrategist/issues/351)

This contract tests the OpenStrategist proposition and the quality of its strategic judgment. It is not authorization to execute recommendations, change target repositories, claim business-outcome realization, or make causal claims. Amendments require a new version, reason, effective date, and prospective application.

## 1. Unit of analysis and project attribution

The assessment unit is a **Strategic Project**, not a repository, organization, team, or issue. A Strategic Project may map to multiple repositories, and a repository may be shared by multiple projects. Every project-to-repository relationship must have explicit evidence references from the existing Project Registry, Evidence Ledger, repository evidence, and any already-available user-side evidence. Never infer a distinct project from a repository name or count a repository as a project. The self-owned OpenStrategist engineering pilot (`project-openstrategist-demo`, mapped to `mojtaba-arvin/openstrategist`) is explicitly excluded from the Gate 1 cohort; it validates the product's own engineering/evidence pipeline and is not an independent sample project.

A project mapping is countable only when its boundary and repository relationships are supported by evidence. Ambiguous or unresolved mappings remain unresolved and do not count toward the 12-project cohort. GitHub state proves GitHub events only; it does not prove business truth, project ownership, market acceptance, or value.

## 2. Lifecycle strata and cohort

Freeze exactly three lifecycle strata before P1/P2/P3 review:

| Stratum | Operational definition | Required evidence |
|---|---|---|
| **Exploration / Validation** | Testing whether the problem, intended user, and solution are sufficiently real to justify sustained investment. | Existing user-side validation/objective evidence plus repository and Ledger evidence; repository activity alone is insufficient. |
| **Active Development / Growth** | A supported problem/solution direction is being built, delivered, adopted, or expanded. | Existing user-side objective/delivery evidence plus repository and Ledger evidence; volume alone is insufficient. |
| **Maintenance / Transition** | The primary obligation is sustaining, securing, supporting, migrating, reducing, handing over, or sunsetting an existing project. | Existing user-side maintenance/transition context plus repository and Ledger evidence; low activity alone is not maintenance. |

Gate 1 requires at least **12 distinct Strategic Projects**, with a registered base cohort of four projects per stratum. This is a feasibility cohort, not a statistically representative sample. Freeze the project frame, classification, inclusion/exclusion, and replacement rules before outcome inspection. If 12 evidence-backed projects across all three strata cannot be assembled from existing evidence, report a shortfall; do not relabel repositories as projects or request new manual owner data.

## 3. Owner interaction, sources, and security boundary

The only required target-repository owner action is installing the **read-only GitHub App**. No manual data entry, consent form, invitation response, Issue/URL submission, secret, workflow configuration, or CLI action is required. Do not request new user-side evidence; use only evidence already available.

Allowed sources are structured repository evidence, the Evidence Ledger, and existing user-side evidence. Preserve provenance and freshness. Accepted freshness windows are: human/Issue/PR/Commit evidence 30 days; Workflow evidence 14 days; Release evidence 90 days. Exclude private repositories and repositories with no activity in the preceding 14 days.

Do not persist raw source text, comments, source files, workflow logs, secrets, or personal data in the pilot case. Store evidence references, structured values, aggregates, and minimized artifacts. No external hosted API or central hosted data store is required.

**Gateway** owns App identity, scoped credentials, GitHub operations, verification, audit, and the private key. **OpenStrategist** owns project attribution, PRA/SBD/NBA, evidence processing, proposals, evaluation, and learning. The private key must never be copied into OpenStrategist. The pilot is read-only: OpenStrategist must not write to target repositories or execute proposed actions.

## 4. Per-project protocol cycle

Every counted project follows this sequence, with a separate timestamp, artifact reference, method/model version, and evidence references for every stage:

**Baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → Counterfactual → Review → Scoring**

- **Baseline:** capture pre-P1 project/objective context, measures, units, windows, method IDs, Evidence Bundle v1.0 references, Ledger references, existing user-side evidence references, freshness, coverage, contradictions, and missingness. Use the same method for follow-up where possible.
- **P1 — Problem Reality Assessment:** separate source-backed facts from assumptions and model inferences; assess evidence coverage, freshness, contradictions, objective/constraint references, and unknowns.
- **P2 — Strategic Bottleneck Detection:** name a bottleneck only when a problem signal, plausible alternative explanation, and falsification test are all explicit and evidence-linked. Otherwise return `no_defensible_hypothesis`.
- **P3 — Next Best Action:** propose a bounded, reversible, evidence-linked next step. If objective-linked evidence is insufficient, use `gather-objective-linked-evidence`. Do not write to or execute against the target repository.
- **Counterfactual:** record before review using a pre-registered internal scenario, matched-project reference, or historical reference based only on baseline and already-available evidence. Record scenario, expected action without OpenStrategist, assumptions, horizon, uncertainty, and evidence references. Do not ask the target owner to complete a counterfactual form; do not reconstruct it after seeing the review.
- **Review:** an internal OpenStrategist reviewer assesses the P1/P2/P3 artifacts and records dimension-level decision-quality scores and evidence. This internal review does not require target-owner data entry.
- **Scoring:** score decision quality separately from later outcome quality. Preserve `not_assessable` where the evidence does not support a rating.

## 5. Material decision change and maintainer approval

A material change is limited to one or more of: **action, timing, scope, priority/resource allocation, or stop/continue**. Confidence or wording change alone is not material. Unchanged decisions and confidence-only changes remain first-class observations.

The Gate 1 pass criterion requires a maintainer-approved change in at least **three distinct Strategic Projects**. Observe approval through normal GitHub events linked to the P3 recommendation (for example, PR review approval/merge, issue state change, or release publication). Record the event reference, repository/object reference, timestamp, GitHub maintainer-role evidence, action-change category, and proposal link. Do not ask for a manual confirmation form. A GitHub maintainer role is not proof of business ownership. OpenStrategist does not perform the change.

## 6. Decision quality, outcome quality, and attribution

Score decision quality at review time, separately from later outcome quality. Rate each dimension independently; never average or collapse dimensions into a universal score.

Decision-quality dimensions: objective alignment; evidence grounding; serious alternatives; uncertainty calibration; reversibility and risk. Use the frozen anchors: inadequate, partial, adequate, strong, and not assessable. If existing user-side objective evidence is absent, objective alignment is not assessable; GitHub activity must not substitute for it.

Outcome-quality dimensions: target attainment; measurement quality; implementation fidelity; unintended effects; durability. Score only after the declared horizon and only from available evidence. A missing or unmeasurable outcome is not zero. This pilot does not claim business-outcome realization.

Attribution labels are **High / Medium / Low / Non-attributable**. High requires temporal precedence, a recorded counterfactual, assessed confounders, independent corroboration, and a linked maintainer change. Before/after movement alone is not causal proof. No causal claim is allowed from this pilot.

## 7. Gate 1 pass, fail, and inconclusive outcomes

**Pass** only when:
1. At least 12 distinct evidence-backed Strategic Projects are included across all three frozen lifecycle strata (four per stratum in the registered cohort).
2. Every counted project completes Baseline → P1 → P2 → P3 → Counterfactual → Review → Scoring.
3. At least three distinct projects have a traceable maintainer-approved action/judgment change linked to a P3 recommendation.
4. Decision-quality and outcome-quality records remain separate, with explicit limitations and source references.
5. The owner interaction and read-only boundaries are respected.

**Fail:** if no protocol produces an attributable judgment correction or material action change, publish failure analysis and re-examine the proposition. Do not expand features/connectors to mask the result.

**Inconclusive:** if project mapping, baseline, counterfactual, user-side objective evidence, or follow-up evidence is insufficient. Preserve the case and explain the gap; do not claim a pass.

The pilot validates the proposition and quality of judgment, not decision execution, business-outcome realization, or causal impact. Preserve positive, negative, null, contradictory, inconclusive, missing, stale, not-assessable, unchanged, confidence-only, and non-attributable results.

## 8. Canonical schemas and fixtures

The machine-readable protocol is [protocol-v1.json](../../examples/strategic-pilot/protocol-v1.json) with [strategic-pilot-protocol-v1.schema.json](../../schemas/strategic-pilot-protocol-v1.schema.json). Per-project records use [case-template.json](../../examples/strategic-pilot/case-template.json) and [strategic-pilot-case-v1.schema.json](../../schemas/strategic-pilot-case-v1.schema.json). Cross-field and cohort rules are enforced by `scripts/pilot_protocol.py` and `tests/test_pilot_protocol.py`.
