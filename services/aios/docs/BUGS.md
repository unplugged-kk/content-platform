# BUGS

Open and recently closed. A defect closes only with the command or evidence that showed it gone.

| id | severity | where | status |
|---|---|---|---|
| BUG-001 | high | video analysis: invented prompt heading | closed |
| BUG-002 | high | video analysis: browser chrome read as product UI | closed |
| BUG-003 | low | `video-knowledge` sampler docstring overstated capability | closed (docs), behaviour intentionally kept |
| BUG-004 | medium | analysis tooling: `yt-dlp` binary unusable on arm64 | open (workaround in use) |
| BUG-005 | high | subagents: provider credentials dead mid-session | closed for anthropic/openai-codex, open for openai/xai |
| BUG-006 | medium | `pi` has no MCP servers configured | open |

## BUG-001 - invented prompt heading (closed)

- **Where:** `inspection/prompt-verify/` (second vision pass), surfaced in `prompt-verbatim.md`.
- **Symptom:** the section `STEP 5: DESIGN SYSTEM` appeared in a transcription but in no frame.
- **Evidence it was wrong:** `grep -i "step 5" ` over all 3,100 `ocr/frame_*.json` returns no panel
  heading; a targeted re-read of `frames/frame_002805.jpg` returned `STEP 3: STACK`, `STEP 4: DATA
  MODEL`, and "a third STEP heading is cut off at the bottom edge - glyph tops only, illegible".
- **Cause:** a vision model completed a cut-off heading from partial glyphs.
- **Fix:** `tools/order-prompt.py` labels the section by content, sorts it between STEP 4 and STEP 6,
  and refuses to name it after an unread heading; `build-ledger.py` gained a `no_invented_headings`
  requirement.
- **Closed by:** commit `aa7ceb7`; documented in `knowledge-library/ai-agent-os-video/prompts-extracted.md`
  section 1.2.

## BUG-002 - browser chrome read as product UI (closed)

- **Where:** `applications-discovered.md`, `visual-observations.md`, `workflows-discovered.md`.
- **Symptom:** claims that the app showed engine chips "Ask Gemini / Codex / Claude Code".
- **Evidence:** "Ask Gemini" is Chrome's toolbar button and "Claude Code" is a bookmark on
  `frames/frame_000001.jpg`; the app's own selector reads `Engine: Auto / Grok Bot / Claude / Gemini`.
- **Cause:** a single vision pass conflated browser chrome with app UI.
- **Fix:** corrected all three documents; added `inspection/claim-verification.md` as the independent
  record.
- **Closed by:** commit `d39af8a`.

## BUG-003 - sampler docstring overstated capability (closed in docs)

- **Where:** `dotfiles/skills/video-knowledge/scripts/visual_sampler.py`.
- **Symptom:** module docstring claimed scene detection and perceptual deduplication; `is_key_change`
  is hard-coded `True` and no dedup exists.
- **Fix:** docstring now states what each mode does and that scene grouping is the caller's job.
  Behaviour left unchanged on purpose: legacy output is pinned by 36 tests.
- **Closed by:** commit pending in `dotfiles` working tree (row VK-01). Reopen if a caller relies on
  `is_key_change`.

## BUG-004 - `yt-dlp` binary unusable on arm64 (open, workaround)

- **Where:** `/usr/local/bin/yt-dlp` (x86_64 Cellar build on an arm64 host).
- **Symptom:** `Bad CPU type in executable`.
- **Workaround in use:** `python3 -m yt_dlp` (2026.10.21) works; that is what downloaded the source
  video.
- **Would close it:** `brew reinstall yt-dlp` (arm64 bottle) and `yt-dlp --version`. Not checked.

## BUG-005 - provider credentials dead mid-session (partly closed)

- **Where:** subagent launches and vision probes.
- **Symptom:** `anthropic ... invalid_grant / Refresh token expired`; google/opencode `401`; commandcode
  `403 MODEL_NOT_IN_PLAN`; `openai` and `xai` past expiry in `~/.pi/agent/auth.json`.
- **Closed for:** anthropic and openai-codex after the user re-authenticated; verified with
  `pi -p --provider anthropic --model anthropic/claude-sonnet-5-5 "Reply READY"`.
- **Still open:** `openai` and `xai`.
- **Design consequence:** provider health is data with a recorded probe (D-004).

## BUG-006 - `pi` has no MCP servers (open)

- **Where:** the runtime that owns the orchestration extensions.
- **Symptom:** `pi mcp list` returns "No MCP servers configured", while claude, commandcode, cursor,
  opencode, codex and grok each carry 5+.
- **Impact:** graft, codegraph, claude-mem and headroom are unreachable from `pi`.
- **Would close it:** wiring the 5 servers from `dotfiles/mcp/servers.json` into pi's config and
  showing one successful `tools/list`. Not checked.

## BUG-007 - duplicate event consumed a sequence number (closed)

- **Where:** `internal/store/store.go` `AppendEvent`.
- **Symptom:** a replayed runtime event advanced `runs.cursor_seq` before the uniqueness check, so a
  deduplicated delivery left a permanent gap in `events.seq`.
- **Cause:** cursor advance happened before the producer-key lookup.
- **Fix:** look up `(run_id, event_key)` first and return the stored event without touching the
  cursor; `event_key` is inserted as NULL when absent (`nullif($5,'')`) because a partial unique index
  does not treat `''` as NULL.
- **Evidence:** `TestDuplicateDeliveryIsIdempotent` and `TestRestartReattachContinuesFromCursor` both
  assert no gaps; 18/18 tests pass.

## BUG-008 - approval payload artifact digest never matched the stored hash (closed)

- **Where:** `internal/engine/engine.go` `RequestApproval`.
- **Symptom:** `payload digest mismatch` error on every approval.
- **Cause:** the artifact stored raw request bytes while `payload_hash` hashes canonical JSON.
- **Fix:** store the canonical bytes in the artifact, so digest == `payload_hash` by construction, and
  keep `Authorize` re-deriving from the executed payload.
- **Evidence:** `TestApprovalApproveResumeAndAuthorize` and the live E2E both pass.

## BUG-009 - runtime that ignored cancellation blocked the fake forever (closed)

- **Where:** `internal/runtime/fake/fake.go`.
- **Symptom:** cancel tests hung until the grace kill, then reported success instead of `failed`.
- **Cause:** the permit wait did not select on cancellation or kill, and an exhausted script
  auto-succeeded.
- **Fix:** the wait selects on `permits`, `cancelCh`, `doneCh` and `ctx`; with `IgnoreCancel` the fake
  keeps running until killed; `Kill` closes `doneCh`.
- **Evidence:** `TestCancelCooperative` and `TestCancelKillsAfterGrace` (reason `grace_elapsed`).
