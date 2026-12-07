#!/usr/bin/env python3
"""Validate OpenStrategist Evidence Bundles against the versioned JSON Schema."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "evidence-bundle.schema.json"


def load_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def validate_bundle(bundle: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    active_schema = schema if schema is not None else load_schema()
    validator = Draft202012Validator(active_schema, format_checker=FormatChecker())
    errors = [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in validator.iter_errors(bundle)
    ]

    evidence = bundle.get("evidence", [])
    if isinstance(evidence, list):
        identifiers = [
            item.get("evidence_id")
            for item in evidence
            if isinstance(item, dict) and isinstance(item.get("evidence_id"), str)
        ]
        seen: set[str] = set()
        duplicates: set[str] = set()
        for identifier in identifiers:
            if identifier in seen:
                duplicates.add(identifier)
            seen.add(identifier)
        errors.extend(
            f"evidence: duplicate evidence_id {identifier!r}"
            for identifier in sorted(duplicates)
        )
    return sorted(errors)


def validate_file(path: Path) -> list[str]:
    try:
        bundle = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"{path}: cannot read valid JSON: {exc}"]
    if not isinstance(bundle, dict):
        return [f"{path}: bundle root must be a JSON object"]
    try:
        errors = validate_bundle(bundle)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"{path}: cannot load schema: {exc}"]
    return [f"{path}: {error}" for error in errors]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="Evidence Bundle JSON files")
    args = parser.parse_args()
    failures: list[str] = []
    for path in args.paths:
        errors = validate_file(path)
        if errors:
            failures.extend(errors)
        else:
            print(f"OK: {path}")
    if failures:
        print("\n".join(f"ERROR: {failure}" for failure in failures), file=sys.stderr)
        return 1
    print(f"Validated {len(args.paths)} Evidence Bundle(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
