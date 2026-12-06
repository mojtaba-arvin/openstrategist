# Agent GitHub automation capabilities

OpenStrategist supports an optional repository-scoped GitHub credential for trusted automation runtimes. The credential is not assumed to exist and is not required for ordinary contribution work.

## Repository-specific contribution rules

- Read [Branch and commit policy](../docs/governance/branch-and-commit-policy.md) before creating branches or commits.
- Human task branches must reference a real Issue and match the repository's exact documented branch regex. Use the Issue number in the branch name.
- Use the documented commit subject grammar and run:
  ```sh
  python3 scripts/policy.py branch "$(git branch --show-current)"
  python3 scripts/policy.py commit "$(git log -1 --pretty=%B)"
  python3 -m unittest discover -s tests -v
  ```
- The existing `repository-policy.yml` workflow runs on `pull_request`, with read-only `contents` and `pull-requests` permissions. It validates the branch name, every PR commit message, and the tests through aggregate `policy-gate`.
- The active repository ruleset `openstrategist-main-policy-gate` (ID `28818114`) targets `refs/heads/main` and requires the exact `policy-gate` status context. This is verified merge enforcement, not merely a workflow convention. The ruleset also requires a pull request, review-thread resolution, deletion protection, and non-fast-forward protection; it has no bypass actors.
- No trusted agent-runner workflow was found. The existing workflow is PR validation and must not receive the automation PAT.

## Credential discovery and selection

At the start of a task requiring GitHub API or CLI access, check whether these variables are non-empty without printing or expanding their values:

- `GITHUB_TOKEN`
- `GH_TOKEN`
- `REPO_AUTOMATION_TOKEN`

Use the least powerful credential that can complete the operation:

1. Prefer the active GitHub integration or the workflow's narrowly scoped `GITHUB_TOKEN` when it supports the operation.
2. Use `REPO_AUTOMATION_TOKEN` only when it is actually present and the operation needs permissions unavailable to the existing credential, such as a trusted agent creating branches/PRs, maintaining Issues, retrying Actions, or changing workflow files with the separate Workflows permission.
3. For GitHub CLI, bind the selected value to `GH_TOKEN` for one command only. Do not export it globally or persist it using `gh auth login` in ephemeral runners.
4. A variable's presence does not prove its scope. Treat 401, 403, and 404 distinctly; report the exact missing capability without exposing credentials.
5. If the variable is missing or insufficient, continue all work possible with existing tools. Do not stop pre-emptively or claim that the secret is configured.

## Recommended Fine-grained PAT profile

If the repository owner chooses to provision this optional credential:

- Resource owner: `mojtaba-arvin`.
- Repository access: only `openstrategist`.
- Expiration: shortest practical lifetime, with an explicit rotation plan.
- Required repository permission: Metadata — Read.
- Grant only when the agent's real tasks require them:
  - Contents — Read and write (branch/file/commit operations).
  - Pull requests — Read and write (PR creation and updates).
  - Issues — Read and write (issue maintenance).
  - Actions — Read and write only for run inspection/retry/dispatch or artifact management.
  - Workflows — Read and write only if modifying `.github/workflows/`.
  - Checks and Commit statuses — Read-only only if the runtime must inspect these APIs.
- Do not grant Administration, Secrets, organization administration, or unrelated permissions. The owner's existing authenticated `gh` session installs the Actions secret; this PAT does not need Secrets permission.
- Prefer a fine-grained PAT; do not silently substitute a classic PAT or broaden scope if an operation is unsupported.

Create the token in GitHub Settings UI: https://github.com/settings/personal-access-tokens/new . GitHub does not provide a supported CLI or public REST endpoint to mint a fine-grained PAT. Review repository selection, permissions, and expiry before generating it.

## Secret installation and verification

Use the repository owner's existing `gh` login to install the already-created PAT. Prompt silently, validate that the PAT can read this exact repository with a one-command `GH_TOKEN` binding, pipe it to `gh secret set REPO_AUTOMATION_TOKEN --repo mojtaba-arvin/openstrategist`, unset the shell variable, and verify only the secret name with `gh secret list`. Never attempt to read the secret value.

These are separate facts:

- `SECRET_PRESENT`: the Actions secret name appears in `gh secret list`.
- `TOKEN_CAN_READ_TARGET_REPOSITORY`: a one-command authenticated read of this repository succeeds. This does not prove write permissions.
- `RUNTIME_INJECTED`: a trusted runner explicitly maps the secret into the agent process. This has not been configured or verified in this repository.

## Runtime and security boundaries

- A repository Actions secret is encrypted and cannot be read back through GitHub APIs. It is not automatically available to ChatGPT, the GitHub connector, or an unrelated external runner.
- No trusted agent-runner workflow currently exists in this repository. Therefore the secret, if installed, remains provisioned-but-not-injected until a separately reviewed trusted runner integration consumes it.
- Do not add `REPO_AUTOMATION_TOKEN` to `repository-policy.yml`. That workflow executes repository-controlled code on `pull_request` and is a validation workflow, not an agent runtime.
- Never pass the PAT to fork PR code, unreviewed external contributions, or jobs executing PR-controlled scripts. Do not switch to `pull_request_target` with an untrusted checkout.
- Never print, echo, trace, serialize, persist, commit, upload, or include the token in arguments, logs, artifacts, comments, telemetry, crash reports, or chat. Disable shell tracing during credential handling and redact authorization headers and credential-bearing URLs.
- Never use the token to bypass rulesets, branch protection, required checks, reviews, environment approvals, or release policy. Never force-push or admin-merge.
- Restrict any future secret-bearing runner to trusted events/branches and the smallest step that needs the credential. Preserve least-privilege workflow permissions.
- If no trusted runner exists, document the secret as provisioned-but-not-injected; do not create a dummy workflow merely to prove secret presence.

## Safe one-command example

Only when the variable is already present:

```sh
GH_TOKEN="$REPO_AUTOMATION_TOKEN" gh api repos/mojtaba-arvin/openstrategist
```

Never print the token. Secret presence, repository read access, granted write permissions, and runtime injection are distinct verification states.
