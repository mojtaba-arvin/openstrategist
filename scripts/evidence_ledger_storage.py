"""Integrity-checked compressed storage for the canonical Evidence Ledger."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import zlib
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_SCHEMA = ROOT / "schemas" / "evidence-ledger-storage-manifest-v1.schema.json"


class EvidenceLedgerStorageError(ValueError):
    """Raised when a stored Evidence Ledger or its manifest is invalid."""


def _canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _validate_ledger_digest(ledger: dict[str, Any]) -> None:
    if not isinstance(ledger, dict) or not isinstance(ledger.get("ledger_digest"), str):
        raise EvidenceLedgerStorageError("Evidence Ledger is missing its digest")
    body = {key: value for key, value in ledger.items() if key != "ledger_digest"}
    if _digest(body) != ledger["ledger_digest"]:
        raise EvidenceLedgerStorageError("Evidence Ledger digest mismatch")


def _validate_ledger_schema(ledger: dict[str, Any]) -> None:
    schema_path = ROOT / "schemas" / "evidence-ledger-v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(ledger))
    if errors:
        raise EvidenceLedgerStorageError(f"Evidence Ledger schema error: {errors[0].message}")


def _read_manifest(path: Path) -> dict[str, Any]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvidenceLedgerStorageError(f"{path}: invalid storage manifest ({type(exc).__name__})") from None
    schema = json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(manifest))
    if errors:
        raise EvidenceLedgerStorageError(f"{path}: invalid storage manifest: {errors[0].message}")
    return manifest


@lru_cache(maxsize=4)
def _load_legacy_cached(path_text: str, mtime_ns: int, size: int, validate_schema: bool) -> dict[str, Any]:
    path = Path(path_text)
    try:
        ledger = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvidenceLedgerStorageError(f"{path}: invalid Evidence Ledger JSON ({type(exc).__name__})") from None
    _validate_ledger_digest(ledger)
    if validate_schema:
        _validate_ledger_schema(ledger)
    return ledger


@lru_cache(maxsize=4)
def _load_compressed_cached(
    manifest_path_text: str,
    manifest_mtime_ns: int,
    manifest_size: int,
    payload_path_text: str,
    payload_mtime_ns: int,
    payload_size: int,
    validate_schema: bool,
) -> dict[str, Any]:
    manifest_path = Path(manifest_path_text)
    manifest = _read_manifest(manifest_path)
    payload_path = Path(payload_path_text)
    try:
        compressed = payload_path.read_bytes()
    except OSError as exc:
        raise EvidenceLedgerStorageError(f"{payload_path}: cannot read compressed ledger ({type(exc).__name__})") from None
    actual_payload_digest = hashlib.sha256(compressed).hexdigest()
    if actual_payload_digest != manifest["payload_sha256"]:
        raise EvidenceLedgerStorageError("compressed Evidence Ledger payload digest mismatch")
    try:
        ledger = json.loads(gzip.decompress(compressed).decode("utf-8"))
    except (OSError, EOFError, UnicodeError, json.JSONDecodeError, zlib.error) as exc:
        raise EvidenceLedgerStorageError(f"{payload_path}: invalid gzip Evidence Ledger payload ({type(exc).__name__})") from None
    _validate_ledger_digest(ledger)
    if ledger.get("ledger_id") != manifest["ledger_id"]:
        raise EvidenceLedgerStorageError("storage manifest ledger_id mismatch")
    if ledger.get("normalizer_version") != manifest["normalizer_version"]:
        raise EvidenceLedgerStorageError("storage manifest normalizer_version mismatch")
    if ledger.get("ledger_digest") != manifest["ledger_digest"]:
        raise EvidenceLedgerStorageError("storage manifest ledger_digest mismatch")
    if ledger.get("summary") != manifest["summary"]:
        raise EvidenceLedgerStorageError("storage manifest summary mismatch")
    if validate_schema:
        _validate_ledger_schema(ledger)
    return ledger


def load_evidence_ledger(path: Path, *, validate_schema: bool = False) -> dict[str, Any]:
    """Load a legacy plain JSON ledger or an integrity-checked gzip-backed manifest.

    Loaded values are cached by file metadata so test modules and CLI consumers do not
    repeatedly decompress and hash the full ledger in one process.
    """
    path = Path(path)
    try:
        stat = path.stat()
    except OSError as exc:
        raise EvidenceLedgerStorageError(f"{path}: cannot stat Evidence Ledger ({type(exc).__name__})") from None
    path_text = str(path.resolve())
    if stat.st_size > 64 * 1024:
        return _load_legacy_cached(path_text, stat.st_mtime_ns, stat.st_size, validate_schema)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvidenceLedgerStorageError(f"{path}: invalid Evidence Ledger JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise EvidenceLedgerStorageError("Evidence Ledger storage document must be an object")
    if value.get("storage_format") != "gzip-json":
        return _load_legacy_cached(path_text, stat.st_mtime_ns, stat.st_size, validate_schema)
    manifest = _read_manifest(path)
    payload_name = manifest["payload_path"]
    if Path(payload_name).name != payload_name or payload_name in {".", ".."}:
        raise EvidenceLedgerStorageError("storage manifest payload_path must be a file name in the ledger directory")
    payload_path = path.parent / payload_name
    if payload_path.resolve().parent != path.parent.resolve():
        raise EvidenceLedgerStorageError("storage manifest payload_path escapes the ledger directory")
    try:
        payload_stat = payload_path.stat()
    except OSError as exc:
        raise EvidenceLedgerStorageError(f"{payload_path}: cannot stat compressed ledger ({type(exc).__name__})") from None
    return _load_compressed_cached(
        path_text,
        stat.st_mtime_ns,
        stat.st_size,
        str(payload_path.resolve()),
        payload_stat.st_mtime_ns,
        payload_stat.st_size,
        validate_schema,
    )


def write_evidence_ledger_storage(
    ledger: dict[str, Any], manifest_path: Path, payload_path: Path
) -> dict[str, Any]:
    """Write deterministic gzip JSON plus a small manifest at the stable ledger path."""
    manifest_path = Path(manifest_path)
    payload_path = Path(payload_path)
    if manifest_path.parent.resolve() != payload_path.parent.resolve():
        raise EvidenceLedgerStorageError("manifest and compressed payload must share a directory")
    _validate_ledger_digest(ledger)
    _validate_ledger_schema(ledger)
    raw = _canonical_bytes(ledger)
    compressed = gzip.compress(raw, compresslevel=9, mtime=0)
    payload_digest = hashlib.sha256(compressed).hexdigest()
    manifest = {
        "schema_version": "1.0",
        "ledger_id": ledger["ledger_id"],
        "normalizer_version": ledger["normalizer_version"],
        "storage_format": "gzip-json",
        "payload_path": payload_path.name,
        "payload_sha256": payload_digest,
        "ledger_digest": ledger["ledger_digest"],
        "summary": ledger["summary"],
    }
    schema = json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(manifest))
    if errors:
        raise EvidenceLedgerStorageError(f"generated storage manifest is invalid: {errors[0].message}")
    payload_tmp = payload_path.with_name(payload_path.name + ".tmp")
    manifest_tmp = manifest_path.with_name(manifest_path.name + ".tmp")
    payload_tmp.write_bytes(compressed)
    manifest_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    payload_tmp.replace(payload_path)
    manifest_tmp.replace(manifest_path)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Full validated Evidence Ledger JSON")
    parser.add_argument("--manifest", type=Path, required=True, help="Stable manifest path, normally ledger.json")
    parser.add_argument("--payload", type=Path, required=True, help="Compressed payload path, normally ledger.json.gz")
    args = parser.parse_args()
    try:
        ledger = json.loads(args.input.read_text(encoding="utf-8"))
        manifest = write_evidence_ledger_storage(ledger, args.manifest, args.payload)
        print(json.dumps({
            "ledger_digest": manifest["ledger_digest"],
            "payload_sha256": manifest["payload_sha256"],
            "payload_bytes": args.payload.stat().st_size,
            "manifest_path": str(args.manifest),
            "payload_path": str(args.payload),
        }, sort_keys=True))
    except (OSError, UnicodeError, json.JSONDecodeError, EvidenceLedgerStorageError) as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
