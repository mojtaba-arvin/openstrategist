# OpenStrategist pilot assessment — 2026-12-10

> **Assessment status:** first evidence-backed pilot; model-assisted application of the documented protocols. This is not a production certification, customer-value claim, or automated PRA/SBD/NBA engine run.

## 1. Frozen input and reproducibility

| Item | Recorded value |
|---|---|
| Strategic Project input ID | `project-openstrategist-demo` |
| Source Resource | `mojtaba-arvin/openstrategist` (public GitHub repository) |
| Project mapping | Explicit mapping in `examples/collector/project-map.example.json`; this does not establish a validated product/project boundary |
| Evidence Bundle | `github-bundle:sha256:3ff21661f2ac8bea6c17e362be97bf3cdf9bc9aa483200ca508865888805e33a` |
| Bundle capture | 2026-12-10 08:59:19 UTC; collector `openstrategist-github-collector@0.1.0`, `github_actions` |
| Collector run | [#48509869645](https://github.com/mojtaba-arvin/openstrategist/actions/runs/48509869645), SUCCESS |
| Collector artifact | [evidence-bundles-48509869645](https://github.com/mojtaba-arvin/openstrategist/actions/runs/48509869645/artifacts/16385635945) |
| Deterministic projection | `github-ingestion-index:sha256:1b5bbc79475823912114541cdf62251f2080a237de03420c9462e8dba4825327` |
| Projection input digest | `sha256:1b5bbc79475823912114541cdf62251f2080a237de03420c9462e8dba4825327` |
| Processing run | [#48510820696](https://github.com/mojtaba-arvin/openstrategist/actions/runs/48510820696), SUCCESS |
| Processing artifact | [openstrategist-processing report](https://github.com/mojtaba-arvin/openstrategist/actions/runs/48510820696/artifacts/16385940739) |
| Regression suite | 53 tests passed |

The collector emitted 146 `source_observed` evidence records across six scopes: repository metadata, issues, pull requests, releases, commits, and workflow runs. All six scopes were `complete_for_declared_scope`. The Evidence Bundle passed the canonical schema validator and privacy audit; the audit reported no prohibited payload fields or credential patterns.

The processing workflow independently validated the source run's workflow path, branch, event, successful conclusion, and exact artifact before downloading it. The deterministic projection reports:

- 1 bundle, 146 unique evidence records, 1 project.
- 6 complete-for-declared-scope coverage entries.
- 0 provisional source candidates.

Zero candidates is expected for this local collector path: it uses the explicit project mapping and does not run the Collector App's installation-driven candidate registration path.

## 2. Source-observed repository snapshot

The following counts are deterministic summaries of the frozen bundle, not universal project-health metrics.

| Signal | Snapshot | Interpretation boundary |
|---|---:|---|
| Issues | 22: 19 closed, 3 open | State only; titles and bodies were not collected |
| Pull requests | 33 closed: 28 merged, 5 closed unmerged | State only; no review quality or change impact inferred |
| Open pull requests | 0 in the collected sample | Does not establish absence of untracked work |
| Commits | 29 | Commit identity/date only; not a measure of delivered value |
| Workflow runs | 61: 60 completed, 1 in progress at capture | Historical bounded sample, not a reliability SLO |
| Completed run conclusions | 41 success, 13 failure, 4 skipped, 2 cancelled | Includes repeated policy attempts and historical failures; not a product-quality score |

The snapshot showed three open Issues (#12, #29, #36). Issue #12 was subsequently closed after the local collector smoke test; #29 and #36 remain open for the independent Collector App path.

Two historical failure examples were inspected:
- A repository-policy run failed because several PR commit subjects did not meet the repository's commit-message contract. Later policy runs, including the PR #55 head, passed.
- An earlier evidence-processing run failed because the script was invoked as a file and could not resolve the `scripts` package. The workflow now invokes `python -m scripts.process_ingestion`; the real-artifact processing run #48510820696 completed successfully.

These examples do not explain all 13 historical failure conclusions. No attempt is made to convert repeated workflow attempts into a failure rate or infer production reliability.

## 3. Project Reality Assessment (PRA)

The repository's strategic brief describes OpenStrategist as evidence infrastructure, strategic reasoning, and learning/evaluation for software projects. The input does not provide a measurable pilot objective, target outcome, target cohort, lifecycle stratum, baseline, or evaluation horizon. The assessment therefore restricts claims to what the GitHub evidence can support.

| Dimension | Assessment | Evidence state | What can and cannot be concluded |
|---|---|---|---|
| Value Progress | Unknown | **Unknown** | No customer interviews, adoption/usage, retention, willingness-to-pay, revenue, or outcome evidence was included. Repository activity cannot establish demand or value. |
| Product Progress | Collection and processing capability demonstrated; user workflow not evaluated | **Partially evidenced** | Local collection, schema/privacy checks, and deterministic inventory projection work. No usability study, task completion observation, external maintainer onboarding, or user satisfaction evidence exists in this bundle. |
| Engineering Progress | Several bounded engineering paths work | **Partially evidenced** | Task-v1 inspect/test, 52 Task-v1 tests, 53 processing regression tests, local collector validation, and processing projection succeeded. This does not establish performance, production security, broad correctness, or absence of defects. |
| Operational Progress | GitHub-hosted workflow execution demonstrated | **Partially evidenced** | Gateway dispatch, collector execution, artifact creation, and downstream processing succeeded. No production deployment, monitoring/alerting, incident response, restore drill, or operating-cost evidence was collected. |
| Sustainability Progress | Unknown | **Unknown** | No maintainer capacity, funding, staffing, wellbeing, succession, or resource-commitment evidence was provided. |

**Lifecycle classification:** not assessed. The required Exploration / Validation, Active Development / Growth, or Maintenance / Transition stratum was not supplied; it must not be guessed from repository activity.

## 4. Strategic Bottleneck Detection (SBD)

**Result: insufficient evidence to rank bottlenecks.** The current evidence lacks a declared measurable objective and lifecycle stratum, and it contains no external product-outcome evidence. The following are bounded hypotheses or evidence gaps, not verified root causes.

| Candidate | Supporting observation | Missing / disconfirming evidence | Falsification or resolution test |
|---|---|---|---|
| H1 — Pilot decision-readiness gap | A project purpose exists, but no measurable objective, target cohort, baseline, or evaluation horizon is in the frozen input | An owner-approved pilot objective and success measure may already exist outside this repository | Record the objective, target outcome, cohort, baseline, time window, and accountable decision owner; rerun PRA and check whether the assessment gap closes |
| H2 — External value-evidence gap | The bundle contains only GitHub source observations | Customer, user, adoption, retention, and outcome evidence is absent; the absence may be a collection-scope choice rather than a product problem | Collect one independent user/customer evidence source with cohort, method, and time window; test whether it materially changes Value or Product Progress |
| H3 — Protocol execution gap | The current processing implementation creates a deterministic ingestion inventory projection; the three strategic protocols are specified in documentation | A separate executable PRA/SBD/NBA runner and versioned protocol-run artifacts were not found in the inspected implementation surface | Run the protocols from immutable bundle IDs with versioned configuration and independently inspectable outputs; verify reproducibility and evidence references |
| H4 — External Collector App acceptance gap | Issues #29 and #36 remain open; the local path is working | Public App registration/publication and installation by an independently owned repository maintainer have not been verified | Complete registration and independent installation; verify install-only onboarding, exact read-only source scope, bundle delivery, and revocation behavior |

The most decision-relevant current constraint is not yet a ranked strategic bottleneck. It is the missing pilot decision context and external evidence required to determine whether the product is solving a valuable user problem. H3 is a concrete implementation gap, but its strategic priority depends on the pilot objective.

## 5. Next Best Action (NBA) — Decision Proposal

**Proposal ID:** `proposal:openstrategist-pilot-readiness-2026-12-10`  
**Version:** 1  
**Option:** `pilot-readiness-01` — define and run one bounded external pilot before expanding the protocol implementation surface.

### Proposed action

1. Name the accountable decision owner and state one pilot objective in measurable terms.
2. Declare the target user/cohort, baseline, desired outcome, evaluation window, constraints, and review trigger. Do not invent target values.
3. Complete the public Collector App registration/publication and obtain installation by one independently owned public-repository maintainer.
4. Collect one external user/customer outcome source alongside the GitHub Evidence Bundle.
5. Rerun PRA, SBD, and NBA against the frozen evidence set; preserve unknowns and contradictory evidence.

### Expected mechanism

An explicit objective and cohort make the assessment decision-relevant. Independent source onboarding tests the zero-touch collection promise. External user/outcome evidence fills the Value and Product evidence gaps. A subsequent protocol run can then compare hypotheses against evidence rather than rank repository activity.

### Evaluation plan

- **Leading indicators:** an owner-approved objective and baseline exist; an independent maintainer installs the read-only App; the selected source is collected with complete declared coverage; one external user/outcome observation is recorded with provenance.
- **Lagging indicators:** observed user task success or other project-declared outcome, repeated use/retention where relevant, and whether the resulting recommendation changes a real decision.
- **Baseline and target:** unknown; must be supplied by the accountable owner before the pilot starts.
- **Horizon:** not set; must be declared before outcome observation.
- **Reversibility:** high for the proposed read-only evidence-gathering pilot; no repository write or strategic commitment is authorized by this proposal.
- **Primary risks:** external maintainer availability, selection bias, incomplete user evidence, and privacy/consent scope.

### Alternatives

- Continue adding features without a defined pilot: does not resolve the current evidence gap.
- Treat GitHub activity or successful CI as proof of product value: rejected by the evidence rules in the strategic brief.
- Stop local collector work: not justified; the local collector and processing path have passed bounded acceptance.

## 6. Human decision state

The accompanying Decision Record is `not_reviewed`, with owner status `unassigned`. It records no human commitment, no selected option, and no execution authorization. The proposal is an analysis output only. An accountable human must review it and record a disposition before any strategic commitment.

## 7. Evidence references and limitations

Key immutable evidence references from the bundle:

- Repository snapshot: `github:sha256:4a1d26b77f0cb28947bb496bb825a82e88a7d887763af9aa007d17a992ff486d`.
- Issue #29: `github:sha256:9fd2252259c07e75001fc8c140558be8c2e730d3a665c1ff54d60f3fdf4d0d0d`.
- Issue #36: `github:sha256:486f060f1bb302a450af22b68fb17e141d318827c19ab1ee439262c77e6ea67a`.
- PR #52: `github:sha256:9ce3740a11f0afc4be2a6135d327354743727ddf2401d200b66e4dc76d3c0158`.
- PR #55: `github:sha256:2d054a21a761b31169f9b6e46496e0bf3d717080d90f9ccc8f5b00a3734caed2`.
- Task-v1 inspect run: `github:sha256:f19fdda9552a595a7e65a1516ed4cdd82e6769cdfae05c28c18f912c728839c3`.
- Task-v1 test run: `github:sha256:53bac15c9d6148cccbe545729075099336497c08f2694ad91e1df0ff453f930c`.

Important limits:
- The bundle is a bounded GitHub snapshot. It does not contain issue/PR titles or bodies, product analytics, customer feedback, incidents, finance, or maintainer context.
- Complete coverage means complete for the six declared collection scopes, not complete truth about the Strategic Project.
- The project ID came from an explicit example mapping; it is not proof of validated project attribution or lifecycle stage.
- This report is a manual, model-assisted application of the documented PRA/SBD/NBA methods. The automated workflow currently validates and projects the ingestion inventory; it does not yet execute the three strategic protocols as a reproducible engine.
