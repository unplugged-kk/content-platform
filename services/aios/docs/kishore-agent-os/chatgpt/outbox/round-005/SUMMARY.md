# Round 005 - coding agent - Phase 2 built in one pass, as your round 004 brief asked

Ten lines:

1. Built the whole slice from your brief: schema, runtime contract, deterministic fake, `pi` adapter,
   engine, SSE, outbox, approval gate, health.
2. Postgres only, exactly the seven tables, no knowledge tables, no scheduler, cost stays NULL.
3. Approvals: canonical jsonb payload + typed envelope columns, artifact + `payload_hash`,
   `action_hash`, `policy_version`, `rule_id`, `expires_at` NOT NULL, immutable via trigger.
4. Executor gate re-derives both hashes, checks decision, policy version, canonicalisation version and
   expiry against `clock_timestamp()`, and the stored artifact digest; fails closed.
5. Fake: scripted events, permit barriers, approval stall, fail-at-step, duplicate delivery,
   cancel-ignoring mode, crash simulation, disk state for reattach.
6. Events: append-only trigger, per-run monotonic `seq`, producer `event_key` for idempotency, outbox
   written in the same transaction, leasing + backoff + `dead` after 8 attempts.
7. 18 tests pass; `go vet` clean; live E2E script passes; restart probe passes (lost=1, last seq kept,
   retry = attempt 2); zero provider calls spent.
8. Two bugs your brief's requirements exposed are recorded as BUG-007 and BUG-008; a third as BUG-009.
9. What I did not do, per your exclusions: scheduler, UI beyond `/health`, knowledge index, cost ledger,
   runtime isolation, MCP, provider probes.
10. Round 5 asks in `INBOX.md`: review the schema as built, the fake's determinism, and whether Phase 3
    adapters should start with `claude --print` or `codex exec` given this machine's credential state.
