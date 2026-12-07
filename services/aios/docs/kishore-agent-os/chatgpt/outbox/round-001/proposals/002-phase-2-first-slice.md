# Proposal 002 - Phase 2 first slice if D-009 fails

## Question

What is the smallest control-plane slice that proves durable task execution without making service availability depend on any provider credential?

## Evidence

- Phase 2 is gated on D-009; if T3 fails, the master plan specifies a Go service, Postgres, one Pi adapter, SSE and restart recovery (MASTER-PLAN.md, Phase 2).
- Pi 1.7.0 has a verified non-interactive `pi -p` interface and structured `--mode json|rpc` output (audit/runtime-inventory.md section 1).
- Provider credentials failed or were rejected during the audit, including Anthropic OAuth and Command Code model entitlement (audit/integration-gaps.md section 2; decision-log.md D-004).
- The contract assigns task state to the control plane and requires adapters to fail fast when provider health is not ready (architecture/contracts.md sections 1 and 3).

## Recommendation

If and only if D-009 fails, implement one vertical slice using the existing Go + Postgres decision. Use Pi as the sole production adapter for the first slice, but make the runtime interface testable with a deterministic fake. A dead provider must block a run launch, not block the API, database, task creation, event replay or recovery.

Minimum tables:
- `tasks`: objective, state, plan, parent and timestamps.
- `runs`: task, agent, runtime, model, attempt, worktree, state, timestamps and typed failure.
- `run_steps`: ordered, durable step state.
- `events`: per-run monotonic sequence and JSON payload.
- `approvals`: exact payload, canonicalization version, SHA-256, decision and expiry.
- `artifacts`: path, kind, size and content hash.
- `outbox`: event delivery state and retry metadata, in the same transaction as event creation.

Do not create provider-specific credential tables or copy secrets into Postgres. Do not create a registry database in this slice; read the existing dotfiles definitions later through a commit-pinned read-only importer.

## Execution boundary

1. Task creation and plan persistence require no provider call.
2. Planning may be a separate run. If the selected provider is unavailable, the task remains planned/blocked with a typed `provider_unavailable` result and a recorded health probe.
3. Launch checks runtime binary, configuration readability and a real low-cost provider probe with a short TTL. A failed probe prevents launch and records the provider/model/error category without secret values.
4. The Pi adapter receives a scoped environment and an isolated treehouse worktree. It must never inherit unrelated credentials or run from the user's primary checkout.
5. Tests use a fake runtime for every lifecycle path. A real `pi -p` smoke test is opt-in and runs only when the chosen provider reports ready. No Anthropic dependency.
6. Restart recovery marks an interrupted process as failed/needs-retry using the last committed event sequence. Retry creates attempt N+1 and a new run ID; it never rewrites the previous run.

## Exit criteria

- API and migrations start with all model/provider credentials absent.
- Create, read and plan a task with no provider call.
- Fake runtime proves queued -> starting -> running -> approval-wait -> resumed/rejected -> terminal transitions.
- Each transition and its event commit atomically.
- SSE reconnect with `after=seq` replays without gaps; duplicate delivery is idempotent.
- Kill the service during a fake run, restart it, and recover the last durable event sequence.
- A failed provider probe creates no child process and leaks no credential into rows, logs or events.
- Retry creates a new run attempt.
- Real Pi smoke test is separately labelled and is not required for the deterministic suite.

## Cut list

Cut multi-runtime support, model routing across providers, scheduler, UI beyond a health/read-only status page, memory indexing, vector search, application discovery, prompt registry, workflow DSL, cost estimation, Redis, Kafka, Temporal and any copied agent definitions. Keep the event and approval contracts compatible with later phases.

## Cost and risk

This is the smallest useful implementation if T3 fails, but it still creates a second execution engine that must be maintained. The fake runtime prevents flaky credential availability from making CI non-deterministic. Pi's own provider can still fail at runtime; that is an explicit blocked run, not a service outage.

## What would make this wrong

A T3 spike that passes all six D-009 criteria makes this build unnecessary. A verified runtime that is more stable and structurally easier to drive than Pi could change the first adapter, but only with a measured comparison and no change to the credential-independent test design.

## Unknown

- Whether treehouse exposes a stable machine-readable worktree allocation interface suitable for a control-plane adapter. Verify its installed CLI help before wiring it; do not fall back to using the user's primary checkout.
- Whether Pi's JSON/RPC output has a stable event mapping for tool calls and approvals. Verify with a controlled smoke test before freezing the adapter mapping.
