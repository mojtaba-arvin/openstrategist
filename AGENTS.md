# Agent instructions

## Repository contribution contract

- Before starting repository work, read [`docs/governance/branch-and-commit-policy.md`](docs/governance/branch-and-commit-policy.md). It is the canonical source for branch names, commit subjects, local validation, and PR policy.
- Every human-authored task branch must be tied to a real GitHub Issue and follow the exact allowed prefix and `issue-<number>-<kebab-slug>` format documented there. Do not invent a branch naming exception for an agent.
- Follow the documented commit-message grammar. Run the branch validator, commit validator, and full unittest suite before opening a PR.
- Use a topic branch and pull request; do not push changes directly to `main`.
- Wait for CI results on the exact current PR head SHA. Fix failures; never bypass or weaken validation.
- Do not claim `policy-gate` is required-at-merge enforcement unless current branch protection/rulesets prove that it is required.

## GitHub automation credentials

Before GitHub operations, read [`.github/agent-capabilities.md`](.github/agent-capabilities.md). Check whether `REPO_AUTOMATION_TOKEN` is actually available without printing its value. Prefer the active GitHub integration or least-privilege `GITHUB_TOKEN` when sufficient; use `REPO_AUTOMATION_TOKEN` only for operations that need its additional granted permissions. If absent or insufficient, continue all other work and report the exact blocked operation. Never expose the token to logs, untrusted PR/fork code, artifacts, comments, or chat, and never use it to bypass repository protections.
