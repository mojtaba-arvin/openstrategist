# Strategic brief

## Purpose
OpenStrategist is an open-source framework of strategic-judgment protocols and reusable AI skills for evaluating strategic project health and decision quality in software projects. It combines evidence infrastructure, strategic reasoning, and learning/evaluation. It is not merely a repository dashboard, activity counter, code-generation agent, or universal health score.

It combines:
1. **Evidence infrastructure**: collect, normalize, preserve, qualify, and expose evidence with provenance, coverage, and uncertainty.
2. **Strategic reasoning**: assess project reality, generate and test bottleneck hypotheses, compare options, and formulate bounded recommendations.
3. **Learning and evaluation**: record decisions and outcomes, retain rejected hypotheses, and evaluate whether the framework improved decision quality.

These capabilities remain separable. A model must not be the sole collector, verifier, analyst, and judge of its own output.

## Falsifiable core proposition

> In AI-assisted development environments, the gap between activity metrics (such as code volume, commit frequency, issue closure, and deployment frequency) and strategic project health is measurable; targeted judgment interventions can narrow that gap in attributable, verifiable ways.

This proposition is the reason for the project. It is not an established result. OpenStrategist must measure it on real Strategic Projects and publish a bounded public judgment about whether the evidence supports, partially supports, contradicts, or cannot yet resolve it. If the proposition is not supported at Gate 1, the default is to contract the framework, publish the failure analysis, and re-examine the proposition—not expand the connector or feature surface.

The first substantive project output is therefore a public, reproducible judgment on this proposition, not a skill catalog, activity report, or declaration of success. Research statistics and external claims remain provisional until their exact source locator, population, method, and date are recorded in the research evidence register.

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

## Automation maturity and human intervention

Automation should remove unnecessary human work from evidence collection and factual verification without allowing automated judgment to become self-validating.

- **Evidence collection and factual verification:** automate collection, normalization, provenance checks, deterministic calculations, and repository/source fact checks. Verify factual claims with reproducible mechanisms (for example, Git object inspection, exact file/line checks, grep, static analysis, or deterministic calculations), not by asking another model to certify a model's claim.
- **Analytical judgment:** automate candidate generation and comparison only under explicit evidence eligibility, provenance, coverage, contradiction, and uncertainty constraints. Model-generated interpretations remain hypotheses, not source evidence. Flag business-context claims that cannot be verified from available sources as external assumptions with a concrete verification action.
- **Strategic commitment:** preserve accountable human authority for consequential and low-reversibility choices. Distinguish **HITL** (human input is a constitutive prerequisite to a specific output/decision) from **HOTL** (the system follows a bounded policy while a human remains external to the main causal chain and can block or modify behavior). Use HOTL exception and red-line intervention only where the action class, evidence, and reversibility permit it; retain explicit human authorization for actions that policy marks as requiring it. Do not turn routine per-item approval into ceremonial rubber-stamping. Record intervention/override reasons and their evidence basis.

Track maturity explicitly:
1. **Level 1 — Manual protocols:** a person executes the documented protocol and records the complete result.
2. **Level 2 — Automation-assisted:** evidence is collected automatically; models generate bounded hypotheses/proposals; deterministic checks constrain factual claims; humans intervene on exceptions and red lines.
3. **Level 3 — Autonomous within policy:** only a future empirical target. It requires demonstrated resistance to confirmation bias, business-irrelevant findings, and automation bias, plus anomaly detection and tested red-line controls. It must not be assumed feasible from a successful demo.

## Manual-first protocol requirement

PRA, SBD, and NBA must each have a useful Markdown procedure and output template that a maintainer can execute manually in under 30 minutes on a bounded case. Automation must follow a usable protocol, not be used to conceal an unusable one. Each protocol must be falsifiable and record its own failure/rejection conditions. See the protocol contracts and Gate 0 acceptance issues.

## Decision authority
Collection, normalization, deterministic checks, metric calculation, and candidate hypothesis/recommendation generation may be automated. A proposal does not commit strategy or authorize execution. Consequential decisions remain with the accountable human. Any future execution requires explicit, scoped, revocable authorization and audit.

## Validation posture
Evaluate OpenStrategist as carefully as projects it assesses. A pilot may show feasibility and evidence-supported contribution; a small sample does not establish universal effectiveness or causality. Baselines and counterfactuals alone do not prove causation.

Framework gates are evidence-based, not calendar deadlines. Individual experiments may declare evaluation horizons in advance; a missed review is recorded as missing evaluation evidence.

Gate 1 lifecycle strata must be defined before sampling: Exploration / Validation; Active Development / Growth; Maintenance / Transition. Classification criteria and sampling method must be fixed before outcomes are observed using already-available, provenance-bearing evidence; do not request new owner declarations or manual data entry.

## Initial non-goals
- Universal numeric health score.
- Treating GitHub events as complete project truth.
- Mandatory repository-side GitHub Actions installation. Gate 1 may use a selected-repository, read-only GitHub App; owners do not configure workflows or enter data.
- Hosted multi-tenant ingestion before protocol value is demonstrated.
- Microservices/Kafka without measured need.
- Automatic strategic commitment or repository writes.

## Open questions
Protocol thresholds require pilot validation. External connectors beyond structured human intake are deferred. Hosted retention, residency, and commercial operations require a later threat/product model. Research claims remain provisional until exact source locators and population details are recorded.


## Gate 1 acceptance and failure rule

Gate 1 requires at least **12 distinct Strategic Projects** across the three lifecycle strata, with **four projects per stratum** and one complete **baseline → P1 (PRA) → P2 (SBD) → P3 (NBA) → counterfactual → internal review → scoring** cycle per project. The self-owned OpenStrategist engineering pilot and unattributed repository sources are excluded; a repository is not a project. The only required target-owner action is installing the read-only Collector App and selecting public repositories in GitHub's installation flow. No manual owner data entry, forms, Issue/URL submissions, secrets, source-side workflows, or CLI are required.

Before sampling and protocol review, freeze lifecycle classification, recruitment/inclusion rules, baseline method and missingness, a pre-registered internal counterfactual scenario based on already-available evidence, material decision-change definition, decision-quality rubric, and experiment-specific observation horizon.

**Pass:** at least one protocol produces a traceable maintainer-approved material judgment correction or action change linked to P3 in at least **three distinct projects**, observed through normal GitHub events. Internal reviewer dispositions and confidence-only changes do not count. This is feasibility and evidence-supported contribution, not statistical or causal proof.

**Fail:** if a complete eligible cohort completes the protocol but fewer than three distinct projects show a maintainer-approved change linked to P3, contract the framework, publish the failure analysis, and re-examine the core proposition. If the cohort or required evidence is incomplete, report inconclusive rather than converting missingness into failure or success. Preserve unchanged decisions, refuted hypotheses, negative/null results, contradictions, inconclusive cases, and non-attributable outcomes.

Decision quality is evaluated at decision time and separately from subsequent outcome quality. Record the baseline before P1 and the internal counterfactual after P3 but before review; retrospective baselines and post-review counterfactuals are ineligible.