# Reel Factory Roadmap

- **Phase 0 — Discovery & Architecture**: Ecosystem audit (CEH, Video Factory, ContentForge, Agent Reach), reference project audit, architecture, ADRs, security model.
- **Phase 1 — Foundation**: Project layout, SQLAlchemy 2.0 domain model, FastAPI REST + SSE API, React/TypeScript/Vite Creator Studio, Docker Compose, pytest suite.
- **Phase 2 — CEH Integration**: `packages/ceh_catalog/` strict v2 reader, SHA256 trust verification, capability selection, empty-catalog graceful degradation, contract tests.
- **Phase 3 — Content Intelligence**: Creator profiles, content pillars, idea intake, research sources, topic ranking, brief generation, diagnostic hook generation, structured script generation, independent editorial critic.
- **Phase 4 — Media Production**: `RendererAdapter` abstraction, real FFmpeg 1080x1920 vertical MP4 renderer (voiceover, subtitles, preview, cover, `ceh-artifact/1` manifest), HyperFrames Video Factory bridge.
- **Phase 5 — Quality & Approval**: Independent `QualityGateEngine` (Technical, Visual, Audio, Editorial, Licence/Factual), version-bound Approval Queue, edit-triggered invalidation.
- **Phase 6 — Instagram Publishing**: `PlatformAdapter` interface, Instagram Graph API adapter, payload validation, approval-bound publish, idempotency, mocked API tests.
- **Phase 7 — Analytics & Learning**: Observed metric ingestion, `OBSERVED/ESTIMATED/DERIVED/UNAVAILABLE` provenance, account baselines, pattern analysis, experiment recommendations.
- **Phase 8 — Production Hardening**: Operational runbook, backup/restore procedures, security review, Docker Compose deployment, end-to-end verification.
