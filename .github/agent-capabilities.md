# Agent GitHub automation capabilities

OpenStrategist uses the central GitHub App installation-token provider for trusted cross-repository automation. Ordinary contribution work does not require a repository-specific credential.

## Repository-specific contribution rules

- Read [Branch and commit policy](../docs/governance/branch-and-commit-policy.md) before creating branches or commits.
- Human task branches must reference a real Issue and match the exact documented branch regex. Use the Issue number in the branch name.
- Use the documented commit subject grammar and run:
  ```sh
  python3 scripts/policy.py branch "$(git branch --show-current)"
  python3 scripts/policy.py commit "$(git log -1 --pretty=%B)"
  python3 -m unittest discover -s tests -v
  ```
- The `repository-policy.yml` workflow runs on `pull_request`, uses read-only `contents` and `pull-requests` permissions, validates the branch name and every PR commit message, and runs the policy tests through aggregate `policy-gate`.
- The active repository ruleset `openstrategist-main-policy-gate` (ID `28818114`) targets `refs/heads/main` and requires the exact `policy-gate` status context. It requires a PR with zero approvals, review-thread resolution, non-fast-forward protection, and deletion protection. Its bypass-actor list is empty.
- The exact PR #4 head `a70853b355f7a0fd1d5c3121df73a34914c59c18` emitted a successful Repository policy run (run `47612201579`). This is evidence for that PR head only; always verify the exact current PR head.
- Classic branch-protection details were not readable through the current integration. Do not infer their absence from that API limitation.
- No trusted agent-runner workflow is configured. The PR validation workflow must not receive the GitHub App private key or installation token.

## Central GitHub App provider

The Gateway GitHub App ID `6081322` has an **All repositories** installation for `mojtaba-arvin`. GH-022 confirmed that OpenStrategist is included and verified the requested permission scopes through protected App-backed qualification. This does not imply runtime injection into an OpenStrategist agent runner.

The protected Gateway workflow is the only runtime that receives the Gateway App private key and mints short-lived installation tokens. It validates the exact repository installation and scopes each token to the requested repository and minimum permissions. OpenStrategist workflows receive evidence and sanitized results only; they never receive the Gateway private key or source tokens.

The Gateway execution plane:
- Verifies the exact target repository is included in the App installation before minting a token.
- Mints short-lived, least-privilege installation tokens for the requested operation.
- Keeps private keys and tokens inside protected Gateway workflows and out of Issues, artifacts, and logs.
- Redacts credential-bearing errors and never prints credentials.

### Runtime state must be reported separately

- `APP_REGISTERED`: the GitHub App exists.
- `APP_INSTALLED`: the App is installed on the intended owner.
- `INSTALLATION_SCOPE_ALL_REPOSITORIES`: installation selection is All repositories.
- `PRIVATE_KEY_AVAILABLE_TO_TRUSTED_PROVIDER`: the private key is injected into an approved runtime.
- `TOKEN_MINTED`: a real installation token was minted successfully.
- `TOKEN_PERMISSION_SCOPE`: the minted token has only the requested repository and permission scope.
- `RUNTIME_INJECTED`: the intended agent runtime actually receives the provider capability.

App installation does not imply private-key availability, token minting, or runtime injection. The active ChatGPT GitHub integration is a separate credential path and must not be described as the owner's GitHub App.

## Credential selection and security

1. Prefer the active GitHub integration or a narrowly scoped workflow `GITHUB_TOKEN` for operations they can perform.
2. Use the central App provider only inside a trusted runtime and only for authorized operations requiring its permissions.
3. Do not add a PAT or App private key to repository Actions secrets by default. Do not create or depend on `REPO_AUTOMATION_TOKEN` for new bootstraps.
4. Never expose an App private key, JWT, installation token, or authorization header in source, shell history, arguments, logs, artifacts, comments, telemetry, crash reports, or chat.
5. Never expose credentials to fork PRs, unreviewed external contributions, or jobs executing PR-controlled code. Do not use `pull_request_target` with an untrusted checkout.
6. Never use credentials to bypass rulesets, branch protection, required checks, reviews, environment approvals, or release policy. Never force-push or admin-merge.
7. If the central provider is not injected, continue with the active integration where possible and report the exact blocked capability. Do not ask the owner to paste a private key or token into chat or a normal terminal prompt.

## Current repository status

- GitHub App registration and All-repositories installation: verified for OpenStrategist through GH-022.
- Private-key availability to the protected Gateway workflow: verified by successful App-backed qualification.
- Live installation-token minting and permission scope: verified for OpenStrategist through GH-022; exact permissions are checked per operation.
- Runtime injection into an OpenStrategist agent runner: not configured or verified.
- No repository-specific PAT secret is required for ordinary contribution work.

<!-- github-agent-gateway:required-operation-routing:start -->
## Required operation routing — do not stop at Connector capability gaps

### Canonical Gateway lifecycle Skill

For an existing Gateway installation, first read `.github/agent-gateway-skill.json`. Resolve the configured source repository through the exact `repository_config` and `repository_field` in that lock; resolve the pin through `source.ref_field`, then load `source.path` at the exact immutable `source.ref`. Confirm that `source.ref` equals `.github/agent-gateway.json`'s `gateway_ref`, and that the lock's `version` matches `VERSION` at that same source commit. Never load a floating branch/tag or silently substitute a local copy. A missing lock is expected during first-time INSTALL: use only the already-loaded, immutable, qualified Skill source and the operator-selected Gateway repository, then create the lock in the installation PR. Never infer or silently default the source repository. If an existing lock, configured repository, or pin is inconsistent, report the exact audit state and do not perform an upgrade until source qualification succeeds.

This section is an installed consumer instruction. Follow it even when the canonical Gateway Skill is not loaded in the current conversation.

**Choose the execution path from the requested operation's meaning, not from the list of direct GitHub Connector actions.** A missing direct action for a privileged operation is a reason to use the central Gateway, not a reason to abandon the task or improvise a raw API/CLI mutation.

### Routing decision

1. Classify the requested action before checking tool availability:
   - Routine collaboration and ordinary reads (read files, inspect Issues/PRs, create/comment on Issues/PRs, apply an existing Issue label) may use the connected GitHub integration when supported and authorized.
   - Privileged repository administration (delete a branch/ref, change repository metadata/template flag, manage rulesets or milestones, manage Environments, dispatch an allowlisted workflow, or another operation in the Gateway catalog) must be evaluated against the central Gateway catalog first.
   - Repository-local inspect/test/build execution uses task-v1 only.
2. For a privileged operation, read `.github/agent-gateway.json`. Its `gateway_repository` is the operator-selected Gateway Issue Inbox. Do not infer it from the target owner, the current repository, a prior unrelated conversation, or the upstream author's repository. If it is null/missing/invalid, stop before any Inbox write and ask the operator for the exact `OWNER/REPOSITORY`; do not silently fall back to upstream.
3. Inspect the configured Gateway's live `docs/product/capabilities.md` and `gateway/api_contract.py`. If the exact operation is registered, continue through Gateway even when the active direct Connector does not expose a matching delete/admin action. Do not invent a direct tool name or report that the operation is impossible solely because the Connector lacks it.
4. Before creating an Issue, use the authenticated GitHub integration to read actual metadata and `visibility` for both the configured Gateway and exact target. A public Gateway may receive only a positively verified public target. For private/internal/unknown targets, do not disclose the target identifier, ref, SHA, or payload in a public Inbox. Use an authorized private Gateway if configured; otherwise stop with the precise privacy blocker. Never rely on post-submission redaction.
5. Confirm the target is included in the Gateway App installation, the current GitHub actor is trusted by that Gateway, and the App has the exact minimum permissions for the operation. Missing grants or unknown state fail closed; never broaden permissions or bypass target protections.
6. Create exactly one Issue in the configured Gateway repository using `gateway-request:v1`, the exact registered operation and parameters, and a unique request ID. Do not put credentials or actor identity in the body.
7. Read the same Issue until its `gateway-result:v1` comment contains the same request ID and a terminal result. A preview, dispatch, or queued workflow is not success. Do not create a duplicate request while the original outcome is pending or ambiguous.
8. Independently perform target read-back by reading the target resource after a mutation when supported. For workflow dispatch, correlate the exact target run and verify its terminal conclusion. Report the exact result and any remaining race/verification limitation.

If the exact operation is not in the live Gateway registry, state the missing capability precisely. Do not substitute a direct connector/API/CLI mutation unless the user explicitly authorizes that fallback or Gateway is ineligible and the operation is not required to pass through Gateway.

### Task-v1 is not the privileged Gateway

The installed target-local task-v1 workflow is limited to `inspect`, `test`, and `build`, with `contents: read` and no secrets. It cannot delete refs or perform repository administration. Never try to extend it for privileged operations.

The Gateway Issue Inbox is not a native ChatGPT tool or MCP endpoint. ChatGPT uses the authenticated GitHub integration to create/read Issues in the configured Gateway repository. If that integration cannot access the configured Inbox, report that exact transport blocker; do not claim the Gateway was invoked.


### GH-022 — Gateway instance qualification

- **Operation:** `gateway.instance.qualify` over Gateway Protocol v1.
- **Purpose:** qualify the operator-selected Gateway repository, immutable commit and Skill version, exact target repository, and the target's App installation before a Bootstrap parent consumes Gateway-owned files or performs a later operation.
- **Parameters:** the complete non-secret `instance_config` from `schemas/gateway-instance-config-v1.schema.json` plus an explicit `required_permissions` map. The numeric App ID is identity metadata, not a credential. Never include a token, private key, JWT, installation ID, or actor identity in the request.
- **Verification:** the protected Gateway workflow uses its read-only token for Gateway source reads and its exact-target App installation token for target metadata and `GET /installation/repositories`. The App ID and installation ID come from the protected token-mint action outputs. The operation never calls JWT-only `GET /installation` with an installation token.
- **Result:** require top-level `status: ok` and `data.qualification.status: GATEWAY_INSTANCE_QUALIFIED`; compare the returned Gateway ID/SHA/Skill version, App ID, target ID, installation ID, and explicit permission map. Every failure or mismatch stops the parent flow.
- **Safety:** GET-only; no target Issue, ref, commit, PR, workflow run, settings, or merge is created. A public Gateway qualifies public targets only; private/internal/unknown targets require an explicitly configured private Gateway and never fall back to a public Inbox.
- **Boundary:** qualification is not authorization for a later mutation. The parent still applies its own policy and obtains explicit user intent for high-impact actions.
<!-- github-agent-gateway:required-operation-routing:end -->
