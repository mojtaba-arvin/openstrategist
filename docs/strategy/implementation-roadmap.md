# Implementation roadmap: from strategic proposition to evidence

This roadmap implements the archived Strategic Brief. It is organized by evidence gates, not dates. The Strategic Brief is the source of product intent; this document maps the current GitHub work to that intent.

## Governing proposition

In AI-assisted development environments, the gap between activity metrics and strategic project health is measurable; targeted judgment interventions can narrow that gap in attributable, verifiable ways.

This is unproven. The first substantive public result must be a reproducible judgment on the proposition, including a failure analysis if the evidence does not support it.

## Gate-based sequence

### Gate 0 — Protocol and evidence readiness

The preregistered sampling, baseline/counterfactual, decision-quality, outcome-quality, and attribution contract is defined in [Pilot Evaluation Contract v1.1](pilot-evaluation-contract-v1.md), with machine-readable protocol and per-case schemas.

Purpose: ensure the framework can be used and falsified before automating or scaling it.

Work:
- [#351 — Freeze lifecycle strata, sampling, and decision-evaluation contract](https://github.com/mojtaba-arvin/openstrategist/issues/351): corrected and frozen in [Pilot Evaluation Contract v1.1](pilot-evaluation-contract-v1.md), with a machine-readable protocol, per-case schema, chronology validator, and regression fixtures.
- [#352 — Make PRA/SBD/NBA internally executable and deterministically constrained (no manual target-owner input)](https://github.com/mojtaba-arvin/openstrategist/issues/352): internal operator implementation prepared in the [manual-run guide](../protocols/manual-run.md), deterministic runner, frozen synthetic case fixture, and adversarial tests. Target owners do not run the CLI or enter data.
- [#70 — Decision/outcome feedback loop](https://github.com/mojtaba-arvin/openstrategist/issues/70) supports durable evaluation records; it does not by itself prove a decision was useful.
- [#227 — Gateway-dispatched exact-SHA execution records](https://github.com/mojtaba-arvin/openstrategist/issues/227) is an execution-audit capability, not a substitute for protocol validation.

Exit evidence: frozen protocol, evidence-backed project mapping, sampling, baseline/counterfactual, decision-quality and outcome-quality contracts; internal manual/model-assisted execution under 30 minutes; deterministic fact checks; reproducible outputs; no manual target-owner data entry; read-only App access; and no target-repository writes.

### Gate 1 — Cross-project strategic-judgment validation

Purpose: test the core proposition on actual Strategic Projects, not repository counts.

Work:
- [#353 — Run the 12-project strategic-judgment validation](https://github.com/mojtaba-arvin/openstrategist/issues/353)
- [#354 — Publish the public verdict on the core proposition](https://github.com/mojtaba-arvin/openstrategist/issues/354)

Pass: at least 12 distinct evidence-backed Strategic Projects across the three predeclared lifecycle strata, one complete baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → review → scoring cycle per project, and traceable maintainer-approved action/judgment changes in at least three distinct projects, observed through normal GitHub events without manual confirmation forms.

Fail: contract, publish failure analysis, and re-examine the proposition. Do not expand features/connectors to mask a failed validation.

### Gate 2 — Continuous ingestion justification

Only proceed when Gate 1 and actual operating evidence show that local-first collection cannot meet a material freshness or scale need.

Existing work to retain but not treat as Gate 1 blockers:
- [#29 — Public read-only Collector App intake](https://github.com/mojtaba-arvin/openstrategist/issues/29)
- [#309 — Sanitized collector API telemetry](https://github.com/mojtaba-arvin/openstrategist/issues/309)
- [#312 — Durable source-bundle persistence acceptance](https://github.com/mojtaba-arvin/openstrategist/issues/312)

These issues address continuous-ingestion and operational concerns. Their technical completion does not prove that continuous ingestion improves strategic judgment.

### Cross-cutting governance / separate blockers

- [#349 — Gateway capability status document](https://github.com/mojtaba-arvin/openstrategist/issues/349) is owner-only because its target path is denied by the current autonomy policy. It is not a Gate 1 product-validation blocker.
- [#71](https://github.com/mojtaba-arvin/openstrategist/issues/71) coordinates this roadmap.
- [#160](https://github.com/mojtaba-arvin/openstrategist/issues/160) is machine-maintained state and is not project work.

## Milestone grouping

GitHub milestones should mirror the evidence gates, with no due dates:
1. `Gate 0 — Protocol & Evaluation Readiness`
2. `Gate 1 — Strategic-Judgment Pilot`
3. `Gate 2 — Continuous Ingestion Justification`
4. `Gate 3 — Deployment Expansion`

Do not create a Gate 3 implementation backlog before Gate 1 and Gate 2 evidence justifies expansion.

## Operating rules

- A repository is a source resource, not necessarily a Strategic Project.
- Activity, successful ingestion, issue closure, code volume, and green CI are not evidence of strategic value.
- Keep source observations, deterministic derivations, human-reported context, external observations, and model inferences distinct.
- Recommendation, maintainer-approved change, authorization, execution, post-action observation, decision quality, and outcome quality are separate records.
- The only required target-owner action is installing the read-only GitHub App; no manual data entry, consent form, Issue/URL submission, secret, workflow configuration, or CLI step is required.
- The pilot is read-only: OpenStrategist does not write to target repositories or execute proposed actions.
- Do not claim causality from before/after movement alone.
- Preserve failure, contradiction, rejection, missingness, and non-attribution as first-class results.
