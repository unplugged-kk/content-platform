# Ecosystem Audit (Phase 0)

Audited: 2026-12-07 · Mode: read-only local inspection (no upstream repositories modified).

## 1. Creative Engineering Hub (`~/git/creative-engineering-hub`)

- **Role**: Canonical governance registry for discovering, inspecting, sandboxing, evaluating, licensing, pinning, and approving creative technology (renderers, skills, models, MCP servers).
- **Lifecycle**: `DISCOVERED -> INSPECTING -> SANDBOXED -> TESTING -> CANDIDATE -> APPROVED -> PRODUCTION` (+ `PARKED`, `REJECTED`, `RESTRICTED`, `DEPRECATED`).
- **Consumer Contract (`ceh-video-factory-catalog/2`)**:
  - Machine schema: `integrations/video-factory/catalog.schema.json`.
  - Reference validator: `ceh/catalog.py` (stdlib-only, zero external deps).
  - Current production catalog (`integrations/video-factory/catalog-v2.json`): **valid empty envelope** (`entries: []`, digest `11ef940259fddbb642ed9545579c4be1592cd34155b81709651be7aaed9cc9da`).
  - Trust model: opt-in (`enabled=False` by default), requires independently configured expected SHA256 digest, max size 2,000,000 bytes, rejects duplicate JSON keys, NaN/Infinity, unknown fields, unapproved entries, deprecated entries, duplicate IDs across versions, and non-commercial/unknown code or asset licences.
  - Guidance workflows (`workflow.kind == "guidance"`) are descriptive only and must **never** be executed.
- **Artifact Contract (`ceh-artifact/1`)**:
  - Project folder containing `manifest.json` (`{schema, renderer, output, ...}`), `output.mp4`, optional `preview.mp4`, `assets/`, `sources.json`, `render-log.json`, `quality-report.json`.
- **Decision for Reel Factory**:
  - Implement `packages/ceh_catalog/` as an independent, read-only, fail-closed v2 consumer.
  - Support empty/unavailable catalogs gracefully by reporting integration status and continuing with native capabilities.
  - Never mutate CEH files or approvals from Reel Factory.

## 2. Video Factory (`~/git/video-factory`)

- **Role**: Local-first Apple Silicon YouTube content pipeline (`contentos` CLI + loopback Creator Studio UI).
- **Reusable Capabilities & Inventory**:

| Component | Location in `video-factory` | Reusable? | Integration Strategy |
|---|---|---|---|
| Renderer contract | `contentos/renderers/base.py` (`RenderProvider`) | Yes | Mirror semantics in Reel Factory's `RendererAdapter` |
| HyperFrames lane | `contentos/renderers/hyperframes.py` (pinned `0.8.114`) | Yes (via adapter) | Bridge via `HyperFramesAdapter` invoking Video Factory workspace/CLI without mutating VF config |
| FFmpeg QA checks | `contentos/qa.py` (`ffprobe`, `ebur128`, `blackdetect`, `freezedetect`) | Pattern reused | Implement independent `QualityGateEngine` in Reel Factory returning structured PASS/WARN/FAIL/UNKNOWN evidence |
| Kokoro / whisper.cpp | `contentos/lang/`, `contentos/kokoro_voice_ids.json` | Optional adapter | Pluggable TTS & transcription interface with local fallback; Odia remains `NOT READY` until evaluated in CEH |
| CEH consumer | `contentos/ceh_catalog.py`, `contentos/ceh_contract.py` | Reference contract | Maintain byte-for-byte digest & schema parity in `packages/ceh_catalog/` |
| Approval gates | `SCRIPT_APPROVED`, `PRODUCTION_APPROVED`, `PUBLISH_APPROVED` | Pattern reused | Extend to immutable version-digest-bound approvals in Reel Factory DB |

- **Boundary**: Never write media into `video-factory`, never edit `video-factory/config/*.yaml`, and never mutate its pinned HyperFrames version.

## 3. ContentForge (`~/git/ContentForge`)

- **Role**: Express 5 + Postgres/Drizzle + React content operations platform with deterministic intelligence, Jev decision engine, immutable artifacts, experimentation, and performance learning.
- **Source-of-Truth Boundaries**:
  - Owns multi-channel editorial research (`server/research/*`), Jev decision boundaries, and `performance_signals` -> `learning/*` (strictly distinguishing absent from 0).
  - Enforces immutable artifact revisions and per-revision approvals at DB level.
- **Decision for Reel Factory**:
  - Do not duplicate ContentForge's multi-channel editorial research engine or Jev decision registry.
  - Adopt the same strict invariants: immutable approved revisions, `OBSERVED` vs `UNAVAILABLE` metric discipline (absent != 0), single-flight publishing without blind retries after provider call.
  - Expose clean REST/JSON contracts so ContentForge can dispatch short-form Reel jobs or ingest performance snapshots in future iterations.

## 4. Agent Reach (`unplugged-kk/Agent-Reach`)

- **Observed State**: Referenced in `ContentForge/CURRENT_ARCHITECTURE.md` as an agent-side local skill (`local-agent-only`, never dispatched server-side) and used in `video-factory` for public competitor teardown (`./contentos.sh competitor`).
- **Decision for Reel Factory**: Keep `Agent-Reach` as an optional local-agent research provider; never claim server-side availability without verification.
