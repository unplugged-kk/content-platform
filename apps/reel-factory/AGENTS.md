# AGENTS.md — Reel Factory

Contract for coding agents operating in `unplugged-kk/reel-factory`.

## Core Boundaries

1. **CEH is read-only from Reel Factory.** Never edit `~/git/creative-engineering-hub` or modify CEH approvals/lifecycle states from Reel Factory. Only read `ceh-video-factory-catalog/2` with an independently configured trusted SHA256 digest.
2. **Video Factory is consumed via adapters, never mutated.** Never edit `~/git/video-factory` production configs, approval gates, or pinned renderer versions.
3. **Never publish real content without explicit user approval.** Publishing adapters must enforce approval-version binding and idempotency keys; tests must use mocked HTTP transports.
4. **Never spend money or enable paid providers** without explicit user approval.
5. **Independent QA.** The agent that writes a script or renders a video must never approve its own output. Critical `FAIL` or `UNKNOWN` QA checks block approval and publishing.
6. **Observed vs. Estimated metrics.** Never fabricate analytics data and label it `OBSERVED`.

## Verification Commands

```bash
uv run pytest -v
cd frontend && npm run build
```

## Key Directories

- `packages/ceh_catalog/` — Strict, stdlib-only CEH v2 catalog reader, verifier, and capability selector.
- `backend/reel_factory/` — FastAPI app, SQLAlchemy domain models, workflow engine, specialist agents, FFmpeg/HyperFrames media adapters, QA engine, publishing adapters, analytics service.
- `frontend/` — Creator Studio React + TypeScript + Vite SPA.
- `skills/` — Versioned, provenance-tracked modular agent skills.
- `docs/` — Architecture, ADRs, security, audits, status, and runbook.
