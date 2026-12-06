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

The owner reports that GitHub App ID `6081322` is installed on `mojtaba-arvin` with **All repositories** access. Treat this as owner-provided configuration, not as proof that a trusted runtime has credentials.

The reusable provider implementation is maintained in the private `mojtaba-arvin/commands` repository at `scripts/github-app-token-provider/`. Its interface is:

- `get_installation_token(owner, repositories, permissions)`
- `invalidate_token()`
- `healthcheck()`

The provider:
- Requires `GITHUB_APP_ID` and exactly one of `GITHUB_APP_PRIVATE_KEY` or `GITHUB_APP_PRIVATE_KEY_FILE`.
- Can resolve the numeric installation ID through the authenticated App API; do not confuse an App Client ID with an installation ID.
- Verifies owner and All-repositories installation selection.
- Mints short-lived tokens for explicit repository names and explicit least-privilege permissions.
- Keeps tokens and resolved installation IDs in process memory and refreshes tokens before API-provided expiry.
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

- GitHub App registration and All-repositories installation are owner-reported.
- Private-key availability to a trusted provider: not verified.
- Live installation-token minting and permission scope: not verified.
- Runtime injection into an OpenStrategist agent runner: not configured or verified.
- No repository-specific PAT secret is required for ordinary contribution work.
