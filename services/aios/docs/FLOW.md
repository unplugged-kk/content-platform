# FLOW - the lifecycle as records

Records, not new services. Each box is a table from `kishore-agent-os/architecture/contracts.md`
section 6. This is the design; no table exists yet.

```
objective ──► tasks ──► runs ──► run_steps
                 │        │           │
                 │        ├──► events (append-only, outbox-published, SSE-replayed)
                 │        ├──► artifacts (path + sha256 + bytes)
                 │        ├──► usage   (credits, cost_usd or null)
                 │        └──► approvals (payload + payload_hash + decision)
                 │
                 └──► knowledge_sources ──► conversation_index (pointers, not copies)
```

## State, as records

| Record | States | Who may move it |
|---|---|---|
| task | draft -> planned -> running -> (waiting_approval \| waiting_input) -> running -> done \| failed \| cancelled | control plane only |
| run | queued -> starting -> running -> (paused_for_approval) -> running -> succeeded \| failed \| cancelled | control plane; adapters report, never decide |
| approval | requested -> approved \| rejected \| expired | the human; the control plane records |

Rules: a retry is a new run with `attempt = n`, never a mutated run. Cancellation is a signal then a
hard kill after a grace period, both recorded. Every state change writes its event in the same
transaction (outbox).

## Sign-in path (this product)

There is no member gate. Single user, device token, local trust boundary. Nothing to sign in to until
the API exists.

## Approval path (the one that matters)

```
agent wants to send / post / publish / deploy / spend / touch infra
        │
        ▼
control plane renders the exact payload (email body, post text, diff, plan, amount)
        │  stores approval{payload, payload_hash, kind}
        ▼
run state = paused_for_approval  ──►  UI shows the payload, Approve / Reject
        │
        ├── rejected  -> run cancelled, reason recorded in events
        └── approved  -> executor verifies payload_hash, acts once, records the result event
```

An approval that does not match the payload hash is not executed. That is the whole control.

## Not implemented

Everything above is contract text. No service, no schema, no UI. Evidence: `STATUS.md`.
