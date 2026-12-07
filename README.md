# content-platform

Unified **Hybrid Polyglot Monorepo** consolidating the five repositories of the Content & AI Platform while preserving native toolchains, independent deployments, and strict bounded contexts.

## Architecture Overview

| Component | Target Path | Native Stack | Canonical Responsibility |
|---|---|---|---|
| **ContentForge** | `apps/contentforge/` | Node 20 · TS · Express 5 · React 18 · Postgres 16 | Discovery, research, strategy, editorial calendar, multi-channel publishing, observed analytics, auth |
| **Video Factory** | `apps/video-factory/` | Python 3.12 · Node 22 (`hyperframes@0.8.114`) · SQLite | Canonical media-production engine (HyperFrames, Remotion, MPT, FFmpeg, TTS/ASR, captions, QA) |
| **Reel Factory** | `apps/reel-factory/` | Python 3.12 (`uv`) · FastAPI · React 19 · SQLAlchemy | Short-form video creator workflow (briefs, hooks, immutable scripts, storyboards, review UX) |
| **CEH** | `apps/ceh/` | Python 3.11+ (`uv`) · PyYAML | Capability & skill governance registry, static security/licence review, `ceh-video-factory-catalog/2` |
| **AIOS** | `services/aios/` | Go 1.26 · `pgx/v5` · Postgres 17 | Domain-agnostic agent runtime control plane (tasks, runs, append-only events, dual-hash approvals) |
| **Shared Contracts** | `schemas/` | JSON Schema (Draft 2020-12) | Language-neutral cross-app contracts (`ceh-catalog.v2`, `ceh-artifact.v1`, `video-factory-job.v1`, `aios-task-approval.v1`) |

## Quick Commands

```bash
make doctor               # Verify local toolchains (git, python3, uv, node, go, ffmpeg, docker)
make status               # Show imported component status and git summary
make test-contracts       # Validate language-neutral JSON schemas and contract fixtures

# Phase 3: History-preserving migration (run locally with git access)
./tools/migrate-all.sh

# Per-app dev & test delegators (once Phase 3 imports complete)
make dev-contentforge     # apps/contentforge
make dev-video-factory    # apps/video-factory Creator Studio (:4310)
make dev-reel-factory     # apps/reel-factory FastAPI (:8000)
make dev-aios             # services/aios control plane (:8080)
make test                 # Run contract tests + all imported app native test suites
```

## Documentation Index

- **Audits (Phase 0)**: [Repository Audit](docs/audits/REPOSITORY-AUDIT.md) · [Capability Matrix](docs/audits/CAPABILITY-MATRIX.md) · [Duplication Analysis](docs/audits/DUPLICATION-ANALYSIS.md)
- **Architecture (Phase 1)**: [System Architecture](docs/architecture/SYSTEM-ARCHITECTURE.md) · [Bounded Contexts](docs/architecture/BOUNDED-CONTEXTS.md) · [Integration Architecture](docs/architecture/INTEGRATION-ARCHITECTURE.md) · [Data Ownership](docs/architecture/DATA-OWNERSHIP.md)
- **Decisions**: [ADRs](docs/decisions/)
- **Migration**: [Plan](docs/migration/PLAN.md) · [Sources](docs/migration/SOURCES.md) · [Ledger](docs/migration/MIGRATION-LEDGER.md) · [Validation Report](docs/migration/VALIDATION-REPORT.md)
- **Operations**: [Runbook](docs/operations/RUNBOOK.md)
