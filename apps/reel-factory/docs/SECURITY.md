# Security & Operational Model

## Threat Model & Controls

1. **Untrusted CEH Catalog Input**
   - Strictly validated against `ceh-video-factory-catalog/2` (no unknown keys, no duplicate JSON keys, no NaN/Infinity, 2MB cap).
   - Whole-catalog SHA256 verified against an independently configured `REEL_FACTORY_CEH_TRUSTED_DIGEST` (never read from the catalog itself).
   - Guidance workflows (`workflow.kind == "guidance"`) are never executed as shell commands or code.
   - Skill metadata references are never auto-imported or executed.

2. **Safe Subprocess Execution**
   - All `ffmpeg`, `ffprobe`, and local TTS invocations use argument lists (`subprocess.run([...], shell=False)`), never `shell=True`.
   - File paths are normalized and confined inside `REEL_FACTORY_MEDIA_ROOT` with path-traversal checks (`Path.resolve().is_relative_to(...)`).

3. **Credential & Secret Hygiene**
   - Secrets (OAuth tokens, API keys) are loaded from environment variables only, never committed to git.
   - Structured log formatter redacts keys matching `token`, `secret`, `password`, `authorization`, `api_key`.
   - Instagram publishing is disabled by default (`REEL_FACTORY_INSTAGRAM_ENABLED=false`).

4. **Human Approval & Publishing Safety**
   - Publishing requires an `APPROVED` record matching the exact SHA256 digest of the render + caption payload.
   - Every publication uses a unique `idempotency_key` to prevent duplicate remote posts on timeout/retry.
   - Every external action writes an immutable `AuditEvent`.

5. **Data Retention & Backup**
   - SQLite DB (`data/reel_factory.db`) and `data/media/` can be backed up atomically via `sqlite3 .backup` + `rsync`.
   - Approved versions and audit events are append-only.
