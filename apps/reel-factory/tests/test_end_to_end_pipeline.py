"""End-to-end tests covering domain API, agents, real FFmpeg render, QA gates, approvals, publishing & analytics."""
from __future__ import annotations

import json
from pathlib import Path

import httpx

from reel_factory.publishing import InstagramPlatformAdapter, PublishPayload


def test_full_vertical_slice_idea_to_mp4_qa_approval_publish_analytics(client):
    # 1. Health & CEH status
    assert client.get("/api/v1/health").json()["status"] == "ok"
    ceh = client.get("/api/v1/integrations/ceh").json()
    assert ceh["status"]["mode"] == "disabled_native_only"

    # 2. Workspace, Creator Profile, Idea
    ws = client.post("/api/v1/workspaces", json={"name": "Creator Lab", "slug": "creator-lab"}).json()
    prof = client.post(
        "/api/v1/profiles",
        json={
            "workspace_id": ws["id"],
            "display_name": "Kishore",
            "niche": "AI Engineering",
            "target_audience": "software builders",
        },
    ).json()
    idea = client.post(
        "/api/v1/ideas",
        json={
            "workspace_id": ws["id"],
            "creator_profile_id": prof["id"],
            "title": "Why deterministic QA gates beat blind AI publishing",
            "raw_input": "Most automation pipelines render and post without checking audio loudness, resolution, or approval digests. Independent ffprobe QA catches broken videos before your audience sees them.",
            "target_platform": "instagram",
            "target_duration_sec": 25,
        },
    ).json()

    # 3. Run full end-to-end production pipeline (real FFmpeg render + independent QA)
    run_resp = client.post(f"/api/v1/ideas/{idea['id']}/run", json={"renderer": "ffmpeg", "auto_render": True})
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    assert run_data["run"]["status"] == "AWAITING_APPROVAL"

    # 4. Inspect Studio artifacts
    studio = client.get(f"/api/v1/ideas/{idea['id']}/studio").json()
    assert len(studio["sources"]) >= 2
    assert len(studio["hooks"]) == 3
    assert len(studio["scripts"]) == 1
    assert len(studio["storyboards"]) == 1
    assert len(studio["renders"]) == 1
    assert len(studio["quality_reports"]) == 1
    assert len(studio["captions"]) == 1

    render = studio["renders"][0]
    assert render["width"] == 1080
    assert render["height"] == 1920
    assert render["duration_sec"] > 2.0
    assert Path(render["output_mp4_path"]).exists()
    assert Path(render["preview_mp4_path"]).exists()
    manifest_path = Path(render["project_dir"]) / "manifest.json"
    assert manifest_path.exists()
    assert json.loads(manifest_path.read_text())["schema"] == "ceh-artifact/1"

    qa = studio["quality_reports"][0]
    assert qa["blocks_approval"] is False
    assert qa["overall_status"] in ("PASS", "WARN")

    # 5. Digest mismatch approval is rejected (409)
    bad_apr = client.post(
        f"/api/v1/ideas/{idea['id']}/approvals",
        json={
            "target_type": "final_publish",
            "target_id": render["id"],
            "content_digest": "0" * 64,
            "decision": "APPROVED",
            "actor": "kishore",
        },
    )
    assert bad_apr.status_code == 409

    # 6. Exact version-bound approval succeeds
    apr = client.post(
        f"/api/v1/ideas/{idea['id']}/approvals",
        json={
            "target_type": "final_publish",
            "target_id": render["id"],
            "content_digest": render["artifact_digest"],
            "decision": "APPROVED",
            "actor": "kishore",
            "note": "Checked video, captions, and QA report.",
        },
    )
    assert apr.status_code == 201
    apr_data = apr.json()

    # 7. Dry-run publish + idempotent replay
    pub1 = client.post(
        f"/api/v1/ideas/{idea['id']}/publish",
        json={
            "render_id": render["id"],
            "caption_id": studio["captions"][0]["id"],
            "approval_id": apr_data["id"],
            "platform": "instagram",
            "idempotency_key": "idem_test_001",
            "dry_run": True,
        },
    )
    assert pub1.status_code == 201
    assert pub1.json()["publication"]["status"] == "DRY_RUN"
    assert pub1.json()["idempotent_replay"] is False

    pub2 = client.post(
        f"/api/v1/ideas/{idea['id']}/publish",
        json={
            "render_id": render["id"],
            "caption_id": studio["captions"][0]["id"],
            "approval_id": apr_data["id"],
            "platform": "instagram",
            "idempotency_key": "idem_test_001",
            "dry_run": True,
        },
    )
    assert pub2.status_code == 201
    assert pub2.json()["idempotent_replay"] is True

    # 8. Editing script creates new immutable version & invalidates prior approvals
    edit_res = client.put(
        f"/api/v1/ideas/{idea['id']}/script",
        json={
            "hook_text": "Updated hook after review.",
            "context_text": "Context.",
            "main_message": "Main revised message.",
            "cta_text": "Save this.",
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["script"]["version"] == 2
    assert edit_res.json()["invalidated_approvals"] == 1

    # Attempting to publish again with the invalidated approval must be rejected (403)
    pub_blocked = client.post(
        f"/api/v1/ideas/{idea['id']}/publish",
        json={
            "render_id": render["id"],
            "approval_id": apr_data["id"],
            "platform": "instagram",
            "idempotency_key": "idem_test_002",
            "dry_run": True,
        },
    )
    assert pub_blocked.status_code == 403

    # 9. Analytics: ESTIMATED metrics do not pollute OBSERVED baselines; OBSERVED metrics drive learning
    pub_id = pub1.json()["publication"]["id"]
    client.post(
        "/api/v1/analytics/ingest",
        json={
            "publication_id": pub_id,
            "source_classification": "ESTIMATED",
            "views": 999999,
            "likes": 50000,
        },
    )
    summary_before = client.get("/api/v1/analytics/summary").json()
    assert summary_before["observed_count"] == 0
    assert summary_before["baselines"]["classification"] == "UNAVAILABLE"

    client.post(
        "/api/v1/analytics/ingest",
        json={
            "publication_id": pub_id,
            "source_classification": "OBSERVED",
            "views": 4200,
            "reach": 3500,
            "likes": 210,
            "comments": 18,
            "shares": 35,
            "saves": 92,
        },
    )
    summary_after = client.get("/api/v1/analytics/summary").json()
    assert summary_after["observed_count"] == 1
    assert summary_after["baselines"]["median_views"] == 4200.0
    assert summary_after["baselines"]["classification"] == "DERIVED"
    assert len(summary_after["patterns"]) == 1


def test_instagram_adapter_mocked_live_transport_and_timeout_safety(tmp_path: Path):
    dummy_mp4 = tmp_path / "reel.mp4"
    dummy_mp4.write_bytes(b"fake-mp4-bytes")

    def _ok_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/media"):
            return httpx.Response(200, json={"id": "container_123"})
        if request.url.path.endswith("/media_publish"):
            return httpx.Response(200, json={"id": "ig_media_987"})
        return httpx.Response(404)

    mock_client = httpx.Client(transport=httpx.MockTransport(_ok_handler))
    adapter = InstagramPlatformAdapter(
        enabled=True,
        access_token="test-token",
        account_id="acct_42",
        http_client=mock_client,
    )
    payload = PublishPayload(
        render_id="rnd_1",
        media_path=str(dummy_mp4),
        caption="Test Reel #reels",
        artifact_digest="a" * 64,
        width=1080,
        height=1920,
        duration_sec=20.0,
        idempotency_key="idem_mock_1",
        dry_run=False,
    )
    res = adapter.publish(payload)
    assert res["status"] == "PUBLISHED"
    assert res["remote_post_id"] == "ig_media_987"

    # Timeout must return UNKNOWN (never blind retry)
    def _timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    timeout_adapter = InstagramPlatformAdapter(
        enabled=True,
        access_token="test-token",
        account_id="acct_42",
        http_client=httpx.Client(transport=httpx.MockTransport(_timeout_handler)),
    )
    t_res = timeout_adapter.publish(payload)
    assert t_res["status"] == "UNKNOWN"
