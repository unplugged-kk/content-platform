"""Contract and trust-verification tests for `packages/ceh_catalog/`."""
from __future__ import annotations

import json
from pathlib import Path

from ceh_catalog import (
    CEHIntegrationService,
    load_catalog,
    seal_catalog,
    seal_entry,
    select_capabilities,
)


def _sample_entry(entry_id: str = "cap.kinetic.type", **overrides) -> dict:
    base = {
        "id": entry_id,
        "name": "Kinetic Typography Reel",
        "description": "High-contrast kinetic typography composition guidance.",
        "version": "1.0.0",
        "status": "APPROVED",
        "capabilities": ["kinetic-typography", "reel"],
        "categories": ["motion-graphics"],
        "tags": ["typography", "vertical"],
        "resources": [
            {
                "id": "CEH-0014",
                "url": "https://github.com/example/kinetic-type",
                "pinned_commit": "a" * 40,
            }
        ],
        "skills": [
            {
                "name": "kinetic-type-planning",
                "version": "1.0.0",
                "digest": "b" * 64,
            }
        ],
        "approval": {
            "status": "APPROVED",
            "by": "operator",
            "at": "2026-11-10T16:00:00+00:00",
            "evidence": ["reports/CEH-0014/approval.md"],
        },
        "licence": {
            "spdx": "MIT",
            "commercial": True,
            "restrictions": [],
            "review_evidence": ["reports/CEH-0014/licence.md"],
        },
        "requirements": {
            "runtimes": {"python": ">=3.12.0"},
            "dependencies": {"ffmpeg": ">=6.0.0"},
        },
        "renderers": ["ffmpeg", "hyperframes"],
        "agents": ["cursor", "claude-code"],
        "inputs": {"script": {"type": "string", "required": True}},
        "outputs": ["mp4"],
        "assets": [
            {
                "id": "inter-font",
                "required": False,
                "attribution": "Rasmus Andersson",
                "licence": "OFL-1.1",
            }
        ],
        "compatibility": {"languages": ["en"], "output_formats": ["9:16"]},
        "evaluation": {
            "evidence": ["reports/CEH-0014/eval.md"],
            "benchmarks": ["reports/CEH-0014/bench.json"],
            "visual_quality": 4.5,
            "performance": 4.2,
        },
        "limitations": ["English typography verified only"],
        "deprecation": {"deprecated": False, "replacement": None, "reason": ""},
        "workflow": {"kind": "guidance", "steps": ["Plan scene beats", "Align captions"]},
    }
    base.update(overrides)
    return seal_entry(base)


def test_real_upstream_empty_ceh_catalog_loads_gracefully():
    upstream = Path("/Users/kishore/git/creative-engineering-hub/integrations/video-factory/catalog-v2.json")
    if not upstream.exists():
        return
    raw = json.loads(upstream.read_text(encoding="utf-8"))
    svc = CEHIntegrationService(enabled=True, catalog_path=upstream, trusted_digest=raw["digest"])
    st = svc.status()
    assert st.available is True
    assert st.is_empty is True
    assert st.mode == "connected_empty_catalog"
    assert "ffmpeg-vertical-render" in st.native_capabilities


def test_valid_catalog_loads_and_selects_capabilities(tmp_path: Path):
    entry = _sample_entry()
    doc = seal_catalog([entry], generated="2026-12-07T00:00:00+00:00")
    cat_path = tmp_path / "catalog-v2.json"
    cat_path.write_text(json.dumps(doc), encoding="utf-8")

    loaded = load_catalog(cat_path, enabled=True, expected_digest=doc["digest"])
    assert loaded["available"] is True
    assert len(loaded["entries"]) == 1

    sel = select_capabilities(
        loaded["catalog"],
        task="create kinetic typography reel",
        renderer="ffmpeg",
        runtimes={"python": "3.12.5"},
        dependencies={"ffmpeg": "7.1.0"},
        inputs={"script": "Hello world"},
        language="en",
        output_format="9:16",
    )
    assert sel["errors"] == []
    assert len(sel["selected"]) == 1
    assert sel["selected"][0]["id"] == "cap.kinetic.type"


def test_fail_closed_on_tampered_digest_or_missing_trust(tmp_path: Path):
    doc = seal_catalog([_sample_entry()], generated="2026-12-07T00:00:00+00:00")
    cat_path = tmp_path / "catalog-v2.json"
    cat_path.write_text(json.dumps(doc), encoding="utf-8")

    # Disabled
    assert load_catalog(cat_path, enabled=False, expected_digest=doc["digest"])["available"] is False
    # Missing trusted digest
    assert load_catalog(cat_path, enabled=True, expected_digest=None)["available"] is False
    # Wrong trusted digest
    assert load_catalog(cat_path, enabled=True, expected_digest="0" * 64)["available"] is False

    # Mutated entry without updating digest
    doc["entries"][0]["name"] = "Tampered Name"
    cat_path.write_text(json.dumps(doc), encoding="utf-8")
    res = load_catalog(cat_path, enabled=True, expected_digest=doc["digest"])
    assert res["available"] is False
    assert any("digest mismatch" in err for err in res["errors"])


def test_rejects_restricted_licence_duplicate_ids_and_unknown_fields(tmp_path: Path):
    # Restricted non-commercial licence
    bad_lic = _sample_entry(
        licence={
            "spdx": "CC-BY-NC-4.0",
            "commercial": True,
            "restrictions": [],
            "review_evidence": ["rev.md"],
        }
    )
    doc1 = seal_catalog([bad_lic], generated="2026-12-07T00:00:00+00:00")
    p1 = tmp_path / "c1.json"
    p1.write_text(json.dumps(doc1), encoding="utf-8")
    r1 = load_catalog(p1, enabled=True, expected_digest=doc1["digest"])
    assert r1["available"] is False
    assert any("restricted" in e for e in r1["errors"])

    # Duplicate capability IDs across versions
    e_v1 = _sample_entry("cap.dup", version="1.0.0")
    e_v2 = _sample_entry("cap.dup", version="1.1.0")
    doc2 = seal_catalog([e_v1, e_v2], generated="2026-12-07T00:00:00+00:00")
    p2 = tmp_path / "c2.json"
    p2.write_text(json.dumps(doc2), encoding="utf-8")
    r2 = load_catalog(p2, enabled=True, expected_digest=doc2["digest"])
    assert r2["available"] is False
    assert any("duplicate" in e for e in r2["errors"])

    # Unknown top-level field
    doc3 = seal_catalog([], generated="2026-12-07T00:00:00+00:00")
    doc3["evil_exec"] = "rm -rf /"
    p3 = tmp_path / "c3.json"
    p3.write_text(json.dumps(doc3), encoding="utf-8")
    assert load_catalog(p3, enabled=True, expected_digest=doc3["digest"])["available"] is False
