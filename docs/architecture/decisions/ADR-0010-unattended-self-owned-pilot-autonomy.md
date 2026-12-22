# ADR-0010: Bounded unattended autonomy for the self-owned repository pilot

- Status: Accepted for the self-owned repository pilot.
- Date: 2026-12-10
- Supersedes: The read-only execution boundary in ADR-0007 for this pilot only.

## Context

The initial product contract in ADR-0007 keeps analysis read-only and requires human commitment and separate execution authorization. The owner has now explicitly requested an unattended validation phase over their own repositories, with no human triage or per-run approval. The pilot must test whether OpenStrategist can discover evidence, assess repository reality, diagnose bottlenecks, select bounded engineering actions, and progress safe work automatically.

Unattended operation does not imply unrestricted authority. The system needs a versioned policy that can be evaluated before every action, with verified owner scope, operation allowlists, unconditional denials, execution budgets, stop conditions, and an audit envelope.

## Decision

1. **No per-run human approval:** collection, validation, assessment, hypothesis generation, decision-artifact creation, and policy-authorized branch/PR work may proceed unattended.
2. **One-time policy boundary:** a cycle runs only when a valid enabled policy exists. Missing, invalid, stale, or contradictory policy fails closed.
3. **Owner proof:** the authenticated actor ID, repository owner ID, and configured owner identity must match. Repository IDs are immutable scope keys; names are display locators only.
4. **Repository scope:** the pilot initially includes public, non-archived repositories owned by the configured account. Private/internal repositories and archived repositories are excluded until explicitly enabled in policy. A denylist always wins.
5. **Bounded writes:** only issue-linked topic branches, non-force updates to those branches, and same-repository pull requests targeting the default branch are eligible. No direct default-branch write is allowed.
6. **Merge default-deny:** merge is disabled in the initial policy. A later policy may enable normal PR merge only when protection is independently verified, all required checks succeed, review threads are resolved, the PR is mergeable, and no admin override is used.
7. **Unconditional denials:** force-push, branch/repository deletion, governance bypass, CI weakening, secret access, releases, deployments, billing, and external writes remain denied.
8. **Budgets and stop conditions:** action, change, PR, concurrency, API-rate, and model-cost limits are enforced. Ownership uncertainty, scope drift, stale/incomplete evidence, failed checks, unverified protection, budget exhaustion, and unexpected errors stop the affected work.
9. **Decision semantics:** an automated decision artifact records a machine-selected, policy-bounded next action. It is not a human Decision Record, strategic commitment, or evidence of user/customer value. Non-response is never treated as consent.
10. **Audit:** each decision/action records policy ID/version, actor, immutable repository ID, input evidence IDs, action, timestamp, result, and stop/rollback status.
11. **Credential boundary:** the existing GitHub Agent Gateway remains the only privileged GitHub credential/control plane. OpenStrategist does not receive Gateway private keys or installation tokens and does not create a second Gateway.

ADR-0007 continues to govern general product behavior and any scope outside this explicitly configured pilot. The pilot does not authorize external repositories, customer data, financial systems, releases, deployments, or unrestricted strategic commitment.

## Consequences

- The policy schema and evaluator are deterministic, testable, and fail closed.
- The example policy enables unattended public-repository observation and branch/PR creation but excludes private repositories, paid model usage, and merging.
- The portfolio discovery implementation must prove owner identity and apply this policy before enqueueing collection.
- Later execution work must use Gateway operations and existing repository protections; a policy allow decision is necessary but not sufficient if Gateway or repository governance rejects the action.
- A successful PR or CI run proves engineering execution only, not product-market fit, customer value, adoption, revenue, or strategic success.

## Validation

- JSON Schema Draft 2020-12 validation of the example policy.
- Positive and negative unit tests for owner proof, visibility, denylist, operation allowlist, limits, branch/PR boundaries, merge gates, and audit records.
- Workflow-level tests must prove policy evaluation occurs before any Gateway write dispatch.


## Superseding amendment — 2026-12-23 (Issue #344)

The production policy and conservative example are distinct artifacts. The production policy already enabled normal governed pull-request merge in schema v1.2; the example policy intentionally remained merge-disabled. This amendment does not add merge authority or change the verified-main protection contract.

The owner has explicitly approved a narrow extension for terminal branch cleanup. The proposed schema v1.3 policy allows `branch.delete` only through the configured central Gateway's registered GH-005 / `rest.refs.delete` operation. Every request must bind the exact target ref SHA and current default-branch SHA, prove the target is not the default branch, confirm no linked Issue work or open PR/active workflow references remain, and select an explicit lifecycle disposition. `DELETE` requires proof that unique content is preserved; `DISCARD` requires explicit unique-content-discard confirmation. Gateway must independently revalidate the request and verify ref absence after deletion.

The migration exception is limited to the exact production policy file and Issue #344, for branch update and normal PR creation only while that Issue remains open. It does not permit direct `main` writes, ruleset bypass, administrator merge, force-push, workflow modification, or general `policies/**` access. The exception is retained as an auditable record and becomes unusable when Issue #344 closes.

All other denials remain in force, including repository deletion, direct default-branch writes, governance bypass, CI weakening, secrets, releases, deployments, billing, and external writes. Live deletion remains contingent on a fresh exact-SHA Gateway qualification and per-ref lifecycle evidence; policy allowance alone is not execution evidence.
