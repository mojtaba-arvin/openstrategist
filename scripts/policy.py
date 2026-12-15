#!/usr/bin/env python3
"""Dependency-free branch-name and commit-message policy validator."""
from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path

BRANCH_RE = re.compile(
    r"^(main|(feat|fix|test|docs|refactor|perf|ci|build|chore|audit|quality|work)/issue-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)$"
)
COMMIT_RE = re.compile(
    r"^(feat|fix|test|docs|refactor|perf|ci|build|chore|revert)"
    r"(\([a-z0-9]+(?:-[a-z0-9]+)*\))?(!)?: ([a-z0-9][a-z0-9 ,:'()./+-]*)$"
)
BREAKING_RE = re.compile(r"(?m)^BREAKING CHANGE: \S.*$")


def validate_branch(name: str) -> list[str]:
    if not name or not BRANCH_RE.fullmatch(name):
        return ["branch must be 'main' or <allowed-type>/issue-<number>-<lowercase-kebab-slug>"]
    return []


def validate_commit(message: str) -> list[str]:
    if not message or not message.strip():
        return ["commit message is empty"]
    lines = message.splitlines()
    subject = lines[0]
    errors = []
    if len(subject) > 100:
        errors.append(f"subject is {len(subject)} characters; maximum is 100")
    if not COMMIT_RE.fullmatch(subject):
        errors.append("subject must follow <type>(<optional-scope>)<optional-!>: <lowercase action summary>")
    if subject.endswith("."):
        errors.append("subject must not end with a period")
    if subject.split(": ", 1)[-1].strip().lower() in {"updates", "work", "misc", "fix stuff", "wip"}:
        errors.append("subject is too vague")
    has_breaking_marker = "!" in subject.split(":")[0]
    footer_lines = [i for i, line in enumerate(lines) if line.startswith("BREAKING CHANGE:")]
    has_breaking_footer = bool(BREAKING_RE.search(message))
    if has_breaking_marker and not has_breaking_footer:
        errors.append("breaking header requires a non-empty BREAKING CHANGE: footer")
    if has_breaking_footer and not has_breaking_marker:
        errors.append("BREAKING CHANGE footer requires ! in the header")
    if len(footer_lines) > 1:
        errors.append("only one BREAKING CHANGE: footer is allowed")
    if footer_lines and (footer_lines[0] < 2 or lines[footer_lines[0] - 1] != ""):
        errors.append("BREAKING CHANGE footer must be separated by a blank line")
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
        encoded = path.read_text(encoding="ascii").splitlines()
        if not encoded:
            print("ERROR: no PR commit messages were retrieved", file=sys.stderr)
            return 2
        failures = []
        for index, item in enumerate(encoded, 1):
            try:
                message = base64.b64decode(item, validate=True).decode("utf-8")
            except Exception as exc:
                print(f"ERROR: malformed commit message record {index}: {exc}", file=sys.stderr)
                return 2
            errors = validate_commit(message)
            failures.extend(f"commit {index}: {error} ({message.splitlines()[0]!r})" for error in errors)
        if failures:
            print("\n".join(f"ERROR: {item}" for item in failures), file=sys.stderr)
            return 1
        print(f"OK: validated {len(encoded)} complete PR commit messages")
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
