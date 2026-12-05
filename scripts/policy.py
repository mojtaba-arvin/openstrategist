#!/usr/bin/env python3
"""Dependency-free branch-name and commit-subject policy validator."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BRANCH_RE = re.compile(
    r"^(main|(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality)/issue-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)$"
)
COMMIT_RE = re.compile(
    r"^(feat|fix|test|docs|refactor|perf|ci|build|chore|revert)"
    r"(\([a-z0-9]+(?:-[a-z0-9]+)*\))?(!)?: ([a-z0-9][a-z0-9 ,:'()/+-]*)$"
)
BREAKING_RE = re.compile(r"(?m)^BREAKING CHANGE: \S.*$")


def validate_branch(name: str) -> list[str]:
    errors = []
    if not name or not BRANCH_RE.fullmatch(name):
        errors.append(
            "branch must be 'main' or "
            "<feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality>/issue-<number>-<lowercase-kebab-slug>"
        )
    return errors


def validate_commit(message: str) -> list[str]:
    errors = []
    if not message or not message.strip():
        return ["commit message is empty"]
    lines = message.splitlines()
    subject = lines[0]
    if len(subject) > 100:
        errors.append(f"subject is {len(subject)} characters; maximum is 100")
    if not COMMIT_RE.fullmatch(subject):
        errors.append("subject must follow <type>(<optional-scope>)<optional-!>: <lowercase action summary>")
    if subject.endswith("."):
        errors.append("subject must not end with a period")
    if subject.split(": ", 1)[-1].strip().lower() in {"updates", "work", "misc", "fix stuff", "wip"}:
        errors.append("subject is too vague")
    if "!" in subject.split(":")[0] and not BREAKING_RE.search(message):
        errors.append("breaking header requires a non-empty BREAKING CHANGE: footer")
    if BREAKING_RE.search(message) and "!" not in subject.split(":")[0]:
        errors.append("BREAKING CHANGE footer requires ! in the header")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("branch", "commit", "commit-file"))
    parser.add_argument("value", nargs="?")
    args = parser.parse_args()
    if args.kind == "commit-file":
        if not args.value:
            parser.error("commit-file requires a path")
        path = Path(args.value)
        if not path.is_file():
            print(f"ERROR: commit list does not exist: {path}", file=sys.stderr)
            return 2
        subjects = path.read_text(encoding="utf-8").splitlines()
        if not subjects:
            print("ERROR: no PR commit subjects were retrieved", file=sys.stderr)
            return 2
        failures = []
        for index, subject in enumerate(subjects, 1):
            errors = validate_commit(subject)
            failures.extend(f"commit {index}: {error} ({subject!r})" for error in errors)
        if failures:
            print("\n".join(f"ERROR: {item}" for item in failures), file=sys.stderr)
            return 1
        print(f"OK: validated {len(subjects)} PR commit subjects")
        return 0
    if args.value is None:
        parser.error(f"{args.kind} requires a value")
    errors = validate_branch(args.value) if args.kind == "branch" else validate_commit(args.value)
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors), file=sys.stderr)
        return 1
    print(f"OK: {args.kind} policy satisfied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
