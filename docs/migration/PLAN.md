# Phased Migration Execution Plan

- **Last Updated**: 2026-12-07
- **Migration Method**: `git subtree add --prefix=<target> <remote> <pinned-sha>` (full history, no `--squash`, `--no-tags`). See `docs/decisions/ADR-0002-git-history-migration-method.md`.

## Prioritized Import Order & Rationale

We import in **bottom-up dependency & risk order**, smallest/lowest-risk foundations first:

1. **`apps/ceh`** (`creative-engineering-hub` @ `ad1e1333...`)
   - *Why first*: Upstream governance source of truth (`ceh-video-factory-catalog/2`, `ceh-artifact/1`); tiny Python stdlib+PyYAML codebase; zero runtime dependencies on other apps.
2. **`services/aios`** (`aios` @ `13340149...`)
   - *Why second*: Standalone Go 1.26 control plane (`pgx/v5` only); zero dependencies on content apps; fast `go test ./...` verification against Postgres 17.
3. **`apps/video-factory`** (`video-factory` @ `460c662a...`)
   - *Why third*: Canonical media engine consumed by both Reel Factory and ContentForge; validates Python 3.12 + Node 22 (`hyperframes@0.8.114`) + FFmpeg inside the monorepo.
4. **`apps/reel-factory`** (`reel-factory` @ `bc770cab...`)
   - *Why fourth*: Consumes CEH catalog v2 and bridges to Video Factory; verifies `uv` + FastAPI + React 19 Vite build alongside Video Factory.
5. **`apps/contentforge`** (`ContentForge` @ `68dc6ed5...`)
   - *Why last*: Largest, highest-maturity production web application (Node 20, 36 Drizzle migrations, 1,970+ total tests); importing last ensures monorepo foundation, CI path filtering, and lower-layer contracts are already proven.

## Per-Repository Import Procedure (Executed by `tools/migrate-repo.sh`)

For each repository:
1. Verify clean working tree in `content-platform`.
2. Add temporary read-only remote (`--no-tags`) pointing to the local clone (or GitHub URL).
3. Verify the fetched commit matches the exact pinned SHA in `docs/migration/SOURCES.md`.
4. Run `git subtree add --prefix=<target> <pinned-sha>` (full commit history preserved).
5. Remove temporary remote.
6. Run `tools/verify-migration.sh <name>`:
   - Confirm exact tree parity: `git diff --exit-code <pinned-sha> HEAD:<target>`.
   - Confirm commit history ancestry: `git log --oneline -- <target> | wc -l`.
   - Confirm zero unexpected `.gitmodules` or LFS pointers.
   - Run the application's native test suite and build.
7. Update `docs/migration/MIGRATION-LEDGER.md` and `docs/migration/VALIDATION-REPORT.md`.
8. Proceed to the next repository **only** after validation passes.

## Rollback Procedure

- **Before merge to `main`** (recommended: run Phase 2 foundation commit and Phase 3 imports on branch `migration/consolidation`):
  ```bash
  git reset --hard <pre-import-sha>
  ```
- **After merge to `main`**:
  ```bash
  git revert -m 1 <subtree-merge-sha>
  ```
- Original five repositories remain completely untouched and authoritative until Phase 8 cutover.
