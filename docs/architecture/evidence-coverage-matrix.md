# GitHub evidence coverage matrix

- Status: implementation baseline for Issue [#170](https://github.com/mojtaba-arvin/openstrategist/issues/170).
- Collector: `scripts/github_collector.py`, normalizer version `1`.
- Scope: minimized, read-only GitHub REST snapshots. This matrix describes what the current collector actually emits; it is not a claim that every PRA dimension is measured.

## Source and field coverage

| Source endpoint | Emitted observation | Minimized payload fields | Potential PRA relevance | What it cannot establish |
|---|---|---|---|---|
| Repository metadata | `github.repository.snapshot` | `name`, `full_name`, `visibility`, `default_branch`, `created_at`, `updated_at`, `pushed_at`, `archived`, `fork`, `stargazers_count`, `forks_count`, `open_issues_count`, `language` | Engineering: repository configuration/context and activity recency. Operational: declared visibility/default branch and archive state. Sustainability: only weak context about repository continuity. | Product value, actual reliability, deployment health, maintainer capacity, demand, or whether activity is progress. Stars/forks are not adoption or customer value. |
| Issues (excluding PRs) | `github.issue.snapshot` | `number`, `state`, `created_at`, `updated_at`, `closed_at`, `labels` (sorted label names) | Engineering/operational: issue lifecycle and declared categorization, when a project objective explicitly concerns work tracking or incident follow-up. | The problem statement, severity, resolution quality, root cause, customer impact, or whether closure solved the problem. Bodies and comments are excluded. |
| Pull requests | `github.pull_request.snapshot` | `number`, `state`, `draft`, `merged`, `created_at`, `updated_at`, `closed_at`, `merged_at` | Engineering: review/merge flow indicators. Operational: delivery-process timing, subject to complete coverage and declared cohort. | Change purpose, correctness, review substance, code quality, deployment, or project outcome. Titles, bodies, comments, patches, and check annotations are excluded. |
| Releases | `github.release.snapshot` | `tag_name`, `draft`, `prerelease`, `created_at`, `published_at` | Engineering/operational: release publication cadence and draft/prerelease state, if release delivery is part of the declared objective. | Artifact availability, installation success, adoption, compatibility, production stability, or user value. Release notes and assets are excluded. |
| Commits | `github.commit.snapshot` | `sha`, `author_date` | Engineering: existence and timing of repository changes, only as a weak activity signal. | Intent, scope, correctness, quality, authorship capacity, or delivered value. Commit messages, patches, file paths, and diffs are excluded. |
| Actions workflow runs | `github.workflow_run.snapshot` | `id`, `name`, `event`, `status`, `conclusion`, `created_at`, `updated_at`, `run_started_at`, `head_sha` | Engineering/operational: automation execution and conclusion for the observed workflow-run cohort. | Full CI coverage, deployment state, production behavior, root cause of failures, or user impact. Logs, artifacts, annotations, and job details are excluded. |

## Attribution, freshness, and completeness

- Every record identifies the immutable GitHub repository ID and provider object identity. Project attribution is resolved only through an explicit registry association; repository ownership, name, topic, or activity does not create a Strategic Project association.
- Unassigned, shared, disputed, and provisional source candidates remain distinct from project-specific evidence. They must not silently influence project-specific SBD hypotheses.
- The collector preserves source occurrence time where available, observation time, recording time, normalizer version, payload digest, endpoint scope, and coverage status.
- Endpoint coverage is `complete_for_declared_scope`, `partial`, or `unavailable`. Pagination truncation, missing permissions, disabled Actions, ambiguous 404 responses, and rate limits must remain visible. A successful repository batch does not imply complete endpoint coverage.
- Snapshot recency is not equivalent to currentness for every decision. PRA/SBD must evaluate the relevant objective window and freshness rule rather than treating a recent collection timestamp as proof that the underlying state is current.

## Active objective linkage

The active project objective is `objective-evidence-grounded-decision-support-pilot`. Its only registered measurement contract is `policy-gate-success-rate`, a narrow process-integrity indicator for same-repository pull requests targeting protected `main`. The current GitHub snapshots do **not** contain all fields needed to calculate that contract: the PR snapshot omits its base branch and the collector does not collect check-run/status-context membership. Workflow-run snapshots can identify workflow name, event, conclusion, and head SHA, but cannot independently prove that a run corresponds to the required PR cohort or required check context.

| Observation | Active objective/contract relationship | Permitted interpretation |
|---|---|---|
| Repository snapshot | No direct indicator mapping. | Immutable project source identity and repository configuration context only. |
| Issue snapshot | No direct indicator mapping. | Work-tracking lifecycle context only; issue volume/state is not objective progress. |
| Pull-request snapshot | Partial cohort context for `policy-gate-success-rate`; base branch and required-check context are absent. | Cannot calculate the registered contract or claim policy-gate success from PR lifecycle metadata alone. |
| Release snapshot | No direct indicator mapping. | Release-process context only; publication is not adoption or outcome. |
| Commit snapshot | No direct indicator mapping. | Change existence/timing only; no intent or outcome inference. |
| Workflow-run snapshot | Partial process context for the policy-gate contract; exact required check context and PR cohort linkage are not established by this record alone. | A workflow conclusion is not sufficient to calculate the contract or establish project value. |

No current GitHub snapshot directly measures whether the pilot improved maintainer decisions, customer value, adoption, production reliability, revenue, or wellbeing. Those dimensions remain unknown until a separately declared and attributable source supplies the required observation. This objective mapping is intentionally conservative and must be revised only alongside the objective/measurement contract and tested source-field changes.

## Five-dimension boundary

The current GitHub collector has **no direct measurement** of Value Progress. It has only indirect engineering/operational process observations and limited repository-continuity context. Product and Sustainability dimensions remain unknown unless supported by separately declared, attributable sources (for example, human-reported research or external-observed product/operational evidence). Do not fill these dimensions using issue counts, stars, commits, releases, or workflow conclusions.

The same source field may be relevant to more than one PRA dimension only when the declared objective explains the relationship. Relevance is not causal support. A source snapshot is never automatically a `bottleneck.signal`.

## Explicit exclusions and privacy boundary

The current collector does not collect or persist issue/PR bodies or comments, commit messages or patches, source code, workflow logs, artifacts, check annotations, user profiles, secrets, or private payloads. This is the current minimized-data contract, not an accidental missing-field bug.

Any future semantic-context path must be separately reviewed and bounded before enablement. Prefer derived, minimized, source-located observations over retaining raw text. Specify permitted fields, redaction, retention, access, audit, and tests. Do not silently expand the collector's payload or permission scope.

## Decision-useful evidence requests

A valid follow-up request must identify:
1. the declared project and objective;
2. the unanswered decision question;
3. the exact source endpoint and fields needed;
4. repository/object scope and a bounded time window;
5. the expected result that would distinguish competing explanations;
6. how each possible result could change PRA/SBD/NBA;
7. the evidence owner/actor if declared, plus privacy and permission constraints;
8. a stable request identity, prior attempts, and a terminal/reassessment rule.

A request for "more GitHub evidence" is not actionable. If no permitted source can answer the question, preserve the gap and return an explicit insufficient-evidence/defer/no-action result. Do not infer a root cause or authorize an intervention from metadata volume.

## Verification boundary

The matrix is derived from the current normalizer's `sanitize_object` field allowlists and collector documentation. Exact-head tests must continue to verify that emitted payloads match those allowlists, excluded free-text fields stay absent, immutable source/object identity and digests are retained, attribution is explicit, and pagination/permission failures remain distinguishable. Fixture tests demonstrate contract behavior only; they do not prove live project outcomes.
