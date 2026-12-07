# Architecture Decision Records (ADRs)

## ADR-001: CEH as Canonical Read-Only Capability Registry
- **Status**: Accepted
- **Context**: Both Video Factory and Reel Factory consume creative skills and renderers. Creating a second approval registry in Reel Factory would split governance.
- **Decision**: Consume `ceh-video-factory-catalog/2` via `packages/ceh_catalog/` in fail-closed, read-only mode with an independently configured SHA256 digest. Treat an empty or unavailable catalog as a healthy degraded state using native capabilities.
- **Consequences**: Zero governance duplication; new external skills/renderers require CEH admission before production use.

## ADR-002: Modular Monolith with Explicit Workflow Interface (Local Executor First, Temporal-Ready)
- **Status**: Accepted
- **Context**: Durable, resumable execution is required, but running a full Temporal cluster + Postgres + Cassandra/SQL adds significant operational overhead for local-first single-creator onboarding.
- **Decision**: Define an explicit `WorkflowEngine` protocol with SQL-persisted stage state machines, idempotency keys, and resumable retries. Ship a local persistent executor first; introduce Temporal as a drop-in adapter when multi-worker distributed execution is needed.
- **Consequences**: Instant `uv run` local development with zero external daemon dependencies, while preserving clean durable workflow boundaries.

## ADR-003: SQLite Local-First, PostgreSQL Production via SQLAlchemy 2.0
- **Status**: Accepted
- **Context**: Creators should be able to start Reel Factory locally in seconds while production deployments need PostgreSQL concurrency.
- **Decision**: Use SQLAlchemy 2.0 ORM with portable column types and JSON serialization so `sqlite:///./data/reel_factory.db` works out of the box and `postgresql+psycopg://...` works via Docker Compose.

## ADR-004: Immutable Version-Bound Approvals & Invalidation on Edit
- **Status**: Accepted
- **Context**: Approving a script or render by mutable entity ID allows silent post-approval tampering before publication.
- **Decision**: Compute a SHA256 `content_digest` on every script version and render artifact. Approvals bind `(target_type, target_id, content_digest)`. Any subsequent edit creates a new version/digest and automatically marks prior approvals `INVALIDATED`.

## ADR-005: Independent Quality Gate Engine
- **Status**: Accepted
- **Context**: An agent grading its own output creates confirmation bias and hides technical defects.
- **Decision**: Separate `QualityGateEngine` from all generation/rendering agents. Use deterministic `ffprobe`/`ffmpeg` inspection for technical/audio/visual gates. Any `CRITICAL` check with `FAIL` or `UNKNOWN` status blocks approval and publishing.

## ADR-006: Diagnostic Hook/Critic Scores vs. Observed Analytics
- **Status**: Accepted
- **Context**: Heuristic hook/critic scores are useful for catching weak openings, missing stakes, or AI slop, but do not reliably predict virality.
- **Decision**: Label all hook and critic scores strictly as diagnostic editorial signals. Separate analytics provenance into `OBSERVED`, `ESTIMATED`, `DERIVED`, and `UNAVAILABLE`, and drive learning from observed post-publication metrics.
