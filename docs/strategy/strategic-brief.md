# Strategic brief

## Purpose
OpenStrategist is an evidence infrastructure, strategic reasoning, and learning/evaluation framework for software projects. It is not merely a repository dashboard, activity counter, code-generation agent, or universal health score.

It combines:
1. **Evidence infrastructure**: collect, normalize, preserve, qualify, and expose evidence with provenance, coverage, and uncertainty.
2. **Strategic reasoning**: assess project reality, generate and test bottleneck hypotheses, compare options, and formulate bounded recommendations.
3. **Learning and evaluation**: record decisions and outcomes, retain rejected hypotheses, and evaluate whether the framework improved decision quality.

These capabilities remain separable. A model must not be the sole collector, verifier, analyst, and judge of its own output.

## Core principles
- Activity is not progress. Commits, issue closure, generated code, and deployment frequency are signals, not proof of value.
- Decision quality and outcome quality differ.
- Consequential claims point to evidence, an explicit assumption, or a labeled inference.
- Provenance does not establish semantic truth; authentic provider data can be incomplete or misleading.
- Missing evidence is an evidence gap, not evidence of failure or success.
- Preserve contradictory evidence, rejected alternatives, and failed experiments.
- Prefer falsifiable hypotheses over opaque scores.
- Recommendation, commitment, authorization, execution, and outcome are separate states.
- Protect human authority over consequential, low-reversibility strategic choices.

## Strategic Project, not repository
A Strategic Project is the unit of assessment. It may have zero, one, or many repositories and may rely on product analytics, customer feedback, operations, finance, maintainer context, and other external evidence. A repository is a connected Source Resource, not a synonym for a product or project. OpenStrategist must remain useful before a GitHub connection exists.

GitHub activity cannot by itself establish adoption, customer value, production reliability, funding, or maintainer wellbeing.

## Five assessment dimensions

A Project Reality Assessment examines five dimensions independently. Each dimension records the current evidence-backed position, the gap to the project's declared target, and the main blocker; none is collapsed into a single percentage or universal health score.

1. **Value Progress** — whether the project is solving an important problem and whether there is evidence of meaningful value. Repository activity cannot establish problem importance, adoption, retention, customer value, willingness to pay, or outcomes.
2. **Product Progress** — whether the user-needed capabilities are usable and solve the intended workflow. Code, issues, tests, and release notes can show implementation intent or completion; they do not prove actual usability or user satisfaction.
3. **Engineering Progress** — architecture, code, tests, security, maintainability, and technical quality. Repository evidence can show implementation, automated checks, reviews, dependency/security reports, and documented design; it does not by itself prove runtime safety, production performance, or absence of vulnerabilities.
4. **Operational Progress** — ability to install, run, maintain, monitor, and recover the product in its real environment. Deployment manifests, runbooks, workflows, monitoring configuration, and recovery procedures are observable artifacts; actual reliability, restore success, incident response, and operational cost require runtime/incident/restore evidence.
5. **Sustainability Progress** — capacity for continued development, contribution, maintenance, and future resources. Contribution activity is observable, but it does not establish maintainer wellbeing, available capacity, burnout, motivation, funding, or long-term commitments.

GitHub is one evidence source, not a substitute for external evidence. Depending on the dimension, external evidence may include customer interviews and research, adoption/usage/retention analytics, usability studies, production telemetry and incidents, restore exercises, operating costs, maintainer/team capacity reports, and funding/resource commitments. Label the source and uncertainty of each claim. Never infer that a project is valuable, usable, reliable, or sustainable from repository activity alone.

## Evidence classes
| Class | Meaning | Example |
|---|---|---|
| Source-observed | Provider/source observation | Pull request merged |
| Deterministic-derived | Reproducible calculation | Median PR lead time for a declared cohort |
| Human-reported | Context supplied by an identified human | Current product objective |
| External-observed | Non-repository observation | Usage or incident record |
| Model-inferred | Generated hypothesis | Possible strategic bottleneck |

Model-inferred content is never relabeled source-observed. Derived metrics retain input references, cohort, method, and version.

## Initial product boundary
The first usable path is local-first and read-only: bounded collection, canonical Evidence Bundles, structured human context, reproducible protocol runs, traceable findings and Decision Proposals, and explicit export/replay. No private data is uploaded implicitly. GitHub is the first connector, not the domain boundary.

## Decision authority
Collection, normalization, deterministic checks, metric calculation, and candidate hypothesis/recommendation generation may be automated. A proposal does not commit strategy or authorize execution. Consequential decisions remain with the accountable human. Any future execution requires explicit, scoped, revocable authorization and audit.

## Validation posture
Evaluate OpenStrategist as carefully as projects it assesses. A pilot may show feasibility and evidence-supported contribution; a small sample does not establish universal effectiveness or causality. Baselines and counterfactuals alone do not prove causation.

Framework gates are evidence-based, not calendar deadlines. Individual experiments may declare evaluation horizons in advance; a missed review is recorded as missing evaluation evidence.

Gate 1 lifecycle strata must be defined before sampling: Exploration / Validation; Active Development / Growth; Maintenance / Transition. Classification criteria and sampling method must be fixed before outcomes are observed.

## Initial non-goals
- Universal numeric health score.
- Treating GitHub events as complete project truth.
- Mandatory Actions installation in every repository.
- Hosted multi-tenant ingestion before protocol value is demonstrated.
- Microservices/Kafka without measured need.
- Automatic strategic commitment or repository writes.

## Open questions
Protocol thresholds require pilot validation. External connectors beyond structured human intake are deferred. Hosted retention, residency, and commercial operations require a later threat/product model. Research claims remain provisional until exact source locators and population details are recorded.
