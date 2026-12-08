# ADR-0001: Hybrid Polyglot Monorepo Consolidation Strategy

- **Status**: Accepted
- **Date**: 2026-12-07

## Context
Five independently developed repositories (`ContentForge`, `video-factory`, `reel-factory`, `aios`, `creative-engineering-hub`) form a single creator content and AI platform. Code inspection revealed active cross-repo contract drift (`ceh-video-factory-catalog/2` duplicated verbatim in two Python repos; `video-factory.contract.v1` split across TypeScript and Node without shared schema CI) alongside divergent runtime stacks (Go 1.26, Node 20, Node 22 with pinned HyperFrames 0.8.114, Python 3.11/3.12, React 18 & React 19).

## Decision
Adopt **Option C: Hybrid Polyglot Monorepo** in `unplugged-kk/content-platform`:
1. Import all five repositories with full Git history into `apps/` (`contentforge`, `video-factory`, `reel-factory`, `ceh`) and `services/aios`.
2. Preserve 100% of native toolchains, lockfiles, databases, Dockerfiles, and independent deployment/rollback lifecycles.
3. Share **only** language-neutral JSON Schemas (`schemas/`) and contract tests (`tests/contracts/`). Never introduce forced shared runtime libraries or a shared database.
4. Keep `services/aios` strictly domain-agnostic with zero imports from `apps/*`, preserving 1-command `git subtree split` extractability if AIOS later acquires non-content consumers.

## Consequences
- **Positive**: Atomic contract evolution, single-repo agent context, path-aware CI, zero runtime coupling, independent deployability.
- **Negative**: Larger repository footprint (~5 app histories); engineers must use per-app native toolchains or root `Makefile` delegators.
- **Reversibility**: High. Original repositories remain intact and untouched until explicit post-cutover retirement; any service can be split out via `git subtree split`.
