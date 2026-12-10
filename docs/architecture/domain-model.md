# Domain model

## Purpose and modeling rules

OpenStrategist models the strategic project being assessed, not the repository that happens to contain its code. A Strategic Project may exist before any software repository is connected and may draw evidence from repositories, product analytics, support systems, operations, finance, customer research, and structured human reports.

The model is provider-independent. GitHub identifiers are source identities, not project identities. A source connection represents authorization and access lifecycle; it is not itself evidence. A collector observation is evidence only after normalization with provenance and coverage.

## Conceptual model

```mermaid
flowchart TB
  W[Workspace / Organization] --> P[Portfolio]
  P --> SP[Strategic Project]
  SP --> OBJ[Objectives / Hypotheses / Constraints]
  SP --> LINK[Project–Source Association]
  LINK --> SR[Source Resource]
  SR --> SC[Source Connection]
  SC --> PROVIDER[Provider]
  SP --> ER[Evidence Item]
  SR --> ER
  ER --> AR[Assessment Run]
  AR --> FIND[Finding / Bottleneck Hypothesis]
  FIND --> PROP[Decision Proposal]
  PROP --> DEC[Human Decision Record]
  DEC --> EXEC[Execution Record]
  EXEC --> OUT[Outcome Record]
```

The diagram is conceptual. It does not prescribe tables, APIs, a database, or a deployment topology.

## Glossary and ownership

| Concept | Meaning | Owns / identifies |
|---|---|---|
| Workspace | Top-level access and data-ownership boundary | Members, policy, retention defaults |
| Organization | Optional real-world organization represented within a workspace | Organizational context; not a provider account by assumption |
| Portfolio | A set of strategic projects managed together | Portfolio-level objectives, constraints, prioritization context |
| Strategic Project | Primary unit of strategic intent, assessment, and decision-making | Purpose, objectives, hypotheses, lifecycle stage, project constraints |
| Project Objective | Desired outcome with a measure and target/window where available | Outcome definition and success criteria |
| Hypothesis | Falsifiable belief relevant to project progress or bottlenecks | Claim, rationale, confidence, falsification conditions |
| Constraint | Limitation affecting feasible choices | Scope, severity, owner, validity window |
| Source Resource | A source object or collection that can provide evidence | Provider-specific resource identity and type |
| Source Connection | Authorized relationship to a provider/resource | Connection identity, granted scope, status, credential reference (never credential value) |
| Project–Source Association | Explicit link between a project and a source resource | Relevance, attribution scope, validity and ownership rules |
| Evidence Item | A provenance-bearing observation, derivation, or human report | Evidence identity, class, source, timestamps, coverage, payload reference |
| Assessment Run | Reproducible protocol execution | Bundle identity, protocol/version, configuration, execution time |
| Finding | Evidence-backed observation or interpretation from an assessment | Claim, evidence references, uncertainty, limitations |
| Bottleneck Hypothesis | Candidate constraint explaining a material gap | Causal hypothesis, supporting/contradicting evidence, test |
| Decision Proposal | Suggested action or strategic choice | Options, expected effects, risks, reversibility |
| Decision Record | Accountable human disposition of a proposal | Decision, owner, rationale, date |
| Execution Record | Record of an authorized action actually taken | Actor, scope, authorization, result |
| Outcome Record | Observed result after a decision/action | Outcome evidence, evaluation window, attribution limits |

## Cardinality and identity

- Workspace 1..N Portfolios; a workspace may exist before a portfolio.
- Portfolio 1..N Strategic Projects; a project belongs to one owning portfolio at a time in the initial model. Portfolio transfer is an explicit event, not an implicit reassignment.
- Strategic Project 0..N Project Objectives, Hypotheses, Constraints, Source Resources, Evidence Items, Assessment Runs, Findings, and Decision Proposals.
- Strategic Project 0..N Source Resources: no repository or connector is required to create a project.
- Source Resource N..N Strategic Projects only through explicit Project–Source Associations. Association is not proof that every source object is relevant to every linked project.
- Source Resource 0..N Source Connections over time. Reconnection or permission changes create lifecycle history; credentials are not domain identifiers.
- Assessment Run references exactly one immutable Evidence Bundle identity, one protocol name/version, and a declared configuration.
- Finding references one or more evidence IDs and may also record assumptions or missing evidence.
- Decision Proposal 0..1 current Decision Record; subsequent reconsiderations are separate decision events/history.
- Execution Record and Outcome Record are optional. A proposal is not an execution, and an execution is not proof of a positive outcome.

Stable identifiers:
- Workspace, Portfolio, Strategic Project, Objective, Hypothesis, Constraint, Association, Assessment Run, Finding, Proposal, Decision, Execution, and Outcome receive OpenStrategist-generated opaque IDs.
- Source Resource preserves the provider name and immutable provider resource ID where available. A repository slug/name is a display locator, not its stable identity.
- Source Connection has its own ID and provider installation/account/resource scope. Reinstalling or changing authorization must not silently reuse a stale connection identity.
- Evidence Item uses the canonical evidence identity defined by the Evidence Bundle contract and preserves the original provider object/event identifiers where available.
- External evidence uses a source-specific stable identifier when available; otherwise the collector records the identity method and its uncertainty.

## Automatically discovered source candidates

A public GitHub App installation may create a **provisional Strategic Project candidate** without asserting that the repository is the whole strategic project. Candidate identity is deterministic from the immutable GitHub repository ID (`github-repository-<id>`); repository rename or transfer updates its locator without changing candidate identity. Repeated discovery is idempotent.

A candidate is explicitly marked `provisional`. Its source resource is a GitHub repository keyed by immutable repository ID. The initial association is `unknown` with `unattributed` scope, and lifecycle classification is `uncertain` with no numeric confidence. Repository owner/name, README text, commit frequency, and contributor identity must not silently establish project ownership, merge candidates, or set a lifecycle stage. A human or a future evidence-backed grouping protocol may later confirm, merge, split, or supersede candidates while retaining provenance and history.

The machine-readable candidate contract is [`source-candidate.schema.json`](../../schemas/source-candidate.schema.json), and the deterministic builder is `scripts/source_candidates.py`. This candidate manifest is distinct from the Evidence Bundle contract; the bundle's `project_id` references the provisional candidate until a stronger project attribution exists.

## Project and repository attribution

A repository is a Source Resource of type `repository`; it is not a Strategic Project. Examples:

1. **One project, multiple repositories:** Project Alpha links to an API repository, a web application repository, and an infrastructure repository. Each association records its relevance (for example, core product, delivery surface, or supporting infrastructure). Evidence from each repository retains its own source identity.
2. **Multiple projects, one shared repository:** A platform repository supports Project Alpha and Project Beta. The repository is associated with both projects, but evidence is attributed only when an explicit resource/object-level rule supports it. Otherwise it remains shared or unattributed; it must not be copied into both project assessments as if project-specific.
3. **Project with no repository:** A discovery/validation project may have customer interviews, survey evidence, product experiments, and human-reported context before code exists. It remains a valid Strategic Project.
4. **Mixed evidence:** A project may link a GitHub repository, a product analytics property, an incident service, and human-reported customer context. Each source retains its own provenance, access scope, and evidence class.

Association fields should minimally capture:
- project ID and source-resource ID;
- relationship type and relevance rationale;
- attribution scope (whole resource, selected objects, or explicitly unattributed/shared);
- effective-from/effective-to timestamps where the relationship changes;
- who or what established the association and when;
- visibility/retention constraints inherited from the source and workspace.

Unknown attribution is a first-class state. Do not infer project ownership solely from repository ownership, naming, labels, or contributor identity.

## External evidence

External evidence is first-class and does not require a GitHub connection. Initial source categories include:
- Product usage and adoption analytics.
- Customer feedback, interviews, support requests, and surveys.
- Incidents, reliability, service operations, and security events.
- Costs, funding, revenue, and financial constraints.
- Maintainer/team capacity and sustainability context.
- Market, regulatory, and ecosystem observations.

Capture only the minimum fields needed for a declared assessment purpose. Record source, author/capture method, observation window, access/visibility, confidence or uncertainty, and retention constraints. Human-reported context remains `human_reported`; model-generated interpretations remain `model_inferred`.

## Lifecycle strata

Classify a project before observing assessment outcomes. Record the classification rationale and supporting context; allow `mixed` or `uncertain` when evidence does not justify a single category.

1. **Exploration / Validation:** problem, user, market, or solution assumptions are being tested; repeatable adoption may not exist.
2. **Active Development / Growth:** active product/service development with explicit effort to grow usage, capability, or operational reach.
3. **Maintenance / Transition:** emphasis on reliability, sustainability, reduced change, handover, migration, sunset, or deliberate transition.

Do not infer lifecycle stage solely from commit frequency, repository age, issue count, or assessment score. Do not force a category to satisfy a sampling quota. Store the classification as dated project context so later changes remain explainable.

## Source and evidence state semantics

Keep these dimensions independent; none is a universal project-health grade.

| Dimension | Example states | Meaning |
|---|---|---|
| Coverage | complete for declared scope, partial, unavailable, not collected, not applicable, unknown | What the collector could and did observe |
| Attribution | project-specific, shared, unattributed, disputed, unknown | Whether evidence can be assigned to this project |
| Support | evidence-backed, partially evidenced, external assumption, unknown, contradicted | How strongly evidence supports a claim |
| Freshness | current under declared policy, stale, unknown | Whether evidence is recent enough for its intended use |
| Integrity / provenance | verified under stated mechanism, unverified, invalid | What is known about acquisition and integrity |

Conflicts are retained with their sources and observation times; do not silently select one value. Staleness is evaluated against a declared policy/window, not a universal hard-coded age. Unavailable, not collected, not applicable, and unknown are distinct states. Missing evidence is an evidence gap, never a zero or negative finding.

## Privacy and ownership boundaries

- Workspace is the initial ownership/access boundary for portfolios, projects, connections, bundles, assessments, and exports.
- Source authorization is separate from project membership and must be checked at collection time.
- Evidence visibility must not exceed the visibility of its source unless an explicit lawful policy permits a transformed/redacted derivative.
- Shared source resources do not grant all linked projects or workspace members unrestricted access to every source payload.
- Store credential references and permission metadata only; never store provider tokens or private keys in the domain model.
- Retention, deletion, redaction, and export policies must preserve provenance without retaining disallowed sensitive payloads.
- Model inferences and derived metrics reference input evidence but cannot overwrite it.

## Deliberately deferred

This model does not select a relational schema, ORM, database, API shape, multi-tenant enforcement implementation, queue, event bus, or hosting provider. Those choices require implementation evidence and are tracked separately. The canonical Evidence Bundle contract defines evidence interchange; this document defines the strategic entities and their relationships.
