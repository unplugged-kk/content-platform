# Operational Runbook

## Local Development

```bash
# 1. Install Python dependencies
uv sync

# 2. Start FastAPI backend
uv run uvicorn reel_factory.api.main:app --reload --port 8000

# 3. Start Creator Studio frontend
cd frontend && npm install && npm run dev
```

## Running Verification Tests

```bash
uv run pytest -v
cd frontend && npm run build
```

## Enabling CEH Catalog Integration

1. Inspect `../creative-engineering-hub/integrations/video-factory/catalog-v2.json`.
2. Review its contents and copy the verified `digest` SHA256 into `.env`:
   ```bash
   REEL_FACTORY_CEH_ENABLED=true
   REEL_FACTORY_CEH_CATALOG_PATH=../creative-engineering-hub/integrations/video-factory/catalog-v2.json
   REEL_FACTORY_CEH_TRUSTED_DIGEST=<independently-reviewed-sha256>
   ```
3. Check `GET /api/v1/integrations/ceh` to confirm `available: true` and inspect loaded capabilities.

## Backup & Restore (SQLite)

```bash
# Backup
sqlite3 data/reel_factory.db ".backup data/reel_factory.backup.db"
rsync -a data/media/ data/media_backup/

# Restore
cp data/reel_factory.backup.db data/reel_factory.db
```

## Workflow Recovery

- Failed or interrupted workflow runs can be resumed via `POST /api/v1/workflows/{run_id}/resume`.
- Already `SUCCEEDED` stages are skipped idempotently; failed stages retry cleanly.
- Editing a script or re-rendering automatically invalidates prior approvals so stale content cannot be published.
