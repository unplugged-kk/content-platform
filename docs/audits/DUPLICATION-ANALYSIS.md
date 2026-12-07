# Duplication Analysis & Consolidation Strategy

- **Last Verified**: 2026-12-07

## 1. Confirmed Code & Capability Duplications

### 1.1 `ceh-video-factory-catalog/2` Consumer Implementation (Exact Duplication)
- **Locations**:
  - `apps/video-factory/contentos/ceh_contract.py` + `ceh_catalog.py`
  - `apps/reel-factory/packages/ceh_catalog/contract.py` + `service.py`
- **Evidence**: Both are ~300–500 line stdlib-only Python modules validating identical `ENTRY_KEYS`, `SCHEMA = "ceh-video-factory-catalog/2"`, `MAX_BYTES = 2_000_000`, `RESTRICTED_LICENCE` regex, and `canonical_digest` SHA256 verification.
- **Resolution**: Publish canonical JSON Schema at `schemas/ceh-catalog.v2.schema.json` (Phase 5). Keep both existing consumers working during migration; optionally consolidate to a single zero-dependency Python package `packages/python/ceh-catalog/` only after both apps are migrated and validated.

### 1.2 FFmpeg Rendering & Technical QA (Functional Duplication)
- **Locations**:
  - `apps/video-factory/contentos/pipeline.py`, `contentos/qa.py`, `contentos/renderers/hyperframes.py` (mature, 1,200+ tests)
  - `apps/reel-factory/backend/reel_factory/media/ffmpeg_adapter.py`, `backend/reel_factory/qa/engine.py` (new MVP, 6 tests)
  - `apps/ceh/lab/pipeline/pipeline.py` (unmerged feature branch `feat/video-pipeline-toolkit`)
- **Resolution**:
  - **Video Factory** is the canonical media-production and technical QA engine.
  - **Reel Factory** keeps its `FFmpegRendererAdapter` strictly as a lightweight local dev/CI fallback while adopting a `VideoFactoryRendererAdapter` implementing `video-factory.contract.v1` for production renders.
  - **CEH** `feat/video-pipeline-toolkit` is **not** merged into `content-platform` `main`; any graduated audio-processing techniques belong in `apps/video-factory`.

### 1.3 Instagram Publishing & Social Accounts (Operational Duplication)
- **Locations**:
  - `apps/contentforge/server/social/instagram.ts` (live-tested, encrypted DB credential storage, owner isolation, rate limits)
  - `apps/reel-factory/backend/reel_factory/publishing/instagram.py` (mock-verified, env-var token, disabled by default)
- **Resolution**: **ContentForge** owns social OAuth credentials, token refresh, scheduling, and platform publishing APIs. Reel Factory should emit a `PublishingRequest` to ContentForge rather than storing a second copy of Instagram tokens.

### 1.4 Three Separate Creator Studio Frontends
- **Locations**:
  - `apps/contentforge/client/` (React 18, Tailwind, Radix, CopilotKit, 276 Playwright E2E tests)
  - `apps/video-factory/contentos/ui/` (Vanilla ES modules, loopback-only local operator workbench)
  - `apps/reel-factory/frontend/` (React 19, Vite, Reels-specific Studio)
- **Resolution**: Do **not** force a premature big-bang UI rewrite.
  - Keep `video-factory` Studio as the local hardware/render operator console (`127.0.0.1:4310`).
  - Keep `contentforge` as the primary authenticated creator web application.
  - Keep `reel-factory` frontend independent during migration; converge Reel Factory creator views into ContentForge's workspace only after the backend contracts stabilize.

### 1.5 Four Approval / Governance Mechanisms
- **Locations**: `aios` (Postgres trigger dual-hash), `video-factory` (SQLite ledger gates), `reel-factory` (SQLAlchemy digest-bound approvals), `contentforge` (Phase 29.3/29.4 activation service).
- **Resolution**: Preserve domain-specific approval semantics locally (each enforces invariants tightly coupled to its own DB transaction). Standardize the **wire envelope** (`content_digest`, `actor`, `policy_version`, `expires_at`, `decision`) in `schemas/aios-task-approval.v1.schema.json` when delegating agent side effects to AIOS.

---

## 2. Challenging the Consolidation Decision (Weighted Matrix)

We evaluated four architectural alternatives before recommending a path:

- **Option A**: Keep 5 independent repositories with improved contract docs/CI.
- **Option B**: Pure monorepo containing 5 tightly coupled applications with unified root build/deps.
- **Option C (Recommended)**: **Hybrid Polyglot Monorepo** — consolidate all 5 repos with full Git history into `content-platform` (`apps/*`, `services/aios`), preserve 100% native toolchains/lockfiles/databases/independent deployments, share ONLY language-neutral `schemas/` contracts, and keep `services/aios` zero-coupled so it remains trivially extractable via `git subtree split` if it grows non-content consumers.
- **Option D**: Consolidate only ContentForge + Reel Factory + Video Factory; keep AIOS and CEH in separate repos.

| Criterion | Weight | A: 5 Repos | B: Unified Monorepo | C: Hybrid Polyglot Monorepo | D: Partial (3+2) |
|---|---:|---:|---:|---:|---:|
| Development velocity | 15% | 5 | 6 | **9** | 7 |
| Dependency management | 10% | 8 | 3 | **9** | 8 |
| CI/CD complexity (lower = better) | 10% | 7 | 4 | **8** | 7 |
| Release independence | 12% | **9** | 3 | **9** | 8 |
| Code ownership & boundaries | 8% | 8 | 5 | **9** | 8 |
| Shared contract management | 12% | 3 | 9 | **9** | 6 |
| Runtime decoupling | 10% | **10** | 4 | **9** | 9 |
| Developer experience | 6% | 5 | 6 | **8** | 7 |
| Repo size & Git history | 5% | 8 | 6 | **8** | 8 |
| Agent-assisted development | 7% | 4 | 8 | **9** | 6 |
| Operational complexity | 5% | 6 | 5 | **8** | 7 |
| **Weighted Score (out of 10)** | **100%** | **6.54** | **5.40** | **8.79** | **7.39** |

### Why Option C Wins Over A, B, and D
1. **Why not A (5 repos)**: Contract drift is already happening (`ceh-video-factory-catalog/2` was copy-pasted; `video-factory.contract.v1` has no cross-repo CI test). Cross-system features require coordinated PRs across 3 repos.
2. **Why not B (unified monorepo)**: Forcing Go 1.26 (`aios`), Node 20 (`contentforge`), Node 22 (`video-factory` HyperFrames pin), React 18 vs React 19, and Python 3.11/3.12 (`ceh`, `reel-factory`, `video-factory`) onto one toolchain or lockfile would break working systems and violate release independence.
3. **Why not D (3+2 split)**: CEH's `ceh-video-factory-catalog/2` and `ceh-artifact/1` are directly consumed by both `video-factory` and `reel-factory`, and `aios` is the target agent runtime for ContentForge/Reel Factory. Keeping them outside the repo breaks atomic contract testing. Placing `services/aios` in an isolated directory with zero imports from `apps/*` gives us Option C's atomic testing *and* Option D's future extractability.
