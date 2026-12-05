# Branch and commit policy

This document is the canonical contributor contract for OpenStrategist. The executable source of truth is `scripts/policy.py`; tests in `tests/test_policy.py` prevent drift.

## Branch names

Every human-authored task branch must reference a real Issue in this repository and use this exact pattern:

```regex
^(main|(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality)/issue-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)$
```

Allowed prefixes: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `ci`, `build`, `chore`, `audit`, `quality`. The only non-task human branch exception is the default branch `main`.

Examples:
- `feat/issue-12-add-strategy-evaluator`
- `fix/issue-13-handle-empty-input`
- `docs/issue-14-explain-local-setup`

Do not use agent/session/date identifiers, uppercase, underscores, arbitrary prefixes, or branches without a real Issue. GitHub-generated bot refs are not valid human branch names; this repository currently has no bot-ref exception.

The validator runs in PR CI after a branch exists. It does not prevent arbitrary ref creation. Legacy refs are not retroactively renamed or deleted; new and updated PRs are checked prospectively.

## Commit messages

Use this header grammar:

```text
<type>(<optional-kebab-case-scope>)<optional-!>: <lowercase imperative summary>
```

Allowed types: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `ci`, `build`, `chore`, `revert`.

Rules:
- Header maximum: 100 characters.
- Type is lowercase; scope, when present, is lowercase kebab-case.
- Summary begins with a lowercase letter or digit, is specific and action-oriented, and has no trailing period.
- Do not use vague subjects such as `updates`, `work`, `misc`, `fix stuff`, or `WIP`.
- A breaking change uses `!` before the colon and must include a non-empty `BREAKING CHANGE:` footer explaining incompatibility and migration impact.
- Use a blank line before body and footers. Editorial quality (whether prose is genuinely imperative) remains a human judgment; the validator checks deterministic syntax.

Examples:
- `feat(strategy): add portfolio constraint evaluation`
- `fix: preserve empty strategy configuration`
- `test(api): cover invalid allocation payloads`
- `feat(api)!: remove the legacy scoring field` with a non-empty `BREAKING CHANGE:` footer.

No blanket bot, merge, or revert-message bypass is configured. If automation is introduced, document a narrowly scoped exception and test it before enabling it.

## Local validation

Run:
```sh
python3 scripts/policy.py branch "$(git branch --show-current)"
python3 scripts/policy.py commit "$(git log -1 --pretty=%B)"
python3 -m unittest discover -s tests -v
```

Install the repository's advisory hook once per clone:
```sh
git config core.hooksPath .githooks
```

The hook is advisory and can be bypassed or omitted. PR CI is the server-side validation layer. It checks the exact PR head branch and every PR commit subject using complete GitHub API pagination; API errors or incomplete enumeration fail closed.

## Merge and enforcement boundary

The repository currently allows squash, merge-commit, and rebase merging; squash merge uses commit messages rather than the PR title as its commit subject. Therefore CI validates every PR commit subject and does not apply the commit-header validator to PR titles. Revisit this if merge settings change.

The workflow exposes separate branch-name, commit-message, and policy-test jobs plus an aggregate `policy-gate`. The tests cover all allowed prefixes, malformed names and subjects, breaking-change footer structure, a 101-record commit-message batch with an invalid non-head record, fail-closed malformed/empty input, and aggregate failure propagation. A CI check is required-at-merge enforcement only if GitHub branch protection/rulesets require the exact aggregate context. The initial repository had no rulesets, and the available integration could not read classic branch protection. Treat required-check configuration as UNVERIFIED until an administrator confirms it.

## Policy changes

Update this document, the validator, tests, hook, and CI together in an Issue-linked branch. Do not rewrite merged/public history to remediate old messages.
