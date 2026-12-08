# CHECKLIST - what "done" requires

Base, every change:

- [ ] Git read first: branch, HEAD, upstream, `git status`; nothing uncommitted is lost.
- [ ] Claim has evidence: a path, a command with output, or a frame. No pointer, no claim.
- [ ] Evidence level labelled: REPORTED < INSPECTED < IMPLEMENTED < TESTED < INTEGRATION < RUNTIME <
      PRODUCTION.
- [ ] Bundle updated: `STATUS.md`, the `ACTIVE_WORK.md` row, `HANDOVER.md`, plus `CHANGELOG.md` /
      `BUGS.md` when they apply.
- [ ] Plain dashes, no secrets, no invented SHAs or counts.
- [ ] Pushed; the handover states the full SHA and what was not run.

## By kind of change

| Kind | Extra checks |
|---|---|
| Documentation | every internal link resolves; no two files claim to be the current snapshot; archive anything superseded |
| Video or knowledge analysis | every claim cites a frame; OCR cross-check for any name or heading; ledger and quality report regenerated (`python3 tools/build-ledger.py`) |
| Control-plane code (Phase 2) | `go vet` and `go test ./...`; one real `pi -p` smoke test behind a build tag; restart durability demonstrated; approval hash mismatch rejected |
| Schema or migration | migration up and down on a local database; no live database touched without an approval record |
| Runtime adapter | health probe returns `ready`, `missing`, `unauthenticated`, `rate_limited` or `broken` with the command and stderr line that proved it; cancellation recorded |
| UI | both themes; empty, loading, error and full states; no fake live state - anything not event-backed shows as polled with a timestamp |
| Anything touching `dotfiles` | `make check` exit 0 from `../unplugged-kk/dotfiles`; video-knowledge tests still 36/36 |
| Security-relevant | blast radius written down first; approval path unchanged or strengthened; audit finding referenced |
| Collaboration channel | ChatGPT wrote only inside `chatgpt/`; proposals numbered; `ROUND.json` advanced by exactly one party |

## What does not count as done

- A local pass reported as CI.
- A unit test reported as a live run.
- "Implemented" claimed for a contract that exists only as markdown.
- A phase marked complete without its acceptance criteria demonstrated (`MASTER-PLAN.md`).
