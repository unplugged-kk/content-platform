# HANDOFF - current state of Kishore Agent OS

Written 2026-11-29 for a collaborator (human or model) picking this up cold. Everything here is
either a decision, a verified fact with a pointer, or an open question. If a claim has no pointer,
treat it as unverified.

Repo: https://github.com/unplugged-kk/aios (public). Branch for collaboration:
`collab/chatgpt`. Channel protocol: [`chatgpt/README.md`](chatgpt/README.md).

**Snapshot authority:** [`../STATUS.md`](../STATUS.md) wins for where we are (branch, HEAD, test counts).
This file is the narrative brief for collaborators; it is not the snapshot. The documentation map is
[`../README.md`](../README.md).

## 1. What this project is

A personal AI agent operating system: one control plane over the agent runtimes, skills, MCP servers,
memory stores and applications already installed on Kishore's machine. Not a chatbot, not a new agent
framework.

Two hard boundaries, both from evidence:

1. `unplugged-kk/dotfiles` is the **single source of truth** for agent, skill, MCP and pstack
   definitions. It declares itself "not a scheduler, a task store, or a worker supervisor"
   (`dotfiles/docs/agent-os/README.md:40-42`). This project stores **runtime state only**.
2. Nothing that sends, posts, publishes, deploys or spends happens without an approval record holding
   the exact payload and a hash of it.

## 2. State by phase

| Phase | State | Where the proof lives |
|---|---|---|
| 0 Forensic audit | done | `audit/` - 12 documents, every claim has a path or a command |
| 1 Contracts | proposal, reviewed once | `architecture/contracts.md`, `architecture/decision-log.md` |
| 2 Control plane core | **not started, gated** | `MASTER-PLAN.md`; gate is D-009 (T3 spike) |
| 3 Runtime breadth | not started | |
| 4 Intelligence + discovery | seeded by the video analysis | `../../knowledge-library/ai-agent-os-video/` |
| 5 Mission Control UI | not started | |
| 6 Automation + hardening | not started | |
| 7 Production readiness | not started | |

Nothing is deployed. No control-plane code exists. There is no database yet.

## 3. The five findings that shape every decision

1. **The only missing layer is durable state.** Definitions, installation, worktrees, isolation,
   memory stores, skills and 7 headless runtimes all already exist on the machine. Tasks, runs,
   approvals, cost records, event stream and schedules do not exist anywhere
   (`audit/integration-gaps.md` section 1).
2. **Credentials are volatile.** During one session anthropic OAuth expired and later recovered,
   google/opencode/xai returned 401/expired, commandcode refused `gpt-6.1-terra` with
   `403 MODEL_NOT_IN_PLAN` while serving deepseek, and openai-codex refuses some model ids on a
   ChatGPT account. Provider health must be data with a recorded probe, not an assumption
   (`audit/integration-gaps.md` section 2).
3. **T3 Code v0.1.13 is already installed and running** on `127.0.0.1:3773` with durable workflows
   (Labs flag), questions, cancel/resume, webhooks and a schema of events + outbox + receipts +
   approvals. That is the same shape proposed in `architecture/contracts.md` sections 4-5. A
   build-vs-integrate spike gates Phase 2 (decision D-009).
4. **Security posture on this machine is weaker than the design assumes.** Repo-wide trust over
   `~/git`, unattended shell by default, prefix-only deny rules that `rm -fr` walks past, and a
   runtime that writes back into version control (`audit/security-audit.md` S-01, S-02).
5. **The reference product is real and analysable.** A 25:50 video was extracted at 2 FPS (3,100
   frames), OCR'd, inspected by a vision model and cross-checked by a second one. Its data model -
   run + steps + credits + approval + repo-backed Brain + skills registry - is worth adopting; its
   single master key and one-run-per-agent limit are not
   (`knowledge-library/ai-agent-os-video/recommendations.md`).

## 4. Decisions already taken (and the alternatives rejected)

Full text in `architecture/decision-log.md`. Summary:

| ID | Decision |
|---|---|
| D-001 | New project here; `dotfiles` stays authoritative for definitions |
| D-002 | Go control plane + Next.js UI, REST + SSE between them |
| D-003 | Postgres + transactional outbox; no Kafka, Temporal or Redis for the MVP |
| D-004 | Provider health and model fallbacks are modelled, not assumed |
| D-005 | Approvals carry payload + hash; the executor verifies the hash |
| D-006 | Reuse the installed `treehouse` worktree pool for isolation |
| D-007 | Extend `dotfiles/skills/video-knowledge`; do not install the upstream video skill |
| D-008 | Tables and queues before any 3D office view |
| D-009 | **Open**: spike T3 Code before writing the Go service |

## 5. The next step, precisely

**Run the T3 spike (D-009).** Six questions, each answerable without mutating user data, all listed
in `architecture/decision-log.md` under D-009. In short: does it survive a restart with step history;
which of this machine's runtimes can it actually drive; are questions/approvals a record with payload;
is there a documented HTTP/WebSocket API; where does run history live and what is its retention; does
it read our agent definitions or need them duplicated.

Outcomes and consequences:

- **Spike passes** -> T3 owns durable runs, questions and events. This project becomes (a) a registry
  + knowledge layer over `dotfiles` and the video/application library, and (b) a thin client that
  submits runs to T3. `contracts.md` sections 1-5 then describe the mapping layer, not a new engine.
- **Spike fails** -> build Phase 2 as written in `MASTER-PLAN.md`: Go service, Postgres schema from
  `contracts.md` section 6, one `pi` adapter, task -> plan -> run -> events -> approval, SSE, restart
  durability, and the 7-point definition of done at the end of the master plan.

Either way, the domain model does not change. That is deliberate.

## 6. Loose ends that need a human decision

| Item | State |
|---|---|
| `dotfiles` working tree | 4 files from this work uncommitted: 2 FPS sampler + CLI + new test, and `researcher.yml` rerouted to `commandcode/deepseek/deepseek-v4.1-flash`. Also a pre-existing user edit to `home/.pi/agent/settings.json` that must not be touched |
| Installed skill copy | stale vs the working tree; needs `scripts/sync-skills.sh --local`, which mutates 13 host trees - not run |
| `~/.codex/config.toml` | holds a literal `AGENTKEY_API_KEY`; the repo's own rule forbids that shape in its manifest (`audit/mcp-inventory.md`) |
| Pi MCP | `pi mcp list` is empty, so the runtime that owns the orchestration extensions cannot call graft, claude-mem or codegraph |
| `hermes` | `~/.local/bin/hermes` execs a path that does not exist (`audit/application-inventory.md`) |

## 7. How to verify any claim yourself

```bash
# audit claims
grep -n "path:line" docs/kishore-agent-os/audit/<slice>.md
# runtime flags
pi -p --help | head -30; claude --print --help | head -20; codex exec --help | head -20
# provider state (cheap, real request)
pi -p --provider anthropic --model anthropic/claude-sonnet-5-5 --no-session "Reply READY"
# video evidence: every claim cites a frame you can open
knowledge-library/ai-agent-os-video/frames/frame_001060.jpg
# regenerate ledger + quality report from the artefacts
cd knowledge-library/ai-agent-os-video && python3 tools/build-ledger.py
```

Frame index `N` corresponds to time `(N-1)/2` seconds. OCR for each frame is in `ocr/frame_NNNNNN.json`.

## 8. Rules a collaborator must keep

1. Never state a claim at a higher evidence level than proved: REPORTED < INSPECTED < IMPLEMENTED <
   TESTED < INTEGRATION < RUNTIME < PRODUCTION.
2. Every factual claim carries a file path, a command, or a frame. No pointer, no claim.
3. No invented text: a missing step, slide or word stays missing. One vision pass already fabricated
   a heading and it was caught by OCR - see `../../knowledge-library/ai-agent-os-video/prompts-extracted.md`
   section 1.2.
4. Do not edit `audit/`, `architecture/` or the knowledge library from the collaboration branch.
   Propose changes through `chatgpt/` instead (protocol below).
5. Plain dashes only, never em dashes.
6. Definitions live in `dotfiles`. Never fork them here.
