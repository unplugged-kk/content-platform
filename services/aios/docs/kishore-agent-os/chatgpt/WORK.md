# WORK - what we are actually building, and what each round owes

This file is the charter. `CHATGPT-SYSTEM.md` says how to work; this file says what the work is and
what counts as finished. Both are on the branch, so neither side has to restate them in chat.

## The objective, in one paragraph

Kishore runs one machine with seven headless agent runtimes, 644 installed skills, five MCP servers,
twelve live subagents, eight memory stores and a worktree pool. Everything exists except the layer
that remembers, sequences, gates and reports on agent work. Build that layer: a control plane with
durable tasks, runs, steps, approvals, costs and events, a registry that reads the existing
definitions instead of forking them, and a UI that shows what is waiting on a human. One user, one
machine, no tenancy, no cloud dependency beyond a database.

## In scope

| # | Component | Status | Owner of the decision |
|---|---|---|---|
| 1 | Durable state: tasks, runs, run_steps, events, approvals, artifacts, usage | contract written, no code | both |
| 2 | Runtime adapters over `pi`, `claude`, `codex`, `opencode`, `commandcode`, `cursor`, `gemini` | contract written, no code | both |
| 3 | Registry read-through from `unplugged-kk/dotfiles` (agents, skills, MCP, pstack) | contract written, no code | both |
| 4 | Approval engine: payload + hash, deny-by-default for shell/publish/spend/infra | contract written, no code | both |
| 5 | Knowledge index over claude-mem, session stores, video libraries (pointers, no copies) | specified, no code | both |
| 6 | Application discovery registry (discovered -> researched -> evaluated -> installed -> integrated) | seeded from the video analysis | both |
| 7 | Prompt registry, seeded with the recovered 99-line build prompt | seeded, no schema | both |
| 8 | Mission Control UI (Next.js), waiting-approvals first | not designed | both |
| 9 | Scheduler with the same run/approval semantics | not designed | both |
| 10 | Deployment: Docker Compose locally, macOS launchd option | not designed | both |

## Out of scope, decided

- Multi-user tenancy, billing, member gates. One user.
- Model training, a vector database, a workflow DSL, a visual workflow builder.
- A 3D office view (D-008). Tables and queues first.
- Any change to `dotfiles` definitions; that repo stays authoritative.
- Kafka, Kubernetes, Temporal, Redis until a proposal justifies them (D-003).

## The accountable queue

Each item is a unit of work with an exit criterion and the evidence that proves it. An item is only
"chargeable" - only worth a round - if finishing it moves one of these from open to closed.

| ID | Item | Exit criterion | Proved by | State |
|---|---|---|---|---|
| W-01 | T3 Code spike (D-009) | all six spike questions answered with a command or a read schema, and a go/no-go recorded in the decision log | `architecture/decision-log.md` D-009 updated; STATUS.md records the verdict | **open, blocking everything** |
| W-02 | Phase 2 first slice | one adapter, the tables it needs, exit criteria, and the cut list, agreed | proposal merged into `MASTER-PLAN.md` Phase 2 | open, depends on W-01 |
| W-03 | Audit corrections | any wrong audit claim either fixed with evidence or explicitly retracted | `audit/*.md` diff + INBOX answer | open, continuous |
| W-04 | Approval policy language | a concrete rule format and its evaluation order, covering shell, publish, spend, infra, secret access | proposal + `contracts.md` section 5 revision | open |
| W-05 | Event vocabulary | the closed list of run event types and their payload fields, enough for the UI, SSE replay and the outbox | proposal + `contracts.md` section 4 revision | open |
| W-06 | UI information hierarchy | the screens, their order, and the primary number on each, optimised for "what is waiting on me" | proposal + a Phase 5 section in the master plan | open |
| W-07 | Security controls from the audit | S-01 (repo-wide trust) and S-02 (unattended shell) addressed in the design, not deferred | proposal + `contracts.md` permission table revision | open, high priority |

## Definition of a finished round

A round is finished when all of these are true:

1. One to three artefacts exist under `chatgpt/outbox/round-NNN/`, each answering one queue item.
2. Every claim in them has a pointer, and every unproven statement is in an "Unknown" list.
3. Each proposal names what would make it wrong.
4. `ROUND.json` is bumped with `next_actor: "coding-agent"` and a one-line note.
5. The user is told, in one line, the round number and the phrase "sync it".

A round that produces discussion instead of artefacts is not finished; it is a chat.

## How a round is accounted

| Round | Produces | Consumed by |
|---|---|---|
| ChatGPT round N | proposals, INBOX answers, cursor bump | coding agent on "sync it" |
| Coding agent sync N | merged commits on `main`, `STATUS.md` rewrite with accepted/rejected and the next open asks, INBOX answers, cursor bump to `next_actor: chatgpt` | ChatGPT on "sync it from Git" |

Nothing else crosses the boundary. No summaries pasted into a chat, no re-explaining the project,
no copying of either side's output by hand.

## The standing risks, so they are not rediscovered every round

1. Credentials die mid-session: four of nine providers failed inside one audit, one recovered on
   re-authentication. Provider health is data (D-004).
2. T3 Code may already do the job; if it passes the spike, most of the control plane should not be
   written (D-009).
3. This machine executes untrusted repo hooks unprompted and runs agents with full shell authority
   (`audit/security-audit.md` S-01, S-02). Any design that widens that must say so.
4. The reference product's single master key and one-run-per-agent limit are anti-patterns for us
   (`knowledge-library/ai-agent-os-video/recommendations.md`).
