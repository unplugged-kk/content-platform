# Changelog

All notable changes to Reel Factory are documented in this file.

## [0.1.0] - 2026-12-07

### Added
- Phase 0 ecosystem audit (CEH, Video Factory, ContentForge, Agent Reach) and Instagram reference repository audit.
- Architecture documentation, ADRs, security model, integration status, roadmap, and operational runbook.
- `packages/ceh_catalog/`: strict `ceh-video-factory-catalog/2` consumer with SHA256 verification, fail-closed validation, empty-catalog graceful degradation, and provenance snapshots.
- Backend foundation: FastAPI, SQLAlchemy 2.0 (SQLite local-first / PostgreSQL production), full domain model, structured logging, and REST + SSE API.
- Specialist agent suite: Research, Strategy, Hook, Script, Editorial Critic, Visual Director, Caption, and Performance Analyst agents with persisted execution telemetry.
- Durable workflow engine with stage state machine, resume/retry, idempotency keys, and post-edit approval invalidation.
- Media production engine: `RendererAdapter` abstraction, real FFmpeg 1080x1920 H.264/AAC vertical MP4 renderer with preview/cover/subtitles and `ceh-artifact/1` manifests, plus Video Factory HyperFrames adapter bridge.
- Independent QA gate engine: Technical (ffprobe), Visual (black/freeze/safe-zone), Audio (ebur128 LUFS/peak/silence), Editorial, and Licence/Factual checks.
- Version-bound Approval Queue and Instagram Graph API publishing adapter with payload validation, idempotency, and mock-tested verification.
- Analytics and learning engine separating `OBSERVED`, `ESTIMATED`, `DERIVED`, and `UNAVAILABLE` metrics with account baselines and experiment recommendations.
- Creator Studio React + TypeScript + Vite frontend.
- Modular `skills/` library with metadata, provenance, and eval cases.
- Docker Compose configuration and comprehensive pytest test suite.
