# Proposal 003 - Deny-first approval policy

## Question

What policy language and evaluation order can enforce the approval contract when agent runtimes have broad shell authority and current prefix-based command denies are bypassable?

## Evidence

- The security audit reports repo-wide trust, unattended shell defaults and prefix-only deny rules that can be bypassed by command spelling (audit/security-audit.md S-01 and S-02).
- The audit's requirements call for parsed-argv policy, explicit worktree scope, network egress controls, publishing/infra approval and per-run trust (audit/security-audit.md, "Requirements the control plane must satisfy").
- D-005 requires the exact outbound payload or diff plus a hash, verified by the executor before acting (architecture/decision-log.md D-005; architecture/contracts.md section 5).
- The current contract defines broad action classes but does not specify rule syntax, precedence, canonicalization or what happens when classification is uncertain (architecture/contracts.md section 5).

## Recommendation

Use a small declarative policy document, versioned with the run, and evaluate it in this order:

1. **Hard deny**: credential reads, privilege escalation, destructive operations outside the run worktree, policy/config tampering, unknown executable or unclassifiable command.
2. **Approval required**: shell interpreter execution, writes outside the run worktree, network egress to an unlisted host, git push/PR creation, send/post/publish, spend above the run ceiling, infrastructure apply, database migration against a non-disposable target.
3. **Allow**: read-only operations and explicitly approved executables/argument patterns within the worktree and resource limits.
4. **Default**: deny. No matching allow rule means no execution.

A policy rule should carry:
- `id`, `version`, `action_class`, `effect` (deny | require_approval | allow).
- Executable identity resolved to a canonical path and, where feasible, content hash.
- Structured argument constraints, not a raw string prefix.
- Working-directory scope and filesystem write scope.
- Network destination constraints.
- Resource ceilings and timeout.
- Required approval kind and payload schema.
- Rationale and owner.

Do not treat arbitrary shell text as safely parsed argv. For the first slice, deny shell interpreters (`sh -c`, `bash -c`, `zsh -c`, scripting runtimes with inline code) unless a specific command is converted into a structured action or an exact command payload is approved. Do not attempt to make a general-purpose shell parser the security boundary.

Approval binds a canonical action envelope, not just a human description:
`{policy_version, executable_identity, argv, cwd, write_scope, network_scope, env_key_names, payload_artifact_sha256, resource_limits}`.
Never include secret values in this envelope. Hash canonical JSON using a pinned canonicalization version. Immediately before execution, recompute and compare the hash; any changed argument, target, payload, scope or policy version invalidates approval.

The policy decision and approval record must be appended to the audit log with run ID, rule ID, policy version, decision reason and artifact hash.

## Cost and risk

This policy is intentionally restrictive and will reduce the number of commands agents can run unattended. That is preferable to a false sense of safety from string-prefix checks. It also does not sandbox a compromised executable by itself; OS-level filesystem and network restrictions remain necessary.

## What would make this wrong

A tested command-policy engine already installed on the machine that evaluates structured argv, canonical executable identity, worktree boundaries and fail-closed unknowns could replace a custom evaluator. A documented sandbox that enforces equivalent restrictions at the OS boundary could reduce the application-level deny list.

## Unknown

- Which installed runtimes expose tool calls before execution and can pause on an approval request. The audit establishes headless entry points, not consistent pre-tool interception.
- Whether the host OS sandbox can enforce per-run filesystem and network scope without breaking existing CLI runtimes. This requires a disposable-worktree experiment.
- Exact canonical JSON library and version should be selected with the implementation, not guessed in the architecture proposal.
