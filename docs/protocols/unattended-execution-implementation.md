# Policy-driven unattended repository execution

## Current verified state — 2026-12-20

- Protected `main`: `7d3878544838ffa4db4b7a0e1a80a39a61a89470`.
- Latest persisted proposal: `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f`, with `recommended_option_id: null`.
- Matching accepted Decision Record: `decision:openstrategist-gather-distinguishing-evidence-2026-12-19`, selecting only `gather-distinguishing-evidence`. It authorizes only bounded, exact-allowlist, read-only evidence collection with persistence disabled; it does not select a falsification test or intervention.
- The registered Measurement Contract window `2026-12-18T12:17:00Z`–`2026-12-19T12:17:00Z` expired. No extension or replacement window is registered; no current collector dispatch is authorized.
- Canonical Evidence Ledger: 258 bundles / 55,102 records; 2,846 project-specific, 51,662 unattributed, 594 unknown; digest `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`.
- Latest full-corpus processing report [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 tests. Report read-back retained the quarantine for 1,448 ledger records referencing the unavailable source bundle and 1,415 blocked DecisionClaim evidence IDs.
- The append-only Execution Ledger has three immutable `not_executed` records: #50229924423 (`measurement_contract_not_registered`), #50439791617 (`measurement_contract_window_invalid`), and #50468692205 (`human_decision_record_does_not_match_current_proposal` at that historical source SHA). Ledger digest: `3a233eb07aa966d84fb03c6bcbff949a2714800dde37c3d77fa8aba64e67fdd8`.
- There is no `executed` record, merge SHA, execution-linked post-action observation, or outcome. The dated verification sections below are historical snapshots; this section is authoritative for current status.


## Authority and scope

The production policy is `policies/autonomy/v1/self-owned-pilot.json`, validated by `schemas/autonomy-policy-v1.schema.json` and `scripts/autonomy_policy.py`.

It pre-authorizes unattended work for verified, public repositories owned by the configured GitHub user. Private, internal, archived, disabled, transferred, or ownership-unverified repositories are out of scope. The policy allowlists source, tests, schemas, docs, examples, and data paths; it explicitly denies workflow/policy/Gateway configuration changes, secrets, credentials, releases, deployments, billing, external writes, force-push, default-branch writes, branch deletion, and governance bypass.

## Allowed lifecycle

- Repository reads, evidence collection, assessment, and decision-artifact creation.
- Issue-linked topic branch creation and bounded updates using exact source/base SHAs.
- Pull request creation to the verified default branch from the same repository.
- Auto-merge only when the production policy enables it and the exact head/base, mergeability, repository protection, all required checks, and resolved review threads are verified. Admin merge is never allowed.
- Workflow dispatch only for the two allowlisted evidence-collection/processing workflows, through the qualified central Gateway.

There is no per-action approval for actions already pre-authorized by this policy. The Decision Proposal itself is not execution permission; the policy evaluator is the authority boundary. When NBA has no defensible single recommendation, the assigned owner may record a `modified` Decision Record selecting another option already present in the immutable proposal, but only with a non-empty `modification_summary`; the selected option must still match the exact allowlisted workflow type and all evidence, contract, timestamp, and policy checks. This permits an explicit, bounded evidence-gathering choice without promoting an unranked hypothesis or authorizing an intervention.

## Bounded execution controls

The policy enforces:
- immutable owner/repository identity and public visibility;
- changed-path allowlists and deny patterns;
- maximum files and diff lines per change;
- issue-linked branch names and exact source/base SHA checks;
- idempotency keys and a persistent append-only execution ledger;
- action, PR, concurrency, API-rate, retry, and model-cost limits;
- stop conditions for scope drift, stale/incomplete evidence, failed checks, changed base SHA, rate limits, duplicate requests, and unexpected errors.

Any stop condition denies further action. A retry cannot reuse an idempotency key for a different action/result.

## Gateway and credentials

`scripts/execution_controller.py` evaluates an action and produces an auditable execution plan. It does not create a second GitHub client, store credentials, or perform side effects. Routine branch/PR operations remain on the connected GitHub integration; privileged workflow dispatch produces a `workflow.dispatch` Gateway request and requires verified Gateway instance/operation registration. Gateway remains the only privileged credential boundary.

## Audit and replay

`schemas/execution-plan-v1.schema.json` defines preflight plans; `schemas/execution-record-v1.schema.json` and `schemas/execution-ledger-v1.schema.json` define immutable results. Records preserve policy version, actor, repository ID, proposal/evidence links, idempotency key, Gateway request ID, exact source/base/head/merge SHAs, changed paths, CI checks, result, and stop/rollback disposition.

`data/executions/ledger.json` currently contains three immutable `not_executed` records for denied preflights; it contains no executed record. No historical execution is fabricated. Only a reported result can be appended; identical retries are idempotent and conflicting reuse of an idempotency key is rejected.

## Measurement contract preflight

An otherwise policy-authorized action is not executable merely because the policy allows its operation. Every new authorized execution plan must carry at least one measurement contract declared under an active project objective in `data/projects/registry.json`.

Before the controller emits an authorized plan or a Gateway request, it verifies:

- the contract is registered to the exact project and its source resource has an active, explicitly project-specific registry association;
- baseline, target/threshold source, cohort, evaluation window, minimum sample size, confounders, and stop conditions are declared;
- every baseline and threshold evidence ID is present in the plan's input evidence set and resolves in `data/evidence-ledger/ledger.json`;
- the evidence ledger passes its versioned schema and digest checks;
- the evidence is project-specific, not shared/disputed/unattributed, not model-inferred, and the baseline evidence comes from the contract's declared source resource;
- evidence was observed and recorded before the planned action, and the evaluation window starts no earlier than the action time and ends after it.

Missing contracts, unregistered contracts, missing evidence, invalid ledger digests, shared or inferred evidence, source mismatches, and invalid/future measurement windows fail closed. No Gateway request is emitted for a denied plan.

The current `main` registry contains the active owner-declared pilot objective and one action-level `policy-gate-success-rate` measurement contract. Its baseline and threshold evidence IDs resolve in the canonical Evidence Ledger to source-observed, project-specific records from repository ID `1484734686`; the contract declares its cohort, single-sample feasibility baseline, evaluation window, confounders, and stop conditions. That contract's registered window (`2026-12-18T12:17:00Z` through `2026-12-19T12:17:00Z`) has expired and has not been extended. The current canonical Evidence Ledger contains 258 bundles and 55,102 records (2,846 project-specific; 51,662 unattributed; 594 unknown), with digest `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`. The contract does not authorize an action by itself; a current window, matching Decision Record, and exact-SHA preflight are all required.

Historical execution records without measurement contracts remain schema-valid so the outcome evaluator can classify legacy or incomplete executions as inconclusive/not-attributable rather than deleting history.

## Verification

```sh
python3 -m unittest tests.test_autonomy_policy tests.test_execution_controller -v
```

The current implementation provides policy evaluation, bounded plan generation, Gateway request construction, and immutable execution-record handling. The connected agent/Gateway performs the actual external action; this module itself never claims that a plan was executed.

## Automatic post-execution observation

`.github/workflows/execution-outcome-observation.yml` runs when the append-only execution ledger or project registry changes, on a six-hour schedule, and on explicit workflow dispatch. It uses only the current repository's read-only `GITHUB_TOKEN` permissions (`contents`, `issues`, `pull-requests`, and `actions` read).

`scripts/execution_observer.py` validates the execution ledger and project registry, then observes only successful execution records whose repository is the current repository and whose source has an active project-specific attribution. It rechecks immutable repository identity and public visibility, captures bounded repository/issue/PR/commit/workflow-run snapshots, and links post-action commits and workflow runs to the exact recorded head/merge SHA. A pull request is linked only after a direct read confirms its current head SHA equals the execution record's head SHA. Cross-repository records are marked unavailable without attempting to use the repository-scoped token against another repository.

The workflow validates each exported Evidence Bundle, reconciles it with the existing append-only evidence ledger, runs the outcome evaluator, and publishes the observation manifest, bundles, reconciled ledger, and outcome report as a 90-day artifact. Incomplete API coverage remains partial; absence of a matching record is not interpreted as zero or success. CI/workflow success remains an engineering observation only. Without a registered pre-action measurement contract and eligible baseline/target evidence, outcome classification remains inconclusive; the observer cannot authorize or perform a repository write.

The Execution Ledger contains three immutable `not_executed` records and no executed records. Their linked preflight runs are [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423), [#50439791617](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50439791617), and [#50468692205](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50468692205); their reasons were missing contract registration, expired/invalid measurement window, and a Decision Record mismatch at the historical source SHA. The latest full-corpus processing run [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 regression tests. Its report read-back preserved the quarantine for 1,448 ledger records referencing the unavailable source bundle and 1,415 blocked DecisionClaim evidence IDs. The canonical Evidence Ledger on current main contains 258 bundles / 55,102 records; these counts describe different stages and must not be conflated. The latest proposal has no recommended option, while the matching accepted Decision Record selects only read-only evidence gathering. Its registered measurement window has expired. No downstream action, merge SHA, execution-linked post-action observation, or outcome is established; exact-SHA preflight remains mandatory for any future permitted action.


Post-action outcome measurements must carry the exact `execution_id` from the immutable execution record. The evaluator ignores measurements linked to another execution, even when indicator, repository, cohort, and time window otherwise match. Legacy post measurements without an execution ID remain historical evidence but cannot be attributed to a new execution.


## Latest verification — 2026-12-20

This section supersedes the older dated replay and empty-ledger snapshots above.

- Current `main` is `7d3878544838ffa4db4b7a0e1a80a39a61a89470`.
- Canonical Evidence Ledger: 258 bundles / 55,102 records; 2,846 project-specific, 51,662 unattributed, 594 unknown; digest `a8f36e5868d0c009ff834f09f974c439dff6de8a4f70f3c594530f1cb8241891`.
- Full-corpus processing [#50520159473](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50520159473) processed 301 bundles / 61,431 evidence records and passed 328 tests. The report read-back identified 1,448 ledger records referencing the unavailable source bundle and 1,415 blocked DecisionClaim evidence IDs; quarantine remains explicit.
- Latest proposal `f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f` has no recommended option. Matching accepted Decision Record `decision:openstrategist-gather-distinguishing-evidence-2026-12-19` selects only bounded read-only evidence gathering with persistence disabled.
- The registered Measurement Contract window ended at `2026-12-19T12:17:00Z`; no extension is registered. No new collector dispatch is currently authorized.
- Execution Ledger digest `3a233eb07aa966d84fb03c6bcbff949a2714800dde37c3d77fa8aba64e67fdd8` covers three immutable `not_executed` records (preflight runs #50229924423, #50439791617, and #50468692205). There is no executed record, post-action observation, or outcome.
- The self-owned pilot remains open under Issues #70, #71, and #227. Gateway telemetry integration remains open under OpenStrategist #309 and Gateway PR #10368; persistence acceptance remains separately gated under #312. A denied preflight or successful replay is not a live action and does not complete the pilot.


## Gateway-dispatched exact-SHA preflight — Issue #227 (2026-12-17)

The owner-approved governance exception is recorded in production autonomy policy v1.2. The global denied-path patterns remain unchanged. The only exception is the exact path `.github/workflows/execution-controller.yml`, scoped to `pull_request.create`, owner ID `6056661`, and Issue #227. The runtime requires the matching exception ID; sibling workflow files, other policy files, and other actions remain denied. The example policy has no exceptions.

The new workflow is a read-only preflight entry point and is dispatched only by the central Gateway App on protected `main`. It verifies:
- the owner-authored Gateway Inbox Issue and exact request ID, target repository, workflow, ref, and context input;
- the immutable Gateway repository/App pin and the authenticated App dispatch actor;
- immutable OpenStrategist repository identity and current `main` SHA;
- that the proposed source SHA is the exact head of one merged same-repository PR targeting `main`, and that its merge commit is an ancestor of current `main`;
- the active `openstrategist-main-policy-gate` ruleset, exact required `policy-gate` context, latest successful exact-source-head check from the GitHub Actions integration, resolved review threads, non-fast-forward/deletion protections, and absence of ruleset bypass actors;
- the digest-validated Decision Proposal history and exactly one accepted or modified Decision Record for the latest proposal version, assigned to the configured owner, selecting an option present in that proposal before its execution timestamp; a modified selection must include a non-empty modification summary; the plan's evidence IDs and hypothesis IDs must exactly match the proposal's upstream references, and the proposal's upstream ledger digest must equal the currently validated evidence ledger digest;
- exact equality between the accepted proposal's measurement contracts and the contracts supplied to preflight, plus the execution controller's registered project objective, evidence-ledger digest, project attribution, source-observed baseline/target evidence, idempotency, and policy limits.

Only read-only evidence-gathering and falsification-test workflows can be dispatched under an accepted decision. A proposal without a matching accepted Decision Record, an older proposal superseded by a newer one, a changed measurement contract, or an intervention option produces no Gateway request.

The latest proposal recorded in `data/decision-proposals/history.json` is `decision-proposal:sha256:f9b1e9c1ea8c0ded2bef48ae7676ae0262603c9f7f7d5f610e3e449219129b3f` (created 2026-12-19T04:41:00Z) and has no recommended option. It does have a matching accepted Decision Record, `decision:openstrategist-gather-distinguishing-evidence-2026-12-19`, selecting only `gather-distinguishing-evidence`. That decision is limited to the exact allowlisted, bounded, read-only evidence collector with persistence disabled; it does not select a hypothesis for falsification or authorize an intervention. The associated Measurement Contract window ended at `2026-12-19T12:17:00Z` and has not been extended, so no current collector dispatch is authorized.

It publishes a 90-day immutable plan artifact. Execution Plan and Execution Record schema versions are 1.1 and carry `decision_id`; authorized plans and their eventual append-only records preserve the exact accepted Decision Record link, while denied/legacy records may carry null. The `gateway-request.json` envelope is emitted only for an `authorized_pending_execution` plan and binds the exact plan SHA-256 to its downstream Gateway request. A denied plan must have `route=none` and no request artifact. This workflow has no contents, issue, pull-request, or Actions write permission; it cannot dispatch the downstream request or mutate the Execution Ledger.

Gateway follow-through remains tracked in [Gateway Issue #7666](https://github.com/mojtaba-arvin/github-agent-gateway/issues/7666). The artifact consumer and duplicate/replay guard have been merged in Gateway PRs [#7966](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7966) and [#8157](https://github.com/mojtaba-arvin/github-agent-gateway/pull/8157). The remaining acceptance is a valid allowed-plan artifact, exact digest-bound downstream dispatch, terminal-result correlation, and append-only Execution Record persistence through a normal topic-branch PR with exact merged-ledger read-back.

The canonical Execution Ledger contains three immutable `not_executed` records: request `openstrategist-preflight-denied-20261218-04` / run [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423), denied for `measurement_contract_not_registered`; request `openstrategist-denied-preflight-20261219-01` / run [#50439791617](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50439791617), denied for `measurement_contract_window_invalid`; and request `openstrategist-unselected-hypothesis-preflight-20261219-02` / run [#50468692205](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50468692205), denied because the Decision Record did not match the proposal at that historical source SHA. No downstream workflow was dispatched, no merge SHA exists, and no post-action observation or outcome is established. The matching accepted Decision Record now exists, but the associated measurement window expired at `2026-12-19T12:17:00Z`; keep the system fail-closed until a fresh owner-approved window and exact-SHA preflight are present.
