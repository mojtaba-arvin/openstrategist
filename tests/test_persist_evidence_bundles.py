from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.persist_evidence_bundles import (
    canonical_bundle_digest,
    persist_exact_bundles,
    repository_id_for_bundle,
)


def bundle(repository_id: str = "123") -> dict:
    body = {
        "schema_version": "1.0",
        "project_id": "project-alpha",
        "created_at": "2026-12-20T00:00:00Z",
        "collector": {"name": "collector", "version": "1", "capture_method": "github_actions"},
        "coverage": [{"source_ref": f"github:repository:{repository_id}", "scope": "repository", "status": "complete_for_declared_scope"}],
        "evidence": [{
            "evidence_id": "github:sha256:test",
            "source": {"provider": "github", "resource_type": "repository", "resource_id": repository_id},
        }],
    }
    digest = hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"bundle_id": f"github-bundle:sha256:{digest}", **body}


class PersistEvidenceBundlesTests(unittest.TestCase):
    def test_digest_commits_to_complete_bundle_body(self):
        item = bundle()
        self.assertEqual(canonical_bundle_digest(item), item["bundle_id"].split(":")[-1])
        item["collector"]["version"] = "2"
        with self.assertRaisesRegex(ValueError, "does not match"):
            canonical_bundle_digest(item)

    def test_rejects_multi_repository_bundle(self):
        item = bundle()
        item["coverage"].append({"source_ref": "github:repository:456"})
        with self.assertRaisesRegex(ValueError, "multi-repository"):
            repository_id_for_bundle(item)

    def test_preserves_exact_bytes_and_is_idempotent(self):
        item = bundle()
        raw = (json.dumps(item, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"; source.mkdir()
            (source / "bundle.json").write_bytes(raw)
            destination_root = root / "destination"
            with patch("scripts.persist_evidence_bundles.validate_bundle", return_value=[]):
                first = persist_exact_bundles(source, destination_root)
                path = destination_root / "123" / f"github-bundle-sha256-{item['bundle_id'].split(':')[-1]}.json"
                self.assertEqual(path.read_bytes(), raw)
                second = persist_exact_bundles(source, destination_root)
            self.assertEqual(first[0]["status"], "persisted")
            self.assertEqual(second[0]["status"], "already_persisted")
            self.assertEqual(first[0]["raw_sha256"], hashlib.sha256(raw).hexdigest())

    def test_conflicting_existing_raw_bytes_fail_closed(self):
        item = bundle()
        raw = (json.dumps(item, sort_keys=True) + "\n").encode()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"; source.mkdir()
            (source / "bundle.json").write_bytes(raw)
            destination = root / "destination" / "123" / f"github-bundle-sha256-{item['bundle_id'].split(':')[-1]}.json"
            destination.parent.mkdir(parents=True)
            destination.write_bytes(raw + b" ")
            with patch("scripts.persist_evidence_bundles.validate_bundle", return_value=[]):
                with self.assertRaisesRegex(ValueError, "conflicting bytes"):
                    persist_exact_bundles(source, root / "destination")


    def test_conflict_preflight_prevents_partial_staging(self):
        first = bundle("123")
        second = bundle("456")
        first_raw = (json.dumps(first, sort_keys=True) + "\\n").encode()
        second_raw = (json.dumps(second, sort_keys=True) + "\\n").encode()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"; source.mkdir()
            (source / "a.json").write_bytes(first_raw)
            (source / "b.json").write_bytes(second_raw)
            conflict = root / "destination" / "456" / f"github-bundle-sha256-{second['bundle_id'].split(':')[-1]}.json"
            conflict.parent.mkdir(parents=True)
            conflict.write_bytes(second_raw + b"conflict")
            with patch("scripts.persist_evidence_bundles.validate_bundle", return_value=[]):
                with self.assertRaisesRegex(ValueError, "conflicting bytes"):
                    persist_exact_bundles(source, root / "destination")
            first_destination = root / "destination" / "123" / f"github-bundle-sha256-{first['bundle_id'].split(':')[-1]}.json"
            self.assertFalse(first_destination.exists())


    def test_dangling_destination_symlink_fails_closed(self):
        item = bundle()
        raw = (json.dumps(item, sort_keys=True) + "\\n").encode()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"; source.mkdir()
            (source / "bundle.json").write_bytes(raw)
            destination = root / "destination" / "123" / f"github-bundle-sha256-{item['bundle_id'].split(':')[-1]}.json"
            destination.parent.mkdir(parents=True)
            destination.symlink_to(root / "missing-target")
            with patch("scripts.persist_evidence_bundles.validate_bundle", return_value=[]):
                with self.assertRaisesRegex(ValueError, "conflicting bytes"):
                    persist_exact_bundles(source, root / "destination")

    def test_rejects_ambiguous_or_missing_repository_metadata(self):
        item = bundle()
        item["evidence"][0]["source"]["resource_id"] = "not-numeric"
        with self.assertRaisesRegex(ValueError, "invalid immutable repository ID"):
            repository_id_for_bundle(item)


if __name__ == "__main__":
    unittest.main()
