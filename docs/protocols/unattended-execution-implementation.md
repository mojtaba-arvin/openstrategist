# Policy-driven unattended repository execution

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

`data/executions/ledger.json` starts empty. No historical execution is fabricated. Only a reported result can be appended; identical retries are idempotent and conflicting reuse of an idempotency key is rejected.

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

The current `main` registry contains the active owner-declared pilot objective and one action-level `policy-gate-success-rate` measurement contract. Its baseline and threshold evidence IDs resolve in the canonical Evidence Ledger to source-observed, project-specific records from repository ID `1484734686`; the contract declares its cohort, single-sample feasibility baseline, evaluation window, confounders, and stop conditions. The persisted ledger contains 48 bundles and 16,406 records (567 project-specific; 15,839 unattributed), with digest `5612a7d7d4b82b77a9da325c7c3039b269f80071d7373c4c65dafd5da765f680`. This clears the earlier missing-contract/empty-ledger gate, but it does not authorize an action by itself: a current NBA proposal and exact-SHA preflight must still accept the selected action.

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

The current Execution Ledger still has no executed records. The scheduled observer run [#49238722254](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49238722254) completed successfully on the earlier `main` snapshot at `0bc2987a6dbee727192592dbdd6eb6c3788d90e9` and published artifact `execution-outcomes-49238722254`; this verifies only the empty-state observer path. The fresh full-corpus replay [#49253181872](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49253181872) then completed on `main` SHA `8bb0da72a4cf89f11db81c10c7d4bc22d88dab91`, processed all 48 bundles / 16,406 records, and passed 216 regression tests. It produced 27 PRA assessments, 80/80 traceable reconstructed DecisionClaims, no defensible SBD hypothesis, and an NBA recommendation to gather objective-linked evidence rather than intervene. The sole historical bottleneck signal was rejected because its reversibility value `easy` is outside the protocol enum; it is also stale and must not be reused. PR [#162](https://github.com/mojtaba-arvin/openstrategist/pull/162) fixes the separately observed NBA owner-propagation mismatch. The next product step is a valid current project-specific symptom observation with an alternative explanation and falsification test; exact-SHA preflight remains mandatory for any later action.


Post-action outcome measurements must carry the exact `execution_id` from the immutable execution record. The evaluator ignores measurements linked to another execution, even when indicator, repository, cohort, and time window otherwise match. Legacy post measurements without an execution ID remain historical evidence but cannot be attributed to a new execution.


## Latest verification — 2026-12-14

This section supersedes the earlier replay/run summary above where the figures or run references differ.

- The latest full-corpus replay is [run #49257614571](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49257614571), successful on source SHA `e86aefabb6d7cf5c337446b77213fc5d5b8a6636`. It passed 218 tests and processed 48 bundles / 16,406 evidence records, producing 20 source candidates, 27 PRA assessments, and 80/80 traceable DecisionClaims. It produced no defensible SBD hypothesis; NBA recommended `gather-objective-linked-evidence` rather than an intervention.
- Current `main` is `495af60530218737b73a947f21def389eb901733`, descended from that replayed code SHA through documentation-only PRs #163 and #164. The replay is therefore the latest code-equivalent verification, but it is not represented as a workflow run on the exact current `main` SHA.
- Scheduled observer [run #49238722254](https://github.com/mojtaba-arvin/openstrategist/actions/runs/49238722254) succeeded on its earlier source snapshot and published `execution-outcomes-49238722254`. Direct inspection of the artifact shows `execution_records_seen: 0`, no observations, `execution_records_evaluated: 0`, and no outcomes. This verifies the empty-ledger observer path only.
- Current `data/executions/ledger.json` contains one immutable `not_executed` record for Gateway request `openstrategist-preflight-denied-20261218-04`, linked to preflight run [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423). The plan was denied with `measurement_contract_not_registered`; no downstream workflow was dispatched, no merge SHA exists, and no post-action observation is established. The registry has one source-backed `policy-gate-success-rate` contract with baseline/threshold evidence and declared owners, but that contract is not an execution record and does not by itself authorize an action. The current latest proposal has no recommended option or matching accepted Decision Record. The actionable gate is a current owner-approved decision for the latest proposal, followed by an allowed exact-SHA policy preflight.
- The current gate is not a CI or observer defect: OpenStrategist still needs a valid, current, project-specific symptom observation with an alternative explanation and falsification test before SBD can support an intervention. No symptom, action, execution, or outcome is inferred from repository activity. Exact-SHA policy preflight remains mandatory before any permitted action.

The policy-driven execution implementation gate (#69) is closed. The live pilot and outcome loop remain open under Issues #70 and #227, coordinated by Gateway Issue #7666. A denied preflight or a successful replay is not a live action and does not complete Phase 7.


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

The latest proposal currently recorded in `data/decision-proposals/history.json` is `decision-proposal:sha256:2ce7438d6d3aa0171b94616c877468ddc51fbf77ddbd63cb4f40320ba25fdc9d` (created 2026-12-18T06:19:50Z). It has no recommended option and no matching accepted Decision Record. The modified owner Decision Record for proposal `decision-proposal:sha256:34175621f24977f54ad19ce9bc5b4269837b296da303af94c1781995b808356d` is tied to the preceding proposal and is not transferable. The preflight therefore remains fail-closed; do not synthesize an owner selection.

It publishes a 90-day immutable plan artifact. Execution Plan and Execution Record schema versions are 1.1 and carry `decision_id`; authorized plans and their eventual append-only records preserve the exact accepted Decision Record link, while denied/legacy records may carry null. The `gateway-request.json` envelope is emitted only for an `authorized_pending_execution` plan and binds the exact plan SHA-256 to its downstream Gateway request. A denied plan must have `route=none` and no request artifact. This workflow has no contents, issue, pull-request, or Actions write permission; it cannot dispatch the downstream request or mutate the Execution Ledger.

Gateway follow-through remains tracked in [Gateway Issue #7666](https://github.com/mojtaba-arvin/github-agent-gateway/issues/7666). The artifact consumer and duplicate/replay guard have been merged in Gateway PRs [#7966](https://github.com/mojtaba-arvin/github-agent-gateway/pull/7966) and [#8157](https://github.com/mojtaba-arvin/github-agent-gateway/pull/8157). The remaining acceptance is a valid allowed-plan artifact, exact digest-bound downstream dispatch, terminal-result correlation, and append-only Execution Record persistence through a normal topic-branch PR with exact merged-ledger read-back.

The canonical Execution Ledger is no longer empty. It contains one immutable `not_executed` record for request `openstrategist-preflight-denied-20261218-04`, linked to preflight run [#50229924423](https://github.com/mojtaba-arvin/openstrategist/actions/runs/50229924423). The plan was denied with `measurement_contract_not_registered`; no downstream workflow was dispatched, no merge SHA exists, and no post-action observation or outcome is established. The current registered evaluation window is `2026-12-18T12:17:00Z` through `2026-12-19T12:17:00Z` (at the 09:17Z read-back it had not yet started). Its presence does not substitute for a current accepted Decision Record or an allowed plan. Keep the system fail-closed until both conditions are met.
