# Kishore Agent OS - master plan

Phase 0 (audit) and Phase 1 (contracts) are complete. Nothing is implemented yet. This plan is
ordered so that each phase ends with something runnable and verifiable, and so that no phase depends
on a provider credential that was dead on the audit date (2026-11-29).

Evidence base: `audit/` (12 documents), `architecture/contracts.md`, and the analysed reference
product in `../../knowledge-library/ai-agent-os-video/`.

## Phase 0 - forensic audit (done)

| Deliverable | State |
|---|---|
| `audit/repository-inventory.md` | done - dotfiles is the definition layer, HEAD `12ad741` = `origin/main` |
| `audit/agent-inventory.md` | done - 4 canonical roles across 5 hosts, 12 live Pi subagents, pstack role taxonomy |
| `audit/runtime-inventory.md` | done - 7 headless-capable runtimes, exact flags verified |
| `audit/skill-inventory.md` | done - 645 installed skill dirs, pinning and quarantine verified |
| `audit/mcp-inventory.md` | done - 5 servers in the manifest, drift matrix, reachability unverified |
| `audit/application-inventory.md` | done - installed apps/CLIs and the drivable surfaces |
| `audit/memory-inventory.md` | done - 8 memory mechanisms, none authoritative |
| `audit/automation-inventory.md` | done - no agent scheduler; launchd daemons are unrelated |
| `audit/security-audit.md` | done - 11 findings, 2 high, with the smallest fix each |
| `audit/integration-gaps.md` | done - configured vs operational, incl. the provider-credential matrix |
| `audit/architecture-gaps.md` | done - capability matrix across the 14 discovery dimensions |
| `audit/video-ingestion-assessment.md` | done - upstream video skill assessed, port select parts only |

## Phase 1 - architecture and contracts (done, proposal)

- `architecture/contracts.md`: runtime adapter contract, agent record, state machine, event model,
  approval model, SQL schema, first API slice.
- `architecture/decision-log.md`: the decisions and the alternatives rejected with reasons.

## Phase 2 - control plane core (next, gated on one spike)

**Gate before any code:** the T3 Code spike in `architecture/decision-log.md` D-009. T3 v0.1.13 is
installed, running on `127.0.0.1:3773`, and already provides durable workflow runs, questions,
cancel/resume, webhooks and an events + outbox + receipts schema. Answer its six questions first; if
it passes, this project's own service shrinks to a registry + knowledge API that submits runs to T3.
The steps below are the plan of record if the spike fails.

Scope: one Go binary, Postgres, no UI beyond a health page.

1. `tasks`, `runs`, `run_steps`, `events`, `approvals`, `artifacts` tables (contracts section 6).
2. `AgentRuntime` interface + **one** adapter: `pi` (verified `pi -p`, and this machine already uses
   it). Health probe that reports provider state per provider, not per runtime.
3. Task -> plan -> run -> events -> approval happy path, exercised by a test that launches a real
   `pi -p` run in a scratch worktree and asserts the event sequence.
4. Outbox publisher and SSE stream.
5. Cancellation: signal then kill, both recorded as events.

Exit criteria: a task can be created, planned, run on `pi`, stream events live, stop at an approval,
and survive a control-plane restart with its state intact. Everything must pass without anthropic
credentials.

## Phase 3 - runtime and registry breadth

- Adapters: `claude --print`, `codex exec`, `opencode run`, `commandmode -p`, `cursor agent -p`
  (in that order, by verified headless support).
- Registry ingestion from `dotfiles` (read-only) with commit pinning, so an agent record can be traced
  to the exact definition revision.
- Model routing with declared fallback and recorded `routing_reason`.
- Worktree isolation through the existing `treehouse` pool, not a new manager.

Exit criteria: two different runtimes produce the same event vocabulary for the same task shape.

## Phase 4 - intelligence and discovery

- Read-through knowledge index over `claude-mem` (SQLite FTS5, 1357 observations), the four session
  stores, and video libraries; pointers and hashes only, no copies.
- Prompt registry seeded with the reconstructed build prompt and the in-app templates from the video
  analysis (`prompts-extracted.md`).
- Application discovery registry seeded from `applications-discovered.md` and the machine inventory,
  with the status ladder: discovered -> researched -> evaluated -> installed -> integrated.
- Cost ledger fed by run usage, plus manual subscriptions.

## Phase 5 - Mission Control UI

- Next.js + TypeScript + Tailwind + shadcn/ui, dark-first with the palette already agreed in the brief.
- Screens in this order: Overview (waiting approvals first), Runs (live, SSE), Agents, Approvals,
  Tasks, Health, then Knowledge, Prompts, Applications, Costs, Schedules.
- Keyboard-first command palette; every table dense and sortable; no fake "live" state - anything not
  event-backed shows as polled with a timestamp.

## Phase 6 - automation and hardening

- Scheduler backed by Postgres rows (no cron dependency), with the same run/approval semantics.
- Security: per-run scoped credentials, deny-by-default shell, approval payload hashing, audit log,
  secret scanning gate, and the four controls from `audit/security-audit.md` S-01..S-05.
- Reliability: idempotent task creation, retry as new run, crash recovery via outbox replay.

## Phase 7 - production readiness

- Docker Compose locally; macOS launchd option; VPS optional.
- Backups and restore drill for Postgres; retention policy for events and artifacts.
- OpenTelemetry traces for run lifecycles; structured logs with run correlation ids.

## Definition of done for the first slice (copy this into the issue)

1. `POST /api/tasks` with an objective returns a plan draft within one model call.
2. Approving the plan launches a run on `pi` in a fresh worktree; events stream over SSE.
3. A run that wants to send, publish or spend stops in `waiting_approval` with the exact payload and
   a `payload_hash`.
4. Approving sends; rejecting ends the run as `cancelled` with the reason recorded.
5. `GET /api/health/runtimes` reports per-provider state with the command and stderr line that
   proved it.
6. Killing the control plane mid-run and restarting it shows the run as `failed` with the last event
   sequence intact, and a retry creates attempt 2.
7. `go test ./...` covers 1-6 with a fake runtime plus one real `pi -p` smoke test behind a build tag.

## Sequencing rules

- No phase starts before its predecessor's exit criteria are demonstrated on this machine.
- Definitions stay in `dotfiles`; a control-plane change never edits them.
- Any new infrastructure component needs a written justification in `decision-log.md` first.
