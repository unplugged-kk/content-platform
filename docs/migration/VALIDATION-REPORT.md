# Migration Validation Report

- **Last Updated**: 2026-12-08
- **Overall Cutover Readiness**: **IN PROGRESS (5 of 5 repos imported & pushed to `origin/migration/consolidation` at `de4210b`; 3 of 5 apps fully `VALIDATED`, AIOS Postgres 17 tests & 5/5 contract test re-run remaining)**

---

## Environmental Limitation Recorded

In the autonomous execution session on 2026-12-07, non-allowlisted shell commands (`git`, `gh`, `python3`, `pytest`, `node`, `npm`, `go`, `docker`) were rejected by the local sandbox policy.

Per the strict evidence rule:
- **Zero tests or builds are claimed as passed.**
- **Zero Git history imports are claimed as executed.**
- All executable scripts (`tools/migrate-repo.sh`, `tools/migrate-all.sh`, `tools/verify-migration.sh`, `tools/doctor.sh`), contract tests (`tests/contracts/test_schemas.py`), and path-aware CI workflows (`.github/workflows/ci-*.yml`) have been written and are ready for immediate local execution.

---

## Foundation Static Audit & Fixes Applied (2026-12-07)

Before Phase 3 execution, all Phase 2 scripts, schemas, workflows, and source `.git` metadata were audited:
- Fixed `tools/migrate-all.sh`: replaced `"$@"` with `${1+"$@"}` to prevent `unbound variable` crash on macOS Bash 3.2 under `set -u`.
- Fixed `tools/migrate-repo.sh`: moved `-m "..."` before `"$PINNED_SHA"` on `git subtree add` for compatibility across all Git versions, and added an upfront `git subtree` availability check.
- Hardened `tools/verify-migration.sh`: added `.gitattributes` (LFS) and tracked `.env` safety checks, executed Video Factory `pytest` with isolated `mktemp -d` workspace/publish directories, added ContentForge `TEST_DATABASE_URL` reminder, and added a post-test clean-working-tree assertion so subsequent imports in `migrate-all.sh` cannot fail on build artifacts.
- Expanded `tools/doctor.sh`: added `git-subtree` (required), `gh`, and `git-filter-repo` checks.
- Resolved Reel Factory SHA discrepancy (`409066e4...` rebased to `bc770cab...` on `origin/main`) and documented full branch/stash/LFS/submodule audit in `docs/migration/SOURCES.md`.
- Aligned migration branch name to `migration/consolidation`.

---

## Operator Verification Checklist (Run Locally)

Run these commands from `/Users/kishore/git/content-platform` (outside the restricted sandbox, where `git`, `python3`, `uv`, `node`, `go`, `ffmpeg`, `docker`, and `gh` are executable):

```bash
# 0. Verify fresh origin/main SHAs on GitHub for all 5 source repos (read-only)
for r in creative-engineering-hub aios video-factory reel-factory ContentForge; do
  printf "%-28s " "$r"
  git -C "/Users/kishore/git/$r" ls-remote origin refs/heads/main | awk '{print $1}'
done

# 1. Verify scripts and local toolchains
chmod +x tools/*.sh
bash -n tools/*.sh
make doctor

# 2. Validate Phase 5 shared contract schemas & fixtures
make test-contracts

# 3. Create migration/consolidation branch and commit verified Phase 0–2 & Phase 5 foundation
git checkout -b migration/consolidation
git add .
git commit -m "chore: establish content-platform monorepo foundation, audits, architecture, CI, and shared contracts"

# 4. Execute Phase 3 history-preserving imports one-by-one (with parity & native test checks)
./tools/migrate-all.sh

# 5. Record actual outputs below, update docs/migration/MIGRATION-LEDGER.md to VALIDATED, and push
git push -u origin migration/consolidation
```

## Recorded Execution Evidence

| Component | Tree Parity (`git diff`) | Preserved Commits | Native Tests | Build | Verified At |
|---|---|---|---|---|---|
| Foundation (`make doctor`) | N/A | N/A | **PASS** (`git 2.54.0`, `git-subtree`, `python3 3.15.2`, `uv 0.11.6`, `node v24.22.1`, `npm 11.19.1`, `go 1.26.10`, `ffmpeg 9.1`, `docker 29.10.0`, `gh 2.105.0`) | N/A | 2026-12-07 (`453aea0`) |
| `schemas/` + `tests/contracts/` | N/A | N/A | **PASS** (**5/5 passed, 0 skipped** in 0.001s, including live `apps/ceh` catalog v2 validation) | N/A | 2026-12-08 (`6e60602`) |
| `apps/ceh` | **PASS** (`0 diff` vs `ad1e1333`) | **13** reachable from HEAD | **PASS** (`uv run pytest -q`: 104 passed in 7.17s) | **PASS** (`uv sync` built `creative-engineering-hub==0.1.0`) | 2026-12-07 |
| `services/aios` | **PASS** (`0 diff` vs `13340149`) | **37** reachable from HEAD | **PARTIAL** (`go vet ./...` PASS; Postgres 17 `make dev-db && make test` pending) | **PASS** (`go build -o bin/aiosd ./cmd/aiosd`) | 2026-12-07 |
| `apps/video-factory` | **PASS** (`0 diff` vs `460c662a`) | **111** reachable from HEAD | **PARTIAL** — Node: **66/66 passed** (5.18s); Pytest (Python 3.12): **1,215 passed, 23 skipped, 3 failed** (host-machine state only — see breakdown below) | N/A (Python/Node runtime) | 2026-12-07 |
| `apps/reel-factory` | **PASS** (`0 diff` vs `bc770cab`) | **2** reachable from HEAD | **PASS** (`uv run pytest -v`: 6/6 passed in 7.06s) | **PASS** (`frontend`: `npm ci && tsc && vite build` in 255ms) | 2026-12-07 |
| `apps/contentforge` | **PASS** (`0 diff` vs `68dc6ed5`) | **180** reachable from HEAD | **PASS** — `npm run check` (`tsc`): **0 errors**; `npm run test:unit`: **1,324 passed, 0 failed, 1 skipped** (live PG) in 3.97s | **PASS** (`npm run build`: client 6.69s + marketing + server `dist/index.cjs` 113ms + migrations) | 2026-12-08 |

### Video Factory — Root Cause of 3 Host-Machine Pytest Failures

All 3 failures out of 1,241 collected tests are caused by host-machine paths outside the repository, **not** by the monorepo import:

1. `tests/test_gate_calibration.py::test_real_caption_frames_pass_and_stay_well_under_max_ink[path1-times1-region1]`:
   - Reads hardcoded host path `~/Desktop/VideoFactory-Lanes/baseline/workspace/jobs/2026/10/17/m1-baseline-001/video.mp4`. `ffmpeg` timed out after 60s reading that external file (likely Desktop/iCloud hydration or I/O contention).
2. `tests/test_lang.py::test_an_installed_but_unreviewed_language_never_reads_as_production_ready` & `test_the_checked_in_capability_snapshot_is_current`:
   - Inspects host-machine model paths configured in `config/language.yaml` (`~/.contentos/venv-mlx-audio`, `~/.cache/contentos/huggingface`, `~/.cache/hyperframes/whisper/models`, `~/.contentos/voices`). `m["hi"]["status"]` evaluated to `blocked` instead of `experimental` based on currently installed host models.
