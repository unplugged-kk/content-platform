# aios - Kishore Agent OS

Personal AI agent operating system: one control plane over the agent runtimes, skills, MCP servers,
memory stores and applications already installed on this machine.

Status: **Phase 0 (audit), Phase 1 (contracts) and Phase 2 (control plane slice) done.** The slice is
a working Go service with Postgres, a runtime contract, a deterministic fake runtime, a `pi` adapter,
approvals with dual hashes and a fail-closed executor gate, SSE replay and startup reconciliation.
There is no UI beyond a health page, no scheduler and no knowledge index yet - by decision (D-010).

Start here: [`docs/README.md`](docs/README.md) is the map, [`docs/STATUS.md`](docs/STATUS.md) is the
verified snapshot, [`AGENTS.md`](AGENTS.md) is the read order. Plan and decisions:
[`docs/kishore-agent-os/`](docs/kishore-agent-os/README.md).

## Run it

```bash
make dev-db        # throwaway Postgres 17 in docker on 127.0.0.1:55433 (aios/aios)
make test          # 18 tests against that database (AIOS_TEST_DSN)
make build         # bin/aiosd
make run           # control plane on 127.0.0.1:8080 with the fake runtime in approval mode
./scripts/e2e.sh http://127.0.0.1:8080   # task -> plan -> run -> approval -> authorize
```

The service starts with **no provider credentials**: runtime health is reported, never required
(D-004, D-010). `pi` health is read from `~/.pi/agent/auth.json` without spending a provider call.

## What is in this repo

| Path | Holds |
|---|---|
| `cmd/aiosd` | the control plane binary |
| `internal/store` | Postgres schema (migration 0001), tasks, runs, events, approvals, artifacts, outbox |
| `internal/runtime` | the runtime contract; `fake` (deterministic, scripted) and `piadapter` (headless `pi -p`) |
| `internal/engine` | state machine, event+outbox writes, cancellation, reconcile, approval gate, hashing |
| `internal/api` | REST + SSE + health page |
| `scripts/e2e.sh` | end-to-end proof script |
| `docs/` | the bundle: PROJECT, FLOW, STATUS, ACTIVE_WORK, HANDOVER, CONSTRAINTS, ENVIRONMENT, CHECKLIST, CHANGELOG, BUGS |
| `docs/kishore-agent-os/` | audit (12 evidence-cited docs), contracts, decision log D-001..D-015, master plan, chat channel |
| `knowledge-library/ai-agent-os-video/` | the analysed reference product: frames, OCR, slide and prompt extraction, inventories |

## Guarantees the code enforces today

- Every state transition writes its event and outbox row in one transaction; events are append-only.
- Duplicate runtime deliveries are idempotent on a producer event key and never consume a sequence.
- An approval stores the exact payload bytes (artifact + hash) and the canonical action envelope
  (+ hash); the executor re-derives both and fails closed on any change, policy-version drift or
  expiry measured against database time.
- Cancellation is cooperative then hard-killed after a grace period; both outcomes are recorded.
- A restart reconciles: live runs are reattached, lost runtimes are marked failed with their last
  committed sequence intact, and a retry is a new run with `attempt = 2`.
