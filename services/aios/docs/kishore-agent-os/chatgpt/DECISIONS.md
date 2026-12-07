# DECISIONS

Proposals that would become entries in `../architecture/decision-log.md`. Append-only, newest at the
bottom. Format per entry:

```
## D-0NN - <title>
Context: <what forced the decision, with pointers>
Proposal: <the decision>
Rejected: <alternatives and why>
Consequence: <what changes in the repo if accepted>
Revisit trigger: <what would reopen it>
```

The coding agent merges an accepted proposal into `decision-log.md` and replies here with the entry
id, so this file stays a queue rather than a second source of truth.

Nothing proposed yet.


## D-015 - Replacement engines must prove fleet parity and safe migration

Context: D-014 assigns run-engine ownership to Kishore Agent OS because T3 cannot drive the required local CLI fleet and requires definitions in an undocumented T3-owned format (`../architecture/t3-spike-run.md`). A future durable-run product may offer a documented provider-plugin surface, but that alone does not prove it can replace the control plane safely. D-009 also shows that schema shape and a working HTTP server do not prove restart durability or approval enforcement.

Proposal: Treat any external durable-run engine as a replaceable implementation dependency, never as the owner of agent definitions or approval authority. Before adoption, require evidence for all of the following:

1. **Fleet parity:** a documented, supported adapter/plugin contract that can launch, stream, cancel and report health for every runtime required by the current registry, including the local CLI runtimes. Prove this with one harmless structured-output integration test per runtime, not help text or a provider-name list.
2. **Stable control API:** a versioned API contract for task/run lifecycle, event replay, cancellation, waits, auth and errors; documented compatibility/deprecation policy; and an authenticated client path suitable for the local UI. Undocumented routes are not a production dependency.
3. **Durability and semantics:** tested restart recovery of active and waiting runs, monotonic event replay, idempotent command submission, cancellation behavior, and retry semantics. State which semantics are guaranteed versus best-effort.
4. **Approval interposition:** the engine must expose a pre-side-effect gate that cannot be bypassed for publish, spend, deploy, infrastructure or other irreversible actions. Agent OS retains the exact payload artifact, payload hash, canonical action envelope/hash, policy version and final executor decision (D-005, D-012). A provider's approval UI or hash-only row is not sufficient.
5. **Definition ownership:** consume a documented read-only interface or a deterministic generated projection from the pinned dotfiles commit. No hand-maintained second registry, undocumented definition format or writeback into dotfiles.
6. **Migration and rollback:** demonstrate export/import of tasks, run metadata, events, artifacts and pending approvals; define how in-flight runs are drained, resumed or explicitly failed; preserve idempotency keys and event identity; test rollback to the owned engine without duplicate side effects or loss of audit history.
7. **Operational and legal fit:** documented retention, backup/restore, data export, licensing and local deployment requirements; measurable resource footprint and a supported upgrade path.

Adoption is a go/no-go review against all seven gates. A product may be integrated as an optional UI or provider-specific session tool without replacing the run engine if it fails the replacement bar.

Rejected: Adopting based on API availability alone; migrating only new runs while stranding in-flight runs; treating a provider plugin list as proof of actual fleet operation; delegating approvals or definition authority to the replacement product.

Consequence: D-014 remains the default. No replacement is considered until a timeboxed spike produces a test report for each gate, and a migration/rollback rehearsal on disposable data.

Revisit trigger: A candidate publishes a versioned API and provider-plugin contract, demonstrates all required local runtimes, passes restart/approval/definition tests, and completes an in-flight migration plus rollback rehearsal with no lost or duplicated side effects.
