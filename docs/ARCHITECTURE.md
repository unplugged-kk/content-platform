# Reel Factory Architecture

## System Overview

Reel Factory is a modular monolith with strict internal boundaries, designed for local-first operation today and independent worker scaling later.

```
┌────────────────────────────────────────────────────────────────────────────┐
│                   Creative Engineering Hub (Read-Only)                     │
│  ceh-video-factory-catalog/2 (SHA256-pinned, fail-closed, empty-safe)      │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │ packages/ceh_catalog/
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                     Creator Studio (React + TS + Vite)                     │
│  Overview · Ideas · Research · Studio · Runs · Approvals · Analytics · CEH │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │ REST + SSE (/api/v1)
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                    Reel Factory API & Core (FastAPI)                       │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────────────────┐ │
│  │  Specialist  │  │ Durable Workflow │  │ Independent Quality Gate     │ │
│  │  Agents (8)  │  │ Engine (Local /  │  │ Engine (Technical, Visual,   │ │
│  │  + Telemetry │  │ Temporal-ready)  │  │ Audio, Editorial, Licence)   │ │
│  └──────────────┘  └──────────────────┘  └──────────────────────────────┘ │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────────────────┐ │
│  │ Media Engine │  │ Approval Queue   │  │ Platform Adapters            │ │
│  │ FFmpeg +     │  │ (Immutable Ver.  │  │ (Instagram Graph API,        │ │
│  │ HyperFrames  │  │  Digest Bound)   │  │  YouTube planned)            │ │
│  └──────────────┘  └──────────────────┘  └──────────────────────────────┘ │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │ Analytics & Learning (OBSERVED / ESTIMATED / DERIVED / UNAVAILABLE)  │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │ SQLAlchemy 2.0
                                     ▼
                  SQLite (local dev) / PostgreSQL (prod)
                  + Local Media Store (S3-interface ready)
```

## Module Boundaries

1. **`packages/ceh_catalog/`** — Zero-dependency Python package implementing `ceh-video-factory-catalog/2` validation, independent SHA256 digest verification, capability selection, and provenance snapshots. Fails closed on any integrity/schema/licence violation and degrades gracefully when disabled or empty.
2. **`backend/reel_factory/models.py`** — Normalized relational domain model covering workspaces, creator/brand profiles, social accounts, content pillars, campaigns, ideas, research sources, briefs, hook variants, immutable script versions, storyboards/scenes, assets/provenance, audio tracks, captions, render projects/renders, quality reports, workflow runs/stages, version-bound approvals, publications, analytics snapshots, experiments, agent executions, and audit events.
3. **`backend/reel_factory/agents/`** — Eight single-responsibility specialist agents (`ResearchAgent`, `StrategyAgent`, `HookAgent`, `ScriptAgent`, `EditorialCriticAgent`, `VisualDirectorAgent`, `CaptionAgent`, `PerformanceAnalystAgent`) using typed Pydantic schemas and persisting every call's provider, model, prompt version, latency, cost, and outputs.
4. **`backend/reel_factory/workflow/`** — Explicit `WorkflowEngine` interface with a persistent local SQL-backed executor supporting stage state machines (`PENDING`, `READY`, `RUNNING`, `SUCCEEDED`, `FAILED`, `BLOCKED`, `CANCELLED`, `SKIPPED`, `AWAITING_APPROVAL`), idempotent resume/retry, and post-edit approval invalidation. Designed so a Temporal worker can implement the same interface without changing domain logic.
5. **`backend/reel_factory/media/`** — `RendererAdapter` abstraction with:
   - `FFmpegRendererAdapter`: real 1080x1920 30fps H.264/AAC vertical MP4 generation with kinetic typography overlays, safe-zone compliance, voiceover muxing, SRT captions, low-res preview MP4, cover PNG, and `ceh-artifact/1` `manifest.json` + `sources.json` + `render-log.json`.
   - `HyperFramesRendererAdapter`: read-only bridge to `~/git/video-factory` HyperFrames workflows when present.
6. **`backend/reel_factory/qa/`** — Independent `QualityGateEngine` executing real `ffprobe`/`ffmpeg` checks (`ebur128`, `blackdetect`, `freezedetect`, stream/codec/resolution/fps/duration validation) plus editorial and licence/factual gates. Critical `FAIL` or `UNKNOWN` statuses hard-block approval and publishing.
7. **`backend/reel_factory/publishing/`** — `PlatformAdapter` interface with `InstagramPlatformAdapter` enforcing verified approval-version binding, payload validation, idempotency keys, and remote status reconciliation. Disabled by default until credentials and explicit approval are provided.
8. **`backend/reel_factory/analytics/`** — Observed metric ingestion, account-specific baseline computation, pattern breakdown, and experiment recommendations. Strictly separates `OBSERVED`, `ESTIMATED`, `DERIVED`, and `UNAVAILABLE`.
