#!/usr/bin/env bash
set -euo pipefail

echo "=== content-platform toolchain doctor ==="

check_cmd() {
  local name="$1"
  local required="$2"
  if command -v "$name" >/dev/null 2>&1; then
    local ver
    case "$name" in
      git)             ver="$(git --version)" ;;
      python3)         ver="$(python3 --version)" ;;
      uv)              ver="$(uv --version)" ;;
      node)            ver="$(node --version)" ;;
      npm)             ver="npm $(npm --version)" ;;
      go)              ver="$(go version)" ;;
      ffmpeg)          ver="$(ffmpeg -version | head -n 1)" ;;
      ffprobe)         ver="$(ffprobe -version | head -n 1)" ;;
      docker)          ver="$(docker --version)" ;;
      gh)              ver="$(gh --version | head -n 1)" ;;
      git-filter-repo) ver="$(git-filter-repo --version 2>&1 | head -n 1)" ;;
      *)               ver="$(command -v "$name")" ;;
    esac
    printf "  [PASS] %-14s %s\n" "$name" "$ver"
  else
    if [ "$required" = "required" ]; then
      printf "  [FAIL] %-14s MISSING (required)\n" "$name"
      MISSING_REQUIRED=1
    else
      printf "  [WARN] %-14s not installed (optional / app-specific)\n" "$name"
    fi
  fi
}

MISSING_REQUIRED=0
check_cmd git required
if git subtree --help >/dev/null 2>&1; then
  printf "  [PASS] %-14s available\n" "git-subtree"
else
  printf "  [FAIL] %-14s MISSING (required for Phase 3 migration)\n" "git-subtree"
  MISSING_REQUIRED=1
fi
check_cmd python3 required
check_cmd uv optional
check_cmd node optional
check_cmd npm optional
check_cmd go optional
check_cmd ffmpeg optional
check_cmd ffprobe optional
check_cmd docker optional
check_cmd gh optional
check_cmd git-filter-repo optional

echo ""
if [ "$MISSING_REQUIRED" -ne 0 ]; then
  echo "One or more required tools are missing."
  exit 1
fi
echo "Doctor check complete."
