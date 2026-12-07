# ADR-0005: Native Polyglot Toolchains and Path-Aware CI/CD

- **Status**: Accepted
- **Date**: 2026-12-07

## Context
Each repository has a mature, language-specific toolchain and pinning strategy:
- `ContentForge`: Node 20, `npm ci`, Drizzle migrations, Postgres 16, Playwright E2E + live durable-state harness.
- `video-factory`: Python 3.12, Node 22 with exact `hyperframes@0.8.114` pin, macOS Apple Silicon FFmpeg/whisper/Kokoro.
- `reel-factory`: Python 3.12 (`uv`), FastAPI, React 19 + Vite 6.
- `aios`: Go 1.26, `pgx/v5`, Postgres 17.
- `ceh`: Python 3.11+ (`uv`), PyYAML, `pytest`.

## Decision
1. Preserve every application's native toolchain, lockfile, Dockerfile, and test command verbatim.
2. Provide a thin root `Makefile` that delegates directly to each app's native scripts (`make dev-*`, `make test-*`, `make doctor`, `make status`).
3. Implement **path-aware GitHub Actions workflows** (`.github/workflows/ci-*.yml`) so edits to one app only run that app's CI, while edits to `schemas/**` trigger contract validation and downstream compatibility checks.
4. Every application retains independent deployment and rollback procedures.
