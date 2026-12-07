# Proposal 001 - T3 approval authority boundary

## Question

Can T3 remain the run engine when its approval table stores a command hash but not the human-visible payload?

## Evidence

- D-005 requires the exact outbound payload or diff plus its hash, verified immediately before execution (../architecture/decision-log.md D-005).
- T3's inspected `layout_command_approvals` columns are `project_id | kind | command_hash | approved_at`, with no payload column and no foreign key (../architecture/t3-spike-evidence.md, Q3).
- The sync decision already says Agent OS retains the payload artefact and its own approval row, cross-checked against T3's `command_hash` (../architecture/decision-log.md, D-009 sync round 001).
- T3's restart, provider, and approval-tamper behavior remain untested (../architecture/t3-spike-evidence.md, Q1-Q3).

## Recommendation

**The split is acceptable, but T3 is not the D-005 source of truth.** Treat T3 as an execution engine with a secondary command-hash check. Kishore Agent OS owns the approval record and immutable payload artefact.

For any irreversible action, require all of the following:

1. Before presenting an approval, Agent OS materialises the exact payload/diff as an immutable artifact and records its SHA-256, artifact identity, run identity, action kind, and canonical action envelope.
2. Agent OS stores a pending approval row that references that artifact and stores both the payload hash and the canonical action-envelope hash, plus policy version and canonicalization version.
3. The T3 approval request is created from that same canonical action. Record the exact T3 project/run/command identifiers needed to correlate it; never correlate by display text alone.
4. On approval, the executor reloads the artifact, recomputes both hashes, checks the policy/canonicalization versions and target scopes, and verifies the T3 command hash matches the expected value.
5. Any mismatch, missing T3 correlation, expired approval, changed payload, changed target, or unavailable integrity check fails closed. A T3 "approved" state alone never authorizes the action.
6. The actual side effect is executed only by the Agent OS executor after these checks. If T3 itself can independently execute an irreversible side effect before the Agent OS gate, that action class must be disabled in T3 or T3 is disqualified for that class.

This is a split authority model: Agent OS owns what was shown and approved; T3 may provide a second integrity signal for the command it is about to execute. It is not acceptable to claim that T3 alone satisfies D-005.

## Evidence that changes the answer

- **Could upgrade T3 to the approval system of record:** a tested, documented mechanism that stores or immutably references the exact human-visible payload, binds it to run/action identity, and enforces the binding immediately before execution.
- **Could disqualify T3 for irreversible actions:** a test showing T3 can execute a changed command after approval, that its hash cannot be reliably correlated to the Agent OS envelope, or that it can bypass the Agent OS executor gate.
- **Could narrow the integration:** evidence that T3's hash covers only a shell string and not the resolved executable, argv, cwd, write/network scope and payload artifact. In that case it is a useful secondary check, not equivalent to the canonical envelope hash.

## Cost and risk

The split introduces a cross-system consistency boundary. Fail-closed correlation and executor ownership are mandatory; otherwise two individually plausible records can disagree while an irreversible action proceeds.

## What would make this wrong

A repeatable isolated-profile test plus a documented T3 contract proving exact payload retention and pre-execution hash enforcement would make the separate Agent OS payload record redundant. Conversely, evidence that T3 can execute side effects outside the Agent OS gate would make T3 unsuitable for those action classes.

## Unknown

- Whether T3's `command_hash` is computed over the same semantic action as the Agent OS canonical envelope.
- Whether T3 exposes stable run/command identifiers and a pre-execution interception point.
- Whether T3 can be configured to prevent autonomous irreversible actions pending the Agent OS gate.
- Whether approval tampering is rejected after restart.
