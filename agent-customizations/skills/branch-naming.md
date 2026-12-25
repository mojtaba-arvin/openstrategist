---
name: branch-naming
description: OpenStrategist-specific override for the generic Bootstrap branch-naming Skill.
---

# OpenStrategist branch naming override

The generic Bootstrap branch-naming Skill supplies a default, but this repository has an explicit local contract. Always follow `AGENTS.md`, `docs/governance/branch-and-commit-policy.md`, and `scripts/policy.py` first.

- Human task branches use `<type>/issue-N-<lowercase-kebab-slug>`.
- The exact execution claim form is `work/issue-N-execution`.
- Slugless forms such as `chore/issue-411` are invalid here.
- Use only a real open Issue and keep its type aligned with the branch prefix.
- Validate with `python3 scripts/policy.py branch "$branch"`.
- The installed branch-name hook delegates to `scripts/policy.py` through `scripts/check_branch_name.py`; do not bypass either validator.

This file is the repository-specific extension. Do not edit the generic Bootstrap-managed Skill merely to encode this local policy.
