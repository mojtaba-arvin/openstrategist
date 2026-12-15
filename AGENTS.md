# Agent instructions

## Repository contribution contract

- Before starting repository work, read [`docs/governance/branch-and-commit-policy.md`](docs/governance/branch-and-commit-policy.md). It is the canonical source for branch names, commit subjects, local validation, and PR policy.
- Every human-authored task branch must be tied to a real GitHub Issue and follow the exact allowed prefix and `issue-<number>-<kebab-slug>` format documented there. Do not invent a branch naming exception for an agent.
- Follow the documented commit-message grammar. Run the branch validator, commit validator, and full unittest suite before opening a PR.
- Use a topic branch and pull request; do not push changes directly to `main`.
- Wait for CI results on the exact current PR head SHA. Fix failures; never bypass or weaken validation.
- Do not claim `policy-gate` is required-at-merge enforcement unless current branch protection/rulesets prove that it is required.

## GitHub automation credentials

Before GitHub operations that need API/CLI access beyond the active integration, read [`.github/agent-capabilities.md`](.github/agent-capabilities.md). For target-specific operational evidence and the GH-001 reserved-input supplement, also read [`.github/agent-capability-status.md`](.github/agent-capability-status.md); it supplements but never overrides the canonical Gateway contract.

- Prefer the active GitHub integration or a workflow-provided `GITHUB_TOKEN` for operations it is authorized to perform.
- For authorized cross-repository automation and privileged GitHub operations, use the configured Gateway Issue Inbox and its registered operations. Do not rely on implementation paths in private repositories or embed private provider source in this public repository.
- The Gateway App private key and installation tokens are available only inside protected Gateway workflows. Never place the private key or installation token in this repository, a workflow, a command argument, logs, artifacts, PRs, or chat.
- Route privileged requests through Gateway; it mints short-lived tokens for the exact target repository and minimum required permissions. Never persist tokens.
- If the Gateway cannot perform an operation, use the active GitHub integration only when that action is registered and authorized; otherwise report the exact missing capability. Do not fall back to creating a repository PAT secret by default.
- Never expose credentials to PR-controlled or fork code, and never use any credential to bypass repository protections.
Bootstrap Agent Skills: `.agents/skills/README.md`.
