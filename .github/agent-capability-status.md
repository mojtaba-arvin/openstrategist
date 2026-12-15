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
