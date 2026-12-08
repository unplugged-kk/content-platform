# ADR-0002: Git History-Preserving Migration Method (`git subtree add`)

- **Status**: Accepted
- **Date**: 2026-12-07

## Context
We must import five source repositories into `content-platform` while preserving full commit history, commit authorship, executable permissions, and symlinks, without rewriting or force-pushing any original repository, and without tag collisions (e.g., `ContentForge` carries tag `rc-33-design-verified`).

## Options Evaluated
1. **`git subtree add --prefix=<target> <remote> <pinned-sha>`** (without `--squash`):
   - Preserves complete commit history and ancestry natively in standard Git (no extra Python binary required).
   - Never mutates source repositories.
   - Avoids tag collisions by fetching with `--no-tags` (tags can optionally be imported with `<app>/` prefix if needed).
   - Supports future `git subtree split --prefix=services/aios` if `aios` is ever extracted back out.
   - Clean, atomic rollback (`git revert -m 1 <merge-sha>` or `git reset` on feature branch before merge).
2. **`git filter-repo --to-subdirectory-filter` + `git merge --allow-unrelated-histories`**:
   - Rewrites every commit SHA, requires external `git-filter-repo` installation, and requires temporary throwaway clones. Superior only if stripping giant committed binaries from history (not needed here: none of the 5 repos use Git LFS or submodules, and `ceh`'s heavy `lab/pipeline/envs/` lives only on unmerged branch `feat/video-pipeline-toolkit`, not `origin/main`).
3. **Simple file copy / ZIP**:
   - **Rejected**. Destroys commit history, blame, and audit provenance.

## Decision
Use **`git subtree add --prefix=<target>`** (full history, **no** `--squash`) from local/remote read-only fetches with `--no-tags`, strictly pinned to verified `origin/main` SHAs recorded in `docs/migration/SOURCES.md`.

## Safeguards
- Import `creative-engineering-hub` strictly from `origin/main` (`ad1e1333df230df8dfbef190d90359be832e5667`), **never** from local HEAD `feat/video-pipeline-toolkit` (`f16a53b4...`).
- Verify zero submodules, zero LFS pointers, exact tree parity (`git diff <pinned-sha> HEAD:<prefix>`), and commit count preservation after every single import via `tools/verify-migration.sh`.
