# ADR-0004: Language-Neutral Shared Contract Architecture

- **Status**: Accepted
- **Date**: 2026-12-07

## Context
The platform spans three languages: TypeScript (`ContentForge`), Python (`video-factory`, `reel-factory`, `ceh`), and Go (`aios`). Sharing runtime code across all three languages would introduce complex polyglot packaging and runtime coupling.

## Decision
1. Define shared cross-app contracts as **language-neutral JSON Schemas (Draft 2020-12)** in `schemas/`.
2. Create schemas **only** for contracts with verified cross-repository producers/consumers today:
   - `schemas/ceh-catalog.v2.schema.json` (`ceh` -> `video-factory`, `reel-factory`)
   - `schemas/ceh-artifact.v1.schema.json` (`ceh` / `video-factory` / `reel-factory`)
   - `schemas/video-factory-job.v1.schema.json` (`contentforge` / `reel-factory` -> `video-factory`)
   - `schemas/aios-task-approval.v1.schema.json` (`aios` <-> `contentforge` / `reel-factory`)
3. Each language maintains thin, zero-dependency native validators/types tested against `schemas/` in CI (`tests/contracts/test_schemas.py` + `.github/workflows/ci-contracts.yml`).
4. Changes to `schemas/**` automatically trigger downstream compatibility tests across all consuming apps.

## Consequences
Zero cross-language runtime dependencies; explicit versioned compatibility; prevents silent contract drift.
