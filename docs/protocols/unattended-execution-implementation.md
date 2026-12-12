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

There is no per-action approval for actions already pre-authorized by this policy. The Decision Proposal itself is not execution permission; the policy evaluator is the authority boundary.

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

The current OpenStrategist project registry has no active objective or measurement contract, and the evidence ledger has no records. Consequently, the current pilot is intentionally non-executable until an explicit, evidence-backed objective, baseline, target source, and evaluation window are registered. No baseline or target is inferred from CI success.

Historical execution records without measurement contracts remain schema-valid so the outcome evaluator can classify legacy or incomplete executions as inconclusive/not-attributable rather than deleting history.

## Verification

```sh
python3 -m unittest tests.test_autonomy_policy tests.test_execution_controller -v
```

The current implementation provides policy evaluation, bounded plan generation, Gateway request construction, and immutable execution-record handling. The connected agent/Gateway performs the actual external action; this module itself never claims that a plan was executed.
