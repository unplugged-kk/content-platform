"""Zero-dependency contract schema & fixture validation suite for content-platform."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS_DIR = ROOT / "schemas"


def canonical_sha256(value: dict) -> str:
    payload = {k: v for k, v in value.items() if k != "digest"}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class TestSharedSchemas(unittest.TestCase):
    EXPECTED_SCHEMAS = (
        "ceh-catalog.v2.schema.json",
        "ceh-artifact.v1.schema.json",
        "video-factory-job.v1.schema.json",
        "aios-task-approval.v1.schema.json",
    )

    def test_all_schemas_are_valid_json_with_draft_2020_12(self) -> None:
        for filename in self.EXPECTED_SCHEMAS:
            path = SCHEMAS_DIR / filename
            self.assertTrue(path.exists(), f"Missing schema: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc.get("$schema"), "https://json-schema.org/draft/2020-12/schema")
            self.assertIn("$id", doc)
            self.assertIn("title", doc)

    def test_ceh_catalog_v2_empty_catalog_digest_matches_live_ceh(self) -> None:
        # Matches verified live creative-engineering-hub/integrations/video-factory/catalog-v2.json
        empty_catalog = {
            "schema": "ceh-video-factory-catalog/2",
            "generated": "2026-11-10T16:31:37+00:00",
            "entries": [],
            "digest": "11ef940259fddbb642ed9545579c4be1592cd34155b81709651be7aaed9cc9da",
        }
        self.assertEqual(canonical_sha256(empty_catalog), empty_catalog["digest"])

    def test_video_factory_job_contract_v1_required_fields(self) -> None:
        schema = json.loads((SCHEMAS_DIR / "video-factory-job.v1.schema.json").read_text(encoding="utf-8"))
        req_def = schema["$defs"]["JobRequest"]
        expected_required = {
            "contractVersion",
            "jobId",
            "title",
            "format",
            "brief",
            "script",
            "storyboard",
            "voice",
            "render",
            "durationMs",
        }
        self.assertEqual(set(req_def["required"]), expected_required)
        self.assertEqual(schema["$defs"]["format"]["enum"], ["9:16", "16:9", "1:1"])
        self.assertEqual(schema["$defs"]["language"]["enum"], ["en", "hi", "hi-en", "or"])

    def test_aios_approval_contract_requires_dual_hashes_and_expiry(self) -> None:
        schema = json.loads((SCHEMAS_DIR / "aios-task-approval.v1.schema.json").read_text(encoding="utf-8"))
        required = set(schema["$defs"]["ApprovalRecord"]["required"])
        self.assertTrue({"payload_hash", "action_hash", "policy_version", "expires_at"}.issubset(required))

    def test_if_ceh_imported_live_catalog_matches_schema_version(self) -> None:
        live_cat = ROOT / "apps" / "ceh" / "integrations" / "video-factory" / "catalog-v2.json"
        if not live_cat.exists():
            self.skipTest("apps/ceh not yet imported (Phase 3 pending)")
        doc = json.loads(live_cat.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "ceh-video-factory-catalog/2")
        self.assertEqual(canonical_sha256(doc), doc["digest"])


if __name__ == "__main__":
    unittest.main()
