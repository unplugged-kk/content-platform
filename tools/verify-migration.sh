#!/usr/bin/env bash
# Verifies git history preservation, LFS/submodule absence, and native tests for an imported component.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

TARGET="${1:-all}"

verify_one() {
  local app="$1"
  local prefix
  case "$app" in
    ceh)           prefix="apps/ceh" ;;
    aios)          prefix="services/aios" ;;
    video-factory) prefix="apps/video-factory" ;;
    reel-factory)  prefix="apps/reel-factory" ;;
    contentforge)  prefix="apps/contentforge" ;;
    *) echo "Unknown component: $app" >&2; exit 1 ;;
  esac

  echo "--- Verifying $app ($prefix) ---"
  test -d "$prefix" || { echo "ERROR: $prefix missing" >&2; exit 1; }

  # 1. History check
  local commits
  commits="$(git log --oneline -- "$prefix" | wc -l | tr -d ' ')"
  echo "  Preserved commits touching $prefix: $commits"
  if [ "$commits" -lt 2 ]; then
    echo "ERROR: Expected full history (>1 commit) for $prefix, found $commits" >&2
    exit 1
  fi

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
        VIDEO_FACTORY_WORKSPACE="$vf_ws" VIDEO_FACTORY_PUBLISH_DIR="$vf_pub" python3 -m pytest tests -q -rs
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
