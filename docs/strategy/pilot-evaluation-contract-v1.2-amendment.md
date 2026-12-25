# Gate 1 pilot evaluation contract v1.2 amendment

- **Effective:** 2026-12-25
- **Base:** [Gate 0 / Gate 1 pilot evaluation contract v1.1](pilot-evaluation-contract-v1.md)
- **Status:** Owner-authorized; prospective only
- **Scope:** The owner-owned portfolio Gate 1 cohort and its delegated, policy-bounded execution path.

## Reason

The v1.1 readiness sequence conflated third-party Collector App onboarding with evaluation of the operator's already-installed owner portfolio. The owner has clarified that the Gateway App is installed on the relevant repositories and instructed that work continue without an independent maintainer or additional owner approval. Gateway has already demonstrated read-only collection by minting per-repository tokens scoped to `contents:read` and collecting six sources.

This amendment removes third-party onboarding as a prerequisite for the owner's own portfolio. It does not weaken the project, lifecycle, evidence, decision-quality, or attribution criteria.

## 1. Collector integration

For the owner-owned portfolio, the existing **Mojtaba Repository Automation / Gateway App** installation is an accepted collector integration when it covers the selected repositories.

- Collection must mint short-lived per-repository installation tokens scoped to `contents:read`.
- The collector path remains read-only: no source-repository writes, branches, PRs, issue changes, protection changes, or deployments.
- The Gateway App's broader control-plane permissions are not inherited by collection tokens; collection and control-plane actions remain separate.
- A separate public Collector App registration/publication or installation by an unrelated external maintainer is **not** a Gate 1 prerequisite.
- Public Collector App publication and external onboarding remain optional future product capabilities (Gate 2). Issues #29/#36 must not block owner-portfolio collection or Gate 1 cohort assembly.

The existing Gateway installation and its read-only token path satisfy the target-owner installation requirement. No additional installation, consent form, manual data-entry form, or independent maintainer is required for this owner portfolio.

## 2. Project ownership and cohort distinctness

- All 12 Gate 1 Strategic Projects may be owned and maintained by the same accountable person. There is no independent-owner or independent-maintainer quota.
- The cohort still requires **12 distinct Strategic Project identities**, four in each of the three predeclared lifecycle strata.
- Distinctness is established by an evidence-backed project boundary and objective, not repository count. One project may map to multiple repositories; a repository may support multiple projects only with explicit mapping evidence.
- The OpenStrategist self-owned engineering pilot remains excluded.
- Existing owner-authored README/product documents, roadmaps, prior user-side project decisions, repository evidence, and Evidence Ledger records may establish source-declared context. Do not request new manual owner data. If existing evidence does not establish a project's boundary, objective, or lifecycle, keep it unclassified and do not count it.

## 3. Owner-delegated selection and execution

The v1.1 statement that “OpenStrategist does not perform the change” is amended for this owner-authorized portfolio. The owner's instruction to complete the remaining repository work without waiting for routine approvals is a standing delegation for bounded P3 selection and execution under existing project objectives and repository policies.

1. Gateway automation may select and execute a P3 option when it is a bounded implementation of an already-declared project objective and stays within the repository's existing security, privacy, licensing, and deployment boundaries.
2. Before dispatch, create a Decision Record bound to the exact current proposal, selected option, repository scope, allowed action class, and measurement contract. The record must identify the owner as the delegating decision authority, cite the standing owner instruction, and identify Gateway automation as executor.
3. The delegation does not authorize a new product direction, external financial/legal commitment, credential disclosure, data export, weakening of security controls, changes to protected policy, or any action outside the repository's existing objective and permissions. Such actions remain out of scope.
4. Automation must use normal topic-branch, pull-request, required-check, and merge protections. It may not bypass CI, write directly to protected branches, fabricate human reviews, or claim that the owner personally reviewed an option that was selected under standing delegation.
5. The Decision Record is evidence of an **owner-delegated decision**, not a claim of per-action human review. The normal GitHub PR/merge, issue-state, or release event is the execution evidence. Record both and link them to the same P3 proposal.

For this owner-portfolio evaluation, the material-change threshold is therefore three distinct projects with traceable **owner-delegated P3 decisions and executions**. Report the delegation model explicitly; do not describe these as individually human-reviewed approvals. The agent may choose only within the standing scope, and the owner retains the ability to revoke or override the delegation.

## 4. Unchanged requirements and prospective effect

All other v1.1 requirements remain unchanged: 12 distinct projects; four per lifecycle stratum; the Exploration / Validation, Active Development / Growth, and Maintenance / Transition definitions; evidence-backed project mapping; predeclared baselines, counterfactuals, windows, and sample sizes; complete P1 → P2 → P3 → review → scoring cycles; at least three distinct projects with traceable owner-approved material judgment/action changes linked to P3; explicit uncertainty and attribution limits; exclusion of the OpenStrategist self-pilot and unattributed repositories; and no unsupported causal or market-value claims.

Repository activity alone still cannot establish project lifecycle. If evidence is insufficient or conflicting, the project remains unclassified. Do not fabricate project identities or lifecycle strata.

This amendment applies to cohort selection, owner decisions, and actions initiated on or after **2026-12-25**. It does not retroactively reclassify v1.1 observations or convert an incomplete historical cohort into a pass. The sample size, lifecycle strata, three-project material-change threshold, and outcome/attribution standards are unchanged.

## Verification references

- Gateway App installation and GH-022 qualification: [Gateway issue #13154](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13154).
- Owner portfolio inventory observation: `portfolio-51322794473-1`.
- Read-only collection runs: [#51727681168](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/51727681168) and [#51728398697](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/51728398697).
- Collection workflow: `.github/workflows/openstrategist-evidence-ingestion.yml` in `mojtaba-arvin/github-agent-gateway`.


## 5. Machine-enforceable v1.2 records

The v1.2 contract is enforced by versioned schemas and the pilot validator:

- Protocol: `schemas/strategic-pilot-protocol-v1.2.schema.json`
- Case: `schemas/strategic-pilot-case-v1.2.schema.json`
- Owner decision: `schemas/decision-record-v1.2.schema.json`
- Execution evidence: `schemas/execution-record-v1.2.schema.json`

Every v1.2 case records the Gateway collection method and the exact primary repository scope. A material P3 execution must link the exact proposal and selected option to an owner Decision Record and an immutable Execution Record. The Decision Record binds the Strategic Project, numeric repository ID and full name, allowed action class, measurement-contract reference and SHA-256 digest, delegation reference, and policy version. The Execution Record binds the same values to the actual GitHub action, Gateway request, source/base/head/merge SHAs, changed paths, required checks, PR or issue/release event, and event timestamp.

`validate_pilot_cohort` verifies the cross-record bindings, the measurement-contract digest, repository identity, action-class compatibility, successful checks, and the exact merge/event evidence. Gate 1 v1.2 cannot pass on a case-level assertion alone: it requires at least three distinct projects with executed owner-delegated P3 actions and the referenced Decision Records and Execution Ledger entries.

The standing execution bounds are: at most 20 changed files and 500 changed lines per PR; at most three changes and two PRs per cycle; at most one PR per project and two concurrent projects. Changes must stay within the exact paths recorded in each Decision Record. Required checks and review-thread resolution must succeed before auto-merge. Direct writes to protected branches, admin bypass, force-push, fabricated reviews, and actions outside the declared project objective remain prohibited.

A v1.2 case may report `maintainer_approved_change.status = not_observed` while separately recording an executed owner-delegated action. These are different evidence classes. Do not relabel owner delegation as individual human review or independent maintainer approval.


## 6. Implementation boundary for the existing Gateway collector

The SBD implementation keeps two permissions separate: **manual owner input** and **existing Gateway App read-only collection**. For the 12 included projects in `gate1-cohort-v1.json`, manual owner input remains disabled while bounded Gateway collection is enabled. Projects in `excluded_project_ids`, including the OpenStrategist self-pilot, receive neither permission. Other projects retain their separately declared input policy.

A permitted cohort request uses the exact `source_resource_ids` from the project registry associations, `provider: github`, `resource_type: repository_metadata_snapshot`, and `access_mode: gateway_app_read_only`. It may collect only bounded, allowlisted repository metadata and source references. It must not capture raw Issue/PR bodies or comments, source-file contents, workflow logs, secrets, or personal data; write to source repositories; or persist raw source content. Repository activity counts alone are not causal evidence. This collection permission does not authorize P3 actions; those still require the exact owner-delegated Decision Record and Execution Record defined above.
