# Branch and commit policy

This document is the canonical contributor contract for OpenStrategist. The executable source of truth is `scripts/policy.py`; tests in `tests/test_policy.py` prevent drift.

## Branch names

Every human-authored task branch must reference a real Issue in this repository and use this exact pattern:

```regex
^(main|(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/issue-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)$
```

Allowed prefixes: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `ci`, `build`, `chore`, `audit`, `quality`, `work`. The canonical issue-execution claim branch is `work/issue-N-execution`; other work branches use the appropriate task-type prefix. The only non-task human branch exception is the default branch `main`.

Examples:
- `feat/issue-12-add-strategy-evaluator`
- `fix/issue-13-handle-empty-input`
- `docs/issue-14-explain-local-setup`
- `work/issue-171-execution`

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
- `test(engine): cover invalid allocation payloads`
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

The workflow exposes separate branch-name, commit-message, and policy-test jobs plus an aggregate `policy-gate`. The active repository ruleset `openstrategist-main-policy-gate` (ID `28818114`) is enforced on `refs/heads/main` and requires a pull request with zero approvals and the exact `policy-gate` status context. It also requires review-thread resolution, blocks non-fast-forward updates and branch deletion, and has no bypass actors. The ruleset's strict up-to-date requirement is disabled. The exact PR #4 head `a70853b355f7a0fd1d5c3121df73a34914c59c18` emitted a successful policy workflow run (`47612201579`); this does not substitute for checking each future PR's exact head.

Classic branch-protection details could not be read through the current integration. This is an access limitation, not evidence that classic protection is absent. Ruleset enforcement above was independently read from the repository's ruleset API.

## Policy changes

Update this document, the validator, tests, hook, and CI together in an Issue-linked branch. Do not rewrite merged/public history to remediate old messages.


## Guarded autonomous branch lifecycle

The autonomy policy's production v1.3 contract permits normal PR merge only with exact current head/base SHAs, verified active protection, all required checks successful on the exact head, resolved review threads, mergeability, and an explicit non-admin path. Repository rulesets remain authoritative; policy permission never bypasses them.

Terminal branch deletion is not a direct connector or raw REST operation. It is allowed only through the configured central Gateway GH-005 `rest.refs.delete` capability with exact ref/default-branch SHA preconditions, no linked Issue work, no open PR references or active workflows, and an explicit `DELETE` or `DISCARD` disposition. Preserve unique content before `DELETE`; use `DISCARD` only with explicit confirmation. Read back the exact ref and verify absence after the Gateway reports a terminal result.

The `work/issue-N-execution` claim-branch form is accepted by the autonomy evaluator as well as the repository branch validator. A one-time owner-approved policy migration exception may apply only to the exact production policy file under its named Issue and only while that Issue remains open; it never authorizes direct writes to `main` or general access to denied paths.
