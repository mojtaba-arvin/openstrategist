#!/usr/bin/env python3
"""Stage exact collector Evidence Bundle bytes in their canonical durable paths."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from scripts.evidence_contract import validate_bundle


BUNDLE_ID_RE = re.compile(r"^github-bundle:sha256:([0-9a-f]{64})$")
REPOSITORY_ID_RE = re.compile(r"^[1-9][0-9]{0,19}$")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def repository_id_for_bundle(bundle: dict[str, Any]) -> str:
    repository_ids: set[str] = set()
    evidence = bundle.get("evidence")
    if not isinstance(evidence, list):
        raise ValueError("bundle evidence must be an array")
    for record in evidence:
        if not isinstance(record, dict):
            raise ValueError("bundle evidence entries must be objects")
        source = record.get("source")
        if not isinstance(source, dict) or source.get("provider") != "github" or source.get("resource_type") != "repository":
            raise ValueError("bundle contains evidence without canonical GitHub repository source metadata")
        repository_id = str(source.get("resource_id", ""))
        if not REPOSITORY_ID_RE.fullmatch(repository_id):
            raise ValueError("bundle contains an invalid immutable repository ID")
        repository_ids.add(repository_id)
    coverage = bundle.get("coverage")
    if not isinstance(coverage, list):
        raise ValueError("bundle coverage must be an array")
    for item in coverage:
        if not isinstance(item, dict):
            raise ValueError("bundle coverage entries must be objects")
        source_ref = item.get("source_ref")
        match = re.fullmatch(r"github:repository:([1-9][0-9]{0,19})", source_ref or "")
        if not match:
            raise ValueError("bundle coverage lacks canonical immutable repository source metadata")
        repository_ids.add(match.group(1))
    if len(repository_ids) != 1:
        raise ValueError("ambiguous multi-repository bundle or missing repository identity")
    return next(iter(repository_ids))


def canonical_bundle_digest(bundle: dict[str, Any]) -> str:
    bundle_id = bundle.get("bundle_id")
    match = BUNDLE_ID_RE.fullmatch(bundle_id or "")
    if not match:
        raise ValueError("bundle_id must contain a lowercase SHA-256 identity")
    body = {key: value for key, value in bundle.items() if key != "bundle_id"}
    digest = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
    if digest != match.group(1):
        raise ValueError("bundle_id does not match the canonical complete bundle body")
    return digest


def persist_exact_bundles(input_dir: Path, output_root: Path) -> list[dict[str, str]]:
    if not input_dir.is_dir():
        raise ValueError("source bundle directory does not exist")
    sources = sorted(input_dir.glob("*.json"))
    if not sources:
        raise ValueError("no source Evidence Bundles were found")
    staged: list[tuple[Path, Path, bytes, str, str, str]] = []
    seen: dict[str, str] = {}
    for source_path in sources:
        if source_path.is_symlink() or not source_path.is_file():
            raise ValueError("source bundle entries must be regular files")
        raw = source_path.read_bytes()
        bundle = json.loads(raw.decode("utf-8"))
        if not isinstance(bundle, dict):
            raise ValueError("source bundle root must be an object")
        errors = validate_bundle(bundle)
        if errors:
            raise ValueError(f"Evidence Bundle contract validation failed: {errors[0]}")
        digest = canonical_bundle_digest(bundle)
        raw_digest = hashlib.sha256(raw).hexdigest()
        if digest in seen and seen[digest] != raw_digest:
            raise ValueError("duplicate bundle identity has conflicting exact source bytes")
        seen[digest] = raw_digest
        repository_id = repository_id_for_bundle(bundle)
        destination = output_root / repository_id / f"github-bundle-sha256-{digest}.json"
        staged.append((source_path, destination, raw, digest, raw_digest, repository_id))

    for _, destination, raw, digest, _, _ in staged:
        if destination.is_symlink() or (
            destination.exists() and (not destination.is_file() or destination.read_bytes() != raw)
        ):
            raise ValueError(f"conflicting bytes already exist for immutable bundle {digest}")

    results: list[dict[str, str]] = []
    for _, destination, raw, digest, raw_digest, repository_id in staged:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            status = "already_persisted"
        else:
            temporary = destination.with_name(destination.name + ".tmp")
            temporary.write_bytes(raw)
            temporary.replace(destination)
            status = "persisted"
        results.append({
            "bundle_id": f"github-bundle:sha256:{digest}",
            "bundle_digest": digest,
            "raw_sha256": raw_digest,
            "repository_id": repository_id,
            "canonical_path": destination.as_posix(),
            "status": status,
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-root", default=Path("data/ingestion/github"), type=Path)
    args = parser.parse_args()
    try:
        results = persist_exact_bundles(args.input_dir, args.output_root)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"schema_version": 1, "bundles": results}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
