# OpenStrategist GitHub automation status

This file records target-specific governance and operational evidence. The canonical Gateway capability contract is maintained in [agent-capabilities.md](agent-capabilities.md) from the immutable Gateway source pin in [agent-gateway.json](agent-gateway.json) and [agent-gateway-skill.json](agent-gateway-skill.json).

## Repository contribution governance

- Human task branches reference a real Issue and follow the exact naming and commit-message rules in [branch-and-commit-policy.md](../docs/governance/branch-and-commit-policy.md).
- Changes enter the protected `main` branch through normal pull requests.
- The active `openstrategist-main-policy-gate` ruleset (ID `28818114`) requires a pull request, zero approvals, resolved review threads, non-fast-forward protection, deletion protection, and the exact `policy-gate` status context. Its bypass-actor list is empty.
- The exact PR head must pass branch-name, commit-message, policy-test, and aggregate policy-gate checks. Historical run success is not evidence for a later head SHA.
- Classic branch-protection details were not readable through the connected integration; this does not establish that classic protection is absent.

## Central Gateway App qualification

- Gateway repository: `mojtaba-arvin/github-agent-gateway` (public).
- Gateway App ID: `6081322`.
- The App's All-repositories installation and OpenStrategist inclusion were verified through GH-022.
- Protected Gateway workflow qualification previously verified private-key availability within the Gateway's protected secret store, live installation-token minting, and permission scoping. These are separate from the ChatGPT GitHub integration's credentials.
- No repository-specific PAT or App private key is required or permitted for ordinary contribution work.
- Requalify the exact operation, target installation, actor trust, and minimum permissions before every privileged Gateway request; a historical GH-022 qualification is not blanket authorization for future mutations.

## Task-v1 boundary

- Target-local task-v1 remains limited to `inspect`, `test`, and `build`, with `contents: read` and no secrets.
- Task-v1 is not a privileged repository-administration path and cannot delete refs, alter rulesets, or dispatch arbitrary workflows.
- Record exact target SHA, request ID, workflow run ID, terminal conclusion, and result read-back for each operational verification.

## GH-001 workflow-dispatch caller boundary

The live Gateway `0.1.0-rc.5` contract reserves the following target workflow-dispatch inputs when their corresponding selectors are configured:

- `gateway_request_id`
- `gateway_source_issue_number`
- `gateway_requester_id`
- `gateway_requester_login`

The caller supplies the input-name selectors (`request_id_input`, `source_issue_number_input`, `actor_id_input`, and `actor_login_input`) and ordinary typed workflow inputs. The caller must not include any Gateway-injected reserved input name in `params.inputs`. The Gateway re-fetches the authenticated source Issue and actor context, injects these reserved values, and rejects caller collisions. The source-Issue/actor selector trio must be supplied together and must use distinct input names. Dispatch acceptance still requires exact target workflow-run correlation and terminal read-back before it can be reported as success.

This target-specific supplement is based on the pinned Gateway Skill, capability catalog, and `gateway/api_contract.py` at `55ec64eb37f031fd6a5fc92a323f0931fbf69e80`; the canonical installed catalog remains byte-for-byte identical to its pinned template.

## GH-005 multi-ref batch authorization

A multi-ref cleanup is not a bulk-delete operation. Create one Gateway Issue using the exact `gateway-authorization:v1` marker and a single JSON record bound to the exact target repository, default branch, full `expected_default_branch_sha`, and 2–100 unique refs. Each ref entry contains exactly `ref`, `expected_sha`, and `disposition` (`DELETE` or `DISCARD`). The record must set `non_atomic_sha_preflight_acknowledged: true`.

The authorization Issue must be closed before child requests and authored by the same trusted actor as each child request. Compute SHA-256 over the exact UTF-8 Issue body, including marker and newline; do not normalize or reserialize it. Every separate `rest.refs.delete` child must include all three fields: `batch_authorization_issue_number`, `batch_authorization_sha256`, and `batch_authorization_default_branch`. Its ordinary GH-005 fields must still carry the exact ref, branch SHA, default-branch SHA, disposition, evidence string, and confirmations. The queue independently verifies the closed Issue, actor, body digest, repository, default branch/SHA, non-atomic acknowledgement, and exact ref/SHA/disposition membership before dispatch. Each child then repeats the live preflight and post-delete absence read-back. A stale SHA or changed scope requires fresh authorization; no child inherits a sibling's authorization.

Single-ref deletion may omit the batch fields. Do not describe a single-ref request as batch-authorized.
