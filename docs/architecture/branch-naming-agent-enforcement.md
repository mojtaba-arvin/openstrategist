# Agent branch-name enforcement

## Purpose

Validate a human-authored branch before an agent asks GitHub or Git to create it. The
repository authoritative contract is in `AGENTS.md` and
`docs/governance/branch-and-commit-policy.md`; `scripts/policy.py` is its executable
validator. The generic Bootstrap Skill is a default and does not override this local
policy.

## Enforcement layers

- `docs/branch-naming-policy.md` documents the OpenStrategist-specific slugged format.
- `agent-customizations/skills/branch-naming.md` overrides the generic Bootstrap Skill.
- `scripts/policy.py` is the canonical repository validator.
- `scripts/check_branch_name.py` delegates to the local validator when present and
  otherwise uses the Bootstrap default.
- `scripts/agent_branch_name_hook.py` adapts validation to supported host pre-tool events.
- `.github/workflows/branch-name-enforcement.yml` is a read-only post-create check. It
  runs the validator from the default branch and has Contents:read only.

## Host adapters

| Host | Installed configuration | Coverage |
|---|---|---|
| OpenAI Codex CLI / local IDE integration | `.codex/hooks.json` | PreToolUse checks supported branch/ref creation calls. |
| GitHub Copilot CLI and Copilot cloud agent | `.github/hooks/branch-name-enforcement.json` | preToolUse checks supported local and cloud-agent tool calls. |
| Claude Code / ChatGPT hosted connector | Not installed automatically | ChatGPT hosted GitHub tools do not execute repository-local command hooks. |

The hook inspects actual tool arguments and common Git branch-creation/push commands.
It blocks recognized invalid or uninspectable creation attempts. It does not intercept
every possible transport and must not be described as a server-side GitHub rule.

## Post-create workflow and deletion boundary

The GitHub `create` event occurs after a ref exists. The workflow is a read-only detector:
it validates the created name and fails visibly when invalid. It must never delete, rewrite,
or otherwise mutate a branch. Branch removal is a separate lifecycle decision and must
use the configured Gateway GH-005 exact-SHA guarded operation after checking PRs, Issues,
workflows, and unique tree content. Never use `GITHUB_TOKEN` or a repository workflow to
delete a branch directly.

## Denial and recovery

A pre-tool denial requires correcting the name before retrying the same intended operation.
Do not bypass the hook through another transport or create a recovery branch merely to evade
a naming conflict. If an invalid branch already exists, preserve useful changes and follow
the Branch Lifecycle Skill and Gateway GH-005; the post-create workflow only reports the
policy violation.
