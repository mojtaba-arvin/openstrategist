#!/usr/bin/env python3
"""Audit exported Evidence Bundles for credentials and excluded free-text payloads."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


FORBIDDEN_PAYLOAD_KEYS = {
    "access_token",
    "authorization",
    "client_secret",
    "comment",
    "comments",
    "commit_message",
    "diff",
    "password",
    "patch",
    "private_key",
    "refresh_token",
    "secret",
    "token",
    "body",
}
SECRET_PATTERNS = (
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{20,}", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def audit_payload(value: Any, path: str = "payload") -> list[str]:
    failures: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized_key = str(key).strip().lower()
            child_path = f"{path}.{key}"
            if normalized_key in FORBIDDEN_PAYLOAD_KEYS:
                failures.append(f"{child_path}: forbidden payload field")
            failures.extend(audit_payload(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            failures.extend(audit_payload(child, f"{path}[{index}]"))
    elif isinstance(value, str):
        for pattern in SECRET_PATTERNS:
            if pattern.search(value):
                failures.append(f"{path}: credential-like value detected")
                break
    return failures


def audit_bundle(bundle: Any) -> list[str]:
    if not isinstance(bundle, dict):
        return ["<root>: bundle must be a JSON object"]
    evidence = bundle.get("evidence")
    if not isinstance(evidence, list):
        return ["evidence: expected an array"]
    failures: list[str] = []
    for index, record in enumerate(evidence):
        if not isinstance(record, dict):
            failures.append(f"evidence[{index}]: expected an object")
            continue
        failures.extend(audit_payload(record.get("payload"), f"evidence[{index}].payload"))
    return sorted(set(failures))


def audit_file(path: Path) -> list[str]:
    try:
        bundle = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"{path}: cannot read valid JSON ({type(exc).__name__})"]
    return [f"{path}: {failure}" for failure in audit_bundle(bundle)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="Evidence Bundle JSON files")
    args = parser.parse_args()
    failures: list[str] = []
    for path in args.paths:
        errors = audit_file(path)
        if errors:
            failures.extend(errors)
        else:
            print(f"SAFE: {path}")
    if failures:
        print("\n".join(f"ERROR: {failure}" for failure in failures), file=sys.stderr)
        return 1
    print(f"Audited {len(args.paths)} Evidence Bundle(s); no prohibited payload fields or credential patterns found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
