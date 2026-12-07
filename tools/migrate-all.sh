#!/usr/bin/env bash
# Runs all 5 history-preserving imports in prioritized bottom-up order,
# verifying parity and running native tests after each import before continuing.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

ORDER=(ceh aios video-factory reel-factory contentforge)

for app in "${ORDER[@]}"; do
  case "$app" in
    aios) prefix="services/aios" ;;
    *)    prefix="apps/$app" ;;
  esac

  echo ""
  echo "============================================================"
  echo "Phase 3 Import Step: $app ($prefix)"
  echo "============================================================"
  if [ -d "$prefix" ]; then
    echo "  [SKIP IMPORT] $prefix already exists; running verification only."
  else
    bash "$SCRIPT_DIR/migrate-repo.sh" "$app" ${1+"$@"}
  fi
  bash "$SCRIPT_DIR/verify-migration.sh" "$app"
done

echo ""
echo "All 5 repositories imported and verified."
echo "Next: record exact outputs in docs/migration/VALIDATION-REPORT.md and update docs/migration/MIGRATION-LEDGER.md."
