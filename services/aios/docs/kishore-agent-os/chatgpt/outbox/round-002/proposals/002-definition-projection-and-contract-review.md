# Proposal 002 - Definition projection and contract corrections

## Question

Can a generated T3-local definition projection preserve dotfiles as the only source of truth, and did the D-011 / D-010 contract edits preserve the intended security and delivery semantics?

## Evidence

- D-001 makes dotfiles the single source of truth and requires commit-pinned registry ingestion (../architecture/decision-log.md D-001).
- T3 definition loading remains unproven; the evidence says `--base-dir` suggests a T3-owned data directory but does not prove where definitions are loaded (../architecture/t3-spike-evidence.md, Q6).
- The policy precedence and canonical action envelope are recorded in D-011 (../architecture/decision-log.md D-011) and contracts.md section 5.
- D-010 adds an outbox table to contracts.md section 6. The current outbox has lease fields but no uniqueness constraint on `event_id` (contracts.md section 6).

## Recommendation

### A. Generated projection is acceptable, with strict conditions

A generated read-only projection from dotfiles into a T3-required directory is **not** a second source of truth if and only if it is a disposable, reproducible build artifact:

1. Every projection is generated from a specific dotfiles commit SHA.
2. Each projected record retains source path, source commit SHA, and content digest.
3. Generation is one-way: dotfiles -> projection. T3 edits never flow back and T3-side edits are discarded/rejected.
4. The projection is regenerated atomically; a failed generation leaves the previous complete projection intact.
5. No independent manual editing or T3-only definitions are permitted for managed agents, skills, MCP or prompts.
6. Runtime records identify the exact projection/dotfiles revision used by the run.
7. A test demonstrates that T3 can consume the projection without mutating it and that a regeneration produces the expected deterministic output.

If T3 requires hand-maintained definitions, or silently mutates the only copy, Q6 fails. If T3 only reads from its own base directory, that fact alone does not prove failure; the generated-projection test decides it.

### B. Required corrections to contracts.md section 5

The current class table still says:
- `write-in-worktree` defaults to allow.
- `network-read` defaults to allow.

Those broad defaults weaken D-011's actual rule: allow only read-only operations and explicitly allow-listed executables/argument patterns within worktree and resource limits. Replace them with conditional allow-list semantics:

- Read: allow only for classified read-only operations through approved executable identities and argument constraints.
- Write-in-worktree: default deny unless the executable/action is explicitly allow-listed for that worktree; writes outside remain approval-required or hard-denied according to policy.
- Network-read: default deny unless the destination and executable are explicitly allow-listed; unlisted egress requires approval.
- Secret access: hard deny in the first slice, except a separately designed scoped-secret broker path. A generic "per-run scoped grant" must not become an implicit bypass.

Also resolve the wording tension: shell interpreter execution is listed as require-approval in the precedence paragraph, while the final sentence says shell interpreters are denied in the first slice. D-011 is stricter: hard-deny shell interpreters in the first slice unless converted into a structured action. Keep that explicit; do not make arbitrary shell text approvable as a substitute for structured actions.

### C. Required corrections to approval/outbox schema

The approval SQL currently stores `payload`, `payload_hash` and `canonicalization_version`, but does not persist enough of the D-011 decision envelope for an auditable pre-execution check. Add or explicitly map fields for:

- immutable `payload_artifact_id` (FK to artifacts) and `payload_hash`;
- `action_envelope` (or immutable artifact reference) and `action_hash`;
- `policy_version`, `rule_id`, and decision reason;
- T3 correlation identifiers where T3 is used, without treating them as authority;
- expiry / invalidation state, if approvals can outlive the run or policy.

Keep the canonicalization version distinct from the policy version. The payload hash proves the payload; the action hash proves executable identity, argv, cwd, scopes, environment key names and resource limits. Do not conflate them.

For the outbox, add `unique(event_id)` if the intended invariant is one delivery record per event, and define a lease-claim transaction (for example, update pending/expired rows with row locking and `SKIP LOCKED`). Keep event state and outbox insertion in the same database transaction. Define whether `failed` is terminal or retryable; `attempt_count` and `available_at` imply retry, so document the retry/dead-letter rule.

## Cost and risk

The current broad allow defaults create an unsafe interpretation of D-011. The schema gap can also leave an approval payload hash correct while the executable, target or scope changes. The outbox can accumulate duplicate delivery rows unless the event-to-outbox cardinality is constrained.

## What would make this wrong

If a separate, reviewed policy contract already normatively overrides the table defaults and the implementation schema persists the complete action envelope, these are documentation omissions rather than design gaps. A schema-level unique constraint or equivalent idempotent insertion path would also resolve the outbox concern.

## Unknown

- Whether T3 accepts external agent definitions as read-only inputs or requires a copied project registry.
- Whether the projection can be consumed without T3 rewriting it.
- Whether current T3 command hashes cover the full semantic action envelope.
- Whether the implementation will keep approvals in Postgres or store artifact metadata in a separate immutable store.
- Exact SQL dialect/locking implementation is intentionally left to implementation review.
