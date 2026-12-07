# Reel Factory

**An AI-powered content production and growth engine.**

Reel Factory transforms ideas into researched, scripted, professionally produced, quality-checked, and publish-ready short-form videos.

## Vision

Build a modular, self-hostable production platform for Instagram Reels and YouTube Shorts:

**Discover -> Research -> Strategize -> Script -> Storyboard -> Assets -> Voice -> Edit -> Render -> QA -> Approve -> Publish -> Analyze -> Learn.**

## Ecosystem

Reel Factory is a first-class consumer of [Creative Engineering Hub](https://github.com/unplugged-kk/creative-engineering-hub) (CEH), which remains the canonical source of truth for discovering, evaluating, licensing, approving, and governing creative tools, renderers, and agent skills.

- **CEH** owns discovery, evaluation, security/licence review, commit pinning, and approval (`ceh-video-factory-catalog/2`).
- **Reel Factory** owns production workflows, specialist agents, Creator Studio, media rendering orchestration, independent QA gates, version-bound approvals, publishing adapters, and observed-metric analytics.
- **Video Factory** (`~/git/video-factory`) renderers (`hyperframes`, `ffmpeg`) and QA checks are consumed through clean adapter boundaries rather than copied or mutated.
- **ContentForge** and **Agent Reach** retain their own source-of-truth boundaries and are integrated via explicit contracts.

## Quickstart (Local-First)

### Backend (Python 3.12+ / FastAPI)

```bash
uv sync
uv run uvicorn reel_factory.api.main:app --reload --port 8000
```

### Frontend (Creator Studio — React / TypeScript / Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (proxies `/api` to `http://127.0.0.1:8000`).

### Run Tests

```bash
uv run pytest -v
```

### Docker Compose

```bash
docker compose up --build
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Architecture Decisions (ADRs)](docs/DECISIONS.md)
- [Security Model](docs/SECURITY.md)
- [Integration Status](docs/INTEGRATION-STATUS.md)
- [Current Status](docs/STATUS.md)
- [Operational Runbook](docs/RUNBOOK.md)
- [Ecosystem Audit](docs/research/ecosystem-audit.md)
- [Reference Project Audit](docs/research/reference-project-audit.md)

## Safety

- Nothing is published without an explicit human approval bound to an immutable content version digest, target account, and publishing payload.
- CEH catalog consumption fails closed on invalid schema, digest mismatch, unapproved entries, or restricted licences; an empty or unavailable catalog degrades gracefully to native capabilities.
- Credentials are never committed to source control and are redacted from logs.
