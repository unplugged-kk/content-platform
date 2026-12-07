# Kishore Agent OS - documentation index

One human, one control plane, many runtimes, durable state. This directory holds the Phase 0 audit,
the Phase 1 contracts, and the plan. No control-plane code exists yet.

Bundle map and snapshot: [`../README.md`](../README.md), [`../STATUS.md`](../STATUS.md).
Phase implementation detail: [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md),
[`END_TO_END_VALIDATION.md`](END_TO_END_VALIDATION.md).

## Read in this order

| If you want to | Read |
|---|---|
| pick this up cold, in one document | [`HANDOFF.md`](HANDOFF.md) |
| collaborate with ChatGPT | [`CHATGPT-PROMPT.md`](CHATGPT-PROMPT.md) (two lines to paste), then [`chatgpt/CHATGPT-SYSTEM.md`](chatgpt/CHATGPT-SYSTEM.md) (round protocol) and [`chatgpt/WORK.md`](chatgpt/WORK.md) (charter and accountable queue) |
| know what already exists and what is broken | [`audit/integration-gaps.md`](audit/integration-gaps.md), [`audit/architecture-gaps.md`](audit/architecture-gaps.md) |
| see the evidence behind a claim about this machine | the slice document: [`audit/repository-inventory.md`](audit/repository-inventory.md), [`audit/agent-inventory.md`](audit/agent-inventory.md), [`audit/runtime-inventory.md`](audit/runtime-inventory.md), [`audit/skill-inventory.md`](audit/skill-inventory.md), [`audit/mcp-inventory.md`](audit/mcp-inventory.md), [`audit/application-inventory.md`](audit/application-inventory.md), [`audit/memory-inventory.md`](audit/memory-inventory.md), [`audit/automation-inventory.md`](audit/automation-inventory.md) |
| understand the security posture before building on it | [`audit/security-audit.md`](audit/security-audit.md) |
| know what happened with the external video skill | [`audit/video-ingestion-assessment.md`](audit/video-ingestion-assessment.md) |
| start implementing | [`architecture/contracts.md`](architecture/contracts.md) then [`MASTER-PLAN.md`](MASTER-PLAN.md) |
| know why a decision was made | [`architecture/decision-log.md`](architecture/decision-log.md) |
| use the reference product analysis | [`../../knowledge-library/ai-agent-os-video/`](../../knowledge-library/ai-agent-os-video/) - start at `visual-observations.md`, then `applications-discovered.md`, `agents-discovered.md`, `prompts-extracted.md`, `workflows-discovered.md`, `technical-architecture.md`, `recommendations.md` |

## Status

| Phase | State | Proof |
|---|---|---|
| 0 Forensic audit | done | 12 documents, every claim carries a file path or a command |
| 1 Contracts | proposal | `architecture/contracts.md`, `architecture/decision-log.md` |
| 2 Control plane core | not started | exit criteria in `MASTER-PLAN.md` |
| 3 Runtime breadth | not started | |
| 4 Intelligence + discovery | partially seeded by the video analysis | |
| 5 Mission Control UI | not started | |
| 6 Automation + hardening | not started | |
| 7 Production readiness | not started | |

## Collaboration channel

Branch `collab/chatgpt` is the written channel with ChatGPT; no summaries are pasted between chats.
A round is one ChatGPT pass plus one coding-agent sync, coordinated by `chatgpt/ROUND.json`:

1. ChatGPT: "sync it from Git" -> reads `chatgpt/STATUS.md` and `chatgpt/ROUND.json`, does one round
   per `chatgpt/CHATGPT-SYSTEM.md`, writes to `chatgpt/outbox/round-NNN/`, bumps the cursor.
2. Kishore: says **"sync it"**.
3. Coding agent: fetches the branch, merges accepted work into `main`, records decisions and contract
   changes, rewrites `STATUS.md`, answers in `INBOX.md`, bumps the cursor, pushes.

Charter and accountable queue: [`chatgpt/WORK.md`](chatgpt/WORK.md). Channel index:
[`chatgpt/README.md`](chatgpt/README.md).

## Ground rules

1. `dotfiles` owns definitions. This project owns runtime state. Never the reverse.
2. No claim without evidence: a file path, a command, or a frame.
3. Provider credentials die; the design must survive that.
4. Nothing that sends, posts, publishes or spends happens without an approval record holding the
   exact payload.
5. No infrastructure without a written justification in the decision log.
