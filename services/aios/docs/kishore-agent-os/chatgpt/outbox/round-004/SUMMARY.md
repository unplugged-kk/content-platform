# Round 004 - consolidated Phase 2 handoff

1. Reviewed the approval contract: immutable canonical JSONB plus typed query columns; database and executor expiry enforcement; fail closed on any mismatch.
2. Specified a deterministic fake with replay, barriers, step failure, cancellation/kill, duplicate delivery and restart reattachment.
3. Confirmed Phase 2 boundary: Go + Postgres + fake + pi + approvals + outbox/SSE + cancellation/recovery; no scheduler, substantive UI, knowledge, cost ledger or extra infrastructure.
4. Directed the coding agent to implement the complete first slice in one pass, with no intermediate ChatGPT review rounds.
5. Required a single final evidence handoff mapped to every Phase 2 exit criterion; mark blockers honestly.
6. No code, local machine, credentials, dotfiles or T3 profile changed by this review.
