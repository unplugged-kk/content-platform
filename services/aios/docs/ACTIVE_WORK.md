# ACTIVE_WORK - the register

One row per workstream. A row is current only when its evidence was checked; "not reconciled" means
git was read and the product was not. Snapshot facts live in `STATUS.md`.

| id | workstream | status | owner | next action |
|---|---|---|---|---|
| DOC-01 | documentation bundle + collaboration channel | done, pushed | coding agent | keep current each session; advance `collab/chatgpt` on every sync |
| W-01 | T3 Code spike (D-009) - build vs integrate | **closed: NO-GO**, endorsed by ChatGPT round 3 | coding agent | none - D-015 sets the bar any future candidate must clear; T3 remains an optional Claude/Codex-only history surface at Phase 5 |
| W-02 | Phase 2 first slice | **done** - built, tested, E2E-verified | coding agent | none; see `kishore-agent-os/END_TO_END_VALIDATION.md` |
| W-08 | Phase 3 adapter breadth | open | coding agent | claude, codex, opencode, commandcode, cursor, gemini adapters behind the same contract |
| W-09 | one real `pi` generation smoke | open, spends 1 provider call | Kishore | `AIOS_PI_SMOKE=1 go test ./internal/runtime/piadapter/` |
| W-04 | approval policy language | **decided (D-011, tightened by D-012)**; transcription done in `contracts.md` section 5 | both | write the policy document + rule-table tests when Phase 2 code starts |
| W-05 | event vocabulary | open, needed before Phase 2 code | both | ChatGPT round 4 reviews the schema; the event list lands with the first migration |
| W-07 | security controls S-01, S-02 | open, high; D-011/D-012 give the design answer | both | implement deny-by-default policy + fail-closed executor gate; S-01 (repo-wide trust) still unaddressed |
| VK-01 | `dotfiles` video-knowledge 2 FPS mode | implemented, **uncommitted** | Kishore decides | commit as two changes or discard; tests already pass (36) |
| ENV-01 | installed hub copy of `video-knowledge` is stale | open | Kishore decides | run `scripts/sync-skills.sh --local` (mutates 13 host trees) or leave |

## DOC-01 - documentation bundle and collaboration channel

Objective: a next agent can start without this chat, and ChatGPT can work the same repo without
copy-paste. Branch `main` (bundle), `collab/chatgpt` (channel). Evidence: `docs/README.md` lists the
bundle; `kishore-agent-os/chatgpt/` holds the round protocol, charter (`WORK.md`), status digest and
cursor (`ROUND.json` at `next_round: 1`, `next_actor: chatgpt`). Decision so far: branch is the only
channel; ChatGPT writes only inside `chatgpt/`. Next action: run sync rounds, rewriting `STATUS.md`
digest and advancing the cursor. Verified 2026-11-29.

## W-01 - T3 Code spike

Objective: decide whether T3 Code owns durable runs or we write the Go control plane. Evidence:
`t3 --help`, `t3 workflow --help`, `~/.t3/userdata/statev2.sqlite` tables (`orchestration_v2_events`,
`orchestration_v2_effect_outbox`, `orchestration_command_receipts`, `layout_command_approvals`); server
listening on `127.0.0.1:3773`; workflows off behind a Labs flag. Decision so far: provisional (D-009), now with read-only answers in
`kishore-agent-os/architecture/t3-spike-evidence.md` - isolation via `--base-dir` works, events carry a
per-run sequence, approvals are `command_hash`-bound with no payload column, `t3 serve` is an
HTTP/WebSocket server with pairing auth, no published API contract, 999 MB SQLite store, definition
loading unproven. Closed 2026-11-29 by the owner-approved isolated spike (`kishore-agent-os/architecture/t3-spike-run.md`):
Q4 passed (HTTP/WS, pairing, sessions), Q3 passed for workflow questions (`request_json` +
`schema_json` + `deadline`) but layout approvals stay hash-only, Q2 failed (only T3-managed
Claude/Codex provider instances, no surface for the seven local CLIs), Q6 failed (definitions are
T3-owned files in an undocumented format), and Q1's restart test was therefore not runnable. Verdict:
NO-GO; D-014 records that the control plane owns the run engine. Isolation verified: live `~/.t3`
fingerprint identical, Labs still off, 0 of 7 provider calls used.

## W-02 - Phase 2 first slice

Objective: the smallest vertical slice that proves task -> run -> events -> approval -> artifact.
Blocked: the adapter choice depends on W-01. Evidence: `kishore-agent-os/MASTER-PLAN.md` Phase 2 exit
criteria, `architecture/contracts.md` sections 1, 6, 7. Decision so far: `pi` is the first adapter
(`pi -p` verified working). Next action: after W-01, file the slice with tables, exit criteria and a
cut list. Verified 2026-11-29 (design only).

## W-04 - approval policy language

Objective: replace literal prefix denies (which `rm -fr` walks past) with an evaluated policy over
shell, publish, spend, infra and secret access. Evidence: `kishore-agent-os/audit/security-audit.md`
S-02; `~/.config/opencode/opencode.jsonc` allows `shell:*` with `"rm -rf *"` as the only deny.
Decision so far: approvals carry payload + hash (D-005). Next action: propose the rule format and
evaluation order. Verified 2026-11-29.

## W-05 - event vocabulary

Objective: a closed list of run event types with payload fields that serve the UI, SSE replay and the
outbox. Evidence: `architecture/contracts.md` section 4 (schema written, vocabulary open). Decision so
far: at-least-once delivery, consumers idempotent on `(run_id, seq)` (D-003). Next action: propose the
list. Verified 2026-11-29.

## W-07 - security controls for the current machine

Objective: design controls that hold under the audit's findings without pretending the machine is
already safe. Evidence: `security-audit.md` S-01 (trust covers all of `~/git`) and S-02 (unattended
shell by default). Decision so far: none accepted; both are recorded as live exposures. Next action:
propose per-run scoped credentials and a deny-by-default shell policy. Verified 2026-11-29.

## VK-01 - dotfiles video-knowledge 2 FPS mode

Objective: explicit 2 FPS evidence sampling in the existing skill, without changing legacy behaviour.
Branch: `../unplugged-kk/dotfiles` working tree, uncommitted. Evidence: 36/36 tests pass including 3 new
sampler tests; `make check` exit 0; 3,100 frames extracted from the reference video with PTS mapping.
Decision so far: legacy budget sampler untouched (12 frames, 5 s floor); new path opt-in via `--fps`.
Next action: Kishore commits it as two changes (sampler+test, CLI) or discards. Verified 2026-11-29.

## W-02 - Phase 2 first slice

Objective: the smallest vertical slice proving task -> plan -> run -> events -> approval -> artifact,
credential-free. Branch `main`. Evidence: `go build`/`go vet` exit 0; **18 tests pass**; live
`scripts/e2e.sh` returned `E2E OK ... state=succeeded`; killing the daemon mid-run reconciled as
`reattached=0 lost=1`, marked the run failed with its committed sequence intact, and the retry was
attempt 2; health reports per-provider state from the auth file without a provider call. Decision so
far: D-010 (fake runtime + `pi`), D-011 (deny-first policy shape), D-012 (our gate is the authority).
Next action: none - Phase 3 (adapter breadth) is the next workstream. Verified 2026-12-01.

## ENV-01 - stale installed skill copy

Objective: the installed hub copy should match the repo's working tree. Evidence:
`diff -rq skills/video-knowledge ~/.agents/skills/video-knowledge` shows differences from this
session's work. Decision so far: not run, because the sync mutates 13 host trees. Next action: Kishore
runs `scripts/sync-skills.sh --local` when ready. Verified 2026-11-29.
