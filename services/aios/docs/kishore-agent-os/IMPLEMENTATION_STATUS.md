# IMPLEMENTATION_STATUS - what is built

Snapshot authority: `../../STATUS.md`. Plan: `MASTER-PLAN.md`. Decisions: `architecture/decision-log.md`.

## Phase 0 and 1 (done)

Audit (12 evidence-cited documents) and contracts (adapter, agent record, state machine, events,
approvals, schema, API slice). See `audit/` and `architecture/contracts.md`.

## Phase 2 (done, per D-010 and round 004's one-pass brief)

| Component | State | Artefact |
|---|---|---|
| Postgres schema | applied and tested | `internal/store/migrations/0001_init.sql` - tasks, runs, run_steps, events, artifacts, approvals, outbox; approval immutability + expiry triggers; events append-only |
| Store layer | implemented | `internal/store/store.go` - transactional event+outbox append, event-key idempotency, outbox claim/backoff/dead-letter, approval decide/expire |
| Runtime contract | implemented | `internal/runtime/runtime.go` - Meta, Health, Launch, Stream, Cancel, Resume, Reattach, Kill |
| Deterministic fake | implemented | `internal/runtime/fake/fake.go` - scripted steps, permit barriers, approval stall, fail-at-step, duplicate delivery, cancel-ignoring mode, crash simulation, disk state |
| `pi` adapter | implemented | `internal/runtime/piadapter/pi.go` - headless `pi -p`, stdout line streaming, SIGTERM then SIGKILL, credential-free health from the auth file |
| Engine | implemented | `internal/engine/engine.go` - task/run lifecycle, pump, cancel with grace kill, approvals, executor gate, reconcile, stop/wait |
| Hashing | implemented | `internal/engine/hash.go` - canonical JSON v1, payload hash, action-envelope hash |
| Approval model | implemented | payload artifact + payload_hash + action_envelope (jsonb) + typed columns + action_hash + policy_version + rule_id + expires_at, immutable after creation |
| Executor gate | implemented | `Authorize` re-derives both hashes, checks decision, policy version, canonicalisation version, expiry against `clock_timestamp()`, and the stored artifact digest; fails closed |
| Events + SSE | implemented | `GET /api/runs/{id}/events?after=` with `seq` replay, at-least-once, client dedupes on `(run_id, seq)` |
| Outbox publisher | implemented | leasing claim, exponential backoff, `dead` after 8 attempts, surfaced in health |
| API | implemented | tasks, plan, runs, cancel, approvals, decision, authorize, health JSON + page |
| Health page | implemented | `GET /health`, credential-free |
| Credential-free startup | verified | service starts and serves with `pi` providers expired; runtimes report state, none are required |

## Explicitly not built in Phase 2 (per the brief)

Scheduler, substantial UI, knowledge tables/index, cost ledger, runtime isolation, MCP integration,
provider probes that spend money. Each has a decision or a queue row (`../../ACTIVE_WORK.md`).

## Not implemented at all yet

Phases 3-7 of `MASTER-PLAN.md`: adapter breadth (claude, codex, opencode, commandcode, cursor,
gemini), registry read-through from `dotfiles`, knowledge index, Mission Control UI, scheduler,
per-run scoped credentials.
