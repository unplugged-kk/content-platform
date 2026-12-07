# Migration Source Registry

- **Captured**: 2026-12-07
- **Verification Method**: Direct read of `.git/HEAD`, `.git/config`, `.git/refs/heads/main`, `.git/refs/remotes/origin/main`, and `.git/packed-refs` in each local clone under `/Users/kishore/git/`.

| Import Order | Name | Source GitHub URL | Local Clone Path | Target Monorepo Path | Branch to Import | Pinned Source SHA (`origin/main`) | Special Notes / Hazards |
|---:|---|---|---|---|---|---|---|
| 1 | **CEH** | `https://github.com/unplugged-kk/creative-engineering-hub.git` | `/Users/kishore/git/creative-engineering-hub` | `apps/ceh` | `main` | `ad1e1333df230df8dfbef190d90359be832e5667` | **CRITICAL**: Local HEAD is `feat/video-pipeline-toolkit` (`f16a53b4050cf7d4c6e293326483272cc2697cfa`). Import **ONLY** `origin/main` (`ad1e1333...`). Never import `lab/pipeline/envs/`. |
| 2 | **AIOS** | `https://github.com/unplugged-kk/aios.git` | `/Users/kishore/git/aios` | `services/aios` | `main` | `133401495730b7ae10c377b31027bf770d5520bd` | Clean Go 1.26 service; zero deps on other apps; `knowledge-library/ai-agent-os-video/` large media is git-ignored. |
| 3 | **Video Factory** | `https://github.com/unplugged-kk/video-factory.git` | `/Users/kishore/git/video-factory` | `apps/video-factory` | `main` | `460c662a5c974ef052fc950ac2fea5526dca1237` | Preserve exact `hyperframes@0.8.114` pin and out-of-repo workspace rules. Unmerged worktrees (`feat/phase2-foundation`, `codex/ceh-catalog-consumer`) remain untouched in original clone. |
| 4 | **Reel Factory** | `https://github.com/unplugged-kk/reel-factory.git` | `/Users/kishore/git/reel-factory` | `apps/reel-factory` | `main` | `bc770cab13eca4fbd21eaf43a1400073356a0395` | Clean v0.1.0 Python+React MVP; depends on CEH v2 contract and optional Video Factory bridge. |
| 5 | **ContentForge** | `https://github.com/unplugged-kk/ContentForge.git` | `/Users/kishore/git/ContentForge` | `apps/contentforge` | `main` | `68dc6ed56160d58acdad1bf0e5857beafb4c2fc8` | Largest app (36 Drizzle migrations, 1,305 unit + 389 DB + 276 E2E tests). Tag `rc-33-design-verified` excluded via `--no-tags` to avoid tag collisions. Local `stash@{0}` untouched. |

## Source Repository Discrepancy, Branch, Stash, LFS & Submodule Audit

Verified directly from `.git/HEAD`, `.git/refs/`, `.git/packed-refs`, `.git/logs/`, `.gitattributes`, and `.gitmodules` in each local clone on 2026-12-07 (note: live `git fetch origin` against GitHub could not be executed in the restricted agent shell; run `git fetch origin` locally before Phase 3 to confirm no newer commits were pushed after 2026-12-07):

- **Reel Factory SHA Discrepancy Resolved**:
  - Earlier audit records referenced the initial local commit `409066e40d848d5e0cb073a1282f48a7568d6bbe` (`feat: initial Reel Factory vertical slice...`).
  - `.git/logs/HEAD` and `.git/logs/refs/remotes/origin/main` confirm that commit was subsequently rebased onto `origin/main` (`8cc3d0f81ea52adbd59ad7cde6dbb1554fce025d`) producing **`bc770cab13eca4fbd21eaf43a1400073356a0395`** and pushed to `origin/main`.
  - Both local `refs/heads/main` and `refs/remotes/origin/main` agree on `bc770cab13eca4fbd21eaf43a1400073356a0395`.
- **Git LFS & Submodules**:
  - **0 `.gitattributes` files** and **0 `.gitmodules` files** across all 5 source repositories. No Git LFS objects or Git submodules are present.
- **Unmerged Feature Branches & Stashes (Preserved Untouched in Original Clones)**:
  - **CEH**: Local `HEAD` is `feat/video-pipeline-toolkit` (`f16a53b4050cf7d4c6e293326483272cc2697cfa`) containing local `lab/pipeline/envs/` & `.mp4` files (git-ignored). `tools/migrate-repo.sh` explicitly fetches `refs/heads/main` (`ad1e1333...`), never `HEAD`.
  - **Video Factory**: Unmerged branches `claude/creator-studio-r0`, `claude/creator-studio-redesign`, `codex/ceh-catalog-consumer`, `feat/generic-video-system`, `feat/p1-1-lookmap`, `feat/phase2-foundation`, `feat/standalone-acceptance`, `merge/ceh-metadata-consumer`. Zero stashes.
  - **ContentForge**: 1 local stash (`refs/stash` -> `068e6409a1aac64c4db63a86fa455865a67af07b`, `On phase-33.7-discovery-ownership: phase-33.7 wip`), 30+ historical/WIP branches (`work/productization-mvp`, `phase-33.*`, `run56..60`, etc.), and tag `rc-33-design-verified` (excluded via `--no-tags`). Loose `refs/heads/main` and `refs/remotes/origin/main` both point to `68dc6ed56160d58acdad1bf0e5857beafb4c2fc8` (shadowing older `packed-refs` entries as expected in Git).
  - **AIOS**: Clean `main` (`13340149...`); zero stashes; `bin/` and `knowledge-library/*/source/` are git-ignored.
  - **Reel Factory**: Clean `main` (`bc770cab...`); zero stashes; `.venv/`, `node_modules/`, `frontend/dist/`, `*.db`, `media_store/` are git-ignored.

## Destination Baseline

- **Destination**: `https://github.com/unplugged-kk/content-platform.git`
- **Baseline `main` SHA before Phase 2**: `8c79b2a623d4aeaadc7ba0eb87a1a14c0262f24a` (verified via `content-platform/.git/refs/heads/main` and `.git/packed-refs`; Phase 2 foundation files are currently **uncommitted** on disk in `/Users/kishore/git/content-platform`)
- **Source Repository Protection**: Original five repositories are **read-only** during migration. No force-pushes, no branch rewrites, no deletions, and no archival until Phase 8 cutover sign-off.
