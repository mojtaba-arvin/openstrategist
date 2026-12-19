import gzip
import json
import tempfile
import unittest
from pathlib import Path

from scripts.evidence_ledger import build_ledger
from scripts.evidence_ledger_storage import (
    EvidenceLedgerStorageError,
    load_evidence_ledger,
    write_evidence_ledger_storage,
)


class EvidenceLedgerStorageTests(unittest.TestCase):
    def setUp(self):
        self.ledger = build_ledger([])
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root / "ledger.json"
        self.payload = self.root / "ledger.json.gz"

    def tearDown(self):
        self.temp.cleanup()

    def test_compressed_storage_round_trip(self):
        manifest = write_evidence_ledger_storage(self.ledger, self.manifest, self.payload)
        self.assertEqual(manifest["storage_format"], "gzip-json")
        self.assertEqual(load_evidence_ledger(self.manifest, validate_schema=True), self.ledger)
        self.assertLess(self.payload.stat().st_size, len(json.dumps(self.ledger).encode("utf-8")))

    def test_payload_tampering_fails_closed(self):
        write_evidence_ledger_storage(self.ledger, self.manifest, self.payload)
        self.payload.write_bytes(self.payload.read_bytes() + b"x")
        with self.assertRaisesRegex(EvidenceLedgerStorageError, "payload digest mismatch"):
            load_evidence_ledger(self.manifest)

    def test_path_traversal_fails_closed(self):
        manifest = write_evidence_ledger_storage(self.ledger, self.manifest, self.payload)
        manifest["payload_path"] = "../ledger.json.gz"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(EvidenceLedgerStorageError):
            load_evidence_ledger(self.manifest)

    def test_legacy_plain_json_remains_readable(self):
        self.manifest.write_text(json.dumps(self.ledger), encoding="utf-8")
        self.assertEqual(load_evidence_ledger(self.manifest), self.ledger)


if __name__ == "__main__":
    unittest.main()
