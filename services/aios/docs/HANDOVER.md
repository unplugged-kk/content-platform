# HANDOVER

Newest session first. Each section: branch, commit, commands and results, files touched, what not to
redo, what to read next.

---

## 2026-12-01 - Phase 2 slice implemented and verified (one pass, per ChatGPT round 004)

**Branch / commit:** `main`; this section describes the work that landed with it (re-verify the SHA:
`git log -1 --format=%H`). `collab/chatgpt` advanced with it.

**What was built** - a working control plane, not a design: Go service (`cmd/aiosd`), Postgres schema
with approval-immutability and event-append-only triggers (`internal/store/migrations/0001_init.sql`),
runtime contract with a deterministic fake and a headless `pi` adapter, engine with state machine,
outbox-carrying event writes, cancellation with grace kill, reconciliation, and a fail-closed executor
gate that re-derives payload and action hashes (`internal/engine`), REST + SSE + health page
(`internal/api`).

**Commands and results (this session)**

| Command | Result |
|---|---|
| `go build ./...` / `go vet ./...` | exit 0 |
| `AIOS_TEST_DSN=... go test -count=1 ./...` | **18 tests pass** (store 3, engine 10, api 3, piadapter 2) |
| `make dev-db` | Postgres 17 in docker on 55433 (`aios/aios`), databases `aios_test`, `aios_dev` |
| `./scripts/e2e.sh http://127.0.0.1:8101` | `E2E OK: ... state=succeeded`; tampered authorize 403, real one 200 |
| kill -9 the daemon mid-run, restart | `reconciled reattached=0 lost=1`; run `failed` with committed seq intact; retry `attempt 2` |
| `GET /api/health` | fake + pi `ready`; anthropic/openai/xai `unauthenticated` - startup needs no credentials |

**Do not redo**

- Do not re-derive the schema or the hashing; `internal/store/migrations/0001_init.sql` and
  `internal/engine/hash.go` are the contract, and 18 tests pin their behaviour.
- Do not add sleeps to make the fake tests pass; the fake is permit-gated by design (`Permit`).
- Do not enable `AIOS_PI_SMOKE` casually: it spends a real provider call.
- Do not implement Phase 3 adapters before reading D-010/D-014 - the contract is fixed on purpose.

**Read next**

`docs/ACTIVE_WORK.md` rows W-02 (done) and W-08 (Phase 3 adapters), `README.md` for the run commands,
`docs/kishore-agent-os/END_TO_END_VALIDATION.md` for the evidence, and
`docs/kishore-agent-os/chatgpt/STATUS.md` for the collaboration cursor.


## 2026-11-29 - documentation bundle, collaboration channel, video analysis verification

**Branch / commit:** `main` at `83c9c29f63c96e031823213150d6f1c9264eb414` when the session's work was
verified; the bundle landed in `4afdf66e17b9e48a588e7ef316e79f9db53cad4b`, pushed to `origin/main`;
`collab/chatgpt` advanced to the same SHA. Working tree clean at time of writing.

**What this session did**

1. Phase 0 audit (12 evidence-cited documents) and Phase 1 contracts (`architecture/contracts.md`,
   `decision-log.md` D-001..D-009, `MASTER-PLAN.md`).
2. Analysed the reference video at 2 FPS end to end; built `knowledge-library/ai-agent-os-video/`
   (frames, OCR, slides, recovered prompt, inventories, ledger, quality report).
3. Two independent corrections of that analysis after review (see `BUGS.md` BUG-001, BUG-002).
4. Created the collaboration channel and this documentation bundle.

**Commands and results (verified this session)**

| Command | Result |
|---|---|
| `git status --short` in `aios` | clean; `main` 0 ahead / 0 behind `origin/main` |
| `cd dotfiles/skills/video-knowledge/tests && python3 -m unittest discover -s . -p 'test_*.py'` | `Ran 36 tests`, `OK` (0.480 s) |
| `make check` in `../unplugged-kk/dotfiles` | exit 0; node runner `tests 52`, `skipped 0`, `todo 0` |
| `ffprobe` on the source video | 1550.234 s, 60 fps CFR, 1920x1080, 93,009 source frames |
| `python3 tools/build-ledger.py` | 87 ledger claims; quality report 11 requirements, 8 known gaps |
| `curl -o /dev/null -w "%{http_code}"` on 7 raw URLs of `collab/chatgpt` | all 200 |

**Files touched (high level)**

- `docs/*` bundle (this session), `docs/kishore-agent-os/**` (audit, architecture, chatgpt channel),
  `knowledge-library/ai-agent-os-video/**` (13 deliverables plus `tools/` and `inspection/`).
- `../unplugged-kk/dotfiles`: `skills/video-knowledge/scripts/{visual_sampler,video_knowledge_cli}.py`,
  `skills/video-knowledge/tests/test_visual_sampler.py`,
  `home/.pi/agent/subagent-manager/agents/researcher.yml`. **Uncommitted** (row VK-01).

**Do not redo**

- Do not re-run the video extraction or the vision passes; the artefacts exist and are reproducible
  with the documented commands in `../README.md`. Re-running costs hours and money.
- Do not re-litigate D-001..D-008; the rejected alternatives are recorded with reasons.
- Do not "fix" the legacy sampler's budget behaviour: it is deliberately unchanged for backwards
  compatibility (36 tests pin it).
- Do not install the upstream video skill (D-007); only its scene-detection idea is worth porting.

**Sync round 001 (ChatGPT collaboration)** - same session, after the bundle landed: ChatGPT's round 1
produced three proposals; all three were accepted (`decision-log.md` D-009 protocol, D-010, D-011);
`contracts.md` sections 5 and 6 were updated from them; the read-only T3 evidence was recorded in
`kishore-agent-os/architecture/t3-spike-evidence.md`; the cursor in
`kishore-agent-os/chatgpt/ROUND.json` now points at ChatGPT round 2. Nothing was enabled, started or
spent. Do not re-run the read-only T3 inspection - the transcript is in that evidence file.

**Sync round 002 (ChatGPT collaboration)** - same session: ChatGPT answered the payload gap and the
projection question and peer-reviewed the contract edits. Recorded as D-012 (T3 is never the approval
authority; our executor gate verifies payload hash + action hash + policy version + scopes, fail-closed)
and D-013 (projection acceptable only as a disposable commit-pinned build artefact). All four of its
contract corrections were applied to `architecture/contracts.md` sections 5 and 6. Cursor is now at
ChatGPT round 3. Still not run: the isolated-profile spike, which needs explicit owner approval.

**Sync round 003 (isolated T3 spike, owner-approved)** - same session: a separate server on
`127.0.0.1:3799` with `--base-dir /tmp/t3-spike` ran the spike under a 7-call budget. D-009 closed as
**NO-GO**: Q2 fails (T3 drives only its own Claude/Codex provider instances, not the seven local CLIs),
Q6 fails (definitions are T3-owned files in an undocumented format), Q1's restart test was therefore
unrunnable. Q4 passed (HTTP/WebSocket, pairing, bearer sessions) and Q3 passed for workflow questions,
which do keep `request_json` + `schema_json` + `deadline`. D-014 records that the control plane owns the
run engine. 0 of 7 provider calls were used. Live `~/.t3` fingerprint is byte-identical and Labs is still
off. Do not re-run this spike; the record is in `kishore-agent-os/architecture/t3-spike-run.md`.

**Sync round 004 (ChatGPT round 3)** - same session: ChatGPT endorsed the D-009 NO-GO, reaffirmed D-012
after the Q3 correction (a workflow question is a conversation artefact, not an authorisation), and
proposed D-015, which was accepted in full: seven gates - fleet parity, versioned control API, durability,
approval interposition, definition ownership, migration/rollback rehearsal, operational and legal fit - for
any future replacement run engine. D-014 stays the default. Phase 2 is the next work; round 4 asks are in
`chatgpt/INBOX.md` (schema review, fake-runtime contract, first-slice boundary).

**Read next**

`docs/STATUS.md` for the snapshot, `docs/ACTIVE_WORK.md` row W-01 for the blocking decision, then
`docs/kishore-agent-os/architecture/decision-log.md` D-009. For the chat channel:
`docs/kishore-agent-os/chatgpt/CHATGPT-SYSTEM.md` (round protocol) and `WORK.md` (charter).
