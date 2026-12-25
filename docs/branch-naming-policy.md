# Branch naming policy

OpenStrategist uses the repository-specific branch contract in
[branch-and-commit-policy.md](governance/branch-and-commit-policy.md). Its executable
source of truth is `scripts/policy.py`, covered by `tests/test_policy.py`.

## Canonical pattern

```regex
^(main|(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/issue-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)$
```

Task branches use `<type>/issue-<number>-<lowercase-kebab-slug>`. The special
execution claim branch is `work/issue-<number>-execution`. Allowed task types are
`feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `ci`, `build`, `chore`, `audit`,
and `quality`.

Examples:
- `feat/issue-123-add-portfolio-scoring`
- `fix/issue-124-handle-empty-input`
- `docs/issue-125-explain-local-setup`
- `work/issue-171-execution`

Do not use a slugless `<type>/issue-N` branch in this repository. The generic
Bootstrap branch-naming Skill's no-slug default is overridden by this repository's
`AGENTS.md`, this policy, and `scripts/policy.py`. The branch-name hook delegates
to the local validator when it is present.

## Enforcement

Run:

```sh
python3 scripts/policy.py branch "$(git branch --show-current)"
python3 scripts/policy.py commit "$(git log -1 --pretty=%B)"
python3 -m unittest discover -s tests -v
```

The PR workflow validates the exact head branch and every commit message. New
branches must reference a real open Issue and satisfy the Issue-type mapping in
the repository's branch validator.
