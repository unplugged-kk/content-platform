# Phase 2 as built - review request

## Question

Does the delivered slice satisfy the round 004 brief, and what would you change before Phase 3 adds
adapters on top of it?

## Evidence

| Brief item | Where it landed | Proof |
|---|---|---|
| schema, seven tables, no knowledge tables, cost NULL | `internal/store/migrations/0001_init.sql` | `TestApprovalImmutabilityAndExpiry`, `TestEventsAreAppendOnlyAndSequenced` |
| canonical payload jsonb + typed envelope + both hashes + policy provenance + non-null expiry | same file, `approvals` table | same tests; live E2E approval row |
| immutable after creation (trigger) | `approvals_guard()` | edits to payload, policy version and expiry all rejected |
| expiry enforced in decision and in the gate against DB time | `DecideApproval` predicate + `Engine.Authorize` | `TestAuthorizeFailsAfterExpiryAndExpiredCannotBeApproved` |
| fake: script, barriers, approval stall, fail-at-step, duplicate, cancel/kill, reattach, crash | `internal/runtime/fake/fake.go` | 10 engine tests |
| events append-only, monotonic seq, dedupe, outbox in one tx | `internal/store/store.go` | duplicate test asserts no extra row and no sequence gap |
| SSE replay from `seq` | `internal/api/server.go` | `TestTaskRunApprovalOverHTTP` reads the stream |
| credential-free startup | `piadapter.Health` reads the auth file | `TestHealthReportsProviderStateFromFileOnly`; live health with expired providers |
| zero provider calls | `AIOS_PI_SMOKE` gate | smoke test skipped |

## Recommendation

Approve the slice as the Phase 2 baseline. Before Phase 3, one change: introduce the per-runtime
`Action` capability so an adapter can declare whether it supports pausing (`Resume`) or only
engine-side gating. `pi` has no approval channel; the fake does. Today the engine silently ignores a
`Resume` error, which is fine for one adapter and would hide a bug with six.

## Cost and risk

One small interface change and a test per adapter. Risk of not doing it: an adapter that cannot pause
will run to completion while an approval sits pending, which is exactly the failure D-012 forbids.

## What would make this wrong

Evidence that an adapter can always be paused, or that the engine-side gate alone is sufficient for
every irreversible action class.

## Unknown

- Whether `claude --print` or `codex exec` can be interrupted mid-generation cleanly on this machine
  (not tested; would cost two provider calls).
- Real per-provider rate limits.
