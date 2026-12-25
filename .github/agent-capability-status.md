# OpenStrategist GitHub automation status

This file records target-specific governance and operational evidence. The canonical Gateway capability contract is maintained in [agent-capabilities.md](agent-capabilities.md) from the immutable Gateway source pin in [agent-gateway.json](agent-gateway.json) and [agent-gateway-skill.json](agent-gateway-skill.json).

## Repository contribution governance

- Human task branches reference a real Issue and follow the exact naming and commit-message rules in [branch-and-commit-policy.md](../docs/governance/branch-and-commit-policy.md).
- Changes enter the protected `main` branch through normal pull requests.
- The active `openstrategist-main-policy-gate` ruleset (ID `28818114`) requires a pull request, zero approvals, resolved review threads, non-fast-forward protection, deletion protection, and the exact `policy-gate` status context. Its bypass-actor list is empty.
- The exact PR head must pass branch-name, commit-message, policy-test, and aggregate policy-gate checks. Historical run success is not evidence for a later head SHA.
- Classic branch-protection details were not readable through the connected integration; this does not establish that classic protection is absent.

## Configured Gateway consumer contract

- Gateway repository: `mojtaba-arvin/github-agent-gateway` (public), repository ID `1485549376`.
- Configured immutable Gateway source pin: `3a4c433942f0f35d253efb3114a7ec351d3f075b`.
- Configured Gateway Skill version: `0.2.0`; canonical Skill path: `skills/github-agent-gateway/SKILL.md`.
- Gateway App ID: `6081322`; target installation ID: `189590100`.
- The All-repositories installation and OpenStrategist inclusion were verified during the recorded GH-022 qualification; this is installation-scope evidence, not an expansion of the verified permission set.
- These values match `.github/agent-gateway.json` and `.github/agent-gateway-skill.json`. This consumer pin is not silently advanced by a newer live runtime.

## Live Gateway qualification evidence

- Latest recorded GH-022 qualification: Gateway request [#13885](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13885), terminal status `ok`, result `GATEWAY_INSTANCE_QUALIFIED`.
- Qualified execution runtime SHA: `0e77ebccd7f6931d67aa3280227991537551d89d`; its `VERSION` file is `0.3.7`. This runtime SHA/version is reported separately from the configured consumer pin above.
- The qualification attestation binds the target repository ID `1484734686`, public visibility, configured Gateway source SHA, Skill version, capability-catalog digest, routing-document digest, Skill digest, App ID, installation ID, and verified permission set.
- Verified installation permissions: `actions:read`, `administration:read`, `contents:write`, `issues:read`, `metadata:read`, and `pull_requests:read`.
- The attestation proves this exact qualification at that time. It is not blanket authorization for later mutations; each privileged request still requires its own live actor, target, operation, permission, and state preflight.
- No repository-specific PAT or App private key is required or permitted for ordinary contribution work. Credential values are never stored here.

## Task-v1 boundary

- Target-local task-v1 remains limited to `inspect`, `test`, and `build`, with `contents: read` and no secrets.
- Task-v1 is not a privileged repository-administration path and cannot delete refs, alter rulesets, or dispatch arbitrary workflows.
- Record exact target SHA, request ID, workflow run ID, terminal conclusion, and result read-back for each operational verification.

## Pinned Gateway operation contract

The configured Skill at SHA `3a4c433942f0f35d253efb3114a7ec351d3f075b` documents the following operation boundaries:

- **GH-005 — guarded branch deletion:** `rest.refs.delete` requires `contents:write`, `administration:read`, `pull_requests:read`, `issues:read`, and `actions:read`. It requires exact target-branch and default-branch SHA preconditions, explicit `DELETE` or `DISCARD` disposition, lifecycle evidence, linked-Issue/open-PR/active-workflow preflight, and post-delete absence read-back. The GitHub delete-ref endpoint has no atomic compare-and-delete; SHA checks are preconditions, not an atomic server-side guard. Preserve unique content with a verified archive tag or replacement PR before deletion. Never use a direct API/PAT fallback or weaken protections.
- **GH-007 — annotated Git tag lifecycle:** `rest.tags.create` creates an annotated tag at the exact requested commit SHA, refuses replacement of an existing tag, and reads the tag ref/object back. Ordinary non-`v` archive tags use `contents:write`; `v*` tags additionally require `administration:write` where tag protection demands it. Never add bypass actors or weaken tag protection.
- **GH-001 — workflow dispatch:** the pinned Skill documents `workflow.dispatch` as requiring `actions:write`, a registered workflow allowlist, typed inputs, and exact run correlation. The qualified installation currently has only `actions:read`; therefore live workflow dispatch is not qualified by the current permission attestation. Do not rely on the stale reserved-input supplement from the older `55ec64...` source revision.

## GH-005 multi-ref batch authorization

A multi-ref cleanup is not a bulk-delete operation. Create one Gateway Issue using the exact `gateway-authorization:v1` marker and a single JSON record bound to the exact target repository, default branch, full `expected_default_branch_sha`, and 2–100 unique refs. Each ref entry contains exactly `ref`, `expected_sha`, and `disposition` (`DELETE` or `DISCARD`). The record must set `non_atomic_sha_preflight_acknowledged: true`.

The authorization Issue must be closed before child requests and authored by the same trusted actor as each child request. Compute SHA-256 over the exact UTF-8 Issue body, including marker and newline; do not normalize or reserialize it. Every separate `rest.refs.delete` child must include all three fields: `batch_authorization_issue_number`, `batch_authorization_sha256`, and `batch_authorization_default_branch`. Its ordinary GH-005 fields must still carry the exact ref, branch SHA, default-branch SHA, disposition, evidence string, and confirmations. The queue independently verifies the closed Issue, actor, body digest, repository, default branch/SHA, non-atomic acknowledgement, and exact ref/SHA/disposition membership before dispatch. Each child then repeats the live preflight and post-delete absence read-back. A stale SHA or changed scope requires fresh authorization; no child inherits a sibling's authorization.
