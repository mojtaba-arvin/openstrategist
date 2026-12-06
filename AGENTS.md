# Agent instructions

## Repository contribution contract

- Before starting repository work, read [`docs/governance/branch-and-commit-policy.md`](docs/governance/branch-and-commit-policy.md). It is the canonical source for branch names, commit subjects, local validation, and PR policy.
- Every human-authored task branch must be tied to a real GitHub Issue and follow the exact allowed prefix and `issue-<number>-<kebab-slug>` format documented there. Do not invent a branch naming exception for an agent.
- Follow the documented commit-message grammar. Run the branch validator, commit validator, and full unittest suite before opening a PR.
- Use a topic branch and pull request; do not push changes directly to `main`.
- Wait for CI results on the exact current PR head SHA. Fix failures; never bypass or weaken validation.
- Do not claim `policy-gate` is required-at-merge enforcement unless current branch protection/rulesets prove that it is required.

## GitHub automation credentials

Before GitHub operations that need API/CLI access beyond the active integration, read [`.github/agent-capabilities.md`](.github/agent-capabilities.md).

- Prefer the active GitHub integration or a workflow-provided `GITHUB_TOKEN` for operations it is authorized to perform.
- For authorized cross-repository automation, use the centrally managed GitHub App installation-token provider from `mojtaba-arvin/commands/scripts/github-app-token-provider/` only when it is actually available in a trusted runtime.
- The provider requires `GITHUB_APP_ID` and exactly one private-key source supplied by a trusted secret manager/runtime. Never place the private key or installation token in this repository, a workflow, a command argument, logs, artifacts, PRs, or chat.
- Request tokens for the exact target repository and minimum required permissions. Refresh through the provider; never persist tokens.
- App installation does not prove that the private key is available to this agent, that a token can be minted, or that a trusted runtime injects it. Report those states separately.
- If the provider is unavailable, continue with the active GitHub integration for operations it supports and identify only the exact blocked operation. Do not fall back to creating a repository PAT secret by default.
- Never expose credentials to PR-controlled or fork code, and never use any credential to bypass repository protections.
