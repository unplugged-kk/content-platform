# Operations Runbook — Content Platform

- **Last Updated**: 2026-12-07

## 1. Independent Deployment & Rollback

Every component deploys and rolls back independently:

| Component | Deployment Target | Deploy Command | Rollback |
|---|---|---|---|
| **ContentForge** (`apps/contentforge`) | VPS (Docker Compose + Cloudflare Tunnel) | `cd apps/contentforge && CONTENTFORGE_ENV_FILE=$HOME/.contentos/contentforge.env make vps` | Revert git commit + `make vps`; restore Postgres dump if schema rolled back |
| **Video Factory** (`apps/video-factory`) | Apple Silicon Mac (local worker + Studio) | `cd apps/video-factory && ./contentos.sh factory-worker` | `git checkout <prev-sha> -- apps/video-factory` + restart worker; `hyperframes@0.8.114` stays pinned |
| **Reel Factory** (`apps/reel-factory`) | Local / Docker Compose (`:8000`) | `cd apps/reel-factory && docker compose up -d --build` | `docker compose down` + checkout previous image/commit |
| **AIOS** (`services/aios`) | Local Go binary (`:8080`) + Postgres 17 (`:55433`) | `cd services/aios && make build && make run` | Restart previous `bin/aiosd`; Postgres startup `Reconcile` safely marks lost runs |
| **CEH** (`apps/ceh`) | Local Governance CLI | `cd apps/ceh && uv sync` | `ceh upstream sync` pin rollback / git revert |

## 2. Backup & Restoration

- **ContentForge Postgres**:
  ```bash
  cd apps/contentforge && make backup
  # Restore drill:
  cd apps/contentforge && make restore FILE=backups/contentforge-<timestamp>.sql
  ```
- **AIOS Postgres**:
  ```bash
  pg_dump -h 127.0.0.1 -p 55433 -U aios aios_dev > aios-$(date +%Y%m%d-%H%M%S).sql
  ```
- **Video Factory**: Back up `$VIDEO_FACTORY_WORKSPACE` SQLite ledger and `$VIDEO_FACTORY_PUBLISH_DIR`. Never store media in Git.

## 3. Secret Hygiene & Security Gates

- **Never commit `.env`, OAuth tokens, or API keys.** Each app reads secrets from git-ignored env files or host secret stores (`~/.contentos/contentforge.env`, `~/.contentos/secrets/`, `~/.pi/agent/auth.json`).
- **CEH Fail-Closed Rule**: Consumers (`video-factory`, `reel-factory`) require an independently configured SHA256 digest for `catalog-v2.json` and fail closed on any mismatch or restricted licence.
- **ContentForge Safety**: `ENCRYPTION_KEY` is required in production; `SESSION_SECRET` fallback is refused; legacy `NULL user_id` backfill remains owner-only with a backup-first transaction plan.
- **Publishing Safety**: Live social publishing stays disabled by default in `video-factory` (`publish.enabled: false`) and `reel-factory` (`REEL_FACTORY_INSTAGRAM_ENABLED=false`).

## 4. Phase 8 Cutover Checklist (Required Before Retiring Original Repos)

- [ ] All 5 repositories imported via `tools/migrate-all.sh` with 0 tree diff and preserved commit history.
- [ ] All 6 path-aware GitHub Actions workflows green on `content-platform` `main`.
- [ ] `make test-contracts` passes locally and in CI.
- [ ] Independent build & smoke test verified for all 5 apps inside `content-platform`.
- [ ] ContentForge backup + restore drill completed and logged.
- [ ] Branch protection enabled on `content-platform` `main` requiring path-aware checks.
- [ ] Original 5 repositories marked read-only/archived **only after** explicit owner approval.
