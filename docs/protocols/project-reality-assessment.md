# Protocol 1: Project Reality Assessment

## 1. Purpose and decision question

Project Reality Assessment (PRA) produces a traceable, uncertainty-aware description of what is currently known about a Strategic Project. It answers:

- Are we doing work that addresses the project's intended problem?
- Is recorded progress real, relevant, and connected to the declared objectives?
- What is the current evidence-backed position and the gap to the target?
- Which constraints or unknowns could materially change the next decision?
- Which conclusions are evidence-backed, and which remain assumptions or hypotheses?

PRA is not a universal project-health score, a repository activity dashboard, a maturity certification, or an automated verdict. It does not decide strategy or execute changes.

## 2. Five assessment dimensions

Assess each dimension independently. For every dimension record the current evidence-backed position, the gap to the project's declared target, and the main blocker. Do not collapse the five dimensions into one percentage or rank projects by an opaque aggregate.

| Dimension | Core question | GitHub-observable evidence may include | External evidence needed for stronger claims |
|---|---|---|---|
| **Value Progress** | Is the project solving an important problem, and is meaningful value demonstrated? | Project objectives, issue themes, release history, documented experiments and user-research plans | Problem interviews, customer evidence, adoption, active usage, retention, willingness to pay, revenue or other outcome evidence |
| **Product Progress** | Are the user-needed capabilities usable for the intended workflow? | Feature implementation, issues, tests, release notes, docs, screenshots/demos where appropriate | Usability tests, user feedback, task completion, accessibility evaluation, observed workflow success, support patterns |
| **Engineering Progress** | Is the technical foundation appropriately designed, secure, maintainable, and tested? | Architecture decisions, code, tests, CI, dependency/security reports, reviews, benchmarks and technical documentation | Production performance, runtime security assessment, real workload behavior, independent penetration testing where warranted |
| **Operational Progress** | Can the product be installed, run, maintained, monitored, and recovered in its real environment? | Install/deployment manifests, runbooks, workflows, monitoring configuration, incident procedures, recovery instructions | Successful installs in target environments, production telemetry, incident records, restore drills, on-call/maintenance burden and operating cost |
| **Sustainability Progress** | Can development and maintenance continue with adequate people, contributions, and resources? | Maintainer/contributor activity, issue response, release cadence, contribution docs, bus-factor indicators | Maintainer/team capacity, wellbeing, burnout/motivation context, funding, staffing, partner commitments, succession and resource plans |

GitHub is an evidence source, not a substitute for external evidence. A repository can demonstrate that code, tests, documentation, deployment configuration, or monitoring artifacts exist; it cannot by itself prove that users need or can use the product, that production is reliable, that recovery succeeds, or that maintainers have capacity and funding. Do not infer maintainer wellbeing from activity patterns.

## 3. Inputs and frozen assessment context

### Required inputs

- Strategic Project ID and project boundary.
- Declared purpose, objectives, target outcomes, constraints, and decision context.
- Dated lifecycle stratum and classification rationale.
- One or more immutable Evidence Bundle IDs, schema versions, collection windows, and collector/normalizer versions.
- Project–Source Associations, attribution scopes, shared/unattributed source rules, and source visibility constraints.
- Assessment time and assessment window.
- PRA protocol version and declared configuration.

### Optional inputs

- Human-reported context with author/capture method and visibility/retention rules.
- External-observed evidence from analytics, customer research, incidents, finance, or operations.
- Prior assessment runs and decisions, where comparable.
- Declared targets, baselines, evaluation horizons, and assumptions.
- Explicit evidence requests or known source gaps.

If a required input is missing, record the gap and restrict the claim. Do not silently fill missing objectives, project attribution, or target values.

### Reproducibility

An assessment run pins:
- project ID and scope snapshot;
- bundle IDs and their schema/normalizer versions;
- protocol name/version and configuration;
- assessment window and run timestamp;
- model/provider/prompt versions if model assistance is used;
- input evidence IDs for every finding.

Re-running the same protocol version/configuration over the same immutable bundles should reproduce deterministic outputs. Any nondeterministic model-assisted text is labeled and versioned separately; it must not change source evidence or deterministic calculations.

## 4. Evidence eligibility and support semantics

### 4.1 Evidence classes

Keep the canonical classes distinct:

- **Source-observed:** provider/source observation, such as a GitHub API snapshot or verified webhook receipt.
- **External-observed:** observation from a non-repository source, such as product analytics or an incident system.
- **Deterministic-derived:** reproducible calculation with method/version and input evidence references.
- **Human-reported:** structured context supplied by an identified human, with capture method and appropriate privacy controls.
- **Model-inferred:** generated interpretation or hypothesis with model/prompt/input references and uncertainty.

Model-inferred material is never source evidence. A model may organize, compare, or hypothesize from eligible inputs; it cannot certify its own inference or promote it to Evidence-backed without supporting non-inferred evidence.

### 4.2 Eligibility checks

Before using an evidence item for a claim, check:

1. **Identity and attribution:** Does the source/resource/object belong to this project for the assessment window? Is it shared, disputed, or unattributed?
2. **Relevance:** Does the evidence directly address the claim or only provide a proxy?
3. **Provenance and integrity:** What capture method, source, digest/signature status, collector, and normalizer are recorded? Integrity does not prove semantic truth.
4. **Time and freshness:** Is the observation inside the declared window and recent enough under a dimension-specific freshness policy?
5. **Coverage:** Was the relevant scope complete, partial, unavailable, not collected, not applicable, or unknown?
6. **Method and sample:** What population, cohort, selection process, measurement method, and known bias apply?
7. **Independence:** Are multiple items independent corroboration, or repetitions derived from the same source?
8. **Contradiction:** Is there evidence that conflicts with the claim or a different interpretation?

A source may be authentic and still incomplete, biased, misattributed, or irrelevant. Record those limitations rather than silently discarding them.

### 4.3 Support labels

Assign support labels to individual findings/claims, not as a single dimension grade:

- **Evidence-backed:** relevant, attributable, sufficiently direct evidence supports the bounded claim and material contradictions are disclosed.
- **Partially evidenced:** some relevant evidence exists, but coverage, freshness, attribution, independence, or directness is insufficient for the broader claim.
- **External assumption:** the claim is currently an explicit assumption or premise without adequate observation; name its source/owner and validation plan where known.
- **Unknown:** available evidence cannot answer the question, or the relevant source/scope has not been observed.
- **Contradicted:** material evidence conflicts with the claim. Preserve both sides and explain what would resolve the conflict.

These labels do not measure project health, severity, confidence on a common numeric scale, or lifecycle maturity. A claim can be Evidence-backed for a narrow statement while the broader dimension remains partially evidenced.

### 4.4 Coverage, attribution, and freshness are separate

Preserve the Evidence Bundle coverage states: **complete_for_declared_scope**, **partial**, **not_collected**, **unavailable**, **not_applicable**, and **unknown**.

Also record:
- attribution: project-specific, shared, unattributed, disputed, or unknown;
- freshness: current under the declared policy, stale, or unknown;
- provenance/integrity: verified under the stated mechanism, unverified, invalid, or not applicable.

Never interpret not_collected, unavailable, unknown, stale, or unattributed evidence as a negative project result. Use not_applicable only with a reason tied to the project's current context.

## 5. Dimension-specific assessment procedure

For each dimension:

1. Restate the project's objective/target in the project's own terms. If no target exists, say so.
2. Identify the material question that the evidence can answer; separate direct measures from proxies.
3. List eligible evidence IDs and classify each by evidence class, source, time window, attribution, coverage, and freshness.
4. Summarize the narrow observations supported by the evidence before making an interpretation.
5. Record supporting, contradictory, and missing evidence separately.
6. Assign a support label to each finding and explain the rationale and limitations.
7. State the gap between the current evidence-backed position and the declared target. If the target is missing or not measurable, record that as a gap rather than inventing a baseline.
8. Identify the main blocker or unresolved uncertainty. Distinguish an observed blocker from a hypothesized cause.
9. Request the smallest additional evidence that could materially change the assessment or a pending decision.
10. Preserve what cannot be concluded.

### 5.1 Value Progress

Assess the importance of the problem and evidence of meaningful value. Separate:
- problem existence/importance;
- target user/customer and context;
- observed adoption/use;
- retention or repeated use where relevant;
- outcomes/value for users or the organization;
- willingness to pay, funding, or economic value where relevant to the project.

A release, star, download, feature request, or active issue is not proof of customer value. A usage event is not automatically a successful outcome. State which value claim the evidence supports and for which cohort/window.

### 5.2 Product Progress

Assess whether required capabilities support the intended user workflow. Separate:
- capability implemented;
- capability integrated into the product;
- capability installable/accessible to the intended user;
- capability usable for the target task;
- user-observed task success and feedback.

Code/tests/issues can support implementation claims. They cannot alone establish ease of use, workflow fit, accessibility, or user satisfaction.

### 5.3 Engineering Progress

Assess technical fitness against declared requirements and constraints:
- architecture and dependency boundaries;
- code quality and maintainability;
- test strategy and observed test evidence;
- security controls and known findings;
- performance/scalability under a declared workload;
- technical debt and upgrade/compatibility posture.

A passing CI run proves only the checks actually run at the tested commit/environment. It does not certify the whole system, runtime security, production performance, or correctness outside tested scope.

### 5.4 Operational Progress

Assess the real ability to install, run, maintain, monitor, and recover:
- reproducible installation and upgrade;
- configuration/secrets and deployment procedure;
- monitoring/alerting and observability;
- incident handling and support ownership;
- backup/restore and disaster recovery;
- operating cost and maintenance effort.

A workflow or runbook is evidence that a procedure is documented, not that it has succeeded in a real environment. Record actual installation, incident, restore-drill, and production telemetry evidence separately.

### 5.5 Sustainability Progress

Assess the ability to continue responsible development and maintenance:
- maintainer/team capacity and role coverage;
- contributor diversity and continuity;
- response/maintenance burden;
- succession and knowledge concentration;
- funding, staffing, infrastructure, and partner resources;
- maintainers' own reported wellbeing and intent, when voluntarily supplied.

Commit frequency and contributor count are limited activity signals. Do not infer burnout, motivation, wellbeing, or available capacity from public activity alone. Treat funding/resource assumptions as assumptions until supported by appropriate evidence.

## 6. End-to-end protocol

1. **Establish context:** confirm project identity, purpose, objectives, constraints, lifecycle stratum, decision question, and assessment window.
2. **Freeze inputs:** validate bundle schema, pin bundle IDs and protocol configuration, and record source/normalizer versions.
3. **Resolve project scope:** inspect Project–Source Associations; identify shared, disputed, and unattributed resources.
4. **Build a coverage matrix:** for each dimension and relevant source, record coverage, freshness, permissions, and known collection limitations.
5. **Qualify evidence:** apply eligibility checks; separate observations, calculations, human context, external assumptions, and model hypotheses.
6. **Assess five dimensions:** create bounded findings, support labels, target gaps, and blockers for each dimension.
7. **Reconcile contradictions:** retain competing evidence and alternative interpretations; do not silently select the most convenient claim.
8. **Identify cross-dimension dependencies:** show where a finding in one dimension depends on another (for example, an engineering capability that cannot be valued until user adoption is observed). Label causal links as hypotheses unless independently established.
9. **Prioritize evidence gaps:** identify the next evidence request by its ability to change a material decision, not by ease of collection or volume.
10. **Publish a reproducible report:** include limitations, unknowns, assumptions, and all evidence references. Do not issue an aggregate score or commit strategy.

## 7. Output contract

A PRA run contains:

### Run metadata
- assessment ID, project ID, run timestamp, assessment window;
- immutable Evidence Bundle IDs and schema versions;
- protocol version and configuration;
- lifecycle stratum and rationale;
- declared decision context.

### Per-dimension record (five records required)

| Field | Required content |
|---|---|
| Dimension | One of Value Progress, Product Progress, Engineering Progress, Operational Progress, Sustainability Progress |
| Objective/target | Project-declared target or explicit not defined |
| Current position | Bounded summary of what is known; no unsupported status adjective |
| Findings | Claim, support label, evidence IDs, rationale and limitations |
| Contradictions | Conflicting evidence IDs, alternative explanations, unresolved status |
| Coverage/freshness | Scope, source, coverage state, freshness, attribution |
| Gap to target | Evidence-supported gap or cannot assess with reason |
| Main blocker | Observed constraint or explicitly labeled hypothesis |
| Evidence requests | Minimal additional evidence, question answered, source/owner if known, why it may change a decision |

### Cross-dimension summary
- material dependencies and causal hypotheses;
- evidence gaps that affect multiple dimensions;
- conclusions that cannot be supported;
- next evidence requests;
- reproducibility metadata.

There is no required overall score, weighted sum, pass/fail verdict, or ranking. If a consumer needs prioritization, it must preserve the five dimension records and explain its decision rule separately.

## 8. Worked examples

The examples are synthetic and illustrate support semantics, not benchmarks or recommended thresholds.

### 8.1 Mature project with mixed evidence

**Context:** A multi-repository product has a released service, documented objectives, production telemetry, customer research, and an active maintenance team. Its repositories show CI, releases, architecture records, and deployment configuration.

| Dimension | Evidence and support | Assessment and unresolved gap |
|---|---|---|
| Value Progress | External-observed usage/retention data plus customer interviews; one cohort reports repeated value while another reports a material unmet need | Partially evidenced overall; preserve the cohort contradiction and avoid averaging away the dissatisfied segment. Request a segment-specific outcome measure tied to the declared objective |
| Product Progress | Release and integration tests show capability exists; usability sessions show the main workflow works but onboarding causes repeated user errors | Partially evidenced; implementation is not equivalent to effortless usability. Main blocker is observed onboarding friction, not a presumed engineering defect |
| Engineering Progress | Architecture decisions, CI, regression tests, dependency reports, and a declared load-test result support specific technical claims | Evidence-backed for the tested architecture/checks/workload only; production behavior outside the tested workload remains unknown |
| Operational Progress | Deployment/runbooks and incident records exist; one restore exercise is documented but no recent full recovery drill covers all critical dependencies | Partially evidenced; documentation and limited drills do not establish end-to-end recoverability. Request a witnessed restore exercise with measured recovery objectives |
| Sustainability Progress | Public contribution history shows several contributors; no current capacity, funding, or maintainer wellbeing evidence is available | Unknown for future resource adequacy. Contributor activity is not a substitute for capacity or funding evidence |

The correct output is mixed and dimension-specific. The project can be operationally mature while sustainability or a product segment remains uncertain.

### 8.2 Early-stage exploration/validation project

**Context:** A team is testing a problem hypothesis. It has structured interview notes, a clickable prototype, a small code repository, and no production deployment or repeat-use telemetry.

| Dimension | Evidence and support | Assessment and unresolved gap |
|---|---|---|
| Value Progress | Human-reported interviews identify a recurring problem, but no observed sustained adoption or outcome evidence exists | Partially evidenced for problem salience; value/adoption remains unknown. Request a test of the riskiest value assumption |
| Product Progress | Prototype walkthroughs show users can complete one target task with assistance; unassisted repeat use is not observed | Partially evidenced; request unassisted task testing and capture failure points |
| Engineering Progress | Small codebase and automated tests support a narrow implementation claim; security/performance needs are not yet established | Partially evidenced for the prototype scope; do not penalize the project for production-grade controls that are not yet applicable, but record deferred requirements |
| Operational Progress | No production service exists; local setup is documented but not yet tested by an external adopter | Unknown for real deployment. Local installability may be assessed separately; do not infer production unreliability from absence of production |
| Sustainability Progress | Team members report current ownership, but no longer-term capacity or resource commitment is recorded | External assumption/Unknown; request an explicit capacity and resource review before a commitment requiring sustained support |

The assessment reflects the declared exploration stage. It does not compare the project against a mature production service or convert missing production telemetry into failure.

### 8.3 Sparse external evidence / GitHub-only view

**Context:** A repository has commits, issues, passing CI, and a release. No customer research, adoption analytics, production telemetry, incident history, install observations, maintainer capacity, or funding evidence is connected.

| Dimension | What GitHub supports | Correct assessment |
|---|---|---|
| Value Progress | A release and issue activity are observable | Unknown whether the project solves an important problem or creates value |
| Product Progress | Feature code, tests, and docs show implementation artifacts | Partially evidenced for implementation; actual usability and user need remain unknown |
| Engineering Progress | Code, tests, CI, and architecture docs support bounded engineering claims | Partially evidenced; runtime security, real workload performance, and maintainability in use remain unverified |
| Operational Progress | Deployment files and runbooks may show intended operations | Unknown whether users can install, operate, monitor, and recover it in real environments |
| Sustainability Progress | Contributor/maintenance activity is observable | Unknown whether maintainers have capacity, wellbeing, funding, or long-term resources |

This is not a negative assessment. It is an evidence-coverage report that identifies the external evidence needed before strategic conclusions are justified.

## 9. Falsification, limitations, and failure handling

A finding must be weakened, withdrawn, or relabeled when:
- its evidence is invalid, stale under the declared policy, outside the assessment window, or misattributed;
- the source is shared/unattributed and no defensible project-level attribution exists;
- a measurement method, cohort, or selection process does not support the stated generalization;
- material contradictory evidence is discovered;
- a deterministic calculation cannot be reproduced from its declared inputs/method/version;
- the claim depends only on model-inferred content;
- the project objective or target changes such that the original claim no longer answers the decision question.

Known limitations:
- Source coverage is incomplete and provider permissions can change.
- Public repository activity has selection and survivorship bias.
- External evidence may be unavailable, sensitive, delayed, or self-reported.
- Project/source associations may be uncertain or shared.
- Freshness requirements differ by dimension and decision.
- Small samples and before/after observations do not establish causality.
- The protocol cannot recover information never collected or no longer available.

When the evidence is insufficient, the valid output is Unknown, Partially evidenced, or insufficient evidence; it is not a fabricated estimate.

## 10. Human authority and safeguards

- PRA is read-only: it assesses and requests evidence; it does not change objectives, commit strategy, or execute work.
- Human-reported evidence must retain author/capture provenance while respecting privacy and access controls.
- Model-generated findings are hypotheses and must expose input evidence, uncertainty, alternatives, and falsification conditions.
- Contradictions and rejected interpretations remain visible.
- Consequential or low-reversibility decisions remain with the accountable human.
- A positive project outcome is not automatically attributable to a recommendation or to OpenStrategist.

## 11. Evaluation of the protocol

Evaluate PRA itself, not only the projects it assesses. Record:
- whether claims were traceable to evidence/assumptions;
- whether material unknowns and contradictions were surfaced;
- whether requested evidence changed or could have changed a decision;
- false-positive/false-negative interpretations discovered during review;
- assessment effort and reproducibility;
- reviewer corrections and disagreements;
- whether the assessment improved decision quality, including cases where the decision did not change.

Do not evaluate the protocol solely by whether a project later succeeds. Preserve negative, null, and inconclusive cases and attribution limitations.

## 12. Versioning and compatibility

- Every report declares a protocol version and immutable input bundle IDs.
- Changes to dimension definitions, support labels, required output fields, or eligibility rules require a protocol version change and migration note.
- Additive report fields must not change the meaning of existing labels.
- Reassessment creates a new run; it does not overwrite prior assessments.
- Replay must be possible from the pinned bundles/configuration without live provider access, except where an explicitly declared external dependency is part of the method.
