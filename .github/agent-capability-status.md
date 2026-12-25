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

- Latest GH-022 qualification: Gateway request [#15664](https://github.com/mojtaba-arvin/github-agent-gateway/issues/15664), terminal status `ok`, result `GATEWAY_INSTANCE_QUALIFIED`; execution run [#51760091201](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/51760091201).
- The attestation digest is `ffa5302d9c1c93be12f3f2f47549a1927df7ca23f822aa59aff6a973720a9dee`. It binds target repository ID `1484734686`, public visibility, configured Gateway source pin `3a4c433942f0f35d253efb3114a7ec351d3f075b`, Skill version `0.2.0`, capability-catalog/routing/Skill digests, App ID, installation ID, and the verified permission set. This qualification does not assert a separate runtime SHA; request execution records identify the runtime SHA used by the queue.
- Verified installation permissions: `actions:write`, `administration:read`, `contents:write`, `issues:read`, `metadata:read`, and `pull_requests:read`.
- GH-001 workflow dispatch is permission-qualified, but not unrestricted: OpenStrategist's Gateway preflight requires an exact proposal/Decision Record/measurement-contract-bound `execution_context_json`, current source/base SHA, evidence IDs, hypotheses, and request correlation. Only the exact read-only processing or collector workflows and their bounded inputs are admitted.
- The attestation proves this exact qualification at that time. Each privileged request still requires its own live actor, target, operation, permission, and state preflight.
- No repository-specific PAT or App private key is required or permitted for ordinary contribution work. Credential values are never stored here.

## Task-v1 boundary

- Target-local task-v1 remains limited to `inspect`, `test`, and `build`, with `contents: read` and no secrets.
- Task-v1 is not a privileged repository-administration path and cannot delete refs, alter rulesets, or dispatch arbitrary workflows.
- Record exact target SHA, request ID, workflow run ID, terminal conclusion, and result read-back for each operational verification.

## Pinned Gateway operation contract

The configured Skill at SHA `3a4c433942f0f35d253efb3114a7ec351d3f075b` documents the following operation boundaries:

- **GH-005 — guarded branch deletion:** `rest.refs.delete` requires `contents:write`, `administration:read`, `pull_requests:read`, `issues:read`, and `actions:read`. It requires `ref: "heads/<branch>"`, exact target-branch and default-branch SHA preconditions, explicit `DELETE` or `DISCARD` disposition, lifecycle evidence, linked-Issue/open-PR/active-workflow preflight, and post-delete absence read-back. The GitHub delete-ref endpoint has no atomic compare-and-delete; SHA checks are preconditions, not an atomic server-side guard. Preserve unique content with a verified archive tag or replacement PR before deletion. For this exact owner/target pair, the live Gateway owner-standing policy permits single-ref `rest.refs.delete`; no multi-ref batch authorization is required for separate single-ref requests. Never use a direct API/PAT fallback or weaken protections.
- **GH-007 — annotated Git tag lifecycle:** `rest.tags.create` creates an annotated tag at the exact requested commit SHA, refuses replacement of an existing tag, and reads the tag ref/object back. Ordinary non-`v` archive tags use `contents:write`; `v*` tags additionally require `administration:write` where tag protection demands it. Never add bypass actors or weaken tag protection.
- **GH-001 — workflow dispatch:** the live GH-022 attestation confirms `actions:write`, so `workflow.dispatch` is permission-qualified. OpenStrategist adds a stricter operation-specific preflight: the only admitted target workflows are `.github/workflows/openstrategist-evidence-processing.yml` with `process_repository_corpus=true`, `persist_ledger=false`, `persist_decision_proposals=false`, or `.github/workflows/collect-github-evidence.yml` with the exact collector mapping and a bounded page limit. Both require a valid `execution_context_json` bound to the current proposal, project, measurement contracts, evidence/hypotheses, exact source/base SHA, and Gateway request ID. This is not arbitrary workflow dispatch.
- **Cross-repository evidence collection:** use the Gateway-owned `.github/workflows/openstrategist-evidence-ingestion.yml` workflow, not the OpenStrategist repo-scoped `GITHUB_TOKEN` collector. It mints per-repository App `contents:read` tokens, accepts at most five exact repository IDs per run, limits collection to one page per endpoint, and enforces the 120-request hourly budget. Exact bundle persistence is a separate Gateway `.github/workflows/openstrategist-evidence-persistence.yml` run that opens a normal PR to OpenStrategist; no direct ledger write is permitted.
- **Execution outcome consumption:** after a valid exact-SHA preflight artifact exists, use Gateway `.github/workflows/openstrategist-execution-consumer.yml` with the exact preflight run ID and request ID. It verifies the owner-authored Gateway request, consumes the exact artifact, and persists the execution outcome through the target App token.

## GH-005 multi-ref batch authorization

A multi-ref cleanup is not a bulk-delete operation. Create one Gateway Issue using the exact `gateway-authorization:v1` marker and a single JSON record bound to the exact target repository, default branch, full `expected_default_branch_sha`, and 2–100 unique refs. Each ref entry contains exactly `ref`, `expected_sha`, and `disposition` (`DELETE` or `DISCARD`). The record must set `non_atomic_sha_preflight_acknowledged: true`.

The authorization Issue must be closed before child requests and authored by the same trusted actor as each child request. Compute SHA-256 over the exact UTF-8 Issue body, including marker and newline; do not normalize or reserialize it. Every separate `rest.refs.delete` child must include all three fields: `batch_authorization_issue_number`, `batch_authorization_sha256`, and `batch_authorization_default_branch`. Its ordinary GH-005 fields must still carry the exact ref, branch SHA, default-branch SHA, disposition, evidence string, and confirmations. The queue independently verifies the closed Issue, actor, body digest, repository, default branch/SHA, non-atomic acknowledgement, and exact ref/SHA/disposition membership before dispatch. Each child then repeats the live preflight and post-delete absence read-back. A stale SHA or changed scope requires fresh authorization; no child inherits a sibling's authorization.
