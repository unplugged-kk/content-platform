#!/usr/bin/env bash
# Verifies git history preservation, LFS/submodule absence, and native tests for an imported component.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

TARGET="${1:-all}"

verify_one() {
  local app="$1"
  local prefix pinned_sha
  case "$app" in
    ceh)
      prefix="apps/ceh"
      pinned_sha="ad1e1333df230df8dfbef190d90359be832e5667"
      ;;
    aios)
      prefix="services/aios"
      pinned_sha="133401495730b7ae10c377b31027bf770d5520bd"
      ;;
    video-factory)
      prefix="apps/video-factory"
      pinned_sha="460c662a5c974ef052fc950ac2fea5526dca1237"
      ;;
    reel-factory)
      prefix="apps/reel-factory"
      pinned_sha="bc770cab13eca4fbd21eaf43a1400073356a0395"
      ;;
    contentforge)
      prefix="apps/contentforge"
      pinned_sha="68dc6ed56160d58acdad1bf0e5857beafb4c2fc8"
      ;;
    *) echo "Unknown component: $app" >&2; exit 1 ;;
  esac

  echo "--- Verifying $app ($prefix) ---"
  test -d "$prefix" || { echo "ERROR: $prefix missing" >&2; exit 1; }

  # 1. History & exact tree parity check
  # Note: `git subtree add` merges the original root-tree commit graph as the 2nd parent of
  # the subtree merge commit, so `git log -- <prefix>` only sees the merge commit itself.
  # True history preservation is verified via DAG ancestry of the pinned source SHA.
  if ! git merge-base --is-ancestor "$pinned_sha" HEAD; then
    echo "ERROR: Pinned source commit $pinned_sha is NOT an ancestor of HEAD! History was not preserved." >&2
    exit 1
  fi
  local commits
  commits="$(git rev-list --count "$pinned_sha")"
  echo "  Preserved source commits reachable from HEAD ($pinned_sha): $commits"
  if [ "$commits" -lt 2 ]; then
    echo "ERROR: Expected full history (>1 commit) for $prefix, found $commits" >&2
    exit 1
  fi
  git diff --exit-code "$pinned_sha" "HEAD:$prefix"
  echo "  Tree parity ($pinned_sha == HEAD:$prefix): 0 diff (contents + modes verified)"

  # 2. Submodules, LFS pointers, and accidental .env check
  if [ -f "$prefix/.gitmodules" ]; then
    echo "WARNING: $prefix/.gitmodules detected — verify submodule handling."
  fi
  if [ -f "$prefix/.gitattributes" ]; then
    echo "WARNING: $prefix/.gitattributes detected — verify Git LFS handling."
  fi
  if git ls-files -- "$prefix" | grep -E '(^|/)\.env($|\.)' | grep -Ev '\.example$' >/dev/null 2>&1; then
    echo "ERROR: Tracked .env file detected under $prefix! Investigate before proceeding." >&2
    exit 1
  fi

  # 3. Native build & tests
  case "$app" in
    ceh)
      (cd "$prefix" && uv sync && uv run pytest -q)
      ;;
    aios)
      (cd "$prefix" && go vet ./... && make build)
      echo "  NOTE: Run 'make -C services/aios dev-db && make -C services/aios test' to execute Postgres 17 integration tests."
      ;;
    video-factory)
      (cd "$prefix" && node --test contentos/adapters/v1/*.test.mjs)
      local vf_ws vf_pub
      vf_ws="$(mktemp -d)"
      vf_pub="$(mktemp -d)"
      (
        trap 'rm -rf "$vf_ws" "$vf_pub"' EXIT
        cd "$prefix"
        if command -v uv >/dev/null 2>&1; then
          VIDEO_FACTORY_WORKSPACE="$vf_ws" VIDEO_FACTORY_PUBLISH_DIR="$vf_pub" \
            uv run --python 3.12 --with pytest --with pyyaml --with numpy pytest tests -q -rs
        else
          VIDEO_FACTORY_WORKSPACE="$vf_ws" VIDEO_FACTORY_PUBLISH_DIR="$vf_pub" \
            python3 -m pytest tests -q -rs
        fi
      )
      ;;
    reel-factory)
      (cd "$prefix" && uv sync && uv run pytest -v && (cd frontend && npm ci && npm run build))
      ;;
    contentforge)
      (cd "$prefix" && npm ci && npm run check && npm run test:unit)
      echo "  NOTE: Run DB suite with TEST_DATABASE_URL set (without it, 32/33 DB suites silently skip)."
      ;;
  esac

  # 4. Ensure native tests/builds did not dirty the working tree
  if [ -n "$(git status --porcelain)" ]; then
    echo "ERROR: Native verification of $app dirtied the working tree:" >&2
    git status --short >&2
    exit 1
  fi
  echo "  [OK] $app verification completed."
}

if [ "$TARGET" = "all" ]; then
  for app in ceh aios video-factory reel-factory contentforge; do
    if [ -d "apps/$app" ] || [ -d "services/$app" ]; then
      verify_one "$app"
    fi
  done
else
  verify_one "$TARGET"
fi
