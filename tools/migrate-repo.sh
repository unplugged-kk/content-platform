#!/usr/bin/env bash
# History-preserving single-repository import using `git subtree add` (no --squash, --no-tags).
# Pinned to exact verified `origin/main` SHAs from docs/migration/SOURCES.md.
# Never modifies, force-pushes, or rewrites source repositories.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

usage() {
  cat <<'EOF'
Usage: ./tools/migrate-repo.sh <ceh|aios|video-factory|reel-factory|contentforge> [--from-github]

By default, fetches read-only from the verified local clone under /Users/kishore/git/<repo>
if present, otherwise falls back to https://github.com/unplugged-kk/<repo>.git.
Pass --from-github to force fetching directly from GitHub.
EOF
  exit 1
}

[ $# -ge 1 ] || usage
APP="$1"
FORCE_GITHUB="${2:-}"

case "$APP" in
  ceh)
    REPO_NAME="creative-engineering-hub"
    TARGET_PREFIX="apps/ceh"
    PINNED_SHA="ad1e1333df230df8dfbef190d90359be832e5667"
    SOURCE_BRANCH="main"
    ;;
  aios)
    REPO_NAME="aios"
    TARGET_PREFIX="services/aios"
    PINNED_SHA="133401495730b7ae10c377b31027bf770d5520bd"
    SOURCE_BRANCH="main"
    ;;
  video-factory)
    REPO_NAME="video-factory"
    TARGET_PREFIX="apps/video-factory"
    PINNED_SHA="460c662a5c974ef052fc950ac2fea5526dca1237"
    SOURCE_BRANCH="main"
    ;;
  reel-factory)
    REPO_NAME="reel-factory"
    TARGET_PREFIX="apps/reel-factory"
    PINNED_SHA="bc770cab13eca4fbd21eaf43a1400073356a0395"
    SOURCE_BRANCH="main"
    ;;
  contentforge)
    REPO_NAME="ContentForge"
    TARGET_PREFIX="apps/contentforge"
    PINNED_SHA="68dc6ed56160d58acdad1bf0e5857beafb4c2fc8"
    SOURCE_BRANCH="main"
    ;;
  *)
    echo "Unknown component: $APP" >&2
    usage
    ;;
esac

# 0. Verify git subtree is available
if ! git subtree --help >/dev/null 2>&1; then
  echo "ERROR: 'git subtree' is not available in this Git installation." >&2
  exit 1
fi

# 1. Require clean working tree
if [ -n "$(git status --porcelain)" ]; then
  echo "ERROR: Working tree is not clean. Commit or stash changes before importing $APP." >&2
  git status --short >&2
  exit 1
fi

# 2. Prevent accidental double-import
if [ -d "$TARGET_PREFIX" ]; then
  echo "ERROR: Target directory '$TARGET_PREFIX' already exists. Aborting." >&2
  exit 1
fi

# 3. Resolve read-only source URL
LOCAL_CLONE="/Users/kishore/git/$REPO_NAME"
if [ "$FORCE_GITHUB" != "--from-github" ] && [ -d "$LOCAL_CLONE/.git" ]; then
  SOURCE_URL="$LOCAL_CLONE"
else
  SOURCE_URL="https://github.com/unplugged-kk/${REPO_NAME}.git"
fi

REMOTE_NAME="import-${APP}"
cleanup_remote() {
  git remote remove "$REMOTE_NAME" >/dev/null 2>&1 || true
}
trap cleanup_remote EXIT

echo "=== Importing $APP ==="
echo "  Source:        $SOURCE_URL"
echo "  Target prefix: $TARGET_PREFIX"
echo "  Pinned SHA:    $PINNED_SHA ($SOURCE_BRANCH)"

# 4. Fetch read-only without tags (prevents tag collisions)
git remote remove "$REMOTE_NAME" >/dev/null 2>&1 || true
git remote add "$REMOTE_NAME" "$SOURCE_URL"
git fetch --no-tags "$REMOTE_NAME" "$SOURCE_BRANCH"

FETCHED_SHA="$(git rev-parse "${REMOTE_NAME}/${SOURCE_BRANCH}")"
if [ "$FETCHED_SHA" != "$PINNED_SHA" ]; then
  echo "WARNING: ${REMOTE_NAME}/${SOURCE_BRANCH} is at $FETCHED_SHA (expected $PINNED_SHA)." >&2
  echo "Checking if pinned SHA $PINNED_SHA is reachable in fetched history..." >&2
  git cat-file -e "${PINNED_SHA}^{commit}" || {
    echo "ERROR: Pinned commit $PINNED_SHA not found. Update docs/migration/SOURCES.md intentionally before proceeding." >&2
    exit 1
  }
fi

# 5. Execute history-preserving subtree import (NO --squash!)
# Note: -m is placed before the commit SHA for compatibility with all git-subtree versions.
git subtree add \
  --prefix="$TARGET_PREFIX" \
  -m "chore(migration): import ${APP} (${REPO_NAME}@${PINNED_SHA:0:8}) with full Git history" \
  "$PINNED_SHA"

# 6. Immediate exact tree parity check (contents + executable file modes) against pinned SHA
echo "Verifying exact tree parity (contents + modes) between ${PINNED_SHA} and HEAD:${TARGET_PREFIX}..."
git diff --exit-code "$PINNED_SHA" "HEAD:${TARGET_PREFIX}"

COMMIT_COUNT="$(git log --oneline -- "$TARGET_PREFIX" | wc -l | tr -d ' ')"
echo "SUCCESS: Imported $APP into $TARGET_PREFIX ($COMMIT_COUNT history commits preserved, 0 tree diff)."
