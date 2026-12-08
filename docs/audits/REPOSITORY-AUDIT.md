# Repository Audit Report (Phase 0)

- **Audit Date**: 2026-12-07
- **Mode**: Read-only inspection of live local clones (`origin/main` verified via `.git/refs/`)
- **Auditor**: Principal Software Architect / Consolidation Agent

---

## 1. Source Repository Inventory & Exact Baseline SHAs

| Repository | GitHub URL | Default Branch | Local `main` == `origin/main` | Exact `main` SHA | Local HEAD Note | Submodules / LFS |
|---|---|---|---|---|---|---|
| **ContentForge** | `https://github.com/unplugged-kk/ContentForge` | `main` | Yes | `68dc6ed56160d58acdad1bf0e5857beafb4c2fc8` | On `main`; tag `rc-33-design-verified`; 1 local stash (`phase-33.7 wip`) | None |
| **Video Factory** | `https://github.com/unplugged-kk/video-factory` | `main` | Yes | `460c662a5c974ef052fc950ac2fea5526dca1237` | On `main`; multiple feature branches & external worktrees (`feat/phase2-foundation`, `codex/ceh-catalog-consumer`) | None |
| **Reel Factory** | `https://github.com/unplugged-kk/reel-factory` | `main` | Yes | `bc770cab13eca4fbd21eaf43a1400073356a0395` | On `main`; clean v0.1.0 MVP built 2026-12-07 | None |
| **AIOS** | `https://github.com/unplugged-kk/aios` | `main` | Yes | `133401495730b7ae10c377b31027bf770d5520bd` | On `main`; `collab/chatgpt` branch; `bin/aiosd` build artifact present locally | None |
| **Creative Engineering Hub (CEH)** | `https://github.com/unplugged-kk/creative-engineering-hub` | `main` | Yes | `ad1e1333df230df8dfbef190d90359be832e5667` | **WARNING**: Local working tree is checked out on `feat/video-pipeline-toolkit` (`f16a53b4050cf7d4c6e293326483272cc2697cfa`) containing heavy local `lab/pipeline/envs/demucs` & `.mp4` work files | None |
| **content-platform** (target) | `https://github.com/unplugged-kk/content-platform` | `main` | Yes | `8c79b2a623d4aeaadc7ba0eb87a1a14c0262f24a` | Empty shell (`README.md` only) | None |

---

## 2. Individual Repository Audits

### 2.1 ContentForge (`apps/contentforge`)

- **Primary Purpose**: Multi-channel content discovery, research, strategy, editorial authoring, scheduling, publishing, analytics, and bounded-autonomy learning platform.
- **Stack**: Node 20, TypeScript 5.6, Express 5, React 18, Vite 7, Tailwind CSS 4, Drizzle ORM (`0.39.3`), PostgreSQL 16, `pg-boss` (job queue), `node-cron` (scheduler), CopilotKit `1.72.0` (AG-UI display-only).
- **Database & Storage**: 36 ordered Drizzle SQL migrations (`0000_init.sql` – `0035_auth0_subject.sql`). Strict owner isolation (`DEC-14`: legacy `NULL user_id` rows hidden pending owner-only backfill).
- **Auth & Security**: Auth0 (`@auth0/auth0-react`, `jose`), Passport (`passport-google-oauth20`, `passport-local`), `connect-pg-simple` sessions, Helmet, CSRF, `express-rate-limit`, SSRF protection (`server/security/ssrf.ts`), AES-256-GCM encryption (`ENCRYPTION_KEY`) for stored AI/social credentials.
- **External Integrations**:
  - Social publishing: X, LinkedIn, Instagram, Threads, YouTube (`server/social/*`).
  - AI providers: Multi-provider router (`server/ai/router.ts`, `probe.ts`) with probe-confirmed Responses API detection and no silent fallback.
  - Video Factory: Transport-neutral `video-factory.contract.v1` (`server/content/videoFactoryContract.ts`, `videoFactoryTransport.ts`, `videoFactoryProvider.ts`) mounted via operator compose overlay `~/.contentos/compose/contentforge.video-factory.yml`.
- **Deployment & CI**: Multi-stage `Dockerfile` (Node 20 Alpine + `yt-dlp`), `docker-compose.yml` + `local`/`vps` overlays + Cloudflare Tunnel, `Makefile` with `backup`/`restore` targets. GitHub Actions: `e2e.yml` (4 jobs: `unit`, `db`, `playwright`, `live` — all blocking) + `migration-guard.yml`.
- **Tests**: ~1,305 unit tests, 389 DB integration tests, 276 Playwright E2E tests, plus durable-state `script/e2e-live.mjs` harness (SIGKILL recovery).
- **Maturity**: **Production-Ready Core** (with caveats: Phase 24 voice corpus is empty and blocked on owner samples; `NULL user_id` backfill is owner-only; `site/postiz-*.ts` is unmounted legacy).
- **Technical Debt**:
  - Dual content pipelines kept side by side (legacy `posts`/`tweets` for Queue/Calendar vs. Story -> Artifact -> Publication for Create Studio/Agent).
  - Unmerged branches (`work/productization-mvp`, `phase-33.*`) and `stash@{0}` on local checkout.

---

### 2.2 Video Factory (`apps/video-factory`)

- **Primary Purpose**: Local-first canonical media-production engine turning specs/topics/scripts into captioned, QA-verified MP4s on Apple Silicon (and Linux for English).
- **Stack**: Python 3.12 (`~/.contentos/venv`, PyYAML, numpy, pytest), Node 22 (`hyperframes` strictly pinned at `0.8.114` in `package.json`), Vanilla ES modules local Creator Studio (`127.0.0.1:4310`), FFmpeg/ffprobe (`/opt/homebrew/bin`), `whisper.cpp`, Kokoro TTS, Chatterbox MLX, Docker Compose for MoneyPrinterTurbo (`:8501`/`:8081`) & OpenMontage Backlot (`:4750`).
- **Database & Storage**: SQLite ledger (`contentos/ledger.py`). Strict out-of-repo storage rule: `$VIDEO_FACTORY_WORKSPACE` (`~/Desktop/VideoFactory-Workspace`) for intermediates, `$VIDEO_FACTORY_PUBLISH_DIR` (`~/Desktop/Video-Publishing/ready/`) for validated finals + `.publish.json` sidecars.
- **Workflow & Safety**: Artifact-first resumable pipeline (`brief > script > voice > compose > render > qa > package > export > publish`). Digest-bound human approval gates (`SCRIPT_APPROVED`, `PRODUCTION_APPROVED`). Ledger `renders` attestation verified before export. Publishing is DRY_RUN only (`publish.enabled: false`).
- **External Integrations**:
  - ContentForge Exchange Worker (`contentos/adapters/v1/factory_worker.mjs`, `exchange.mjs`): watches `~/.contentos/exchange`, runs child process groups, writes heartbeat, serves readiness `manifest.json` on `:4300`.
  - CEH Catalog Consumer (`contentos/ceh_contract.py`, `ceh_catalog.py`): opt-in, fail-closed `ceh-video-factory-catalog/2` reader.
  - Jev triage adapter (`contentos jev status|triage`): fails open to `watch`, requires `CONTENTFORGE_COOKIE`.
- **CI & Tests**: `.github/workflows/ci.yml` on `macos-latest` running `pytest` (1,084–1,224 tests) and `node --test contentos/adapters/v1/*.test.mjs` (66–91 tests); 6 Playwright journeys (`npx playwright test`).
- **Maturity**: **Production-Ready Media Engine (English)**; Hindi/Hinglish `experimental`; Odia `blocked`; MPT local staging mock-verified; OpenMontage manual handoff only; Phase 2 hardening (`PF-05`/`PF-22`) parked on `feat/phase2-foundation`.
- **Technical Debt**:
  - No `pyproject.toml` (relies on bootstrap scripts and `~/.contentos/venv`).
  - `look/1` presets (30 looks, 27 effects) exist as data, 17 compile to `scenekit`, 13 blocked; named look does not yet drive all renderers.
  - Local Creator Studio overlaps conceptually with ContentForge and Reel Factory Studio UIs.

---

### 2.3 Reel Factory (`apps/reel-factory`)

- **Primary Purpose**: Creator-facing short-form video (Instagram Reels / YouTube Shorts) production workspace: intake -> research -> brief -> hooks -> script -> editorial critique -> storyboard -> render -> QA -> version-bound approval -> publish -> observed analytics.
- **Stack**: Python 3.12+ (`uv`, `pyproject.toml`, Hatchling), FastAPI, Pydantic v2, SQLAlchemy 2.0 (SQLite dev / Postgres prod), React 19 + TypeScript + Vite 6 frontend (`frontend/`).
- **Database & Storage**: 18 normalized SQLAlchemy models (`Workspace`, `CreatorProfile`, `ContentPillar`, `SocialAccount`, `Campaign`, `ContentIdea`, `ResearchSource`, `ContentBrief`, `HookVariant`, `ScriptVersion`, `Storyboard`, `Asset`, `CaptionRecord`, `Render`, `QualityReport`, `WorkflowRun`, `WorkflowStage`, `Approval`, `Publication`, `AnalyticsSnapshot`, `Experiment`, `AgentExecution`, `AuditEvent`).
- **Workflow & Safety**: `LocalWorkflowEngine` (Temporal-ready ABC) with edit-triggered approval invalidation (`invalidate_approvals_for_idea`), immutable `content_digest` binding, path-traversal guards on media serving, secret redaction.
- **External Integrations**:
  - `packages/ceh_catalog/`: stdlib-only `ceh-video-factory-catalog/2` validator (duplicates `video-factory/contentos/ceh_contract.py`).
  - `HyperFramesRendererAdapter`: read-only detection bridge to `~/git/video-factory`.
  - `InstagramPlatformAdapter`: disabled by default (`REEL_FACTORY_INSTAGRAM_ENABLED=false`), mock-verified.
- **Deployment & CI**: `Dockerfile`, `docker-compose.yml` (Postgres 16 + FastAPI), **no GitHub Actions CI yet**.
- **Tests**: 6 pytest tests (`test_ceh_catalog.py`, `test_end_to_end_pipeline.py`) including real FFmpeg 1080x1920 render + QA; `tsc && vite build` passes.
- **Maturity**: **Early MVP / Prototype (v0.1.0)**. Clean domain modeling and safety invariants, but specialist agents are deterministic local stubs (`deterministic-v1`), no authentication/multi-user isolation, and no live LLM/publishing wiring.
- **Technical Debt**:
  - Duplicates FFmpeg rendering and `ffprobe`/`ebur128`/`blackdetect` QA already mature in `video-factory`.
  - Duplicates Instagram publishing and analytics/learning concepts already mature in `ContentForge`.
  - Duplicates `ceh-video-factory-catalog/2` parser from `video-factory`.

---

### 2.4 AIOS (`services/aios`)

- **Primary Purpose**: Domain-agnostic personal AI Agent Operating System control plane governing agent runtimes, tasks, runs, append-only event streams, dual-hash fail-closed approvals, transactional outbox, and crash reconciliation.
- **Stack**: Go `1.26.10`, single third-party dependency (`github.com/jackc/pgx/v5`), PostgreSQL 17 (`internal/store/migrations/0001_init.sql`).
- **Architecture**: `cmd/aiosd` binary, `internal/store`, `internal/runtime` (`fake` + `piadapter`), `internal/engine`, `internal/api` (REST + SSE with `after` cursor replay + `/health` page).
- **Guarantees Enforced in Code & DB**:
  - PL/pgSQL triggers enforce append-only `events` and immutable `approvals` (dual SHA256 hashes: `payload_hash` + `action_hash`, `policy_version`, DB-clock `expires_at`).
  - Transactional event + outbox writes; producer `event_key` idempotency; cooperative-then-SIGKILL cancellation; startup reconciliation (`Reconcile`).
- **Deployment & CI**: Local binary (`make build`, `make dev-db` on Postgres `:55433`, `make run` on `:8080`). **No Dockerfile, no GitHub Actions CI, no auth layer yet.**
- **Tests**: 18 Go tests (`store` 3, `engine` 10, `api` 3, `piadapter` 2) + `./scripts/e2e.sh` + SIGKILL restart probe.
- **Maturity**: **Solid Phase 2 Core Slice** (Phases 3–7 — UI, scheduler, knowledge index, cost ledger, additional runtime adapters — not started). Zero content-domain coupling.
- **Technical Debt**: `bin/aiosd` compiled artifact in local tree; `knowledge-library/ai-agent-os-video/` contains large git-ignored media locally (tracked analysis JSON/MD only).

---

### 2.5 Creative Engineering Hub (`apps/ceh`)

- **Primary Purpose**: Permanent governance registry, static security/licence analyzer, upstream pin tracker, and skills library for creative technology (repos, renderers, skills, MCP servers, models).
- **Stack**: Python 3.11+ (`uv`, `pyproject.toml`, Hatchling), `pyyaml>=6.0.2`, `pytest>=8.3`. CLI entrypoint: `ceh`.
- **Architecture**: Data-driven YAML registry (`registry/resources/CEH-NNNN.yaml`, `policies/policy.yaml`), static-only inspection (`ceh/analyze.py`, `sources.py`), lifecycle state machine (`DISCOVERED -> ... -> APPROVED -> PRODUCTION`), catalog exporter (`integrations/video-factory/catalog-v2.json`, currently valid and empty `entries: []`), artifact contract (`ceh-artifact/1`), symlink-based skills installer (`ceh/skills.py`).
- **Deployment & CI**: Local CLI tool. **No GitHub Actions CI yet.**
- **Tests**: `tests/test_ceh.py` (and `tests/test_pipeline.py` on feature branch `feat/video-pipeline-toolkit`).
- **Maturity**: **Governance Core Functional**, v2 catalog contract solid and fail-closed, but v2 catalog has 0 promoted entries yet (historical PRODUCTION entries intentionally require fresh v2 review).
- **Technical Debt**:
  - Local checkout is on `feat/video-pipeline-toolkit` which adds an experimental `lab/pipeline/` (FFmpeg/Demucs/DeepFilterNet3/captions + local `lab/pipeline/envs/demucs` virtualenv + sample `.mp4`s). This must **NOT** be imported into `main` of `content-platform`; only `origin/main` (`ad1e1333...`) should be migrated.

---

## 3. Portfolio Maturity & Action Classification

| Classification | Components |
|---|---|
| **Production-Ready** | ContentForge core web app, Drizzle migrations, Auth0/Passport auth, security middleware, social publishing adapters, CI/E2E harness; Video Factory English HyperFrames/FFmpeg/Kokoro/whisper.cpp pipeline & QA gates; AIOS Phase 2 control plane core & Postgres triggers; CEH v2 schema & static governance CLI. |
| **Experimental** | Video Factory Hindi/Hinglish multilingual TTS/ASR, Remotion/MPT lanes, `look/1` scenekit compilation; ContentForge Phase 24 Voice corpus/eval; CEH `feat/video-pipeline-toolkit` audio/video lab. |
| **Duplicated** | `ceh-video-factory-catalog/2` validator (`video-factory` & `reel-factory`); FFmpeg rendering & QA (`video-factory` & `reel-factory`); Creator Studio UIs (3 separate frontends); Approval/digest gates (4 implementations); Instagram publishing (`ContentForge` & `reel-factory`). |
| **Incomplete** | Reel Factory specialist agents (deterministic stubs) & auth; AIOS Phases 3–7 (scheduler, cost ledger, multi-runtime adapters); CEH v2 catalog population (`entries: []`); Video Factory Phase 2 hardening (`PF-05`/`PF-22`). |
| **Preserve Without Changes (Initially)** | All 5 internal directory layouts, lockfiles, DB schemas, ContentForge CI/E2E suite, Video Factory `hyperframes@0.8.114` pin & out-of-repo storage rules, AIOS PL/pgSQL triggers, CEH fail-closed trust model. |
| **Eventually Refactor** | Reel Factory `FFmpegRendererAdapter` & `QualityGateEngine` -> delegate to Video Factory via `video-factory.contract.v1`; Reel Factory publishing & analytics -> delegate to ContentForge; unify CEH catalog v2 parser into shared schema/package. |
| **Deprecate (Post-Cutover)** | Duplicate `ceh_contract.py` copy; `ContentForge/site/postiz-*.ts` unmounted marketing files; duplicate FFmpeg renderer inside Reel Factory once Video Factory contract bridge is live; experimental `lab/pipeline/` inside CEH (belongs in Video Factory if ever graduated). |
| **Become Shared Contracts** | `ceh-video-factory-catalog/2`, `ceh-artifact/1`, `video-factory.contract.v1`, `aios-task-approval/1` (JSON Schemas in `schemas/`). |
